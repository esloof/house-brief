"""Collect the input for House Brief on this machine. Reads only, switches nothing."""
import json
import os
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

HA_URL = os.environ.get("HA_URL", "http://127.0.0.1:8123")
HA_TOKEN = Path(os.environ.get("HA_TOKEN_FILE", "~/.config/ha/token")).expanduser()
LIGHTS = Path(__file__).resolve().parent / "lights.json"


def containers():
    output = subprocess.run(["docker", "ps", "--all", "--format", "{{.Names}}\t{{.State}}\t{{.Status}}"],
                            check=True, capture_output=True, text=True, timeout=15).stdout
    result = []
    for line in output.splitlines():
        name, state, status = line.split("\t")
        health = next((h for h in ("unhealthy", "healthy") if f"({h})" in status), None)
        result.append({"name": name, "state": state, "health": health})
    return result


def ssd_temperature(device=None):
    """Temperature of the NVMe drive that holds the root file system, or None."""
    number = os.stat("/").st_dev
    device = device or Path(f"/sys/dev/block/{os.major(number)}:{os.minor(number)}").resolve()
    for folder in device.parents:
        for sensor in folder.glob("hwmon*/temp1_input"):
            return int(sensor.read_text()) / 1000
    return None


def disk():
    usage = shutil.disk_usage("/")
    return {"temperature_c": ssd_temperature(),
            "used_percent": 100 * usage.used / (usage.used + usage.free)}


def pick_lights(states, names):
    """Lights as House Brief input. A lights.json limits and renames them."""
    result = []
    for item in states:
        entity = item["entity_id"]
        if not entity.startswith("light.") or (names and entity not in names):
            continue
        name = names.get(entity) or item["attributes"].get("friendly_name") or entity
        state = item["state"] if item["state"] in ("on", "off") else "unavailable"
        result.append({"name": name, "state": state})
    return result


def lights():
    request = urllib.request.Request(HA_URL + "/api/states", headers={
        "Authorization": "Bearer " + HA_TOKEN.read_text().strip()})
    with urllib.request.urlopen(request, timeout=10) as response:
        states = json.load(response)
    return pick_lights(states, json.loads(LIGHTS.read_text()) if LIGHTS.exists() else {})


def collect(sources):
    """One failing source must not hide the others: it becomes null."""
    data = {}
    for name, source in sources.items():
        try:
            data[name] = source()
        except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
            print(f"{name}: {type(error).__name__}", file=sys.stderr)
            data[name] = None
    return data


if __name__ == "__main__":
    print(json.dumps(collect({"containers": containers, "disk": disk, "lights": lights}), indent=2))

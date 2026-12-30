"""Send the report to Home Assistant as sensor.house_brief."""
import json
import sys
import urllib.request
from datetime import datetime, timezone

from collect import HA_TOKEN, HA_URL, containers, collect, disk, lights
from house_brief import brief

PROBLEM = ("Problem", "Warning", "Probleem", "Let op")


def payload(message):
    """The text goes in an attribute: a state holds at most 255 characters."""
    return {"state": "problem" if message.startswith(PROBLEM) else "ok",
            "attributes": {"friendly_name": "House Brief", "icon": "mdi:home-heart", "message": message,
                           "updated": datetime.now(timezone.utc).isoformat(timespec="seconds")}}


def publish(message):
    request = urllib.request.Request(
        HA_URL + "/api/states/sensor.house_brief", data=json.dumps(payload(message)).encode(),
        headers={"Authorization": "Bearer " + HA_TOKEN.read_text().strip(), "Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=10):
        pass


if __name__ == "__main__":
    language = sys.argv[1] if len(sys.argv) > 1 else "en"
    text = brief(collect({"containers": containers, "disk": disk, "lights": lights}), language)
    try:
        publish(text)
    except OSError as error:
        sys.exit(f"Home Assistant: {type(error).__name__}")

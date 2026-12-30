"""Turn smart home measurements into one short, spoken status report."""

import json
import math
import sys


def names(items):
    ordered = sorted(item.get("name") or "unknown" for item in items)
    if len(ordered) == 1:
        return ordered[0]
    return ", ".join(ordered[:-1]) + " and " + ordered[-1]


def brief(data):
    problems, status, unreachable, missing = [], [], [], []

    containers = data.get("containers")
    if containers is None:
        missing.append("the containers")
    elif not containers:
        status.append("There are no containers.")
    else:
        stopped, unhealthy = [], []
        for container in containers:
            container = container or {}
            if container.get("state") != "running":
                stopped.append(container)
            elif container.get("health") == "unhealthy":
                unhealthy.append(container)
        for group, issue in [(stopped, "not running"), (unhealthy, "unhealthy")]:
            if group:
                verb = "is" if len(group) == 1 else "are"
                problems.append(f"Problem: {names(group)} {verb} {issue}.")
        if not problems:
            count = len(containers)
            status.append("1 container is running." if count == 1 else
                          f"All {count} containers are running.")

    disk = data.get("disk")
    if disk is None:
        missing.append("the SSD")
    else:
        readings = []
        for key, limit, unit, label in [
            ("temperature_c", 70, "degrees", "temperature"),
            ("used_percent", 85, "percent full", "usage"),
        ]:
            value = disk.get(key)
            if value is None or not math.isfinite(value):
                missing.append(f"the SSD {label}")
                continue
            reading = f"{round(value)} {unit}"
            if value >= limit:
                problems.append(f"Warning: the SSD is {reading}.")
            else:
                readings.append(reading)
        if readings:
            status.append(f"The SSD is {' and '.join(readings)}.")

    lights = data.get("lights")
    if lights is None:
        missing.append("the lights")
    elif not lights:
        status.append("There are no lights.")
    else:
        on, unavailable = [], []
        for light in lights:
            light = light or {}
            state = light.get("state")
            if state == "on":
                on.append(light)
            elif state != "off":
                unavailable.append(light)
        if on:
            subject = "1 light is" if len(on) == 1 else f"{len(on)} lights are"
            status.append(f"{subject} on: {names(on)}.")
        elif not unavailable:
            status.append("All lights are off.")
        if unavailable:
            unreachable.append(f"I can't reach {names(unavailable)}.")

    unknown = [f"I have no data about {part}." for part in missing]
    return " ".join(problems + status + unreachable + unknown)


def reject_constant(value):
    raise ValueError(value)


if __name__ == "__main__":
    try:
        data = json.load(sys.stdin, parse_constant=reject_constant)
    except (ValueError, RecursionError):
        sys.exit("Invalid JSON.")
    if not isinstance(data, dict):
        sys.exit("Expected a JSON object.")
    print(brief(data))

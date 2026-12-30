"""Turn smart home measurements into one short, spoken status report."""

import argparse
import json
import math
import sys

# Pairs are (singular, plural).
TEXT = {
    "en": {
        "and": "and",
        "stopped": ("Problem: {names} is not running.", "Problem: {names} are not running."),
        "unhealthy": ("Problem: {names} is unhealthy.", "Problem: {names} are unhealthy."),
        "containers": ("1 container is running.", "All {count} containers are running."),
        "no_containers": "There are no containers.",
        "warning": "Warning: the SSD is {reading}.",
        "ssd": "The SSD is {readings}.",
        "temperature_c": "{value} degrees",
        "used_percent": "{value} percent full",
        "lights": ("1 light is on: {names}.", "{count} lights are on: {names}."),
        "lights_off": "All lights are off.",
        "no_lights": "There are no lights.",
        "unreachable": "I can't reach {names}.",
        "no_data": "I have no data about {part}.",
        "parts": {"containers": "the containers", "disk": "the SSD", "lights": "the lights",
                  "temperature_c": "the SSD temperature", "used_percent": "the SSD usage"},
    },
    "nl": {
        "and": "en",
        "stopped": ("Probleem: {names} draait niet.", "Probleem: {names} draaien niet."),
        "unhealthy": ("Probleem: {names} meldt een storing.", "Probleem: {names} melden een storing."),
        "containers": ("1 container draait.", "Alle {count} containers draaien."),
        "no_containers": "Er zijn geen containers.",
        "warning": "Let op: de SSD is {reading}.",
        "ssd": "De SSD is {readings}.",
        "temperature_c": "{value} graden",
        "used_percent": "{value} procent vol",
        "lights": ("Er is 1 lamp aan: {names}.", "Er zijn {count} lampen aan: {names}."),
        "lights_off": "Alle lampen zijn uit.",
        "no_lights": "Er zijn geen lampen.",
        "unreachable": "Ik kan {names} niet bereiken.",
        "no_data": "Ik heb geen gegevens over {part}.",
        "parts": {"containers": "de containers", "disk": "de SSD", "lights": "de lampen",
                  "temperature_c": "de temperatuur van de SSD", "used_percent": "het gebruik van de SSD"},
    },
}


def names(items, last):
    ordered = sorted(item.get("name") or "unknown" for item in items)
    if len(ordered) == 1:
        return ordered[0]
    return ", ".join(ordered[:-1]) + f" {last} " + ordered[-1]


def brief(data, language="en"):
    text = TEXT[language]

    def counted(key, items):
        return text[key][len(items) != 1].format(count=len(items), names=names(items, text["and"]))

    problems, status, unreachable, missing = [], [], [], []

    containers = data.get("containers")
    if containers is None:
        missing.append("containers")
    elif not containers:
        status.append(text["no_containers"])
    else:
        stopped, unhealthy = [], []
        for container in containers:
            container = container or {}
            if container.get("state") != "running":
                stopped.append(container)
            elif container.get("health") == "unhealthy":
                unhealthy.append(container)
        for key, group in [("stopped", stopped), ("unhealthy", unhealthy)]:
            if group:
                problems.append(counted(key, group))
        if not problems:
            status.append(text["containers"][len(containers) != 1].format(count=len(containers)))

    disk = data.get("disk")
    if disk is None:
        missing.append("disk")
    else:
        readings = []
        for key, limit in [("temperature_c", 70), ("used_percent", 85)]:
            value = disk.get(key)
            if value is None or not math.isfinite(value):
                missing.append(key)
                continue
            reading = text[key].format(value=round(value))
            if value >= limit:
                problems.append(text["warning"].format(reading=reading))
            else:
                readings.append(reading)
        if readings:
            status.append(text["ssd"].format(readings=f" {text['and']} ".join(readings)))

    lights = data.get("lights")
    if lights is None:
        missing.append("lights")
    elif not lights:
        status.append(text["no_lights"])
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
            status.append(counted("lights", on))
        elif not unavailable:
            status.append(text["lights_off"])
        if unavailable:
            unreachable.append(text["unreachable"].format(names=names(unavailable, text["and"])))

    unknown = [text["no_data"].format(part=text["parts"][key]) for key in missing]
    return " ".join(problems + status + unreachable + unknown)


def reject_constant(value):
    raise ValueError(value)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--language", choices=TEXT, default="en")
    language = parser.parse_args().language
    try:
        data = json.load(sys.stdin, parse_constant=reject_constant)
    except (ValueError, RecursionError):
        sys.exit("Invalid JSON.")
    if not isinstance(data, dict):
        sys.exit("Expected a JSON object.")
    print(brief(data, language))

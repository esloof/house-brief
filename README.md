# House Brief

Turns raw measurements from a smart home into one short, spoken status report.

    $ python3 house_brief.py < example.json
    Problem: nodered is not running. The SSD is 52 degrees and 7 percent full. 1 light is on: floor lamp.

Python 3.11+, standard library only. `house_brief.py` only writes the text and needs no network access. `collect.py` gathers the data.

## Input

One JSON object with three sections. Every section and every value may be missing or `null`.

| Section | Contents |
|---|---|
| `containers` | list of `{"name", "state", "health"}`; `state` is `running` or something else, `health` is `healthy`, `unhealthy` or `null` |
| `disk` | `{"temperature_c", "used_percent"}`, numbers |
| `lights` | list of `{"name", "state"}`; `state` is `on`, `off` or `unavailable` |

## Output

`brief(data)` returns full sentences on one line, separated by single spaces, in this order:

1. **Problems**
   - `Problem: mosquitto and nodered are not running.`
   - `Problem: esphome is unhealthy.` Only for containers that are running.
   - `Warning: the SSD is 75 degrees.` From 70 degrees.
   - `Warning: the SSD is 90 percent full.` From 85 percent.
2. **Normal status**
   - `All 14 containers are running.` Only without container problems. One container: `1 container is running.` An empty list: `There are no containers.`
   - `The SSD is 52 degrees and 7 percent full.` A value that already has a warning, or is missing, is left out: `The SSD is 7 percent full.`
   - `All lights are off.` or `1 light is on: floor lamp.` or `2 lights are on: desk lamp and floor lamp.` An empty list: `There are no lights.` If no light is on but some are unavailable, this sentence is left out.
3. **What is unknown**
   - `I can't reach desk lamp.` For unavailable lights.
   - `I have no data about the containers.` Likewise for `the SSD temperature`, `the SSD usage` and `the lights`. If `disk` is missing completely: `I have no data about the SSD.`

Names are sorted alphabetically and joined as `a`, `a and b` or `a, b and c`. Numbers are rounded to whole numbers for the text, but compared with the limits before rounding.

## Command line

Reads JSON from standard input and prints the report. Invalid JSON, or JSON that is not an object, gives a short message on standard error, no traceback, and exit code 1.

## Real data

    $ python3 collect.py | python3 house_brief.py

`collect.py` reads the Docker containers, the usage and NVMe temperature of the root disk, and the lights in Home Assistant. It switches nothing. A source that fails becomes `null`, so the report says what is unknown.

It needs access to Docker and a Home Assistant token in `~/.config/ha/token` (or `HA_TOKEN_FILE`). `HA_URL` defaults to `http://127.0.0.1:8123`. To choose and rename lights, copy `lights.example.json` to `lights.json`.

## Dutch

`python3 house_brief.py --language nl` gives the same report in Dutch.

## Ask it out loud

`publish.py` sends the report to Home Assistant as `sensor.house_brief`. The text is in the `message` attribute. The user timer in `systemd/` does this every minute:

    $ cp systemd/house-brief.* ~/.config/systemd/user/
    $ systemctl --user daemon-reload
    $ systemctl --user enable --now house-brief.timer

`homeassistant/automation.yaml` answers "How is the house doing?" with that text, on any Assist device. Home Assistant needs no access to Docker, and no AI is called. If the report is more than ten minutes old, the answer says so.

For Dutch, use `publish.py nl` in the service and `homeassistant/automation.nl.yaml`, which answers "Hoe gaat het met het huis?".

## How it was made

`house_brief.py` was built by Codex and reviewed by Claude through AgentDuo, an experiment in letting two AI assistants check each other. `task.yaml` is the task they were given.

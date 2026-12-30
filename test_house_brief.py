import json
import subprocess
import sys
import unittest
from pathlib import Path

from house_brief import TEXT, brief

HERE = Path(__file__).resolve().parent


def box(name, state="running", health=None):
    return {"name": name, "state": state, "health": health}


def light(name, state):
    return {"name": name, "state": state}


def house(**changes):
    data = {"containers": [box("a"), box("b", health="healthy")],
            "disk": {"temperature_c": 52, "used_percent": 7},
            "lights": [light("floor lamp", "off")]}
    return data | changes


class Brief(unittest.TestCase):
    def test_all_well(self):
        self.assertEqual(brief(house()), "All 2 containers are running. "
                         "The SSD is 52 degrees and 7 percent full. All lights are off.")

    def test_stopped_containers_come_first(self):
        text = brief(house(containers=[box("nodered", "exited"), box("a"), box("mosquitto", "exited")]))
        self.assertTrue(text.startswith("Problem: mosquitto and nodered are not running. The SSD"), text)
        self.assertNotIn("containers are running", text)

    def test_unhealthy(self):
        text = brief(house(containers=[box("esphome", health="unhealthy"), box("a")]))
        self.assertTrue(text.startswith("Problem: esphome is unhealthy. The SSD"), text)

    def test_disk_warnings(self):
        text = brief(house(disk={"temperature_c": 75, "used_percent": 90}))
        self.assertEqual(text, "Warning: the SSD is 75 degrees. Warning: the SSD is 90 percent full. "
                         "All 2 containers are running. All lights are off.")

    def test_lights(self):
        text = brief(house(lights=[light("floor lamp", "on"), light("desk lamp", "on"),
                                   light("hall", "unavailable")]))
        self.assertTrue(text.endswith("2 lights are on: desk lamp and floor lamp. I can't reach hall."), text)

    def test_missing_sections(self):
        self.assertEqual(brief({}), "I have no data about the containers. "
                         "I have no data about the SSD. I have no data about the lights.")

    def test_missing_temperature(self):
        text = brief(house(disk={"temperature_c": None, "used_percent": 7}))
        self.assertIn("The SSD is 7 percent full.", text)
        self.assertTrue(text.endswith("I have no data about the SSD temperature."), text)


    def test_infinite_number_counts_as_missing(self):
        text = brief(house(disk={"temperature_c": float("inf"), "used_percent": 7}))
        self.assertTrue(text.endswith("I have no data about the SSD temperature."), text)

    def test_limits_before_rounding(self):
        self.assertNotIn("Warning", brief(house(disk={"temperature_c": 69.6, "used_percent": 84.9})))
        self.assertEqual(brief(house(disk={"temperature_c": 70, "used_percent": 85})).count("Warning"), 2)

    def test_empty_lists(self):
        text = brief(house(containers=[], lights=[]))
        self.assertTrue(text.startswith("There are no containers."), text)
        self.assertTrue(text.endswith("There are no lights."), text)


class Dutch(unittest.TestCase):
    def test_all_well(self):
        self.assertEqual(brief(house(), "nl"), "Alle 2 containers draaien. "
                         "De SSD is 52 graden en 7 procent vol. Alle lampen zijn uit.")

    def test_problems(self):
        text = brief({"containers": [box("a", "exited"), box("b", health="unhealthy")],
                      "disk": {"temperature_c": 75},
                      "lights": [light("vloerlamp", "on"), light("bureaulamp", "on"),
                                 light("hal", "unavailable")]}, "nl")
        self.assertEqual(text, "Probleem: a draait niet. Probleem: b meldt een storing. "
                         "Let op: de SSD is 75 graden. Er zijn 2 lampen aan: bureaulamp en vloerlamp. "
                         "Ik kan hal niet bereiken. Ik heb geen gegevens over het gebruik van de SSD.")

    def test_same_phrases_in_every_language(self):
        self.assertEqual({k: type(v) for k, v in TEXT["en"].items()}, {k: type(v) for k, v in TEXT["nl"].items()})
        self.assertEqual(TEXT["en"]["parts"].keys(), TEXT["nl"]["parts"].keys())


class CommandLine(unittest.TestCase):
    def run_cli(self, text):
        return subprocess.run([sys.executable, str(HERE / "house_brief.py")],
                              input=text, capture_output=True, text=True, timeout=10)

    def test_example(self):
        result = self.run_cli((HERE / "example.json").read_text())
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "Problem: nodered is not running. "
                         "The SSD is 52 degrees and 7 percent full. 1 light is on: floor lamp.\n")

    def test_invalid_json(self):
        result = self.run_cli("{oops")
        self.assertEqual((result.returncode, result.stdout), (1, ""))
        self.assertNotIn("Traceback", result.stderr)
        self.assertTrue(result.stderr.strip())


if __name__ == "__main__":
    unittest.main()

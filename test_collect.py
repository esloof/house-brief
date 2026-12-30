import contextlib
import io
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import collect


class Collect(unittest.TestCase):
    def test_containers(self):
        output = "a\trunning\tUp 2 hours (healthy)\nb\trunning\tUp 1 hour (unhealthy)\nc\texited\tExited (0)\n"
        with patch("collect.subprocess.run", return_value=subprocess.CompletedProcess([], 0, output)):
            self.assertEqual([(c["name"], c["state"], c["health"]) for c in collect.containers()],
                             [("a", "running", "healthy"), ("b", "running", "unhealthy"), ("c", "exited", None)])

    def test_lights(self):
        states = [{"entity_id": "light.a", "state": "on", "attributes": {"friendly_name": "A lamp"}},
                  {"entity_id": "light.b", "state": "unknown", "attributes": {}},
                  {"entity_id": "switch.c", "state": "on", "attributes": {}}]
        self.assertEqual(collect.pick_lights(states, {}),
                         [{"name": "A lamp", "state": "on"}, {"name": "light.b", "state": "unavailable"}])
        self.assertEqual(collect.pick_lights(states, {"light.b": "desk lamp"}),
                         [{"name": "desk lamp", "state": "unavailable"}])

    def test_temperature(self):
        with tempfile.TemporaryDirectory() as folder:
            drive = Path(folder) / "nvme0"
            (drive / "hwmon1").mkdir(parents=True)
            (drive / "hwmon1/temp1_input").write_text("52850\n")
            self.assertEqual(collect.ssd_temperature(drive / "nvme0n1/nvme0n1p2"), 52.85)

    def test_one_source_fails(self):
        def broken():
            raise ConnectionRefusedError
        with contextlib.redirect_stderr(io.StringIO()) as error:
            self.assertEqual(collect.collect({"lights": broken, "disk": dict}), {"lights": None, "disk": {}})
        self.assertIn("lights", error.getvalue())


if __name__ == "__main__":
    unittest.main()

import unittest

from house_brief import brief
from publish import payload


class Publish(unittest.TestCase):
    def test_state(self):
        for language in ("en", "nl"):
            good = brief({"containers": [], "disk": {"temperature_c": 50, "used_percent": 5}, "lights": []}, language)
            self.assertEqual(payload(good)["state"], "ok")
            for bad in ({"containers": [{"name": "a", "state": "exited"}]}, {"disk": {"temperature_c": 80}}):
                self.assertEqual(payload(brief(bad, language))["state"], "problem")

    def test_long_message_is_kept(self):
        self.assertEqual(payload("x" * 400)["attributes"]["message"], "x" * 400)


if __name__ == "__main__":
    unittest.main()

"""在项目根目录执行 python -m unittest home.test。"""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from .controller import Home, NAMES, DEFAULT, FIELDS, sensors


class Tests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "rules.json"
        self.home = Home(self.path)
        self.addCleanup(self.home.bus.close)

    def test_scenes(self):
        for i in range(6):
            r = self.home.sample(i)
            self.assertEqual(r["scene"], NAMES[i])
            self.assertEqual([self.home.devices[k] for k in FIELDS], DEFAULT[i])
            self.assertEqual(self.home.devices, self.home.bus.state)

    def test_environment(self):
        self.home.env = sensors([30, 80, 60])
        self.home.sample(3)
        self.assertEqual(
            self.home.devices,
            {"light": 85, "curtain": 80, "volume": 0, "ac": 24, "dry": True},
        )
        self.home.sample(1)
        self.assertEqual(self.home.devices["light"], 0)
        with self.assertRaises(ValueError):
            sensors([30, 101, 60])

    def test_reject(self):
        self.home.sample(1)
        before = self.home.devices.copy()
        for key, pred in [([6, 3, 0], None), ([2, 1, 1], (2, 0.55))]:
            self.assertFalse(self.home.run(key, pred)["accepted"])
            self.assertEqual(before, self.home.devices)

    def test_custom(self):
        self.home.update(
            {
                "index": 6,
                "name": "夜间起身",
                "params": [12, 0, 0, 25],
                "auto": False,
                "trigger": [0, 0, 1],
            }
        )
        other = Home(self.path)
        self.addCleanup(other.bus.close)
        self.assertEqual(other.sample(6)["scene"], "夜间起身")
        self.assertEqual(other.devices["light"], 12)
        other.delete(6)
        self.assertEqual(len(other.rules), 6)

    def test_repeat(self):
        for j in range(120):
            self.assertEqual(self.home.sample(j % 6)["scene"], NAMES[j % 6])


if __name__ == "__main__":
    unittest.main()

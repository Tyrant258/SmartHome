"""无需相机、外部服务器和训练库。运行 python test.py。"""

import tempfile
import unittest
from pathlib import Path

from controller import DEFAULT, FIELDS, NAMES, B, Home


class TestSmartHome(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.config = Path(self.tmp.name) / "settings.json"
        self.home = Home(self.config)

    def tearDown(self):
        self.home.bus.close()
        self.tmp.cleanup()

    def demo(self, i, env=None):
        return self.home.handle(
            "/run", {"signals": [i, *B["pair"][i]], "env": env or [26, 52, 180]}
        )

    def test_six_scenes(self):
        for i, name in enumerate(NAMES):
            with self.subTest(scene=name):
                s = self.demo(i)
                self.assertEqual(s["result"]["scene"], name)
                self.assertEqual([s["devices"][k] for k in FIELDS], DEFAULT[i])
                self.assertEqual(s["devices"], self.home.bus.state)
                print(name, "通过", s["devices"])

    def test_environment(self):
        s = self.demo(3, [30, 80, 60])
        self.assertEqual(
            s["devices"],
            {"light": 85, "curtain": 80, "volume": 0, "ac": 24, "dry": True},
        )
        self.assertEqual(self.demo(1, [29, 40, 10])["devices"]["light"], 0)
        with self.assertRaises(ValueError):
            self.demo(1, [26, 110, 200])

    def test_reject(self):
        before = self.demo(1)["devices"].copy()
        for a, p in [(6, (2, 0.99)), (1, (4, 0.5))]:
            r = self.home.handle("/run", {"signals": [a, 3, 0], "prediction": p})
            self.assertFalse(r["result"]["accepted"])
            self.assertEqual(r["devices"], before)

    def test_custom(self):
        self.home.handle(
            "/save",
            {
                "index": 6,
                "name": "夜间起身",
                "trigger": [0, 0, 1],
                "params": [12, 0, 0, 25],
                "auto": False,
            },
        )
        self.home.bus.close()
        self.home = Home(self.config)
        s = self.home.handle("/run", {"signals": [0, 0, 1], "env": [30, 80, 60]})
        self.assertEqual(s["devices"]["light"], 12)
        self.assertIsNone(s["result"]["confidence"])
        self.assertEqual(len(self.home.handle("/delete", {"index": 6})["rules"]), 6)

    def test_repeat(self):
        for j in range(120):
            s = self.demo(j % 6)
            self.assertEqual(s["result"]["scene"], NAMES[j % 6])
        self.assertEqual(len(s["log"]), 10)


if __name__ == "__main__":
    unittest.main(verbosity=2)

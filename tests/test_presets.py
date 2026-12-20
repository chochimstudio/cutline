import unittest

from cutline.presets import PRESETS


class PresetsTest(unittest.TestCase):
    def test_presets_exist(self):
        self.assertEqual(set(PRESETS), {"lecture", "interview", "vlog"})
        self.assertLess(PRESETS["vlog"].min_silence_sec, PRESETS["interview"].min_silence_sec)


if __name__ == "__main__":
    unittest.main()

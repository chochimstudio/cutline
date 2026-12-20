import unittest

from cutline.presets import PRESETS


class PresetsTest(unittest.TestCase):
    def test_presets_exist(self):
        self.assertEqual(set(PRESETS), {"lecture", "interview", "vlog", "shorts"})
        self.assertLess(PRESETS["vlog"].min_silence_sec, PRESETS["interview"].min_silence_sec)
        self.assertLess(PRESETS["shorts"].min_silence_sec, PRESETS["vlog"].min_silence_sec)


if __name__ == "__main__":
    unittest.main()

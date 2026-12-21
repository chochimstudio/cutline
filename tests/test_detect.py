import unittest
from fractions import Fraction
from pathlib import Path

from cutline.detect import build_plan, filler_candidates, parse_silencedetect
from cutline.presets import PRESETS
from cutline.probe import MediaInfo

SAMPLE_STDERR = """
[silencedetect @ 0x55] silence_start: 0
[silencedetect @ 0x55] silence_end: 1.5 | silence_duration: 1.5
[silencedetect @ 0x55] silence_start: 4.0
[silencedetect @ 0x55] silence_end: 5.2 | silence_duration: 1.2
[silencedetect @ 0x55] silence_start: 9.0
"""


def make_media(duration=10.0):
    return MediaInfo(
        path=Path("input.mp4"), duration_sec=duration, fps=Fraction(30),
        width=1920, height=1080, has_audio=True, has_video=True,
    )


class DetectTest(unittest.TestCase):
    def test_parse_silencedetect(self):
        silences = parse_silencedetect(SAMPLE_STDERR, 10.0)
        self.assertEqual(silences, [(0.0, 1.5), (4.0, 5.2), (9.0, 10.0)])

    def test_build_plan_partitions_timeline(self):
        plan = build_plan(make_media(), PRESETS["lecture"],
                          [(0.0, 1.5), (4.0, 5.2), (9.0, 10.0)])
        # Segments cover the whole timeline without gaps or overlaps.
        cursor = 0
        for seg in plan.segments:
            self.assertEqual(seg.source_start_frame, cursor)
            cursor = seg.source_end_frame
        self.assertEqual(cursor, 300)
        removals = [s for s in plan.segments if s.is_removed]
        self.assertEqual(len(removals), 3)
        self.assertLess(plan.output_duration_sec(), 10.0)
        # Breathing room is kept around the middle silence.
        middle = removals[1]
        self.assertGreater(middle.source_start_frame / 30, 4.0)
        self.assertLess(middle.source_end_frame / 30, 5.2)

    def test_short_silence_is_kept(self):
        plan = build_plan(make_media(), PRESETS["lecture"], [(4.0, 4.4)])
        self.assertEqual(plan.output_duration_sec(), 10.0)

    def test_filler_candidates_disabled_by_default(self):
        words = [
            {"text": "어", "start_sec": 1.0, "end_sec": 1.3, "probability": 0.9},
            {"text": "오늘은", "start_sec": 1.4, "end_sec": 1.9, "probability": 0.95},
            {"text": "그", "start_sec": 2.0, "end_sec": 2.2, "probability": 0.8},
        ]
        candidates = filler_candidates(words)
        self.assertEqual(len(candidates), 2)
        self.assertTrue(all(not c.enabled for c in candidates))
        plan = build_plan(make_media(), PRESETS["lecture"], [], words)
        # Disabled fillers do not shorten the output.
        self.assertEqual(plan.output_duration_sec(), 10.0)
        fillers = [s for s in plan.segments if s.reason == "filler"]
        self.assertEqual(len(fillers), 2)

    def test_colloquial_filler_variants_are_disabled_candidates(self):
        words = [
            {"text": text, "start_sec": i, "end_sec": i + 0.2}
            for i, text in enumerate(("으으음…", "그니까,", "그러니깐"))
        ]
        candidates = filler_candidates(words)
        self.assertEqual(
            [(c.transcript, c.confidence, c.enabled) for c in candidates],
            [("으으음", 0.75, False), ("그니까", 0.45, False), ("그러니깐", 0.45, False)],
        )

    def test_filler_matching_ignores_meaningful_words_and_near_matches(self):
        words = [
            {"text": text, "start_sec": i, "end_sec": i + 0.2}
            for i, text in enumerate(("사실", "약간", "진짜", "그니까요"))
        ]
        self.assertEqual(filler_candidates(words), [])

    def test_plan_json_round_trip(self):
        words = [{"text": "안녕", "start_sec": 0.1, "end_sec": 0.5,
                  "probability": 0.9}]
        plan = build_plan(make_media(), PRESETS["vlog"], [(4.0, 5.2)], words)
        restored = type(plan).from_dict(plan.to_dict())
        self.assertEqual(restored.fps, plan.fps)
        self.assertEqual(len(restored.segments), len(plan.segments))
        self.assertEqual(restored.words[0]["text"], "안녕")
        self.assertAlmostEqual(
            restored.output_duration_sec(), plan.output_duration_sec()
        )


if __name__ == "__main__":
    unittest.main()

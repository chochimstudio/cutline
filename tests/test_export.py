import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

from cutline.captions import build_cues, format_ass_time, write_ass, write_srt
from cutline.exporters.auto_editor import build_command
from cutline.plan import CutPlan, Segment
from cutline.render import build_filter_script
from cutline.report import render_report


def make_plan():
    return CutPlan(
        fps=Fraction(30),
        segments=(
            Segment("seg_0001", "keep", 0, 60, transcript="안녕하세요"),
            Segment("seg_0002", "remove", 60, 90, reason="silence",
                    confidence=0.9),
            Segment("seg_0003", "keep", 90, 150, transcript="반갑습니다"),
        ),
        source={"path": "input.mp4", "duration_sec": 5.0, "has_audio": True,
                "width": 1280, "height": 720},
        words=(
            {"text": "안녕하세요.", "start_sec": 0.2, "end_sec": 1.0,
             "probability": 0.95},
            {"text": "반갑습니다.", "start_sec": 3.2, "end_sec": 4.0,
             "probability": 0.95},
        ),
    )


class ExportTest(unittest.TestCase):
    def test_cues_are_remapped_after_cut(self):
        cues = build_cues(make_plan().words, make_plan())
        self.assertEqual(len(cues), 2)
        # Second cue starts at 3.2s in source, 1s cut before it -> 2.2s.
        self.assertAlmostEqual(cues[1].start_sec, 2.2, places=3)

    def test_write_srt_and_ass(self):
        plan = make_plan()
        cues = build_cues(plan.words, plan)
        with tempfile.TemporaryDirectory() as tmp:
            srt = write_srt(cues, Path(tmp) / "captions.srt")
            ass = write_ass(cues, Path(tmp) / "captions.ass", 1280, 720)
            self.assertIn("00:00:02,200", srt.read_text(encoding="utf-8"))
            self.assertIn("Dialogue:", ass.read_text(encoding="utf-8"))
        self.assertEqual(format_ass_time(3661.234), "1:01:01.23")

    def test_filter_script_concat(self):
        script = build_filter_script(make_plan(), has_audio=True)
        self.assertIn("concat=n=2:v=1:a=1", script)
        self.assertIn("trim=start=3.0000:end=5.0000", script)

    def test_auto_editor_command(self):
        cmd = build_command(make_plan(), Path("input.mp4"), "premiere",
                            Path("out/timeline-premiere.xml"))
        self.assertIn("--cut-out", cmd)
        self.assertIn("2.0000sec,3.0000sec", cmd)
        self.assertIn("premiere", cmd)

    def test_report_contains_candidates(self):
        html = render_report(make_plan())
        self.assertIn("검수 리포트", html)
        self.assertIn('data-seg="seg_0002"', html)
        self.assertIn("plan.json 내려받기", html)


if __name__ == "__main__":
    unittest.main()

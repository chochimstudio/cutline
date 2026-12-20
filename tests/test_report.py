import unittest
from fractions import Fraction

from cutline.plan import CutPlan, Segment
from cutline.report import render_report


def sample_plan() -> CutPlan:
    return CutPlan(
        fps=Fraction(30, 1),
        source={"path": "/tmp/demo.mp4", "duration_sec": 20.0},
        preset="lecture",
        segments=(
            Segment("k1", "keep", 0, 150),
            Segment("r1", "remove", 150, 240, "silence", 0.95, True),
            Segment("k2", "keep", 240, 420),
            Segment("r2", "remove", 420, 480, "filler", 0.6, False, "어"),
            Segment("k3", "keep", 480, 600),
        ),
        words=({"text": "안녕하세요"},),
    )


class ReportTest(unittest.TestCase):
    def test_timeline_and_cards_rendered(self):
        html = render_report(sample_plan())
        self.assertIn('class="timeline"', html)
        self.assertIn('data-tl="r1"', html)
        self.assertIn('data-card="r2"', html)
        self.assertIn("추임새 후보", html)
        self.assertIn("−3.0초", html)  # only enabled removal counts

    def test_toggle_and_download_preserved(self):
        html = render_report(sample_plan())
        self.assertIn('data-seg="r1" checked', html)
        self.assertIn('data-seg="r2" >', html)
        self.assertIn("plan.json 내려받기", html)
        self.assertIn("prefers-color-scheme", html)


if __name__ == "__main__":
    unittest.main()

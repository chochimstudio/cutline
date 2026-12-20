import unittest
from fractions import Fraction

from cutline.plan import CutPlan, Segment


class CutPlanTest(unittest.TestCase):
    def test_disabled_remove_segment_is_kept(self):
        plan = CutPlan(
            fps=Fraction(30, 1),
            segments=(
                Segment("a", "keep", 0, 30),
                Segment("b", "remove", 30, 60, reason="silence", enabled=False),
                Segment("c", "keep", 60, 90),
            ),
        )
        self.assertEqual(plan.keep_ranges_frames(), [(0, 90)])
        self.assertEqual(plan.output_duration_sec(), 3.0)

    def test_map_source_time_skips_removed_range(self):
        plan = CutPlan(
            fps=Fraction(30, 1),
            segments=(
                Segment("a", "keep", 0, 30),
                Segment("b", "remove", 30, 60, reason="silence"),
                Segment("c", "keep", 60, 90),
            ),
        )
        self.assertIsNone(plan.map_source_time(1.5))
        self.assertEqual(plan.map_source_time(2.5), 1.5)


if __name__ == "__main__":
    unittest.main()

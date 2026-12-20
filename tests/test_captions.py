import unittest

from cutline.captions import format_srt_time, wrap_korean


class CaptionsTest(unittest.TestCase):
    def test_wrap_korean_by_eojeol(self):
        text = "오늘은 세 가지 방법을 차례대로 설명하겠습니다"
        self.assertEqual(wrap_korean(text, max_chars=12), "오늘은 세 가지 방법을\n차례대로 설명하겠습니다")

    def test_format_srt_time(self):
        self.assertEqual(format_srt_time(3661.234), "01:01:01,234")


if __name__ == "__main__":
    unittest.main()


class CaptionParticleTest(unittest.TestCase):
    def test_wrap_keeps_spaced_particle_with_preceding_word(self):
        self.assertEqual(wrap_korean("오늘 날씨 는 좋습니다", max_chars=5), "오늘\n날씨 는 좋습니다")

    def test_wrap_can_use_one_extra_character_for_a_particle(self):
        self.assertEqual(wrap_korean("대한민국 은", max_chars=5), "대한민국 은")

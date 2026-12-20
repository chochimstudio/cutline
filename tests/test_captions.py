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

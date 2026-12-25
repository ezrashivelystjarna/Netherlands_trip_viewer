import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import processor.media as media


class TestMedia(unittest.TestCase):
    def test_get_time_of_day(self):
        self.assertEqual(media.get_time_of_day(0), "night")
        self.assertEqual(media.get_time_of_day(8), "morning")
        self.assertEqual(media.get_time_of_day(14), "afternoon")
        self.assertEqual(media.get_time_of_day(19), "evening")
        self.assertEqual(media.get_time_of_day(23), "night")

    def test_get_media_files_filters_supported_extensions(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            with patch.object(media, "MEDIA_DIR", tmp_path):
                (tmp_path / "photo.jpg").write_text("x")
                (tmp_path / "video.mov").write_text("x")
                (tmp_path / "ignore.txt").write_text("x")

                result = media.get_media_files()
                self.assertEqual(result, [tmp_path / "photo.jpg", tmp_path / "video.mov"])


if __name__ == "__main__":
    unittest.main()

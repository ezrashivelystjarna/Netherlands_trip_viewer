import unittest
from unittest.mock import patch
from pathlib import Path

import processor.video as video


class TestVideo(unittest.TestCase):
    def test_reencode_video_without_ffmpeg(self):
        with patch.object(video, 'ffmpeg_lib', None):
            result, oversized = video.reencode_video(Path('dummy.mov'), 'dummy')
            self.assertIsNone(result)
            self.assertFalse(oversized)

    def test_extract_video_metadata_without_ffmpeg(self):
        with patch.object(video, 'ffmpeg_lib', None):
            gps, timestamp = video.extract_video_metadata(Path('dummy.mov'))
            self.assertIsNone(gps)
            self.assertIsNone(timestamp)

    def test_extract_video_thumbnail_without_ffmpeg(self):
        with patch.object(video, 'ffmpeg_lib', None):
            self.assertIsNone(video.extract_video_thumbnail(Path('dummy.mov'), 'dummy'))


if __name__ == '__main__':
    unittest.main()

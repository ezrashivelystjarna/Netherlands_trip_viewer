import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from processor.cli import process_single_file


class TestCli(unittest.TestCase):
    def test_process_single_file_photo_entry(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            source_file = tmp_path / "IMG_0001.jpg"
            source_file.write_text("dummy")

            with patch('processor.cli.extract_image_gps', return_value=(52.0, 5.0)), \
                 patch('processor.cli.extract_image_timestamp', return_value=None), \
                 patch('processor.cli.reverse_geocode', return_value={'city': 'Utrecht', 'neighborhood': 'Center', 'street': 'Main St'}), \
                 patch('processor.cli.optimize_image', return_value=(str(tmp_path / 'display.jpg'), str(tmp_path / 'thumb.jpg'))), \
                 patch('processor.cli.run_vision_analysis', return_value={
                    'scene_type': ['street'],
                    'urban_character': ['commercial'],
                    'scale': ['human-scaled'],
                    'vibe': ['busy'],
                    'human_presence': 'high',
                    'theme_tags': ['bike infrastructure'],
                    'draft_caption': 'A busy street in Utrecht.'
                 }):
                entry, is_oversize = process_single_file(source_file, 'Narrative text')

            self.assertFalse(is_oversize)
            self.assertEqual(entry['id'], 'IMG_0001')
            self.assertEqual(entry['city'], 'Utrecht')
            self.assertEqual(entry['media_type'], 'photo')
            self.assertEqual(entry['tags']['scene_type'], ['street'])
            self.assertEqual(entry['theme_tags'], ['bike infrastructure'])
            self.assertEqual(entry['draft_caption'], 'A busy street in Utrecht.')

    def test_process_single_file_video_entry(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            source_file = tmp_path / "IMG_0002.mov"
            source_file.write_text("dummy")

            with patch('processor.cli.extract_video_metadata', return_value=((52.0, 5.0), None)), \
                 patch('processor.cli.reverse_geocode', return_value={'city': 'Utrecht', 'neighborhood': 'Center', 'street': 'Main St'}), \
                 patch('processor.cli.reencode_video', return_value=(str(tmp_path / 'video.mp4'), False)), \
                 patch('processor.cli.extract_video_thumbnail', return_value=str(tmp_path / 'thumb.jpg')):
                entry, is_oversize = process_single_file(source_file, 'Narrative text')

            self.assertFalse(is_oversize)
            self.assertEqual(entry['media_type'], 'video')
            self.assertEqual(entry['video_src'], str(tmp_path / 'video.mp4'))
            self.assertEqual(entry['thumbnail'], str(tmp_path / 'thumb.jpg'))
            self.assertIsNone(entry['display_src'])
            self.assertEqual(entry['city'], 'Utrecht')


if __name__ == '__main__':
    unittest.main()

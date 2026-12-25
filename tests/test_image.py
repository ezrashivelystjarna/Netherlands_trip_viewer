import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image
import processor.image as image


class TestImage(unittest.TestCase):
    def test_optimize_image_creates_outputs(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            temp_dir = Path(tmpdir)
            source_path = temp_dir / "source.jpg"

            img = Image.new("RGB", (100, 100), color="blue")
            img.save(source_path, format="JPEG")

            display_dir = temp_dir / "display"
            thumb_dir = temp_dir / "thumbs"
            with patch.object(image, "DISPLAY_DIR", display_dir), \
                 patch.object(image, "THUMB_DIR", thumb_dir):
                display_src, thumb_src = image.optimize_image(source_path, "source")
                self.assertTrue(Path(display_src).exists())
                self.assertTrue(Path(thumb_src).exists())

            self.assertTrue(display_dir.exists())
            self.assertTrue(thumb_dir.exists())

            shutil.rmtree(temp_dir)


if __name__ == "__main__":
    unittest.main()

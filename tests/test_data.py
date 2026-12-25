import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import processor.data as data


class TestData(unittest.TestCase):
    def test_load_existing_data_missing_file(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = Path(tmpdir) / "data.json"
            with patch.object(data, "DATA_FILE", data_file):
                self.assertEqual(data.load_existing_data(), {"generated_at": "", "media": []})

    def test_save_and_load_data(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            data_file = Path(tmpdir) / "data.json"
            with patch.object(data, "DATA_FILE", data_file):
                sample = {"generated_at": "", "media": [{"id": "one"}]}
                data.save_data(sample)

                loaded = data.load_existing_data()
                self.assertIn("generated_at", loaded)
                self.assertEqual(loaded["media"], [{"id": "one"}])

    def test_load_narrative(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            narrative_file = Path(tmpdir) / "narrative.txt"
            with patch.object(data, "NARRATIVE_FILE", narrative_file):
                narrative_file.write_text("Hello\nWorld", encoding="utf-8")
                self.assertEqual(data.load_narrative(), "Hello\nWorld")


if __name__ == "__main__":
    unittest.main()

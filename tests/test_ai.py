import unittest

from processor.ai import find_city_section


class TestAi(unittest.TestCase):
    def test_find_city_section_returns_city_block(self):
        narrative = (
            "AMSTERDAM\n"
            "Canals and bicycles.\n"
            "\n"
            "UTRECHT\n"
            "Beautiful old town.\n"
        )
        result = find_city_section(narrative, "Utrecht")
        self.assertIn("UTRECHT", result)
        self.assertIn("Beautiful old town", result)
        self.assertNotIn("Canals and bicycles", result)

    def test_find_city_section_returns_full_narrative_when_no_city(self):
        narrative = "AMSTERDAM\nCanals and bicycles.\n"
        result = find_city_section(narrative, "Delft")
        self.assertEqual(result, narrative)


if __name__ == "__main__":
    unittest.main()

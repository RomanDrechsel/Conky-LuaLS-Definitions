import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFINITIONS = ROOT / "definitions"


class DefinitionTests(unittest.TestCase):

    def test_definitions_directory_exists(self):
        """Check that the definitions directory exists."""
        self.assertTrue(DEFINITIONS.is_dir())

    def test_metadata_header(self):
        """Validate the metadata headers of generated Lua files."""
        files = list(DEFINITIONS.rglob("*.lua"))

        if not files:
            self.skipTest("No generated Lua definitions available.")

        for path in files:
            with self.subTest(path=path):
                content = path.read_text(encoding="utf-8")
                self.assertIn("---@meta", content)


if __name__ == "__main__":
    unittest.main()

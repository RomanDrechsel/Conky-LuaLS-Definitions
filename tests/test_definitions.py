# SPDX-License-Identifier: GPL-3.0-only
"""Structural checks for editor-only metadata files."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class DefinitionTests(unittest.TestCase):
    def test_metadata_files_exist(self):
        self.assertTrue(list((ROOT / "definitions").rglob("*.lua")))

    def test_metadata_header(self):
        for path in (ROOT / "definitions").rglob("*.lua"):
            with self.subTest(path=path.name):
                self.assertEqual(path.read_text(encoding="utf-8").splitlines()[0], "---@meta")


if __name__ == "__main__":
    unittest.main()

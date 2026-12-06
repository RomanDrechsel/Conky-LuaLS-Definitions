# SPDX-License-Identifier: GPL-3.0-only
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from generators.conky import generate

# Minimal synthetic example of upstream documentation layout.
DOC = '''values:
  - name: conky_window
    desc: |-
      | Key | Value |
      | width | Width |
      | height | Height |
      | pixel_size.x | Pixels |
      | pixel_size.y | Pixels |
      | scale | Scale |
  - name: conky_parse(string)
    desc: Expression
  - name: conky_surface()
    desc: Surface
  - name: conky_info
    desc: |-
      | update_interval | Seconds |
  - name: conky_version
    desc: Version
'''


class CoreTests(unittest.TestCase):
    def test_documentation(self):
        code, report = generate(DOC)
        self.assertIn('---@type ConkyWindow|nil', code)
        self.assertIn('---@field pixel_size ConkyPixelSize', code)
        self.assertIn('---@return cairo_surface_t|nil', code)
        self.assertIn('---@field update_interval number', code)
        self.assertNotIn('---@field drawable', code)
        self.assertEqual(report['unsupported_symbols'], [])
        self.assertEqual(report['mode'], 'documentation-filtered')

    def test_legacy_baseline(self):
        code, report = generate()
        self.assertIn('conky_window = nil', code)
        self.assertIn('---@field drawable userdata|nil', code)
        self.assertNotIn('conky_surface()', code)
        self.assertNotIn('ConkyPixelSize', code)
        self.assertEqual(report['mode'], 'legacy-baseline')

    def test_unknown_entries_reported(self):
        _, report = generate(DOC.replace('| scale | Scale |', '| unknown | Field |') + '  - name: conky_unknown()\n    desc: Unknown\n')
        self.assertEqual(report['unsupported_symbols'], ['conky_unknown'])
        self.assertEqual(report['unsupported_window_fields'], ['unknown'])

    def test_invalid_documentation(self):
        with self.assertRaises(ValueError):
            generate('values: []')

    def test_deterministic(self):
        self.assertEqual(generate(DOC), generate(DOC))

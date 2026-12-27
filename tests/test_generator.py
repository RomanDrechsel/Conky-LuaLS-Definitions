# SPDX-License-Identifier: GPL-3.0-only
import sys
import unittest
import tempfile
import subprocess
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from generators.cairo import generate

# Synthetic declarations covering tolua conventions, not an upstream source copy.
FIXTURE = '''
$#include "example.h"
typedef struct _context cairo_t;
typedef enum { CAIRO_EXAMPLE_FIRST, CAIRO_EXAMPLE_SECOND = 2 } cairo_example_t;
typedef struct {
    double x_advance;
    static tolua_outside cairo_example_extents_t* make_extents @ create();
    static tolua_outside void free_extents @ destroy(cairo_example_extents_t *pointer);
} cairo_example_extents_t;
void cairo_example_move(cairo_t *cr, double x, double y);
const char *cairo_example_name(cairo_t *cr);
void cairo_example_extents(cairo_t *cr, cairo_example_extents_t *extents);
void cairo_example_output(cairo_t *cr, double *value);
'''


class GeneratorTests(unittest.TestCase):
    def test_signatures(self):
        code, warnings, count = generate([('cairo.pkg', FIXTURE)])
        self.assertEqual(count, 3)
        self.assertIn('---@class cairo_t: userdata', code)
        self.assertIn('---@field x_advance number', code)
        self.assertIn('function cairo_example_extents_t:create() end', code)
        self.assertIn('function cairo_example_extents_t:destroy(pointer) end', code)
        self.assertIn('---@return string', code)
        self.assertIn('---@param extents cairo_example_extents_t', code)
        self.assertIn('---@alias cairo_example_t integer', code)
        self.assertIn('CAIRO_EXAMPLE_SECOND = 0', code)
        self.assertNotIn('function cairo_example_output', code)
        self.assertEqual(len(warnings), 1)

    def test_deterministic(self):
        self.assertEqual(generate([('cairo.pkg', FIXTURE)]), generate([('cairo.pkg', FIXTURE)]))

    def test_cli_and_strict(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'lua').mkdir()
            (root / 'lua/cairo.pkg').write_text(FIXTURE)
            output = root / 'out'
            args = [sys.executable, str(ROOT / 'scripts/generate.py'), '--source', str(root), '--output', str(output)]
            subprocess.run(args, check=True, capture_output=True)
            before = (output / 'cairo.d.lua').read_bytes()
            core_before = (output / 'conky.d.lua').read_bytes()
            self.assertIn(b'conky_window = nil', core_before)
            report = json.loads((output / 'generation-report.json').read_text())
            self.assertEqual(report['functions'], 3)
            self.assertEqual(report['core']['mode'], 'legacy-baseline')
            self.assertEqual(len(report['skipped']), 1)
            self.assertNotEqual(subprocess.run(args + ['--strict'], capture_output=True).returncode, 0)
            self.assertEqual(before, (output / 'cairo.d.lua').read_bytes())
            self.assertEqual(core_before, (output / 'conky.d.lua').read_bytes())

    def test_strict_documented_core(self):
        from test_core import DOC
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'lua').mkdir()
            (root / 'doc').mkdir()
            (root / 'lua/cairo.pkg').write_text(FIXTURE.replace('void cairo_example_output(cairo_t *cr, double *value);', ''))
            (root / 'doc/lua.yaml').write_text(DOC)
            output = root / 'out'
            args = [sys.executable, str(ROOT / 'scripts/generate.py'), '--source', str(root), '--output', str(output), '--strict']
            subprocess.run(args, check=True, capture_output=True)
            before = (output / 'conky.d.lua').read_bytes()
            self.assertIn(b'function conky_surface() end', before)
            report = json.loads((output / 'generation-report.json').read_text())
            self.assertEqual(report['core']['mode'], 'documentation-filtered')
            self.assertIn('documentation_sha256', report['core'])
            (root / 'doc/lua.yaml').write_text(DOC + '  - name: conky_unknown()\n    desc: Unknown\n')
            self.assertNotEqual(subprocess.run(args, capture_output=True).returncode, 0)
            self.assertEqual(before, (output / 'conky.d.lua').read_bytes())

    def test_cli_mouse_serializer(self):
        from test_core import DOC, MOUSE
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for name in ('lua', 'doc', 'src'):
                (root / name).mkdir()
            (root / 'lua/cairo.pkg').write_text(FIXTURE.replace('void cairo_example_output(cairo_t *cr, double *value);', ''))
            (root / 'doc/lua.yaml').write_text(DOC)
            source = root / 'src/mouse-events.cc'
            source.write_text(MOUSE)
            output = root / 'out'
            args = [sys.executable, str(ROOT / 'scripts/generate.py'), '--source', str(root), '--output', str(output), '--strict']
            subprocess.run(args, check=True, capture_output=True)
            before = (output / 'conky.d.lua').read_bytes()
            cairo_before = (output / 'cairo.d.lua').read_bytes()
            self.assertIn(b'ConkyMouseEvent', before)
            report = json.loads((output / 'generation-report.json').read_text())
            self.assertEqual(report['core']['mouse_events'], 'source-verified')
            self.assertIn('mouse_source_sha256', report['core'])
            source.write_text(MOUSE.replace('mouse_scroll', 'button_scroll'))
            self.assertNotEqual(subprocess.run(args, capture_output=True).returncode, 0)
            self.assertEqual(before, (output / 'conky.d.lua').read_bytes())
            self.assertEqual(cairo_before, (output / 'cairo.d.lua').read_bytes())


if __name__ == '__main__':
    unittest.main()

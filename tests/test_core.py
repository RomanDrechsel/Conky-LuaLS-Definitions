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


# Synthetic serializer matching the recognized upstream API layout.
MOUSE = """#ifdef BUILD_MOUSE_EVENTS
void push_table_value(lua_State *L, std::string key, mouse_event_t type) {
 lua_pushstring(L, "button_down"); lua_pushstring(L, "button_up");
 lua_pushstring(L, "mouse_scroll"); lua_pushstring(L, "mouse_move");
 lua_pushstring(L, "mouse_enter"); lua_pushstring(L, "mouse_leave");
}
void push_table_value(lua_State *L, std::string key, mouse_button_t button) {
 lua_pushstring(L, "left"); lua_pushstring(L, "right");
 lua_pushstring(L, "middle"); lua_pushstring(L, "back"); lua_pushstring(L, "forward");
}
void push_table_value(lua_State *L, std::string key, scroll_direction_t direction) {
 lua_pushstring(L, "up"); lua_pushstring(L, "down");
 lua_pushstring(L, "left"); lua_pushstring(L, "right");
}
const std::array<std::string, 6> mod_names = {{
 "shift", "control", "alt", "super", "caps_lock", "num_lock"
}};
void serialize(lua_State *L) {
 push_table_value(L, "type", type);
 push_table_value(L, "time", time);
 push_table_value(L, "x", x); push_table_value(L, "y", y);
 push_table_value(L, "x_abs", x); push_table_value(L, "y_abs", y);
 push_table_value(L, "button", button); push_table_value(L, "button_code", code);
 push_table_value(L, "direction", direction);
 lua_pushstring(L, "mods");
}
#endif
"""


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

    def test_mouse_serializer(self):
        code, report = generate(DOC, MOUSE)
        self.assertEqual(report['mouse_events'], 'source-verified')
        self.assertIn('---@class ConkyMouseEvent', code)
        self.assertIn('---@field alt? boolean', code)
        self.assertIn('"mouse_scroll"', code)
        self.assertNotIn('"button_scroll"', code)
        self.assertNotIn('scroll_delta', code)
        self.assertIn('---@alias ConkyMouseHook fun(event: ConkyMouseEvent): boolean', code)

    def test_mouse_unavailable(self):
        code, report = generate(DOC)
        self.assertEqual(report['mouse_events'], 'unavailable')
        self.assertNotIn('ConkyMouseEvent', code)

    def test_mouse_changed_serializer(self):
        for source in (MOUSE.replace('mouse_scroll', 'button_scroll'), MOUSE.replace('"x_abs"', '"unknown"'), MOUSE.replace('"alt"', '"unknown"')):
            code, report = generate(DOC, source)
            self.assertEqual(report['mouse_events'], 'unsupported-serializer')
            self.assertNotIn('ConkyMouseEvent', code)

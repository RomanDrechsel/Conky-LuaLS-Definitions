# SPDX-License-Identifier: GPL-3.0-only
"""Generate curated core API types, gated by the selected Conky documentation."""
import re

STRINGS = {
    'conky_build_arch': 'Architecture of the Conky build.',
    'conky_build_info': 'Build information for this Conky instance.',
    'conky_config': 'Path to the active configuration.',
    'conky_version': 'Conky version string.',
}
FUNCTIONS = {
    'conky_parse': '''---Evaluate a Conky text expression.
---@param expression string
---@return string
function conky_parse(expression) end''',
    'conky_set_update_interval': '''---Set the update interval in seconds.
---@param interval number
function conky_set_update_interval(interval) end''',
    'conky_surface': '''---Get the current drawing surface. Do not retain it across draw cycles.
---@return cairo_surface_t|nil
function conky_surface() end''',
}
WINDOW_FIELDS = {
    'width': ('number', 'Window width.'),
    'height': ('number', 'Window height.'),
    'border_inner_margin': ('integer', 'Inner border margin.'),
    'border_outer_margin': ('integer', 'Outer border margin.'),
    'border_width': ('integer', 'Border width.'),
    'text_start_x': ('number', 'Text origin X.'),
    'text_start_y': ('number', 'Text origin Y.'),
    'text_width': ('number', 'Text region width.'),
    'text_height': ('number', 'Text region height.'),
    'display': ('userdata|nil', 'X11 display handle, when available.'),
    'drawable': ('userdata|nil', 'X11 drawable handle, when available.'),
    'visual': ('userdata|nil', 'X11 visual handle, when available.'),
    'scale': ('number', 'Device scaling factor.'),
}
BASELINE_FIELDS = set(WINDOW_FIELDS) - {'scale'}
BASELINE_NAMES = set(STRINGS) | {'conky_info', 'conky_window', 'conky_parse', 'conky_set_update_interval'}
KNOWN_NAMES = BASELINE_NAMES | {'conky_surface'}


def documented_entries(source):
    """Recognize the upstream block-list layout, not arbitrary YAML syntax."""
    matches = list(re.finditer(r'^ *-\s+name:\s*[\"\']?([^\r\n]+)', source, re.M))
    entries = {}
    for i, match in enumerate(matches):
        name = match[1].strip().strip('\"\'').split('(', 1)[0].strip()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(source)
        if re.fullmatch(r'conky_\w+', name):
            entries[name] = source[match.end():end]
    return entries


def documented_fields(entry):
    return set(re.findall(r'^\s*\|\s*`?([\w.]+)`?\s*\|', entry, re.M)) - {'Key', 'Value', 'key', 'value'}


MOUSE_FIELDS = {
    'type': ('ConkyMouseEventType', 'Kind of event.'),
    'time': ('integer', 'Milliseconds since the Unix epoch.'),
    'x': ('number', 'Window-relative X coordinate.'),
    'y': ('number', 'Window-relative Y coordinate.'),
    'x_abs': ('number', 'Display-relative X coordinate.'),
    'y_abs': ('number', 'Display-relative Y coordinate.'),
    'button?': ('ConkyMouseButton', 'Recognized button name.'),
    'button_code?': ('integer', 'Numeric button code.'),
    'direction?': ('ConkyMouseScrollDirection', 'Scroll direction.'),
    'mods?': ('ConkyMouseModifiers', 'Keyboard modifier state, when provided.'),
}
MOUSE_ENUMS = {
    'mouse_event_t': ('ConkyMouseEventType', ('button_down', 'button_up', 'mouse_scroll', 'mouse_move', 'mouse_enter', 'mouse_leave')),
    'mouse_button_t': ('ConkyMouseButton', ('left', 'right', 'middle', 'back', 'forward')),
    'scroll_direction_t': ('ConkyMouseScrollDirection', ('up', 'down', 'left', 'right')),
}
MOUSE_MODIFIERS = ('shift', 'control', 'alt', 'super', 'caps_lock', 'num_lock')


def generate_mouse(source):
    """Recognize the upstream Lua event serializer, not the mouse hook name."""
    if source is None or 'BUILD_MOUSE_EVENTS' not in source:
        return None, 'unavailable'
    fields = set(re.findall(r'push_table_value\s*\(\s*L\s*,\s*"(\w+)"', source))
    if re.search(r'lua_pushstring\s*\(\s*L\s*,\s*"mods"', source):
        fields.add('mods')
    if fields != {field.rstrip('?') for field in MOUSE_FIELDS}:
        return None, 'unsupported-serializer'
    lines = ['---Mouse API requires a Conky build with BUILD_MOUSE_EVENTS.',
             '---See [Conky mouse events](https://github.com/brndnmtthws/conky/wiki/Lua:-Mouse-Events).']
    for native, (alias, expected) in MOUSE_ENUMS.items():
        match = re.search(r'void\s+push_table_value\s*\([^)]*\b' + native + r'\s+\w+\s*\)\s*\{(.*?)\n\}', source, re.S)
        if not match or set(re.findall(r'lua_pushstring\s*\(\s*L\s*,\s*"(\w+)"', match[1])) != set(expected):
            return None, 'unsupported-serializer'
        lines.append('---@alias ' + alias + ' ' + '|'.join('"' + value + '"' for value in expected))
    modifiers = re.search(r'\bmod_names\s*=\s*\{(.*?)\};', source, re.S)
    if not modifiers or set(re.findall(r'"(\w+)"', modifiers[1])) != set(MOUSE_MODIFIERS):
        return None, 'unsupported-serializer'
    lines.extend(['', '---@class ConkyMouseModifiers'])
    lines.extend(f'---@field {name}? boolean' for name in MOUSE_MODIFIERS)
    lines.extend(['', '---@class ConkyMouseEvent'])
    lines.extend(f'---@field {name} {kind} # {description}' for name, (kind, description) in MOUSE_FIELDS.items())
    lines.extend(['', '---Return true to consume a supported event.', '---@alias ConkyMouseHook fun(event: ConkyMouseEvent): boolean'])
    return '\n'.join(lines), 'source-verified'


def generate(source=None, mouse_source=None):
    """Return metadata and a report. Types are maintained explicitly, never guessed."""
    if source is None:
        names = BASELINE_NAMES
        window_fields = BASELINE_FIELDS
        info_fields = {'update_interval'}
        mode = 'legacy-baseline'
    else:
        entries = documented_entries(source)
        names = set(entries)
        if not {'conky_window', 'conky_parse'} <= names:
            raise ValueError('Unrecognized core API documentation layout')
        window_fields = documented_fields(entries['conky_window'])
        if not {'width', 'height'} <= window_fields:
            raise ValueError('Unrecognized conky_window field table')
        info_fields = documented_fields(entries.get('conky_info', ''))
        mode = 'documentation-filtered'
    sections = ['---@meta\n-- Generated editor metadata. Never require this file at runtime.']
    for name, description in STRINGS.items():
        if name in names:
            sections.append(f'---{description}\n---@type string\n{name} = ""')
    if 'conky_info' in names:
        lines = ['---@class ConkyInfo']
        if 'update_interval' in info_fields:
            lines.append('---@field update_interval number # Update interval in seconds.')
        initializer = '{ update_interval = 0 }' if 'update_interval' in info_fields else '{}'
        lines.extend(['---@type ConkyInfo', f'conky_info = {initializer}'])
        sections.append('\n'.join(lines))
    if 'conky_window' in names:
        pixels = [axis for axis in ('x', 'y') if f'pixel_size.{axis}' in window_fields]
        if pixels:
            sections.append('\n'.join(['---@class ConkyPixelSize'] + [f'---@field {axis} integer' for axis in pixels]))
        lines = ['---@class ConkyWindow']
        for field, (kind, description) in WINDOW_FIELDS.items():
            if field in window_fields:
                lines.append(f'---@field {field} {kind} # {description}')
        if pixels:
            lines.append('---@field pixel_size ConkyPixelSize # Physical window dimensions.')
        lines.extend(['---Window information; absent without an active GUI output.', '---@type ConkyWindow|nil', 'conky_window = nil'])
        sections.append('\n'.join(lines))
    for name, definition in FUNCTIONS.items():
        if name in names:
            sections.append(definition)
    mouse_code, mouse_status = generate_mouse(mouse_source)
    if mouse_code:
        sections.append(mouse_code)
    report = {
        'mouse_events': mouse_status,
        'mode': mode,
        'symbols': sorted(names & KNOWN_NAMES),
        'unsupported_symbols': sorted(names - KNOWN_NAMES),
        'unsupported_window_fields': sorted(window_fields - set(WINDOW_FIELDS) - {'pixel_size.x', 'pixel_size.y'}),
        'unsupported_info_fields': sorted(info_fields - {'update_interval'}),
    }
    return '\n\n'.join(sections) + '\n', report

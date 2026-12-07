# SPDX-License-Identifier: GPL-3.0-only
"""Conservative parser for tolua-style Cairo package declarations."""
import re
from collections import defaultdict

IDENT = r'[A-Za-z_]\w*'
RESERVED = set('and break do else elseif end false for function goto if in local nil not or repeat return then true until while'.split())


def clean(source):
    source = re.sub(r'/\*.*?\*/', '', source, flags=re.S)
    source = re.sub(r'//[^\n]*', '', source)
    return re.sub(r'^\s*(?:\$|#)[^\n]*', '', source, flags=re.M)


def split_top(source, delimiter=';'):
    """Split declarations without splitting nested structures or arguments."""
    depth = 0
    start = 0
    for i, char in enumerate(source):
        if char in '({[':
            depth += 1
        elif char in ')}]':
            depth -= 1
        elif char == delimiter and depth == 0:
            yield source[start:i].strip()
            start = i + 1
    if source[start:].strip():
        yield source[start:].strip()


def convert_type(raw, aliases):
    raw = re.sub(r'\b(?:const|volatile|static|tolua_outside|tolua_own|tolua_readonly|struct|enum)\b', '', raw)
    raw = ' '.join(raw.replace('*', ' * ').split())
    base = raw.replace('*', '').strip()
    pointers = raw.count('*')
    if base == 'char' and pointers == 1:
        return 'string'
    if base == 'void' and pointers == 0:
        return None
    if base == 'void' and pointers == 1:
        return 'userdata'
    if base in aliases:
        if pointers > 1:
            raise ValueError('pointer-to-pointer')
        if pointers and aliases[base] == 'integer':
            raise ValueError('enum output pointer')
        return base
    if pointers:
        raise ValueError('unverified pointer or output parameter: ' + raw)
    if base in ('double', 'float', 'long double'):
        return 'number'
    if base == 'bool':
        return 'boolean'
    if base in ('cairo_bool_t', 'size_t', 'ssize_t', 'uint32_t', 'uint64_t', 'int64_t', 'int32_t') or re.fullmatch(r'(?:(?:unsigned|signed|long|short|int|char)\s*)+', base):
        return 'integer'
    raise ValueError('unknown type: ' + raw)


def named(raw):
    # tolua declarations may wrap between a type and its name.
    raw = ' '.join(raw.split())
    match = re.fullmatch(r'(.+?)([A-Za-z_]\w*)', raw)
    if not match or not match[1].strip():
        raise ValueError('unnamed declaration: ' + raw)
    return match[1].strip(), match[2]


def signature(decl, aliases, owner=None):
    match = re.fullmatch(r'(.+?)\s*\b(' + IDENT + r')(?:\s*@\s*(' + IDENT + r'))?\s*\((.*)\)', decl, re.S)
    if not match:
        raise ValueError('unsupported function declaration')
    raw, cname, rename, args = match.groups()
    name = rename or cname
    if name in RESERVED:
        raise ValueError('reserved Lua name')
    result = convert_type(raw, aliases)
    params = []
    if args.strip() not in ('', 'void'):
        for item in split_top(args, ','):
            if '=' in item or '[' in item or '(' in item:
                raise ValueError('default, array or callback argument')
            kind, param = named(item)
            if param in RESERVED or param == 'self':
                param += '_'
            params.append((param, convert_type(kind, aliases)))
    # tolua static helper functions are called with the class table as receiver.
    full_name = f'{owner}:{name}' if owner else name
    lines = [f'--- Binding for `{cname}`.']
    lines.extend(f'---@param {param} {kind}' for param, kind in params)
    if result:
        lines.append(f'---@return {result}')
    lines.append(f'function {full_name}({", ".join(p for p, _ in params)}) end')
    return full_name, '\n'.join(lines)


def generate(sources):
    """Return metadata and diagnostics; unsupported signatures are never guessed."""
    declarations = [(name, d) for name, text in sources for d in split_top(clean(text))]
    aliases = {'cairo_bool_t': 'integer'}
    structures = {}
    enums = {}
    warnings = []
    functions = {}
    constants = set()
    pending = []
    for file, decl in declarations:
        match = re.fullmatch(r'typedef\s+(struct|enum|union)\s*(?:\w+\s*)?\{(.*)\}\s*(' + IDENT + r')', decl, re.S)
        opaque = re.fullmatch(r'typedef\s+struct\s+(\w+)\s+(\w+)', decl)
        if match:
            kind, body, name = match.groups()
            aliases[name] = 'integer' if kind == 'enum' else 'userdata'
            if kind == 'enum':
                enums[name] = body
            elif kind == 'struct':
                structures[name] = (file, body)
            else:
                warnings.append((file, decl, 'union not supported'))
        elif opaque:
            tag, name = opaque.groups()
            aliases[name] = 'userdata'
        elif re.fullmatch(r'typedef\s+(?:unsigned\s+)?int\s+cairo_bool_t', decl):
            pass
        else:
            pending.append((file, decl))
    sections = ['---@meta', '-- Generated editor metadata. Never require this file at runtime.']
    for name in sorted(aliases):
        if name in enums or aliases[name] == 'integer':
            sections.append(f'---@alias {name} integer')
        else:
            lines = [f'---@class {name}: userdata']
            methods = []
            if name in structures:
                file, body = structures[name]
                for member in split_top(body):
                    try:
                        if '(' in member:
                            key, method = signature(member, aliases, name)
                            methods.append(method)
                        else:
                            raw, field = named(member)
                            lines.append(f'---@field {field} {convert_type(raw, aliases)}')
                    except ValueError as exc:
                        warnings.append((file, member, str(exc)))
                lines.append(f'{name} = {{}}')
            sections.append('\n'.join(lines))
            sections.extend(methods)
    for name, body in sorted(enums.items()):
        for item in split_top(body, ','):
            match = re.match(r'^(' + IDENT + r')\b', item)
            if match:
                constant = match[1]
                if constant not in constants:
                    sections.append(f'---@type {name}\n{constant} = 0')
                    constants.add(constant)
    for file, decl in pending:
        try:
            key, code = signature(decl, aliases)
            if key in functions and functions[key] != code:
                raise ValueError('conflicting signature; review overload')
            functions[key] = code
        except ValueError as exc:
            warnings.append((file, decl, str(exc)))
    sections.extend(functions[key] for key in sorted(functions))
    return '\n\n'.join(sections) + '\n', warnings, len(functions)

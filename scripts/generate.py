# SPDX-License-Identifier: GPL-3.0-only
"""Generate LuaLS metadata from a local Conky checkout or explicit Git ref."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
from generators.cairo import generate
from generators.conky import generate as generate_conky

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = 'https://github.com/brndnmtthws/conky.git'


def run(source, output, strict):
    packages = sorted((source / 'lua').glob('cairo*.pkg'))
    if not any(path.name == 'cairo.pkg' for path in packages):
        raise SystemExit('Missing lua/cairo.pkg in the selected source tree')
    inputs = [(p.name, p.read_text(encoding='utf-8')) for p in packages]
    code, warnings, count = generate(inputs)
    if not count:
        raise SystemExit('No global functions recognized; refusing to replace definitions')
    documentation = source / 'doc/lua.yaml'
    doc_text = documentation.read_text(encoding='utf-8') if documentation.is_file() else None
    mouse_path = source / 'src/mouse-events.cc'
    mouse_text = mouse_path.read_text(encoding='utf-8') if mouse_path.is_file() else None
    try:
        core_code, core_report = generate_conky(doc_text, mouse_text)
    except ValueError as exc:
        raise SystemExit(f'Core API generation failed: {exc}') from exc
    if doc_text is not None:
        core_report['documentation_sha256'] = hashlib.sha256(doc_text.encode()).hexdigest()
    else:
        print('Warning: doc/lua.yaml missing; using unverified legacy core API baseline.')
    if mouse_text is not None:
        core_report['mouse_source_sha256'] = hashlib.sha256(mouse_text.encode()).hexdigest()
    core_warnings = sum(len(core_report[key]) for key in ('unsupported_symbols', 'unsupported_window_fields', 'unsupported_info_fields'))
    if core_report['mouse_events'] == 'unsupported-serializer':
        core_warnings += 1
    revision = subprocess.run(['git', '-C', str(source), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip() or None
    report = {'revision': revision, 'inputs': {name: hashlib.sha256(text.encode()).hexdigest() for name, text in inputs}, 'functions': count, 'skipped': [{'file': f, 'declaration': d, 'reason': r} for f, d, r in warnings]}
    report['core'] = core_report
    output.mkdir(parents=True, exist_ok=True)
    (output / 'generation-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    if strict and (warnings or core_warnings or doc_text is None):
        raise SystemExit('Strict generation rejected incomplete metadata; see generation-report.json')
    (output / 'cairo.d.lua').write_text(code, encoding='utf-8')
    (output / 'conky.d.lua').write_text(core_code, encoding='utf-8')
    print(f'Generated {len(core_report["symbols"])} core symbols; {core_warnings} unsupported core entries.')
    print(f'Generated {count} global functions; skipped {len(warnings)} declarations. Review the report.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--source', type=Path, help='Local Conky source directory')
    group.add_argument('--ref', help='Upstream branch, tag or commit')
    group.add_argument('--latest', action='store_true', help='Upstream main branch (not latest stable release)')
    parser.add_argument('--output', type=Path, default=ROOT / 'definitions')
    parser.add_argument('--strict', action='store_true', help='Do not replace Lua metadata if declarations were skipped')
    args = parser.parse_args()
    if args.source:
        run(args.source.resolve(), args.output, args.strict)
    else:
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp)
            subprocess.run(['git', 'init', '-q', str(source)], check=True)
            subprocess.run(['git', '-C', str(source), 'fetch', '--depth=1', UPSTREAM, '--', args.ref or 'main'], check=True)
            subprocess.run(['git', '-C', str(source), 'checkout', '--detach', 'FETCH_HEAD'], check=True)
            run(source, args.output, args.strict)


if __name__ == '__main__':
    main()

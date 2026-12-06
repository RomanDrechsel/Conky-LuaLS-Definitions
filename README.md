# Conky LuaLS Definitions

[Deutsch](README.de.md) | [GPL-3.0-only](LICENSE)

Editor-only Lua Language Server metadata for Conky's Cairo bindings. The Python generator reads the binding declarations, not the native Cairo headers.

## Status

Experimental generator. The bundled `definitions/cairo.lua` is the original minimal starter file; generate version-specific metadata before use. The parser is tested with synthetic fixtures, not a complete upstream checkout. Conky core globals, complete tolua semantics and LuaLS diagnostic integration are not implemented yet.

## Generate

Requirements: Python 3.9+ and Git. No pip dependencies.

```bash
# Use the exact source tree used to build Conky.
python3 scripts/generate.py --source /path/to/conky
# Or fetch a specific upstream ref (requires network access).
python3 scripts/generate.py --ref main
# Track the development branch, not the latest stable release.
python3 scripts/generate.py --latest
```

Use `--ref` with an actual release tag or commit for reproducible results. `--output /path/to/metadata` changes the destination. `--strict` refuses to replace the Lua file if unsupported declarations are detected. The JSON report is still written. A local source directory need not be a Git checkout; its input hashes identify the source files.

The generator reads `lua/cairo*.pkg`, writes `cairo.lua` and `generation-report.json`, and records the source revision, hashes, function count and unsupported declarations. Review the report before committing generated files. It does not evaluate arbitrary C declarations or preprocess build flags. All matched packages are included regardless of build options; remove unavailable bindings from the metadata for your build as necessary.

Supported: opaque typedefs, simple structures, enum constants, scalar types, basic function signatures and tolua static helpers with `@` renames. Enum constants use placeholder values because metadata must never run. Unknown types, callbacks, arrays, primitive output pointers, conflicting signatures and complex declarations are conservatively skipped. Build-specific patches (including special dash handling), typedef chains and unusual tolua semantics require further review. The output is not a guaranteed complete or exact binding API. No native header fallback is used.

## Use with LuaLS

Add to your project's `.luarc.json` (merge with existing settings):

```json
{
    "workspace.library": ["../conky-luals-definitions/definitions"]
}
```

Use the Lua Language Server extension in VS Code or VSCodium. Never `require()` metadata files in Conky. Remove overlapping stubs from other libraries to avoid duplicate declarations.

## Automation

The Generate Cairo metadata workflow runs weekly against upstream `main` and can be dispatched with a chosen ref. It uploads generated files and the review report as a workflow artifact, without automatically committing incomplete or unreviewed output. The Validate definitions workflow runs the Python tests on pushes and pull requests.

```bash
python3 -m unittest discover -s tests -v
```

## Layout

- `scripts/generate.py`: command-line interface, source selection and provenance.
- `scripts/generators/cairo.py`: binding parser and LuaLS renderer.
- `definitions/`: editor-only metadata.
- `tests/`: synthetic parser and CLI tests.
- `.github/workflows/`: validation and scheduled generation.

## License

Original project code is GPL-3.0-only. See LICENSE. Conky and Cairo are independent upstream projects. Review the licenses and required notices of upstream input before publishing generated metadata. No upstream source files are included here.

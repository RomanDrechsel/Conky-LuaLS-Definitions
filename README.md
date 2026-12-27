# Conky LuaLS Definitions

[Deutsch](README.de.md) | [GPL-3.0-only](LICENSE)

Editor-only type definitions for the Lua Language Server (LuaLS) and Conky's core API and Cairo bindings. The Python generator reads Conky's binding declarations rather than the native Cairo headers. The resulting metadata provides a foundation for code completion, parameter hints and type checking in VS Code and VSCodium.

## Status and scope

This is an experimental generator, not a complete binding library. Generate and review version-specific metadata before using it. Documented core globals (including `conky_window` and `conky_parse`) are supported. Full tolua semantics and LuaLS diagnostic integration are not implemented yet. The parser has been tested with synthetic fixtures, not a complete upstream checkout.

## 1. Requirements

- Python 3.9 or newer and Git, including for local generation.
- Internet access when fetching Conky or this repository; local generation does not require network access.
- Lua Language Server extension in VS Code or VSCodium for editor integration.

No pip packages, root privileges or Conky compilation are needed for generation. On Arch Linux or Manjaro, install missing prerequisites with `sudo pacman -S --needed python git`.

## 2. Download the project

Clone this repository into a directory next to your Lua project:

```bash
git clone https://github.com/RomanDrechsel/Conky-LuaLS-Definitions.git
cd Conky-LuaLS-Definitions
```

Alternatively, download and extract the repository ZIP and open a terminal in its root directory. All relative command examples below assume that directory.

```bash
python3 --version
git --version
python3 scripts/generate.py --help
```

### Optional: Download pre-generated definitions

If a suitable release is available on the [Releases page](https://github.com/RomanDrechsel/Conky-LuaLS-Definitions/releases), you can download `cairo.d.lua` and `conky.d.lua`, or `cairo-luals-definitions.zip` instead of running the generator. Check the release information for compatibility with your Conky version. Extract or copy both Lua files into a local definitions directory and configure LuaLS as described in section 5. The generator is not required for this option.

## 3. Generate definitions

Choose **one** of the following source options.

### A. Use your existing Conky source (recommended)

Use the exact source tree from which your installed Conky was built, including any local changes:

```bash
conky --version
python3 scripts/generate.py --source /path/to/conky
```

Replace `/path/to/conky` with the source root, not the build directory or installed binary. The root must contain `lua/cairo.pkg`. You can also use an extracted source archive without `.git`. The generator does not automatically detect your installed Conky version.

### B. Use a specific upstream version

List available tags:

```bash
git ls-remote --tags --refs https://github.com/brndnmtthws/conky.git
```

Use an actual tag from that list or a known commit hash. For example, if the tag `v1.26.3` exists:

```bash
python3 scripts/generate.py --ref v1.26.3
```

The generator fetches the selected ref into a temporary Git repository, checks it out, generates the files and removes the temporary checkout. A fixed revision is preferable for reproducible results.

### C. Use the upstream development branch

```bash
python3 scripts/generate.py --latest
```

This is equivalent to `--ref main`. It does **not** select the latest stable release and may produce metadata for bindings unavailable in your installed Conky.

### Command-line options

| Option          | Meaning                                                                          |
| --------------- | -------------------------------------------------------------------------------- |
| `--source PATH` | Local Conky source root.                                                         |
| `--ref REF`     | Fetch a branch, tag or commit.                                                   |
| `--latest`      | Fetch upstream `main`.                                                           |
| `--output PATH` | Output directory; defaults to this repository's `definitions/`.                  |
| `--strict`      | Fail if reported unsupported declarations exist; preserve the existing Lua file. |
| `--help`        | Show command-line help.                                                          |

To inspect a new version without overwriting existing definitions:

```bash
python3 scripts/generate.py --latest --output generated
```

To require a warning-free generation according to the parser:

```bash
python3 scripts/generate.py --source /path/to/conky --strict
```

Strict mode still writes the report if global functions were recognized, but does not replace either Lua file when warnings exist. It does not guarantee completeness or semantic correctness.

## 4. Review the generated files

The default output is:

```text
definitions/
├── cairo.d.lua
├── conky.d.lua
└── generation-report.json
```

`cairo.d.lua` contains `---@meta`, types, functions and constants for the editor. It is not a runtime library. `generation-report.json` records:

| Key         | Meaning                                                                                                    |
| ----------- | ---------------------------------------------------------------------------------------------------------- |
| `revision`  | Git HEAD when available; can be null for non-Git sources. Local modifications are not represented by HEAD. |
| `inputs`    | SHA-256 hashes of the processed package texts.                                                             |
| `functions` | Number of recognized global functions (not class methods).                                                 |
| `skipped`   | Reported unsupported declarations, their source files and reasons.                                         |

Inspect the report, for example:

```bash
python3 -m json.tool definitions/generation-report.json
```

Check for required functions in `cairo.lua` and review `skipped` before using or publishing the metadata. The parser can skip declarations it cannot interpret; the report is not an exhaustive audit. If no global functions are recognized, generation fails before writing new output. Existing files may still be from a previous run.

`conky.d.lua` contains the core API types and signatures. The generator checks entries and window fields in `doc/lua.yaml` from the selected source. Types are curated explicitly; only the known block-list documentation format is recognized. Newer symbols such as `conky_surface()` and `pixel_size` are emitted only when documented. If the file is absent, a conservative, unverified legacy baseline is used; `--strict` rejects this fallback. Unrecognized documentation layouts stop generation. The report's `core` object records the mode, recognized symbols, unknown entries and the documentation SHA-256 when available. Build options are not checked.

Mouse event types are emitted when the Lua event serializer in `src/mouse-events.cc` of the selected source matches the supported layout. Use `---@param event ConkyMouseEvent` on your own mouse hook, or the `ConkyMouseHook` callback alias. The report records `core.mouse_events` and the source hash if available. Missing mouse support is allowed; an unrecognized serializer is rejected by `--strict`. Actual runtime support requires a build with `BUILD_MOUSE_EVENTS`. See the [Conky mouse API](https://github.com/brndnmtthws/conky/wiki/Lua:-Mouse-Events).

`conky_window` is typed as `ConkyWindow|nil` because it may be absent without graphical output. X11 handles are optional `userdata`.

## 5. Configure LuaLS in your own project

Example layout:

```text
Projects/
├── Conky-LuaLS-Definitions/
│   └── definitions/
│       ├── cairo.d.lua
│       └── conky.d.lua
└── Anxiety/
    ├── .luarc.json
    └── lua/
```

Create or edit `.luarc.json` in the root of your Lua project (not in the definitions repository):

```json
{
    "workspace.library": ["../Conky-LuaLS-Definitions/definitions"]
}
```

Merge this setting with existing settings and library entries rather than replacing them. An absolute path to the definitions directory also works and is useful if the repositories are not siblings. Ensure the Lua Language Server extension is enabled, open the Lua project root in your editor and reload the editor window if necessary.

Example of a type annotation that can use the generated metadata:

```lua
--- Draws a line using the current Cairo context.
---@param cr cairo_t Cairo drawing context.
function DrawLine(cr)
    cairo_move_to(cr, 10, 10)
    cairo_line_to(cr, 100, 100)
    cairo_stroke(cr)
end
```

This example assumes the generated definitions include the referenced functions. The actual implementations are supplied by Conky at runtime. **Never load the metadata via `require()`, `dofile()` or `lua_load`.** Remove overlapping handmade stubs if LuaLS reports duplicate definitions. Other Lua language servers may not honor the LuaLS-specific configuration.

[LuaLS settings documentation](https://luals.github.io/wiki/settings/#workspacelibrary).

## 6. Update definitions

If using a Git checkout of this project, back up existing definitions and review local changes with `git status` before updating the generator:

```bash
git pull --ff-only
python3 scripts/generate.py --source /path/to/conky
```

Alternatively, select a new upstream ref as described above. Compare the new files with the backup. Review the generation report. Generated files may be ignored by Git, so `git diff` may not show changes. LuaLS uses the files on disk; reload the editor if it still displays old diagnostics. Updating the generator alone does not regenerate the metadata.

## 7. Troubleshooting

| Problem                          | What to check                                                                                                                   |
| -------------------------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| `Missing lua/cairo.pkg`          | Select the Conky source root. Confirm that the chosen version contains the expected binding files.                              |
| Git fetch fails                  | Check network access and whether the requested upstream ref exists.                                                             |
| `No global functions recognized` | The package format may not be supported. Inspect the input; old output is not replaced.                                         |
| Strict mode fails                | Review `skipped` in the report. Resolve unsupported declarations or deliberately generate a partial result without strict mode. |
| `Undefined type cairo_t`         | Generate metadata, verify the library path and reload LuaLS.                                                                    |
| Undefined Cairo function         | Check whether it was generated or skipped, and whether it exists in your Conky build.                                           |
| Undefined `conky_window`         | Generate `conky.lua` and check the library path.                                                                                |
| Duplicate definitions            | Remove overlapping editor stubs or duplicate library paths.                                                                     |

## 8. Parser limitations

The generator reads `lua/cairo*.pkg` and requires `lua/cairo.pkg`. It supports opaque typedefs, simple structures, enums, scalar types, basic function signatures and simple tolua helpers with `@` renames. Enum constants use placeholder values because metadata must never execute. Unknown types, callbacks, arrays, primitive output pointers, conflicting signatures and complex declarations may be skipped. Build-specific patches (including special dash handling), typedef chains and unusual tolua semantics require further review. Build flags and preprocessor conditions are not evaluated; all matched packages are included regardless of build options. No native header fallback is used. Neither a successful generation nor an empty warning list proves that the metadata exactly matches the installed Conky build.

## 9. Project layout

```text
Conky-LuaLS-Definitions/
├── definitions/             # Generated files
│   ├── cairo.d.lua
│   ├── conky.d.lua
│   └── generation-report.json
├── scripts/
│   ├── generate.py
│   ├── generators/cairo.py
│   └── generators/conky.py
├── LICENSE
├── README.md
└── README.de.md
```

## License

Original project code is GPL-3.0-only. See [LICENSE](LICENSE). Conky and Cairo are independent upstream projects. Review the licenses and required notices of upstream input before publishing generated metadata. No upstream source files are included here.

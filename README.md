# Conky LuaLS Definitions

[Deutsch](README.de.md) | [GPL-3.0-only](LICENSE)

Editor-only type definitions for the Lua Language Server (LuaLS) and Conky's Cairo bindings. The Python generator reads Conky's binding declarations rather than the native Cairo headers. The resulting metadata provides a foundation for code completion, parameter hints and type checking in VS Code and VSCodium.

## Status and scope

This is an experimental generator, not a complete binding library. The bundled `definitions/cairo.lua` initially contains only minimal starter types. Generate and review version-specific metadata before using it. Conky core globals (such as `conky_window` and `conky_parse`), full tolua semantics and LuaLS diagnostic integration are not implemented yet. The parser has been tested with synthetic fixtures, not a complete upstream checkout.

## 1. Requirements

- Python 3.9 or newer and Git, including for local generation.
- Internet access when fetching Conky or this repository; local generation does not require network access.
- Lua Language Server extension in VS Code or VSCodium for editor integration.

No pip packages, root privileges or Conky compilation are needed for generation. On Arch Linux or Manjaro, install missing prerequisites with `sudo pacman -S --needed python git`.

## 2. Download the project

Clone this repository into a directory next to your Lua project (once the GitHub repository has been published):

```bash
git clone https://github.com/RomanDrechsel/conky-luals-definitions.git
cd conky-luals-definitions
```

Alternatively, download and extract the repository ZIP and open a terminal in its root directory. All relative command examples below assume that directory.

```bash
python3 --version
git --version
python3 scripts/generate.py --help
```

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

| Option | Meaning |
| --- | --- |
| `--source PATH` | Local Conky source root. |
| `--ref REF` | Fetch a branch, tag or commit. |
| `--latest` | Fetch upstream `main`. |
| `--output PATH` | Output directory; defaults to this repository's `definitions/`. |
| `--strict` | Fail if reported unsupported declarations exist; preserve the existing Lua file. |
| `--help` | Show command-line help. |

To inspect a new version without overwriting existing definitions:

```bash
python3 scripts/generate.py --latest --output generated
```

To require a warning-free generation according to the parser:

```bash
python3 scripts/generate.py --source /path/to/conky --strict
```

Strict mode still writes the report if global functions were recognized, but does not replace `cairo.lua` when warnings exist. It does not guarantee completeness or semantic correctness.

## 4. Review the generated files

The default output is:

```text
definitions/
├── cairo.lua
└── generation-report.json
```

`cairo.lua` contains `---@meta`, types, functions and constants for the editor. It is not a runtime library. `generation-report.json` records:

| Key | Meaning |
| --- | --- |
| `revision` | Git HEAD when available; can be null for non-Git sources. Local modifications are not represented by HEAD. |
| `inputs` | SHA-256 hashes of the processed package texts. |
| `functions` | Number of recognized global functions (not class methods). |
| `skipped` | Reported unsupported declarations, their source files and reasons. |

Inspect the report, for example:

```bash
python3 -m json.tool definitions/generation-report.json
```

Check for required functions in `cairo.lua` and review `skipped` before using or publishing the metadata. The parser can skip declarations it cannot interpret; the report is not an exhaustive audit. If no global functions are recognized, generation fails before writing new output. Existing files may still be from a previous run.

## 5. Configure LuaLS in your own project

Example layout:

```text
Projects/
├── conky-luals-definitions/
│   └── definitions/
│       └── cairo.lua
└── Anxiety/
    ├── .luarc.json
    └── lua/
```

Create or edit `.luarc.json` in the root of your Lua project (not in the definitions repository):

```json
{
    "workspace.library": [
        "../conky-luals-definitions/definitions"
    ]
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

## 6. Update definitions

If using a Git checkout of this project, review local changes with `git status` before updating the generator:

```bash
git pull --ff-only
python3 scripts/generate.py --source /path/to/conky
```

Alternatively, select a new upstream ref as described above. Review the report and differences (`git diff -- definitions/`; inspect untracked reports separately). LuaLS uses the files on disk; reload the editor if it still displays old diagnostics. Updating the generator alone does not regenerate the metadata.

## 7. GitHub Actions workflows

A workflow is an automated task defined by a YAML file in `.github/workflows/`. GitHub runs its jobs on a runner (here an Ubuntu virtual machine) when a configured event occurs. These workflows use Python 3.12 and read-only repository permissions. They do not execute on your local Manjaro computer.

### Validate definitions — `validate.yml`

Runs on pushes and pull requests. It checks out the project, installs Python and runs the unit tests. Open **Actions → Validate definitions → a run → validate** to see the result and logs. A green check means the included tests passed, not that every Cairo binding has been verified.

Run the same tests locally:

```bash
python3 -m unittest discover -s tests -v
```

### Generate Cairo metadata — `generate.yml`

Runs weekly on Monday at 05:25 UTC (06:25 CET / 07:25 CEST in Germany, nominal time; runs may be delayed). Scheduled runs use the default branch and upstream Conky `main`. Manual runs allow a specific Conky ref. The job checks out this project, sets up Python 3.12, runs the tests, generates metadata into `generated/`, and uploads that directory as an artifact named `cairo-luals-definitions`.

To run it manually after pushing the workflow to the default branch:

1. Open the repository on GitHub and select **Actions**. Enable Actions if GitHub prompts you.
2. Select **Generate Cairo metadata** and click **Run workflow**.
3. Choose the project branch containing the generator and enter `main` or an actual Conky tag or commit in `conky_ref`. The project branch and the Conky ref are separate selections.
4. Click **Run workflow** again and open the resulting run.
5. After a successful run, open its summary and download **cairo-luals-definitions** from **Artifacts** (sign in to GitHub if needed).
6. Extract the archive, inspect `generation-report.json`, and copy the reviewed `cairo.lua` and report into your local `definitions/` directory. Back up or version existing definitions first.

The workflow currently does **not** use strict mode, commit files, create releases, publish an addon or update your local editor. Artifacts have a limited retention period governed by GitHub settings. To publish reviewed metadata, commit it yourself, for example:

```bash
git add definitions/cairo.lua definitions/generation-report.json
git commit -m "Update Cairo LuaLS definitions"
git push
```

The workflow files themselves require no local installation. Disable a workflow from its Actions page if you do not want scheduled execution. Repository or organization policies may restrict Actions.

Official documentation: [GitHub Actions](https://docs.github.com/en/actions), [LuaLS settings](https://luals.github.io/wiki/settings/#workspacelibrary).

## 8. Troubleshooting

| Problem | What to check |
| --- | --- |
| `Missing lua/cairo.pkg` | Select the Conky source root. Confirm that the chosen version contains the expected binding files. |
| Git fetch fails | Check network access and whether the requested upstream ref exists. |
| `No global functions recognized` | The package format may not be supported. Inspect the input; old output is not replaced. |
| Strict mode fails | Review `skipped` in the report. Resolve unsupported declarations or deliberately generate a partial result without strict mode. |
| `Undefined type cairo_t` | Generate metadata, verify the library path and reload LuaLS. |
| Undefined Cairo function | Check whether it was generated or skipped, and whether it exists in your Conky build. |
| Undefined `conky_window` | Core Conky metadata is not yet implemented. |
| Duplicate definitions | Remove overlapping editor stubs or duplicate library paths. |
| No workflow or Run workflow button | Check that Actions is enabled and the workflow exists on the default branch. The validation workflow has no manual trigger. |

## 9. Parser limitations

The generator reads `lua/cairo*.pkg` and requires `lua/cairo.pkg`. It supports opaque typedefs, simple structures, enums, scalar types, basic function signatures and simple tolua helpers with `@` renames. Enum constants use placeholder values because metadata must never execute. Unknown types, callbacks, arrays, primitive output pointers, conflicting signatures and complex declarations may be skipped. Build-specific patches (including special dash handling), typedef chains and unusual tolua semantics require further review. Build flags and preprocessor conditions are not evaluated; all matched packages are included regardless of build options. No native header fallback is used. Neither a successful generation nor an empty warning list proves that the metadata exactly matches the installed Conky build.

## 10. Project layout

```text
conky-luals-definitions/
├── .github/workflows/
│   ├── validate.yml
│   └── generate.yml
├── definitions/
│   └── cairo.lua
├── scripts/
│   ├── generate.py
│   └── generators/cairo.py
├── tests/
├── LICENSE
├── README.md
└── README.de.md
```

## License

Original project code is GPL-3.0-only. See [LICENSE](LICENSE). Conky and Cairo are independent upstream projects. Review the licenses and required notices of upstream input before publishing generated metadata. No upstream source files are included here.

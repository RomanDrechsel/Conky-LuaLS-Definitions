# Conky LuaLS Definitions

[English](README.md) | [GPL-3.0-only](LICENSE)

Typdefinitionen für den Lua Language Server und die Cairo-Bindings von Conky. Der Python-Generator verwendet die Binding-Deklarationen statt der nativen Cairo-Header.

## Entwicklungsstand

Experimenteller Generator. Die mitgelieferte `definitions/cairo.lua` ist noch die ursprüngliche minimale Beispieldatei. Erzeuge vor der Nutzung versionsspezifische Definitionen. Der Parser wurde mit synthetischen Testdaten, aber nicht mit einem vollständigen Upstream-Checkout geprüft. Conky-Kernfunktionen, vollständige tolua-Semantik und LuaLS-Diagnosetests fehlen noch.

## Definitionen generieren

Voraussetzungen: Python ab 3.9 und Git. Keine zusätzlichen Python-Pakete.

```bash
# Lokalen Conky-Quellcode verwenden.
python3 scripts/generate.py --source /pfad/zu/conky
# Gewünschten Upstream-Stand abrufen (Internet erforderlich).
python3 scripts/generate.py --ref main
# Entwicklungsbranch abrufen, nicht die neueste stabile Version.
python3 scripts/generate.py --latest
```

Für reproduzierbare Ergebnisse einen tatsächlichen Release-Tag oder Commit über `--ref` auswählen. `--output /pfad/zu/definitionen` ändert das Zielverzeichnis. `--strict` verhindert das Überschreiben der Lua-Datei, wenn nicht unterstützte Deklarationen erkannt werden. Der JSON-Bericht wird trotzdem geschrieben. Ein lokaler Quellordner muss kein Git-Repository sein; die Prüfsummen identifizieren die Eingabedateien.

Der Generator liest `lua/cairo*.pkg` und erzeugt `cairo.lua` sowie `generation-report.json`. Der Bericht enthält Revision, Prüfsummen, Funktionsanzahl und übersprungene Deklarationen. Bitte vor einem Commit prüfen. Build-Optionen und Präprozessorbedingungen werden nicht ausgewertet. Alle passenden Pakete werden einbezogen; für deinen Build nicht verfügbare Bindings müssen gegebenenfalls aus den Definitionen entfernt werden.

Unterstützt werden einfache Strukturen, opake Typen, Enums, skalare Typen, einfache Funktionssignaturen und statische tolua-Hilfsfunktionen mit `@`-Umbenennung. Enum-Konstanten enthalten Platzhalterwerte, weil Metadaten niemals ausgeführt werden dürfen. Unbekannte Typen, Callbacks, Arrays, primitive Ausgabezeiger, widersprüchliche Signaturen und komplexe Deklarationen werden konservativ übersprungen. Build-Patches (z. B. Dash-Sonderbehandlung), Typalias-Ketten und ungewöhnliche tolua-Semantik benötigen weitere Prüfung. Die Ausgabe ist keine garantiert vollständige oder exakte Binding-API.

## Einbindung in LuaLS

In der `.luarc.json` des eigenen Projekts ergänzen:

```json
{
    "workspace.library": ["../conky-luals-definitions/definitions"]
}
```

Die Lua Language Server-Erweiterung in VSCodium oder VS Code verwenden. Definitionsdateien niemals mit `require()` laden. Doppelte Definitionen aus anderen Bibliotheken entfernen.

## Automatische Aktualisierung

Der Workflow Generate Cairo metadata läuft wöchentlich für Upstream `main` und lässt sich manuell mit einer bestimmten Revision starten. Er stellt die generierten Dateien und den Prüfbericht als GitHub-Actions-Artefakt bereit. Es werden keine ungeprüften Dateien automatisch eingecheckt. Der Validierungsworkflow führt bei Pushes und Pull Requests die Python-Tests aus.

```bash
python3 -m unittest discover -s tests -v
```

## Projektstruktur

- `scripts/generate.py`: Kommandozeile, Quellcodeauswahl und Herkunftsnachweis.
- `scripts/generators/cairo.py`: Parser und LuaLS-Ausgabe.
- `definitions/`: reine Editor-Metadaten.
- `tests/`: synthetische Parser- und CLI-Tests.
- `.github/workflows/`: Validierung und regelmäßige Generierung.

## Lizenz

Der eigene Projektcode steht unter GPL-3.0-only, siehe LICENSE. Conky und Cairo sind unabhängige Projekte. Vor Veröffentlichung generierter Metadaten die Lizenzen und erforderlichen Hinweise der Upstream-Eingaben prüfen. Es werden keine Upstream-Quelldateien mitgeliefert.

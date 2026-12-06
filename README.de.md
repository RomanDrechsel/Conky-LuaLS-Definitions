# Conky LuaLS Definitions

[English](README.md) | [GPL-3.0-only](LICENSE)

Typdefinitionen für den Lua Language Server (LuaLS) und die Cairo-Bindings von Conky. Der Python-Generator verarbeitet die Binding-Deklarationen von Conky anstelle der nativen Cairo-Header. Die erzeugten Metadaten dienen als Grundlage für Autovervollständigung, Parameterhinweise und Typprüfung in VS Code und VSCodium.

## Entwicklungsstand und Umfang

Experimenteller Generator, noch keine vollständige Binding-Bibliothek. Die mitgelieferte `definitions/cairo.lua` enthält zunächst nur minimale Typdefinitionen. Erzeuge und prüfe vor der Nutzung versionsspezifische Metadaten. Conky-Kernfunktionen und globale Variablen (z. B. `conky_window` und `conky_parse`), vollständige tolua-Semantik und LuaLS-Diagnosetests fehlen noch. Der Parser wurde mit synthetischen Testdaten, aber nicht mit einem vollständigen Upstream-Checkout geprüft.

## 1. Voraussetzungen

- Python ab Version 3.9 und Git, auch bei lokaler Generierung.
- Internetzugang zum Abrufen von Conky oder diesem Repository. Lokale Generierung benötigt keinen Internetzugang.
- Lua Language Server als Erweiterung in VS Code oder VSCodium.

Keine zusätzlichen Python-Pakete, Root-Rechte oder Kompilierung von Conky erforderlich. Unter Arch Linux und Manjaro lassen sich fehlende Voraussetzungen mit `sudo pacman -S --needed python git` installieren.

## 2. Projekt herunterladen

Klone das Repository in ein Verzeichnis neben deinem Lua-Projekt, sobald es auf GitHub veröffentlicht wurde:

```bash
git clone https://github.com/RomanDrechsel/conky-luals-definitions.git
cd conky-luals-definitions
```

Alternativ kannst du die ZIP-Datei des Repositorys herunterladen, entpacken und ein Terminal im Projektverzeichnis öffnen. Alle folgenden relativen Befehle gehen von diesem Verzeichnis aus.

```bash
python3 --version
git --version
python3 scripts/generate.py --help
```

## 3. Typdefinitionen generieren

Wähle **eine** der folgenden Möglichkeiten zur Quellcodeauswahl.

### A. Vorhandenen Conky-Quellcode verwenden (empfohlen)

Verwende möglichst genau den Quellcode, aus dem dein installiertes Conky gebaut wurde, einschließlich eigener Änderungen:

```bash
conky --version
python3 scripts/generate.py --source /pfad/zu/conky
```

Ersetze `/pfad/zu/conky` durch das Quellverzeichnis, nicht das Build-Verzeichnis oder die installierte Binärdatei. Es muss `lua/cairo.pkg` enthalten. Auch ein entpacktes Quellcodearchiv ohne `.git` ist möglich. Der Generator erkennt die installierte Conky-Version nicht automatisch.

### B. Bestimmte Upstream-Version verwenden

Verfügbare Tags anzeigen:

```bash
git ls-remote --tags --refs https://github.com/brndnmtthws/conky.git
```

Verwende einen tatsächlich vorhandenen Tag aus dieser Liste oder einen bekannten Commit-Hash. Beispielsweise, falls der Tag `v1.26.3` existiert:

```bash
python3 scripts/generate.py --ref v1.26.3
```

Der Generator lädt die ausgewählte Revision in ein temporäres Git-Repository, checkt sie aus, erzeugt die Dateien und entfernt anschließend das temporäre Repository. Eine feste Revision erleichtert reproduzierbare Ergebnisse.

### C. Aktuellen Upstream-Entwicklungsstand verwenden

```bash
python3 scripts/generate.py --latest
```

Dies entspricht `--ref main`. Es wird **nicht** automatisch das neueste stabile Release ausgewählt. Die Definitionen können Bindings enthalten, die in deiner installierten Conky-Version noch fehlen.

### Alle Kommandozeilenparameter

| Parameter | Bedeutung |
| --- | --- |
| `--source PATH` | Lokales Conky-Quellverzeichnis. |
| `--ref REF` | Branch, Tag oder Commit abrufen. |
| `--latest` | Upstream-Branch `main` abrufen. |
| `--output PATH` | Zielverzeichnis; standardmäßig `definitions/` dieses Repositorys. |
| `--strict` | Bei gemeldeten nicht unterstützten Deklarationen abbrechen und die bestehende Lua-Datei erhalten. |
| `--help` | Hilfe anzeigen. |

Neue Definitionen zunächst getrennt erzeugen, ohne die bisherigen zu überschreiben:

```bash
python3 scripts/generate.py --latest --output generated
```

Generierung ohne vom Parser gemeldete Warnungen verlangen:

```bash
python3 scripts/generate.py --source /pfad/zu/conky --strict
```

Der Strict-Modus schreibt den Prüfbericht weiterhin, sofern globale Funktionen erkannt wurden, ersetzt aber bei Warnungen die `cairo.lua` nicht. Vollständigkeit und semantische Korrektheit werden dadurch nicht garantiert.

## 4. Generierte Dateien prüfen

Standardmäßig entstehen folgende Dateien:

```text
definitions/
├── cairo.lua
└── generation-report.json
```

`cairo.lua` enthält `---@meta`, Typen, Funktionen und Konstanten für den Editor. Sie ist keine Laufzeitbibliothek. `generation-report.json` enthält:

| Schlüssel | Bedeutung |
| --- | --- |
| `revision` | Git-HEAD, sofern verfügbar; kann bei Quellen ohne Git null sein. Lokale Änderungen werden durch HEAD nicht abgebildet. |
| `inputs` | SHA-256-Prüfsummen der verarbeiteten Pakettexte. |
| `functions` | Anzahl erkannter globaler Funktionen (ohne Klassenmethoden). |
| `skipped` | Gemeldete übersprungene Deklarationen mit Quelldatei und Begründung. |

Den Bericht beispielsweise so anzeigen:

```bash
python3 -m json.tool definitions/generation-report.json
```

Überprüfe vor Nutzung oder Veröffentlichung, ob die benötigten Funktionen in `cairo.lua` vorhanden sind und welche Einträge unter `skipped` stehen. Der Parser kann unbekannte Deklarationen überspringen; der Bericht ist keine vollständige API-Prüfung. Wenn keine globalen Funktionen erkannt werden, bricht der Generator vor dem Schreiben neuer Ausgaben ab. Bestehende Dateien können daher noch aus einem früheren Lauf stammen.

## 5. LuaLS im eigenen Projekt konfigurieren

Beispiel für die Verzeichnisstruktur:

```text
Projects/
├── conky-luals-definitions/
│   └── definitions/
│       └── cairo.lua
└── Anxiety/
    ├── .luarc.json
    └── lua/
```

Erstelle oder bearbeite die `.luarc.json` im Hauptverzeichnis deines Lua-Projekts, nicht im Definitionsrepository:

```json
{
    "workspace.library": [
        "../conky-luals-definitions/definitions"
    ]
}
```

Ergänze vorhandene Einstellungen und Bibliothekseinträge, statt sie zu überschreiben. Ein absoluter Pfad zum Definitionsverzeichnis ist ebenfalls möglich, etwa wenn beide Projekte nicht nebeneinander liegen. Aktiviere die Lua Language Server-Erweiterung, öffne das Hauptverzeichnis deines Lua-Projekts im Editor und lade bei Bedarf das Editorfenster neu.

Beispiel für eine Typannotation, die die generierten Definitionen verwenden kann:

```lua
--- Draws a line using the current Cairo context.
---@param cr cairo_t Cairo drawing context.
function DrawLine(cr)
    cairo_move_to(cr, 10, 10)
    cairo_line_to(cr, 100, 100)
    cairo_stroke(cr)
end
```

Das Beispiel setzt voraus, dass die betreffenden Funktionen tatsächlich generiert wurden. Die Laufzeitimplementierung stellt Conky bereit. **Definitionsdateien niemals mit `require()`, `dofile()` oder `lua_load` laden.** Entferne überlappende eigene Typdefinitionen bei Meldungen über doppelte Deklarationen. Andere Lua Language Server unterstützen die LuaLS-spezifische Konfiguration möglicherweise nicht.

## 6. Typdefinitionen aktualisieren

Bei einem Git-Checkout dieses Projekts zunächst eigene Änderungen mit `git status` kontrollieren und dann den Generator aktualisieren:

```bash
git pull --ff-only
python3 scripts/generate.py --source /pfad/zu/conky
```

Alternativ eine neue Upstream-Revision wie oben beschrieben wählen. Bericht und Änderungen prüfen (`git diff -- definitions/`; noch nicht versionierte Berichte separat ansehen). LuaLS verwendet die Dateien auf der Festplatte; bei veralteten Diagnosen das Editorfenster neu laden. Ein Update des Generators allein erzeugt keine neuen Definitionen.

## 7. GitHub Actions und Workflows

Ein Workflow ist ein automatisierter Arbeitsablauf, der als YAML-Datei in `.github/workflows/` definiert wird. GitHub führt die darin festgelegten Jobs bei bestimmten Ereignissen auf einem Runner aus (hier einer Ubuntu-VM). Beide Workflows verwenden Python 3.12 und ausschließlich Leserechte für das Repository. Sie laufen nicht auf deinem lokalen Manjaro-Computer.

### Validate definitions – `validate.yml`

Wird bei Pushes und Pull Requests ausgeführt. Der Workflow checkt das Projekt aus, richtet Python ein und führt die Unit-Tests aus. Unter **Actions → Validate definitions → gewünschter Lauf → validate** findest du Status und Protokoll. Ein grünes Häkchen bedeutet, dass die enthaltenen Tests erfolgreich waren, nicht dass alle Cairo-Bindings vollständig geprüft wurden.

Dieselben Tests lokal starten:

```bash
python3 -m unittest discover -s tests -v
```

### Generate Cairo metadata – `generate.yml`

Läuft wöchentlich montags um 05:25 UTC (06:25 MEZ / 07:25 MESZ in Deutschland, planmäßige Zeit; Verzögerungen sind möglich). Geplante Läufe verwenden den Standardbranch des Projekts und den Upstream-Branch `main` von Conky. Manuell lässt sich eine andere Conky-Revision auswählen. Der Job checkt das Projekt aus, richtet Python 3.12 ein, führt die Tests aus, generiert die Metadaten nach `generated/` und lädt dieses Verzeichnis als Artefakt namens `cairo-luals-definitions` hoch.

So startest du den Workflow manuell, nachdem die Workflow-Datei in den Standardbranch gepusht wurde:

1. Öffne dein Repository auf GitHub und wähle **Actions**. Aktiviere Actions, falls GitHub danach fragt.
2. Wähle **Generate Cairo metadata** und klicke auf **Run workflow**.
3. Wähle den Projektbranch mit dem Generator und trage in `conky_ref` den Wert `main` oder einen tatsächlichen Conky-Tag bzw. Commit ein. Projektbranch und Conky-Revision sind zwei getrennte Einstellungen.
4. Klicke erneut auf **Run workflow** und öffne den entstandenen Lauf.
5. Lade nach erfolgreichem Lauf auf dessen Übersichtsseite unter **Artifacts** das Archiv **cairo-luals-definitions** herunter (bei Bedarf bei GitHub anmelden).
6. Entpacke das Archiv, prüfe `generation-report.json` und kopiere die überprüfte `cairo.lua` und den Bericht in dein lokales `definitions/`-Verzeichnis. Sichere bzw. versioniere bestehende Definitionen vorher.

Der Workflow verwendet derzeit **keinen Strict-Modus**, erstellt keine Commits oder Releases, veröffentlicht kein Addon und aktualisiert nicht deinen lokalen Editor. Artefakte sind nur für eine begrenzte, von den GitHub-Einstellungen abhängige Zeit verfügbar. Geprüfte Definitionen kannst du selbst veröffentlichen:

```bash
git add definitions/cairo.lua definitions/generation-report.json
git commit -m "Update Cairo LuaLS definitions"
git push
```

Die Workflow-Dateien benötigen keine lokale Installation. Wenn du keine geplanten Läufe möchtest, kannst du den Workflow auf seiner Actions-Seite deaktivieren. Repository- oder Organisationseinstellungen können die Ausführung einschränken.

Offizielle Dokumentation: [GitHub Actions](https://docs.github.com/en/actions), [LuaLS-Einstellungen](https://luals.github.io/wiki/settings/#workspacelibrary).

## 8. Fehlerbehebung

| Problem | Lösung bzw. Prüfung |
| --- | --- |
| `Missing lua/cairo.pkg` | Richtiges Conky-Quellverzeichnis wählen. Prüfen, ob die gewählte Version die erwarteten Binding-Dateien enthält. |
| Git-Fetch schlägt fehl | Internetverbindung und Existenz der gewünschten Upstream-Revision prüfen. |
| `No global functions recognized` | Paketformat wird möglicherweise nicht unterstützt. Eingabedateien prüfen; bestehende Ausgaben werden nicht ersetzt. |
| Strict-Modus schlägt fehl | `skipped` im Bericht prüfen. Deklarationen korrigieren oder bewusst eine unvollständige Ausgabe ohne Strict-Modus erzeugen. |
| `Undefined type cairo_t` | Definitionen erzeugen, Bibliothekspfad prüfen und LuaLS neu laden. |
| Cairo-Funktion unbekannt | Prüfen, ob sie generiert oder übersprungen wurde und im eigenen Conky-Build verfügbar ist. |
| `conky_window` unbekannt | Die Conky-Kern-API ist noch nicht implementiert. |
| Doppelte Definitionen | Überlappende Editor-Stubs und doppelte Bibliothekspfade entfernen. |
| Kein Workflow oder kein Run-workflow-Button | Prüfen, ob Actions aktiviert ist und der Workflow im Standardbranch liegt. Der Validierungsworkflow hat keinen manuellen Trigger. |

## 9. Einschränkungen des Parsers

Der Generator verarbeitet `lua/cairo*.pkg` und benötigt `lua/cairo.pkg`. Unterstützt werden einfache Strukturen, opake Typen, Enums, skalare Typen, einfache Funktionssignaturen und einfache tolua-Hilfsfunktionen mit `@`-Umbenennung. Enum-Konstanten enthalten Platzhalterwerte, weil Metadaten niemals ausgeführt werden dürfen. Unbekannte Typen, Callbacks, Arrays, primitive Ausgabezeiger, widersprüchliche Signaturen und komplexe Deklarationen können übersprungen werden. Build-Patches (z. B. Dash-Sonderbehandlung), Typalias-Ketten und ungewöhnliche tolua-Semantik benötigen weitere Prüfung. Build-Optionen und Präprozessorbedingungen werden nicht ausgewertet; alle passenden Pakete werden unabhängig von Build-Optionen einbezogen. Native Cairo-Header werden nicht als Ersatz verwendet. Weder ein erfolgreicher Lauf noch eine leere Warnungsliste beweisen, dass die Metadaten exakt zum installierten Conky-Build passen.

## 10. Projektstruktur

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

## Lizenz

Der eigene Projektcode steht unter GPL-3.0-only, siehe [LICENSE](LICENSE). Conky und Cairo sind unabhängige Projekte. Vor Veröffentlichung generierter Metadaten die Lizenzen und erforderlichen Hinweise der Upstream-Eingaben prüfen. Es werden keine Upstream-Quelldateien mitgeliefert.

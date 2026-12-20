# Trainingschronik

Ein Trainingstagebuch als kleine Web-App für Laufen, Trail, Skitour, Rad und Kraft. Gedacht als Artefakt in Claude Desktop, läuft aber auch in jedem Browser, ganz ohne Installation oder Bauschritt.

## Was liegt wo?

| Datei | Inhalt |
|---|---|
| `index.html` | die Seite selbst (Aufbau, Formulare, Tabellen); diese Datei öffnest du |
| `js/config.js` | **deine Ziele und dein Trainingsplan**, die einzige Datei, die du anpassen musst |
| `css/chronik.css` | Aussehen: Farben, Schriften, Handy-Ansicht |
| `js/app.js` | Anzeige: Wochenumfänge, Diagramm, Plan, Zonen, Jahresbilanz, Formular |
| `js/speicher.js` | Speichern der Einheiten und Einstellungen |
| `js/import.js` | GPX- und TCX-Dateien einlesen |
| `js/garmin.js` | Abgleich mit der Garmin-Erweiterung |
| `js/start.js` | Start der App, wird als Letztes geladen |

Die Dateien gehören zusammen: Kopierst du die Chronik woandershin, nimm immer den ganzen Ordner `chronik/` mit.

## Was sie kann

- Einheiten von Hand eintragen, per GPX/TCX-Datei laden oder aus Garmin übernehmen
- Wochenumfänge (km, Höhenmeter, Stunden) und Fortschritt zu zwei Wettkampfzielen
- Wettkampfplan über 24 Wochen mit Soll und Ist pro Woche, inklusive Kraft-Zähler
- Bergtempo (Höhenmeter pro Stunde), 80/20-Zonenanteil nach Ø-HF, Jahresbilanz
- „Chronik-Update“ einer Einheit als Text kopieren, ganze Liste als CSV

## Wie sie an Garmin kommt

In Claude Desktop ruft die App die Erweiterung „Garmin Connect“ aus diesem Repo auf (`window.claude.use('mcp')`, Server `host:Garmin_Connect`, ersatzweise `host:garmin` für eine ältere manuelle Einrichtung), etwa `get_activities` und `get_endurance_score`. Dafür muss der Connector installiert und angemeldet sein, siehe [Schnellstart](../docs/SCHNELLSTART.md).

## Wo die Daten liegen

Nicht in diesen Dateien und nicht im Repo. Als Claude-Artefakt speichert die App Einheiten und Einstellungen im Artefakt-Speicher deines Kontos, im normalen Browser im `localStorage`. Der Code enthält keine Trainingsdaten.

## Starten

- **In Claude Desktop:** Claude bitten, den Ordner `chronik/` (alle Dateien, mit `index.html` als Startseite) als Artefakt zu veröffentlichen, und es dort öffnen. Nur so klappt der Garmin-Abgleich.
- **Im Browser:** `index.html` im Ordner `chronik/` doppelklicken. Eintragen, GPX-Import und alle Auswertungen funktionieren, der Garmin-Abgleich nicht.

## Eigene Ziele und eigenen Plan eintragen

Öffne `js/config.js` mit einem Texteditor (Windows: Rechtsklick → Öffnen mit → Editor, Mac: TextEdit). Dort stehen Beispielwerte:

| Wert | Bedeutung |
|---|---|
| `GOAL1`, `GOAL2` | Name, Distanz (km), Höhenmeter und geschätzte Stunden von Haupt- und Nebenziel |
| `HFMAX_DEFAULT` | maximale Herzfrequenz für die Zonen |
| `KRAFT_DEFAULT` | Ziel an Krafteinheiten pro Woche |
| `PLAN_START` | Montag der ersten Planwoche |
| `PLAN` | 24 Wochen als `[Phase, Stunden, Höhenmeter, Schlüsseleinheit]`, Wochen 17 bis 20 sind der Spitzenblock |

Wettkampftermine, HFmax und Kraft-Ziel lassen sich auch in der App unter **Einstellungen** ändern. Diese Werte werden mit deinen Daten gespeichert, nicht im Code.

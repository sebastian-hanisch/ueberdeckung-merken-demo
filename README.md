# Zählen mit Gedächtnis: wann sich Merken lohnt – Streamlit-Demo

<!-- TODO nach dem Deploy: direkt hierher den Live-Link setzen (Leerzeile davor und danach):
**[→ Demo live ausprobieren](https://sebastianhanisch-ueberdeckung-merken-demo.streamlit.app/)** -->

Konzept-Demo der Reihe „Exakte Überdeckung und Dancing Links“ für die Website „Sebastian Hanisch – Operations Research und Machine Learning“. Der Einstieg in die Reihe ist [algorithmus-x-demo](https://github.com/sebastian-hanisch/algorithmus-x-demo). Die Demo davor, [ueberdeckung-modellieren-demo](https://github.com/sebastian-hanisch/ueberdeckung-modellieren-demo), ändert das Modell, die Suche bleibt ohne Gedächtnis: **Jeder Teilbaum wird neu durchsucht**, auch wenn eine andere Teilauswahl dieselben Dinge belegt. Genau das behebt hier ein Merkspeicher. Als Kontrast dient [verstuemmeltes-brett-demo](https://github.com/sebastian-hanisch/verstuemmeltes-brett-demo).

Gesucht sind **exakte Überdeckungen**: Auswahlen von Optionen, in denen jedes Pflicht-Ding genau einmal vorkommt, etwa Dominosteine auf einem Brett (nicht die statistische Überdeckungswahrscheinlichkeit). Beispiele sind Dominobretter, die zwölf Pentominos, n Damen, lateinische Quadrate und die perfekten Paarungen im vollständigen Graphen.

## Warum dieses Problem

Algorithmus X zählt Lösungen, indem er jede einzeln erreicht. Beim 8×8-Brett sind das fast 13 Millionen Pflasterungen. Mit der Regel „kleinste Liste“ entstehen dabei aber nur 1 627 verschiedene Restaufgaben mit mindestens einem offenen Feld. Wer sich merkt, was unter einer Restaufgabe liegt, muss sie nicht noch einmal durchsuchen (so wird der Kern von DXZ und von Knuths Algorithmus Z beschrieben; von DXZ ist hier nur der Abstract gelesen, das Vorabheft nicht eingesehen), bezahlt dafür aber mit Speicher.

**Kernfrage:** Wann lohnt sich Merken?

**Kurz gesagt:** Mit dem Schlüssel „belegte Items“ kann Merken nur dort Suche sparen, wo verschiedene Teilauswahlen dieselben Items belegen. Mit der Regel „kleinste Liste“ stehen beim 8×8-Domino (Felder spaltenweise nummeriert) 12 988 816 Lösungen nach 2 316 statt 50 102 175 gesetzten Optionen fest, bei 1 627 gespeicherten Zuständen. Beim Pentomino 6×10 (V in einer Lage) sparen 1 145 293 gespeicherte Zustände nur ein Viertel der Knoten (1 625 066 → 1 223 129, dieselbe Regel), und 99,1 % dieser Zustände enthalten keine Lösung. Bei 12 Damen sind es 1,0 % weniger Knoten für 309 870 Zustände. Die Antwort gilt für die genannten Familien, Regeln und Item-Nummerierungen; ein allgemeiner Satz folgt daraus nicht.

## Modell

* **Items** und **Optionen** (so nennt es Knuth; OR-Texte führen Items als Zeilen und Optionen als Spalten einer 0/1-Matrix). **Primäre** Items müssen in einer Lösung genau einmal vorkommen, **sekundäre** höchstens einmal; jede Option enthält mindestens ein primäres Item.
* **Algorithmus X:** Sind alle primären Items belegt, ist eine Lösung gefunden. Sonst ein offenes primäres Item wählen, jede Option seiner Liste in Nummernfolge setzen, alles Kollidierende zudecken, weitersuchen und zurücknehmen.
* **Regeln:** **„kleinste Liste“** (Standardregel): das offene primäre Item mit den wenigsten wählbaren Optionen, bei Gleichstand die kleinste Item-Nummer; eine leere Liste beendet den Zweig. **„kleinstes offenes Item“**: feste Folge.
* **Drei Zähleinheiten, nie gegeneinander verrechnet:** **Knoten** = gesetzte Optionen ohne Wurzel; **gespeicherte Zustände** = Einträge im Merkspeicher (der Speicherbedarf; ein Zustand mit allen primären Items belegt wird nicht gespeichert, die Wurzel schon); **ZDD-Knoten**. Bytes und Laufzeiten werden nicht verglichen.
* **Zustand (Schlüssel):** die Menge der belegten Items; ohne Farben bestimmt sie das Restproblem. Ein zweiter Schlüssel, **offene primäre Items und wählbare Optionen**, erkennt zusätzlich Restaufgaben als gleich, die sich nur in belegten sekundären Items unterscheiden, welche keine wählbare Option mehr betreffen.
* **Nummerierung:** Pflasterungen: Felder spaltenweise (bei „a×b“ je Spalte a Felder), bei den Pentominos die kurze Seite zuerst, danach die Teile alphabetisch; V bekommt nur eine seiner vier Lagen (auf diesen nicht quadratischen Rechtecken bricht das die vier Brettsymmetrien). Domino: je Feld erst der Stein nach unten, dann der nach rechts. n Damen: erst Reihen, dann Spalten (primär), die Diagonalen sekundär. Lateinisches Quadrat: erst die Felder zeilenweise, dann Zeile-Symbol, dann Spalte-Symbol. Vollständiger Graph: Kanten (a, b) mit a < b in lexikografischer Folge. „Verstümmeltes Brett 6×6“: ohne die Ecken oben links und unten rechts.
* **ZDD** (zero-suppressed decision diagram): je gespeichertem Zustand **mit** Lösung eine Kette von Knoten (Option, „ohne“, „mit“), je erfolgreicher Option einer; gleiche Knoten legt eine Eindeutigkeitstabelle zusammen. ⊥ = keine Lösung, ⊤ = fertig.

Formeln, die beiden Beweise (nichts zusammenzulegen ohne sekundäre Items; die feste Folge gibt ein geordnetes ZDD) und die Literatur stehen im Expander „📐 Mathematische Formulierung“ der App.

## Methodik

| Baustein | Was er tut |
|---|---|
| Algorithmus X auf Bitmasken (`umk_core.py`) | die Suche; Kopie des Kerns aus algorithmus-x-demo |
| Merkspeicher (`umk_memo.py`) | speichert je Zustand Lösungszahl, ZDD-Wurzel und Knotenzahl ohne Gedächtnis; Merkregel als Argument: alle, nur ohne Lösung, nur mit Lösung, nichts |
| Ausrechnen der halben Merkspeicher | alle vier Merkregeln aus **einem** Lauf mit allen Zuständen: Weil die Wahl nur vom Zustand abhängt, ist der Teilbaum darunter immer gleich; es zählt nur, wie oft er durchsucht wird. Die Tests vergleichen mit wirklich gelaufenen Suchen |
| ZDD (`umk_zdd.py`) | Zählen (auch mit verbotenen Optionen), Häufigkeit je Option, Lösung Nummer r (daraus gleichverteiltes Ziehen), kleinstes Gewicht, Ordnung prüfen |

**Schwere Läufe sind vorgerechnet** (`umk_tabellen.json`, Erzeuger `tools/umk_make_tables.py` mit `--check`) und in der App so gekennzeichnet: Pentomino 5×12 und 6×10 mit beiden Regeln, 12 Damen mit der festen Folge, die Übersicht und der Regelvergleich an den vier Pentomino-Rechtecken sowie die je 20 zufälligen Nummerierungen. Alle Werte sind ganzzahlige Zählungen (Mediane höchstens halbzahlig), ohne Zeiten. Die Knotenzahlen ohne Gedächtnis (etwa die 50 102 175 beim 8×8) sind **berechnet** (aus dem Merkspeicher; das Verfahren ist in den Tests gegen die gelaufene Suche geprüft), nicht gelaufen.

## Befunde (gemessen, keine Behauptungen)

### Welche Hälfte des Merkspeichers spart? (Regel „kleinste Liste“, je Zelle Knoten / gespeicherte Zustände)

| Aufgabe | nichts | nur ohne Lösung | nur mit Lösung | alle |
|---|---|---|---|---|
| Domino 6×6 | 25 694 | 25 694 / 0 | 363 / 255 | 363 / 255 |
| Lateinisches Quadrat 5×5 | 1 701 925 | 1 701 925 / 0 | 104 080 / 72 941 | 104 080 / 72 941 |
| Pentomino 3×20 | 21 802 | 18 711 / 17 974 | 21 802 / 22 | 18 711 / 17 996 |
| Verstümmeltes Brett 6×6 | 944 | 169 / 143 | 944 / 0 | 169 / 143 |
| 8 Damen | 1 198 | 1 196 / 645 | 1 198 / 453 | 1 196 / 1 098 |
| 10 Damen | 16 447 | 16 417 / 11 366 | 16 382 / 4 226 | 16 352 / 15 592 |

* In den ersten vier Zeilen spart **genau eine Hälfte alles**: Domino 6×6 und das lateinische Quadrat haben keinen gespeicherten Zustand ohne Lösung; beim Pentomino 3×20 und beim verstümmelten Brett sparen allein die Sackgassen. Bei den Damen spart jede Hälfte höchstens 65 Knoten (8 Damen: 2 und 0, 10 Damen: 30 und 65).
* Ein Merkspeicher nur für Zustände ohne Lösung ist **kein ZDD**: Das ZDD kennt nur die Zustände mit Lösung. Beim verstümmelten Brett ist es leer, obwohl 143 Zustände gespeichert werden.

### Was gespeichert wird (Regel „kleinste Liste“)

| Aufgabe | Lösungen | Knoten ohne → mit Gedächtnis | gespeicherte Zustände (davon ohne Lösung) | ZDD-Knoten | Einträge der ausgeschriebenen Lösungsliste |
|---|---|---|---|---|---|
| Domino 8×8 | 12 988 816 | 50 102 175 → 2 316 | 1 627 (0) | 2 316 | 415 642 112 |
| Lateinisches Quadrat 5×5 | 161 280 | 1 701 925 → 104 080 | 72 941 (0) | 104 080 | 4 032 000 |
| Paarungen in K18 | 34 459 425 | 83 070 857 → 30 510 | 4 180 (0) | 30 510 | 310 134 825 |
| Pentomino 3×20 | 2 | 21 802 → 18 711 | 17 996 (17 974) | 23 | 24 |
| Pentomino 6×10 | 2 339 | 1 625 066 → 1 223 129 | 1 145 293 (1 135 358) | 12 049 | 28 068 |
| 8 Damen | 92 | 1 198 → 1 196 | 1 098 (645) | 467 | 736 |
| 12 Damen | 14 200 | 327 812 → 324 674 | 309 870 (224 708) | 72 414 | 170 400 |

* Bei den Paarungen im vollständigen Graphen wachsen auch die gespeicherten Zustände: 88 (K10), 609 (K14), 4 180 (K18), für 945, 135 135 und 34 459 425 Lösungen.
* Beim 6×10 hat das ZDD 12 049 Knoten, die ausgeschriebene Liste 28 068 Einträge (2,3-mal so viele; verschiedene Einheiten), und das ZDD zu bauen kostet 1 145 293 gespeicherte Zustände.
* **Domino:** Mit der kleinsten Liste hat keines der 40 vollen Bretter mit beiden Seiten von 2 bis 8 und gerader Fläche (Felder spaltenweise nummeriert) einen gespeicherten Zustand ohne Lösung. Bei längeren Seiten gibt es welche, abhängig von Form und Nummerierung (10×5: 11, 10×8 und 10×10: je 11, 12×12: 184; beim 8×10 dagegen 0). Mit der festen Folge entstehen sie schon beim 4×4 (2).

### Beide Regeln an den Pentominos

| Pentomino | ohne Gedächtnis, kleinste Liste / feste Folge | mit Gedächtnis, Knoten: kleinste Liste / feste Folge | gespeicherte Zustände: kleinste Liste / feste Folge |
|---|---|---|---|
| 3×20 | 21 802 / 39 046 | 18 711 / 15 100 | 17 996 / 12 790 |
| 4×15 | 380 445 / 834 419 | 277 506 / 198 572 | 262 620 / 146 985 |
| 5×12 | 871 975 / 3 791 680 | 598 686 / 848 526 | 561 052 / 604 067 |
| 6×10 | 1 625 066 / 11 892 061 | 1 223 129 / 3 421 542 | 1 145 293 / 2 393 732 |

Mit Gedächtnis braucht die feste Folge beim 3×20 und 4×15 weniger Knoten als die kleinste Liste, beim 5×12 und 6×10 mehr. Mit der kleinsten Liste allein spart Merken hier das 1,17-Fache (3×20), 1,37-Fache (4×15), 1,46-Fache (5×12) und 1,33-Fache (6×10) an Knoten.

### Die Nummerierung wirkt weiter

Zufällig neu nummerierte Felder (20 Zufalls-Seeds 100 bis 119, SplitMix64; ein Lauf bricht über 200 000 gespeicherten Zuständen ab; Median bei 20 Werten = Mittel der beiden mittleren):

| Brett | Regel | spaltenweise | zufällig: Median (kleinster bis größter) |
|---|---|---|---|
| 6×6 | kleinste Liste | 255 | 805,5 (368 bis 1 484), das 3,2-Fache |
| 6×6 | feste Folge | 266 | 41 283 (16 299 bis 167 627), das 155-Fache |
| 8×8 | kleinste Liste | 1 627 | 25 707 (11 724 bis 48 723), das 15,8-Fache |
| 8×8 | feste Folge | 1 693 | alle 20 über 200 000 |

An diesen beiden Brettern hatte jede der 20 zufälligen Nummerierungen mit der kleinsten Liste mehr gespeicherte Zustände als die spaltenweise. Die kleinste Liste ist dort weniger empfindlich als die feste Folge (beim 6×6 im Median das 3,2- gegen das 155-Fache), aber nicht unempfindlich: Die Nummer entscheidet die Gleichstände.

**Unabhängige Teile** (k Kopien des 2×4-Bretts in einer Matrix, eine konstruierte Aufgabe): blockweise nummeriert wachsen die gespeicherten Zustände linear (7k: 14, 28, 56 bei k = 2, 4, 8, mit beiden Regeln). Verschränkt nummeriert springt die Suche zwischen den Teilen und speichert Kombinationen: bei k = 2, 4, 8 sind es 25, 167 und 4 339 Zustände mit der kleinsten Liste (26, 190 und 5 630 mit der festen Folge). Bei k = 8 braucht die kleinste Liste verschränkt ohne Gedächtnis 1 562 241 Knoten, mit 5 873; blockweise 1 464 840 ohne und 80 mit.

### Vom Merkspeicher zum ZDD

**Mit der festen Folge ist es dasselbe Diagramm wie in [frontier-diagramm-demo](https://github.com/sebastian-hanisch/frontier-diagramm-demo).** Das Brett dort (Zeilen×Spalten, zeilenweise abgearbeitet) ist hier das transponierte, spaltenweise nummerierte Brett (dort 2×8 ist hier „Domino 8×2“):

| Brett in frontier-diagramm | ZDD-Knoten im Frontier-Verfahren | feste Folge hier: Knoten / Zustände / ZDD | kleinste Liste hier: Knoten / Zustände / ZDD |
|---|---|---|---|
| 2×8 | 120 | 120 / 87 / 120 | 23 / 16 / 23 |
| 4×4 | 48 | 50 / 35 / 48 | 47 / 33 / 47 |
| 6×6 | 363 | 389 / 266 / 363 | 363 / 255 / 363 |
| 4×8 | 680 | 826 / 574 / 680 | 528 / 376 / 528 |
| 8×8 | 2 298 | 2 504 / 1 693 / 2 298 | 2 316 / 1 627 / 2 316 |
| 8×10 | 9 385 | 10 696 / 7 211 / 9 385 | 9 458 / 6 695 / 9 447 |
| 10×10 | 13 159 | 14 476 / 9 731 / 13 159 | 13 561 / 9 539 / 13 550 |

* Sechs der sieben Werte der zweiten Spalte stehen in der README von frontier-diagramm-demo, der für 4×8 ist mit deren Verfahren nachgerechnet.
* Die Knotenzahlen stimmen in **allen sieben** verglichenen Größen überein; die Tests rechnen sie mit einem eigenen Frontier-Verfahren nach, für 4×4 und 6×6 zusätzlich mit dem kanonischen ZDD aus der ausgeschriebenen Lösungsfamilie.
* **Begründung:** Mit der festen Folge folgt jeder Weg der Folge (kleinstes Item, Optionsnummer). Beim spaltenweise nummerierten Brett ist das dieselbe Kantenfolge wie dort, und ein reduziertes geordnetes ZDD einer Familie ist bei fester Folge eindeutig. Für andere Aufgabenfamilien ist hier nichts verglichen.
* Die Zustände dort (je Kantenschicht) und hier (Mengen belegter Felder) sind verschiedene Einheiten; vergleichbar sind nur die ZDD-Knoten.
* Mit der kleinsten Liste ist das ZDD nur **frei** (jede Option höchstens einmal je Weg). Bei 4×4, 6×6, 8×4, 8×8, 10×8 und 10×10 folgt es **keiner** festen Folge, ist also nicht das Frontier-Diagramm; auch beim 6×6, wo es zufällig ebenfalls 363 Knoten hat. Bei der Leiter 2×4, beim 8×2, beim Pentomino 3×20 und bei 6 Damen gibt es trotzdem eine passende feste Folge.
* **Ohne sekundäre Items legt die Eindeutigkeitstabelle nie etwas zusammen** (Beweis im 📐-Expander; geprüft an 200 Zufallsaufgaben, an allen 1 365 Aufgaben mit 4 Items und 4 verschiedenen Optionen und an Aufgaben der App). **Mit sekundären Items kommt es vor:** bei 8 Damen 77-mal.

**Der zweite Schlüssel** (offene primäre Items und wählbare Optionen) erkennt mehr gleiche Restaufgaben; das ZDD ist gleich groß, zusammengelegt wird seltener (die gleichen Teile findet schon der Speicher). Bei 8 / 10 / 12 Damen mit der kleinsten Liste: 1 098 / 15 592 / 309 870 gespeicherte Zustände mit „belegt“, 971 / 13 572 / 253 831 mit dem zweiten; ZDD jeweils 467 / 4 035 / 72 414 Knoten, zusammengelegt 77 / 913 / 26 917 gegen 5 / 81 / 3 685. Bei 12 Damen sinken die Knoten von 324 674 auf 288 638 (11,1 % weniger).

### Ohne neue Suche

Zwei Durchläufe über das fertige ZDD (ohne neue Suche) zählen, in wie vielen Lösungen jede Option vorkommt; mit verbotenen Optionen ebenso. Beim 8×8-Domino liegt jede Steinlage in 17,0 % bis 50,0 % aller 12 988 816 Pflasterungen, bei 8 Damen jedes Feld in 4,3 % bis 19,6 % der 92 Lösungen. Eine Lösung zur gleichverteilt gezogenen Rangzahl ist gleichverteilt; wie das geht, zeigt [gleichverteilt-ziehen-demo](https://github.com/sebastian-hanisch/gleichverteilt-ziehen-demo). (Die Rangzahl kommt aus SplitMix64 mit Rest nach der Lösungszahl; die Abweichung von der Gleichverteilung ist höchstens in der Größenordnung Lösungszahl durch 2^64.)

## Ehrliche Grenzen

* Alle Zahlen gelten für selbst gewählte Aufgaben, die genannten Nummerierungen und Regeln. „Merken lohnt sich“ ist damit keine Eigenschaft eines Verfahrens, sondern einer Aufgabe in einer Darstellung.
* Speicher wird in gespeicherten Zuständen gezählt, nicht in Bytes: Die Bytes wären eine Aussage über Python. Auch Laufzeiten werden nicht verglichen.
* Die zufällige Nummerierung ist nur an den Dominobrettern 6×6 und 8×8 mit 20 Zufalls-Seeds gemessen; die unabhängigen Teile nur an Kopien des 2×4-Bretts.
* Die Gleichheit mit dem Frontier-Diagramm ist an sieben Brettgrößen gemessen und für spaltenweise nummerierte Dominobretter begründet.
* Farben gehören nicht dazu: Dürfen sekundäre Items mehrfach mit derselben Farbe vorkommen, reicht die Menge belegter Items als Zustand nicht mehr.
* DXZ (Nishino, Yasuda, Minato, Nagata, AAAI 2017) wurde nur als Abstract gelesen; hier steht eine eigene Fassung des Kerns, keine Nachbildung ihres Programms. Neuere Verfahren (etwa D3X, bei dem die Eingabe ein ZDD ist, oder eine Zerlegung in unabhängige Teile) sind nicht nachgebaut.
* Die Ampel in Experiment 2 ist eine Setzung: grün ab 50 % weniger Knoten, blau ab 10 %, darunter gelb. Sie bewertet nur Knoten; der Speicher steht daneben.

## Befunde und Korrekturen gegenüber früheren Rechnungen

* **„Merken lohnt sich immer“ stimmt nicht:** 12 Damen sparen 1,0 % der Knoten für 309 870 Zustände.
* **„Beim Domino gibt es keine Zustände ohne Lösung“ gilt nicht allgemein.** Mit der kleinsten Liste hatten die 40 Bretter mit beiden Seiten von 2 bis 8 keinen; bei längeren Seiten kommen welche vor, abhängig von Form und Nummerierung (10×5: 11, 8×10: 0). Mit der festen Folge gibt es sie schon beim 4×4.
* **Pentomino:** Eine frühere Rechnung nannte „das 1,3- bis 1,9-Fache“; das war die jeweils bessere von zwei Regeln mit Gedächtnis gegen die kleinste Liste ohne (1,44 / 1,92 / 1,46 / 1,33). Mit der kleinsten Liste allein sind es 1,17 bis 1,46.
* **Zufällige Nummerierung:** Eine frühere Rechnung nutzte ein anderes Umnummerier-Verfahren; ihr Wert lässt sich mit diesem Code nicht nachrechnen und steht deshalb nicht mehr hier. Hier ist der Median beim 8×8 mit der kleinsten Liste 25 707 Zustände, viel mehr als spaltenweise; die feste Folge bricht bei allen 20 Zufalls-Seeds ab.
* **Zusammenlegen hängt am Schlüssel:** Die 77 bei 8 Damen gelten für den Schlüssel „belegte Items“; mit dem zweiten Schlüssel sind es 5.
* **Eine Ordnung gibt es manchmal doch:** Mit der kleinsten Liste folgt das ZDD bei manchen Aufgaben zwar nicht der Folge (kleinstes Item, Optionsnummer), aber einer anderen festen Folge.

## Tests

347 Tests, seriell etwa zwei Minuten:

* **Handrechnung je Einheit** an drei kleinen Beispielen (`test_memo.py`, `test_zdd.py`, `test_aufgaben.py`): Leiter 2×4 (ohne Gedächtnis 15 gesetzte Optionen, mit 10; 7 Zustände, 2 Treffer, 10 ZDD-Knoten; jede Lösung mit Wahrscheinlichkeit 1/5; Kosten 10, 12, 12, 14, 14), zwei sekundäre Items, eine Aufgabe ohne Lösung.
* **Orakel** (`test_oracle_ueberdeckung_merken.py`): Familie, Anzahl, Rangzahl, Minimum, Häufigkeit und Verbot gegen alle Teilmengen (200 Zufallsaufgaben mit und ohne sekundäre Items); Knoten, Zustände und Treffer je Merkregel gegen eine zweite Suche auf Python-Mengen; ZDD-Größe gegen ein eigenes Frontier-Verfahren und gegen das kanonische ZDD aus der Liste; Lösungszahlen gegen die Produktformel von Kasteleyn, Temperley und Fisher, OEIS (A004003, A002860, A000170) und die Pentomino-Zahlen 2 und 368 (Knuth, TAOCP, Vorabheft zu Dancing Links, 2019; nicht am Druck geprüft); kleinstes Gewicht gegen HiGHS.
* **Eigenschaften** (`test_eigenschaften_ueberdeckung_merken.py`): Umbenennen ändert die Anzahl nicht, Häufigkeiten eines primären Items summieren sich zur Anzahl, feste Folge gibt ein geordnetes ZDD, das ZDD ist frei, der zweite Schlüssel speichert nie mehr, ohne sekundäre Items nie Zusammenlegen.
* **Kopier-Test** (`test_kopie.py`, übersprungen ohne die Quelle), **Randfälle, Verdikte, Presets, Layout, AppTest**.
* **Claims** (`test_claims.py`): die Zahlen dieses README. Die kleinen und mittleren Läufe werden neu gerechnet; die vorgerechneten großen (5×12, 6×10, 12 Damen mit fester Folge, Nummerierungen) werden im Test aus `umk_tabellen.json` gelesen und mit `tools/umk_make_tables.py --check` neu gerechnet (im Test: Stichproben).

## Dateistruktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.gitignore` | venv, Caches, Streamlit-Secrets |
| `.streamlit/config.toml` | Streamlit-Einstellungen (keine Nutzungsstatistik) |
| `app.py` | Streamlit-App mit fünf Experimenten |
| `umk_core.py` | Algorithmus X (Kopie aus algorithmus-x-demo) |
| `umk_instanzen.py` | Aufgabenbauer (Kopie aus algorithmus-x-demo) |
| `umk_rng.py` | SplitMix64 |
| `umk_memo.py` | Merkspeicher, Merkregeln, Ausrechnen der halben Merkspeicher |
| `umk_zdd.py` | ZDD und seine Auswertungen |
| `umk_aufgaben.py` | weitere Aufgaben und die Läufe für App und Tabellen |
| `umk_ablauf.py` | Schritte für Experiment 1 |
| `umk_evaluation.py` | Verdikte als reine Funktionen, Zahlformate |
| `umk_visualization.py` | Plotly-Abbildungen und Tabellen |
| `umk_pdf_export.py` | PDF zu Experiment 1 |
| `umk_constants.py` | Aufgaben, Grenzen, Farben, Presets |
| `umk_presets.py` | Permalink, Presets, Zufalls-Seed |
| `umk_layout.py` | fester Kopf |
| `umk_tabellen.json` | vorgerechnete Läufe |
| `tools/umk_make_tables.py` | Erzeuger der Tabellen mit `--check` |
| `requirements.txt`, `requirements-dev.txt` | Laufzeit; dazu pytest, numpy und scipy für die Gegenproben |
| `tests/` | siehe oben |

## Bewusst nicht umgesetzt

* Farben (siehe [ueberdeckung-farben-demo](https://github.com/sebastian-hanisch/ueberdeckung-farben-demo)), Vielfachheiten, Kosten je Option als eigenes Experiment. Das kleinste Gewicht auf dem ZDD ist als Funktion getestet, aber kein Experiment.
* Rechnen mit anderen Rechenarten auf dem Diagramm (siehe [semiring-rekursion-demo](https://github.com/sebastian-hanisch/semiring-rekursion-demo)) und begrenzte Breite (frontier-diagramm-demo).
* Verbieten per Klick aufs Brett: Die verbotenen Optionen werden in einem Auswahlfeld gewählt.
* Speicher in Bytes, Laufzeitvergleiche, D3X, Zerlegung in unabhängige Teile, andere Verfahren (SAT mit Klausellernen, ganzzahlige Programme).
* Wie weit Merken am verstümmelten Brett bei größeren Brettern reicht, zeigt [verstuemmeltes-brett-demo](https://github.com/sebastian-hanisch/verstuemmeltes-brett-demo); hier nur 6×6.

## Lokal ausführen

Entwickelt mit Python 3.14; die CI läuft mit Python 3.12.

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly, pandas und fpdf2.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zur Reihe: [Exakte Überdeckung: von der Suche zu den Kosten](https://sebastianhanisch.net/konzepte-exakte-ueberdeckung.html).

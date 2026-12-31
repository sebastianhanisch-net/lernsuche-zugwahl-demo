# Gelernte Zugwahl – Bestensuche mit Netz-Vorliebe – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-lernsuche-zugwahl-demo.streamlit.app/)**

Zweites Stück der Reihe „Suche mit gelernter Führung“ für die Website „Sebastian Hanisch – Operations Research und Machine Learning“. Stück 1
ließ ein Netz die Restschritte schätzen; hier lernt es, **welchen Zug man zuerst probiert**. Stück 3 zeigt, woher die Netze ihre Beispiele
bekommen.

Vehikel ist ein kleines **Palettenlager** (verwandt mit Sokoban): Ein Roboter schiebt Paletten auf Stellplätze und kann nicht ziehen, ein
Schritt kostet 1.

<!-- KURZ:ANFANG -->
**Kurz gesagt:** Mit gelernter Zugwahl und der Schätzung von Hand untersucht PHS* in den gemessenen Lagern im geometrischen Mittel 0,54- bis
0,60-mal so viele Stellungen wie die gierige Handsuche, bei etwa gleich langen oder kürzeren Wegen. Kommt die gelernte Schätzung dazu, sind
es 0,42- bis 0,44-mal. Die Zugwahl allein (LevinTS) zeigt gegenüber der gierigen Handsuche keine Ersparnis (1,01- bis 1,21-mal so viele,
nicht gesichert), findet aber kürzere Wege. Mit PHS* und Handschätzung untersucht ein Netz, das mit weniger Lernschritten aus Stichproben
vollständiger Zustandstabellen gelernt hat, mehr Stellungen als das aus eigenen Wegen, findet aber kürzere Wege.
<!-- KURZ:ENDE -->

## Warum dieses Problem

Eine Schätzung sagt, wie gut eine Stellung ist. Eine Zugwahl sagt schon vorher, wo man suchen soll, und kostet nur einen Netzaufruf je
untersuchter Stellung statt je erzeugter. Ob das im Palettenlager Arbeit spart, lässt sich an der Zahl der untersuchten Stellungen messen,
zusammen mit der Länge der gefundenen Wege.

## Modell

Raster mit Regalen, k Paletten, k Stellplätze; Zustand: Roboterfeld und Palettenfelder. Prüflager sind 6×6 mit 3 Paletten und 5 Regalen
(100 Stück), dazu ohne Training 7×7 mit 3 Paletten (50) und 6×6 mit 4 Paletten (40). Die Formeln stehen im 📐-Expander der App.

## Methodik

* **PHS\*** (Orseau, Lelis 2021) mit gelernter Zugwahl und der Schätzung von Hand oder der gelernten Schätzung; **LevinTS** nur mit der
  Zugwahl. Besuchte Stellungen werden verworfen, die Zugwahl wird zu 1 % mit der Gleichverteilung gemischt.
* **Von Hand:** gierige Suche, gewichtetes A* (w = 1, 3, 5) und PHS* ohne Vorliebe, alle mit derselben Schätzung. Alle Verfahren verwerfen
  dieselben offensichtlichen Sackgassen.
* **Netz:** 8 Schichten über jedes Feld und seine vier Nachbarn mit 32 Kanälen, 51 461 Gewichte, Auswertung in NumPy. Trainiert nur auf 6×6 mit 2 und 3 Paletten. Aus den Wegen der eigenen Suche gelernt (30 Runden), zum Vergleich aus vollständigen
  Zustandstabellen (aus Stichproben, mit 4 000 statt 18 000 Lernschritten). Je drei Netze mit verschiedenem Zufalls-Seed. Kein Prüflager kam im Training vor, auch nicht gespiegelt oder gedreht.
* **Abweichung von Orseau und Lelis beim Lernen:** Die Arbeit gewichtet den Lernschritt der Zugwahl (für LevinTS und PHS) mit der Zahl der Expansionen, die die Suche für das jeweilige Lager
  gebraucht hat, und lernt die Restschritte mit dem mittleren quadratischen Fehler. Beim Lernen aus den eigenen Wegen gibt es hier diese Gewichtung nicht (Kreuzentropie, jede Stellung der
  Lösungswege zählt gleich), und die Restschritte werden mit dem Huber-Verlust gelernt. Wie sich das auf die Ergebnisse auswirkt, ist nicht gemessen.
* **Vergleich:** je Lager Expansionen und Weglänge; Verhältnisse als geometrisches Mittel mit 95-%-Bereich. Budget höchstens 5 000.

## Befunde (gemessen, keine Behauptungen)

Erzeugt mit `python tools/befunde.py` aus `daten/messung.json`; `tests/test_claims.py` rechnet die Tabellen nach.

<!-- BEFUNDE:ANFANG -->

**Bei möglichst gleicher Weglänge** (Handverfahren mit dem nächstliegenden Weg/kürzester):

| Lager | gelernt | von Hand | Expansionen gelernt : Hand (95 %) | Weg/kürzester | gelöst |
|---|---|---|---|---|---|
| 6×6, 3 Paletten | Zugwahl gelernt, Schätzung von Hand | A* mit w = 5 | 0,42 (0,35 bis 0,50) | 1,19 / 1,17 | 100 % / 100 % |
| 6×6, 3 Paletten | Zugwahl und Schätzung gelernt | gierige Suche | 0,44 (0,38 bis 0,52) | 1,27 / 1,26 | 100 % / 100 % |
| 6×6, 3 Paletten | nur die gelernte Zugwahl (LevinTS) | A* mit w = 5 | 0,75 (0,62 bis 0,90) | 1,16 / 1,17 | 100 % / 100 % |
| 7×7, 3 Paletten (nie trainiert) | Zugwahl gelernt, Schätzung von Hand | gierige Suche | 0,54 (0,40 bis 0,73) | 1,26 / 1,25 | 100 % / 96 % |
| 7×7, 3 Paletten (nie trainiert) | Zugwahl und Schätzung gelernt | gierige Suche | 0,42 (0,31 bis 0,56) | 1,29 / 1,25 | 100 % / 96 % |
| 7×7, 3 Paletten (nie trainiert) | nur die gelernte Zugwahl (LevinTS) | A* mit w = 5 | 0,78 (0,55 bis 1,10) | 1,19 / 1,13 | 100 % / 96 % |
| 6×6, 4 Paletten (nie trainiert) | Zugwahl gelernt, Schätzung von Hand | gierige Suche | 0,60 (0,43 bis 0,83) | 1,21 / 1,25 | 100 % / 98 % |
| 6×6, 4 Paletten (nie trainiert) | Zugwahl und Schätzung gelernt | gierige Suche | 0,42 (0,29 bis 0,60) | 1,24 / 1,25 | 99 % / 98 % |
| 6×6, 4 Paletten (nie trainiert) | nur die gelernte Zugwahl (LevinTS) | A* mit w = 5 | 0,87 (0,66 bis 1,15) | 1,15 / 1,15 | 98 % / 100 % |

**Gegen die sparsamste Handsuche** (gierig) **und gegen A\* mit w = 5:**

| Lager | gelernt | von Hand | Expansionen gelernt : Hand (95 %) | Weg/kürzester | gelöst |
|---|---|---|---|---|---|
| 6×6, 3 Paletten | Zugwahl gelernt, Schätzung von Hand | gierige Suche | 0,57 (0,48 bis 0,66) | 1,19 / 1,26 | 100 % / 100 % |
| 6×6, 3 Paletten | Zugwahl gelernt, Schätzung von Hand | A* mit w = 5 | 0,42 (0,35 bis 0,50) | 1,19 / 1,17 | 100 % / 100 % |
| 6×6, 3 Paletten | Zugwahl und Schätzung gelernt | gierige Suche | 0,44 (0,38 bis 0,52) | 1,27 / 1,26 | 100 % / 100 % |
| 6×6, 3 Paletten | Zugwahl und Schätzung gelernt | A* mit w = 5 | 0,33 (0,28 bis 0,39) | 1,27 / 1,17 | 100 % / 100 % |
| 6×6, 3 Paletten | nur die gelernte Zugwahl (LevinTS) | gierige Suche | 1,01 (0,84 bis 1,22) | 1,16 / 1,26 | 100 % / 100 % |
| 6×6, 3 Paletten | nur die gelernte Zugwahl (LevinTS) | A* mit w = 5 | 0,75 (0,62 bis 0,90) | 1,16 / 1,17 | 100 % / 100 % |
| 7×7, 3 Paletten (nie trainiert) | Zugwahl gelernt, Schätzung von Hand | gierige Suche | 0,54 (0,40 bis 0,73) | 1,26 / 1,25 | 100 % / 96 % |
| 7×7, 3 Paletten (nie trainiert) | Zugwahl gelernt, Schätzung von Hand | A* mit w = 5 | 0,37 (0,28 bis 0,50) | 1,26 / 1,13 | 100 % / 96 % |
| 7×7, 3 Paletten (nie trainiert) | Zugwahl und Schätzung gelernt | gierige Suche | 0,42 (0,31 bis 0,56) | 1,29 / 1,25 | 100 % / 96 % |
| 7×7, 3 Paletten (nie trainiert) | Zugwahl und Schätzung gelernt | A* mit w = 5 | 0,29 (0,21 bis 0,39) | 1,29 / 1,13 | 100 % / 96 % |
| 7×7, 3 Paletten (nie trainiert) | nur die gelernte Zugwahl (LevinTS) | gierige Suche | 1,14 (0,80 bis 1,61) | 1,19 / 1,25 | 100 % / 96 % |
| 7×7, 3 Paletten (nie trainiert) | nur die gelernte Zugwahl (LevinTS) | A* mit w = 5 | 0,78 (0,55 bis 1,10) | 1,19 / 1,13 | 100 % / 96 % |
| 6×6, 4 Paletten (nie trainiert) | Zugwahl gelernt, Schätzung von Hand | gierige Suche | 0,60 (0,43 bis 0,83) | 1,21 / 1,25 | 100 % / 98 % |
| 6×6, 4 Paletten (nie trainiert) | Zugwahl gelernt, Schätzung von Hand | A* mit w = 5 | 0,43 (0,32 bis 0,57) | 1,21 / 1,15 | 100 % / 100 % |
| 6×6, 4 Paletten (nie trainiert) | Zugwahl und Schätzung gelernt | gierige Suche | 0,42 (0,29 bis 0,60) | 1,24 / 1,25 | 99 % / 98 % |
| 6×6, 4 Paletten (nie trainiert) | Zugwahl und Schätzung gelernt | A* mit w = 5 | 0,30 (0,22 bis 0,41) | 1,24 / 1,15 | 99 % / 100 % |
| 6×6, 4 Paletten (nie trainiert) | nur die gelernte Zugwahl (LevinTS) | gierige Suche | 1,21 (0,87 bis 1,68) | 1,15 / 1,25 | 98 % / 98 % |
| 6×6, 4 Paletten (nie trainiert) | nur die gelernte Zugwahl (LevinTS) | A* mit w = 5 | 0,87 (0,66 bis 1,15) | 1,15 / 1,15 | 98 % / 100 % |

**Netz aus vollständigen Zustandstabellen** statt aus eigenen Wegen:

| Lager | gelernt | von Hand | Expansionen gelernt : Hand (95 %) | Weg/kürzester | gelöst |
|---|---|---|---|---|---|
| 6×6, 3 Paletten | Zugwahl gelernt, Schätzung von Hand (Netz aus Tabellen) | A* mit w = 3 | 0,39 (0,34 bis 0,45) | 1,08 / 1,07 | 100 % / 100 % |
| 7×7, 3 Paletten (nie trainiert) | Zugwahl gelernt, Schätzung von Hand (Netz aus Tabellen) | A* mit w = 5 | 0,72 (0,53 bis 0,99) | 1,10 / 1,13 | 100 % / 96 % |
| 6×6, 4 Paletten (nie trainiert) | Zugwahl gelernt, Schätzung von Hand (Netz aus Tabellen) | A* mit w = 3 | 0,42 (0,33 bis 0,54) | 1,08 / 1,06 | 99 % / 95 % |

<!-- BEFUNDE:ENDE -->

## Ehrliche Grenzen

* Weder PHS* noch LevinTS sagen etwas über die Länge des Weges zu; die Wege sind teils deutlich länger als der kürzeste.
* Die veröffentlichte Schranke für die Zahl der Expansionen gilt für die Baumsuche und für ein Verwerfen unter Zusatzbedingungen; hier wird ohne diese Bedingungen verworfen, die Schranke
  wird nicht zugesagt.
* In Sekunden ist die Netzsuche langsamer: gegen die gierige Suche im geometrischen Mittel etwa 5- bis 10-mal (PHS* mit Handschätzung), LevinTS
  etwa 9- bis 18-mal (zweimal gemessen; NumPy, ein Rechenkern, ohne Bündeln; auf anderer Hardware andere Werte). Nicht in jedem einzelnen Lager.
* Kleine Lager. Über größere sagt die Messung nichts.

## Verifikation

* **Handrechnung** an einem Gang mit fünf Feldern (`tests/test_algorithm.py`).
* **Gegenrechnung** (`tests/test_oracle_lernsuche_zugwahl.py`): eigene Schrittregel und Breitensuche über alle Stellungen kleiner Lager gegen
  Zustandstabelle, Handschätzung und Suchverfahren; das Netz gegen eine Auswertung in ausgeschriebenen Schleifen.
* **Messung:** zwei Prüflager werden im Test neu gerechnet und mit `daten/messung.json` verglichen.
* **Oberfläche:** AppTest mit jedem Knopf, den Reglergrenzen und der Adresszeile; Layout- und Footer-Test.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App |
| `lsu_welt.py`, `lsu_tabelle.py`, `lsu_suche.py`, `lsu_netz.py`, `lsu_rng.py` | gemeinsamer Kern der Reihe |
| `lsz_daten.py`, `lsz_evaluation.py` | Prüflager und Messung; Kennzahlen und Verdikte |
| `lsz_visualization.py`, `lsz_layout.py`, `lsz_presets.py`, `lsz_constants.py` | Bilder, fester Kopf, Regler und Adresszeile |
| `netze/`, `daten/` | Gewichte und Messergebnisse |
| `tools/` | Messung (`messung.py`) und README-Tabellen (`befunde.py`) |
| `tests/` | siehe Verifikation |

## Bewusst nicht umgesetzt

Größere Lager ohne exakten Löser, gebündelte Netzaufrufe, Baumsuche ohne Verwerfen. Das Training selbst läuft nicht in der App.

## Lokal ausführen

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly und NumPy.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).

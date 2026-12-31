"""Gelernte Zugwahl – Bestensuche mit Netz-Vorliebe - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Lauffähig mit: streamlit run app.py
"""

# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)

import streamlit as st

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor Namen importiert werden

import lsz_constants as C
import lsz_daten as D
from lsu_netz import Orakel
from lsz_evaluation import kennzahl, naechste_hand, verdict_gesamt, verdict_lager, verhaeltnis, zahl
from lsz_layout import dunkles_design, kopf_css
from lsz_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    randomize_lager,
    sidebar_presets,
    sync_query_params,
)
from lsz_visualization import build_brett, build_kurve

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Gelernte Zugwahl – Sebastian Hanisch", layout="wide")

HAUPTSATZ = "6x6_3"


@st.cache_resource(show_spinner=False, max_entries=32)
def _lager(i):
    return D.lager(HAUPTSATZ, i)


@st.cache_data(show_spinner=False, max_entries=200)
def _loesungen(i, budget, verfahren):
    welt, start, _ = _lager(i)
    hand = D.suche(welt, start, "gierig", budget=budget)
    gelernt = D.suche(welt, start, verfahren, budget=budget)
    orakel = Orakel(D.netz("suche", 1), welt)
    zustaende = [z for z, _ in gelernt.weg] or [start]
    vorliebe = {z: p for z, (_, p) in zip(zustaende, orakel.holen(zustaende))}
    return hand, gelernt, vorliebe


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in lsz_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🧭 Gelernte Zugwahl – Bestensuche mit Netz-Vorliebe")
st.markdown(
    """
Eine Suche muss entscheiden, **welche Stellung sie als nächste untersucht**. Statt zu lernen, wie weit es noch ist, kann ein Netz auch lernen,
**welchen Zug man zuerst probiert**. Hier tut das ein kleines neuronales Netz in einem Palettenlager: Ein Roboter schiebt Paletten auf
Stellplätze und kann nicht ziehen; ein Schritt kostet 1.

Weiter unten: die Frage über 100 Prüflager, zwei Experimente, **🚧 Wo die Annahmen enden** und der Expander **📐 Mathematische Formulierung**.
"""
)

with st.expander("So funktioniert die gelernte Zugwahl", expanded=True):
    st.markdown(
        """
1. Das **Netz** (51 461 Gewichte) sieht das Lager als Bild und gibt jedem der vier Züge eine Wahrscheinlichkeit: die roten **Pfeile** am
   Roboter. Gelernt hat es aus den Wegen, die seine eigene Suche auf Übungslagern gefunden hat.
2. Die Suche **PHS\\*** bevorzugt Stellungen, die über wahrscheinliche Züge erreicht wurden, und gewichtet das mit den geschätzten
   Restschritten. Die Schätzung darin ist hier die **von Hand** (Schubwege zu den Stellplätzen plus Weg bis neben die nächste Palette).
3. Mit dem Schalter **„Nur die Zugwahl“** fällt auch die Schätzung weg (Verfahren **LevinTS**).
4. Beim einzelnen Lager wird mit der **gierigen Suche von Hand** verglichen: immer die Stellung mit der kleinsten Handschätzung (weiter unten
   mit dem Handverfahren ähnlicher Weglänge). Alle Verfahren verwerfen dieselben offensichtlichen **Sackgassen**.
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Lager zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    lager_nr = st.number_input("Prüflager Nummer", *bounds("lager_input"), key="lager_input", step=1,
                               help="Eines von 100 Lagern (6×6, 3 Paletten), die beim Training nicht vorkamen.")
    budget = st.select_slider("Expansionsbudget", options=list(C.BUDGETS), key="budget_slider",
                              help="So viele Stellungen darf jede Suche höchstens untersuchen.")
    nur = st.toggle("Nur die Zugwahl (LevinTS)", key="nur_zugwahl", help="Ohne Restschätzung: geordnet nur nach Weglänge und Zugwahrscheinlichkeit (Sackgassen werden weiter verworfen).")
    st.button("🎲 Anderes Lager", width="stretch", on_click=randomize_lager)

sync_query_params({"lager_input": int(lager_nr), "budget_slider": int(budget), "nur_zugwahl": bool(nur)})

verfahren = "levin" if nur else "phs_hand"
welt, start, opt = _lager(int(lager_nr))
hand, gelernt, vorliebe = _loesungen(int(lager_nr), int(budget), verfahren)

# --- Dieses Lager ----------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Dieses Lager")
links, rechts = st.columns(2)
reihe = (
    (links, "Gierige Suche von Hand", hand, "hand", None),
    (rechts, D.GELERNT[verfahren], gelernt, "gelernt", vorliebe.get),
)
for spalte, titel, ergebnis, schluessel, pfeile in reihe:
    with spalte:
        st.markdown(f"**{titel}**")
        m1, m2 = st.columns(2)
        m1.metric("Expansionen", f"{ergebnis.expansionen}", help="Stellungen, deren Folgestellungen die Suche erzeugt hat.")
        m2.metric("Schritte", f"{ergebnis.laenge}" if ergebnis.geloest else "–", help=f"Kürzester Weg in diesem Lager: {opt} Schritte.")
        st.plotly_chart(build_brett(welt, start, ergebnis.weg, pfeile), width="stretch",
                        key=f"brett_{schluessel}_{lager_nr}_{budget}_{verfahren}")
st.caption(
    "Grau: Regale. Grüne Ringe: Stellplätze. Quadrate: Paletten (grün, wenn sie auf einem Stellplatz stehen). Blau: der Roboter und sein Weg. "
    "Rote Pfeile: die Zugwahl des Netzes in der gezeigten Stellung, je größer, desto wahrscheinlicher. Mit ▶ läuft die Lösung ab."
)
kind, text = verdict_lager(hand, gelernt, opt, int(budget))
getattr(st, kind)(text)

st.markdown("---")

# --- Kernfrage -----------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Braucht die Suche mit gelernter Zugwahl weniger Stellungen?")
kind, text = verdict_gesamt(HAUPTSATZ, "suche", verfahren)
getattr(st, kind)(text)
if naechste_hand(HAUPTSATZ, "suche", verfahren) != "gierig":
    m, lo, hi = verhaeltnis(HAUPTSATZ, "suche", verfahren, "gierig")
    st.markdown(f"Gegen die **sparsamste** Handsuche, die gierige (Weg/kürzester {zahl(kennzahl(HAUPTSATZ, None, 'gierig').weg)}), sind es "
                f"**{zahl(m)}-mal** so viele Stellungen (95 %: {zahl(lo)} bis {zahl(hi)}).")
st.plotly_chart(build_kurve(HAUPTSATZ, int(budget), verfahren), width="stretch", key="kurve_chart")
zeilen = ["| Verfahren | gelöst im Budget | Expansionen (Median) | Weg / kürzester |", "|---|---|---|---|"]
for art, name, titel in [("suche", v, D.GELERNT[v]) for v in D.GELERNT] + [(None, v, D.HAND[v]) for v in D.HAND]:
    k = kennzahl(HAUPTSATZ, art, name, int(budget))
    marke = "**" if name == verfahren else ""
    zeilen.append(f"| {marke}{titel}{marke} | {zahl(k.geloest, 0)} % | {zahl(k.expansionen, 0)} | {zahl(k.weg)} |")
st.markdown("\n".join(zeilen))
st.caption(
    "100 Prüflager. „Gelöst im Budget“ gilt für das eingestellte Budget, Expansionen und Weglänge für das größte (5 000). Die gelernten Werte "
    "sind Mittel über drei Netze mit verschiedenem Zufalls-Seed; das Lager oben rechnet mit dem ersten. Weniger Expansionen bei längeren "
    "Wegen sind kein reiner Gewinn: deshalb steht die Weglänge daneben."
)
st.markdown("**In Sekunden gewinnt die Hand.** Ein Netzaufruf kostet viel mehr als die Regel: Gegen die gierige Suche brauchte die Suche mit gelernter "
    "Zugwahl in zwei Messungen im geometrischen Mittel etwa 5- bis 10-mal länger, LevinTS etwa 9- bis 18-mal (NumPy, ein Rechenkern, ohne Bündeln).")

st.markdown("---")

# --- Experimente ---------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment: Lager, auf denen nie trainiert wurde")
st.caption("Trainiert wurde nur auf 6×6 mit 2 und 3 Paletten. Verglichen wird mit dem Handverfahren, das in der Weglänge am nächsten liegt.")
zeilen = ["| Lager | Handverfahren | Expansionen gelernt : Hand (95 %) | Weg / kürzester | gelöst |", "|---|---|---|---|---|"]
for satz in D.SAETZE:
    h = naechste_hand(satz, "suche", verfahren)
    m, lo, hi = verhaeltnis(satz, "suche", verfahren, h)
    g_, h_ = kennzahl(satz, "suche", verfahren), kennzahl(satz, None, h)
    zeilen.append(f"| {D.SATZ_NAMEN[satz]} | {D.HAND[h]} | {zahl(m)} ({zahl(lo)} bis {zahl(hi)}) | {zahl(g_.weg)} gegen {zahl(h_.weg)} "
                  f"| {zahl(g_.geloest, 0)} % gegen {zahl(h_.geloest, 0)} % |")
st.markdown("\n".join(zeilen))

st.subheader("🔬 Experiment: Woher die Zugwahl gelernt ist")
st.caption("Dieselbe Netzarchitektur, anders gelernt: aus Stichproben der vollständigen Zustandstabellen der Übungslager statt aus den Wegen der "
           "eigenen Suche, mit 4 000 statt 18 000 Lernschritten.")
zeilen = ["| Lager | gelernt aus | Expansionen (Median) | gelöst | Weg / kürzester |", "|---|---|---|---|---|"]
for satz in D.SAETZE:
    for art, titel in (("suche", "Wegen der eigenen Suche"), ("tabelle", "Zustandstabellen")):
        k = kennzahl(satz, art, "phs_hand")
        zeilen.append(f"| {D.SATZ_NAMEN[satz]} | {titel} | {zahl(k.expansionen, 0)} | {zahl(k.geloest, 0)} % | {zahl(k.weg)} |")
st.markdown("\n".join(zeilen))
st.markdown("Beide mit PHS\\* und der Schätzung von Hand. In dieser Messung untersucht das Netz aus eigenen Wegen weniger Stellungen, das aus den "
            "Tabellen findet kürzere Wege. Wie das Netz aus eigenen Wegen entsteht, zeigt das nächste Stück der Reihe.")

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    """
| Annahme | Was passiert, wenn sie verletzt ist |
|---|---|
| **Die Suche soll kurze Wege finden** | PHS\\* und LevinTS sind darauf nicht ausgelegt. Es gibt keine Zusage zur Weglänge. |
| **Besuchte Stellungen werden verworfen** | So ist hier gemessen. Die veröffentlichte Schranke gilt für die Baumsuche und für ein Verwerfen unter Zusatzbedingungen; hier wird sie nicht zugesagt. |
| **Lager wie beim Training** | Gemessen sind 6×6 und 7×7 mit 3 Paletten und 6×6 mit 4 Paletten. Über größere Lager sagt die Demo nichts. |
| **Rechenzeit spielt keine Rolle** | Sie spielt eine: Die Netzsuche ist in Sekunden langsamer, weil jede untersuchte Stellung durch das Netz muss (mit gelernter Schätzung auch jede neue) und das viel teurer ist als die Handregel. |
"""
)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    st.markdown(
        r"""
**Lesehilfe.** Gegeben ein Lager und eine Startstellung; gesucht eine Zugfolge zu einer Stellung, in der jede Palette auf einem Stellplatz steht.

| Symbol | Bedeutung |
|---|---|
| $n$ | Knoten im Suchbaum (eine Stellung samt Weg dorthin) |
| $g(n)$ | Zahl der Knoten auf dem Weg von der Wurzel bis $n$ (Wurzel 1) |
| $h(n)$ | geschätzte Restschritte |
| $\pi(n)$ | Produkt der Zugwahrscheinlichkeiten auf dem Weg bis $n$ |

**LevinTS.** Expandiere den offenen Knoten mit dem kleinsten $g(n) / \pi(n)$.

**PHS\*.** Expandiere den offenen Knoten mit dem kleinsten
$$\varphi(n) = \frac{g(n) + h(n)}{\pi(n)^{\,1 + h(n)/g(n)}}.$$

Die Zielprüfung geschieht beim Entnehmen; bei Gleichstand kommt der tiefere Knoten zuerst. Die Wahrscheinlichkeiten des Netzes werden zu
1 % mit der Gleichverteilung gemischt, damit kein Zug ganz ausfällt.

**Training.** Das Netz lernt aus jedem gefundenen Lösungsweg den gegangenen Zug (Kreuzentropie) und die Restschritte (Huber-Verlust). Anders als bei
Orseau und Lelis (AAAI 2021) wird der Lernschritt der Zugwahl dabei nicht mit der Zahl der Expansionen gewichtet.

**Literatur.** Orseau, Lelis: Policy-guided heuristic search with guarantees, AAAI 2021 (PHS, PHS\*). Orseau, Lelis, Lattimore, Weber:
Single-agent policy tree search with guarantees, NeurIPS 2018 (LevinTS).
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)

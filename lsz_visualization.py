"""Plotly-Figuren: das Lager mit abspielbarer Lösung und Zugpfeilen, und die Kurve „gelöst innerhalb von N Expansionen“."""

import math

import plotly.graph_objects as go

import lsu_welt
import lsz_constants as C
from lsz_evaluation import KURVE_N, kurve

_SYMBOLE = ("arrow-up", "arrow-down", "arrow-left", "arrow-right")


def _xy(welt, feld):
    z, s = divmod(feld, welt.w)
    return s, z


def _paletten(welt, zustand):
    pxy = [_xy(welt, p) for p in zustand[1]]
    farben = [C.COLOR_PALETTE_FERTIG if p in welt.ziel_set else C.COLOR_PALETTE for p in zustand[1]]
    return go.Scatter(x=[x for x, _ in pxy], y=[y for _, y in pxy], mode="markers", name="Palette",
                      marker=dict(symbol="square", size=30, color=farben, line=dict(width=2, color="#5c3d11")), hoverinfo="skip")


def _roboter(welt, zustand):
    x, y = _xy(welt, zustand[0])
    return go.Scatter(x=[x], y=[y], mode="markers", name="Roboter",
                      marker=dict(symbol="circle", size=20, color=C.COLOR_ROBOTER, line=dict(width=2, color="#ffffff")), hoverinfo="skip")


def pfeile(welt, zustand, p):
    """Ein Pfeil je möglicher Richtung am Roboter; die Größe zeigt die Wahrscheinlichkeit p[Zug] (None: keine Pfeile)."""
    xs, ys, symbole, groessen, texte = [], [], [], [], []
    if p is not None and not welt.geloest(zustand):
        x, y = _xy(welt, zustand[0])
        for a, _ in welt.nachfolger(zustand):
            dz, ds = lsu_welt.RICHTUNGEN[a]
            xs.append(x + 0.5 * ds)
            ys.append(y + 0.5 * dz)
            symbole.append(_SYMBOLE[a])
            groessen.append(6 + 16 * p[a])
            texte.append(f"{lsu_welt.ZUG_NAMEN[a]}: {100 * p[a]:.0f} %")
    return go.Scatter(x=xs, y=ys, mode="markers", name="Zugwahl", text=texte, hovertemplate="%{text}<extra></extra>",
                      marker=dict(symbol=symbole, size=groessen, color=C.COLOR_PFEIL, line=dict(width=1, color="#ffffff")))


def build_brett(welt, start, weg, vorliebe=None):
    """Lager mit Startstellung, Laufweg und Abspielknopf. weg = [(Zustand, Zug), ...]; vorliebe(Zustand) -> [p] zeigt Zugpfeile."""
    zustaende = [z for z, _ in weg]
    if weg:
        z, a = weg[-1]
        zustaende.append(dict(welt.nachfolger(z))[a])
    else:
        zustaende = [start]
    shapes = []
    for f in range(welt.N):
        x, y = _xy(welt, f)
        fuell = C.COLOR_REGAL if f in welt.lager.regale else "rgba(150,150,150,0.10)"
        shapes.append(dict(type="rect", x0=x - 0.48, x1=x + 0.48, y0=y - 0.48, y1=y + 0.48, fillcolor=fuell,
                           line=dict(width=1, color="rgba(128,128,128,0.45)"), layer="below"))
    for f in welt.ziele:
        x, y = _xy(welt, f)
        shapes.append(dict(type="circle", x0=x - 0.3, x1=x + 0.3, y0=y - 0.3, y1=y + 0.3, line=dict(width=4, color=C.COLOR_ZIEL), layer="below"))
    punkte = [_xy(welt, z[0]) for z in zustaende]
    spur = go.Scatter(x=[x for x, _ in punkte], y=[y for _, y in punkte], mode="lines", name="Weg des Roboters",
                      line=dict(width=3, color=C.COLOR_SPUR), hoverinfo="skip")

    def stand(z):
        p = None if vorliebe is None else vorliebe(z)
        return [_paletten(welt, z), _roboter(welt, z), pfeile(welt, z, p)]

    frames = [go.Frame(data=stand(z), traces=[1, 2, 3], name=str(i)) for i, z in enumerate(zustaende)]
    fig = go.Figure(data=[spur] + stand(zustaende[0]), frames=frames)
    fig.update_layout(
        shapes=shapes, showlegend=False, height=C.BRETT_HOEHE, margin=dict(l=5, r=5, t=5, b=45),
        xaxis=dict(range=[-0.55, welt.w - 0.45], visible=False, fixedrange=True),
        yaxis=dict(range=[welt.h - 0.45, -0.55], visible=False, fixedrange=True, scaleanchor="x"),
        updatemenus=[dict(type="buttons", direction="left", x=0.0, y=-0.02, xanchor="left", yanchor="top", showactive=False, buttons=[
            dict(label="▶ Lösung abspielen", method="animate",
                 args=[None, dict(frame=dict(duration=300, redraw=True), transition=dict(duration=0), fromcurrent=False)]),
            dict(label="⏮ Start", method="animate", args=[["0"], dict(frame=dict(duration=0, redraw=True), mode="immediate")]),
        ])],
    )
    return fig


def build_kurve(satz: str, budget: int, aktiv: str):
    """Anteil gelöst innerhalb von N Expansionen; `aktiv` ist das oben gezeigte gelernte Verfahren."""
    fig = go.Figure()
    reihen = (
        ("Zugwahl gelernt, Schätzung von Hand", "suche", "phs_hand", C.COLOR_NETZ, "solid"),
        ("Zugwahl und Schätzung gelernt", "suche", "phs_netz", C.COLOR_NETZ, "dash"),
        ("nur die gelernte Zugwahl (LevinTS)", "suche", "levin", C.COLOR_NETZ, "dot"),
        ("PHS* ohne Vorliebe, Schätzung von Hand", None, "phs_ohne", C.COLOR_HAND, "solid"),
        ("gierige Suche von Hand", None, "gierig", C.COLOR_HAND, "dash"),
        ("A* von Hand, w = 5", None, "w5", C.COLOR_HAND, "dot"),
        ("A* von Hand, w = 1 (kürzester Weg)", None, "w1", C.COLOR_GRAU, "solid"),
    )
    for titel, art, verfahren, farbe, strich in reihen:
        fig.add_trace(go.Scatter(x=list(KURVE_N), y=kurve(satz, art, verfahren), mode="lines+markers", name=titel,
                                 line=dict(color=farbe, width=4 if verfahren == aktiv else 2, dash=strich), marker=dict(size=5),
                                 hovertemplate="bis %{x} Expansionen: %{y:.0f} % gelöst<extra>" + titel + "</extra>"))
    fig.add_vline(x=budget, line_width=1, line_color="rgba(128,128,128,0.8)")
    # Beschriftungen zählen auf logarithmischen Achsen in Zehnerpotenzen, Linien in Datenwerten.
    fig.add_annotation(x=math.log10(budget), y=1.02, yref="paper", text="Budget", showarrow=False, yanchor="bottom")
    fig.update_layout(
        height=540, margin=dict(l=10, r=10, t=25, b=10), legend=dict(orientation="h", y=-0.2, yanchor="top"),
        xaxis=dict(title="Expansionen (logarithmisch)", type="log", fixedrange=True, tickmode="array",
                   tickvals=[25, 50, 100, 250, 500, 1000, 2500, 5000], ticktext=["25", "50", "100", "250", "500", "1 000", "2 500", "5 000"]),
        yaxis=dict(title="gelöst (%)", range=[0, 102], fixedrange=True),
    )
    return fig

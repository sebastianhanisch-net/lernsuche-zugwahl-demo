"""Palettenlager: ein Lagerroboter schiebt Paletten auf Stellplätze. Er kann nicht ziehen.

Raster h x w (nur Innenfläche, der Rand ist Wand), darin Regale (gesperrte Felder), k Paletten und k Stellplätze. Feld = Zeile * w + Spalte,
vier Züge (0 oben, 1 unten, 2 links, 3 rechts). Zustand = (Roboterfeld, sortierte Palettenfelder); jeder Schritt kostet 1.

Handschätzung h_hand (überschätzt nie, siehe tests/test_oracle_*): kleinste Summe der Schubabstände Palette -> Stellplatz über alle
Zuordnungen (jede Palette allein gerechnet) plus (Laufweg des Roboters zur nächsten Palette - 1). Vor dem ersten Schub gibt es keine Schübe,
deshalb zählen diese Schritte nicht doppelt. Erkannte Sackgassen: keine Zuordnung mit endlichem Schubweg oder ein voller 2x2-Block (Wand,
Regal, Palette) mit mindestens einer Palette, die nicht auf einem Stellplatz steht."""

from collections import deque
from dataclasses import dataclass
from itertools import permutations

import numpy as np

INF = 10 ** 6
RICHTUNGEN = ((-1, 0), (1, 0), (0, -1), (0, 1))
ZUG_NAMEN = ("oben", "unten", "links", "rechts")
GEGEN = (1, 0, 3, 2)


@dataclass(frozen=True)
class Lager:
    h: int
    w: int
    regale: tuple  # gesperrte Felder
    ziele: tuple   # Stellplätze (sortiert)

    @property
    def frei(self) -> tuple:
        return tuple(f for f in range(self.h * self.w) if f not in self.regale)


def nachbar(lager: Lager, feld: int, a: int) -> int:
    """Nachbarfeld in Richtung a oder -1 (Rand oder Regal)."""
    z, s = divmod(feld, lager.w)
    z, s = z + RICHTUNGEN[a][0], s + RICHTUNGEN[a][1]
    if not (0 <= z < lager.h and 0 <= s < lager.w):
        return -1
    f = z * lager.w + s
    return -1 if f in lager.regale else f


class Lagerwelt:
    def __init__(self, lager: Lager, k: int):
        self.lager, self.k = lager, k
        self.h, self.w = lager.h, lager.w
        self.N = self.h * self.w
        self.nbr = [[nachbar(lager, f, a) if f not in lager.regale else -1 for a in range(4)] for f in range(self.N)]
        self.ziele = tuple(lager.ziele)
        self.ziel_set = frozenset(lager.ziele)
        self.D = self._schubabstand()     # D[Feld][Stellplatz]
        self.R = self._laufabstand()      # R[von][nach]
        self.perms = list(permutations(range(k)))
        self._h = {}

    def _schubabstand(self):
        D = [[INF] * self.k for _ in range(self.N)]
        for j, z in enumerate(self.ziele):
            D[z][j] = 0
            rand = deque([z])
            while rand:
                q = rand.popleft()
                for a in range(4):
                    p = self.nbr[q][GEGEN[a]]                    # p + a = q
                    if p < 0 or self.nbr[p][GEGEN[a]] < 0:       # hinter p muss der Roboter stehen können
                        continue
                    if D[p][j] > D[q][j] + 1:
                        D[p][j] = D[q][j] + 1
                        rand.append(p)
        return D

    def _laufabstand(self):
        R = [[INF] * self.N for _ in range(self.N)]
        for s in self.lager.frei:
            R[s][s] = 0
            rand = deque([s])
            while rand:
                q = rand.popleft()
                for a in range(4):
                    p = self.nbr[q][a]
                    if p >= 0 and R[s][p] > R[s][q] + 1:
                        R[s][p] = R[s][q] + 1
                        rand.append(p)
        return R

    def geloest(self, z) -> bool:
        return z[1] == self.ziele

    def nachfolger(self, z):
        """Liste (Zug, neuer Zustand); wirkungslose Züge fehlen."""
        rob, pal = z
        aus = []
        for a in range(4):
            f = self.nbr[rob][a]
            if f < 0:
                continue
            if f not in pal:
                aus.append((a, (f, pal)))
                continue
            g = self.nbr[f][a]
            if g < 0 or g in pal:
                continue
            aus.append((a, (f, tuple(sorted([p for p in pal if p != f] + [g])))))
        return aus

    def h_hand(self, z) -> int:
        """Untere Schranke für die Restschritte; INF = erkannte Sackgasse."""
        wert = self._h.get(z)
        if wert is not None:
            return wert
        rob, pal = z
        if pal == self.ziele:
            wert = 0
        else:
            D = self.D
            summe = min(sum(D[pal[j]][p[j]] for j in range(self.k)) for p in self.perms)
            if summe >= INF or self._block(pal):
                wert = INF
            else:
                weg = min(self.R[rob][p] for p in pal)
                wert = INF if weg >= INF else summe + max(weg - 1, 0)
        self._h[z] = wert
        return wert

    def _block(self, pal) -> bool:
        regale, h, w = self.lager.regale, self.h, self.w
        besetzt = set(pal)
        for p in pal:
            z0, s0 = divmod(p, w)
            for dz in (-1, 0):
                for ds in (-1, 0):
                    z, s = z0 + dz, s0 + ds
                    voll, offen = True, False
                    for zz, ss in ((z, s), (z + 1, s), (z, s + 1), (z + 1, s + 1)):
                        if not (0 <= zz < h and 0 <= ss < w):
                            continue
                        f = zz * w + ss
                        if f in besetzt:
                            offen = offen or f not in self.ziel_set
                        elif f not in regale:
                            voll = False
                            break
                    if voll and offen:
                        return True
        return False

    def eingaben(self, zustaende):
        """Netzeingaben (X [B, N, 4] mit den Kanälen frei, Stellplatz, Palette, Roboter; Roboterfeld [B])."""
        B = len(zustaende)
        X = np.zeros((B, self.N, 4), dtype=np.float32)
        X[:, list(self.lager.frei), 0] = 1
        X[:, list(self.ziele), 1] = 1
        rob = np.array([z[0] for z in zustaende], dtype=np.int64)
        pal = np.array([z[1] for z in zustaende], dtype=np.int64)
        n = np.arange(B)
        X[n[:, None], pal, 2] = 1
        X[n, rob, 3] = 1
        return X, rob

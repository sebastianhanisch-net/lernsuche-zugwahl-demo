"""Vortrainiertes Faltungsnetz (nur Auswertung, numpy): je Zustand eine Zugvorliebe und eine Restschätzung.

Acht Faltungsschichten (Nachbarschaft Mitte und vier Richtungen, 32 Kanäle, Restverbindungen), danach Merkmale am Roboterfeld und an seinen
Nachbarn samt Mittel und Maximum über alle Felder; dadurch hängt kein Gewicht an der Brettgröße. Trainiert wird hier nicht; die Gewichte
liegen in netze/*.npz."""

import numpy as np

H_SKALA = 10.0       # Netzausgabe mal H_SKALA = geschätzte Restschritte
H_MAX = 80.0         # Schätzungen werden auf [0, H_MAX] begrenzt


def _nachbarschaft(h: int, w: int) -> np.ndarray:
    """idx [N, 5] mit Werten in 0..N; N ist das Randfeld (liefert Nullen)."""
    versatz = ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1))
    N = h * w
    idx = np.full((N, 5), N, dtype=np.int64)
    for z in range(h):
        for s in range(w):
            for j, (dz, ds) in enumerate(versatz):
                if 0 <= z + dz < h and 0 <= s + ds < w:
                    idx[z * w + s, j] = (z + dz) * w + s + ds
    return idx


class Netz:
    def __init__(self, gewichte: dict):
        self.p = gewichte
        self.C = int(gewichte["meta"][0])
        self.L = int(gewichte["meta"][1])
        self._idx = {}

    @classmethod
    def lade(cls, pfad) -> "Netz":
        with np.load(pfad) as d:
            return cls({k: d[k] for k in d.files})

    def vor(self, X: np.ndarray, rob: np.ndarray, h: int, w: int):
        """X [B, N, 4], rob [B] -> (Logits [B, 4], Restschätzung roh [B])."""
        p, C = self.p, self.C
        if (h, w) not in self._idx:
            self._idx[(h, w)] = _nachbarschaft(h, w)
        idx = self._idx[(h, w)]
        B, N, _ = X.shape
        A = X
        for l in range(self.L):
            c = A.shape[2]
            rand = np.concatenate([A, np.zeros((B, 1, c), np.float32)], axis=1)
            G = rand[:, idx].reshape(B * N, 5 * c)
            Z = np.maximum(G @ p[f"W{l}"] + p[f"b{l}"], 0).reshape(B, N, C)
            A = Z + A if c == C else Z
        rand = np.concatenate([A, np.zeros((B, 1, C), np.float32)], axis=1)
        b = np.arange(B)
        orte = np.concatenate([rob[:, None], idx[rob, 1:]], axis=1)          # Roboterfeld und seine vier Nachbarn
        lokal = rand[b[:, None], orte].reshape(B, 5 * C)
        e = np.concatenate([lokal, A.mean(1), A.max(1)], axis=1)
        a1 = np.maximum(e @ p["Wh"] + p["bh"], 0)
        o = a1 @ p["Wo"] + p["bo"]
        return o[:, :4], o[:, 4]


class Orakel:
    """Netz für ein Lager. Ausgaben werden gerundet (h auf 0,01, Wahrscheinlichkeiten auf 0,0001), damit kleinste Unterschiede der
    Rechenbibliotheken die Reihenfolge der Suche nicht ändern."""

    def __init__(self, netz: Netz, welt):
        self.netz, self.welt = netz, welt
        self.cache = {}

    def holen(self, zustaende):
        """Je Zustand (h, [p oben, unten, links, rechts])."""
        neu = [z for z in dict.fromkeys(zustaende) if z not in self.cache]
        if neu:
            X, rob = self.welt.eingaben(neu)
            logit, roh = self.netz.vor(X, rob, self.welt.h, self.welt.w)
            logit = np.asarray(logit, dtype=np.float64)
            e = np.exp(logit - logit.max(1, keepdims=True))
            P = np.round(e / e.sum(1, keepdims=True), 4)
            H = np.round(np.clip(np.asarray(roh, dtype=np.float64) * H_SKALA, 0.0, H_MAX), 2)
            for z, p, hh in zip(neu, P, H):
                self.cache[z] = (float(hh), p.tolist())
        return [self.cache[z] for z in zustaende]

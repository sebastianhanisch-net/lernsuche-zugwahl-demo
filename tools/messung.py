"""Erzeugt daten/messung.json aus den Netzen in netze/. Aufruf (im Repo-Ordner): python tools/messung.py [Prozesse]

Prüflager (nie im Training, auch nicht gespiegelt oder gedreht): Nummern ab 10 000 der Lagerfamilie aus lsu_tabelle.
Je Verfahren und Lager: [gelöst (0/1), Weglänge, Expansionen, Netzaufrufe]. Budget 5 000 Expansionen."""

import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_v] = "1"

WURZEL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, WURZEL)

import lsz_daten as D  # noqa: E402


def _ein_lager(auftrag):
    satz, i = auftrag
    return satz, i, D.messe_lager(satz, i)


def main(prozesse=4):
    auftraege = [(satz, i) for satz, (_, _, _, anzahl) in D.SAETZE.items() for i in range(anzahl)]
    ergebnis = {satz: {"optimum": [None] * n, "verfahren": {}} for satz, (_, _, _, n) in D.SAETZE.items()}
    with ProcessPoolExecutor(prozesse) as pool:
        for nr, (satz, i, (opt, werte)) in enumerate(pool.map(_ein_lager, auftraege), 1):
            ergebnis[satz]["optimum"][i] = opt
            for name, wert in werte.items():
                ergebnis[satz]["verfahren"].setdefault(name, [None] * D.SAETZE[satz][3])[i] = wert
            if nr % 10 == 0:
                print(f"{nr}/{len(auftraege)} Lager", flush=True)
    os.makedirs(os.path.join(WURZEL, "daten"), exist_ok=True)
    with open(D.PFAD, "w", encoding="utf-8", newline="\n") as f:
        json.dump(ergebnis, f, separators=(",", ":"))
    print("FERTIG")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 4)

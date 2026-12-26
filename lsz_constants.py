"""Konstanten: Regler-Grenzen, Farben und Presets."""

LAGER_MAX = 99                     # die 100 Prüflager 6x6 mit 3 Paletten
DEFAULT_LAGER = 0
BUDGETS = (25, 50, 100, 200, 500, 1000, 5000)
DEFAULT_BUDGET = 500
BRETT_HOEHE = 400

COLOR_REGAL = "#6b6b6b"
COLOR_ZIEL = "#2F6B65"
COLOR_PALETTE = "#d9a441"
COLOR_PALETTE_FERTIG = "#7fb08a"
COLOR_ROBOTER = "#4c78a8"
COLOR_SPUR = "rgba(76,120,168,0.45)"
COLOR_PFEIL = "#c0392b"
COLOR_HAND = "#9a6b00"
COLOR_NETZ = "#2F6B65"
COLOR_GRAU = "#888888"

# Drei Beispiele sind ausgesucht (nicht typisch): sie zeigen einen Gewinn, ein Versagen und die Zugwahl allein.
PRESETS = {
    "Lager 0, Budget 500": {"lager": 0, "budget": 500, "nur_zugwahl": False},
    "Knappes Budget": {"lager": 33, "budget": 100, "nur_zugwahl": False},
    "Netz liegt daneben": {"lager": 44, "budget": 200, "nur_zugwahl": False},
    "Nur die Zugwahl": {"lager": 7, "budget": 500, "nur_zugwahl": True},
}
PRESET_HELP = {
    "Lager 0, Budget 500": "Das erste Prüflager mit mittlerem Budget.",
    "Knappes Budget": "Ausgesuchtes Lager: in 100 Expansionen löst es nur die Suche mit gelernter Zugwahl.",
    "Netz liegt daneben": "Ausgesuchtes Lager: in 200 Expansionen löst die gierige Suche von Hand, die gezeigte gelernte Suche nicht.",
    "Nur die Zugwahl": "Ausgesuchtes Lager: auch ohne Schätzung weniger Stellungen und ein kürzerer Weg.",
}

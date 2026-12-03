"""Couleur néon de chaque source, partagée entre le QML et le visualiseur 3D."""

from __future__ import annotations

STEM_COLORS = {
    "vocals": "#4ade80",  # vert
    "drums": "#fb923c",  # orange
    "bass": "#38bdf8",  # bleu
    "other": "#c084fc",  # violet
    "guitar": "#facc15",  # jaune
    "piano": "#f472b6",  # rose
}
FALLBACK = "#94a3b8"


def stem_color(stem: str) -> str:
    if stem.startswith("no_"):
        return "#22d3ee"  # cyan pour l'instrumental / « sans … »
    return STEM_COLORS.get(stem, FALLBACK)


def hex_to_rgb(color: str) -> tuple[float, float, float]:
    c = color.lstrip("#")
    return tuple(int(c[i : i + 2], 16) / 255 for i in (0, 2, 4))  # type: ignore[return-value]

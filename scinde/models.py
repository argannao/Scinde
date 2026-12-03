"""Catalogue des modèles Demucs proposés dans Scinde."""

from __future__ import annotations

from dataclasses import dataclass

STEMS_4 = ("drums", "bass", "other", "vocals")

STEM_LABELS = {
    "drums": "Batterie",
    "bass": "Basse",
    "other": "Autres",
    "vocals": "Voix",
    "guitar": "Guitare",
    "piano": "Piano",
}


def stem_label(stem: str) -> str:
    """Nom affichable d'une piste ; gère aussi les pistes « no_xxx » du mode 2 pistes."""
    if stem.startswith("no_"):
        base = stem[3:]
        return "Instrumental" if base == "vocals" else f"Sans {STEM_LABELS.get(base, base).lower()}"
    return STEM_LABELS.get(stem, stem.capitalize())


@dataclass(frozen=True)
class ModelInfo:
    name: str
    label: str
    stems: tuple[str, ...]
    description: str


MODELS: dict[str, ModelInfo] = {
    m.name: m
    for m in (
        ModelInfo("htdemucs", "Standard", STEMS_4, "Rapide, bonne qualité. Le bon choix par défaut."),
        ModelInfo("htdemucs_ft", "Haute qualité", STEMS_4, "Meilleure séparation, environ 4x plus lent."),
        ModelInfo(
            "htdemucs_6s",
            "6 pistes",
            STEMS_4 + ("guitar", "piano"),
            "Ajoute guitare et piano (le piano reste peu fiable).",
        ),
        ModelInfo("mdx_extra", "MDX Extra", STEMS_4, "Ancienne génération, parfois meilleure sur les voix."),
    )
}

DEFAULT_MODEL = "htdemucs"


def get_model_info(name: str) -> ModelInfo:
    try:
        return MODELS[name]
    except KeyError:
        raise ValueError(f"Modèle inconnu : {name!r} (disponibles : {', '.join(MODELS)})") from None

"""Réglages persistants (settings.json dans le dossier de l'appli)."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

from .export import FORMATS
from .models import DEFAULT_MODEL, MODELS
from .paths import app_dir, default_output_dir


@dataclass
class Settings:
    output_dir: str = field(default_factory=lambda: str(default_output_dir()))  # dossier d'export
    export_merge: bool = False  # exporter les pistes choisies en un seul fichier
    model: str = DEFAULT_MODEL
    fmt: str = "wav"  # format d'export
    mp3_bitrate: int = 320
    wav_bits: int = 24  # 16, 24 ou 32 (float)
    device: str = "auto"  # auto, cuda, cpu
    two_stems: str | None = None  # ex. "vocals" → voix + instrumental
    shifts: int = 1  # passes supplémentaires : meilleur résultat, plus lent
    last_version: str = ""  # pour annoncer « Scinde est passé en vX » après une mise à jour

    def validate(self) -> None:
        if self.model not in MODELS:
            self.model = DEFAULT_MODEL
        if self.fmt not in FORMATS:
            self.fmt = "wav"
        if self.wav_bits not in (16, 24, 32):
            self.wav_bits = 24
        if self.device not in ("auto", "cuda", "cpu"):
            self.device = "auto"
        self.mp3_bitrate = min(max(int(self.mp3_bitrate), 96), 320)
        self.shifts = min(max(int(self.shifts), 1), 10)

    @classmethod
    def path(cls) -> Path:
        return app_dir() / "settings.json"

    @classmethod
    def load(cls) -> "Settings":
        known = {f.name for f in fields(cls)}
        try:
            raw = json.loads(cls.path().read_text(encoding="utf-8"))
            s = cls(**{k: v for k, v in raw.items() if k in known})
        except (OSError, ValueError, TypeError):
            s = cls()
        s.validate()
        return s

    def save(self) -> None:
        self.validate()
        tmp = self.path().with_suffix(".tmp")
        tmp.write_text(json.dumps(asdict(self), indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.path())

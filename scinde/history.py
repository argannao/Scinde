"""Historique des séparations (history.json dans le dossier de l'appli)."""

from __future__ import annotations

import json
import shutil
import threading
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path

from .paths import app_dir
from .separator import SeparationResult


@dataclass
class HistoryEntry:
    id: str
    source: str
    title: str
    model: str
    folder: str
    stems: dict[str, str]
    duration: float
    elapsed: float
    device: str
    url: str | None = None
    created: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))

    @property
    def available(self) -> bool:
        """Faux si l'utilisateur a supprimé ou déplacé les pistes depuis."""
        return all(Path(p).is_file() for p in self.stems.values())

    @property
    def stem_paths(self) -> dict[str, Path]:
        return {k: Path(v) for k, v in self.stems.items()}


class History:
    def __init__(self, path: Path | None = None):
        self.path = path or app_dir() / "history.json"
        self._lock = threading.Lock()
        self._entries: list[HistoryEntry] = self._load()

    def _load(self) -> list[HistoryEntry]:
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            known = set(HistoryEntry.__dataclass_fields__)
            return [HistoryEntry(**{k: v for k, v in e.items() if k in known}) for e in raw]
        except (OSError, ValueError, TypeError):
            return []

    def _save(self) -> None:
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps([asdict(e) for e in self._entries], indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.path)

    def entries(self) -> list[HistoryEntry]:
        """Du plus récent au plus ancien."""
        with self._lock:
            return list(reversed(self._entries))

    def get(self, entry_id: str) -> HistoryEntry | None:
        with self._lock:
            return next((e for e in self._entries if e.id == entry_id), None)

    def add(self, result: SeparationResult) -> HistoryEntry:
        entry = HistoryEntry(
            id=uuid.uuid4().hex[:12],
            source=str(result.source),
            title=result.title,
            model=result.model,
            folder=str(result.folder),
            stems={k: str(v) for k, v in result.stems.items()},
            duration=round(result.duration, 2),
            elapsed=round(result.elapsed, 2),
            device=result.device,
            url=result.url,
        )
        with self._lock:
            self._entries.append(entry)
            self._save()
        return entry

    def remove(self, entry_id: str, delete_files: bool = False) -> bool:
        with self._lock:
            entry = next((e for e in self._entries if e.id == entry_id), None)
            if entry is None:
                return False
            self._entries.remove(entry)
            self._save()
        if delete_files:
            shutil.rmtree(entry.folder, ignore_errors=True)
        return True

    def prune_missing(self) -> int:
        """Retire les entrées dont les fichiers n'existent plus ; renvoie leur nombre."""
        with self._lock:
            before = len(self._entries)
            self._entries = [e for e in self._entries if e.available]
            removed = before - len(self._entries)
            if removed:
                self._save()
        return removed

    def clear(self) -> None:
        with self._lock:
            self._entries.clear()
            self._save()

"""Lecteur exposé au QML : pistes, transport, niveaux et spectre pour le visualiseur 3D."""

from __future__ import annotations

import time

import numpy as np
from PySide6.QtCore import Property, QObject, QTimer, Signal, Slot

from ..history import HistoryEntry
from ..mixer import Mixer
from ..models import stem_label
from .colors import stem_color
from .listmodel import DictListModel

BANDS = 32
FFT_SIZE = 2048


class Player(QObject):
    loadedChanged = Signal()
    stateChanged = Signal()
    positionChanged = Signal()
    error = Signal(str)
    _ended = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.mixer = Mixer()
        self.mixer.on_end = self._ended.emit  # thread audio → thread Qt
        self._ended.connect(self._on_end)
        self._tracks = DictListModel(["stem", "label", "tone", "volume", "muted", "solo", "level"], self)
        self._entry: HistoryEntry | None = None

        # Analyse : spectre lissé (pistes × bandes) et niveaux, lus par le visualiseur.
        self.spectrum = np.zeros((0, BANDS), dtype=np.float32)
        self.levels = np.zeros(0, dtype=np.float32)
        self._window = np.hanning(FFT_SIZE).astype(np.float32)
        self._edges = self._band_edges(44100)
        self._last_analysis = 0.0

        self._timer = QTimer(self, interval=33)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    # -- propriétés --------------------------------------------------------------
    @Property(bool, notify=loadedChanged)
    def loaded(self) -> bool:
        return self._entry is not None

    @Property(str, notify=loadedChanged)
    def title(self) -> str:
        return self._entry.title if self._entry else ""

    @Property(str, notify=loadedChanged)
    def entryId(self) -> str:
        return self._entry.id if self._entry else ""

    @Property(float, notify=loadedChanged)
    def duration(self) -> float:
        return self.mixer.duration

    @Property(QObject, constant=True)
    def tracks(self) -> DictListModel:
        return self._tracks

    @Property(bool, notify=stateChanged)
    def playing(self) -> bool:
        return self.mixer.playing

    @Property(float, notify=positionChanged)
    def position(self) -> float:
        return self.mixer.position

    def _get_loop(self) -> bool:
        return self.mixer.loop

    def _set_loop(self, v: bool) -> None:
        self.mixer.loop = bool(v)
        self.stateChanged.emit()

    loop = Property(bool, _get_loop, _set_loop, notify=stateChanged)

    def _get_master(self) -> float:
        return self.mixer.master

    def _set_master(self, v: float) -> None:
        self.mixer.set_master(v)
        self.stateChanged.emit()

    master = Property(float, _get_master, _set_master, notify=stateChanged)

    # -- chargement --------------------------------------------------------------
    def load_entry(self, entry: HistoryEntry) -> None:
        self.mixer.close()
        self.mixer.load(entry.stem_paths)
        self._entry = entry
        self._edges = self._band_edges(self.mixer.samplerate)
        n = len(self.mixer.tracks)
        self.spectrum = np.zeros((n, BANDS), dtype=np.float32)
        self.levels = np.zeros(n, dtype=np.float32)
        self._tracks.set_items(
            [
                {"stem": t.name, "label": stem_label(t.name), "tone": stem_color(t.name),
                 "volume": 1.0, "muted": False, "solo": False, "level": 0.0}
                for t in self.mixer.tracks
            ]
        )
        self.loadedChanged.emit()
        self.stateChanged.emit()
        self.positionChanged.emit()

    def unload(self) -> None:
        self.mixer.unload()
        self._entry = None
        self._tracks.set_items([])
        self.spectrum = np.zeros((0, BANDS), dtype=np.float32)
        self.levels = np.zeros(0, dtype=np.float32)
        self.loadedChanged.emit()
        self.stateChanged.emit()

    def stem_names(self) -> list[str]:
        return [t.name for t in self.mixer.tracks]

    # -- commandes ---------------------------------------------------------------
    @Slot()
    def toggle(self) -> None:
        try:
            self.mixer.toggle()
        except Exception as exc:  # pas de sortie audio, pilote occupé…
            self.mixer.pause()
            self.error.emit(f"Lecture impossible : {exc}")
        self.stateChanged.emit()

    @Slot()
    def stop(self) -> None:
        self.mixer.stop()
        self.stateChanged.emit()
        self.positionChanged.emit()

    @Slot(float)
    def seek(self, seconds: float) -> None:
        self.mixer.seek(seconds)
        self.positionChanged.emit()

    @Slot(int, float)
    def setVolume(self, row: int, volume: float) -> None:
        self._set_track(row, "volume", volume, self.mixer.set_volume)

    @Slot(int, bool)
    def setMuted(self, row: int, muted: bool) -> None:
        self._set_track(row, "muted", muted, self.mixer.set_muted)

    @Slot(int, bool)
    def setSolo(self, row: int, solo: bool) -> None:
        self._set_track(row, "solo", solo, self.mixer.set_solo)

    @Slot()
    def reset(self) -> None:
        self.mixer.reset()
        for row in range(self._tracks.rowCount()):
            self._tracks.update(row, {"volume": 1.0, "muted": False, "solo": False})
        self.stateChanged.emit()

    def _set_track(self, row: int, key: str, value, setter) -> None:
        if 0 <= row < len(self.mixer.tracks):
            setter(self.mixer.tracks[row].name, value)
            self._tracks.update(row, {key: value})

    def _on_end(self) -> None:
        self.stateChanged.emit()
        self.positionChanged.emit()

    # -- analyse -----------------------------------------------------------------
    @staticmethod
    def _band_edges(sr: int) -> np.ndarray:
        """Bornes (en bins FFT) de bandes logarithmiques de 30 Hz à 16 kHz."""
        freqs = np.geomspace(30, min(16000, sr / 2 - 1), BANDS + 1)
        edges = np.round(freqs * FFT_SIZE / sr).astype(int)
        for i in range(1, len(edges)):
            edges[i] = max(edges[i], edges[i - 1] + 1)
        return edges

    def analyze(self) -> None:
        """Met à jour spectrum et levels (appelé par le visualiseur à chaque image)."""
        now = time.perf_counter()
        dt = min(now - self._last_analysis, 0.1) if self._last_analysis else 1 / 60
        self._last_analysis = now
        n = len(self.mixer.tracks)
        if n == 0:
            return
        target = np.zeros((n, BANDS), dtype=np.float32)
        level = np.zeros(n, dtype=np.float32)
        if self.mixer.playing:
            data = self.mixer._data  # (pistes, échantillons, 2), lecture seule
            start = self.mixer._pos
            chunk = data[:, start : start + FFT_SIZE].mean(axis=2)
            if chunk.shape[1] == FFT_SIZE:
                gains = self.mixer.gains()
                mag = np.abs(np.fft.rfft(chunk * self._window, axis=1)) / (FFT_SIZE / 4)
                lo, hi = self._edges[:-1], self._edges[1:]
                csum = np.concatenate([np.zeros((n, 1)), np.cumsum(mag, axis=1)], axis=1)
                bands = (csum[:, hi] - csum[:, lo]) / (hi - lo)
                db = 20 * np.log10(bands + 1e-9)
                target = np.clip((db + 72) / 60, 0, 1).astype(np.float32) * np.minimum(gains, 1.5)[:, None]
                rms = np.sqrt((chunk**2).mean(axis=1)) * gains
                level = np.clip(rms * 3.2, 0, 1).astype(np.float32)
        # Attaque rapide, retombée douce, indépendantes de la fréquence d'images.
        up = 1 - 0.25 ** (dt * 60)
        down = 1 - 0.90 ** (dt * 60)
        rate = np.where(target > self.spectrum, up, down)
        self.spectrum += (target - self.spectrum) * rate
        lrate = np.where(level > self.levels, up, down)
        self.levels += (level - self.levels) * lrate

    def _tick(self) -> None:
        if self.mixer.playing:
            self.positionChanged.emit()
        if len(self.levels) == self._tracks.rowCount():
            for row, lvl in enumerate(self.levels):
                self._tracks.update(row, {"level": round(float(lvl), 3)})

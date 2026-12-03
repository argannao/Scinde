"""Lecteur / mixeur des pistes séparées : volume, mute et solo par piste, lecture, position.

Toutes les pistes sont gardées en mémoire dans un seul tableau (pistes, n, canaux) ;
le mixage est un simple produit pondéré, fait bloc par bloc dans le callback audio.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import numpy as np

from .export import write_audio


@dataclass
class Track:
    name: str
    volume: float = 1.0  # 0..2 (1 = niveau d'origine)
    muted: bool = False
    solo: bool = False


class Mixer:
    def __init__(self, blocksize: int = 1024):
        self.blocksize = blocksize
        self.samplerate = 44100
        self.tracks: list[Track] = []
        self.master = 1.0
        self.loop = False
        self._data = np.zeros((0, 0, 2), dtype=np.float32)
        self._pos = 0
        self._playing = False
        self._stream = None
        self._lock = threading.RLock()
        self.on_end: Callable[[], None] | None = None  # appelé depuis le thread audio

    # -- chargement --------------------------------------------------------
    def load(self, stems: dict[str, str | Path]) -> None:
        import soundfile as sf

        self.stop()
        arrays, names, sr = [], [], None
        for name, path in stems.items():
            data, file_sr = sf.read(str(path), dtype="float32", always_2d=True)
            if sr is None:
                sr = file_sr
            elif file_sr != sr:
                raise ValueError(f"Taux d'échantillonnage différent pour {name} ({file_sr} au lieu de {sr}).")
            if data.shape[1] == 1:
                data = np.repeat(data, 2, axis=1)
            arrays.append(data[:, :2])
            names.append(name)
        if not arrays:
            raise ValueError("Aucune piste à charger.")
        # Le MP3 peut ajouter quelques échantillons : on aligne sur la plus longue.
        length = max(a.shape[0] for a in arrays)
        data = np.zeros((len(arrays), length, 2), dtype=np.float32)
        for i, a in enumerate(arrays):
            data[i, : a.shape[0]] = a
        with self._lock:
            self._data = data
            self.samplerate = sr
            self.tracks = [Track(n) for n in names]
            self._pos = 0

    def unload(self) -> None:
        self.close()
        with self._lock:
            self._data = np.zeros((0, 0, 2), dtype=np.float32)
            self.tracks = []
            self._pos = 0

    # -- réglages des pistes -------------------------------------------------
    def track(self, name: str) -> Track:
        for t in self.tracks:
            if t.name == name:
                return t
        raise KeyError(name)

    def set_volume(self, name: str, volume: float) -> None:
        self.track(name).volume = float(min(max(volume, 0.0), 2.0))

    def set_muted(self, name: str, muted: bool) -> None:
        self.track(name).muted = bool(muted)

    def set_solo(self, name: str, solo: bool) -> None:
        self.track(name).solo = bool(solo)

    def set_master(self, volume: float) -> None:
        self.master = float(min(max(volume, 0.0), 2.0))

    def reset(self) -> None:
        for t in self.tracks:
            t.volume, t.muted, t.solo = 1.0, False, False
        self.master = 1.0

    def gains(self) -> np.ndarray:
        """Gain effectif par piste : le solo l'emporte, le mute coupe toujours."""
        any_solo = any(t.solo for t in self.tracks)
        g = [
            0.0 if t.muted or (any_solo and not t.solo) else t.volume
            for t in self.tracks
        ]
        return np.asarray(g, dtype=np.float32) * self.master

    # -- rendu -----------------------------------------------------------------
    @property
    def frames(self) -> int:
        return self._data.shape[1]

    @property
    def duration(self) -> float:
        return self.frames / self.samplerate if self.samplerate else 0.0

    @property
    def position(self) -> float:
        return self._pos / self.samplerate if self.samplerate else 0.0

    @property
    def playing(self) -> bool:
        return self._playing

    def render(self, start: int, frames: int) -> np.ndarray:
        """Mix (frames, 2) à partir de l'échantillon start, complété par du silence en fin."""
        out = np.zeros((frames, 2), dtype=np.float32)
        chunk = self._data[:, start : start + frames]
        if chunk.shape[1]:
            out[: chunk.shape[1]] = np.tensordot(self.gains(), chunk, axes=1)
        np.clip(out, -1.0, 1.0, out=out)
        return out

    def levels(self, window: float = 0.05) -> dict[str, float]:
        """Niveau crête (0..1) de chaque piste autour de la tête de lecture, pour des VU-mètres."""
        n = int(window * self.samplerate)
        with self._lock:
            chunk = self._data[:, self._pos : self._pos + n]
            gains = self.gains()
            if chunk.shape[1] == 0:
                return {t.name: 0.0 for t in self.tracks}
            peaks = np.abs(chunk).max(axis=(1, 2)) * gains
            return {t.name: float(min(p, 1.0)) for t, p in zip(self.tracks, peaks)}

    def export_mix(self, path: str | Path, fmt: str = "wav", **kwargs) -> Path:
        """Exporte le mix actuel (ex. karaoké, piste sans batterie…) dans un fichier."""
        with self._lock:
            mix = np.tensordot(self.gains(), self._data, axes=1)
        return write_audio(path, mix, self.samplerate, fmt, **kwargs)

    # -- lecture ---------------------------------------------------------------
    def _callback(self, outdata, frames, time_info, status) -> None:
        ended = False
        with self._lock:
            if not self._playing:
                outdata.fill(0)
                return
            outdata[:] = self.render(self._pos, frames)
            self._pos += frames
            if self._pos >= self.frames:
                if self.loop:
                    self._pos = 0
                else:
                    self._pos = self.frames
                    self._playing = False
                    ended = True
        if ended and self.on_end:
            self.on_end()

    def _ensure_stream(self) -> None:
        if self._stream is None:
            import sounddevice as sd

            self._stream = sd.OutputStream(
                samplerate=self.samplerate,
                channels=2,
                dtype="float32",
                blocksize=self.blocksize,
                callback=self._callback,
            )
            self._stream.start()

    def play(self) -> None:
        if not self.frames:
            return
        with self._lock:
            if self._pos >= self.frames:
                self._pos = 0
            self._playing = True
        self._ensure_stream()

    def pause(self) -> None:
        with self._lock:
            self._playing = False

    def toggle(self) -> None:
        self.pause() if self._playing else self.play()

    def stop(self) -> None:
        with self._lock:
            self._playing = False
            self._pos = 0

    def seek(self, seconds: float) -> None:
        with self._lock:
            self._pos = int(min(max(seconds, 0.0), self.duration) * self.samplerate)

    def close(self) -> None:
        self.stop()
        if self._stream is not None:
            try:
                self._stream.stop()
                self._stream.close()
            finally:
                self._stream = None

"""Visualiseur 3D : une « fosse » en terrasses concentriques, une terrasse par source.

Chaque terrasse est un faisceau de fils fins et lumineux ; le spectre de la source
les fait monter (basses d'un côté, aigus de l'autre, en miroir) et règle leur éclat.
Un bruit décale chaque fil sur x, y et z (décalage fixe + lente dérive) pour casser
l'aspect « grille » et donner une matière organique. Tout le calcul est vectorisé avec numpy (quelques milliers
de blocs, une fraction de milliseconde par image) ; le rendu et le glow sont faits
par Qt Quick 3D sur le GPU.
"""

from __future__ import annotations

import math
import time

import numpy as np
from PySide6.QtCore import Property, QByteArray, QObject, QTimer, Signal
from PySide6.QtQml import QmlElement
from PySide6.QtQuick3D import QQuick3DInstancing

from .colors import hex_to_rgb, stem_color
from .player import BANDS

QML_IMPORT_NAME = "Scinde.Visual"
QML_IMPORT_MAJOR_VERSION = 1

IDLE_STEMS = ("drums", "bass", "other", "vocals")
INNER_RADIUS = 150.0
RING_SPACING = 78.0
ROWS = 5
ROW_GAP = 10.0
DOT_SPACING = 7.0
THREAD_WIDTH = 1.3
THREAD_MIN = 7.0  # hauteur d'un fil au repos
PIT_DEPTH = 150.0
BAR_HEIGHT = 110.0
JITTER_XZ = 4.5  # bruit fixe, en unités de scène
JITTER_Y = 9.0
DRIFT = 3.0  # amplitude de la dérive animée
AMBIENT_RINGS = ((60.0, 12.0), (95.0, 22.0), (135.0, 34.0))  # (marge au-delà de la fosse, hauteur)


class _Layout:
    """Positions fixes des blocs pour un nombre de sources donné."""

    def __init__(self, n_stems: int):
        stem, row, angle, radius = [], [], [], []
        for k in range(n_stems):
            for j in range(ROWS):
                r = INNER_RADIUS + k * RING_SPACING + j * ROW_GAP
                count = int(2 * math.pi * r / DOT_SPACING)
                a = np.linspace(0, 2 * math.pi, count, endpoint=False) + (j * 0.5 * DOT_SPACING / r)
                stem.append(np.full(count, k))
                row.append(np.full(count, j))
                angle.append(a)
                radius.append(np.full(count, r))
        self.stem = np.concatenate(stem).astype(np.int32)
        self.row = np.concatenate(row).astype(np.float32)
        self.angle = np.concatenate(angle).astype(np.float32)
        self.radius = np.concatenate(radius).astype(np.float32)
        # Spectre en miroir : basses à l'avant, aigus à l'arrière.
        u = (self.angle / (2 * math.pi)) % 1.0
        mirror = 1 - np.abs(u * 2 - 1)
        self.band = np.minimum((mirror * BANDS).astype(np.int32), BANDS - 1)
        # Fond de la fosse au centre : les terrasses intérieures sont plus basses.
        depth = (n_stems - 1 - self.stem) / max(n_stems - 1, 1)
        self.base_y = (-PIT_DEPTH * depth).astype(np.float32)
        # Bruit propre à chaque fil : décalages fixes, phases de dérive, longueur.
        rng = np.random.default_rng(7)
        n = len(self.stem)
        self.jitter = np.stack(
            [rng.normal(0, JITTER_XZ, n), rng.normal(0, JITTER_Y, n), rng.normal(0, JITTER_XZ, n)], axis=1
        ).astype(np.float32)
        self.phase = rng.uniform(0, 2 * math.pi, (n, 3)).astype(np.float32)
        self.speed = rng.uniform(0.35, 0.9, (n, 1)).astype(np.float32)
        self.length = rng.uniform(0.6, 1.4, n).astype(np.float32)
        # Anneaux d'ambiance gris autour de la fosse (le « terrain »).
        outer = INNER_RADIUS + n_stems * RING_SPACING
        amb_a, amb_r, amb_y = [], [], []
        for margin, y in AMBIENT_RINGS:
            r = outer + margin
            count = int(2 * math.pi * r / (DOT_SPACING * 1.4))
            amb_a.append(np.linspace(0, 2 * math.pi, count, endpoint=False))
            amb_r.append(np.full(count, r))
            amb_y.append(np.full(count, y))
        self.amb_angle = np.concatenate(amb_a).astype(np.float32)
        self.amb_radius = np.concatenate(amb_r).astype(np.float32)
        self.amb_y = np.concatenate(amb_y).astype(np.float32)
        self.count = len(self.stem) + len(self.amb_angle)


@QmlElement
class StemField(QQuick3DInstancing):
    playerChanged = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._player: QObject | None = None
        self._layouts: dict[int, _Layout] = {}
        self._t0 = time.perf_counter()
        self._timer = QTimer(self, interval=16)
        self._timer.timeout.connect(self._frame)
        self._timer.start()

    def _get_player(self):
        return self._player

    def _set_player(self, player) -> None:
        if player is not self._player:
            self._player = player
            self.playerChanged.emit()

    player = Property(QObject, _get_player, _set_player, notify=playerChanged)

    def _layout(self, n: int) -> _Layout:
        if n not in self._layouts:
            self._layouts[n] = _Layout(n)
        return self._layouts[n]

    def _frame(self) -> None:
        if self._player is not None:
            self._player.analyze()
        self.markDirty()

    def _state(self):
        """(couleurs RGB, spectre pistes×bandes, gains effectifs) — ou l'animation d'attente."""
        p = self._player
        names = p.stem_names() if p is not None else []
        t = time.perf_counter() - self._t0
        if names and p.spectrum.shape[0] == len(names):
            colors = np.array([hex_to_rgb(stem_color(n)) for n in names], dtype=np.float32)
            gains = p.mixer.gains()
            active = (gains > 0).astype(np.float32)
            # Une légère houle reste visible à l'arrêt pour que la scène ne soit jamais morte.
            idle = 0.06 + 0.04 * np.sin(t * 1.3 + np.arange(len(names))[:, None] + np.linspace(0, 6, BANDS)[None])
            spec = np.maximum(p.spectrum, idle * active[:, None])
            return colors, spec, active
        colors = np.array([hex_to_rgb(stem_color(n)) for n in IDLE_STEMS], dtype=np.float32)
        k = np.arange(len(IDLE_STEMS))[:, None]
        b = np.linspace(0, 2 * math.pi, BANDS)[None]
        spec = 0.12 + 0.10 * np.sin(t * 1.1 + k * 1.7 + b * 1.5) + 0.06 * np.sin(t * 2.3 - b * 3 + k)
        return colors, spec.astype(np.float32), np.ones(len(IDLE_STEMS), dtype=np.float32)

    def getInstanceBuffer(self):
        colors, spec, active = self._state()
        lay = self._layout(len(colors))
        n_main = len(lay.stem)
        out = np.zeros((lay.count, 20), dtype=np.float32)

        # Fils : hauteur et éclat selon le spectre ; les rangs extérieurs suivent moins.
        t = time.perf_counter() - self._t0
        v = spec[lay.stem, lay.band]
        follow = 1.0 - lay.row * (0.6 / ROWS)
        h = THREAD_MIN * lay.length + v * v * BAR_HEIGHT * follow * lay.length
        drift = DRIFT * np.sin(t * lay.speed + lay.phase)
        offset = lay.jitter + drift * np.array([1.0, 2.0, 1.0], dtype=np.float32)
        w = THREAD_WIDTH / 100.0  # le cube Qt fait 100 unités
        main = out[:n_main]
        main[:, 0] = w
        main[:, 5] = h / 100.0
        main[:, 10] = w
        main[:, 3] = np.cos(lay.angle) * lay.radius + offset[:, 0]
        main[:, 7] = lay.base_y + h / 2 + offset[:, 1]
        main[:, 11] = np.sin(lay.angle) * lay.radius + offset[:, 2]
        glow = (0.28 + 1.5 * v * follow) * (0.15 + 0.85 * active[lay.stem])
        muted_grey = np.array([0.35, 0.38, 0.42], dtype=np.float32)
        base = np.where(active[lay.stem, None] > 0, colors[lay.stem], muted_grey)
        main[:, 12:15] = base * glow[:, None]
        main[:, 15] = 1.0

        # Terrain d'ambiance : points gris discrets.
        amb = out[n_main:]
        a = 4.0 / 100.0
        amb[:, 0] = a
        amb[:, 5] = a
        amb[:, 10] = a
        amb[:, 3] = np.cos(lay.amb_angle) * lay.amb_radius
        amb[:, 7] = lay.amb_y
        amb[:, 11] = np.sin(lay.amb_angle) * lay.amb_radius
        amb[:, 12:15] = 0.16
        amb[:, 15] = 1.0
        return QByteArray(out.tobytes()), lay.count

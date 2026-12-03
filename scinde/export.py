"""Écriture des pistes en WAV, FLAC ou MP3."""

from __future__ import annotations

from pathlib import Path

import numpy as np

FORMATS = {"wav": "WAV (sans perte)", "flac": "FLAC (sans perte, compressé)", "mp3": "MP3"}
_WAV_SUBTYPES = {16: "PCM_16", 24: "PCM_24", 32: "FLOAT"}


def write_audio(
    path: str | Path,
    audio: np.ndarray,
    samplerate: int,
    fmt: str,
    *,
    wav_bits: int = 24,
    mp3_bitrate: int = 320,
) -> Path:
    """Écrit audio (n, c) float32 ; l'extension est imposée par fmt. Renvoie le chemin final."""
    if fmt not in FORMATS:
        raise ValueError(f"Format inconnu : {fmt!r}")
    path = Path(path).with_suffix("." + fmt)
    path.parent.mkdir(parents=True, exist_ok=True)
    audio = np.asarray(audio, dtype=np.float32)
    if audio.ndim == 1:
        audio = audio[:, None]

    if fmt == "mp3":
        _write_mp3(path, audio, samplerate, mp3_bitrate)
        return path

    import soundfile as sf

    if fmt == "wav":
        subtype = _WAV_SUBTYPES.get(wav_bits, "PCM_24")
    else:
        subtype = "PCM_24"  # FLAC ne gère pas le flottant
    if subtype != "FLOAT":
        audio = np.clip(audio, -1.0, 1.0)
    sf.write(str(path), audio, samplerate, subtype=subtype)
    return path


def _write_mp3(path: Path, audio: np.ndarray, samplerate: int, bitrate: int) -> None:
    import lameenc

    channels = audio.shape[1]
    if channels > 2:
        audio, channels = audio[:, :2], 2
    pcm = (np.clip(audio, -1.0, 1.0) * 32767).astype("<i2")
    enc = lameenc.Encoder()
    enc.set_bit_rate(bitrate)
    enc.set_in_sample_rate(samplerate)
    enc.set_channels(channels)
    enc.set_quality(2)  # 2 = haute qualité
    data = enc.encode(pcm.tobytes()) + enc.flush()
    path.write_bytes(bytes(data))

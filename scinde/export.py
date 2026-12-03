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


def _unique_file(path: Path) -> Path:
    if not path.exists():
        return path
    i = 2
    while (candidate := path.with_name(f"{path.stem} ({i}){path.suffix}")).exists():
        i += 1
    return candidate


def export_stems(
    stems: dict[str, str | Path],
    selected: list[str],
    dest_dir: str | Path,
    title: str,
    fmt: str = "wav",
    *,
    merge: bool = False,
    labels: dict[str, str] | None = None,
    wav_bits: int = 24,
    mp3_bitrate: int = 320,
) -> list[Path]:
    """Exporte les pistes choisies.

    merge=False : un fichier par piste, « <titre> - <piste>.<ext> » dans dest_dir/<titre>/.
    merge=True  : les pistes choisies mixées en un seul fichier « <titre> (<p1> + <p2>).<ext> ».
    Ne remplace jamais un fichier existant. Renvoie les chemins créés.
    """
    import soundfile as sf

    from .separator import safe_name

    missing = [s for s in selected if s not in stems]
    if not selected or missing:
        raise ValueError(f"Pistes inconnues : {', '.join(missing)}" if missing else "Aucune piste sélectionnée.")
    labels = labels or {}
    name = lambda s: labels.get(s, s)  # noqa: E731
    dest_dir = Path(dest_dir)
    opts = {"wav_bits": wav_bits, "mp3_bitrate": mp3_bitrate}

    if merge:
        mix, sr = None, None
        for s in selected:
            data, file_sr = sf.read(str(stems[s]), dtype="float32", always_2d=True)
            if mix is None:
                mix, sr = data, file_sr
            else:
                n = max(mix.shape[0], data.shape[0])
                mix = np.pad(mix, ((0, n - mix.shape[0]), (0, 0))) + np.pad(data, ((0, n - data.shape[0]), (0, 0)))
        suffix = " + ".join(name(s) for s in selected)
        target = _unique_file((dest_dir / safe_name(f"{title} ({suffix})")).with_suffix("." + fmt))
        return [write_audio(target, mix, sr, fmt, **opts)]

    folder = dest_dir / safe_name(title)
    out = []
    for s in selected:
        data, sr = sf.read(str(stems[s]), dtype="float32", always_2d=True)
        target = _unique_file((folder / safe_name(f"{title} - {name(s)}")).with_suffix("." + fmt))
        out.append(write_audio(target, data, sr, fmt, **opts))
    return out

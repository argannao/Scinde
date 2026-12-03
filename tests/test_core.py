"""Tests du moteur. Utilise un HTDemucs non entraîné : pas de téléchargement de poids."""

from __future__ import annotations

import threading

import numpy as np
import pytest
import soundfile as sf


@pytest.fixture(autouse=True)
def scinde_home(tmp_path, monkeypatch):
    monkeypatch.setenv("SCINDE_HOME", str(tmp_path / "home"))


@pytest.fixture(scope="module")
def tiny_model():
    from demucs.htdemucs import HTDemucs

    model = HTDemucs(sources=["drums", "bass", "other", "vocals"], channels=8, t_layers=1)
    model.eval()
    return model


@pytest.fixture
def separator(tiny_model):
    from scinde.separator import Separator

    sep = Separator(device="cpu")
    sep._models["htdemucs"] = tiny_model
    return sep


@pytest.fixture
def song(tmp_path):
    sr = 44100
    t = np.arange(int(sr * 3)) / sr
    audio = np.stack([np.sin(2 * np.pi * 220 * t), np.sin(2 * np.pi * 330 * t)], axis=1) * 0.3
    path = tmp_path / "Mon morceau.wav"
    sf.write(path, audio.astype(np.float32), sr)
    return path


def test_separation_wav_and_progress(separator, song, tmp_path):
    from scinde.separator import SeparationRequest

    steps = []
    req = SeparationRequest(song, library=tmp_path / "lib", model="htdemucs")
    res = separator.separate(req, lambda p, m: steps.append(p))
    assert set(res.stems) == {"drums", "bass", "other", "vocals"}
    assert res.folder.name == "Mon morceau - htdemucs"
    for path in res.stems.values():
        assert path.suffix == ".flac"
        info = sf.info(path)
        assert info.samplerate == 44100 and info.channels == 2
        assert abs(info.frames / 44100 - 3.0) < 0.01
    assert steps[-1] == 1.0
    assert any(abs(p - 0.9) < 1e-6 for p in steps), "la progression de Demucs doit remonter"
    assert steps == sorted(steps)

    # Deuxième passage : nouveau dossier, rien n'est écrasé.
    res2 = separator.separate(req)
    assert res2.folder.name == "Mon morceau - htdemucs (2)"


def test_two_stems_and_selective_export(separator, song, tmp_path):
    from scinde.export import export_stems
    from scinde.separator import SeparationRequest

    res = separator.separate(SeparationRequest(song, two_stems="vocals"))
    assert set(res.stems) == {"vocals", "no_vocals"}
    assert res.folder.parent.name == "library"

    labels = {"vocals": "Voix", "no_vocals": "Instrumental"}
    files = export_stems(res.stems, ["vocals"], tmp_path / "exp", "Mon/morceau", "mp3", labels=labels)
    assert [f.name for f in files] == ["Mon_morceau - Voix.mp3"] and files[0].stat().st_size > 1000
    again = export_stems(res.stems, ["vocals"], tmp_path / "exp", "Mon/morceau", "mp3", labels=labels)
    assert again[0].name == "Mon_morceau - Voix (2).mp3"  # jamais d'écrasement

    merged = export_stems(res.stems, ["vocals", "no_vocals"], tmp_path / "exp", "Titre", "wav", merge=True, labels=labels)
    assert merged[0].name == "Titre (Voix + Instrumental).wav"
    mix = sf.read(merged[0])[0]
    parts = sum(sf.read(res.stems[s])[0] for s in ("vocals", "no_vocals"))
    assert np.allclose(mix, np.clip(parts, -1, 1), atol=1e-3)
    with pytest.raises(ValueError):
        export_stems(res.stems, ["guitar"], tmp_path / "exp", "T")


def test_cancel(separator, song, tmp_path):
    from scinde.separator import Cancelled, SeparationRequest

    ev = threading.Event()
    ev.set()
    with pytest.raises(Cancelled):
        separator.separate(SeparationRequest(song), cancel=ev)


def test_queue_history_and_mixer(separator, song, tmp_path):
    from scinde.history import History
    from scinde.jobs import JobQueue, JobStatus
    from scinde.mixer import Mixer
    from scinde.separator import SeparationRequest

    history = History()
    q = JobQueue(separator, history)
    job = q.submit(SeparationRequest(song))
    bad = q.submit(SeparationRequest(tmp_path / "absent.wav"))
    assert q.wait(120)
    assert job.status is JobStatus.DONE, job.error
    assert bad.status is JobStatus.FAILED and "introuvable" in bad.error

    # Historique persistant.
    entries = History().entries()
    assert len(entries) == 1 and entries[0].available and entries[0].title == "Mon morceau"

    # Mixeur : solo, mute, rendu et export.
    m = Mixer()
    m.load(entries[0].stem_paths)
    assert [t.name for t in m.tracks] == ["drums", "bass", "other", "vocals"]
    assert abs(m.duration - 3.0) < 0.01
    m.set_solo("vocals", True)
    assert m.gains().tolist() == [0, 0, 0, 1]
    m.set_muted("vocals", True)
    assert not m.gains().any()
    m.reset()
    block = m.render(0, 1024)
    assert block.shape == (1024, 2)
    assert m.render(m.frames - 10, 1024)[10:].sum() == 0  # silence après la fin
    out = m.export_mix(tmp_path / "mix", "wav")
    assert sf.info(out).frames == m.frames

    # Callback de lecture sans carte son.
    ended = []
    m.on_end = lambda: ended.append(True)
    m._playing = True
    m.seek(m.duration - 0.01)
    buf = np.zeros((1024, 2), dtype=np.float32)
    m._callback(buf, 1024, None, None)
    assert ended and not m.playing

    history.remove(entries[0].id, delete_files=True)
    assert not History().entries() and not job.result.folder.exists()
    q.shutdown()


def test_settings_roundtrip():
    from scinde.settings import Settings

    s = Settings.load()
    s.model, s.fmt, s.shifts = "htdemucs_6s", "flac", 99
    s.save()
    s2 = Settings.load()
    assert (s2.model, s2.fmt, s2.shifts) == ("htdemucs_6s", "flac", 10)


def test_download_then_separate(separator, song, monkeypatch):
    """Un lien passe par le téléchargement (simulé) puis la séparation."""
    import scinde.downloader as dl
    from scinde.history import History
    from scinde.jobs import JobQueue, JobStatus
    from scinde.separator import SeparationRequest

    assert dl.is_url("https://www.youtube.com/watch?v=abc") and not dl.is_url("C:/musique/a.mp3")

    def fake_download(url, progress=None, cancel=None, dest_dir=None):
        progress(0.5, "Téléchargement…")
        return dl.Download(path=song, title="Titre YouTube", url=url)

    monkeypatch.setattr(dl, "download_audio", fake_download)
    seen = []
    q = JobQueue(separator, History())
    q.subscribe(lambda j: seen.append(j.progress))
    job = q.submit(SeparationRequest(url="https://youtu.be/abc"))
    assert q.wait(120) and job.status is JobStatus.DONE, job.error
    assert job.entry.title == "Titre YouTube" and job.entry.url == "https://youtu.be/abc"
    assert 0.075 in seen and seen == sorted(seen)
    q.shutdown()

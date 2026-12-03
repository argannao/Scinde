"""Moteur IA téléchargé et mises à jour, sans réseau (tout est simulé)."""

from __future__ import annotations

import sys
import zipfile

import pytest

INDEX_PAGE = """<!DOCTYPE html><html><body>
<a href="/whl/cu128/torch-2.15.0%2Bcu128-cp312-cp312-win_amd64.whl#sha256=abc" data-requires-python="&gt;=3.10">torch-2.15.0+cu128-cp312-cp312-win_amd64.whl</a><br/>
<a href="/whl/cu128/torch-2.15.0%2Bcu128-cp313-cp313-win_amd64.whl#sha256=def">torch-2.15.0+cu128-cp313-cp313-win_amd64.whl</a><br/>
<a href="/whl/cu128/torchaudio-2.15.0%2Bcu128-cp312-cp312-win_amd64.whl#sha256=123">torchaudio-2.15.0+cu128-cp312-cp312-win_amd64.whl</a><br/>
</body></html>"""


@pytest.fixture
def rt(tmp_path, monkeypatch):
    import scinde.runtime as rt

    monkeypatch.setenv("SCINDE_RUNTIME", str(tmp_path / "runtime"))
    monkeypatch.setattr(rt, "TORCH_VERSION", "2.15.0")
    monkeypatch.setattr(rt, "TORCHAUDIO_VERSION", "2.15.0")
    monkeypatch.setattr(rt, "PY_TAG", "cp312")
    monkeypatch.setattr(rt, "PLATFORM_TAG", "win_amd64")
    return rt


def test_resolve_picks_exact_wheels(rt, monkeypatch):
    pages = {}

    def fake_get(url):
        pages[url] = True
        if "/cu128/" in url:
            return INDEX_PAGE
        return "<html></html>"

    monkeypatch.setattr(rt, "get_text", fake_get)
    torch_w, audio_w = rt.resolve("gpu")
    assert torch_w.url == "https://download.pytorch.org/whl/cu128/torch-2.15.0%2Bcu128-cp312-cp312-win_amd64.whl"
    assert torch_w.sha256 == "abc" and audio_w.sha256 == "123" and torch_w.index == "cu128"
    monkeypatch.setattr(rt, "get_text", lambda url: "<html></html>")
    with pytest.raises(rt.RuntimeError_):
        rt.resolve("cpu")


def test_install_and_activate(rt, monkeypatch, tmp_path):
    """Installe deux « wheels » factices et vérifie que le paquet devient importable."""
    wheels = {}
    for pkg in ("torch", "torchaudio"):
        w = tmp_path / f"{pkg}.whl"
        with zipfile.ZipFile(w, "w") as z:
            z.writestr(f"fake_{pkg}_rt/__init__.py", f"NAME = '{pkg}'\n")
        wheels[pkg] = w

    monkeypatch.setattr(rt, "resolve", lambda v: [
        rt.Wheel("torch", "https://x/torch-2.15.0%2Bcpu-cp312-cp312-win_amd64.whl", None, "cpu"),
        rt.Wheel("torchaudio", "https://x/torchaudio-2.15.0%2Bcpu-cp312-cp312-win_amd64.whl", None, "cpu"),
    ])

    def fake_download(url, dest, progress, cancel, sha):
        pkg = "torchaudio" if "torchaudio" in url else "torch"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(wheels[pkg].read_bytes())
        progress(10, 10, 5.0)
        return dest

    monkeypatch.setattr(rt, "download", fake_download)
    steps = []
    target = rt.install("cpu", lambda p, *a: steps.append(p))
    assert target.name == "torch-2.15.0-cpu" and (target / "runtime.json").is_file()
    assert steps[-1] == 1.0 and steps == sorted(steps)
    assert not (target.parent / "downloads").exists()  # wheels supprimés après installation

    m = rt.installed()
    assert m and m["variant"] == "cpu"
    monkeypatch.setattr(rt, "torch_importable", lambda: False)
    rt.activate()
    try:
        import fake_torch_rt  # noqa: F401  (chargé depuis le runtime)

        assert fake_torch_rt.NAME == "torch"
    finally:
        sys.path.remove(m["path"])
        sys.modules.pop("fake_torch_rt", None)


def test_newer():
    from scinde.net import newer

    assert newer("0.2.0", "0.1.9") and newer("v1.10.0", "1.9.3") and not newer("0.1.0", "0.1.0")


def test_updater_states(monkeypatch, tmp_path):
    import scinde.updater as up

    release = {
        "tag_name": "v9.0.0",
        "html_url": "https://github.com/argannao/Scinde/releases/tag/v9.0.0",
        "body": "## Nouveautés\n- **Fils** en 3D",
        "assets": [{"name": "Scinde-Setup-9.0.0.exe", "size": 4, "browser_download_url": "https://x/setup.exe"}],
    }
    monkeypatch.setattr(up, "get_json", lambda url: release)
    states = []

    # Portable : simple annonce avec lien.
    monkeypatch.setattr(up, "can_auto_update", lambda: False)
    u = up.Updater(states.append, current="0.1.0")
    u._check(manual=True)
    assert states[0]["state"] == "checking" and states[-1]["state"] == "manual"
    assert states[-1]["version"] == "9.0.0" and "Fils en 3D" in states[-1]["notes"]

    # Installé : téléchargement puis prêt.
    states.clear()
    monkeypatch.setattr(up, "can_auto_update", lambda: True)
    monkeypatch.setattr(up.tempfile, "gettempdir", lambda: str(tmp_path))

    def fake_download(url, dest, progress):
        dest.parent.mkdir(parents=True, exist_ok=True)
        progress(2, 4, 1.0)
        dest.write_bytes(b"exe!")
        return dest

    monkeypatch.setattr(up, "download", fake_download)
    u = up.Updater(states.append, current="0.1.0")
    u._check(manual=False)
    assert [s["state"] for s in states] == ["available", "progress", "ready"]
    assert states[1]["percent"] == 50

    launched = []
    monkeypatch.setattr(up.subprocess, "Popen", lambda args, **kw: launched.append(args))
    assert u.install(relaunch=False)
    assert "/VERYSILENT" in launched[0] and "/NOLAUNCH" in launched[0]

    # À jour.
    states.clear()
    release["tag_name"] = "v0.1.0"
    up.Updater(states.append, current="0.1.0")._check(manual=False)
    assert states[-1]["state"] == "none"

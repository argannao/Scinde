"""Moteur IA téléchargé et mises à jour, sans réseau (tout est simulé)."""

from __future__ import annotations

import sys
import zipfile

import pytest

TORCH_PAGE = """<!DOCTYPE html><html><body>
<a href="/whl/cu126/torch-2.15.0%2Bcu126-cp312-cp312-win_amd64.whl#sha256=old">torch-2.15.0+cu126-cp312-cp312-win_amd64.whl</a><br/>
<a href="/whl/cu132/torch-2.15.0%2Bcu132-cp312-cp312-win_amd64.whl#sha256=new">torch-2.15.0+cu132-cp312-cp312-win_amd64.whl</a><br/>
<a href="/whl/cu130/torch-2.15.0%2Bcu130-cp312-cp312-win_amd64.whl#sha256=abc" data-requires-python="&gt;=3.10">torch-2.15.0+cu130-cp312-cp312-win_amd64.whl</a><br/>
<a href="/whl/cu130/torch-2.15.0%2Bcu130-cp313-cp313-win_amd64.whl#sha256=def">torch-2.15.0+cu130-cp313-cp313-win_amd64.whl</a><br/>
<a href="/whl/cu130/torch-2.14.0%2Bcu130-cp312-cp312-win_amd64.whl#sha256=xxx">torch-2.14.0+cu130-cp312-cp312-win_amd64.whl</a><br/>
<a href="/whl/cpu/torch-2.15.0%2Bcpu-cp312-cp312-win_amd64.whl#sha256=cpu">torch-2.15.0+cpu-cp312-cp312-win_amd64.whl</a><br/>
</body></html>"""

AUDIO_PAGE = """<!DOCTYPE html><html><body>
<a href="/whl/cpu/torchaudio-2.11.1%2Bcpu-cp312-cp312-win_amd64.whl#sha256=acpu">torchaudio-2.11.1+cpu-cp312-cp312-win_amd64.whl</a><br/>
<a href="/whl/cu130/torchaudio-2.11.1%2Bcu130-cp312-cp312-win_amd64.whl#sha256=123">torchaudio-2.11.1+cu130-cp312-cp312-win_amd64.whl</a><br/>
</body></html>"""


@pytest.fixture
def rt(tmp_path, monkeypatch):
    import scinde.runtime as rt

    monkeypatch.setenv("SCINDE_RUNTIME", str(tmp_path / "runtime"))
    monkeypatch.setattr(rt, "TORCH_VERSION", "2.15.0")
    monkeypatch.setattr(rt, "TORCHAUDIO_VERSION", "2.11.1")
    monkeypatch.setattr(rt, "PY_TAG", "cp312")
    monkeypatch.setattr(rt, "PLATFORM_TAG", "win_amd64")
    return rt


def test_resolve_picks_oldest_blackwell_cuda(rt, monkeypatch):
    monkeypatch.setattr(rt, "get_text", lambda url: AUDIO_PAGE if url.endswith("/torchaudio/") else TORCH_PAGE)
    torch_w, audio_w = rt.resolve("gpu")
    # cu126 ne gère pas les RTX 50xx ; entre cu130 et cu132, on prend le plus ancien.
    assert torch_w.url == "https://download.pytorch.org/whl/cu130/torch-2.15.0%2Bcu130-cp312-cp312-win_amd64.whl"
    assert torch_w.sha256 == "abc" and torch_w.index == "cu130"
    assert audio_w.index == "cu130" and audio_w.sha256 == "123"

    torch_c, audio_c = rt.resolve("cpu")
    assert torch_c.index == "cpu" and torch_c.sha256 == "cpu" and audio_c.sha256 == "acpu"


def test_resolve_adapts_to_card_and_driver(rt, monkeypatch):
    monkeypatch.setattr(rt, "get_text", lambda url: AUDIO_PAGE if url.endswith("/torchaudio/") else TORCH_PAGE)
    G = rt.GpuInfo
    # RTX 5070, pilote récent : la CUDA la plus récente publiée.
    assert rt.resolve("gpu", G("NVIDIA GeForce RTX 5070", 12.0, "590.1", 132))[0].index == "cu132"
    # RTX 5070, pilote qui s'arrête à CUDA 13.0 : on ne dépasse pas.
    assert rt.resolve("gpu", G("NVIDIA GeForce RTX 5070", 12.0, "580.1", 130))[0].index == "cu130"
    # RTX 3060 avec un vieux pilote (CUDA 12.6) : cu126 lui convient.
    assert rt.resolve("gpu", G("NVIDIA GeForce RTX 3060", 8.6, "560.1", 126))[0].index == "cu126"
    # GTX 1060 : CUDA 13 ne la gère plus → cu126.
    assert rt.resolve("gpu", G("NVIDIA GeForce GTX 1060", 6.1, "590.1", 132))[0].index == "cu126"
    # RTX 5070 avec un pilote trop ancien : message clair.
    with pytest.raises(rt.NoCompatibleBuild, match="pilote NVIDIA .* trop ancien"):
        rt.resolve("gpu", G("NVIDIA GeForce RTX 5070", 12.0, "566.1", 127))


def test_detect_gpu_parses_nvidia_smi(rt, monkeypatch):
    outputs = {
        True: "NVIDIA GeForce GTX 1060, 6.1, 591.44\nNVIDIA GeForce RTX 5070, 12.0, 591.44\n",
        False: "| NVIDIA-SMI 591.44   Driver Version: 591.44   CUDA Version: 13.1 |",
    }

    class R:
        def __init__(self, out):
            self.stdout = out

    monkeypatch.setattr(rt, "_nvidia_smi", lambda: "nvidia-smi")
    monkeypatch.setattr(rt.subprocess, "run", lambda cmd, **kw: R(outputs[len(cmd) > 1]))
    g = rt.detect_gpu()
    assert g.label == "GeForce RTX 5070" and g.compute_cap == 12.0 and g.cuda_max == 131 and g.driver == "591.44"


def test_resolve_audio_falls_back_to_cpu_and_reports(rt, monkeypatch):
    audio_cpu_only = AUDIO_PAGE.replace("cu130", "cu999x")
    monkeypatch.setattr(rt, "get_text", lambda url: audio_cpu_only if url.endswith("/torchaudio/") else TORCH_PAGE)
    torch_w, audio_w = rt.resolve("gpu")
    assert torch_w.index == "cu130" and audio_w.index == "cpu"

    monkeypatch.setattr(rt, "get_text", lambda url: "<html></html>")
    with pytest.raises(rt.RuntimeError_, match="variantes publiées : aucune"):
        rt.resolve("gpu")


def test_install_and_activate(rt, monkeypatch, tmp_path):
    """Installe deux « wheels » factices et vérifie que le paquet devient importable."""
    wheels = {}
    for pkg in ("torch", "torchaudio"):
        w = tmp_path / f"{pkg}.whl"
        with zipfile.ZipFile(w, "w") as z:
            z.writestr(f"fake_{pkg}_rt/__init__.py", f"NAME = '{pkg}'\n")
        wheels[pkg] = w

    monkeypatch.setattr(rt, "resolve", lambda v, gpu=None: [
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


def test_current_runtime_wins_over_leftovers(rt):
    """Un ancien runtime pas supprimable (DLL verrouillées) ne doit pas être rechargé."""
    import json

    root = rt.runtime_root()
    for name, variant in (("torch-2.15.0-cu134", "gpu"), ("torch-2.15.0-cpu", "cpu")):
        (root / name).mkdir()
        (root / name / "runtime.json").write_text(
            json.dumps({"torch": "2.15.0", "py": "cp312", "variant": variant, "index": name[13:]}))
    # Sans marqueur, l'ordre alphabétique prendrait cu134 ; le marqueur désigne le choix réel.
    (root / "current.txt").write_text("torch-2.15.0-cpu")
    assert rt.installed()["variant"] == "cpu"
    (root / "current.txt").write_text("torch-disparu")
    assert rt.installed()["variant"] == "gpu"  # repli sur ce qui existe


def test_youtube_gets_deno(monkeypatch, tmp_path):
    import scinde.downloader as dl

    seen = {}

    class FakeYDL:
        def __init__(self, opts):
            seen.update(opts)

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def extract_info(self, url, download):
            f = tmp_path / "x.webm"
            f.write_bytes(b"x")
            return {"title": "T", "requested_downloads": [{"filepath": str(f)}]}

    import yt_dlp

    monkeypatch.setattr(yt_dlp, "YoutubeDL", FakeYDL)
    monkeypatch.setattr(dl, "_deno_path", lambda: "/opt/deno")
    d = dl.download_audio("https://youtu.be/x", dest_dir=tmp_path)
    assert d.title == "T" and seen["js_runtimes"] == {"deno": {"path": "/opt/deno"}}
    assert dl._deno_path.__module__  # la vraie fonction existe

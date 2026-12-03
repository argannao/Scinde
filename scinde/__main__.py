"""Point d'entrée de Scinde : sans argument, ouvre l'interface ; sinon, ligne de commande.

    python -m scinde separate morceau.mp3 "https://youtu.be/…" --model htdemucs_ft
    python -m scinde separate morceau.mp3 --export --stems vocals,bass --merge --format mp3
    python -m scinde export <id> --stems drums --format wav
    python -m scinde models
    python -m scinde history
    python -m scinde device
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .audio_io import is_supported
from .export import FORMATS
from .models import MODELS, stem_label
from .settings import Settings


def _fmt_time(seconds: float) -> str:
    m, s = divmod(int(round(seconds)), 60)
    return f"{m}:{s:02d}"


def cmd_runtime(args) -> int:
    from . import runtime

    if args.action == "status":
        st = runtime.status()
        m = runtime.installed()
        print(f"Moteur IA : {st}" + (f" ({m['variant']}, PyTorch {m['torch']}, {m['index']})" if m else ""))
        return 0 if st in ("ready", "dev") else 1
    last = [-1]

    def show(p, msg, done, total, bps):
        pct = int(p * 100)
        if pct != last[0]:
            last[0] = pct
            print(f"{pct:3d}%  {msg}", flush=True)

    if args.variant == "gpu":
        gpu = runtime.detect_gpu()
        print(f"Carte : {gpu.label}, pilote {gpu.driver}, CUDA {gpu.cuda_max / 10:.1f}, architecture {gpu.compute_cap:g}"
              if gpu else "Aucune carte NVIDIA détectée (nvidia-smi introuvable).")
    runtime.install(args.variant, show)
    ok = runtime.activate()
    print("Moteur IA installé." if ok else "Installé, mais PyTorch ne se charge pas.")
    return 0 if ok else 1


def cmd_selftest(args) -> int:
    """Séparation réelle d'un son synthétique : vérifie PyTorch, Demucs, l'export (utilisé par la CI)."""
    import tempfile

    import numpy as np
    import soundfile as sf

    from .export import export_stems
    from .separator import SeparationRequest, Separator

    import torch

    print(f"PyTorch {torch.__version__}, CUDA : {torch.cuda.is_available()}", flush=True)
    tmp = Path(tempfile.mkdtemp(prefix="scinde-selftest-"))
    sr = 44100
    t = np.arange(sr * 6) / sr
    audio = 0.2 * np.sin(2 * np.pi * 220 * t) + 0.1 * np.sign(np.sin(2 * np.pi * 2 * t)) * np.sin(2 * np.pi * 60 * t)
    src = tmp / "selftest.wav"
    sf.write(src, np.stack([audio, audio], 1).astype(np.float32), sr)
    sep = Separator(args.device)
    if args.untrained:  # sans téléchargement de poids : vérifie seulement que tout se charge
        from demucs.htdemucs import HTDemucs

        sep._models[args.model] = HTDemucs(sources=["drums", "bass", "other", "vocals"], channels=8).eval()
    res = sep.separate(
        SeparationRequest(source=src, model=args.model, library=tmp / "library"),
        lambda p, m: print(f"{int(p * 100):3d}%  {m}", flush=True),
    )
    files = export_stems(res.stems, list(res.stems)[:2], tmp / "export", "selftest", "mp3", merge=True)
    print(f"OK : {len(res.stems)} pistes en {res.elapsed:.1f} s sur {res.device}, export {files[0].name}")
    return 0


def cmd_models(_args) -> int:
    for m in MODELS.values():
        stems = ", ".join(stem_label(s) for s in m.stems)
        print(f"{m.name:<12} {m.label:<14} {stems}\n{'':<12} {m.description}")
    return 0


def cmd_device(_args) -> int:
    from .separator import gpu_name, resolve_device

    dev = resolve_device("auto")
    print(f"Calcul sur : {dev}" + (f" ({gpu_name()})" if dev == "cuda" else ""))
    return 0


def cmd_history(_args) -> int:
    from .history import History

    entries = History().entries()
    if not entries:
        print("Historique vide.")
    for e in entries:
        flag = "" if e.available else "  [fichiers introuvables]"
        stems = ",".join(e.stems)
        print(f"[{e.id}] {e.created}  {e.title}  ({e.model}, {_fmt_time(e.duration)}){flag}\n    pistes : {stems}")
    return 0


def _export(entry, args, settings) -> None:
    from .export import export_stems
    from .models import stem_label

    selected = args.stems.split(",") if args.stems else list(entry.stems)
    paths = export_stems(
        entry.stem_paths,
        selected,
        args.out or settings.output_dir,
        entry.title,
        args.format or settings.fmt,
        merge=args.merge,
        labels={s: stem_label(s) for s in entry.stems},
        wav_bits=settings.wav_bits,
        mp3_bitrate=settings.mp3_bitrate,
    )
    for path in paths:
        print(f"  → {path}")


def cmd_export(args) -> int:
    from .history import History

    entry = History().get(args.id)
    if entry is None or not entry.available:
        print("Entrée introuvable dans l'historique (voir : python -m scinde history).", file=sys.stderr)
        return 1
    _export(entry, args, Settings.load())
    return 0


def cmd_separate(args) -> int:
    from .downloader import is_url
    from .history import History
    from .jobs import JobQueue, JobStatus
    from .separator import SeparationRequest, Separator

    settings = Settings.load()
    requests = []
    for item in args.inputs:
        common = dict(
            model=args.model or settings.model,
            two_stems=args.two_stems if args.two_stems is not None else settings.two_stems,
            shifts=args.shifts or settings.shifts,
        )
        if is_url(item):
            requests.append(SeparationRequest(url=item, **common))
        elif Path(item).is_file() and is_supported(item):
            requests.append(SeparationRequest(source=Path(item), **common))
        else:
            print(f"Ignoré (introuvable ou format non pris en charge) : {item}", file=sys.stderr)
    if not requests:
        return 1

    queue = JobQueue(Separator(args.device or settings.device), History())
    last = {}

    def show(job):
        name = job.request.display_name[:40]
        if job.status is JobStatus.RUNNING:
            pct = int(job.progress * 100)
            if last.get(job.id) != (pct, job.message):
                last[job.id] = (pct, job.message)
                print(f"\r[{name}] {pct:3d}%  {job.message:<40}", end="", flush=True)
        elif job.finished:
            print()
            if job.status is JobStatus.DONE:
                r = job.result
                print(f"  ✓ {len(r.stems)} pistes en {_fmt_time(r.elapsed)} ({r.device}) [{job.entry.id}]")
                if args.export:
                    _export(job.entry, args, settings)
            else:
                print(f"  ✗ {job.message}")

    queue.subscribe(show)
    for req in requests:
        queue.submit(req)
    try:
        queue.wait()
    except KeyboardInterrupt:
        print("\nAnnulation…")
        queue.cancel_all()
        queue.wait(10)
    failed = sum(j.status is not JobStatus.DONE for j in queue.jobs())
    return 1 if failed else 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="scinde", description="Séparation de pistes audio par IA.")
    p.add_argument("--version", action="version", version=f"Scinde {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    def export_opts(sp):
        sp.add_argument("--stems", help="pistes à exporter, ex. vocals,bass (par défaut : toutes)")
        sp.add_argument("--merge", action="store_true", help="mixer les pistes choisies en un seul fichier")
        sp.add_argument("-f", "--format", choices=list(FORMATS))
        sp.add_argument("-o", "--out", help="dossier d'export")

    s = sub.add_parser("separate", help="séparer des fichiers ou des liens (YouTube…)")
    s.add_argument("inputs", nargs="+", metavar="fichier_ou_lien")
    s.add_argument("-m", "--model", choices=list(MODELS))
    s.add_argument("--two-stems", metavar="PISTE", help="ex. vocals → voix + instrumental")
    s.add_argument("--shifts", type=int, help="passes supplémentaires (qualité ↑, vitesse ↓)")
    s.add_argument("--device", choices=["auto", "cuda", "cpu"])
    s.add_argument("--export", action="store_true", help="exporter tout de suite après la séparation")
    export_opts(s)
    s.set_defaults(func=cmd_separate)

    e = sub.add_parser("export", help="exporter les pistes d'une séparation de l'historique")
    e.add_argument("id")
    export_opts(e)
    e.set_defaults(func=cmd_export)

    r = sub.add_parser("runtime", help="moteur IA (PyTorch) : état ou installation")
    r.add_argument("action", choices=["status", "install"])
    r.add_argument("variant", nargs="?", choices=["gpu", "cpu"], default="gpu")
    r.set_defaults(func=cmd_runtime)

    st = sub.add_parser("selftest", help="séparation de test (vérifie l'installation)")
    st.add_argument("-m", "--model", default="htdemucs", choices=list(MODELS))
    st.add_argument("--device", default="auto", choices=["auto", "cuda", "cpu"])
    st.add_argument("--untrained", action="store_true", help=argparse.SUPPRESS)
    st.set_defaults(func=cmd_selftest)

    sub.add_parser("models", help="lister les modèles").set_defaults(func=cmd_models)
    sub.add_parser("history", help="afficher l'historique").set_defaults(func=cmd_history)
    sub.add_parser("device", help="afficher le processeur de calcul utilisé").set_defaults(func=cmd_device)

    argv = sys.argv[1:] if argv is None else argv
    if not argv:  # double-clic sur le .exe → interface graphique
        from .ui.app import main as gui_main

        return gui_main()
    args = p.parse_args(argv)
    from . import runtime

    runtime.activate()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())

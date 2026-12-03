"""Ligne de commande de Scinde (en attendant l'interface).

    python -m scinde separate morceau.mp3 [autres fichiers…] --model htdemucs_ft --format flac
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
        print(f"{e.created}  {e.title}  ({e.model}, {e.fmt}, {_fmt_time(e.duration)}){flag}\n    {e.folder}")
    return 0


def cmd_separate(args) -> int:
    from .history import History
    from .jobs import JobQueue, JobStatus
    from .separator import SeparationRequest, Separator

    settings = Settings.load()
    files = [Path(f) for f in args.files]
    bad = [f for f in files if not f.is_file() or not is_supported(f)]
    if bad:
        for f in bad:
            print(f"Ignoré (introuvable ou format non pris en charge) : {f}", file=sys.stderr)
        files = [f for f in files if f not in bad]
    if not files:
        return 1

    queue = JobQueue(Separator(args.device or settings.device), History())
    last = {}

    def show(job):
        if job.status is JobStatus.RUNNING:
            pct = int(job.progress * 100)
            if last.get(job.id) != (pct, job.message):
                last[job.id] = (pct, job.message)
                print(f"\r[{job.request.source.name}] {pct:3d}%  {job.message:<40}", end="", flush=True)
        elif job.finished:
            print()
            if job.status is JobStatus.DONE:
                r = job.result
                print(f"  ✓ {len(r.stems)} pistes en {_fmt_time(r.elapsed)} ({r.device}) → {r.folder}")
            else:
                print(f"  ✗ {job.message}")

    queue.subscribe(show)
    for f in files:
        queue.submit(
            SeparationRequest(
                source=f,
                output_dir=Path(args.out or settings.output_dir),
                model=args.model or settings.model,
                fmt=args.format or settings.fmt,
                two_stems=args.two_stems if args.two_stems is not None else settings.two_stems,
                shifts=args.shifts or settings.shifts,
                wav_bits=settings.wav_bits,
                mp3_bitrate=settings.mp3_bitrate,
            )
        )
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

    s = sub.add_parser("separate", help="séparer un ou plusieurs fichiers")
    s.add_argument("files", nargs="+")
    s.add_argument("-m", "--model", choices=list(MODELS))
    s.add_argument("-f", "--format", choices=list(FORMATS))
    s.add_argument("-o", "--out", help="dossier de sortie")
    s.add_argument("--two-stems", metavar="PISTE", help="ex. vocals → voix + instrumental")
    s.add_argument("--shifts", type=int, help="passes supplémentaires (qualité ↑, vitesse ↓)")
    s.add_argument("--device", choices=["auto", "cuda", "cpu"])
    s.set_defaults(func=cmd_separate)

    sub.add_parser("models", help="lister les modèles").set_defaults(func=cmd_models)
    sub.add_parser("history", help="afficher l'historique").set_defaults(func=cmd_history)
    sub.add_parser("device", help="afficher le processeur de calcul utilisé").set_defaults(func=cmd_device)

    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())

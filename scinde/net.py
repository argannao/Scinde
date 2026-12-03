"""Petits utilitaires HTTP (stdlib + certifi) pour le runtime et les mises à jour."""

from __future__ import annotations

import functools
import hashlib
import json
import ssl
import threading
import time
import urllib.request
from pathlib import Path
from typing import Callable

from . import __version__

USER_AGENT = f"Scinde/{__version__}"


class Cancelled(Exception):
    pass


@functools.lru_cache(maxsize=1)
def _context() -> ssl.SSLContext:
    try:
        import certifi

        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return ssl.create_default_context()


def _open(url: str, timeout: float = 30, accept: str | None = None):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, **({"Accept": accept} if accept else {})})
    return urllib.request.urlopen(req, timeout=timeout, context=_context())


def get_text(url: str, timeout: float = 30) -> str:
    with _open(url, timeout) as r:
        return r.read().decode("utf-8", errors="replace")


def get_json(url: str, timeout: float = 20):
    with _open(url, timeout, accept="application/vnd.github+json") as r:
        return json.loads(r.read().decode("utf-8"))


# (octets reçus, total ou 0, octets/s)
ProgressFn = Callable[[int, int, float], None]


def download(
    url: str,
    dest: Path,
    progress: ProgressFn | None = None,
    cancel: threading.Event | None = None,
    sha256: str | None = None,
) -> Path:
    """Télécharge url dans dest (via un .part), vérifie le SHA-256 si fourni."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + ".part")
    digest = hashlib.sha256()
    with _open(url, timeout=60) as r, open(part, "wb") as f:
        total = int(r.headers.get("Content-Length") or 0)
        done, t0, last = 0, time.perf_counter(), 0.0
        while True:
            if cancel is not None and cancel.is_set():
                f.close()
                part.unlink(missing_ok=True)
                raise Cancelled()
            chunk = r.read(1 << 20)
            if not chunk:
                break
            f.write(chunk)
            digest.update(chunk)
            done += len(chunk)
            now = time.perf_counter()
            if progress and (now - last > 0.2 or done == total):
                last = now
                progress(done, total, done / max(now - t0, 1e-6))
    if sha256 and digest.hexdigest().lower() != sha256.lower():
        part.unlink(missing_ok=True)
        raise IOError(f"Fichier corrompu (empreinte SHA-256 incorrecte) : {dest.name}")
    part.replace(dest)
    return dest


def newer(a: str, b: str) -> bool:
    """Vrai si la version a est plus récente que b (« 1.2.10 » > « 1.2.9 »)."""

    def parts(v: str) -> list[int]:
        out = []
        for p in v.lstrip("vV").split("."):
            digits = "".join(c for c in p if c.isdigit())
            out.append(int(digits) if digits else 0)
        return (out + [0, 0, 0])[:3]

    return parts(a) > parts(b)

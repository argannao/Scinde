"""File d'attente : les séparations tournent dans un thread pour ne pas figer l'interface.

Plusieurs fichiers glissés d'un coup passent les uns après les autres.
"""

from __future__ import annotations

import itertools
import queue
import threading
import traceback
from dataclasses import dataclass, field
from enum import Enum
from typing import Callable

from .history import History, HistoryEntry
from .separator import Cancelled, SeparationRequest, SeparationResult, Separator


class JobStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class Job:
    id: int
    request: SeparationRequest
    status: JobStatus = JobStatus.QUEUED
    progress: float = 0.0
    message: str = "En attente"
    result: SeparationResult | None = None
    entry: HistoryEntry | None = None
    error: str | None = None
    _cancel: threading.Event = field(default_factory=threading.Event, repr=False)

    @property
    def finished(self) -> bool:
        return self.status in (JobStatus.DONE, JobStatus.FAILED, JobStatus.CANCELLED)


# Appelé depuis le thread de travail : l'interface doit repasser sur son propre thread
# (ex. widget.after(0, ...) avec Tkinter).
Listener = Callable[[Job], None]


class JobQueue:
    def __init__(self, separator: Separator, history: History | None = None):
        self.separator = separator
        self.history = history
        self._queue: queue.Queue[Job | None] = queue.Queue()
        self._jobs: dict[int, Job] = {}
        self._ids = itertools.count(1)
        self._listeners: list[Listener] = []
        self._thread = threading.Thread(target=self._run, name="scinde-worker", daemon=True)
        self._thread.start()

    def subscribe(self, listener: Listener) -> None:
        self._listeners.append(listener)

    def _emit(self, job: Job) -> None:
        for listener in list(self._listeners):
            try:
                listener(job)
            except Exception:
                traceback.print_exc()

    def submit(self, request: SeparationRequest) -> Job:
        job = Job(next(self._ids), request)
        self._jobs[job.id] = job
        self._queue.put(job)
        self._emit(job)
        return job

    def cancel(self, job_id: int) -> None:
        job = self._jobs.get(job_id)
        if job and not job.finished:
            job._cancel.set()
            if job.status is JobStatus.QUEUED:
                job.status, job.message = JobStatus.CANCELLED, "Annulé"
                self._emit(job)

    def cancel_all(self) -> None:
        for job_id in list(self._jobs):
            self.cancel(job_id)

    def jobs(self) -> list[Job]:
        return list(self._jobs.values())

    def clear_finished(self) -> None:
        for job_id, job in list(self._jobs.items()):
            if job.finished:
                del self._jobs[job_id]

    def wait(self, timeout: float | None = None) -> bool:
        """Attend que la file soit vide (utile pour le CLI et les tests)."""
        done = threading.Event()

        def waiter():
            self._queue.join()
            done.set()

        threading.Thread(target=waiter, daemon=True).start()
        return done.wait(timeout)

    def shutdown(self) -> None:
        self.cancel_all()
        self._queue.put(None)
        self._thread.join(timeout=5)

    def _run(self) -> None:
        while True:
            job = self._queue.get()
            try:
                if job is None:
                    return
                if job._cancel.is_set():
                    continue
                self._process(job)
            finally:
                self._queue.task_done()

    def _process(self, job: Job) -> None:
        job.status, job.message = JobStatus.RUNNING, "Démarrage…"
        self._emit(job)

        def on_progress(p: float, msg: str) -> None:
            job.progress, job.message = p, msg
            self._emit(job)

        req = job.request
        try:
            if req.source is None and req.url:
                # Le téléchargement occupe les 15 premiers % de la barre.
                from .downloader import download_audio

                dl = download_audio(req.url, lambda p, m: on_progress(p * 0.15, m), job._cancel)
                req.source = dl.path
                req.title = req.title or dl.title
                self._emit(job)
                sep_progress = lambda p, m: on_progress(0.15 + p * 0.85, m)  # noqa: E731
            else:
                sep_progress = on_progress
            job.result = self.separator.separate(req, sep_progress, job._cancel)
            if self.history is not None:
                job.entry = self.history.add(job.result)
            job.status, job.progress, job.message = JobStatus.DONE, 1.0, "Terminé"
        except Cancelled:
            job.status, job.message = JobStatus.CANCELLED, "Annulé"
        except Exception as exc:
            traceback.print_exc()
            job.status, job.error = JobStatus.FAILED, str(exc) or exc.__class__.__name__
            job.message = f"Erreur : {job.error}"
        self._emit(job)

"""Pont entre le moteur Python et l'interface QML."""

from __future__ import annotations

import sys
import threading
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Property, QObject, QUrl, Signal, Slot
from PySide6.QtGui import QDesktopServices

from .. import __version__, runtime
from ..net import Cancelled as DownloadCancelled
from ..audio_io import is_supported
from ..downloader import is_url
from ..export import FORMATS, export_stems
from ..history import History, HistoryEntry
from ..jobs import Job, JobQueue, JobStatus
from ..models import MODELS, stem_label
from ..separator import SeparationRequest, Separator
from ..settings import Settings
from ..updater import Updater
from .colors import stem_color
from .listmodel import DictListModel
from .player import Player


def _fmt_time(seconds: float) -> str:
    m, s = divmod(int(round(seconds or 0)), 60)
    return f"{m}:{s:02d}"


def _fmt_date(iso: str) -> str:
    try:
        d = datetime.fromisoformat(iso)
    except ValueError:
        return iso
    today = datetime.now().date()
    if d.date() == today:
        return f"Aujourd'hui, {d:%H:%M}"
    return d.strftime("%d/%m/%Y, %H:%M")


def _local_path(url_or_path: str) -> Path:
    url = QUrl(url_or_path)
    return Path(url.toLocalFile()) if url.isLocalFile() else Path(url_or_path)


def _setting(name: str, typ: type):
    """Propriété QML liée à un champ de Settings, sauvegardée à chaque modification."""

    def getter(self):
        return getattr(self._settings, name)

    def setter(self, value):
        if getattr(self._settings, name) != value:
            setattr(self._settings, name, value)
            self._settings.save()
            self.settingsChanged.emit()

    return getter, setter


class Backend(QObject):
    settingsChanged = Signal()
    engineChanged = Signal()
    toast = Signal(str, str, str)  # message, type (info/success/error), dossier à ouvrir
    exportFinished = Signal(bool)
    activeJobsChanged = Signal()
    runtimeChanged = Signal()
    runtimeNeeded = Signal()
    updateChanged = Signal()
    _runtimeEvent = Signal(str, float, str, str)  # état, progression, message, détail
    _updateEvent = Signal(object)
    _jobEvent = Signal(object)
    _engineReady = Signal(str, bool)
    _exportDone = Signal(object, object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._settings = Settings.load()
        self._history = History()
        self._separator = Separator(self._settings.device)
        self._queue = JobQueue(self._separator, self._history)
        self._player = Player(self)
        self._player.error.connect(lambda msg: self.toast.emit(msg, "error", ""))
        self._engine_label = "Démarrage…"
        self._engine_ok = False

        self._jobs = DictListModel(["jobId", "title", "status", "progress", "message", "isUrl", "active"], self)
        self._entries = DictListModel(
            ["entryId", "title", "model", "duration", "created", "stems", "available", "isUrl", "current"], self
        )
        self._models = [
            {"name": m.name, "label": m.label, "description": m.description,
             "stems": ", ".join(stem_label(s) for s in m.stems)}
            for m in MODELS.values()
        ]

        self._jobEvent.connect(self._on_job)
        self._queue.subscribe(self._jobEvent.emit)  # thread de travail → thread Qt
        self._engineReady.connect(self._on_engine)
        self._exportDone.connect(self._on_export_done)
        self._player.loadedChanged.connect(self._refresh_history)
        self._refresh_history()

        # Moteur IA (PyTorch) : déjà là, ou à installer au premier lancement du .exe.
        self._runtime_state = runtime.status()
        self._runtime_progress = 0.0
        self._runtime_message = ""
        self._runtime_detail = ""
        self._runtime_cancel: threading.Event | None = None
        self._gpu = runtime.detect_gpu()
        self._has_nvidia = self._gpu is not None or runtime.has_nvidia_gpu()
        self._runtimeEvent.connect(self._on_runtime)
        if self._runtime_state in ("ready", "dev"):
            threading.Thread(target=self._warm_up, daemon=True).start()
        else:
            self._engine_label = "Moteur IA à installer"

        # Mises à jour.
        self._update: dict = {"state": "none"}
        self._updateEvent.connect(self._on_update)
        self._updater = Updater(self._updateEvent.emit)
        self._updater.start()
        self._previous_version = self._settings.last_version
        if self._settings.last_version != __version__:
            self._settings.last_version = __version__
            self._settings.save()

    # -- moteur ------------------------------------------------------------------
    def _warm_up(self) -> None:
        """Charge PyTorch en arrière-plan : la fenêtre s'affiche tout de suite."""
        try:
            import demucs.apply  # noqa: F401

            from ..separator import gpu_name, resolve_device

            device = resolve_device(self._settings.device)
            label = (gpu_name() or "GPU") if device == "cuda" else "Processeur"
            self._engineReady.emit(label, True)
        except Exception as exc:
            self._engineReady.emit(f"Moteur indisponible : {exc}", False)

    def _on_engine(self, label: str, ok: bool) -> None:
        self._engine_label, self._engine_ok = label, ok
        self.engineChanged.emit()

    @Property(str, notify=engineChanged)
    def engineLabel(self) -> str:
        return self._engine_label

    @Property(bool, notify=engineChanged)
    def engineReady(self) -> bool:
        return self._engine_ok

    @Property(str, constant=True)
    def version(self) -> str:
        return __version__

    # -- réglages ----------------------------------------------------------------
    model = Property(str, *_setting("model", str), notify=settingsChanged)
    exportFormat = Property(str, *_setting("fmt", str), notify=settingsChanged)
    outputDir = Property(str, *_setting("output_dir", str), notify=settingsChanged)
    exportMerge = Property(bool, *_setting("export_merge", bool), notify=settingsChanged)
    wavBits = Property(int, *_setting("wav_bits", int), notify=settingsChanged)
    mp3Bitrate = Property(int, *_setting("mp3_bitrate", int), notify=settingsChanged)
    shifts = Property(int, *_setting("shifts", int), notify=settingsChanged)

    def _get_device(self) -> str:
        return self._settings.device

    def _set_device(self, value: str) -> None:
        if value != self._settings.device:
            self._settings.device = value
            self._settings.save()
            self._separator.device_pref = value
            self.settingsChanged.emit()
            threading.Thread(target=self._warm_up, daemon=True).start()

    device = Property(str, _get_device, _set_device, notify=settingsChanged)

    def _get_vocals_only(self) -> bool:
        return self._settings.two_stems == "vocals"

    def _set_vocals_only(self, value: bool) -> None:
        self._settings.two_stems = "vocals" if value else None
        self._settings.save()
        self.settingsChanged.emit()

    vocalsOnly = Property(bool, _get_vocals_only, _set_vocals_only, notify=settingsChanged)

    @Property("QVariantList", constant=True)
    def models(self):
        return self._models

    @Property("QVariantList", constant=True)
    def formats(self):
        return [{"value": k, "label": k.upper(), "description": v} for k, v in FORMATS.items()]

    @Property(QUrl, notify=settingsChanged)
    def outputDirUrl(self) -> QUrl:
        return QUrl.fromLocalFile(self._settings.output_dir)

    @Slot(str)
    def setOutputDirUrl(self, url: str) -> None:
        self.outputDir = str(_local_path(url))

    # -- file d'attente ----------------------------------------------------------
    @Property(QObject, constant=True)
    def jobs(self):
        return self._jobs

    def _request(self, **kw) -> SeparationRequest:
        return SeparationRequest(
            model=self._settings.model, two_stems=self._settings.two_stems, shifts=self._settings.shifts, **kw
        )

    @Slot("QVariantList", result=int)
    def addFiles(self, urls) -> int:
        """Fichiers glissés/choisis ; un lien web glissé depuis le navigateur marche aussi."""
        if self._engine_missing():
            return 0
        added, ignored = 0, []
        for raw in urls:
            text = raw.toString() if isinstance(raw, QUrl) else str(raw)
            if is_url(text):
                added += self.addUrl(text)
                continue
            path = _local_path(text)
            if path.is_file() and is_supported(path):
                self._submit(self._request(source=path))
                added += 1
            else:
                ignored.append(path.name or text)
        if ignored:
            self.toast.emit(f"Ignoré (format non pris en charge) : {', '.join(ignored[:3])}", "error", "")
        return added

    @Slot(str, result=bool)
    def addUrl(self, text: str) -> bool:
        text = text.strip()
        if self._engine_missing():
            return False
        if not is_url(text):
            self.toast.emit("Ce n'est pas un lien valide.", "error", "")
            return False
        self._submit(self._request(url=text))
        return True

    def _engine_missing(self) -> bool:
        if self._runtime_state in ("ready", "dev"):
            return False
        self.toast.emit("Installe d'abord le moteur IA pour séparer des morceaux.", "error", "")
        self.runtimeNeeded.emit()
        return True

    def _submit(self, req: SeparationRequest) -> None:
        job = self._queue.submit(req)
        self._on_job(job)

    def _on_job(self, job: Job) -> None:
        item = {
            "jobId": job.id,
            "title": job.request.display_name,
            "status": job.status.value,
            "progress": job.progress,
            "message": job.message,
            "isUrl": bool(job.request.url),
            "active": not job.finished,
        }
        row = self._jobs.find("jobId", job.id)
        if row < 0:
            self._jobs.append(item)
        else:
            self._jobs.update(row, item)
        self.activeJobsChanged.emit()
        if job.status is JobStatus.DONE and job.entry is not None:
            self._refresh_history()
            if not self._player.playing:
                self._load(job.entry)
            self.toast.emit(f"« {job.entry.title} » séparé en {len(job.entry.stems)} pistes.", "success", "")
        elif job.status is JobStatus.FAILED:
            self.toast.emit(job.message, "error", "")

    @Property(int, notify=activeJobsChanged)
    def activeJobs(self) -> int:
        return sum(1 for it in self._jobs.items() if it["active"])

    @Slot(int)
    def cancelJob(self, job_id: int) -> None:
        self._queue.cancel(job_id)

    @Slot(int)
    def dismissJob(self, job_id: int) -> None:
        row = self._jobs.find("jobId", job_id)
        if row >= 0 and not self._jobs.items()[row]["active"]:
            self._jobs.remove(row)

    @Slot()
    def clearFinishedJobs(self) -> None:
        self._queue.clear_finished()
        for row in reversed(range(self._jobs.rowCount())):
            if not self._jobs.items()[row]["active"]:
                self._jobs.remove(row)

    # -- historique et lecteur ----------------------------------------------------
    @Property(QObject, constant=True)
    def history(self):
        return self._entries

    @Property(QObject, constant=True)
    def player(self):
        return self._player

    def _refresh_history(self) -> None:
        current = self._player.entryId
        self._entries.set_items(
            [
                {
                    "entryId": e.id,
                    "title": e.title,
                    "model": MODELS[e.model].label if e.model in MODELS else e.model,
                    "duration": _fmt_time(e.duration),
                    "created": _fmt_date(e.created),
                    "stems": ", ".join(stem_label(s) for s in e.stems),
                    "available": e.available,
                    "isUrl": bool(e.url),
                    "current": e.id == current,
                }
                for e in self._history.entries()
            ]
        )

    def _load(self, entry: HistoryEntry) -> None:
        try:
            self._player.load_entry(entry)
        except Exception as exc:
            self.toast.emit(f"Impossible d'ouvrir les pistes : {exc}", "error", "")

    @Slot(str)
    def loadEntry(self, entry_id: str) -> None:
        entry = self._history.get(entry_id)
        if entry is None or not entry.available:
            self.toast.emit("Les fichiers de cette séparation sont introuvables.", "error", "")
            return
        self._load(entry)

    @Slot(str)
    def regenerate(self, entry_id: str) -> None:
        """Refait la séparation d'un morceau avec le modèle choisi actuellement."""
        entry = self._history.get(entry_id)
        if entry is None or self._engine_missing():
            return
        source = Path(entry.source)
        if source.is_file():
            req = self._request(source=source, title=entry.title, url=entry.url)
        elif entry.url:  # fichier téléchargé supprimé : on le retélécharge
            req = self._request(url=entry.url, title=entry.title)
        else:
            self.toast.emit("Le fichier d'origine de ce morceau est introuvable.", "error", "")
            return
        self._submit(req)

    @Slot(str, bool)
    def removeEntry(self, entry_id: str, delete_files: bool) -> None:
        if self._player.entryId == entry_id:
            self._player.unload()
        self._history.remove(entry_id, delete_files=delete_files)
        self._refresh_history()

    @Slot(str, result="QVariantList")
    def entryStems(self, entry_id: str):
        entry = self._history.get(entry_id)
        if entry is None:
            return []
        return [{"stem": s, "label": stem_label(s), "color": stem_color(s)} for s in entry.stems]

    @Slot(str, result=str)
    def entryTitle(self, entry_id: str) -> str:
        entry = self._history.get(entry_id)
        return entry.title if entry else ""

    @Slot(str, result=str)
    def stemColor(self, stem: str) -> str:
        return stem_color(stem)

    # -- export ------------------------------------------------------------------
    @Slot(str, "QVariantList", bool, str, str)
    def exportEntry(self, entry_id: str, stems, merge: bool, fmt: str, dest: str) -> None:
        entry = self._history.get(entry_id)
        if entry is None or not entry.available:
            self.toast.emit("Les fichiers de cette séparation sont introuvables.", "error", "")
            self.exportFinished.emit(False)
            return
        selected = [str(s) for s in stems]
        self.exportMerge, self.exportFormat = merge, fmt
        if dest:
            self.outputDir = dest
        s = self._settings

        def work():
            try:
                paths = export_stems(
                    entry.stem_paths, selected, s.output_dir, entry.title, fmt, merge=merge,
                    labels={k: stem_label(k) for k in entry.stems}, wav_bits=s.wav_bits, mp3_bitrate=s.mp3_bitrate,
                )
                self._exportDone.emit(paths, None)
            except Exception as exc:
                self._exportDone.emit(None, exc)

        threading.Thread(target=work, daemon=True).start()

    def _on_export_done(self, paths, error) -> None:
        if error is not None:
            self.toast.emit(f"Export impossible : {error}", "error", "")
            self.exportFinished.emit(False)
            return
        n = len(paths)
        msg = "1 fichier exporté." if n == 1 else f"{n} fichiers exportés."
        self.toast.emit(msg, "success", str(paths[0].parent))
        self.exportFinished.emit(True)

    @Slot(str)
    def openFolder(self, path: str) -> None:
        if path:
            QDesktopServices.openUrl(QUrl.fromLocalFile(path))

    # -- moteur IA ---------------------------------------------------------------
    @Property(str, notify=runtimeChanged)
    def runtimeState(self) -> str:
        return self._runtime_state

    @Property(float, notify=runtimeChanged)
    def runtimeProgress(self) -> float:
        return self._runtime_progress

    @Property(str, notify=runtimeChanged)
    def runtimeMessage(self) -> str:
        return self._runtime_message

    @Property(str, notify=runtimeChanged)
    def runtimeDetail(self) -> str:
        return self._runtime_detail

    @Property(bool, constant=True)
    def hasNvidia(self) -> bool:
        return self._has_nvidia

    @Property(str, constant=True)
    def gpuLabel(self) -> str:
        """Ex. « GeForce RTX 5070 · pilote 581.57 · CUDA 13.0 »."""
        g = self._gpu
        if g is None:
            return ""
        parts = [g.label, f"pilote {g.driver}"]
        if g.cuda_max:
            parts.append(f"CUDA {g.cuda_max / 10:.1f}")
        return " · ".join(parts)

    @Slot(str)
    def installRuntime(self, variant: str) -> None:
        if self._runtime_state == "installing":
            return
        cancel = threading.Event()
        self._runtime_cancel = cancel

        def mb(n):
            return f"{n / 1048576:,.0f}".replace(",", " ") + " Mo"

        def on_progress(p, msg, done, total, bps):
            detail = f"{mb(done)} / {mb(total)} · {mb(bps)}/s" if total else ""
            self._runtimeEvent.emit("installing", p, msg, detail)

        def work():
            try:
                runtime.install(variant, on_progress, cancel, gpu=self._gpu)
                ok = runtime.activate()
                self._runtimeEvent.emit("ready" if ok else "error", 1.0,
                                        "Moteur IA installé." if ok else "Installé, mais PyTorch ne se charge pas.", "")
            except DownloadCancelled:
                self._runtimeEvent.emit("missing", 0.0, "Installation annulée.", "")
            except Exception as exc:
                self._runtimeEvent.emit("error", 0.0, f"Échec : {exc}", "")

        self._runtimeEvent.emit("installing", 0.0, "Préparation…", "")
        threading.Thread(target=work, daemon=True).start()

    @Slot()
    def cancelRuntime(self) -> None:
        if self._runtime_cancel:
            self._runtime_cancel.set()

    def _on_runtime(self, state: str, progress: float, message: str, detail: str) -> None:
        was = self._runtime_state
        self._runtime_state, self._runtime_progress = state, progress
        self._runtime_message, self._runtime_detail = message, detail
        self.runtimeChanged.emit()
        if state == "ready" and "torch" in sys.modules and was == "installing" and self._engine_ok:
            self.toast.emit("Nouveau moteur IA installé : redémarre Scinde pour l'utiliser.", "info", "")
        elif state == "ready" and was != "ready":
            self.toast.emit("Moteur IA installé : tu peux séparer des morceaux.", "success", "")
            self._engine_label = "Démarrage…"
            self.engineChanged.emit()
            threading.Thread(target=self._warm_up, daemon=True).start()
        elif state == "error":
            self.toast.emit(message, "error", "")

    # -- mises à jour --------------------------------------------------------------
    @Property("QVariantMap", notify=updateChanged)
    def updateInfo(self):
        return self._update

    @Property(str, constant=True)
    def previousVersion(self) -> str:
        return self._previous_version

    @Slot()
    def checkUpdate(self) -> None:
        self._updater.check(manual=True)

    @Slot()
    def installUpdate(self) -> None:
        if self._updater.install(relaunch=True):
            from PySide6.QtGui import QGuiApplication

            QGuiApplication.quit()

    @Slot(str)
    def openUrl(self, url: str) -> None:
        if url.startswith("https://"):
            QDesktopServices.openUrl(QUrl(url))

    def _on_update(self, data: dict) -> None:
        self._update = data
        self.updateChanged.emit()

    # -- fermeture ---------------------------------------------------------------
    def shutdown(self) -> None:
        self._updater.stop()
        self._player.mixer.close()
        self._queue.shutdown()
        # Mise à jour téléchargée mais pas installée : elle s'installe à la fermeture.
        if self._update.get("state") == "ready":
            self._updater.install(relaunch=False)

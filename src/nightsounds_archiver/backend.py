from __future__ import annotations

import os
import tomllib
from pathlib import Path

from PySide6.QtCore import QObject, Property, QRunnable, QThreadPool, Signal, Slot
from PySide6.QtGui import QColor

from .broadcasts import fetch_broadcasts
from .catalog import Catalog
from .jobs import download, transcribe


class WorkerSignals(QObject):
    finished = Signal(object)
    failed = Signal(str)


class Worker(QRunnable):
    def __init__(self, function):
        super().__init__()
        self.function = function
        self.signals = WorkerSignals()

    @Slot()
    def run(self):
        try:
            result = self.function()
        except Exception as error:
            self.signals.failed.emit(str(error) or type(error).__name__)
        else:
            self.signals.finished.emit(result)


class Backend(QObject):
    changed = Signal()

    def __init__(self, data_dir: Path | None = None):
        super().__init__()
        self.data_dir = data_dir or Path(os.environ.get(
            "XDG_DATA_HOME", str(Path.home() / ".local/share")
        )) / "nightsounds-archiver"
        self.catalog = Catalog(self.data_dir / "catalog.sqlite3")
        existing = self.catalog.programs()
        self._selected_id = existing[0]["id"] if existing else 0
        self._busy = False
        self._transcribing_id = 0
        self._status = "Your private broadcast catalog."
        self._error = ""
        self._worker = None

    @Property("QVariantList", notify=changed)
    def programs(self):
        return self.catalog.programs()

    @Property("QVariantMap", notify=changed)
    def selected(self):
        return self.catalog.get(self._selected_id) if self._selected_id else {}

    @Property(bool, notify=changed)
    def busy(self):
        return self._busy

    @Property(bool, notify=changed)
    def transcribing(self):
        return bool(self._transcribing_id and self._transcribing_id == self._selected_id)

    @Property(str, notify=changed)
    def status(self):
        return self._status

    @Property(str, notify=changed)
    def error(self):
        return self._error

    @Slot(int)
    def select(self, program_id):
        self.catalog.get(program_id)
        self._selected_id = program_id
        self.changed.emit()

    def _start(self, message, function, on_success, transcribing_id=0):
        if self._busy:
            return
        self._busy = True
        self._transcribing_id = transcribing_id
        self._status = message
        self._error = ""
        self.changed.emit()
        self._worker = Worker(function)

        def finish(result):
            try:
                self._status = on_success(result)
            except Exception as error:
                self._error = str(error) or type(error).__name__
                self._status = "The operation could not be completed."
            self._busy = False
            self._transcribing_id = 0
            self._worker = None
            self.changed.emit()

        def fail(message):
            self._busy = False
            self._transcribing_id = 0
            self._worker = None
            self._error = message
            self._status = "The operation could not be completed."
            self.changed.emit()

        self._worker.signals.finished.connect(finish)
        self._worker.signals.failed.connect(fail)
        QThreadPool.globalInstance().start(self._worker)

    @Slot()
    def refresh(self):
        def save(items):
            self.catalog.add_broadcasts(items)
            if not self._selected_id and items:
                self._selected_id = self.catalog.programs()[0]["id"]
            return f"Found {len(items)} available broadcasts."

        self._start("Checking Nightsounds Radio…", fetch_broadcasts, save)

    @Slot()
    def download_selected(self):
        if not self._selected_id or self._busy:
            return
        program = self.catalog.get(self._selected_id)
        if program["audio_path"]:
            self._error = "This broadcast already has a downloaded audio file."
            self.changed.emit()
            return
        self._start(
            "Downloading audio…",
            lambda: download(program["audio_url"], self.data_dir / "audio", program["id"]),
            lambda path: self._save_audio(program["id"], path),
        )

    def _save_audio(self, program_id, path):
        self.catalog.set_audio(program_id, path)
        return "Audio saved to your local catalog."

    @Slot()
    def transcribe_selected(self):
        if not self._selected_id or self._busy:
            return
        program = self.catalog.get(self._selected_id)
        if not program["audio_path"]:
            self._error = "Download this broadcast before transcribing it."
            self.changed.emit()
            return
        if program["transcript"]:
            self._error = "This broadcast already has a transcript."
            self.changed.emit()
            return
        self._start(
            "Transcribing locally with Whisper. This may take a while…",
            lambda: transcribe(Path(program["audio_path"])),
            lambda text: self._save_transcript(program["id"], text),
            transcribing_id=program["id"],
        )

    def _save_transcript(self, program_id, text):
        self.catalog.set_transcript(program_id, text)
        return "Transcript saved. Review it for recognition errors."


def theme_colors() -> dict:
    fallback = {
        "background": "#151820", "dark_background": "#101218",
        "lighter_background": "#202531", "foreground": "#f0f1f3",
        "dark_foreground": "#a7adb9", "accent": "#a8bdfb", "selection": "#303b52",
        "mode": "dark",
    }
    theme_path = Path.home() / ".local/state/omarchy/current/theme/colors.toml"
    try:
        with theme_path.open("rb") as file:
            fallback.update(tomllib.load(file))
    except FileNotFoundError:
        pass
    accent = QColor(fallback["accent"])
    if accent.isValid():
        channels = [accent.redF(), accent.greenF(), accent.blueF()]
        linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
                  for c in channels]
        luminance = sum(c * w for c, w in zip(linear, (0.2126, 0.7152, 0.0722)))
        fallback["accent_text"] = "#000000" if luminance > 0.179 else "#ffffff"
    else:
        fallback["accent_text"] = "#ffffff"
    return fallback

import os
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QUICK_BACKEND", "software")

from PySide6.QtCore import QObject, QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from shiboken6 import delete

from nightsounds_archiver.backend import Backend, theme_colors
import nightsounds_archiver


class UiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QGuiApplication.instance() or QGuiApplication([])

    def test_real_window_loads_and_background_refresh_updates_catalog(self):
        with tempfile.TemporaryDirectory() as directory:
            backend = Backend(Path(directory))
            engine = QQmlApplicationEngine()
            warnings = []
            engine.warnings.connect(lambda errors: warnings.extend(str(error) for error in errors))
            engine.rootContext().setContextProperty("backend", backend)
            engine.rootContext().setContextProperty("colors", theme_colors())
            engine.load(QUrl.fromLocalFile(str(Path(nightsounds_archiver.__file__).with_name("Main.qml"))))
            self.assertTrue(engine.rootObjects(), warnings)
            with patch("nightsounds_archiver.backend.fetch_broadcasts", return_value=[{
                "title": "Sample", "broadcast_date": "2026-01-01",
                "audio_url": "https://www.nightsoundsradio.org/clips/sample.mp3",
            }]):
                backend.refresh()
                deadline = time.monotonic() + 5
                while backend.busy and time.monotonic() < deadline:
                    self.app.processEvents()
                    time.sleep(0.01)
                self.app.processEvents()
            self.assertFalse(backend.busy)
            self.assertFalse(backend.error)
            self.assertEqual(backend.selected["title"], "Sample")
            self.assertFalse(warnings, warnings)
            engine.rootObjects()[0].close()
            delete(engine)

    def test_spinner_tracks_selected_transcription_and_stops_on_completion_or_error(self):
        for fail in (False, True):
            with self.subTest(fail=fail), tempfile.TemporaryDirectory() as directory:
                backend = Backend(Path(directory))
                backend.catalog.add_broadcasts([
                    {"title": "First", "broadcast_date": "2026-01-01",
                     "audio_url": "https://example.com/first.mp3"},
                    {"title": "Second", "broadcast_date": "2026-01-02",
                     "audio_url": "https://example.com/second.mp3"},
                ])
                first, second = [p["id"] for p in backend.catalog.programs()]
                backend.catalog.set_audio(first, Path(directory) / "audio.mp3")
                backend.select(first)
                engine = QQmlApplicationEngine()
                warnings = []
                engine.warnings.connect(lambda errors: warnings.extend(str(error) for error in errors))
                engine.rootContext().setContextProperty("backend", backend)
                engine.rootContext().setContextProperty("colors", theme_colors())
                engine.load(QUrl.fromLocalFile(str(Path(nightsounds_archiver.__file__).with_name("Main.qml"))))
                self.assertTrue(engine.rootObjects(), warnings)
                window = engine.rootObjects()[0]
                spinner = window.findChild(QObject, "transcriptionSpinner")
                self.assertIsNotNone(spinner)
                self.assertFalse(spinner.property("running"))
                release = threading.Event()

                def transcribe(_path):
                    if not release.wait(5):
                        raise TimeoutError("Test transcription timed out")
                    if fail:
                        raise RuntimeError("Transcription failed")
                    return "Sample transcript"

                try:
                    with patch("nightsounds_archiver.backend.transcribe", side_effect=transcribe):
                        backend.transcribe_selected()
                        self.app.processEvents()
                        self.assertTrue(spinner.property("running"))
                        backend.select(second)
                        self.app.processEvents()
                        self.assertFalse(spinner.property("running"))
                        backend.select(first)
                        self.app.processEvents()
                        self.assertTrue(spinner.property("running"))
                        release.set()
                        deadline = time.monotonic() + 5
                        while backend.busy and time.monotonic() < deadline:
                            self.app.processEvents()
                            time.sleep(0.01)
                        self.app.processEvents()
                    self.assertFalse(backend.busy)
                    self.assertFalse(spinner.property("running"))
                    self.assertEqual(bool(backend.error), fail)
                    self.assertFalse(warnings, warnings)
                finally:
                    release.set()
                    window.close()
                    delete(engine)


if __name__ == "__main__":
    unittest.main()

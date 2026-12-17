import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QUICK_BACKEND", "software")

from PySide6.QtCore import QUrl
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


if __name__ == "__main__":
    unittest.main()

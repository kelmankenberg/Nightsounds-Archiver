import os
import sys
from pathlib import Path

from PySide6.QtCore import QFileSystemWatcher, QTimer, QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickWindow
from shiboken6 import delete

from .backend import Backend, theme_colors


def main():
    app = QGuiApplication(sys.argv)
    app.setApplicationName("Nightsounds Archiver")
    app.setDesktopFileName("nightsounds-archiver")
    backend = Backend()
    engine = QQmlApplicationEngine()
    engine.rootContext().setContextProperty("backend", backend)
    engine.rootContext().setContextProperty("colors", theme_colors())
    watcher = QFileSystemWatcher()

    def watch_theme():
        theme = Path.home() / ".local/state/omarchy/current/theme/colors.toml"
        paths = [theme, *theme.parents]
        paths = [str(path) for path in paths if path.exists() and path != Path("/")]
        existing = watcher.files() + watcher.directories()
        if existing:
            watcher.removePaths(existing)
        if paths:
            watcher.addPaths(paths)

    def update_theme(_path):
        try:
            engine.rootContext().setContextProperty("colors", theme_colors())
        except (OSError, ValueError) as error:
            print(f"Could not reload theme: {error}", file=sys.stderr)
        watch_theme()

    watcher.fileChanged.connect(update_theme)
    watcher.directoryChanged.connect(update_theme)
    watch_theme()
    engine.load(QUrl.fromLocalFile(str(Path(__file__).with_name("Main.qml"))))
    if not engine.rootObjects():
        return 1
    screenshot = os.environ.get("NIGHTSOUNDS_SCREENSHOT")
    if screenshot:
        def capture():
            window = engine.rootObjects()[0]
            if not isinstance(window, QQuickWindow):
                print("Could not capture the application window.", file=sys.stderr)
                app.exit(1)
                return
            app.exit(0 if window.grabWindow().save(screenshot) else 1)
        QTimer.singleShot(800, capture)
    result = app.exec()
    delete(engine)
    return result


if __name__ == "__main__":
    sys.exit(main())

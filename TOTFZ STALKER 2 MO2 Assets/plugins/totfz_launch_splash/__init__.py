from pathlib import Path
import mobase
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import QLabel, QWidget


class LaunchSplashOverlay(QWidget):
    def __init__(self, image_path: Path, parent=None):
        super().__init__(parent)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)

        label = QLabel(self)
        pixmap = QPixmap(str(image_path))
        if not pixmap.isNull():
            pixmap = pixmap.scaled(
                1280, 720,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            label.setPixmap(pixmap)
            self.resize(pixmap.size())

    def show_centered(self, duration_ms: int = 4000):
        screen = self.screen().availableGeometry()
        self.move(
            screen.center().x() - self.width() // 6,
            screen.center().y() - self.height() // 6,
        )
        self.show()
        QTimer.singleShot(duration_ms, self.close)


class TOTFZLaunchSplashPlugin(mobase.IPlugin):
    def __init__(self):
        super().__init__()
        self._organizer = None
        self._overlay = None

    def name(self) -> str:
        return "TOTFZ Game Launch Splash"

    def localizedName(self) -> str:
        return self.name()

    def author(self) -> str:
        return "XirlioMerazul"

    def description(self) -> str:
        return "Displays the Radioactive Bin logo overlay when launching Stalker 2."

    def version(self) -> mobase.VersionInfo:
        return mobase.VersionInfo(1, 0, 0, 0)

    def settings(self):
        return [
            mobase.PluginSetting(
                "duration_seconds",
                "How many seconds to display the launch logo",
                10,
            )
        ]

    def init(self, organizer: mobase.IOrganizer) -> bool:
        self._organizer = organizer
        organizer.onAboutToRun(self._on_about_to_run)
        return True

    def _on_about_to_run(self, app_path: str) -> bool:
        logo_path = Path(__file__).with_name("TOTFZ_launch_logo.png")
        if logo_path.exists():
            secs = int(self._organizer.pluginSetting(self.name(), "duration_seconds") or 10)
            self._overlay = LaunchSplashOverlay(logo_path)
            self._overlay.show_centered(secs * 1000)
        return True


def createPlugins():
    return [TOTFZLaunchSplashPlugin()]

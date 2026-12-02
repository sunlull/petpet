"""PetPet V1.0 — Desktop file-eating Shiba Inu pet.

Drag any unwanted file onto the dog (or feed via right-click / system tray).
The dog walks over, sniffs to confirm, chomps the file icon bite-by-bite with
pixel crumbs, and safely moves the file to the OS Recycle Bin / Trash.
"""

from __future__ import annotations

import sys

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QAction, QColor, QIcon, QPainter, QPixmap
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from ui.overlay_window import DogWindow


def _create_tray_icon() -> QIcon:
    """Render a minimal cute paw tray icon without external image dependencies."""
    pm = QPixmap(64, 64)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing, True)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#E89B48"))
    # Main pad
    p.drawEllipse(QRectF(14, 28, 36, 26))
    # Toes
    p.drawEllipse(QRectF(8, 16, 13, 15))
    p.drawEllipse(QRectF(25, 10, 14, 16))
    p.drawEllipse(QRectF(43, 16, 13, 15))
    p.end()
    return QIcon(pm)


def _acquire_single_instance(app_id: str = "petpet_desktop_dog_v1") -> QLocalServer | None:
    """Prevent launching duplicate PetPet instances."""
    probe = QLocalSocket()
    probe.connectToServer(app_id)
    if probe.waitForConnected(150):
        probe.disconnectFromServer()
        return None

    QLocalServer.removeServer(app_id)
    server = QLocalServer()
    if not server.listen(app_id):
        return None
    return server


def main() -> int:
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    app.setApplicationName("PetPet")

    instance_server = _acquire_single_instance()
    if instance_server is None:
        return 0

    def quit_app() -> None:
        tray.hide()
        dog_win.food_win.close()
        dog_win.close()
        instance_server.close()
        app.quit()

    dog_win = DogWindow(on_quit=quit_app)
    dog_win.show()

    # System tray menu
    tray = QSystemTrayIcon(_create_tray_icon(), app)
    tray.setToolTip("PetPet — 桌面吃文件小狗")

    tray_menu = QMenu()
    feed_act = QAction("喂一个文件...", tray_menu)
    feed_act.triggered.connect(dog_win.open_file_picker)
    tray_menu.addAction(feed_act)

    show_act = QAction("把小狗叫出来", tray_menu)
    show_act.triggered.connect(lambda: (dog_win.show(), dog_win.raise_()))
    tray_menu.addAction(show_act)

    tray_menu.addSeparator()
    quit_act = QAction("退出 PetPet", tray_menu)
    quit_act.triggered.connect(quit_app)
    tray_menu.addAction(quit_act)

    tray.setContextMenu(tray_menu)
    tray.show()

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())

"""Frameless transparent desktop windows for PetPet: DogWindow + FoodWindow."""

from __future__ import annotations

import math
import random
from pathlib import Path
from typing import Callable, Optional

from PySide6.QtCore import QPoint, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QAction, QColor, QDragEnterEvent, QDropEvent, QFont, QMouseEvent, QPainter
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from core.file_ops import analyze_file_taste, move_to_recycle_bin
from core.locator_win import get_windows_desktop_icon_pos
from core.state_machine import DogState, PendingMeal, PetStateMachine
from ui.bite_renderer import BiteIconEngine
from ui.dog_painter import draw_shiba_dog


class FoodWindow(QWidget):
    """Floating transparent window holding the fake file icon, crumbs, and confirm bubble."""

    confirmed = Signal()
    cancelled = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.setWindowFlags(
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setFixedSize(220, 210)

        self.engine: Optional[BiteIconEngine] = None
        self.icon_origin = (74, 92)

        # Confirmation bubble widget at top of FoodWindow
        self.confirm_box = QWidget(self)
        self.confirm_box.setGeometry(10, 6, 200, 74)
        self.confirm_box.setStyleSheet(
            """
            QWidget {
                background-color: rgba(28, 30, 36, 232);
                border: 1px solid rgba(255, 255, 255, 45);
                border-radius: 12px;
                color: #FFFFFF;
                font-size: 12px;
            }
            QPushButton#eatBtn {
                background-color: #E89B48;
                color: #1E140B;
                border: none;
                border-radius: 8px;
                padding: 4px 12px;
                font-weight: bold;
            }
            QPushButton#eatBtn:hover { background-color: #F3AE61; }
            QPushButton#cancelBtn {
                background-color: rgba(255, 255, 255, 26);
                color: #E5E7EB;
                border: none;
                border-radius: 8px;
                padding: 4px 12px;
            }
            QPushButton#cancelBtn:hover { background-color: rgba(255, 255, 255, 45); }
            """
        )
        layout = QVBoxLayout(self.confirm_box)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(6)

        self.prompt_label = QLabel("要吃掉这个文件吗？")
        self.prompt_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.prompt_label)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)
        self.eat_btn = QPushButton("开吃！")
        self.eat_btn.setObjectName("eatBtn")
        self.eat_btn.clicked.connect(self.confirmed.emit)

        self.cancel_btn = QPushButton("算了")
        self.cancel_btn.setObjectName("cancelBtn")
        self.cancel_btn.clicked.connect(self.cancelled.emit)

        btn_row.addWidget(self.eat_btn)
        btn_row.addWidget(self.cancel_btn)
        layout.addLayout(btn_row)
        self.confirm_box.hide()

    def setup_meal(self, meal: PendingMeal) -> None:
        self.engine = BiteIconEngine(meal.file_path, meal.total_bites)
        short_name = meal.file_path.name
        if len(short_name) > 14:
            short_name = short_name[:11] + "..."
        self.prompt_label.setText(f"吃掉 {short_name}？")
        self.confirm_box.hide()
        self.move(meal.target_x - 110, meal.target_y - 128)
        self.show()
        self.raise_()
        self.update()

    def show_confirm(self) -> None:
        self.confirm_box.show()
        self.raise_()

    def hide_confirm(self) -> None:
        self.confirm_box.hide()

    def apply_bite(self, bite_index: int, from_left: bool) -> None:
        if self.engine is not None:
            self.engine.apply_bite(bite_index, from_left=from_left)
            self.update()

    def step_particles(self) -> bool:
        if self.engine is not None and self.engine.particles:
            self.engine.step_particles()
            self.update()
            return True
        return False

    def paintEvent(self, event) -> None:  # noqa: N802
        if self.engine is None:
            return
        painter = QPainter(self)
        self.engine.draw(painter, self.icon_origin)


class DogWindow(QWidget):
    """Main transparent desktop pet window that roams, accepts drops, and eats files."""

    def __init__(self, on_quit: Callable[[], None]) -> None:
        super().__init__()
        self._on_quit = on_quit
        self.fsm = PetStateMachine(require_confirm=True)
        self.food_win = FoodWindow()
        self.food_win.confirmed.connect(self._on_confirm_eat)
        self.food_win.cancelled.connect(self._on_cancel_eat)

        self.setWindowFlags(
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAcceptDrops(True)
        self.setFixedSize(210, 175)

        # Position & animation state
        screen = QApplication.primaryScreen().availableGeometry()
        self.dog_x = float(screen.right() - 260)
        self.dog_y = float(screen.bottom() - 200)
        self.move(int(self.dog_x), int(self.dog_y))

        self.phase = 0.0
        self.facing_left = True
        self._drag_offset: Optional[QPoint] = None
        self._roam_target_x: Optional[float] = None
        self._idle_ticks = 0
        self._chomp_ticks = 0
        self._burp_ticks = 0
        self._toast_text = ""
        self._toast_ticks = 0
        self._eating_from_left = True

        # 60 FPS main loop
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(16)

        self.show_toast("把不要的文件拖给我吃吧！(只进回收站)")

    def show_toast(self, text: str, duration_ticks: int = 160) -> None:
        self._toast_text = text
        self._toast_ticks = duration_ticks
        self.update()

    def feed_files(self, paths: list[Path], drop_pos: Optional[QPoint] = None) -> None:
        """Queue one or more files for the dog to walk over and eat."""
        screen = QApplication.primaryScreen().availableGeometry()

        for idx, path in enumerate(paths):
            if not path.exists():
                continue

            # Try Windows desktop icon locator first; otherwise place food a fun walking distance away
            win_pos = get_windows_desktop_icon_pos(path)
            if win_pos is not None:
                dpr = self.devicePixelRatioF() or 1.0
                tx = int(win_pos[0] / dpr) + 32
                ty = int(win_pos[1] / dpr) + 32
            elif drop_pos is not None:
                # Offset slightly so the dog visibly walks over to eat it
                offset_x = -140 if self.dog_x > screen.center().x() else 140
                tx = max(screen.left() + 130, min(screen.right() - 130, drop_pos.x() + offset_x + idx * 24))
                ty = max(screen.top() + 140, min(screen.bottom() - 110, drop_pos.y()))
            else:
                tx = random.randint(screen.left() + 180, max(screen.left() + 200, screen.right() - 180))
                ty = int(self.dog_y + 90)

            taste = analyze_file_taste(path)
            meal = PendingMeal(
                file_path=path,
                target_x=tx,
                target_y=ty,
                total_bites=taste.bites,
                flavor_comment=taste.comment,
            )
            started = self.fsm.enqueue_meal(meal)
            if started and self.fsm.current_meal is not None:
                self._prepare_current_meal_visuals()

    def open_file_picker(self) -> None:
        files, _ = QFileDialog.getOpenFileNames(self, "选择要喂给小狗的文件")
        if files:
            self.feed_files([Path(f) for f in files])

    def _prepare_current_meal_visuals(self) -> None:
        meal = self.fsm.current_meal
        if meal is None:
            return
        self.food_win.setup_meal(meal)
        self.show_toast("发现零食，冲呀！", duration_ticks=80)

    def _on_confirm_eat(self) -> None:
        if self.fsm.confirm_eat():
            self.food_win.hide_confirm()
            self._chomp_ticks = 0
            self.show_toast("开吃！(点我可以吐出来撤销)", duration_ticks=120)

    def _on_cancel_eat(self) -> None:
        cancelled = self.fsm.cancel_current_meal()
        self.food_win.hide()
        if cancelled is not None:
            self.show_toast("好吧，不吃这个～")
        if self.fsm.state == DogState.RUN_TO_FILE:
            self._prepare_current_meal_visuals()

    def _tick(self) -> None:
        self.phase += 0.05
        if self._toast_ticks > 0:
            self._toast_ticks -= 1
            if self._toast_ticks == 0:
                self._toast_text = ""

        self.food_win.step_particles()
        state = self.fsm.state

        if state == DogState.IDLE:
            self._idle_ticks += 1
            if self._idle_ticks > 220:
                self._idle_ticks = 0
                screen = QApplication.primaryScreen().availableGeometry()
                self._roam_target_x = float(
                    random.randint(screen.left() + 40, max(screen.left() + 60, screen.right() - 240))
                )
                self.fsm.set_roam()

        elif state == DogState.ROAM:
            if self._roam_target_x is None:
                self.fsm.set_idle()
            else:
                dx = self._roam_target_x - self.dog_x
                if abs(dx) < 4.0:
                    self._roam_target_x = None
                    self.fsm.set_idle()
                else:
                    self.facing_left = dx < 0
                    self.dog_x += math.copysign(1.6, dx)
                    self.move(int(self.dog_x), int(self.dog_y))

        elif state == DogState.RUN_TO_FILE and self.fsm.current_meal is not None:
            meal = self.fsm.current_meal
            # Stop right next to the food icon
            self._eating_from_left = (self.dog_x + 105) <= meal.target_x
            stop_x = meal.target_x - (168 if self._eating_from_left else 42)
            stop_y = meal.target_y - 108

            dx = stop_x - self.dog_x
            dy = stop_y - self.dog_y
            dist = math.hypot(dx, dy)
            if dist < 8.0:
                self.dog_x, self.dog_y = float(stop_x), float(stop_y)
                self.move(int(self.dog_x), int(self.dog_y))
                self.facing_left = not self._eating_from_left
                next_state = self.fsm.arrive_at_file()
                if next_state == DogState.SNIFF_CONFIRM:
                    self.food_win.show_confirm()
                else:
                    self._chomp_ticks = 0
                    self.show_toast("开吃！(点我可以吐出来撤销)", duration_ticks=120)
            else:
                speed = 7.5
                self.facing_left = dx < 0
                self.dog_x += (dx / dist) * speed
                self.dog_y += (dy / dist) * speed
                self.move(int(self.dog_x), int(self.dog_y))

        elif state == DogState.CHOMP and self.fsm.current_meal is not None:
            self._chomp_ticks += 1
            # One big bite every ~0.6s (36 frames at 60 FPS)
            if self._chomp_ticks % 36 == 0:
                finished, meal = self.fsm.take_bite()
                if meal is not None:
                    self.food_win.apply_bite(meal.bites_taken, from_left=self._eating_from_left)
                    if finished:
                        ok, msg = move_to_recycle_bin(meal.file_path)
                        self._burp_ticks = 0
                        if ok:
                            self.show_toast(meal.flavor_comment, duration_ticks=150)
                        else:
                            self.show_toast(msg, duration_ticks=180)

        elif state == DogState.BURP:
            self._burp_ticks += 1
            if self._burp_ticks == 55:
                self.food_win.hide()
            if self._burp_ticks > 110:
                self._burp_ticks = 0
                next_state = self.fsm.finish_burp()
                if next_state == DogState.RUN_TO_FILE:
                    self._prepare_current_meal_visuals()

        self.update()

    # --- Drag & Drop files onto the dog ---

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:  # noqa: N802
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self.show_toast("闻到文件香味了！松手喂我～", duration_ticks=40)

    def dropEvent(self, event: QDropEvent) -> None:  # noqa: N802
        paths = [
            Path(url.toLocalFile())
            for url in event.mimeData().urls()
            if url.isLocalFile()
        ]
        if paths:
            global_drop = self.mapToGlobal(event.position().toPoint())
            self.feed_files(paths, drop_pos=global_drop)
            event.acceptProposedAction()

    # --- Mouse interactions ---

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.LeftButton:
            # Click while chomping = spit out and cancel deletion!
            if self.fsm.state == DogState.CHOMP:
                cancelled = self.fsm.cancel_current_meal()
                self.food_win.hide()
                if cancelled is not None:
                    self.show_toast("呸！吐出来啦，文件完好无损！")
                return
            self._drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
        elif event.button() == Qt.RightButton:
            self._show_context_menu(event.globalPosition().toPoint())

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if self._drag_offset is not None and event.buttons() & Qt.LeftButton:
            new_pos = event.globalPosition().toPoint() - self._drag_offset
            self.dog_x = float(new_pos.x())
            self.dog_y = float(new_pos.y())
            self.move(new_pos)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        self._drag_offset = None

    def _show_context_menu(self, global_pos: QPoint) -> None:
        menu = QMenu(self)
        feed_act = QAction("喂一个文件...", self)
        feed_act.triggered.connect(self.open_file_picker)
        menu.addAction(feed_act)

        confirm_act = QAction("吃前弹窗确认（防误删）", self)
        confirm_act.setCheckable(True)
        confirm_act.setChecked(self.fsm.require_confirm)
        confirm_act.triggered.connect(self._toggle_confirm)
        menu.addAction(confirm_act)

        menu.addSeparator()
        quit_act = QAction("让小狗回窝（退出）", self)
        quit_act.triggered.connect(self._on_quit)
        menu.addAction(quit_act)
        menu.exec(global_pos)

    def _toggle_confirm(self, checked: bool) -> None:
        self.fsm.require_confirm = checked
        if checked:
            self.show_toast("已开启吃前确认模式")
        else:
            self.show_toast("快捷开吃模式：吃的时候点我可吐出撤销！")

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)

        # Draw toast speech bubble above dog
        if self._toast_text:
            bubble = QRectF(8, 4, self.width() - 16, 32)
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(28, 30, 36, 225))
            painter.drawRoundedRect(bubble, 12, 12)
            painter.setPen(Qt.white)
            painter.setFont(QFont("sans-serif", 9))
            painter.drawText(bubble.adjusted(6, 0, -6, 0), Qt.AlignCenter, self._toast_text)

        dog_rect = QRectF(25, 42, 160, 122)
        draw_shiba_dog(
            painter,
            dog_rect,
            state=self.fsm.state,
            phase=self.phase,
            facing_left=self.facing_left,
        )

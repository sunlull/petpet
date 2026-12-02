"""Progressive bite-by-bite file icon masking and pixel crumb particle engine."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from pathlib import Path
from typing import List, Tuple

from PySide6.QtCore import QFileInfo, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QFileIconProvider


@dataclass
class CrumbParticle:
    x: float
    y: float
    vx: float
    vy: float
    size: float
    color: QColor
    life: float = 1.0
    decay: float = 0.035


class BiteIconEngine:
    """Holds a stand-in file icon pixmap, carves bite marks out of it, and animates crumbs."""

    ICON_SIZE = 72

    def __init__(self, file_path: Path, total_bites: int) -> None:
        self.file_path = file_path
        self.total_bites = max(1, total_bites)
        self.bites_taken = 0
        self.particles: List[CrumbParticle] = []
        self._palette: List[QColor] = []

        self.base_pixmap = self._extract_file_pixmap(file_path)
        self.current_pixmap = self.base_pixmap.copy()
        self._palette = self._sample_colors(self.base_pixmap)

    def _extract_file_pixmap(self, file_path: Path) -> QPixmap:
        """Extract OS file icon via QFileIconProvider; fallback to a styled badge."""
        try:
            provider = QFileIconProvider()
            icon = provider.icon(QFileInfo(str(file_path)))
            pm = icon.pixmap(self.ICON_SIZE, self.ICON_SIZE)
            if not pm.isNull():
                return pm
        except Exception:  # noqa: BLE001
            pass

        # Fallback clean document icon
        pm = QPixmap(self.ICON_SIZE, self.ICON_SIZE)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setPen(QPen(QColor("#334155"), 2.2))
        p.setBrush(QColor("#F8FAFC"))
        p.drawRoundedRect(QRectF(10, 6, 52, 60), 8, 8)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#3B82F6"))
        p.drawRoundedRect(QRectF(16, 40, 40, 18), 4, 4)
        p.setPen(Qt.white)
        p.setFont(QFont("sans-serif", 8, QFont.Bold))
        ext = (file_path.suffix.lstrip(".") or "FILE")[:4].upper()
        p.drawText(QRectF(16, 40, 40, 18), Qt.AlignCenter, ext)
        p.end()
        return pm

    def _sample_colors(self, pixmap: QPixmap) -> List[QColor]:
        img: QImage = pixmap.toImage()
        colors: List[QColor] = []
        w, h = img.width(), img.height()
        for _ in range(28):
            c = img.pixelColor(random.randint(0, max(0, w - 1)), random.randint(0, max(0, h - 1)))
            if c.alpha() > 140:
                colors.append(c)
        if not colors:
            colors = [QColor("#60A5FA"), QColor("#F59E0B"), QColor("#E2E8F0")]
        return colors

    def apply_bite(self, bite_index: int, from_left: bool = True) -> None:
        """Carve one jagged bite mark out of the icon and emit pixel crumbs."""
        self.bites_taken = bite_index
        if bite_index >= self.total_bites:
            self.current_pixmap.fill(Qt.transparent)
            self._spawn_crumbs(self.ICON_SIZE * 0.5, self.ICON_SIZE * 0.5, count=18)
            return

        # Compute progressive bite center sweeping across the icon from the dog's side
        ratio = bite_index / self.total_bites
        if from_left:
            cx = self.ICON_SIZE * (ratio * 0.92)
        else:
            cx = self.ICON_SIZE * (1.0 - ratio * 0.92)
        cy = self.ICON_SIZE * (0.35 + 0.3 * ((bite_index % 2) == 0))
        radius = self.ICON_SIZE * (0.34 + 0.08 * ratio)

        # Punch out a scalloped/jagged bite shape using CompositionMode_Clear
        p = QPainter(self.current_pixmap)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setCompositionMode(QPainter.CompositionMode_Clear)
        p.setPen(Qt.NoPen)
        p.setBrush(Qt.transparent)

        path = QPainterPath()
        path.addEllipse(QPointF(cx, cy), radius, radius)
        # Add 3 smaller tooth scallops around the bite edge
        for tooth in range(3):
            angle = (-0.6 + tooth * 0.6) if from_left else (math.pi - 0.6 + tooth * 0.6)
            tx = cx + math.cos(angle) * radius * 0.72
            ty = cy + math.sin(angle) * radius * 0.72
            path.addEllipse(QPointF(tx, ty), radius * 0.42, radius * 0.42)

        p.fillPath(path, Qt.transparent)
        p.end()

        self._spawn_crumbs(cx, cy, count=12)

    def _spawn_crumbs(self, x: float, y: float, count: int) -> None:
        for _ in range(count):
            angle = random.uniform(-math.pi, 0.25)
            speed = random.uniform(2.2, 6.4)
            self.particles.append(
                CrumbParticle(
                    x=x,
                    y=y,
                    vx=math.cos(angle) * speed,
                    vy=math.sin(angle) * speed - random.uniform(1.0, 3.0),
                    size=random.uniform(3.0, 6.5),
                    color=random.choice(self._palette),
                    life=1.0,
                    decay=random.uniform(0.025, 0.048),
                )
            )

    def step_particles(self) -> None:
        alive: List[CrumbParticle] = []
        for pt in self.particles:
            pt.x += pt.vx
            pt.y += pt.vy
            pt.vy += 0.28  # gravity
            pt.life -= pt.decay
            if pt.life > 0:
                alive.append(pt)
        self.particles = alive

    def draw(self, painter: QPainter, origin: Tuple[int, int]) -> None:
        ox, oy = origin
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing, True)

        if self.bites_taken < self.total_bites:
            painter.drawPixmap(ox, oy, self.current_pixmap)

            # Filename pill under icon
            name = self.file_path.name
            if len(name) > 16:
                name = name[:13] + "..."
            label_rect = QRectF(ox - 24, oy + self.ICON_SIZE + 4, self.ICON_SIZE + 48, 22)
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(24, 24, 28, 175))
            painter.drawRoundedRect(label_rect, 8, 8)
            painter.setPen(Qt.white)
            painter.setFont(QFont("sans-serif", 9))
            painter.drawText(label_rect, Qt.AlignCenter, name)

        # Draw flying pixel crumbs
        painter.setPen(Qt.NoPen)
        for pt in self.particles:
            c = QColor(pt.color)
            c.setAlpha(max(0, min(255, int(pt.life * 255))))
            painter.setBrush(c)
            painter.drawRoundedRect(
                QRectF(ox + pt.x, oy + pt.y, pt.size, pt.size), 1.5, 1.5
            )

        painter.restore()

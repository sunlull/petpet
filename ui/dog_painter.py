"""Procedural vector Shiba Inu dog renderer with per-state animations.

Zero external sprite sheets required for V1.0 so the app runs out of the box.
"""

from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QPainter, QPainterPath, QPen

from core.state_machine import DogState


def draw_shiba_dog(
    painter: QPainter,
    rect: QRectF,
    state: DogState,
    phase: float,
    facing_left: bool = False,
) -> None:
    """Draw an animated cute Shiba Inu centered in `rect`."""
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing, True)

    cx = rect.center().x()
    cy = rect.center().y() + 10
    painter.translate(cx, cy)
    if facing_left:
        painter.scale(-1.0, 1.0)

    # Palette
    fur = QColor("#E89B48")
    fur_dark = QColor("#C67A2C")
    cream = QColor("#FFF6E5")
    outline = QColor("#3A291C")
    nose_color = QColor("#2B1E16")
    blush = QColor("#FF8FA3")
    collar = QColor("#E04F5F")
    bell = QColor("#FFD166")

    # Animation offsets by state
    bob_y = 0.0
    leg_swing = 0.0
    tail_wag = math.sin(phase * 4.0) * 10.0
    mouth_open = 0.0
    head_tilt = 0.0
    head_lunge_x = 0.0

    if state == DogState.IDLE:
        bob_y = math.sin(phase * 2.5) * 2.0
    elif state == DogState.ROAM:
        bob_y = abs(math.sin(phase * 7.0)) * -4.0
        leg_swing = math.sin(phase * 7.0) * 11.0
        tail_wag = math.sin(phase * 8.0) * 14.0
    elif state == DogState.RUN_TO_FILE:
        bob_y = abs(math.sin(phase * 14.0)) * -7.0
        leg_swing = math.sin(phase * 14.0) * 18.0
        tail_wag = math.sin(phase * 16.0) * 20.0
        head_tilt = 6.0
    elif state == DogState.SNIFF_CONFIRM:
        bob_y = math.sin(phase * 5.0) * 1.5
        head_tilt = 12.0 + math.sin(phase * 10.0) * 3.0
        head_lunge_x = 5.0
        tail_wag = math.sin(phase * 12.0) * 18.0
    elif state == DogState.CHOMP:
        chomp_cycle = (math.sin(phase * 16.0) + 1.0) * 0.5
        mouth_open = chomp_cycle
        head_lunge_x = chomp_cycle * 8.0
        head_tilt = chomp_cycle * 10.0 - 4.0
        bob_y = -chomp_cycle * 3.0
        tail_wag = math.sin(phase * 18.0) * 22.0
    elif state == DogState.BURP:
        bob_y = math.sin(phase * 6.0) * 3.0
        tail_wag = math.sin(phase * 20.0) * 26.0
        head_tilt = -6.0

    # Ground shadow
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor(0, 0, 0, 38))
    painter.drawEllipse(QRectF(-40, 32, 80, 14))

    painter.translate(0, bob_y)
    pen = QPen(outline, 2.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)

    # Curled Shiba tail
    painter.save()
    painter.translate(-34, -4)
    painter.rotate(-20 + tail_wag)
    tail_path = QPainterPath()
    tail_path.moveTo(0, 4)
    tail_path.cubicTo(-22, -2, -26, -28, -4, -28)
    tail_path.cubicTo(8, -28, 10, -14, 0, -10)
    tail_path.closeSubpath()
    painter.setPen(pen)
    painter.setBrush(fur)
    painter.drawPath(tail_path)
    painter.restore()

    # Back legs
    painter.setPen(pen)
    painter.setBrush(fur_dark)
    _draw_leg(painter, -22, 16, -leg_swing * 0.8)
    _draw_leg(painter, 16, 16, leg_swing * 0.8)

    # Body
    painter.setPen(pen)
    painter.setBrush(fur)
    painter.drawRoundedRect(QRectF(-36, -12, 68, 36), 18, 18)

    # Cream belly patch
    painter.setPen(Qt.NoPen)
    painter.setBrush(cream)
    painter.drawEllipse(QRectF(-18, 4, 42, 18))

    # Front legs
    painter.setPen(pen)
    painter.setBrush(fur)
    _draw_leg(painter, -14, 18, leg_swing)
    _draw_leg(painter, 22, 18, -leg_swing)

    # Red collar + bell
    painter.setPen(QPen(outline, 2.0))
    painter.setBrush(collar)
    painter.drawRoundedRect(QRectF(12, -10, 22, 10), 4, 4)
    painter.setBrush(bell)
    painter.drawEllipse(QRectF(28, -2, 9, 9))

    # Head group
    painter.save()
    painter.translate(24 + head_lunge_x, -18)
    painter.rotate(head_tilt)

    # Back ear
    ear_back = QPainterPath()
    ear_back.moveTo(-4, -18)
    ear_back.lineTo(4, -36)
    ear_back.lineTo(14, -18)
    ear_back.closeSubpath()
    painter.setPen(pen)
    painter.setBrush(fur_dark)
    painter.drawPath(ear_back)

    # Head base
    painter.setBrush(fur)
    painter.drawEllipse(QRectF(-22, -24, 46, 42))

    # Front ear
    ear_front = QPainterPath()
    ear_front.moveTo(-14, -16)
    ear_front.lineTo(-10, -37)
    ear_front.lineTo(4, -20)
    ear_front.closeSubpath()
    painter.setBrush(fur)
    painter.drawPath(ear_front)

    inner_ear = QPainterPath()
    inner_ear.moveTo(-11, -19)
    inner_ear.lineTo(-9, -30)
    inner_ear.lineTo(0, -21)
    inner_ear.closeSubpath()
    painter.setPen(Qt.NoPen)
    painter.setBrush(cream)
    painter.drawPath(inner_ear)

    # Cream muzzle & cheeks
    painter.setBrush(cream)
    painter.drawEllipse(QRectF(-6, -4, 30, 22))
    painter.drawEllipse(QRectF(14, -6, 16, 16))

    # Shiba eyebrows
    painter.setBrush(cream)
    painter.drawEllipse(QRectF(2, -14, 6, 4))
    painter.drawEllipse(QRectF(13, -14, 5, 4))

    # Eyes
    blink = (state == DogState.IDLE) and (math.sin(phase * 1.3) > 0.96)
    painter.setPen(QPen(nose_color, 2.4, Qt.SolidLine, Qt.RoundCap))
    if state == DogState.BURP:
        # Happy ^ ^ eyes
        painter.drawArc(QRectF(2, -10, 8, 7), 20 * 16, 140 * 16)
        painter.drawArc(QRectF(13, -10, 7, 7), 20 * 16, 140 * 16)
    elif blink:
        painter.drawLine(QPointF(3, -6), QPointF(9, -6))
        painter.drawLine(QPointF(14, -6), QPointF(19, -6))
    else:
        painter.setPen(Qt.NoPen)
        painter.setBrush(nose_color)
        painter.drawEllipse(QRectF(3, -9, 5.5, 6))
        painter.drawEllipse(QRectF(14, -9, 5, 6))
        # Eye highlights
        painter.setBrush(Qt.white)
        painter.drawEllipse(QRectF(5, -8, 2, 2))
        painter.drawEllipse(QRectF(15.5, -8, 1.8, 1.8))

    # Rosy cheeks
    painter.setPen(Qt.NoPen)
    blush_alpha = 180 if state in (DogState.BURP, DogState.CHOMP) else 100
    painter.setBrush(QColor(blush.red(), blush.green(), blush.blue(), blush_alpha))
    painter.drawEllipse(QRectF(-2, 0, 8, 5))

    # Nose
    painter.setBrush(nose_color)
    painter.drawEllipse(QRectF(23, -3, 7, 5))

    # Mouth (animated chomp or cute smile)
    if mouth_open > 0.15:
        open_h = 4.0 + mouth_open * 10.0
        painter.setPen(QPen(outline, 2.0))
        painter.setBrush(QColor("#A83244"))
        painter.drawEllipse(QRectF(14, 3, 14, open_h))
        # Tongue
        painter.setPen(Qt.NoPen)
        painter.setBrush(blush)
        painter.drawEllipse(QRectF(17, 3 + open_h * 0.45, 9, open_h * 0.5))
    else:
        painter.setPen(QPen(outline, 2.0, Qt.SolidLine, Qt.RoundCap))
        painter.drawArc(QRectF(13, 1, 9, 7), 200 * 16, 140 * 16)

    painter.restore()

    # Extra state effects (unflipped sparkle / hearts)
    if state == DogState.BURP:
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor("#FF6B81"))
        float_y = -48 - (math.sin(phase * 6.0) + 1.0) * 6.0
        painter.drawEllipse(QRectF(18, float_y, 7, 7))
        painter.drawEllipse(QRectF(23, float_y, 7, 7))

    painter.restore()


def _draw_leg(painter: QPainter, x: float, y: float, angle_deg: float) -> None:
    painter.save()
    painter.translate(x, y)
    painter.rotate(angle_deg)
    painter.drawRoundedRect(QRectF(-5, 0, 10, 18), 5, 5)
    painter.restore()

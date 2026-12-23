# -*- coding: utf-8 -*-
"""自绘单色图标。

Windows 上 "⚙" 会被 Segoe UI Emoji 接管渲染成彩色 emoji，与极简黑白风格冲突，
因此齿轮用 QPainterPath 直接画：外圈梯形齿 + 中心镂空，2 倍过采样保证高分屏清晰。
"""

from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QIcon,
    QPainter,
    QPainterPath,
    QPainterPathStroker,
    QPixmap,
    QPolygonF,
)


def _clamp01(value: float) -> float:
    return 0.0 if value < 0 else (1.0 if value > 1 else value)


def _tooth_profile(angle: float, teeth: int) -> float:
    """把一个齿的相位映射成 0（齿根）→ 1（齿顶）的梯形轮廓。"""
    phase = (angle * teeth / (2 * math.pi)) % 1.0
    rise = _clamp01((phase - 0.22) / 0.16)
    fall = _clamp01((0.78 - phase) / 0.16)
    return rise * fall


def gear_pixmap(size: int, color: str, teeth: int = 8, samples: int = 160) -> QPixmap:
    scale = 2
    px = QPixmap(size * scale, size * scale)
    px.setDevicePixelRatio(scale)
    px.fill(Qt.transparent)

    center = QPointF(size / 2.0, size / 2.0)
    r_tip = size * 0.465
    r_root = size * 0.345
    r_hole = size * 0.145

    points = []
    for i in range(samples):
        angle = 2 * math.pi * i / samples
        r = r_root + (r_tip - r_root) * _tooth_profile(angle, teeth)
        points.append(
            QPointF(center.x() + r * math.sin(angle), center.y() - r * math.cos(angle))
        )

    body = QPainterPath()
    body.addPolygon(QPolygonF(points))
    body.closeSubpath()

    hole = QPainterPath()
    hole.addEllipse(
        QRectF(center.x() - r_hole, center.y() - r_hole, r_hole * 2, r_hole * 2)
    )

    shape = body.subtracted(hole)

    painter = QPainter(px)
    painter.setRenderHint(QPainter.Antialiasing, True)
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor(color))
    painter.drawPath(shape)
    painter.end()
    return px


def gear_icon(size: int = 18, color: str = "#8C8C86", active: str = "#17171A") -> QIcon:
    icon = QIcon()
    icon.addPixmap(gear_pixmap(size, color), QIcon.Normal)
    icon.addPixmap(gear_pixmap(size, color), QIcon.Disabled)
    icon.addPixmap(gear_pixmap(size, active), QIcon.Active)
    icon.addPixmap(gear_pixmap(size, active), QIcon.Selected)
    return icon


# ------------------------------------------------------------
# 消息复制键：两个错位的圆角方框（后面的框被前面的框挡住一角）
# ------------------------------------------------------------
def _stroke_path(path: QPainterPath, width: float) -> QPainterPath:
    stroker = QPainterPathStroker()
    stroker.setWidth(width)
    stroker.setCapStyle(Qt.RoundCap)
    stroker.setJoinStyle(Qt.RoundJoin)
    return stroker.createStroke(path)


def _new_canvas(size: int):
    """按 16 单位网格设计，3 倍过采样再按逻辑尺寸返回，高分屏不发虚。"""
    scale = 3
    px = QPixmap(size * scale, size * scale)
    px.setDevicePixelRatio(scale)
    px.fill(Qt.transparent)
    painter = QPainter(px)
    painter.setRenderHint(QPainter.Antialiasing, True)
    painter.setPen(Qt.NoPen)
    k = size / 16.0
    painter.scale(k, k)
    return px, painter


def copy_pixmap(size: int = 15, color: str = "#4E6268") -> QPixmap:
    px, painter = _new_canvas(size)
    stroke = 1.7
    back = QPainterPath()
    back.addRoundedRect(QRectF(2.0, 2.0, 7.6, 7.6), 2.0, 2.0)
    front = QPainterPath()
    front.addRoundedRect(QRectF(6.2, 6.2, 7.8, 7.8), 2.0, 2.0)

    back_line = _stroke_path(back, stroke)
    front_line = _stroke_path(front, stroke)
    # 前面的框连同其外侧留白一起把后框切掉，形成「错位叠放」的缺口
    cutter = QPainterPath()
    cutter.addRoundedRect(QRectF(6.2 - 0.9, 6.2 - 0.9, 7.8 + 1.8, 7.8 + 1.8), 2.7, 2.7)

    painter.setBrush(QColor(color))
    painter.drawPath(back_line.subtracted(cutter))
    painter.drawPath(front_line)
    painter.end()
    return px


def check_pixmap(size: int = 15, color: str = "#2E7D4F") -> QPixmap:
    px, painter = _new_canvas(size)
    line = QPainterPath()
    line.moveTo(3.2, 8.4)
    line.lineTo(6.6, 11.8)
    line.lineTo(12.8, 4.8)
    painter.setBrush(QColor(color))
    painter.drawPath(_stroke_path(line, 1.9))
    painter.end()
    return px


def copy_icon(size: int = 15, color: str = "#4E6268", active: str = "#17171A") -> QIcon:
    icon = QIcon()
    icon.addPixmap(copy_pixmap(size, color), QIcon.Normal)
    icon.addPixmap(copy_pixmap(size, color), QIcon.Disabled)
    icon.addPixmap(copy_pixmap(size, active), QIcon.Active)
    icon.addPixmap(copy_pixmap(size, active), QIcon.Selected)
    return icon


def check_icon(size: int = 15, color: str = "#2E7D4F") -> QIcon:
    icon = QIcon()
    for mode in (QIcon.Normal, QIcon.Active, QIcon.Selected):
        icon.addPixmap(check_pixmap(size, color), mode)
    return icon

# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


from typing import override

from PySide6.QtCore import QPoint, QSize, Qt
from PySide6.QtGui import QColor, QPainter, QPaintEvent
from PySide6.QtWidgets import QPushButton, QWidget

from tagstudio.qt.views.styles.color_overlay import svg_color_overlay
from tagstudio.qt.views.styles.stylesheets import capsule_button_style
from tagstudio.qt.views.styles.tag_icons import ICON_SIZE

_ICON_SIZE = QSize(ICON_SIZE, ICON_SIZE)


class CapsuleButton(QPushButton):
    """An icon button shown on a Capsule, like (-) and (+)."""

    def __init__(self, icon: bytes, height: int, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._icon = icon
        self._primary_color = QColor()
        self._text_color = QColor()
        self._highlight_color = QColor()
        self.setFlat(True)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setFixedHeight(height)
        self.setHidden(True)

    def set_colors(
        self,
        primary_color: QColor,
        text_color: QColor,
        border_color: QColor,
        highlight_color: QColor,
        is_pill: bool,
    ) -> None:
        """Color the button and its icon from its Capsule's colors."""
        self._primary_color = primary_color
        self._text_color = text_color
        self._highlight_color = highlight_color
        self.setStyleSheet(
            capsule_button_style(
                primary_color,
                text_color,
                border_color,
                highlight_color,
                radius=self.height() // 2 if is_pill else None,
            )
        )
        self.update()

    @override
    def paintEvent(self, arg__1: QPaintEvent) -> None:
        super().paintEvent(arg__1)
        color = (
            self._highlight_color
            if self.isDown()
            else self._text_color
            if self.underMouse()
            else self._primary_color
        )
        pixmap = svg_color_overlay(self._icon, color, self.devicePixelRatioF(), _ICON_SIZE)
        painter = QPainter(self)
        painter.drawPixmap(
            QPoint((self.width() - ICON_SIZE) // 2, (self.height() - ICON_SIZE) // 2), pixmap
        )
        painter.end()

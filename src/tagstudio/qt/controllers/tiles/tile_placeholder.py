# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


from typing import override

from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QPainter, QPaintEvent
from PySide6.QtWidgets import QSizePolicy, QWidget

from tagstudio.qt.views.styles.stylesheets import (
    CAPSULE_HEIGHT,
    HALF_PAD,
    INNER_RADIUS,
    PAD,
    RADIUS,
    tile_hover_color,
)

_TILE_COUNT = 3
_TITLE_WIDTH = 128
_TITLE_HEIGHT = 22
_CONTENT_TOP = _TITLE_HEIGHT + PAD
_CONTENT_HEIGHT = CAPSULE_HEIGHT * 2 + HALF_PAD  # Same as two rows of tags with padding
_TILE_HEIGHT = _CONTENT_TOP + _CONTENT_HEIGHT
_TILE_SPACING = PAD * 3


class TilePlaceholder(QWidget):
    """Blank tile shapes that stand in for tiles while they load."""

    def __init__(self) -> None:
        super().__init__()
        # This stops a scrollbar from appearing for the placeholder
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMaximumHeight(
            HALF_PAD + _TILE_COUNT * _TILE_HEIGHT + (_TILE_COUNT - 1) * _TILE_SPACING
        )

    @override
    def paintEvent(self, arg__1: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(tile_hover_color())
        content_width = self.width() - HALF_PAD * 2
        for index in range(_TILE_COUNT):
            top = HALF_PAD + index * (_TILE_HEIGHT + _TILE_SPACING)
            title = QRect(HALF_PAD, top, _TITLE_WIDTH, _TITLE_HEIGHT)
            content = QRect(HALF_PAD, top + _CONTENT_TOP, content_width, _CONTENT_HEIGHT)
            painter.drawRoundedRect(title, INNER_RADIUS, INNER_RADIUS)
            painter.drawRoundedRect(content, RADIUS, RADIUS)
        painter.end()

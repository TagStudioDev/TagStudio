# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


from pathlib import Path
from typing import override

import structlog
from PySide6.QtCore import QEvent, Qt, Signal
from PySide6.QtGui import QEnterEvent, QFont, QMouseEvent
from PySide6.QtWidgets import QSizePolicy, QWidget

from tagstudio.qt.views.elided_label import ElidedLabel

logger = structlog.get_logger(__name__)


class FileOpenerLabel(ElidedLabel):
    """A file's name that opens the file when clicked."""

    clicked = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent=parent)
        self.filepath: Path | None = None
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        font = self.font()
        font.setWeight(QFont.Weight.DemiBold)
        self.setFont(font)

    def set_file_path(self, filepath: Path) -> None:
        """Set the file to name and open."""
        self.filepath = filepath
        self.setText(filepath.name)

    def _set_underlined(self, underlined: bool) -> None:
        font = self.font()
        font.setUnderline(underlined)
        self.setFont(font)

    @override
    def enterEvent(self, event: QEnterEvent) -> None:
        self._set_underlined(underlined=True)
        super().enterEvent(event)

    @override
    def leaveEvent(self, event: QEvent) -> None:
        self._set_underlined(underlined=False)
        super().leaveEvent(event)

    @override
    def mousePressEvent(self, ev: QMouseEvent) -> None:
        if ev.button() == Qt.MouseButton.LeftButton and self.filepath is not None:
            self.clicked.emit()
        else:
            super().mousePressEvent(ev)

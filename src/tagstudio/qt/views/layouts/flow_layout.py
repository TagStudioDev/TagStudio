# SPDX-FileCopyrightText: (C) 2013 Riverbank Computing Limited.
# SPDX-FileCopyrightText: (C) 2022 The Qt Company Ltd.
# SPDX-FileCopyrightText: (C) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


"""PySide6 port of the widgets/layouts/flowlayout example from Qt v6.x."""

from typing import Literal, override

from PySide6.QtCore import QMargins, QPoint, QRect, QSize, Qt
from PySide6.QtWidgets import QLayout, QLayoutItem, QSizePolicy, QWidget

from tagstudio.core.utils.types import unwrap


class FlowLayout(QLayout):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)

        if parent is not None:
            self.setContentsMargins(QMargins(0, 0, 0, 0))

        self._item_list: list[QLayoutItem] = []
        self.grid_efficiency = False

    @override
    def addItem(self, arg__1: QLayoutItem) -> None:
        self._item_list.append(arg__1)

    @override
    def count(self) -> int:
        return len(self._item_list)

    @override
    def itemAt(self, index: int) -> QLayoutItem | None:
        if 0 <= index < len(self._item_list):
            return self._item_list[index]

        return None

    @override
    def takeAt(self, index: int) -> QLayoutItem | None:
        if 0 <= index < len(self._item_list):
            return self._item_list.pop(index)

        return None

    @override
    def expandingDirections(self) -> Qt.Orientation:
        return Qt.Orientation.Horizontal

    @override
    def hasHeightForWidth(self) -> Literal[True]:
        return True

    @override
    def heightForWidth(self, arg__1: int) -> int:
        return self._do_layout(QRect(0, 0, arg__1, 0), test_only=True)

    @override
    def setGeometry(self, arg__1: QRect) -> None:
        super().setGeometry(arg__1)
        self._do_layout(arg__1, test_only=False)

    def enable_grid_optimizations(self, value: bool) -> None:
        """Enable or Disable efficiencies when all objects are equally sized."""
        self.grid_efficiency = value

    @override
    def sizeHint(self) -> QSize:
        return self.minimumSize()

    @override
    def minimumSize(self) -> QSize:
        if self.grid_efficiency:
            if self._item_list:
                return self._item_list[0].minimumSize()
            else:
                return QSize()
        else:
            size = QSize()

            for item in self._item_list:
                size = size.expandedTo(item.minimumSize())

            size += QSize(2 * self.contentsMargins().top(), 2 * self.contentsMargins().top())
            return size

    @staticmethod
    def _style_spacing(widget: QWidget) -> tuple[int, int]:
        style = widget.style()
        spacing_x = style.layoutSpacing(
            QSizePolicy.ControlType.PushButton,
            QSizePolicy.ControlType.PushButton,
            Qt.Orientation.Horizontal,
        )
        spacing_y = style.layoutSpacing(
            QSizePolicy.ControlType.PushButton,
            QSizePolicy.ControlType.PushButton,
            Qt.Orientation.Vertical,
        )
        # NOTE: Styles return -1 for no preferred spacing
        return max(spacing_x, 0), max(spacing_y, 0)

    def _do_layout(self, rect: QRect, test_only: bool) -> int:
        x = rect.x()
        y = rect.y()
        line_height = 0
        spacing = self.spacing()
        layout_spacing_x = 0
        layout_spacing_y = 0

        if self.grid_efficiency and self._item_list:
            layout_spacing_x, layout_spacing_y = self._style_spacing(
                unwrap(self._item_list[0].widget())
            )

        for item in self._item_list:
            if not self.grid_efficiency:
                layout_spacing_x, layout_spacing_y = self._style_spacing(unwrap(item.widget()))
            space_x = spacing + layout_spacing_x
            space_y = spacing + layout_spacing_y
            width = min(item.sizeHint().width(), rect.width())
            next_x = x + width + space_x
            if next_x - space_x > rect.right() and line_height > 0:
                x = rect.x()
                y = y + line_height + space_y
                next_x = x + width + space_x
                line_height = 0

            if not test_only:
                item.setGeometry(QRect(QPoint(x, y), QSize(width, item.sizeHint().height())))

            x = next_x
            line_height = max(line_height, item.sizeHint().height())

        if not self._item_list:
            return 0

        return y + line_height - rect.y()

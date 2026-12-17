# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


from typing import override

from PySide6.QtCore import QEvent, QSize, Qt
from PySide6.QtGui import QAction, QContextMenuEvent, QTransform
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QSizePolicy, QVBoxLayout, QWidget

from tagstudio.qt.resource_manager import ResourceManager
from tagstudio.qt.views.styles.color_overlay import svg_color_overlay, theme_foreground_color
from tagstudio.qt.views.styles.stylesheets import (
    CHEVRON_SIZE,
    HALF_PAD,
    container_style,
    icon_button_style,
)

_TITLE_ICON_SIZE = QSize(18, 18)


class CollapsibleSection(QWidget):
    """A collapsable panel section."""

    def __init__(self, svg: bytes, title: str, *contents: QWidget) -> None:
        super().__init__()
        self.is_collapsed = False
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self._header = QWidget()
        self._header.setObjectName("section_header")
        self._header_layout = QHBoxLayout(self._header)
        self._header_layout.setContentsMargins(0, 0, 0, 0)
        self._header_layout.setSpacing(HALF_PAD)
        self._svg = svg
        self._icon_label = QLabel()
        self.collapse_button = QPushButton()
        self.collapse_button.setFlat(True)
        self.collapse_button.setStyleSheet(icon_button_style())
        self.collapse_button.setFixedSize(CHEVRON_SIZE)
        self.collapse_button.setIconSize(CHEVRON_SIZE)
        self.collapse_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.collapse_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._set_icons()
        self._header_layout.addWidget(self._icon_label)
        self._title_label = QLabel(f"<b>{title}</b>")
        self._title_label.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self._header_layout.addWidget(self._title_label, stretch=1)
        self._header_layout.addWidget(self.collapse_button)
        layout.addWidget(self._header)

        self._contents = QWidget()
        self._contents_max_height = self._contents.maximumHeight()
        contents_layout = QVBoxLayout(self._contents)
        contents_layout.setContentsMargins(0, 0, 0, 0)
        contents_layout.setSpacing(HALF_PAD)
        for widget in contents:
            contents_layout.addWidget(widget, stretch=1)
        layout.addWidget(self._contents, stretch=1)
        layout.addStretch()  # Keeps the title in place while the contents are hidden

    @override
    def changeEvent(self, event: QEvent) -> None:
        if event.type() == QEvent.Type.ThemeChange:
            self._set_icons()
        super().changeEvent(event)

    @override
    def event(self, event: QEvent) -> bool:
        if (
            isinstance(event, QContextMenuEvent)
            and self.contextMenuPolicy() == Qt.ContextMenuPolicy.ActionsContextMenu
        ):
            self._header.setStyleSheet(
                container_style(self._header.objectName(), is_highlighted=True, has_hover=False)
            )
            is_handled = super().event(event)
            self._header.setStyleSheet("")
            return is_handled
        return super().event(event)

    @property
    def header_height(self) -> int:
        return max(
            self._title_label.sizeHint().height(), _TITLE_ICON_SIZE.height(), CHEVRON_SIZE.height()
        )

    def add_header_actions(self, actions: list[QAction]) -> None:
        """Add these actions to the header's context menu."""
        self.addActions(actions)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.ActionsContextMenu)

    def set_collapsed(self, collapsed: bool) -> None:
        self.is_collapsed = collapsed
        self._set_collapse_icon()

    def fit_contents(self, height: float) -> None:
        """Limit the contents to fit within this section height."""
        section_height = min(round(height), self.height())
        contents_height = max(0, section_height - self.header_height)
        self._contents.setMaximumHeight(contents_height)
        self._contents.setHidden(contents_height == 0)

    def finish_contents(self) -> None:
        # Hide the contents if collapsed and stop limiting their height
        self._contents.setMaximumHeight(self._contents_max_height)
        self._contents.setHidden(self.is_collapsed)

    def _set_icons(self) -> None:
        pixel_ratio = self._icon_label.devicePixelRatioF()
        self._icon_label.setPixmap(
            svg_color_overlay(self._svg, theme_foreground_color(), pixel_ratio, _TITLE_ICON_SIZE)
        )
        self._expand_icon = svg_color_overlay(
            ResourceManager().chevron_down, theme_foreground_color(), pixel_ratio, CHEVRON_SIZE
        )
        self._collapse_icon = self._expand_icon.transformed(QTransform().scale(1, -1))
        self._collapse_icon.setDevicePixelRatio(self._expand_icon.devicePixelRatio())
        self._set_collapse_icon()

    def _set_collapse_icon(self) -> None:
        icon = self._expand_icon if self.is_collapsed else self._collapse_icon
        self.collapse_button.setIcon(icon)

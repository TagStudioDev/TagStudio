# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


from typing import override
from warnings import catch_warnings

import structlog
from PySide6.QtCore import QEvent, QObject, Signal
from PySide6.QtGui import QColor, QPainter, QPaintEvent
from PySide6.QtWidgets import QHBoxLayout, QPushButton, QStyle, QWidget

from tagstudio.qt.views.pagination_view import PaginationView
from tagstudio.qt.views.styles.stylesheets import LARGE_RADIUS, is_dark_theme
from tagstudio.qt.views.styles.widget_effects import SurfaceStyle, WidgetEffects, fill_path

logger = structlog.get_logger(__name__)


class Pagination(QWidget):
    _BACKGROUND_OPACITY = 0.9
    _RIGHT_MARGIN = 6
    HEIGHT = 36

    index = Signal(int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setHidden(True)
        self.setFixedHeight(self.HEIGHT)
        self._effect = WidgetEffects()

        self.setLayout(PaginationView())
        self._connect_callbacks()

        if parent is not None:
            parent.installEventFilter(self)
            self._sync_geometry()

    @override
    def changeEvent(self, event: QEvent) -> None:
        if event.type() == QEvent.Type.ThemeChange:
            self.layout().set_button_icons()
        super().changeEvent(event)

    @override
    def layout(self) -> PaginationView:
        return super().layout()  # pyright: ignore[reportReturnType]

    def _connect_callbacks(self) -> None:
        self.layout().current_page_field.returnPressed.connect(
            lambda: self._goto_page(int(self.layout().current_page_field.text()) - 1)
        )

    def update_buttons(self, page_count: int, index: int, emit: bool = True):
        if index < 0:
            raise ValueError("Negative index detected")

        view = self.layout()
        for i in range(0, 10):
            if button := self._get_button_at(view.start_buffer_layout, i):
                button.setHidden(True)
            if button := self._get_button_at(view.end_buffer_layout, i):
                button.setHidden(True)

        end_page = page_count - 1
        # Hide everything if there are only one or less pages.
        if page_count <= 1:
            self.setHidden(True)

        # Enable/Disable Next + Prev Buttons
        elif page_count > 1:
            if index == 0:
                view.prev_button.setDisabled(True)
            else:
                self._assign_click(view.prev_button, index - 1)
                view.prev_button.setDisabled(False)

            if index == end_page:
                view.next_button.setDisabled(True)
            else:
                self._assign_click(view.next_button, index + 1)
                view.next_button.setDisabled(False)

            # Set Ellipses Sizes
            if 8 <= page_count <= 11:
                end_scale = max(1, page_count - index - 6)
                start_scale = max(1, index - 5)
            elif page_count > 11:
                end_scale = max(1, 7 - index)
                start_scale = max(1, (7 - (end_page - index)))
            else:
                end_scale, start_scale = 1, 1

            if page_count >= 8:
                end_size = view._BUTTON_SIZE.width() * end_scale + (3 * (end_scale - 1))
                start_size = view._BUTTON_SIZE.width() * start_scale + (3 * (start_scale - 1))
                view.end_ellipses.setMinimumWidth(end_size)
                view.end_ellipses.setMaximumWidth(end_size)
                view.start_ellipses.setMinimumWidth(start_size)
                view.start_ellipses.setMaximumWidth(start_size)

            # Enable/Disable Ellipses
            if index <= view._BUFFER_PAGE_COUNT + 1:
                view.start_ellipses.setHidden(True)
            else:
                view.start_ellipses.setHidden(False)
                self._assign_click(view.start_button, 0)
            if index >= (page_count - view._BUFFER_PAGE_COUNT - 2):
                view.end_ellipses.setHidden(True)
            else:
                view.end_ellipses.setHidden(False)

            # Hide/Unhide Start + End Buttons
            if index != 0:
                view.start_button.setText("1")
                self._assign_click(view.start_button, 0)
                view.start_button.setHidden(False)
            else:
                view.start_button.setHidden(True)
            if index != page_count - 1:
                view.end_button.setText(str(page_count))
                self._assign_click(view.end_button, page_count - 1)
                view.end_button.setHidden(False)
            else:
                view.end_button.setHidden(True)

            if index == 0 or index == 1:
                view.start_buffer_container.setHidden(True)
            else:
                view.start_buffer_container.setHidden(False)

            if index == page_count - 1 or index == page_count - 2:
                view.end_buffer_container.setHidden(True)
            else:
                view.end_buffer_container.setHidden(False)

            # Current Field and Buffer Pages
            for i in range(0, page_count):
                # Set Field
                if i == index:
                    if button := self._get_button_at(view.start_buffer_layout, i):
                        button.setHidden(True)
                    if button := self._get_button_at(view.end_buffer_layout, i):
                        button.setHidden(True)
                    view.current_page_field.setText(str(i + 1))

                start_offset = max(0, index - view._BUFFER_PAGE_COUNT * 2)
                end_offset = min(page_count - 1, index)
                if i < index:
                    if (i != 0) and i >= index - view._BUFFER_PAGE_COUNT:
                        if button := self._get_button_at(
                            view.start_buffer_layout, i - start_offset
                        ):
                            button.setHidden(False)
                            button.setText(str(i + 1))
                            self._assign_click(button, i)
                    else:
                        if button := self._get_button_at(view.start_buffer_layout, i):
                            button.setHidden(True)
                        if button := self._get_button_at(view.end_buffer_layout, i):
                            button.setHidden(True)
                elif i > index:
                    if i != page_count - 1 and i <= index + view._BUFFER_PAGE_COUNT:
                        if button := self._get_button_at(view.end_buffer_layout, i - end_offset):
                            button.setHidden(False)
                            button.setText(str(i + 1))
                            self._assign_click(button, i)
                    else:
                        if button := self._get_button_at(view.end_buffer_layout, i):
                            button.setHidden(True)
                        for j in range(0, view._BUFFER_PAGE_COUNT):
                            if button := self._get_button_at(
                                view.end_buffer_layout, i - end_offset + j
                            ):
                                button.setHidden(True)

                    if button := self._get_button_at(view.start_buffer_layout, i - 1):
                        button.setHidden(True)

            self.setHidden(False)
            self._sync_geometry()
            self.raise_()

        view.validator.setTop(page_count)
        if emit:
            self.index.emit(index)

    def _goto_page(self, index: int):
        self.update_buttons(self.layout().validator.top(), index)

    def _assign_click(self, button: QPushButton, index: int):
        with catch_warnings(record=True):
            button.clicked.disconnect()
        button.clicked.connect(lambda checked=False, i=index: self._goto_page(i))

    @staticmethod
    def _get_button_at(layout: QHBoxLayout, index: int) -> QPushButton | None:
        """Safely return a button in a layout at a given index, if it exists."""
        item = layout.itemAt(index)
        widget = item.widget() if item else None
        return widget if isinstance(widget, QPushButton) else None

    @override
    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if watched is self.parentWidget() and event.type() == QEvent.Type.Resize:
            self._sync_geometry()
        return super().eventFilter(watched, event)

    def _sync_geometry(self):
        """Fit the bar to its buttons and center it along the bottom of the browsing area."""
        parent = self.parentWidget()
        if parent is None:
            return
        view = self.layout()
        # Lay out the page buttons first since their containers' sizes are cached until then
        view.start_buffer_layout.activate()
        view.end_buffer_layout.activate()
        # Don't obscure the browsing area scrollbar
        scroll_bar_width = self.style().pixelMetric(QStyle.PixelMetric.PM_ScrollBarExtent)
        available_width = max(0, parent.width() - max(self._RIGHT_MARGIN, scroll_bar_width))
        width = min(view.sizeHint().width(), available_width)
        x = (available_width - width) // 2
        self.setGeometry(x, parent.height() - self.HEIGHT, width, self.HEIGHT)

    @override
    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        # No edge on the bottom
        rect = self.rect().adjusted(0, 0, 0, LARGE_RADIUS)
        path = fill_path(rect, LARGE_RADIUS)
        self._effect.paint_window_background(painter, path, self.window(), self._BACKGROUND_OPACITY)

        # Darken the window background in dark mode
        if is_dark_theme():
            painter.fillPath(path, QColor(0, 0, 0, 100))

        self._effect.paint_outlines(painter, rect, LARGE_RADIUS, style=SurfaceStyle.EMBOSSED)
        painter.end()

# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


import time
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING, override

import structlog
from PySide6.QtCore import QEvent, QPointF, QRectF, Qt, QThreadPool, QTimer, Signal
from PySide6.QtGui import QColor, QPainter, QPaintEvent, QPixmap, QResizeEvent
from PySide6.QtWidgets import QWidget

from tagstudio.core.library.alchemy.models import Entry
from tagstudio.core.utils.types import unwrap
from tagstudio.qt.qt_file_renderer import QtFileRenderer
from tagstudio.qt.views.preview_cluster_view import PreviewClusterView
from tagstudio.qt.views.preview_thumb_view import PreviewThumbView
from tagstudio.qt.views.styles.stylesheets import RADIUS
from tagstudio.qt.views.styles.widget_effects import WidgetEffects, rounded_rect_path

if TYPE_CHECKING:
    from tagstudio.qt.qt_driver import QtDriver

logger = structlog.get_logger(__name__)


class PreviewCluster(QWidget):
    """A cluster of thumbnails for multiple entries."""

    _SHOW_RENDERS_DELAY_MS = 50  # Keeps the old preview shown while the new one renders
    _RESIZE_RENDER_DELAY_MS = 200

    _entries_fetched = Signal(object)  # {Path: Entry}

    def __init__(self, driver: QtDriver) -> None:
        super().__init__()
        self._driver = driver
        self._effect = WidgetEffects()
        self._file_renderer = QtFileRenderer(driver.lib)
        self._render_pool = QThreadPool(self)
        self._render_pool.setMaxThreadCount(1)

        self._show_renders_timer = QTimer(self)
        self._show_renders_timer.setInterval(self._SHOW_RENDERS_DELAY_MS)
        self._show_renders_timer.setSingleShot(True)
        self._resize_render_timer = QTimer(self)
        self._resize_render_timer.setInterval(self._RESIZE_RENDER_DELAY_MS)
        self._resize_render_timer.setSingleShot(True)

        self._entry_ids: list[int] = []
        self._entry_paths: dict[Path, int] = {}
        self._render_timestamp = 0.0
        self._renders: dict[int, tuple[QPixmap, bool]] = {}  # {Entry ID: (Image, Is Icon)}

        # None shows the loading icon
        self._shown_renders: dict[int, tuple[QPixmap, bool] | None] = {}

        self.setMinimumSize(*PreviewThumbView.MINIMUM_SIZE)
        self.setLayout(PreviewClusterView())
        self._connect_callbacks()

    @override
    def layout(self) -> PreviewClusterView:
        layout = super().layout()
        assert isinstance(layout, PreviewClusterView)
        return layout

    def _connect_callbacks(self) -> None:
        self._entries_fetched.connect(self._on_entries_fetched)
        self._file_renderer.updated.connect(self._on_rendered)
        self._show_renders_timer.timeout.connect(self._show_renders)
        self._resize_render_timer.timeout.connect(self._request_renders)

    def show_entries(self, entry_ids: list[int]) -> None:
        """Show a cluster for two or more entries."""
        stack_cutoff = max(PreviewClusterView.THUMBS_PER_ROW)  # Use a stack layout after this count
        self._entry_ids = entry_ids[-(stack_cutoff + 1) :]  # Only the most recently selected
        self._request_renders()

    def _request_renders(self) -> None:
        """Queue renders for the thumbnails."""
        self._render_pool.clear()
        self._render_timestamp = time.time()
        self._renders = {}
        if not self._entry_ids:
            self._show_renders()
            return

        self._show_renders_timer.start()
        cells = self.layout().cell_rects(self.size(), len(self._entry_ids))
        thumb_size = round(cells[0].width())
        cached_resolution = self._driver.lib.settings.cached_thumb_resolution
        pixel_ratio = min(self.devicePixelRatio(), cached_resolution / thumb_size)
        entry_ids = sorted(
            self._entry_ids, key=lambda entry_id: self._shown_renders.get(entry_id) is not None
        )
        self._render_pool.start(
            partial(
                self._render_entries, self._render_timestamp, entry_ids, thumb_size, pixel_ratio
            )
        )

    def _render_entries(
        self, timestamp: float, entry_ids: list[int], thumb_size: int, pixel_ratio: float
    ) -> None:
        try:
            library_dir = unwrap(self._driver.lib.library_dir)
            entries = {library_dir / e.path: e for e in self._driver.lib.get_entries(entry_ids)}
        except Exception as e:
            logger.error("[PreviewCluster] Error fetching entries", error=e)
            return

        self._entries_fetched.emit(entries)
        for path, entry in entries.items():
            if timestamp != self._render_timestamp:
                return
            self._file_renderer.render(
                self._driver.cache_manager,
                timestamp,
                path,
                (thumb_size, thumb_size),
                pixel_ratio,
                is_thumb=True,
                date_modified=entry.date_modified,
                is_letterboxed=False,
            )

    def _on_entries_fetched(self, entries: dict[Path, Entry]) -> None:
        self._entry_paths = {path: entry.id for path, entry in entries.items()}

    def _on_rendered(
        self,
        timestamp: float,
        image: QPixmap,
        path: Path,
        border_color: QColor | None,
        _is_loading: bool,
    ) -> None:
        if timestamp != self._render_timestamp:
            return

        entry_id = self._entry_paths[path]
        is_icon = border_color is not None
        self._renders[entry_id] = (image, is_icon)
        is_finished = len(self._renders) == len(self._entry_paths)
        if is_finished or not self._show_renders_timer.isActive():
            self._show_renders()

    def _show_renders(self) -> None:
        """Replace the shown cluster with the finished renders."""
        self._show_renders_timer.stop()
        self._shown_renders = {
            entry_id: self._renders.get(entry_id, self._shown_renders.get(entry_id))
            for entry_id in self._entry_ids
        }
        self.update()

    @override
    def paintEvent(self, event: QPaintEvent) -> None:
        if not self._shown_renders:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        count = len(self._shown_renders)
        cells = self.layout().cell_rects(self.size(), count)
        for index, render in enumerate(self._shown_renders.values()):
            cell = cells[index]
            if render is None:
                is_icon = True
                image = self._file_renderer.loading_image(
                    (round(cell.width()), round(cell.height())), self.devicePixelRatio()
                )
            else:
                image, is_icon = render
            image_size = image.deviceIndependentSize()
            image_rect = QRectF(
                QPointF(), image_size.scaled(cell.size(), Qt.AspectRatioMode.KeepAspectRatio)
            )
            image_rect.moveCenter(cell.center())
            painter.save()
            if count not in PreviewClusterView.THUMBS_PER_ROW:
                if is_icon:
                    # Slightly rounder than the border so it gets covered
                    path = rounded_rect_path(image_rect, RADIUS + 1.5)
                    self._effect.paint_window_background(painter, path, self.window(), opacity=1)
                painter.setOpacity(self.layout().stack_opacity(index, count))
            painter.setClipPath(rounded_rect_path(image_rect, RADIUS))
            painter.drawPixmap(image_rect, image, QRectF(image.rect()))
            painter.restore()
        painter.end()

    @override
    def resizeEvent(self, event: QResizeEvent) -> None:
        if self._entry_ids:
            self._resize_render_timer.start()
        super().resizeEvent(event)

    @override
    def changeEvent(self, event: QEvent) -> None:
        if event.type() == QEvent.Type.ThemeChange:
            self._file_renderer.refresh_current_theme()
            self._request_renders()
        super().changeEvent(event)

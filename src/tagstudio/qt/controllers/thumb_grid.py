# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


import time
from pathlib import Path
from typing import TYPE_CHECKING, override

import structlog
from PySide6.QtCore import QEvent, QObject, QPoint, QRect, Qt, QThreadPool, QTimer, Signal
from PySide6.QtGui import QColor, QKeyEvent, QMouseEvent, QPixmap
from PySide6.QtWidgets import QApplication, QFrame, QScrollArea, QWidget

from tagstudio.core.library.alchemy.enums import ItemType
from tagstudio.core.library.alchemy.models import Entry
from tagstudio.core.library.library_settings import ShowLabelOption
from tagstudio.core.utils.types import unwrap
from tagstudio.previews.media_probe import can_have_duration, get_duration
from tagstudio.qt.controllers.item_thumb import ItemThumb
from tagstudio.qt.controllers.pagination import Pagination
from tagstudio.qt.qt_file_renderer import QtFileRenderer
from tagstudio.qt.views.layouts.thumb_grid_layout import ThumbGridLayout
from tagstudio.qt.views.styles.stylesheets import box_selection_style

if TYPE_CHECKING:
    from tagstudio.qt.qt_driver import QtDriver

logger = structlog.get_logger(__name__)


class ThumbGrid(QWidget):
    """A scrollable grid of item thumbnails."""

    _BOX_SCROLL_INTERVAL_MS = 16  # Scrolls every interval while box selecting past an edge
    _DURATION_DELAY_MS = 200  # Allows fast scrolling without getting lagged by duration labels
    _RESIZE_RENDER_DELAY_MS = 200  # Allows more responsive rapid resizing
    _SHOW_THUMBS_DELAY_MS = 200  # Allows quick renders to appear together without a loading flash

    _duration_loaded = Signal(Path, object)
    _entries_fetched = Signal(int, object, object)
    visible_changed = Signal(int)  # ID of the first visible entry

    def __init__(self, driver: QtDriver, pagination: Pagination) -> None:
        super().__init__()
        self.setObjectName("thumb_grid")
        self.setStyleSheet("QWidget#thumb_grid { background: transparent; }")
        self._driver = driver
        self._renderer = QtFileRenderer(driver.lib)

        self._box_scroll_timer = QTimer(self)
        self._box_scroll_timer.setInterval(self._BOX_SCROLL_INTERVAL_MS)
        self._duration_timer = QTimer(self)
        self._duration_timer.setInterval(self._DURATION_DELAY_MS)
        self._duration_timer.setSingleShot(True)
        self._resize_render_timer = QTimer(self)
        self._resize_render_timer.setInterval(self._RESIZE_RENDER_DELAY_MS)
        self._resize_render_timer.setSingleShot(True)
        self._show_thumbs_timer = QTimer(self)
        self._show_thumbs_timer.setInterval(self._SHOW_THUMBS_DELAY_MS)
        self._show_thumbs_timer.setSingleShot(True)

        self._box_rect = QWidget(self)
        self._box_rect.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self._box_rect.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._box_rect.setStyleSheet(box_selection_style())
        self._box_rect.hide()

        self._box_cursor = QPoint()
        self._box_entries: dict[int, None] = {}  # Entries in the selection box, in grid order
        self._box_origin: QPoint | None = None
        self._changed_while_fetching: set[int] = set()
        self._does_box_toggle = False  # Ctrl+Drag toggles the selection instead of adding
        self._durations: dict[Path, float | None] = {}
        self._entries: dict[int, Entry] = {}
        self._entry_ids: list[int] = []
        self._entry_indices: dict[int, int] = {}
        self._entry_paths: dict[Path, int] = {}
        self._fetch_pool: QThreadPool | None = None
        self._fetching: set[int] = set()
        self._generation = 0
        self._held: set[ItemThumb] = set()
        self._last_entries_time = 0.0
        self._loading_image: QPixmap | None = None
        self._pending_durations: set[Path] = set()
        self._previous_renders: dict[Path, QPixmap] = {}
        self._render_cutoff = 0.0
        self._renders: dict[Path, QPixmap | None] = {}
        self._scroll_area = QScrollArea()
        self._pagination = pagination
        self._scroll_to: int | None = None

        self.setLayout(ThumbGridLayout(self._scroll_area, self._create_thumb))
        self._setup_scroll_area()
        self._connect_callbacks()

    @override
    def layout(self) -> ThumbGridLayout[ItemThumb]:
        return super().layout()  # pyright: ignore[reportReturnType]

    @property
    def scroll_area(self) -> QScrollArea:
        """The scroll area holding the thumbnail grid."""
        return self._scroll_area

    def _setup_scroll_area(self) -> None:
        scroll_area = self._scroll_area
        scroll_area.setObjectName("entry_scroll_area")
        scroll_area.setStyleSheet("QScrollArea#entry_scroll_area { background: transparent; }")
        scroll_area.setFocusPolicy(Qt.FocusPolicy.WheelFocus)
        scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        scroll_area.setFrameShadow(QFrame.Shadow.Plain)
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        scroll_area.setWidget(self)

    @override
    def mousePressEvent(self, event: QMouseEvent) -> None:
        if (
            event.button() == Qt.MouseButton.LeftButton
            and event.modifiers()
            in (
                Qt.KeyboardModifier.NoModifier,
                Qt.KeyboardModifier.ShiftModifier,
                Qt.KeyboardModifier.ControlModifier,
            )
            and isinstance(self.childAt(event.position().toPoint()), ItemThumb | None)
        ):
            # Clear selected entries when clicking the background, unless Shift/Ctrl clicking
            if (
                event.modifiers() == Qt.KeyboardModifier.NoModifier
                and self._driver.selection.selected
            ):
                self._driver.selection.clear()
            self._does_box_toggle = event.modifiers() == Qt.KeyboardModifier.ControlModifier
            self._box_origin = event.position().toPoint()
            self._box_cursor = event.globalPosition().toPoint()
            return
        super().mousePressEvent(event)

    @override
    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        # Track the box selection if it's active
        if self._box_origin is None:
            return super().mouseMoveEvent(event)
        self._box_cursor = event.globalPosition().toPoint()
        self._update_box()
        viewport = self._scroll_area.viewport()
        # Mouse cursor is inside the viewport, cancel the scroll timer
        if 0 <= viewport.mapFromGlobal(self._box_cursor).y() < viewport.height():
            self._box_scroll_timer.stop()
        # Mouse cursor is above or below the viewport, start scrolling in that direction on a timer
        elif self._box_rect.isVisible() and not self._box_scroll_timer.isActive():
            self._box_scroll_timer.start()

    @override
    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        # End the box selection, if it was active
        if self._box_origin is None or event.button() != Qt.MouseButton.LeftButton:
            return super().mouseReleaseEvent(event)
        if self._box_rect.isVisible():
            selection = self._driver.selection
            kept = selection.selected
            if self._does_box_toggle:
                kept = [entry_id for entry_id in kept if entry_id not in self._box_entries]
            added = [
                entry_id for entry_id in self._box_entries if not selection.is_selected(entry_id)
            ]
            selection.select_items([*kept, *added])
        self._box_origin = None
        self._box_rect.hide()
        self._box_scroll_timer.stop()
        self._box_entries = {}
        self._update_selected()

    def _update_box(self) -> None:
        """Highlight entries in the selection box from the point clicked to the mouse cursor."""
        origin = unwrap(self._box_origin)
        end = self.mapFromGlobal(self._box_cursor)
        if not self._box_rect.isVisible():
            if (end - origin).manhattanLength() < QApplication.startDragDistance():
                return
            self._box_rect.raise_()
            self._box_rect.show()
        rect = QRect(origin, end).normalized()
        self._box_rect.setGeometry(rect)
        indices = self.layout().indices_in_rect(rect)
        self._box_entries = dict.fromkeys(self._entry_ids[index] for index in indices)
        self._update_selected()

    def _scroll_box(self) -> None:
        """Scroll towards the mouse cursor while it's box selecting past the top or bottom edge."""
        viewport = self._scroll_area.viewport()
        y = viewport.mapFromGlobal(self._box_cursor).y()
        scroll_bar = self._scroll_area.verticalScrollBar()
        scroll_bar.setValue(scroll_bar.value() + min(y, 0) + max(y - viewport.height(), 0))
        self._update_box()

    def _connect_callbacks(self) -> None:
        self._scroll_area.installEventFilter(self)
        self._scroll_area.verticalScrollBar().valueChanged.connect(lambda _: self.layout().update())
        self.layout().items_assigned.connect(self._on_items_assigned)
        self.layout().items_unassigned.connect(self._on_items_unassigned)
        self.layout().first_visible_changed.connect(
            lambda index: self.visible_changed.emit(self._entry_ids[index])
        )
        self._renderer.updated.connect(self._on_rendered)
        self._resize_render_timer.timeout.connect(self._request_renders)
        self._show_thumbs_timer.timeout.connect(self._show_held_entries)
        self._box_scroll_timer.timeout.connect(self._scroll_box)
        self._duration_timer.timeout.connect(self._queue_durations)
        self._entries_fetched.connect(self._on_entries_fetched)
        self._duration_loaded.connect(self._on_duration_loaded)
        self._driver.entry_state.entry_tags_changed.connect(self._on_tags_changed)
        self._driver.entry_state.tags_edited.connect(self._on_tags_edited)
        self._driver.selection.changed.connect(self._update_selected)
        self._driver.navigator.page_shown.connect(self._on_page_shown)

    def set_entries(self, entry_ids: list[int]) -> None:
        self._generation += 1
        self._resize_render_timer.stop()
        self._entry_ids = entry_ids
        self._entry_indices = {entry_id: index for index, entry_id in enumerate(entry_ids)}
        self._entries.clear()
        self._entry_paths.clear()
        self._fetching.clear()
        self._changed_while_fetching.clear()
        self._driver.entry_state.clear_badges()
        self._previous_renders.clear()
        self._reset_renders()
        if self._fetch_pool is not None:
            self._fetch_pool.clear()
        now = time.monotonic()
        if now - self._last_entries_time < self._SHOW_THUMBS_DELAY_MS / 1000:
            # Show entries immediately if the results are changing quickly.
            # Traversing pages or searching quickly feels much more responsive.
            self._show_thumbs_timer.stop()
        else:
            # Use the delay to wait and show ready thumbnails all at once.
            # Prevents a weird "popcorn"/"waterfall" effect and overall looks much nicer.
            self._show_thumbs_timer.start()
        self._last_entries_time = now
        self.layout().set_item_count(len(entry_ids))

        index = None if self._scroll_to is None else self._entry_indices.get(self._scroll_to)
        self._scroll_to = None
        self.layout().scroll_to_index(index or 0)

    def scroll_to(self, entry_id: int) -> None:
        """Scroll to this entry once the next entries are set."""
        self._scroll_to = entry_id

    def set_thumb_size(self, size: int) -> None:
        self._render_again()
        self._show_loading_images()
        self._resize_render_timer.start()
        first_visible = self.layout().first_visible_index()
        for thumb in self.layout().widgets():
            thumb.set_thumb_size(size)
        if first_visible is not None:
            self.layout().scroll_to_index(first_visible)
        self.layout().activate()

    def set_filenames_visible(self, visible: bool) -> None:
        for thumb in self.layout().widgets():
            thumb.set_filename_visibility(visible)
        self.layout().activate()

    def update_extension_visibility(self) -> None:
        for thumb in self.layout().widgets():
            thumb.update_extension_visibility()

    def update_duration_visibility(self) -> None:
        for thumb in self.layout().widgets():
            thumb.update_duration_visibility()
        self._queue_durations()

    @override
    def changeEvent(self, event: QEvent) -> None:
        if event.type() == QEvent.Type.ThemeChange:
            self._box_rect.setStyleSheet(box_selection_style())
            self._renderer.refresh_current_theme()
            self._render_again()
            self._request_renders()
        super().changeEvent(event)

    @override
    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if event.type() == QEvent.Type.KeyPress and isinstance(event, QKeyEvent):
            # NOTE: macOS marks arrow keys as keypad keys:
            # https://doc.qt.io/qt-6/qt.html#KeyboardModifier-enum
            modifiers = event.modifiers() & ~Qt.KeyboardModifier.KeypadModifier
            is_shift = modifiers == Qt.KeyboardModifier.ShiftModifier
            if (is_shift or modifiers == Qt.KeyboardModifier.NoModifier) and self._move_selection(
                Qt.Key(event.key()), extend=is_shift
            ):
                return True
        return super().eventFilter(watched, event)

    def _move_selection(self, key: Qt.Key, extend: bool) -> bool:
        """Move or extend the selection with an arrow key.

        Returns:
            bool: True if `key` is an arrow key.
        """
        if key not in (Qt.Key.Key_Left, Qt.Key.Key_Right, Qt.Key.Key_Up, Qt.Key.Key_Down):
            return False
        if not self._entry_ids:
            return True

        # Paginated results are treated as a single result set that's visually broken up, meaning:
        # - Arrow keys move to adjacent pages for navigation and selection
        # - Arrow keys will jump to the page with the navigated entry
        navigator = self._driver.navigator
        results = navigator.frame_content
        page_start = navigator.shown_page_index * navigator.page_size
        cursor = self._driver.selection.cursor
        if cursor in results:
            target = self._index_in_direction(results.index(cursor), key)
        else:
            target = page_start + (self.layout().first_visible_index() or 0)
        leaves_page = target // navigator.page_size != navigator.shown_page_index
        if leaves_page and navigator.is_searching:
            return True  # Stop pages from changing during a search
        target = self._driver.selection.move_selection(results, target, extend)
        self._show_result(target)
        return True

    def get_cached_entry(self, entry_id: int) -> Entry | None:
        """Return an entry without its tags or fields, or `None` if the grid hasn't fetched it."""
        return self._entries.get(entry_id)

    def jump_to_entry(self, entry_id: int) -> None:
        """Show an entry from the results, switching pages if needed."""
        navigator = self._driver.navigator
        if navigator.is_searching or entry_id not in navigator.frame_content:
            return
        self._show_result(navigator.frame_content.index(entry_id))

    def _show_result(self, index: int) -> None:
        navigator = self._driver.navigator
        page = index // navigator.page_size
        if page != navigator.shown_page_index:
            self.scroll_to(navigator.frame_content[index])
            navigator.go_to_page(page)
        else:
            bottom_padding = self._pagination.height() if self._pagination.isVisible() else 0
            page_start = navigator.shown_page_index * navigator.page_size
            self.layout().ensure_visible(index - page_start, bottom_padding)

    def _index_in_direction(self, index: int, key: Qt.Key) -> int:
        """The index of the next item from `index` in an arrow key's direction, across all pages."""
        per_row = self.layout().items_per_row()
        page_size = self._driver.navigator.page_size
        last = len(self._driver.navigator.frame_content) - 1
        page_start = index - index % page_size
        page_end = min(page_start + page_size - 1, last)
        column = (index - page_start) % per_row
        match key:
            case Qt.Key.Key_Left:
                return max(index - 1, 0)
            case Qt.Key.Key_Right:
                return min(index + 1, last)
            case Qt.Key.Key_Up:
                if index - per_row >= page_start:
                    return index - per_row
                if page_start == 0:
                    return index
                # The same (or closest) column in the PREVIOUS page's last row
                previous_start = page_start - page_size
                last_row_start = previous_start + (page_size - 1) // per_row * per_row
                return min(last_row_start + column, page_start - 1)
            case _:
                last_row_start = page_start + (page_end - page_start) // per_row * per_row
                # The same (or closest) column in THIS page's next row
                if index < last_row_start:
                    return min(index + per_row, page_end)
                if page_end == last:
                    return index
                # The same (or closest) column in the NEXT page's first row
                return min(page_end + 1 + column, page_end + page_size, last)

    def _update_selected(self) -> None:
        for _, thumb in self.layout().assigned_items():
            if thumb not in self._held:
                thumb.set_selected(self._shows_selected(thumb.item_id))

    def _shows_selected(self, entry_id: int) -> bool:
        """Whether an item shows as selected, including an unreleased selection box's changes.

        A selection box won't truly select items until released, but items are allowed to
        appear selected under the box before the selection is completed.

        NOTE: This mimics macOS Finder behavior, and prevents rapid Inspector updates.
        """
        selected = self._driver.selection.is_selected(entry_id)
        if entry_id not in self._box_entries:
            return selected
        return not selected if self._does_box_toggle else True

    def _create_thumb(self) -> ItemThumb:
        size = self._driver.main_window.thumb_size
        return ItemThumb(
            ItemType.ENTRY,
            self._driver.lib,
            self._driver,
            (size, size),
            show_filename_label=self._driver.lib.settings.show_filenames,
        )

    def _path(self, entry: Entry) -> Path:
        return unwrap(self._driver.lib.library_dir) / entry.path

    def _thumb_for(self, entry_id: int | None) -> ItemThumb | None:
        index = None if entry_id is None else self._entry_indices.get(entry_id)
        return None if index is None else self.layout().widget_at(index)

    def _on_page_shown(self, entry_id: int | None) -> None:
        if entry_id is not None:
            self.scroll_to(entry_id)

        navigator = self._driver.navigator
        start = navigator.shown_page_index * navigator.page_size
        end = min(start + navigator.page_size, len(navigator.frame_content))

        self.set_entries(navigator.frame_content[start:end])

        self._pagination.update_buttons(
            navigator.pages_count, navigator.browsing_history.current.page_index, emit=False
        )

    def _on_items_assigned(self, items: list[tuple[int, ItemThumb]]) -> None:
        missing: list[int] = []
        for index, thumb in items:
            entry_id = self._entry_ids[index]
            thumb.set_item_id(entry_id)
            if entry_id not in self._entries and entry_id not in self._fetching:
                missing.append(entry_id)
            if self._show_thumbs_timer.isActive() and thumb.rendered_path is not None:
                self._held.add(thumb)
            else:
                self._show_entry(thumb)

        if missing:
            self._fetch_entries(missing)
        self._trim_render_queue()
        self._request_renders()

    def _show_entry(self, thumb: ItemThumb) -> None:
        """Show a thumbnail's entry or placeholders while the entry is fetched."""
        self._held.discard(thumb)
        entry = self._entries.get(thumb.item_id)
        if entry is None:
            self._clear_thumb(thumb)
            self._show_loading_image(thumb)
        else:
            self._assign_entry(thumb, entry)
        thumb.set_selected(self._shows_selected(thumb.item_id))

    def _clear_thumb(self, thumb: ItemThumb) -> None:
        """Remove the entry details and image a thumbnail is showing."""
        thumb.set_selected(False)
        thumb.set_filename_text(Path())
        thumb.set_extension(Path())
        for tag_id in self._driver.entry_state.badge_tag_ids:
            thumb.assign_badge(tag_id, value=False)
        thumb.clear_image()

    def _show_held_entries(self) -> None:
        self._show_thumbs_timer.stop()
        for thumb in list(self._held):
            self._show_entry(thumb)

    def _held_renders_ready(self) -> bool:
        """Whether every held thumbnail on screen has its render."""
        for thumb in self._held:
            entry = self._entries.get(thumb.item_id)
            if thumb.visibleRegion().isEmpty():
                continue
            if entry is None or self._renders.get(self._path(entry)) is None:
                return False
        return True

    def _assign_entry(self, thumb: ItemThumb, entry: Entry) -> None:
        path = self._path(entry)
        thumb.set_item(entry)
        thumb.set_filename_text(path)
        thumb.set_extension(path)
        thumb.set_duration(self._durations.get(path))
        self._assign_badges(thumb, entry.id)

        image = self._renders.get(path) or self._previous_renders.get(path)
        if image is not None:
            thumb.set_image(image, path)
        elif thumb.rendered_path != path:
            self._show_loading_image(thumb)

    def _on_items_unassigned(self, thumbs: list[ItemThumb]) -> None:
        for thumb in thumbs:
            self._held.discard(thumb)
            thumb.clear_image()

    def _show_loading_image(self, thumb: ItemThumb) -> None:
        thumb.set_image(unwrap(self._loading_image), Path())

    def _assign_badges(self, thumb: ItemThumb, entry_id: int) -> None:
        for tag_id in self._driver.entry_state.badge_tag_ids:
            thumb.assign_badge(tag_id, self._driver.entry_state.has_badge(entry_id, tag_id))

    def _on_tags_changed(self, entry_ids: set[int]) -> None:
        self._changed_while_fetching.update(self._fetching.intersection(entry_ids))
        for _, thumb in self.layout().assigned_items():
            if (
                thumb.item_id in entry_ids
                and thumb.item_id in self._entries
                and thumb not in self._held
            ):
                self._assign_badges(thumb, thumb.item_id)

    def _on_tags_edited(self, tag_ids: set[int]) -> None:
        badge_tag_ids = tag_ids.intersection(self._driver.entry_state.badge_tag_ids)
        for _, thumb in self.layout().assigned_items():
            for tag_id in badge_tag_ids:
                thumb.update_badge_tag(tag_id)

    def _fetch_entries(self, entry_ids: list[int]) -> None:
        """Read entries and their badge tags on a worker thread."""
        self._fetching.update(entry_ids)
        lib = self._driver.lib
        generation = self._generation
        badge_tag_ids = self._driver.entry_state.badge_tag_ids

        def fetch() -> None:
            try:
                entries = lib.get_entries(entry_ids)
                tag_entries = lib.get_tag_entries(badge_tag_ids, entry_ids)
            except Exception as e:
                logger.error("[ThumbGrid] Error fetching entries", error=e)
                return
            self._entries_fetched.emit(generation, entries, tag_entries)

        if self._fetch_pool is None:
            self._fetch_pool = QThreadPool(self)
            self._fetch_pool.setMaxThreadCount(1)
        self._fetch_pool.start(fetch)

    def _on_entries_fetched(
        self, generation: int, entries: list[Entry], tag_entries: dict[int, set[int]]
    ) -> None:
        if generation != self._generation:
            return

        entry_ids = [entry.id for entry in entries]
        self._fetching.difference_update(entry_ids)
        fresh = [e for e in entry_ids if e not in self._changed_while_fetching]
        self._changed_while_fetching.difference_update(entry_ids)
        self._driver.entry_state.cache_badges(fresh, tag_entries)
        for entry in entries:
            self._entries[entry.id] = entry
            self._entry_paths[self._path(entry)] = entry.id
            if (thumb := self._thumb_for(entry.id)) is not None and thumb not in self._held:
                self._assign_entry(thumb, entry)
        self._request_renders()

    def _render_again(self) -> None:
        """Clear the renders so they're rendered again, showing the old ones until then."""
        self._previous_renders.update(
            (path, image) for path, image in self._renders.items() if image is not None
        )
        self._reset_renders()

    def _reset_renders(self) -> None:
        self._render_cutoff = time.time()
        self._renders.clear()
        size = self._driver.main_window.thumb_size
        self._loading_image = self._renderer.loading_image((size, size), self.devicePixelRatio())
        self._driver.thumb_job_queue.queue.clear()
        self._pending_durations.clear()

    def _show_loading_images(self) -> None:
        """Show the loading image on assigned thumbnails that don't have their render yet."""
        for _, thumb in self.layout().assigned_items():
            entry = self._entries.get(thumb.item_id)
            if entry is None or thumb.rendered_path != self._path(entry):
                self._show_loading_image(thumb)

    def _request_renders(self) -> None:
        """Queue renders for thumbnails, starting at the first visible one."""
        if self._resize_render_timer.isActive():
            return

        size = self._driver.main_window.thumb_size
        ratio = self._driver.main_window.devicePixelRatio()
        timestamp = time.time()
        for entry in self._assigned_entries():
            path = self._path(entry)
            if path in self._renders:
                continue
            self._renders[path] = None
            self._driver.thumb_job_queue.put(
                (
                    self._renderer.render,
                    (
                        self._driver.cache_manager,
                        timestamp,
                        path,
                        (size, size),
                        ratio,
                        False,
                        True,
                        entry.date_modified,
                    ),
                )
            )
        self._duration_timer.start()

    def _assigned_entries(self) -> list[Entry]:
        """Entries of the assigned thumbnails, starting at the first visible one."""
        first_visible = self.layout().first_visible_index() or 0
        assigned = sorted(self.layout().assigned_items(), key=lambda item: item[0] < first_visible)
        return [entry for _, thumb in assigned if (entry := self._entries.get(thumb.item_id))]

    def _trim_render_queue(self) -> None:
        """Trim queued renders once they get too backed up."""
        queue = self._driver.thumb_job_queue.queue
        if len(queue) <= 2 * len(self.layout().assigned_items()):
            return

        queue.clear()
        self._pending_durations.clear()
        self._renders = {path: image for path, image in self._renders.items() if image is not None}

    def _on_rendered(
        self,
        timestamp: float,
        image: QPixmap,
        file_path: Path,
        _border_color: QColor | None,
        _is_loading: bool,
    ) -> None:
        if timestamp < self._render_cutoff:
            return

        self._renders[file_path] = image
        self._previous_renders.pop(file_path, None)
        thumb = self._thumb_for(self._entry_paths.get(file_path))
        if thumb in self._held:
            if self._held_renders_ready():
                self._show_held_entries()
        elif thumb is not None:
            thumb.set_image(image, file_path)

    def _queue_durations(self) -> None:
        if self._driver.lib.settings.show_durations == ShowLabelOption.NEVER:
            return
        for entry in self._assigned_entries():
            path = self._path(entry)
            if (
                not can_have_duration(path)
                or path in self._durations
                or path in self._pending_durations
            ):
                continue
            self._pending_durations.add(path)
            self._driver.thumb_job_queue.put((self._load_duration, (path,)))

    def _load_duration(self, filepath: Path) -> None:
        self._duration_loaded.emit(filepath, get_duration(filepath))

    def _on_duration_loaded(self, filepath: Path, duration: float | None) -> None:
        self._pending_durations.discard(filepath)
        self._durations[filepath] = duration
        thumb = self._thumb_for(self._entry_paths.get(filepath))
        if thumb is not None and thumb not in self._held:
            thumb.set_duration(duration)

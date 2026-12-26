# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only

import typing
from datetime import datetime as dt
from enum import IntEnum
from functools import partial
from pathlib import Path
from typing import cast, override

import structlog
from PySide6 import QtCore
from PySide6.QtCore import QSize, Signal
from PySide6.QtGui import QHideEvent, QResizeEvent, QShortcut
from PySide6.QtWidgets import QSplitter, QWidget

from tagstudio.core.library.alchemy.fields import (
    BaseField,
    BaseFieldTemplate,
    DatetimeField,
    DatetimeFieldTemplate,
    TextField,
    TextFieldTemplate,
)
from tagstudio.core.library.alchemy.models import Entry
from tagstudio.core.utils.types import unwrap
from tagstudio.i18n.translations import Translations, field_type_name
from tagstudio.qt.app_state import AppState
from tagstudio.qt.controllers.edit_text import EditText
from tagstudio.qt.controllers.file_attributes import FileAttributeData
from tagstudio.qt.controllers.modal import Modal
from tagstudio.qt.controllers.size_animation import SizeAnimation
from tagstudio.qt.controllers.tiles.entry_tile_list import EntryTileList
from tagstudio.qt.mixed.datetime_picker import DatetimePicker
from tagstudio.qt.views.inspector_view import InspectorView
from tagstudio.qt.views.styles.tagstudio_style import set_at_limit

if typing.TYPE_CHECKING:
    from tagstudio.qt.qt_driver import QtDriver

logger = structlog.get_logger(__name__)

_STARTING_WIDTH = 276


def _file_details(entry: Entry) -> tuple[object, ...]:
    """The details that the preview and file info show for a file entry."""
    return (
        entry.path,
        entry.file_size,
        entry.date_added,
        entry.date_created,
        entry.date_modified,
    )


class _ItemMode(IntEnum):
    TAG = 1
    FIELD = 2


class Inspector(QWidget):
    can_add_tags_changed = Signal(bool)

    def __init__(self, driver: QtDriver) -> None:
        super().__init__()
        self._driver = driver
        self._lib = self._driver.lib
        self._app_settings = self._driver.app_settings
        self._are_multiple_selected = False
        self._are_tags_fields_shown = True

        self._current_entry: Entry | None = None
        self._current_stats: FileAttributeData | None = None
        self._preview_height_limit: int | None = None  # Max dragged preview area height
        self._preview_outdated = False  # Preview can become outdated if the Inspector is collapsed

        self._open_tag_search_action = QShortcut(
            QtCore.QKeyCombination(
                QtCore.Qt.KeyboardModifier(QtCore.Qt.KeyboardModifier.ControlModifier),
                QtCore.Qt.Key.Key_T,
            ),
            self,
        )
        self._open_field_search_action = QShortcut(
            QtCore.QKeyCombination(
                QtCore.Qt.KeyboardModifier(QtCore.Qt.KeyboardModifier.ControlModifier),
                QtCore.Qt.Key.Key_L,
            ),
            self,
        )

        self.setLayout(InspectorView(driver=driver))
        self._preview_animation = SizeAnimation(self.layout().preview_section)
        self._file_info_animation = SizeAnimation(self.layout().file_attrs)
        self._tags_fields_animation = SizeAnimation(self.layout().containers)
        self._add_buttons_animation = SizeAnimation(self.layout().add_buttons_container)
        self.setStyleSheet("QScrollArea { background: transparent; }")
        self._set_item_mode(None)
        self._connect_callbacks()

    def _connect_callbacks(self) -> None:
        # Tag Search
        self.layout().add_tag_button.clicked.connect(lambda: self._set_item_mode(_ItemMode.TAG))
        self._open_tag_search_action.activated.connect(self._open_tag_search_callback)
        self.layout().tag_suggest_box.item_chosen.connect(
            self.layout().containers.add_tags_to_selected
        )
        self.layout().tag_suggest_box.done.connect(partial(self._tag_added_callback))
        self.layout().tag_suggest_box.search_for_tag.connect(self._driver.search_for_tag_callback)
        self.layout().tag_suggest_box.copy_tag_requested.connect(self._driver.copy_tag_callback)
        self.layout().tag_suggest_box.delete_tag_requested.connect(self._driver.delete_tag_callback)
        self.layout().containers.tag_counts_changed.connect(self._update_tag_suggest_box)

        # Field Search
        self.layout().add_field_button.clicked.connect(lambda: self._set_item_mode(_ItemMode.FIELD))
        self._open_field_search_action.activated.connect(self._open_field_search_callback)
        self.layout().field_suggest_box.item_chosen.connect(self._add_field_to_selected)
        self.layout().field_suggest_box.done.connect(partial(self._field_added_callback))

        # Previews
        self.layout().preview_thumb.stats_updated.connect(self._thumb_stats_updated_callback)
        self.layout().preview_thumb.aspect_ratio_changed.connect(self._fit_preview_height)
        self.layout().preview_splitter.splitterMoved.connect(self._on_preview_splitter_moved)

        self._driver.entry_state.entry_tags_changed.connect(self.layout().containers.update_tags)
        self._driver.entry_state.tags_edited.connect(self._on_tags_edited)
        self._driver.selection.changed.connect(self.update_from_selection)

    def _update_tag_suggest_box(self) -> None:
        containers = self.layout().containers
        partial_tag_counts = containers.partial_tag_counts
        tag_suggest_box = self.layout().tag_suggest_box

        tag_suggest_box.added = set(containers.tag_counts).difference(partial_tag_counts)
        tag_suggest_box.partial_tag_counts = partial_tag_counts
        tag_suggest_box.entry_count = containers.entry_count

    def _on_tags_edited(self, tag_ids: set[int]) -> None:  # pyright: ignore[reportUnusedParameter]
        self.layout().containers.update_tags(set(self._driver.selection.selected), redraw=True)

    def _set_item_mode(self, mode: _ItemMode | None):
        def hide_and_disable_buttons():
            self.layout().add_tag_button.setHidden(True)
            self.layout().add_tag_button.setEnabled(False)
            self.layout().add_field_button.setHidden(True)
            self.layout().add_field_button.setEnabled(False)

        def restore_buttons():
            has_selection = bool(self._driver.selection.selected)
            self.layout().add_tag_button.setHidden(False)
            self.layout().add_tag_button.setEnabled(has_selection)
            self.layout().add_field_button.setHidden(False)
            self.layout().add_field_button.setEnabled(has_selection)

        if mode == _ItemMode.TAG:
            self.layout().field_suggest_box.hide_and_reset()
            self.layout().tag_suggest_box.setHidden(False)
            hide_and_disable_buttons()
        elif mode == _ItemMode.FIELD:
            self.layout().tag_suggest_box.hide_and_reset()
            self.layout().field_suggest_box.setHidden(False)
            hide_and_disable_buttons()
        else:
            self.layout().tag_suggest_box.hide_and_reset()
            self.layout().field_suggest_box.hide_and_reset()
            restore_buttons()

    def _open_tag_search_callback(self) -> None:
        self.layout().add_tag_button.setFocus()
        self.layout().add_tag_button.click()

    def _open_field_search_callback(self) -> None:
        self.layout().add_field_button.setFocus()
        self.layout().add_field_button.click()

    def _tag_added_callback(self, query: str):
        if not query or not self._app_settings.keep_suggest_boxes_open:
            self._set_item_mode(None)
            self.layout().add_tag_button.setFocus()
        else:
            self.layout().tag_suggest_box.layout().search_field.setFocus()

    def _field_added_callback(self, query: str):
        if not query or not self._app_settings.keep_suggest_boxes_open:
            self._set_item_mode(None)
            self.layout().add_field_button.setFocus()
        else:
            self.layout().field_suggest_box.layout().search_field.setFocus()

    def _thumb_stats_updated_callback(self, filepath: Path, stats: FileAttributeData) -> None:
        if filepath != self.layout().preview_thumb.current_file:
            return

        if self._current_stats is None:
            self._current_stats = FileAttributeData()

        if stats.width is not None:
            self._current_stats.width = stats.width
        if stats.height is not None:
            self._current_stats.height = stats.height
        if stats.duration is not None:
            self._current_stats.duration = stats.duration

        self.layout().file_attrs.update_stats(filepath, self._current_stats, self._current_entry)
        self._lay_out_info_now()

    def _add_field_to_selected(self, template: BaseFieldTemplate) -> None:
        self.layout().containers.add_field_to_selected(template)
        # TODO: Allow editing of fields across multiple entries at once.
        selected = self._driver.selection.selected
        if len(selected) == 1:
            if self._driver.app_settings.edit_field_on_add:
                entry = self._lib.get_entry(selected[0], with_fields=True)
                if entry is not None:
                    entry_field = None
                    if isinstance(template, TextFieldTemplate):
                        entry_field = entry.text_fields[-1]
                    elif isinstance(template, DatetimeFieldTemplate):
                        entry_field = entry.datetime_fields[-1]
                    if entry_field is not None:
                        self._edit_field(entry.id, entry_field)

            self.layout().containers.refresh()

    def _edit_field(self, entry_id: int, field: BaseField) -> None:
        # TODO: A lot of this code is similar to or straight up shared with EntryTileList.
        # It's possible to reuse it later, after a TileList refactor.
        field_type = field_type_name(field.class_name)

        if type(field) is TextField:
            edit_modal = Modal(
                EditText(field.name, field.value, field.is_multiline),
                window_title=f"{Translations['field.edit']} ({field_type})",
                is_savable=True,
                inline_title=False,
            )
            edit_modal.saved_data.connect(
                partial(self.layout().containers.update_text_field_callback, field, entry_id)
            )
            edit_modal.show()
        elif type(field) is DatetimeField:
            edit_modal = Modal(
                DatetimePicker(self._driver, field.name, field.value or dt.now()),
                window_title=f"{Translations['field.edit']} ({field_type})",
                is_savable=True,
                inline_title=False,
            )
            edit_modal.saved_data.connect(
                partial(self.layout().containers.update_datetime_field_callback, field, entry_id)
            )
            edit_modal.show()

    def update_from_selection(self, update_preview: bool = True) -> None:
        """Update the panel widgets with the selected entries' newest data from the Library.

        Args:
            update_preview (bool): Should the file preview be updated?
            (Only works with one or more items selected)
        """
        selected = self._driver.selection.selected
        self._are_multiple_selected = len(selected) > 1
        self._set_item_mode(None)
        try:
            # No Items Selected
            if len(selected) == 0:
                self._hide_entry_file()
                self.layout().containers.hide_containers()

            # One Item Selected
            elif len(selected) == 1:
                grid_entry = self._driver.main_window.thumb_grid.get_cached_entry(selected[0])
                self.layout().containers.update_from_entries(
                    selected, on_loaded=partial(self._on_entry_loaded, grid_entry, update_preview)
                )
                if grid_entry is not None:
                    self._show_entry_file(grid_entry, update_preview)

            # Multiple Selected Items
            elif len(selected) > 1:
                self._hide_entry_file()
                self.layout().file_attrs.update_multi_selection(len(selected))
                self.layout().containers.update_from_entries(selected)

        except Exception as e:
            logger.error("[Inspector] Error updating selection", error=e)
        self._lay_out_info_now()
        self._fit_preview_height()
        if update_preview and self.width() == 0:
            self._preview_outdated = True
        elif update_preview:
            view = self.layout()
            if self._are_multiple_selected:
                view.preview_layout.setCurrentWidget(view.preview_cluster)
                view.preview_cluster.show_entries(selected)
            else:
                view.preview_layout.setCurrentWidget(view.preview_thumb)
                view.preview_cluster.show_entries([])
        self._emit_can_add_tags()

    def _on_entry_loaded(self, grid_entry: Entry | None, update_preview: bool) -> None:
        entry = self.layout().containers.cached_entry
        if entry is None:
            self._hide_entry_file()
        elif grid_entry is None or _file_details(entry) != _file_details(grid_entry):
            self._show_entry_file(entry, update_preview)
        self._lay_out_info_now()
        self._fit_preview_height()

    def _show_entry_file(self, entry: Entry, update_preview: bool) -> None:
        """Show the preview and details of the entry's file."""
        self._current_entry = entry
        filepath: Path = unwrap(self._lib.library_dir) / entry.path
        # NOTE: Enables integration with Hookmark (see #448)
        self.window().setWindowFilePath(str(filepath))
        if filepath != self.layout().preview_thumb.current_file:
            self._current_stats = None

        if update_preview and self.width() == 0:
            self.layout().preview_thumb.hide_preview()
            self._preview_outdated = True
        elif update_preview:
            self.layout().preview_thumb.display_file(
                filepath, entry.id, date_modified=entry.date_modified
            )
            if self._current_stats is None:
                self._current_stats = FileAttributeData()
            self.layout().file_attrs.update_stats(
                filepath, self._current_stats, entry, reserve_stat_space=True
            )
        self.layout().file_attrs.update_dates(entry)

    def _hide_entry_file(self) -> None:
        """Hide the preview and details of the selected entry's file."""
        self.layout().preview_thumb.hide_preview()
        self._current_entry = None
        self._current_stats = None
        self.layout().file_attrs.update_stats()
        self.layout().file_attrs.update_dates()
        self.window().setWindowFilePath("")

    def _emit_can_add_tags(self) -> None:
        self.can_add_tags_changed.emit(
            self._are_tags_fields_shown and bool(self._driver.selection.selected)
        )

    def _lay_out_info_now(self) -> None:
        """Lay out the file's details now."""
        file_attrs = self.layout().file_attrs
        # Lay out children first so no frame paints between their queued layout passes
        for widget in [*reversed(file_attrs.findChildren(QWidget)), file_attrs]:
            if (layout := QWidget.layout(widget)) is not None:
                layout.activate()
        unwrap(QWidget.layout(unwrap(file_attrs.parentWidget()))).activate()

    def stop_media_playback(self) -> None:
        """Stop any media playback in the inspector."""
        self.layout().preview_thumb.media_player.stop()

    @property
    def containers(self) -> EntryTileList:
        return self.layout().containers

    def _content_height(self) -> int | None:
        """How tall the current preview is when it fills the preview area's width."""
        thumb = self.layout().preview_thumb
        width = self.layout().preview_splitter.width()
        if width == 0:
            return None
        if self._are_multiple_selected:
            return width  # Square for preview clusters
        if thumb.current_file is None:
            return None
        return round(width / thumb.aspect_ratio)

    def _fit_preview_height(self) -> None:
        """Resize the preview area to its content, up to the dragged height or else a square."""
        if self.width() == 0 or self.layout().preview_section.isHidden():
            return
        splitter = self.layout().preview_splitter
        preview_height, info_height = splitter.sizes()
        height = self._preview_height()
        content_height = self._content_height()
        if height != preview_height:
            splitter.setSizes([height, preview_height + info_height - height])

        lowest, highest = cast(tuple[int, int], splitter.getRange(1))
        position = splitter.handle(1).y()
        is_at_content_height = content_height is not None and height >= content_height
        set_at_limit(splitter, position <= lowest or position >= highest or is_at_content_height)

    def _preview_height(self) -> int:
        """The preview area's height for its content."""
        height = self._preview_height_limit
        if height is None:
            height = self.layout().preview_splitter.width()
        if (content_height := self._content_height()) is not None:
            height = min(height, content_height)
        return height

    def _on_preview_splitter_moved(self) -> None:
        preview_height = self.layout().preview_splitter.sizes()[0]
        content_height = self._content_height()
        if content_height is None or preview_height < content_height:
            self._preview_height_limit = preview_height
        else:
            self._preview_height_limit = max(self._preview_height_limit or 0, content_height)
        self._fit_preview_height()

    def restore_state(self, app_state: AppState) -> None:
        """Set the preview area's height and collapsed file info state from the app state."""
        self._preview_height_limit = app_state.preview_height
        self.layout().file_attrs.set_expanded(app_state.file_info_expanded)

    def record_state(self, app_state: AppState) -> None:
        """Record the preview area's height and collapsed file info state in the app state."""
        app_state.preview_height = self._preview_height_limit
        app_state.file_info_expanded = self.layout().file_attrs.is_expanded

    def set_preview_shown(self, shown: bool) -> None:
        self._preview_animation.set_shown(shown, self._preview_height())

    def set_file_info_shown(self, shown: bool) -> None:
        self._file_info_animation.set_shown(shown)

    def set_tags_fields_shown(self, shown: bool) -> None:
        self._are_tags_fields_shown = shown
        if not shown:
            self._set_item_mode(None)
        self._tags_fields_animation.set_shown(shown)
        self._add_buttons_animation.set_shown(shown)
        self._open_tag_search_action.setEnabled(shown)
        self._open_field_search_action.setEnabled(shown)
        self._emit_can_add_tags()

    @property
    def preview_widget(self) -> QWidget | None:
        if self._are_multiple_selected:
            return self.layout().preview_cluster
        return self.layout().preview_thumb.preview_widget

    @property
    def preview_splitter(self) -> QSplitter:
        return self.layout().preview_splitter

    @override
    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._fit_preview_height()
        if self._preview_outdated and self.width() > 0:
            self._preview_outdated = False
            self.update_from_selection()

    @override
    def hideEvent(self, event: QHideEvent) -> None:
        if not event.spontaneous():
            self._set_item_mode(None)
        super().hideEvent(event)

    @override
    def layout(self) -> InspectorView:
        layout = super().layout()
        assert isinstance(layout, InspectorView)
        return layout

    @override
    def sizeHint(self) -> QSize:
        return QSize(_STARTING_WIDTH, super().sizeHint().height())

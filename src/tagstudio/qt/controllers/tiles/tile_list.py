# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


import typing
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime as dt
from functools import partial
from typing import override

import structlog
from PySide6.QtCore import QCoreApplication, QEvent, QPoint, Qt, QThreadPool, Signal
from PySide6.QtGui import QResizeEvent
from PySide6.QtWidgets import QMenu, QMessageBox, QVBoxLayout, QWidget

from tagstudio.core.library.alchemy.fields import (
    BaseField,
    BaseFieldTemplate,
    DatetimeField,
    TextField,
)
from tagstudio.core.library.alchemy.library import Library
from tagstudio.core.library.alchemy.models import Entry
from tagstudio.core.library.tag_cache import CachedTag
from tagstudio.i18n.translations import Translations, field_type_name, tag_and_field_counts
from tagstudio.qt.controllers.edit_text import EditText
from tagstudio.qt.controllers.inset_frame import InsetFrame
from tagstudio.qt.controllers.modal import Modal
from tagstudio.qt.controllers.tiles.tag_data import TagData
from tagstudio.qt.controllers.tiles.text_data import TextData
from tagstudio.qt.controllers.tiles.tile import Tile
from tagstudio.qt.helpers.scroll_overflow import overflows_with_scroll_bar
from tagstudio.qt.mixed.datetime_picker import DatetimePicker
from tagstudio.qt.views.styles.stylesheets import HALF_PAD, TagShape
from tagstudio.qt.views.tiles.tile_list_view import TileListView

if typing.TYPE_CHECKING:
    from tagstudio.qt.qt_driver import QtDriver

logger = structlog.get_logger(__name__)


@dataclass
class _FieldGroup:
    """Concrete field rows that share a name, type, and occurrence across the selection."""

    fields: list[BaseField]

    @property
    def representative(self) -> BaseField:
        return self.fields[0]


class TileList(InsetFrame):
    """A styled list of Tile widgets."""

    _entries_loaded = Signal(int, object)  # (Preview Session ID, list or None)

    def __init__(self, library: Library, driver: QtDriver) -> None:
        super().__init__()

        self.lib = library
        self.driver: QtDriver = driver

        self._loading_entry_ids: list[int] = []
        self._loaded_entries: list[tuple[Entry, set[int], list[BaseField]]] = []
        self._loaded_entry_ids: list[int] = []
        self._on_loaded: list[Callable[[], None]] = []
        self._preview_session_id = 0  # Used to invalidate stale selection data
        self._shared_field_groups: list[_FieldGroup] = []
        self._shown_contents: tuple[object, ...] | None = None
        self._shown_tag_ids: list[int] = []
        self._tiles: list[Tile] = []
        self._partial_tiles: list[Tile] = []
        self.cached_entries: list[Entry] = []

        self._load_pool = QThreadPool(self)
        self._load_pool.setMaxThreadCount(1)
        self._entries_loaded.connect(self._on_entries_loaded)

        self.setLayout(TileListView())
        scroll_bar = self.layout().scroll_area.verticalScrollBar()
        scroll_bar.rangeChanged.connect(self._toggle_scroll_bar)
        view = self.layout()
        view.copy_action.triggered.connect(self._copy_background_selection)
        view.paste_action.triggered.connect(self.driver.paste_fields_action_callback)
        view.scroll_container.customContextMenuRequested.connect(self._show_background_menu)

    @override
    def layout(self) -> TileListView:
        return super().layout()  # pyright: ignore[reportReturnType]

    @override
    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        # NOTE: The scroll area's resize can leave a stale scroll bar showing
        self._toggle_scroll_bar()

    def _toggle_scroll_bar(self) -> None:
        """Show the scroll bar only while the tiles overflow."""
        view = self.layout()
        margins = view.scroll_layout.contentsMargins()
        # The tiles' right margin is 0 while the scroll bar is shown
        is_overflowing = overflows_with_scroll_bar(
            view.scroll_area, view.scroll_area.width() + margins.right()
        )
        margins.setRight(0 if is_overflowing else HALF_PAD)
        view.scroll_layout.setContentsMargins(margins)
        # NOTE: The as-needed policy waits a frame which can screw with rendering, so show/hide now
        view.scroll_area.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOn
            if is_overflowing
            else Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        view.scroll_layout.activate()

    def _show_background_menu(self, pos: QPoint) -> None:
        """Show the context menu for the background (actions for all items)."""
        view = self.layout()
        selected = self.driver.selection.selected
        tag_count, field_count = 0, 0
        if selected and list(selected) == self._loaded_entry_ids:
            tag_count = len(self._shown_tag_ids)
            field_count = len(self._shared_field_groups)
        has_copy = bool(tag_count or field_count)
        view.copy_action.setEnabled(has_copy)
        view.copy_action.setText(
            Translations.format(
                "edit.copy_items", items=tag_and_field_counts(tag_count, field_count)
            )
            if has_copy
            else Translations["edit.copy_tags_and_fields"]
        )

        copy_buffer = self.driver.copy_buffer
        paste_tag_count, paste_field_count = len(copy_buffer["tags"]), len(copy_buffer["fields"])
        has_paste = bool(paste_tag_count or paste_field_count)
        view.paste_action.setEnabled(self.driver.can_paste())
        view.paste_action.setText(
            Translations.format(
                "edit.paste_items", items=tag_and_field_counts(paste_tag_count, paste_field_count)
            )
            if has_paste
            else Translations["edit.paste_tags_and_fields"]
        )

        background = view.scroll_container
        QMenu.exec(
            [view.copy_action, view.paste_action], background.mapToGlobal(pos), None, background
        )

    def _copy_background_selection(self) -> None:
        """Copy shared tags and fields, or the whole entry when only one is selected."""
        selected = self.driver.selection.selected
        if len(selected) == 1:
            self.driver.copy_fields_action_callback()
            return
        if list(selected) != self._loaded_entry_ids:
            return
        self.driver.set_copy_buffer(
            list(self._shown_tag_ids),
            [group.representative for group in self._shared_field_groups],
        )

    @property
    def top_entry_id(self) -> int:
        """Get the topmost entry ID in the (cached) selected entries."""
        return self.cached_entries[0].id

    def update_from_entry(self, entry_id: int, on_loaded: Callable[[], None] | None = None) -> None:
        """Update tags and fields from a single Entry source."""
        self.update_from_entries([entry_id], on_loaded=on_loaded)

    def update_from_entries(
        self, entry_ids: Sequence[int], on_loaded: Callable[[], None] | None = None
    ) -> None:
        """Update tags and fields from one or more entries."""
        entry_ids = list(entry_ids)
        logger.warning("[TileList] Updating Selection", entry_ids=entry_ids)
        if entry_ids != self._loading_entry_ids:
            self._on_loaded.clear()
        self._loading_entry_ids = entry_ids
        if on_loaded is not None:
            self._on_loaded.append(on_loaded)
        self._preview_session_id += 1
        preview_session_id = self._preview_session_id

        def load() -> None:
            if preview_session_id != self._preview_session_id:
                return
            try:
                loaded = self.lib.get_entries_fields_and_tag_ids(entry_ids)
            except Exception as e:
                logger.error("[TileList] Could not load entries", entry_ids=entry_ids, error=e)
                loaded = None
            self._entries_loaded.emit(preview_session_id, loaded)

        self._load_pool.clear()
        self._load_pool.start(load)

    def _on_entries_loaded(
        self,
        preview_session_id: int,
        loaded: list[tuple[Entry, set[int], list[BaseField]]] | None,
    ) -> None:
        if preview_session_id != self._preview_session_id:
            return
        on_loaded = self._on_loaded
        self._on_loaded = []
        if not loaded:
            self.cached_entries = []
            self._loaded_entries = []
            self._loaded_entry_ids = []
            self._hide_tiles()
        else:
            self._loaded_entries = loaded
            self.cached_entries = [entry for entry, _, _ in loaded]
            self._loaded_entry_ids = [entry.id for entry, _, _ in loaded]
            self.driver.entry_state.cache_entry_tags(
                {entry.id: set(tag_ids) for entry, tag_ids, _ in loaded}
            )
            self._render()
        for callback in on_loaded:
            callback()

    def show_current_tags(self, entry_ids: int | Sequence[int], redraw: bool = False) -> None:
        """Show the current tags from EntryState for the loaded selection."""
        ids = [entry_ids] if isinstance(entry_ids, int) else list(entry_ids)
        if ids == self._loaded_entry_ids:
            self._render(redraw=redraw)

    def _reload_shown_entries(self) -> None:
        if self._loaded_entry_ids:
            self.update_from_entries(self._loaded_entry_ids)

    def _render(self, redraw: bool = False) -> None:
        """Partition the loaded selection into shared and partial tags and fields."""
        if not self._loaded_entries:
            self._hide_tiles()
            return

        tag_sets = [
            self.driver.entry_state.entry_tag_ids(entry.id) for entry, _, _ in self._loaded_entries
        ]
        if len(tag_sets) == 1:
            shared_ids = set(tag_sets[0])
            partial_ids: set[int] = set()
        else:
            shared_ids = set.intersection(*tag_sets)
            partial_ids = set.union(*tag_sets) - shared_ids

        field_lists = [fields for _, _, fields in self._loaded_entries]
        if len(field_lists) == 1:
            shared_groups = [_FieldGroup([field]) for field in field_lists[0]]
            partial_groups: list[_FieldGroup] = []
        else:
            shared_groups, partial_groups = self._partition_fields(field_lists)

        shared_tags = self._cached_tags(shared_ids)
        partial_tags = self._cached_tags(partial_ids)
        contents = (
            tuple(self._loaded_entry_ids),
            tuple(shared_tags),
            tuple(partial_tags),
            tuple(self._field_snapshot(group) for group in shared_groups),
            tuple(self._field_snapshot(group) for group in partial_groups),
        )
        if not redraw and contents == self._shown_contents:
            return
        self._shown_contents = contents
        self._shown_tag_ids = [tag.id for tag in shared_tags]
        self._shared_field_groups = shared_groups
        self._show_sections(shared_tags, partial_tags, shared_groups, partial_groups)

    def _field_snapshot(self, group: _FieldGroup) -> tuple[object, ...]:
        field = group.representative
        multiline = field.is_multiline if isinstance(field, TextField) else None
        return (
            field.class_name,
            field.name,
            field.value,
            multiline,
            tuple(row.id for row in group.fields),
        )

    def _cached_tags(self, tag_ids: set[int]) -> list[CachedTag]:
        tags: list[CachedTag] = []
        for tag_id in sorted(tag_ids):
            tag = self.lib.get_cached_tag(tag_id)
            if tag is not None:
                tags.append(tag)
        return tags

    def _partition_fields(
        self, field_lists: list[list[BaseField]]
    ) -> tuple[list[_FieldGroup], list[_FieldGroup]]:
        """Group fields by type, name, and occurrence.

        A group is shared only when every selected entry has that occurrence and the values match.
        """
        grouped: dict[tuple[str, str, int], list[BaseField]] = {}
        key_order: list[tuple[str, str, int]] = []
        for fields in field_lists:
            counts: dict[tuple[str, str], int] = {}
            for field in fields:
                base = (field.class_name, field.name)
                occurrence = counts.get(base, 0)
                counts[base] = occurrence + 1
                key = (*base, occurrence)
                if key not in grouped:
                    key_order.append(key)
                    grouped[key] = []
                grouped[key].append(field)

        shared: list[_FieldGroup] = []
        partial: list[_FieldGroup] = []
        entry_count = len(field_lists)
        for key in key_order:
            rows = grouped[key]
            first = rows[0]
            if len(rows) == entry_count and all(row == first for row in rows):
                shared.append(_FieldGroup(rows))
            else:
                partial.append(_FieldGroup(rows))
        return shared, partial

    def _show_sections(
        self,
        shared_tags: list[CachedTag],
        partial_tags: list[CachedTag],
        shared_groups: list[_FieldGroup],
        partial_groups: list[_FieldGroup],
    ) -> None:
        view = self.layout()
        shared_index = self._write_tag_sections(
            self._tiles, view.shared_layout, 0, shared_tags, is_partial=False
        )
        for group in shared_groups:
            self._write_field_tile(
                self._tiles, view.shared_layout, shared_index, group, is_mixed=False
            )
            shared_index += 1
        self._hide_unused(self._tiles, shared_index)

        partial_index = self._write_tag_sections(
            self._partial_tiles, view.partial_layout, 0, partial_tags, is_partial=True
        )
        for group in partial_groups:
            self._write_field_tile(
                self._partial_tiles, view.partial_layout, partial_index, group, is_mixed=True
            )
            partial_index += 1
        self._hide_unused(self._partial_tiles, partial_index)
        view.partial_header.setHidden(partial_index == 0)
        self._lay_out_now()

    def _write_tag_sections(
        self,
        tiles: list[Tile],
        layout: QVBoxLayout,
        start_index: int,
        tags: list[CachedTag],
        is_partial: bool,
    ) -> int:
        index = start_index
        for category_tag, category_tags in self._sorted_categories(tags):
            self._write_tag_tile(tiles, layout, index, category_tags, category_tag, is_partial)
            index += 1
        return index

    def _sorted_categories(
        self, tags: list[CachedTag]
    ) -> list[tuple[CachedTag | None, set[CachedTag]]]:
        return sorted(
            self.get_tag_categories(tags).items(),
            key=lambda item: (
                item[0] is None,
                item[0].name.casefold() if item[0] is not None else "",
            ),
        )

    def _lay_out_now(self) -> None:
        """Lay out the tiles and scroll area now."""
        view = self.layout()
        # Lay out children first so no frame paints between their queued layout passes
        for widget in reversed(view.scroll_container.findChildren(QWidget)):
            if (layout := QWidget.layout(widget)) is not None:
                layout.activate()
        QCoreApplication.sendEvent(view.scroll_area, QEvent(QEvent.Type.LayoutRequest))
        view.scroll_layout.activate()

    def hide_containers(self) -> None:
        """Hide all field and tag containers."""
        self._preview_session_id += 1
        self._on_loaded.clear()
        self._loading_entry_ids = []
        self._loaded_entries = []
        self._loaded_entry_ids = []
        self.cached_entries = []
        self._hide_tiles()

    def _hide_tiles(self) -> None:
        self._shown_tag_ids = []
        self._shown_contents = None
        self._shared_field_groups = []
        for container in (*self._tiles, *self._partial_tiles):
            container.setHidden(True)
        self.layout().partial_header.setHidden(True)

    def _hide_unused(self, tiles: list[Tile], visible_count: int) -> None:
        for index, container in enumerate(tiles):
            if index >= visible_count:
                container.setHidden(True)

    def get_tag_categories(self, tags: list[CachedTag]) -> dict[CachedTag | None, set[CachedTag]]:
        """Get a dictionary of category tags mapped to their respective tags.

        Example:
        Tag: ["Johnny Bravo", Parent Tags: "Cartoon Network (TV)", "Character"] maps to:
        "Cartoon Network" -> Johnny Bravo,
        "Character" -> "Johnny Bravo",
        "TV" -> Johnny Bravo"
        """
        loop_cutoff = 1024  # Used for stopping the while loop

        tag_categories: dict[CachedTag | None, set[CachedTag]] = {None: set()}

        for tag in tags:
            has_category_parent = False
            parent_ids = tag.parent_ids

            loop_counter = 0
            while len(parent_ids) > 0:
                # NOTE: This is for preventing infinite loops in the event a tag is parented
                # to itself cyclically.
                loop_counter += 1
                if loop_counter >= loop_cutoff:
                    break

                grandparent_ids: set[int] = set()
                for parent_id in parent_ids:
                    parent_tag = self.lib.get_cached_tag(parent_id)
                    if parent_tag is None:
                        continue
                    if parent_tag.is_category and parent_tag.id not in tag.exclusion_ids:
                        tag_categories.setdefault(parent_tag, set()).add(tag)
                        has_category_parent = True
                    grandparent_ids.update(parent_tag.parent_ids)
                parent_ids = tuple(grandparent_ids)

            if tag.is_category and tag.id not in tag.exclusion_ids:
                tag_categories.setdefault(tag, set()).add(tag)
            elif not has_category_parent:
                tag_categories[None].add(tag)

        return dict((c, d) for c, d in tag_categories.items() if len(d) > 0)

    def remove_field_prompt(self, name: str) -> str:
        return Translations.format("field.confirm_remove", name=name)

    def add_field_to_selected(
        self, field_templates: BaseFieldTemplate | list[BaseFieldTemplate]
    ) -> list[BaseField]:
        """Add list of fields to one or more selected items.

        Uses the current driver selection, NOT the field containers cache.
        """
        if isinstance(field_templates, BaseFieldTemplate):
            field_templates = [field_templates]

        assert isinstance(field_templates, list)

        logger.info(
            "[TileList][add_field_to_selected]",
            selected=self.driver.selection.selected,
            fields=[
                (field_template.class_name, field_template.id) for field_template in field_templates
            ],
        )

        selected = self.driver.selection.selected
        created: list[BaseField] = []
        for field_template in field_templates:
            logger.info(
                "[TileList][add_field_to_selected] Adding field",
                name=field_template.name,
                type=field_template.class_name,
            )
            created.extend(self.lib.add_field_to_entries(selected, field_template.to_field()))
        return created

    def add_tags_to_selected(self, tag_ids: int | list[int]) -> None:
        """Add list of tags to one or more selected items.

        Uses the current driver selection, NOT the field containers cache.
        """
        if isinstance(tag_ids, int):
            tag_ids = [tag_ids]
        logger.info(
            "[TileList][add_tags_to_selected]",
            selected=self.driver.selection.selected,
            tag_ids=tag_ids,
        )
        self.driver.add_tags_to_selected_callback(tag_ids)

    def edit_fields(self, fields: Sequence[BaseField]) -> None:
        """Open one editor that writes the same value to every field row in `fields`."""
        rows = list(fields)
        if not rows:
            return
        text_rows = [row for row in rows if isinstance(row, TextField)]
        datetime_rows = [row for row in rows if isinstance(row, DatetimeField)]
        if len(text_rows) == len(rows):
            field = text_rows[0]
            field_type = field_type_name(field.class_name)
            edit_modal = Modal(
                EditText(field.name, field.value, field.is_multiline),
                window_title=f"{Translations['field.edit']} ({field_type})",
                is_savable=True,
                inline_title=False,
            )
            edit_modal.saved_data.connect(partial(self.update_text_field_callback, text_rows))
            edit_modal.show()
        elif len(datetime_rows) == len(rows):
            field = datetime_rows[0]
            field_type = field_type_name(field.class_name)
            edit_modal = Modal(
                DatetimePicker(self.driver, field.name, field.value or dt.now()),
                window_title=f"{Translations['field.edit']} ({field_type})",
                is_savable=True,
                inline_title=False,
            )
            on_saved = partial(self.update_datetime_field_callback, datetime_rows)
            edit_modal.saved_data.connect(on_saved)
            edit_modal.show()

    def update_text_field_callback(
        self, fields: TextField | Sequence[TextField], content: dict[str, str | bool]
    ) -> None:
        """Callback called when a text field has updated data."""
        self._update_text_field(
            fields, str(content["name"]), str(content["value"]), bool(content["is_multiline"])
        )
        self._reload_shown_entries()

    def update_datetime_field_callback(
        self, fields: DatetimeField | Sequence[DatetimeField], content: dict[str, str]
    ) -> None:
        """Callback called when a datetime field has updated data."""
        self.update_datetime_field(fields, str(content["name"]), str(content["value"]))
        self._reload_shown_entries()

    def remove_field_callback(self, fields: BaseField | Sequence[BaseField]) -> None:
        """Callback called when a field needs to be removed from the selection."""
        self._remove_field(fields)
        self._reload_shown_entries()

    def _tile_at(self, tiles: list[Tile], layout: QVBoxLayout, index: int) -> Tile:
        if len(tiles) < (index + 1):
            container = Tile()
            tiles.append(container)
            layout.addWidget(container)
        return tiles[index]

    def _write_field_tile(
        self,
        tiles: list[Tile],
        layout: QVBoxLayout,
        index: int,
        group: _FieldGroup,
        is_mixed: bool = False,
    ) -> None:
        """Update/Create data for a field Tile."""
        field = group.representative
        rows = group.fields

        def write_text_tile(container: Tile, text_field: TextField, title: str, is_mixed: bool):
            container.set_title(text_field.name)
            if not is_mixed:
                assert isinstance(text_field.value, str | type(None))
                text = (text_field.value or "").replace("\r", "\n")
            else:
                text = f"<i>{Translations['field.mixed_data']}</i>"

            container.set_inner_widget(TextData(title, text))
            if is_mixed:
                container.set_copy_callback()
                container.set_edit_callback()
                container.set_remove_callback()
                return

            text_rows = [row for row in rows if isinstance(row, TextField)]
            edit_modal = Modal(
                EditText(text_field.name, text_field.value, text_field.is_multiline),
                window_title=f"{Translations['field.edit']} ({field_type})",
                is_savable=True,
                inline_title=False,
            )
            edit_modal.saved_data.connect(partial(self.update_text_field_callback, text_rows))
            container.set_copy_callback(
                lambda: self.driver.set_copy_buffer([], [text_rows[0]]),
                Translations["field.copy"],
            )
            container.set_edit_callback(edit_modal.show)
            container.set_remove_callback(
                lambda: self.remove_message_box(
                    prompt=self.remove_field_prompt(title),
                    callback=partial(self.remove_field_callback, text_rows),
                )
            )

        def write_datetime_container(
            container: Tile, datetime_field: DatetimeField, title: str, is_mixed: bool
        ):
            container.set_title(datetime_field.name)
            if not is_mixed:
                try:
                    assert datetime_field.value is not None
                    text = self.driver.app_settings.format_datetime(
                        DatetimePicker.string2dt(datetime_field.value)
                    )
                except ValueError, AssertionError:
                    text = str(datetime_field.value)
            else:
                text = f"<i>{Translations['field.mixed_data']}</i>"

            container.set_inner_widget(TextData(title, text))
            if is_mixed:
                container.set_copy_callback()
                container.set_edit_callback()
                container.set_remove_callback()
                return

            datetime_rows = [row for row in rows if isinstance(row, DatetimeField)]
            edit_modal = Modal(
                DatetimePicker(self.driver, datetime_field.name, datetime_field.value or dt.now()),
                window_title=f"{Translations['field.edit']} ({field_type})",
                is_savable=True,
                inline_title=False,
            )
            edit_modal.saved_data.connect(
                partial(self.update_datetime_field_callback, datetime_rows)
            )
            container.set_copy_callback(
                lambda: self.driver.set_copy_buffer([], [datetime_rows[0]]),
                Translations["field.copy"],
            )
            container.set_edit_callback(edit_modal.show)
            container.set_remove_callback(
                lambda: self.remove_message_box(
                    prompt=self.remove_field_prompt(datetime_field.name),
                    callback=partial(self.remove_field_callback, datetime_rows),
                )
            )

        def write_unknown_container(container: Tile, title: str):
            container.set_title(field.name)
            container.set_inner_widget(TextData(title, field.name))
            container.set_copy_callback()
            container.set_edit_callback()
            if is_mixed:
                container.set_remove_callback()
                return
            container.set_remove_callback(
                lambda: self.remove_message_box(
                    prompt=self.remove_field_prompt(field.name),
                    callback=partial(self.remove_field_callback, rows),
                )
            )

        logger.info(
            "[TileList][write_container]",
            index=index,
            name=field.name,
            type=field.class_name,
            is_mixed=is_mixed,
        )

        container = self._tile_at(tiles, layout, index)
        container.set_content_inset(HALF_PAD)
        field_type = field_type_name(field.class_name)
        title = f"{field.name} ({field_type})"
        if type(field) is TextField:
            write_text_tile(container, field, title, is_mixed)
        elif type(field) is DatetimeField:
            write_datetime_container(container, field, title, is_mixed)
        else:
            write_unknown_container(container, title)
        container.setHidden(False)

    def _write_tag_tile(
        self,
        tiles: list[Tile],
        layout: QVBoxLayout,
        index: int,
        tags: set[CachedTag],
        category_tag: CachedTag | None = None,
        is_partial: bool = False,
    ) -> None:
        """Update/Create tag data for a tag Tile."""
        logger.info("[TileList][write_tag_tile]", index=index, is_partial=is_partial)
        container = self._tile_at(tiles, layout, index)
        container.set_title(Translations["entries.tags"] if not category_tag else category_tag.name)
        container.set_content_inset(TagShape.content_inset(HALF_PAD))

        inner_widget = container.get_inner_widget()
        if not isinstance(inner_widget, TagData):
            inner_widget = TagData(Translations["entries.tags"], self.driver)
            container.set_inner_widget(inner_widget)
            inner_widget.on_update.connect(self._reload_shown_entries)
        inner_widget.set_entries(list(self._loaded_entry_ids))
        inner_widget.set_tags(tags, category_tag, is_partial=is_partial)
        tag_ids = [tag.id for tag in tags]
        container.set_copy_callback(
            lambda: self.driver.set_copy_buffer(tag_ids, []),
            Translations.format("edit.copy_items", items=tag_and_field_counts(len(tag_ids), 0)),
        )
        container.set_edit_callback()
        container.set_remove_callback()
        container.setHidden(False)

    def _remove_field(self, fields: BaseField | Sequence[BaseField]) -> None:
        """Remove one field, or every row in a shared field group."""
        rows = [fields] if isinstance(fields, BaseField) else list(fields)
        logger.info(
            "[TileList] Removing Field",
            field_ids=[row.id for row in rows],
            selected=self._loaded_entry_ids,
        )
        if rows:
            self.lib.remove_entry_field(rows, [row.entry_id for row in rows])

    def _update_text_field(
        self,
        fields: TextField | Sequence[TextField],
        name: str,
        value: str,
        is_multiline: bool,
    ) -> None:
        """Update a text field across selected entries."""
        rows = [fields] if isinstance(fields, TextField) else list(fields)
        assert rows, "No fields to update"
        self.lib.update_text_field([row.entry_id for row in rows], rows, name, value, is_multiline)

    def update_datetime_field(
        self, fields: DatetimeField | Sequence[DatetimeField], name: str, value: str
    ) -> None:
        """Update a datetime field across selected entries."""
        rows = [fields] if isinstance(fields, DatetimeField) else list(fields)
        assert rows, "No fields to update"
        self.lib.update_datetime_field(
            [row.entry_id for row in rows], rows, name, dt.fromisoformat(value)
        )

    def remove_message_box(self, prompt: str, callback: Callable[..., None]) -> None:
        message_box = QMessageBox()
        message_box.setText(prompt)
        message_box.setWindowTitle(Translations["field.remove"])
        message_box.setIcon(QMessageBox.Icon.Warning)
        cancel_button = message_box.addButton(
            Translations["generic.cancel_alt"], QMessageBox.ButtonRole.RejectRole
        )
        remove_button = message_box.addButton(
            Translations["generic.remove_alt"], QMessageBox.ButtonRole.AcceptRole
        )
        message_box.setEscapeButton(cancel_button)
        message_box.setDefaultButton(cancel_button)
        message_box.exec()
        if message_box.clickedButton() == remove_button:
            callback()

    @property
    def tags(self) -> list[int]:
        """Tag IDs shared by every loaded entry. For one entry, that is all of its tags."""
        return list(self._shown_tag_ids)

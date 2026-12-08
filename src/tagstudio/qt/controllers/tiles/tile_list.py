# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


import typing
from collections.abc import Callable
from datetime import datetime as dt
from functools import partial
from typing import override

import structlog
from PySide6.QtCore import QCoreApplication, QEvent, QPoint, Qt, QThreadPool, Signal
from PySide6.QtGui import QResizeEvent
from PySide6.QtWidgets import QMenu, QMessageBox, QWidget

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


class TileList(InsetFrame):
    """A styled list of Tile widgets."""

    _entry_loaded = Signal(int, object)  # (Preview Session ID, Entry or None)

    def __init__(self, library: Library, driver: QtDriver) -> None:
        super().__init__()

        self.lib = library
        self.driver: QtDriver = driver

        self._loading_entry_id: int | None = None
        self._on_loaded: list[Callable[[], None]] = []
        self._preview_session_id = 0  # Used to invalidate stale selection data
        self._shown_contents: tuple[object, ...] | None = None
        self._shown_tag_ids: list[int] = []
        self._tiles: list[Tile] = []
        self.cached_entries: list[Entry] = []

        self._load_pool = QThreadPool(self)
        self._load_pool.setMaxThreadCount(1)
        self._entry_loaded.connect(self._on_entry_loaded)

        # TODO: Reimplement mixed entry editing

        self.setLayout(TileListView())
        scroll_bar = self.layout().scroll_area.verticalScrollBar()
        scroll_bar.rangeChanged.connect(self._toggle_scroll_bar)
        view = self.layout()
        view.copy_action.triggered.connect(self.driver.copy_fields_action_callback)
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
        entry = self.cached_entries[0] if self.cached_entries else None
        tag_count, field_count = 0, 0
        if len(selected) == 1 and entry is not None and entry.id == selected[0]:
            tag_count, field_count = len(self._shown_tag_ids), len(entry.fields)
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

    @property
    def top_entry_id(self) -> int:
        """Get the topmost entry ID in the (cached) selected entries."""
        return self.cached_entries[0].id

    def update_from_entry(self, entry_id: int, on_loaded: Callable[[], None] | None = None) -> None:
        """Update tags and fields from a single Entry source."""
        logger.warning("[TileList] Updating Selection", entry_id=entry_id)
        if entry_id != self._loading_entry_id:
            self._on_loaded.clear()
        self._loading_entry_id = entry_id
        if on_loaded is not None:
            self._on_loaded.append(on_loaded)
        self._preview_session_id += 1
        preview_session_id = self._preview_session_id

        def load() -> None:
            if preview_session_id != self._preview_session_id:
                return
            try:
                entry = self.lib.get_entry_full(entry_id)
            except Exception as e:
                logger.error("[TileList] Could not load entry", entry_id=entry_id, error=e)
                entry = None
            self._entry_loaded.emit(preview_session_id, entry)

        self._load_pool.clear()
        self._load_pool.start(load)

    def _on_entry_loaded(self, preview_session_id: int, entry: Entry | None) -> None:
        if preview_session_id != self._preview_session_id:
            return
        on_loaded = self._on_loaded
        self._on_loaded = []
        if entry is None:
            self.cached_entries = []
            self.hide_containers()
        else:
            self.cached_entries = [entry]
            self.driver.entry_state.cache_entry_tags({entry.id: {tag.id for tag in entry.tags}})
            self._show_entry(entry)
        for callback in on_loaded:
            callback()

    def show_current_tags(self, entry_id: int, redraw: bool = False) -> None:
        """Show the entry's current tags from EntryState."""
        if self.cached_entries and self.cached_entries[0].id == entry_id:
            self._show_entry(self.cached_entries[0], redraw=redraw)

    def _show_entry(self, entry: Entry, redraw: bool = False) -> None:
        """Show the entry's tags and fields."""
        tags: list[CachedTag] = []
        for tag_id in sorted(self.driver.entry_state.entry_tag_ids(entry.id)):
            tag = self.lib.get_cached_tag(tag_id)
            if tag is not None:
                tags.append(tag)

        contents = (entry.id, *tags, *((field.id, field) for field in entry.fields))
        if not redraw and contents == self._shown_contents:
            return
        self._shown_contents = contents
        self._shown_tag_ids = [tag.id for tag in tags]
        self.update_granular(self.get_tag_categories(tags), entry.fields)

    def update_granular(
        self,
        entry_tag_categories: dict[CachedTag | None, set[CachedTag]],
        entry_fields: list[BaseField],
    ) -> None:
        """Individually update elements of the Inspector."""
        container_len: int = len(entry_fields)
        container_index = 0
        # Write tag container(s)
        for category_tag, tags in sorted(
            entry_tag_categories.items(),
            key=lambda item: (
                item[0] is None,
                item[0].name.casefold() if item[0] is not None else "",
            ),
        ):
            self.write_tag_tile(
                container_index, tags=tags, category_tag=category_tag, is_mixed=False
            )
            container_index += 1
            container_len += 1

        # Write field container(s)
        for index, field in enumerate(entry_fields, start=container_index):
            self.write_field_tile(index, field, is_mixed=False)

        # Hide leftover container(s)
        if len(self._tiles) > container_len:
            for i, c in enumerate(self._tiles):
                if i > (container_len - 1):
                    c.setHidden(True)

        self._lay_out_now()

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
        self._shown_tag_ids = []
        self._shown_contents = None
        for c in self._tiles:
            c.setHidden(True)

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
    ) -> None:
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

        for entry_id in self.driver.selection.selected:
            for field_template in field_templates:
                logger.info(
                    "[TileList][add_field_to_selected] Adding field",
                    name=field_template.name,
                    type=field_template.class_name,
                )
                self.lib.add_field_to_entries(entry_id, field_template.to_field())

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

    def update_text_field_callback(
        self, field: TextField, entry_id: int, content: dict[str, str | bool]
    ) -> None:
        """Callback called when a text field has updated data."""
        self._update_text_field(
            field, str(content["name"]), str(content["value"]), bool(content["is_multiline"])
        )
        self.update_from_entry(entry_id)

    def update_datetime_field_callback(
        self, field: DatetimeField, entry_id: int, content: dict[str, str]
    ) -> None:
        """Callback called when a datetime field has updated data."""
        self.update_datetime_field(field, str(content["name"]), str(content["value"]))
        self.update_from_entry(entry_id)

    def remove_field_callback(self, field: BaseField, entry_id: int) -> None:
        """Callback called when a field needs to be removed from an entry."""
        self._remove_field(field)
        self.update_from_entry(entry_id)

    def write_field_tile(self, index: int, field: BaseField, is_mixed: bool = False) -> None:
        """Update/Create data for a field Tile.

        Args:
            index(int): The container index.
            field(BaseField): The field to write in this container.
            is_mixed(bool): Relevant when multiple items are selected.
                If True, field is not present in all selected items.
        """

        def write_text_tile(container: Tile, field: TextField, title: str, is_mixed: bool):
            container.set_title(field.name)

            # Normalize line endings in any text content.
            if not is_mixed:
                assert isinstance(field.value, str | type(None))
                text = (field.value or "").replace("\r", "\n")
            else:
                text = f"<i>{Translations['field.mixed_data']}</i>"

            inner_widget = TextData(title, text)
            container.set_inner_widget(inner_widget)

            if not is_mixed:
                edit_modal = Modal(
                    EditText(field.name, field.value, field.is_multiline),
                    window_title=f"{Translations['field.edit']} ({field_type})",
                    is_savable=True,
                    inline_title=False,
                )
                edit_modal.saved_data.connect(
                    partial(self.update_text_field_callback, field, self.top_entry_id)
                )

                container.set_copy_callback(
                    lambda: self.driver.set_copy_buffer([], [field]), Translations["field.copy"]
                )
                container.set_edit_callback(edit_modal.show)
                container.set_remove_callback(
                    lambda: self.remove_message_box(
                        prompt=self.remove_field_prompt(title),
                        callback=partial(self.remove_field_callback, field, self.top_entry_id),
                    )
                )

        def write_datetime_container(
            container: Tile, field: DatetimeField, title: str, is_mixed: bool
        ):
            container.set_title(field.name)

            if not is_mixed:
                try:
                    assert field.value is not None
                    text = self.driver.app_settings.format_datetime(
                        DatetimePicker.string2dt(field.value)
                    )
                except ValueError, AssertionError:
                    text = str(field.value)
            else:
                text = f"<i>{Translations['field.mixed_data']}</i>"

            inner_widget = TextData(title, text)
            container.set_inner_widget(inner_widget)

            if not is_mixed:
                edit_modal = Modal(
                    DatetimePicker(self.driver, field.name, field.value or dt.now()),
                    window_title=f"{Translations['field.edit']} ({field_type})",
                    is_savable=True,
                    inline_title=False,
                )
                edit_modal.saved_data.connect(
                    partial(self.update_datetime_field_callback, field, self.top_entry_id)
                )

                container.set_copy_callback(
                    lambda: self.driver.set_copy_buffer([], [field]), Translations["field.copy"]
                )
                container.set_edit_callback(edit_modal.show)
                container.set_remove_callback(
                    lambda: self.remove_message_box(
                        prompt=self.remove_field_prompt(field.name),
                        callback=partial(self.remove_field_callback, field, self.top_entry_id),
                    )
                )

        def write_unknown_container():
            container.set_title(field.name)
            inner_widget = TextData(title, field.name)
            container.set_inner_widget(inner_widget)
            container.set_copy_callback()
            container.set_remove_callback(
                lambda: self.remove_message_box(
                    prompt=self.remove_field_prompt(field.name),
                    callback=partial(self.remove_field_callback, field, self.top_entry_id),
                )
            )

        logger.info(
            "[TileList][write_container]",
            index=index,
            name=field.name,
            type=field.class_name,
        )

        # Create new containers if necessary
        if len(self._tiles) < (index + 1):
            container = Tile()
            self._tiles.append(container)
            self.layout().scroll_layout.addWidget(container)
        else:
            container = self._tiles[index]

        container.set_content_inset(HALF_PAD)

        # Set field title
        field_type = field_type_name(field.class_name)
        title = f"{field.name} ({field_type})"

        # Write containers
        if type(field) is TextField:
            write_text_tile(container, field, title, is_mixed)
        elif type(field) is DatetimeField:
            write_datetime_container(container, field, title, is_mixed)
        else:
            write_unknown_container()

        container.setHidden(False)

    def write_tag_tile(
        self,
        index: int,
        tags: set[CachedTag],
        category_tag: CachedTag | None = None,
        is_mixed: bool = False,
    ) -> None:
        """Update/Create tag data for a tag Tile.

        Args:
            index(int): The container index.
            tags(set[CachedTag]): The list of tags for this container.
            category_tag(CachedTag|None): The category tag this container represents.
            is_mixed(bool): Relevant when multiple items are selected.
                If True, field is not present in all selected items.
        """
        logger.info("[TileList][write_tag_tile]", index=index)
        if len(self._tiles) < (index + 1):
            container = Tile()
            self._tiles.append(container)
            self.layout().scroll_layout.addWidget(container)
        else:
            container = self._tiles[index]

        container.set_title(Translations["entries.tags"] if not category_tag else category_tag.name)
        container.set_content_inset(TagShape.content_inset(HALF_PAD))

        if not is_mixed:
            inner_widget = container.get_inner_widget()

            if not isinstance(inner_widget, TagData):
                inner_widget = TagData(Translations["entries.tags"], self.driver)
                container.set_inner_widget(inner_widget)
                inner_widget.on_update.connect(
                    lambda: self.update_from_entry(self.cached_entries[0].id)
                )
            inner_widget.set_entries([e.id for e in self.cached_entries])
            inner_widget.set_tags(tags, category_tag)
            tag_ids = [tag.id for tag in tags]
            container.set_copy_callback(
                lambda: self.driver.set_copy_buffer(tag_ids, []),
                Translations.format("edit.copy_items", items=tag_and_field_counts(len(tag_ids), 0)),
            )
        else:
            text = f"<i>{Translations['field.mixed_data']}</i>"
            inner_widget = TextData("Mixed Tags", text)  # NOTE: Unlocalized but unused
            container.set_inner_widget(inner_widget)
            container.set_copy_callback()

        container.set_edit_callback()
        container.set_remove_callback()
        container.setHidden(False)

    def _remove_field(self, field: BaseField) -> None:
        """Remove a field from all selected Entries."""
        logger.info(
            "[TileList] Removing Field",
            field=field,
            selected=[x.path for x in self.cached_entries],
        )
        entry_ids = [e.id for e in self.cached_entries]
        self.lib.remove_entry_field(field, entry_ids)

    def _update_text_field(
        self, field: TextField, name: str, value: str, is_multiline: bool
    ) -> None:
        """Update a text field across selected entries."""
        entry_ids = [e.id for e in self.cached_entries]
        assert entry_ids, "No entries selected"

        self.lib.update_text_field(entry_ids, field, name, value, is_multiline)

    def update_datetime_field(self, field: DatetimeField, name: str, value: str) -> None:
        """Update a datetime field across selected entries."""
        entry_ids = [e.id for e in self.cached_entries]
        assert entry_ids, "No entries selected"

        self.lib.update_datetime_field(entry_ids, field, name, dt.fromisoformat(value))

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
        return list(self._shown_tag_ids)

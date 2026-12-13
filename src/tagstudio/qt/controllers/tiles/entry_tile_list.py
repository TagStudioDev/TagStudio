# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


import typing
from collections.abc import Callable
from datetime import datetime as dt
from functools import partial
from typing import override

import structlog
from PySide6.QtCore import QEvent, QObject, QThreadPool, Signal
from PySide6.QtGui import QAction, QIcon
from PySide6.QtWidgets import QMessageBox

from tagstudio.core.library.alchemy.enums import BrowsingState
from tagstudio.core.library.alchemy.fields import (
    BaseField,
    BaseFieldTemplate,
    DatetimeField,
    TextField,
)
from tagstudio.core.library.alchemy.library import Library
from tagstudio.core.library.alchemy.models import Entry
from tagstudio.core.library.tag_cache import CachedTag
from tagstudio.core.utils.types import unwrap
from tagstudio.i18n.translations import Translations, field_type_name, tag_and_field_counts
from tagstudio.qt.app_settings import TagClickActionOption
from tagstudio.qt.controllers.edit_tag_panel import EditTagPanel
from tagstudio.qt.controllers.edit_text import EditText
from tagstudio.qt.controllers.modal import Modal
from tagstudio.qt.controllers.tiles.text_data import TextData
from tagstudio.qt.controllers.tiles.tile import Tile
from tagstudio.qt.controllers.tiles.tile_list import TagGroup, TileList
from tagstudio.qt.mixed.datetime_picker import DatetimePicker
from tagstudio.qt.views.styles.stylesheets import HALF_PAD

if typing.TYPE_CHECKING:
    from tagstudio.qt.qt_driver import QtDriver

logger = structlog.get_logger(__name__)


class EntryTileList(TileList):
    """Tiles for the selected entries' tags and fields."""

    _entry_loaded = Signal(int, object)  # (Preview Session ID, Entry or None)

    def __init__(self, library: Library, driver: QtDriver) -> None:
        super().__init__(
            library,
            driver.tag_lists_state,
            tag_remove_label=Translations["tag.remove_from_entry"],
            has_tag_exclude=True,
        )

        self.driver: QtDriver = driver

        self._loading_entry_id: int | None = None
        self._on_loaded: list[Callable[[], None]] = []
        self._preview_session_id = 0  # Used to invalidate stale selection data
        self._shown_contents: tuple[object, ...] | None = None
        self._shown_tag_ids: list[int] = []
        self.cached_entries: list[Entry] = []

        self._load_pool = QThreadPool(self)
        self._load_pool.setMaxThreadCount(1)
        self._entry_loaded.connect(self._on_entry_loaded)

        # TODO: Reimplement mixed entry editing

        view = self.layout()
        view.copy_action.triggered.connect(self.driver.copy_fields_action_callback)
        self._paste_action = QAction(self)
        self._paste_action.setIcon(QIcon.fromTheme(QIcon.ThemeIcon.EditPaste))
        self._paste_action.setIconVisibleInMenu(True)
        self._paste_action.triggered.connect(self.driver.paste_fields_action_callback)
        self.add_background_actions([self._paste_action])
        view.scroll_container.installEventFilter(self)

        self.tag_chosen.connect(self._on_tag_click)
        self.edit_tag_requested.connect(self._on_edit_tag)
        self.copy_tag_requested.connect(self.driver.copy_tag_callback)
        self.copy_tags_requested.connect(lambda tag_ids: self.driver.set_copy_buffer(tag_ids, []))
        self.delete_tag_requested.connect(self.driver.delete_tag_callback)
        self.search_for_tag.connect(self.driver.search_for_tag_callback)
        self.remove_tag_requested.connect(self._on_remove_tag)
        self.exclude_tag_requested.connect(self.driver.exclude_tag_callback)

    @override
    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if event.type() == QEvent.Type.ContextMenu:
            self._update_background_actions()
        return super().eventFilter(watched, event)

    def _update_background_actions(self) -> None:
        """Update the background's context menu actions."""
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
                "edit.copy_all_items", items=tag_and_field_counts(tag_count, field_count)
            )
            if has_copy
            else Translations["edit.copy_tags_and_fields"]
        )

        copy_buffer = self.driver.copy_buffer
        paste_tag_count, paste_field_count = len(copy_buffer["tags"]), len(copy_buffer["fields"])
        has_paste = bool(paste_tag_count or paste_field_count)
        self._paste_action.setEnabled(self.driver.can_paste())
        self._paste_action.setText(
            Translations.format(
                "edit.paste_items", items=tag_and_field_counts(paste_tag_count, paste_field_count)
            )
            if has_paste
            else Translations["edit.paste_tags_and_fields"]
        )

        self._set_pin_all_tag_ids(self._shown_tag_ids if tag_count else [])

    @property
    def top_entry_id(self) -> int:
        """Get the topmost entry ID in the (cached) selected entries."""
        return self.cached_entries[0].id

    def update_from_entry(self, entry_id: int, on_loaded: Callable[[], None] | None = None) -> None:
        """Update tags and fields from a single Entry source."""
        logger.warning("[EntryTileList] Updating Selection", entry_id=entry_id)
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
                logger.error("[EntryTileList] Could not load entry", entry_id=entry_id, error=e)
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
        entry_tag_categories: list[TagGroup],
        entry_fields: list[BaseField],
    ) -> None:
        """Individually update elements of the Inspector."""
        container_len: int = len(entry_fields)
        container_index = 0
        # Write tag container(s)
        for tag_group in entry_tag_categories:
            self.write_tag_tile(container_index, tag_group, is_mixed=False)
            container_index += 1
            container_len += 1

        # Write field container(s)
        for index, field in enumerate(entry_fields, start=container_index):
            self.write_field_tile(index, field, is_mixed=False)

        # Hide leftover container(s)
        self._hide_tiles_from(container_len)

        self._lay_out_now()
        self._update_key_navigation()

    def hide_containers(self) -> None:
        """Hide all field and tag containers."""
        self._preview_session_id += 1
        self._on_loaded.clear()
        self._shown_tag_ids = []
        self._shown_contents = None
        self._hide_tiles_from(0)
        self._update_key_navigation()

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
            "[EntryTileList][add_field_to_selected]",
            selected=self.driver.selection.selected,
            fields=[
                (field_template.class_name, field_template.id) for field_template in field_templates
            ],
        )

        for entry_id in self.driver.selection.selected:
            for field_template in field_templates:
                logger.info(
                    "[EntryTileList][add_field_to_selected] Adding field",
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
            "[EntryTileList][add_tags_to_selected]",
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

        def write_text_tile(container: Tile, field: TextField, is_mixed: bool):
            container.set_title(field.name)

            # Normalize line endings in any text content.
            if not is_mixed:
                assert isinstance(field.value, str | type(None))
                text = (field.value or "").replace("\r", "\n")
            else:
                text = f"<i>{Translations['field.mixed_data']}</i>"

            inner_widget = TextData(text)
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
                        prompt=self.remove_field_prompt(field.name),
                        callback=partial(self.remove_field_callback, field, self.top_entry_id),
                    )
                )

        def write_datetime_container(container: Tile, field: DatetimeField, is_mixed: bool):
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

            inner_widget = TextData(text)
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
            inner_widget = TextData(field.name)
            container.set_inner_widget(inner_widget)
            container.set_remove_callback(
                lambda: self.remove_message_box(
                    prompt=self.remove_field_prompt(field.name),
                    callback=partial(self.remove_field_callback, field, self.top_entry_id),
                )
            )

        logger.info(
            "[EntryTileList][write_field_tile]",
            index=index,
            name=field.name,
            type=field.class_name,
        )

        container = self._tile(index)
        container.set_copy_callback()
        container.set_edit_callback()
        container.set_remove_callback()
        container.set_pin_callback()

        container.set_content_inset(HALF_PAD)

        field_type = field_type_name(field.class_name)

        # Write containers
        if type(field) is TextField:
            write_text_tile(container, field, is_mixed)
        elif type(field) is DatetimeField:
            write_datetime_container(container, field, is_mixed)
        else:
            write_unknown_container()

        container.setHidden(False)

    def _on_tag_click(self, tag_id: int) -> None:
        match self.driver.app_settings.tag_click_action:
            case TagClickActionOption.OPEN_EDIT:
                self._on_edit_tag(tag_id)
            case TagClickActionOption.SET_SEARCH:
                self.driver.navigator.update_browsing_state(
                    BrowsingState.from_tag_id(
                        tag_id, self.driver.navigator.browsing_history.current
                    )
                )
            case TagClickActionOption.ADD_TO_SEARCH:
                # NOTE: modifying the ast and then setting that would be nicer
                #       than this string manipulation, but also much more complex,
                #       due to needing to implement a visitor that turns an AST to a string
                #       So if that exists when you read this, change the following accordingly.
                current = self.driver.navigator.browsing_history.current
                suffix = unwrap(
                    BrowsingState.from_tag_id(
                        tag_id, self.driver.navigator.browsing_history.current
                    ).query
                )
                self.driver.navigator.update_browsing_state(
                    current.with_search_query(
                        f"{current.query} {suffix}" if current.query else suffix
                    )
                )

    def _on_remove_tag(self, tag_id: int) -> None:
        entry_ids = [e.id for e in self.cached_entries]
        logger.info("[EntryTileList] remove_tag", selected=entry_ids)

        self.driver.entry_state.remove_tags(entry_ids, tag_id)

    def _on_edit_tag(self, tag_id: int) -> None:
        if modal := EditTagPanel.build_modal(self.lib, tag_id):
            modal.show()

    def _remove_field(self, field: BaseField) -> None:
        """Remove a field from all selected Entries."""
        logger.info(
            "[EntryTileList] Removing Field",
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

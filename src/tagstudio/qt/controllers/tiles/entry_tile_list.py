# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


import typing
from collections.abc import Callable
from datetime import datetime as dt
from functools import partial
from typing import override

import structlog
from PySide6.QtCore import QEvent, QObject, QThreadPool, QTimer, Signal
from PySide6.QtGui import QAction, QIcon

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
from tagstudio.qt.controllers.modal_content import ModalContent
from tagstudio.qt.controllers.tiles.tag_data import TagData
from tagstudio.qt.controllers.tiles.text_data import TextData
from tagstudio.qt.controllers.tiles.tile import Tile
from tagstudio.qt.controllers.tiles.tile_list import TagGroup, TileList
from tagstudio.qt.controllers.tiles.tile_placeholder import TilePlaceholder
from tagstudio.qt.helpers.confirm import confirm
from tagstudio.qt.mixed.datetime_picker import DatetimePicker
from tagstudio.qt.views.styles.stylesheets import HALF_PAD

if typing.TYPE_CHECKING:
    from tagstudio.qt.qt_driver import QtDriver

logger = structlog.get_logger(__name__)


class EntryTileList(TileList):
    """Tiles for the selected entries' tags and fields."""

    _PLACEHOLDER_DELAY_MS = 100  # The delay to show loading placeholders instead of finished tiles
    _TAG_LIMIT_STEP = 100

    tag_counts_changed = Signal()
    # (Preview Session ID, Entry or None, Tag counts or None)
    _entries_loaded = Signal(int, object, object)

    def __init__(self, library: Library, driver: QtDriver) -> None:
        super().__init__(
            library,
            driver.tag_lists_state,
            tags_have_exclude=True,
            tags_have_add_to_others_button=True,
            tags_have_remove_button=True,
            tags_remove_label=Translations["tag.remove_from_entry"],
        )

        self.driver: QtDriver = driver

        self._selected_entry_ids: frozenset[int] = frozenset()
        self._on_loaded: list[Callable[[], None]] = []
        self._preview_session_id = 0  # Used to invalidate stale selection data
        self._tag_limit = self._TAG_LIMIT_STEP
        self._tile_contents: tuple[object, ...] | None = None
        self._tile_entry_ids: frozenset[int] = frozenset()
        self._tile_tag_counts: dict[int, int] = {}
        self.cached_entry: Entry | None = None

        self._placeholder_timer = QTimer(self)
        self._placeholder_timer.setInterval(self._PLACEHOLDER_DELAY_MS)
        self._placeholder_timer.setSingleShot(True)
        self._placeholder_timer.timeout.connect(self._show_placeholder)

        self._load_pool = QThreadPool(self)
        self._load_pool.setMaxThreadCount(1)
        self._entries_loaded.connect(self._on_entries_loaded)

        view = self.layout()
        view.copy_action.triggered.connect(self.driver.copy_tags_and_fields_callback)
        self._paste_action = QAction(self)
        self._paste_action.setIcon(QIcon.fromTheme(QIcon.ThemeIcon.EditPaste))
        self._paste_action.setIconVisibleInMenu(True)
        self._paste_action.triggered.connect(self.driver.paste_tags_and_fields_callback)
        self.add_background_actions([self._paste_action])
        view.scroll_container.installEventFilter(self)
        self._placeholder = TilePlaceholder()
        self._placeholder.hide()
        view.scroll_layout.addWidget(self._placeholder)

        self.tag_chosen.connect(self._on_tag_click)
        self.edit_tag_requested.connect(self._on_edit_tag)
        self.copy_tag_requested.connect(self.driver.copy_tag_callback)
        self.copy_tags_requested.connect(lambda tag_ids: self.driver.set_copy_buffer(tag_ids, []))
        self.delete_tag_requested.connect(self.driver.delete_tag_callback)
        self.search_for_tag.connect(self.driver.search_for_tag_callback)
        self.add_tag_to_others_requested.connect(self.add_tags_to_selected)
        self.remove_tag_requested.connect(self._remove_tags)
        self.exclude_tag_requested.connect(self.driver.exclude_tag_callback)
        self.more_tags_requested.connect(self._show_more_tags)

    @override
    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if event.type() == QEvent.Type.ContextMenu:
            self._update_background_actions()
        return super().eventFilter(watched, event)

    def _update_background_actions(self) -> None:
        """Update the background's context menu actions."""
        view = self.layout()
        can_copy = self.can_copy
        tag_count = len(self._tile_tag_counts)
        field_count = len(self.cached_entry.fields) if self.cached_entry is not None else 0
        view.copy_action.setEnabled(can_copy)
        view.copy_action.setText(
            Translations.format(
                "edit.copy_all_items", items=tag_and_field_counts(tag_count, field_count)
            )
            if can_copy
            else Translations["edit.copy_all_tags_and_fields"]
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

        self._set_pin_action_tag_ids(list(self._tile_tag_counts) if can_copy else [])

    def update_from_entries(
        self, entry_ids: list[int], on_loaded: Callable[[], None] | None = None
    ) -> None:
        """Update tags from these entries. Fields only update for single entry selections.

        TODO: Re-implement mixed-selection field editing.
        """
        logger.info("[EntryTileList] Updating Selection", entry_count=len(entry_ids))
        entry_id_set = frozenset(entry_ids)
        if entry_id_set != self._selected_entry_ids:
            self._on_loaded.clear()
            self._tag_limit = self._TAG_LIMIT_STEP
        if entry_id_set != self._tile_entry_ids and not self._placeholder_timer.isActive():
            self._placeholder_timer.start()
        self._selected_entry_ids = entry_id_set
        if on_loaded is not None:
            self._on_loaded.append(on_loaded)
        self.refresh()

    def refresh(self) -> None:
        """Refresh the tags and fields from the selected entries."""
        if not self._selected_entry_ids:
            return
        self._preview_session_id += 1
        preview_session_id = self._preview_session_id
        entry_ids = self._selected_entry_ids

        def load() -> None:
            if preview_session_id != self._preview_session_id:
                return
            entry: Entry | None = None
            tag_counts: dict[int, int] | None = {}
            try:
                if len(entry_ids) == 1:
                    entry = self.lib.get_entry(next(iter(entry_ids)), with_fields=True)
                for batch_tag_counts in self.lib.get_tag_counts(entry_ids):
                    if preview_session_id != self._preview_session_id:
                        return
                    for tag_id, count in batch_tag_counts.items():
                        tag_counts[tag_id] = tag_counts.get(tag_id, 0) + count
            except Exception as e:
                logger.error(
                    "[EntryTileList] Could not load entries", entry_count=len(entry_ids), error=e
                )
                tag_counts = None
            self._entries_loaded.emit(preview_session_id, entry, tag_counts)

        self._load_pool.clear()
        self._load_pool.start(load)

    def _on_entries_loaded(
        self, preview_session_id: int, entry: Entry | None, tag_counts: dict[int, int] | None
    ) -> None:
        if preview_session_id != self._preview_session_id:
            return
        on_loaded = self._on_loaded
        self._on_loaded = []
        if tag_counts is None or (len(self._selected_entry_ids) == 1 and entry is None):
            self.hide_containers()
        else:
            self._placeholder_timer.stop()
            self._placeholder.hide()
            entry_state = self.driver.entry_state
            entry_state.cache_tag_counts(self._selected_entry_ids, tag_counts)
            self.cached_entry = entry
            self._tile_entry_ids = self._selected_entry_ids
            self._show_tiles(entry_state.tag_counts())
        for callback in on_loaded:
            callback()

    def update_tags(self, entry_ids: set[int], redraw: bool = False) -> None:
        """Show the tag changes of these entries if they're selected."""
        if redraw:
            self._tile_contents = None
        if entry_ids.isdisjoint(self._tile_entry_ids):
            return
        self._show_tiles(self.driver.entry_state.tag_counts())

    def _show_tiles(self, tag_counts: dict[int, int]) -> None:
        """Show the selected entries' tags, and the cached entry's fields."""
        tags: list[CachedTag] = []
        for tag_id in sorted(tag_counts):
            tag = self.lib.get_cached_tag(tag_id)
            if tag is not None:
                tags.append(tag)
        fields = self.cached_entry.fields if self.cached_entry is not None else []

        contents = (self._tile_entry_ids, tags, tag_counts, fields, self._tag_limit)
        if contents == self._tile_contents:
            return
        self._tile_contents = contents
        self._tile_tag_counts = {tag.id: tag_counts[tag.id] for tag in tags}

        tag_tile_count = self._write_tag_tiles(self.get_tag_categories(tags))
        for index, field in enumerate(fields, start=tag_tile_count):
            self.write_field_tile(index, field, is_mixed=False)
        self._hide_tiles_from(tag_tile_count + len(fields))
        self._lay_out_now()
        self._update_key_navigation()
        self.tag_counts_changed.emit()

    def _write_tag_tiles(self, tag_groups: list[TagGroup]) -> int:
        """Write tag tiles up to the tag limit, and return how many were written."""
        partial_tag_counts = self.partial_tag_counts
        tag_count = 0
        tile_count = 0
        for tag_group in tag_groups:
            if tag_count < self._tag_limit:
                self.write_tag_tile(
                    tile_count,
                    tag_group,
                    partial_tag_counts,
                    self.entry_count,
                    self._tag_limit - tag_count,
                )
                tile_count += 1
            tag_count += len(tag_group.tags)

        hidden_count = tag_count - self._tag_limit
        if hidden_count > 0:
            tag_data = self._tile(tile_count - 1).get_inner_widget()
            assert isinstance(tag_data, TagData)
            tag_data.add_show_more_button(min(hidden_count, self._TAG_LIMIT_STEP))
        return tile_count

    def _show_more_tags(self) -> None:
        self._tag_limit += self._TAG_LIMIT_STEP
        self._show_tiles(self.driver.entry_state.tag_counts())

    def hide_containers(self) -> None:
        """Hide all field and tag containers."""
        self._preview_session_id += 1
        self._selected_entry_ids = frozenset()
        self._on_loaded.clear()
        self._placeholder_timer.stop()
        self._placeholder.hide()
        self._clear_tiles()

    def _show_placeholder(self) -> None:
        """Replace the tiles with a loading placeholder."""
        self._clear_tiles()
        self._placeholder.show()

    def _clear_tiles(self) -> None:
        """Hide the tiles and clear their entries."""
        self._tile_contents = None
        self._tile_entry_ids = frozenset()
        self._tile_tag_counts = {}
        self.cached_entry = None
        self._hide_tiles_from(0)
        self._update_key_navigation()
        self.tag_counts_changed.emit()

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
            entry_count=len(self.driver.selection.selected),
            tag_ids=tag_ids,
        )
        self.driver.add_tags_to_selected_callback(tag_ids)

    def update_text_field_callback(
        self, field: TextField, entry_id: int, content: dict[str, str | bool]
    ) -> None:
        """Callback called when a text field has updated data."""
        self.lib.update_text_field(
            [entry_id],
            field,
            str(content["name"]),
            str(content["value"]),
            bool(content["is_multiline"]),
        )
        self.refresh()

    def update_datetime_field_callback(
        self, field: DatetimeField, entry_id: int, content: dict[str, str]
    ) -> None:
        """Callback called when a datetime field has updated data."""
        self.lib.update_datetime_field(
            [entry_id], field, str(content["name"]), dt.fromisoformat(str(content["value"]))
        )
        self.refresh()

    @override
    def write_tag_tile(
        self,
        index: int,
        tag_group: TagGroup,
        tag_counts: dict[int, int] | None = None,
        total: int = 0,
        tag_limit: int | None = None,
    ) -> None:
        super().write_tag_tile(index, tag_group, tag_counts, total, tag_limit)
        tag_counts = tag_counts or {}
        tag_ids = [tag.id for tag in tag_group.tags]
        items = tag_and_field_counts(len(tag_ids), 0)
        tile = self._tile(index)

        if self.entry_count == 1:
            remove_label = Translations.format("tag.remove_items_from_entry", items=items)
        else:
            remove_label = Translations.format(
                "tag.remove_items_from_entries", items=items, entry_count=f"{self.entry_count:,}"
            )
        tile.set_remove_callback(
            lambda: self._confirm_remove_tags(tag_ids, remove_label), remove_label
        )
        partial_tag_ids = [tag_id for tag_id in tag_ids if tag_id in tag_counts]
        if partial_tag_ids:
            add_label = Translations.format(
                "tag.add_items_to_all_entries",
                items=tag_and_field_counts(len(partial_tag_ids), 0),
                entry_count=f"{self.entry_count:,}",
            )
            tile.set_add_to_others_callback(
                lambda: self._confirm_add_tags(partial_tag_ids, add_label), add_label
            )
        else:
            tile.set_add_to_others_callback()

        tag_data = tile.get_inner_widget()
        assert isinstance(tag_data, TagData)
        for tag_id, capsule in zip(tag_data.tag_ids, tag_data.capsules, strict=True):
            if tag_id in tag_counts:
                capsule.setToolTip(
                    Translations.format(
                        "tag.on_selected_entries",
                        count=f"{tag_counts[tag_id]:,}",
                        total=f"{total:,}",
                    )
                )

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
                container.set_copy_callback(
                    lambda: self.driver.set_copy_buffer([], [field]), Translations["field.copy"]
                )
                container.set_edit_callback(
                    lambda: self._edit_field(
                        field,
                        EditText(field.name, field.value, field.is_multiline),
                        self.update_text_field_callback,
                    ),
                    Translations["field.edit"],
                )
                container.set_remove_callback(
                    lambda: self._remove_field(field), Translations["field.remove"]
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
                container.set_copy_callback(
                    lambda: self.driver.set_copy_buffer([], [field]), Translations["field.copy"]
                )
                container.set_edit_callback(
                    lambda: self._edit_field(
                        field,
                        DatetimePicker(self.driver, field.name, field.value or dt.now()),
                        self.update_datetime_field_callback,
                    ),
                    Translations["field.edit"],
                )
                container.set_remove_callback(
                    lambda: self._remove_field(field), Translations["field.remove"]
                )

        def write_unknown_container():
            container.set_title(field.name)
            inner_widget = TextData(field.name)
            container.set_inner_widget(inner_widget)
            container.set_remove_callback(
                lambda: self._remove_field(field), Translations["field.remove"]
            )

        logger.info(
            "[EntryTileList][write_field_tile]",
            index=index,
            name=field.name,
            type=field.class_name,
        )

        container = self._tile(index)
        container.set_add_to_others_callback()
        container.set_copy_callback()
        container.set_edit_callback()
        container.set_remove_callback()
        container.set_pin_callback()

        container.set_content_inset(HALF_PAD)

        # Write containers
        if type(field) is TextField:
            write_text_tile(container, field, is_mixed)
        elif type(field) is DatetimeField:
            write_datetime_container(container, field, is_mixed)
        else:
            write_unknown_container()

        container.setHidden(False)

    def _edit_field(
        self, field: BaseField, content: ModalContent, saved_callback: Callable[..., None]
    ) -> None:
        modal = Modal(
            content,
            window_title=f"{Translations['field.edit']} ({field_type_name(field.class_name)})",
            is_savable=True,
            inline_title=False,
        )
        modal.saved_data.connect(partial(saved_callback, field, unwrap(self.cached_entry).id))
        modal.show()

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

    def _confirm_add_tags(self, tag_ids: list[int], label: str) -> None:
        count = len(tag_ids)
        if not confirm(
            label,
            Translations.format(
                "tag.confirm_add_to_all_entries.singular"
                if count == 1
                else "tag.confirm_add_to_all_entries.plural",
                count=f"{count:,}",
                entry_count=f"{self.entry_count:,}",
            ),
            Translations["generic.add_alt"],
        ):
            return
        self.add_tags_to_selected(tag_ids)

    def _remove_tags(self, tag_ids: int | list[int]) -> None:
        entry_ids = self._tile_entry_ids
        logger.info("[EntryTileList] Removing Tags", entry_count=len(entry_ids))

        self.driver.entry_state.remove_tags(entry_ids, tag_ids)

    def _confirm_remove_tags(self, tag_ids: list[int], label: str) -> None:
        count = len(tag_ids)
        if self.entry_count == 1:
            message_key = (
                "tag.confirm_remove_from_entry.singular"
                if count == 1
                else "tag.confirm_remove_from_entry.plural"
            )
        else:
            message_key = (
                "tag.confirm_remove_from_entries.singular"
                if count == 1
                else "tag.confirm_remove_from_entries.plural"
            )
        if not confirm(
            label,
            Translations.format(
                message_key, count=f"{count:,}", entry_count=f"{self.entry_count:,}"
            ),
            Translations["generic.remove_alt"],
        ):
            return
        self._remove_tags(tag_ids)

    def _on_edit_tag(self, tag_id: int) -> None:
        if modal := EditTagPanel.build_modal(self.lib, tag_id):
            modal.show()

    def _remove_field(self, field: BaseField) -> None:
        """Remove a field from the selected entry."""
        if not confirm(
            Translations["field.remove"],
            Translations.format("field.confirm_remove", name=field.name),
            Translations["generic.remove_alt"],
        ):
            return
        entry = unwrap(self.cached_entry)
        logger.info("[EntryTileList] Removing Field", field=field, path=entry.path)
        self.lib.remove_entry_field(field, [entry.id])
        self.refresh()

    @property
    def can_copy(self) -> bool:
        """Whether the selected entries have loaded and have any tags or fields to copy."""
        has_fields = self.cached_entry is not None and bool(self.cached_entry.fields)
        if not self._tile_tag_counts and not has_fields:
            return False
        return self._tile_entry_ids == frozenset(self.driver.selection.selected)

    @property
    def tag_counts(self) -> dict[int, int]:
        """How many of the selected entries have each tag."""
        return dict(self._tile_tag_counts)

    @property
    def partial_tag_counts(self) -> dict[int, int]:
        """How many of the selected entries have each tag that isn't on all of them."""
        return {
            tag_id: count
            for tag_id, count in self._tile_tag_counts.items()
            if count < self.entry_count
        }

    @property
    def entry_count(self) -> int:
        """How many entries are selected."""
        return len(self._tile_entry_ids)

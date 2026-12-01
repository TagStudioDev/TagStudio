# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


from typing import override
from warnings import catch_warnings

import structlog
from PySide6.QtCore import Signal
from PySide6.QtGui import QAction, QShowEvent
from PySide6.QtWidgets import QGraphicsOpacityEffect, QWidget

from tagstudio.core.constants import RESERVED_TAG_END, RESERVED_TAG_START
from tagstudio.core.library.alchemy.library import Library
from tagstudio.core.library.alchemy.models import Tag
from tagstudio.core.library.tag_cache import CachedTag
from tagstudio.core.utils.types import unwrap
from tagstudio.i18n.translations import Translations
from tagstudio.qt.app_settings import AppSettings
from tagstudio.qt.controllers.capsule import Capsule
from tagstudio.qt.controllers.edit_tag_panel import EditTagPanel
from tagstudio.qt.controllers.modal import Modal
from tagstudio.qt.controllers.modal_content import ModalContent
from tagstudio.qt.controllers.suggest_box import SuggestBox
from tagstudio.qt.controllers.underlined_widget import UnderlinedWidget
from tagstudio.qt.entry_state import EntryState
from tagstudio.qt.tag_lists_state import TagListsState
from tagstudio.qt.views.styles.tag_icons import tag_icon

logger = structlog.get_logger(__name__)


class TagSuggestBox(SuggestBox[CachedTag]):
    search_for_tag = Signal(int)
    copy_tag_requested = Signal(int)
    delete_tag_requested = Signal(int)

    def __init__(
        self,
        library: Library,
        app_settings: AppSettings,
        entry_state: EntryState,
        tag_lists_state: TagListsState,
        placeholder_text: str = "",
    ) -> None:
        super().__init__(library, app_settings, placeholder_text)
        self._tag_lists_state = tag_lists_state
        entry_state.tags_edited.connect(self._on_tags_edited)

        # Context Menu Actions
        self._edit_on_create_action = QAction(Translations["settings.edit_tag_on_create"], self)
        self._edit_on_create_action.setCheckable(True)
        self.addAction(self._edit_on_create_action)
        self.layout().search_field.addAction(self._edit_on_create_action)
        self._edit_on_create_action.triggered.connect(
            lambda checked: self._toggle_edit_on_tag_create(checked)
        )

        self._sort_added_last_action = QAction(Translations["settings.sort_added_tags_last"], self)
        self._sort_added_last_action.setCheckable(True)
        self.addAction(self._sort_added_last_action)
        self.layout().search_field.addAction(self._sort_added_last_action)
        self._sort_added_last_action.triggered.connect(
            lambda checked: self._toggle_sort_added_last(checked)
        )

    def _toggle_edit_on_tag_create(self, checked: bool) -> None:
        """Toggle the setting for opening the edit window after creating a tag."""
        self._app_settings.edit_tag_on_create = checked
        self._app_settings.save()

    def _toggle_sort_added_last(self, checked: bool) -> None:
        self._app_settings.sort_added_tags_last = checked
        self._app_settings.save()
        self._on_search_query_changed(self.layout().search_field.text())

    def _on_tags_edited(self, tag_ids: set[int]) -> None:  # pyright: ignore[reportUnusedParameter]
        self._on_search_query_changed(self.layout().search_field.text())

    @override
    def showEvent(self, event: QShowEvent) -> None:
        self._edit_on_create_action.setChecked(self._app_settings.edit_tag_on_create)
        self._sort_added_last_action.setChecked(self._app_settings.sort_added_tags_last)
        return super().showEvent(event)

    @override
    def _on_item_create(self) -> None:
        """Creates a new tag and adds it to the currently selected entries.

        Optionally opens up an edit panel after creation and before adding to entries.
        Populates name field using current search query.
        """
        query: str = self.layout().search_field.text()

        if self._app_settings.edit_tag_on_create:
            panel: EditTagPanel = EditTagPanel(self._lib)
            modal: Modal = Modal(
                panel, Translations["tag.new"], Translations["tag.new"], is_savable=True
            )
            if query.strip():
                panel.set_name(query)

            modal.saved.connect(lambda: self._create_item_from_modal(panel))
            modal.show()
        else:
            tag = Tag(name=query)
            self._lib.add_tag(tag)
            self._choose_tag(tag.id)
            self._clear_search_query()

    @override
    def _on_item_edit(self, item: CachedTag) -> None:
        tag = self._lib.get_tag(item.id)
        if tag is None:
            return
        edit_tag_panel: EditTagPanel = EditTagPanel(self._lib, tag=tag)
        modal: Modal = Modal(
            edit_tag_panel, Translations["tag.edit"], is_savable=True, inline_title=False
        )
        modal.saved.connect(lambda: self._edit_item(edit_tag_panel))
        modal.show()

    @override
    def _on_item_chosen(self, item: CachedTag) -> None:
        self._choose_tag(item.id)

    def _choose_tag(self, tag_id: int) -> None:
        self.item_chosen.emit(tag_id)
        self._clear_search_query()
        self.done.emit("*")  # The query does not matter

    @override
    def _update_hint_icon(self) -> None:
        results = bool(len(self._search_results) > 0)

        if not self._is_shift_held and self._is_selected_item_added():
            self.set_hint_icon(self._rm.hint_tag_added)
        elif self._is_shift_held:
            self.set_hint_icon(self._rm.hint_tag_create)
        elif results and self._is_selected_item_added():
            self.set_hint_icon(self._rm.hint_tag_added)
        elif results:
            self.set_hint_icon(self._rm.hint_tag_add)
        elif self._is_query_invalid():
            self.set_hint_icon(self._rm.hint_tag_issue)
        elif self._has_query():
            self.set_hint_icon(self._rm.hint_tag_create)
        else:
            self.set_hint_icon(None)

    @override
    def _search_items(self, query: str | None) -> list[CachedTag]:
        if not query:
            return []
        tag_ids = self._lib.search_tags(query)
        if self._app_settings.sort_added_tags_last:
            tag_ids.sort(key=lambda tag_id: tag_id in self.added)
        if self._limit > 0:
            tag_ids = tag_ids[: self._limit]
        tags = (self._lib.get_cached_tag(tag_id) for tag_id in tag_ids)
        return [tag for tag in tags if tag is not None]

    @override
    def _set_item_widget(self, item: CachedTag | None, index: int) -> None:
        """Set the tag of a tag widget at a specific index."""
        underlined_widget: UnderlinedWidget = self._get_item_widget(index)
        capsule = underlined_widget.widget
        assert isinstance(capsule, Capsule)
        capsule.has_remove = False
        underlined_widget.setHidden(item is None)
        if item and item.id in self.added:
            opacity_effect = QGraphicsOpacityEffect(self)
            opacity_effect.setOpacity(0.3)
            capsule.setGraphicsEffect(opacity_effect)
        else:
            capsule.setGraphicsEffect(None)  # pyright: ignore[reportArgumentType]

        if item is None:
            return

        capsule.set_text(self._lib.tag_display_name(item))
        capsule.set_color_group(item.color)
        capsule.set_icon(tag_icon(item.id))
        capsule.set_delete_enabled(item.id not in range(RESERVED_TAG_START, RESERVED_TAG_END))

        # Select first item
        underlined_widget.toggle_underline(index != 0)

        # Disconnect previous callbacks
        with catch_warnings(record=True):
            capsule.on_click.disconnect()
            capsule.on_context_menu.disconnect()
            capsule.on_copy.disconnect()
            capsule.on_delete.disconnect()
            capsule.on_edit.disconnect()
            capsule.on_pin.disconnect()
            capsule.on_search.disconnect()

        # Connect callbacks
        capsule.on_context_menu.connect(
            lambda tag_id=item.id: capsule.set_pinned(self._tag_lists_state.is_pinned(tag_id))
        )
        capsule.on_pin.connect(
            lambda is_pinned, tag_id=item.id: self._tag_lists_state.set_pinned(tag_id, is_pinned)
        )
        capsule.on_copy.connect(lambda tag_id=item.id: self.copy_tag_requested.emit(tag_id))
        capsule.on_delete.connect(lambda tag_id=item.id: self.delete_tag_requested.emit(tag_id))
        capsule.on_edit.connect(lambda edit_tag=item: self._on_item_edit(edit_tag))
        capsule.on_click.connect(lambda tag=item: self._on_item_chosen(tag))
        capsule.on_search.connect(lambda tag_id=item.id: self.search_for_tag.emit(tag_id))

    @override
    def _create_item_from_modal(self, edit_item_panel: ModalContent) -> None:
        if isinstance(edit_item_panel, EditTagPanel):
            tag: Tag = edit_item_panel.build_tag()
            self._lib.add_tag(
                tag,
                parent_ids=edit_item_panel.parent_ids,
                aliases=edit_item_panel.aliases,
                exclusion_ids=edit_item_panel.exclusion_ids,
            )
            self._choose_tag(tag.id)

        edit_item_panel.hide()
        self._on_search_query_changed(self.layout().search_field.text())

    @override
    def _edit_item(self, edit_item_panel: ModalContent) -> None:
        if not isinstance(edit_item_panel, EditTagPanel):
            return

        self._lib.update_tag(
            tag=edit_item_panel.build_tag(),
            parent_ids=edit_item_panel.parent_ids,
            aliases=edit_item_panel.aliases,
            exclusion_ids=edit_item_panel.exclusion_ids,
        )
        self._update_items(self.layout().search_field.text())

    @override
    def _get_item_widget(self, index: int) -> UnderlinedWidget:
        """Gets the item widget at a specific index."""
        # Create any new item widgets needed up to the given index
        if self.layout().content_layout.count() <= index:
            while self.layout().content_layout.count() <= index:
                capsule = Capsule(
                    edit_label=Translations["tag.edit"],
                    has_remove=True,
                    has_pin=True,
                    has_delete=True,
                    search_label=Translations["tag.search_for_tag"],
                    copy_label=Translations["tag.copy"],
                    is_tag=True,
                )
                capsule.on_remove.connect(self._update_items)
                widget = UnderlinedWidget(capsule)
                widget.setHidden(True)
                self.layout().content_layout.addWidget(widget)

        item = unwrap(self.layout().content_layout.itemAt(index))
        widget_: QWidget = unwrap(item.widget())
        assert isinstance(widget_, UnderlinedWidget)
        return widget_

# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QAction, QIcon

from tagstudio.core.constants import RESERVED_TAG_END, RESERVED_TAG_START
from tagstudio.core.library.alchemy.library import Library
from tagstudio.i18n.translations import Translations, tag_and_field_counts
from tagstudio.qt.controllers.capsule import Capsule
from tagstudio.qt.controllers.capsule_box import CapsuleBox
from tagstudio.qt.entry_state import EntryState
from tagstudio.qt.tag_lists_state import TagListsState
from tagstudio.qt.views.styles.stylesheets import PAD, TagShape
from tagstudio.qt.views.styles.tag_icons import tag_icon


class TagCapsuleBox(CapsuleBox):
    """Tag capsules in a flow layout inside a scrolling inset frame."""

    tag_chosen = Signal(int)
    edit_tag_requested = Signal(int)
    copy_tag_requested = Signal(int)
    delete_tag_requested = Signal(int)
    search_for_tag = Signal(int)
    copy_tags_requested = Signal(list)
    clear_requested = Signal()

    def __init__(
        self,
        library: Library,
        entry_state: EntryState,
        tag_lists_state: TagListsState,
    ) -> None:
        super().__init__()
        self._lib = library
        self._tag_lists_state = tag_lists_state
        self._tag_ids: list[int] = []
        entry_state.tags_edited.connect(self._on_tags_edited)
        self.restyle()

        self._copy_action = QAction(Translations["tag.copy.plural"], self)
        self._copy_action.setIcon(QIcon.fromTheme(QIcon.ThemeIcon.EditCopy))
        self._copy_action.setIconVisibleInMenu(True)
        self._copy_action.setEnabled(False)
        self._copy_action.triggered.connect(lambda: self.copy_tags_requested.emit(self._tag_ids))
        self._pin_all_action = QAction(Translations["tag.pin.plural"], self)
        self._pin_all_action.setIcon(QIcon.fromTheme(QIcon.ThemeIcon.MailAttachment))
        self._pin_all_action.setIconVisibleInMenu(True)
        self._pin_all_action.setEnabled(False)
        self._pin_all_action.triggered.connect(self._on_pin_all)
        tag_lists_state.pinned_tags_changed.connect(self._update_pin_all_action)
        separator = QAction(self)
        separator.setSeparator(True)
        clear_action = QAction(Translations["generic.clear"], self)
        clear_action.setIcon(QIcon.fromTheme(QIcon.ThemeIcon.EditClear))
        clear_action.setIconVisibleInMenu(True)
        clear_action.triggered.connect(self.clear_requested.emit)
        self.addActions([self._copy_action, self._pin_all_action, separator, clear_action])
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.ActionsContextMenu)

    def set_tag_ids(self, tag_ids: list[int]) -> None:
        """Show capsules for these tags, leaving out tags that don't exist."""
        cached_tags = (self._lib.get_cached_tag(tag_id) for tag_id in tag_ids)
        tags = [tag for tag in cached_tags if tag is not None]
        self._tag_ids = [tag.id for tag in tags]
        self._copy_action.setText(
            Translations.format("edit.copy_all_items", items=tag_and_field_counts(len(tags), 0))
            if tags
            else Translations["tag.copy.plural"]
        )
        self._copy_action.setEnabled(bool(tags))
        self._update_pin_all_action()
        capsules: list[Capsule] = []
        for tag in tags:
            capsule = Capsule(
                edit_label=Translations["tag.edit"],
                has_pin=True,
                has_delete=True,
                search_label=Translations["tag.search_for_tag"],
                copy_label=Translations["tag.copy"],
                is_tag=True,
            )
            capsule.set_text(self._lib.tag_display_name(tag))
            capsule.set_color_group(tag.color)
            capsule.set_icon(tag_icon(tag.id))
            capsule.set_delete_enabled(tag.id not in range(RESERVED_TAG_START, RESERVED_TAG_END))
            capsule.on_click.connect(lambda tag_id=tag.id: self.tag_chosen.emit(tag_id))
            capsule.on_context_menu.connect(
                lambda capsule=capsule, tag_id=tag.id: capsule.set_pinned(
                    self._tag_lists_state.is_pinned(tag_id)
                )
            )
            capsule.on_copy.connect(lambda tag_id=tag.id: self.copy_tag_requested.emit(tag_id))
            capsule.on_delete.connect(lambda tag_id=tag.id: self.delete_tag_requested.emit(tag_id))
            capsule.on_edit.connect(lambda tag_id=tag.id: self.edit_tag_requested.emit(tag_id))
            capsule.on_pin.connect(
                lambda is_pinned, tag_id=tag.id: self._tag_lists_state.set_pinned(
                    [tag_id], is_pinned
                )
            )
            capsule.on_search.connect(lambda tag_id=tag.id: self.search_for_tag.emit(tag_id))
            capsules.append(capsule)
        self.set_capsules(capsules)

    # TODO: Make recent tags a special kind of tile to deduplicate TileList code
    def _update_pin_all_action(self) -> None:
        """Update the "Pin All" action to match the pinned tags."""
        items = tag_and_field_counts(len(self._tag_ids), 0)
        if not self._tag_ids:
            text = Translations["tag.pin.plural"]
        elif self._tag_lists_state.are_all_pinned(self._tag_ids):
            text = Translations.format("tag.unpin_all_items", items=items)
        else:
            text = Translations.format("tag.pin_all_items", items=items)
        self._pin_all_action.setText(text)
        self._pin_all_action.setEnabled(bool(self._tag_ids))

    def _on_pin_all(self) -> None:
        self._tag_lists_state.set_pinned(
            self._tag_ids, not self._tag_lists_state.are_all_pinned(self._tag_ids)
        )

    def restyle(self) -> None:
        """Style the capsules' inset to match the tag shape."""
        self.layout().scroll_box.set_content_inset(TagShape.content_inset(PAD))

    def _on_tags_edited(self, tag_ids: set[int]) -> None:  # pyright: ignore[reportUnusedParameter]
        self.set_tag_ids(self._tag_ids)

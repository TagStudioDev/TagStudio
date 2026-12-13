# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


from PySide6.QtCore import Qt
from PySide6.QtGui import QAction

from tagstudio.core.library.alchemy.library import Library
from tagstudio.i18n.translations import Translations, tag_and_field_counts
from tagstudio.qt.controllers.tiles.tile_list import TileList
from tagstudio.qt.entry_state import EntryState
from tagstudio.qt.tag_lists_state import TagListsState


class TagTileList(TileList):
    """Tiles of tags grouped by category."""

    def __init__(
        self,
        library: Library,
        entry_state: EntryState,
        tag_lists_state: TagListsState,
        has_tag_exclude: bool = False,
    ) -> None:
        super().__init__(library, tag_lists_state, has_tag_exclude=has_tag_exclude)
        self._tag_ids: list[int] = []
        self._are_capsules_clickable = True
        entry_state.tags_edited.connect(self._on_tags_edited)

        view = self.layout()
        view.copy_action.setText(Translations["tag.copy.plural"])
        view.copy_action.setEnabled(False)
        view.copy_action.triggered.connect(lambda: self.copy_tags_requested.emit(self._tag_ids))
        view.scroll_container.addActions([view.copy_action, view.pin_action])
        view.scroll_container.setContextMenuPolicy(Qt.ContextMenuPolicy.ActionsContextMenu)

    def set_tag_ids(self, tag_ids: list[int]) -> None:
        """Show tiles for these tags."""
        cached_tags = (self.lib.get_cached_tag(tag_id) for tag_id in tag_ids)
        tags = [tag for tag in cached_tags if tag is not None]
        self._tag_ids = [tag.id for tag in tags]
        copy_action = self.layout().copy_action
        copy_action.setText(
            Translations.format("edit.copy_all_items", items=tag_and_field_counts(len(tags), 0))
            if tags
            else Translations["tag.copy.plural"]
        )
        copy_action.setEnabled(bool(tags))
        self._set_pin_all_tag_ids(self._tag_ids)

        tag_groups = self.get_tag_categories(tags)
        for index, tag_group in enumerate(tag_groups):
            self.write_tag_tile(index, tag_group)
        self._hide_tiles_from(len(tag_groups))
        self._lay_out_now()
        self._update_key_navigation()

        for capsule in self._capsules:
            capsule.set_clickable(self._are_capsules_clickable)

    def add_background_actions(self, actions: list[QAction]) -> None:
        """Add these actions to the background's context menu."""
        view = self.layout()
        view.scroll_container.insertActions(view.pin_action, actions)

    def set_capsules_clickable(self, clickable: bool) -> None:
        self._are_capsules_clickable = clickable
        for capsule in self._capsules:
            capsule.set_clickable(clickable)

    def _on_tags_edited(self, tag_ids: set[int]) -> None:  # pyright: ignore[reportUnusedParameter]
        self.set_tag_ids(self._tag_ids)

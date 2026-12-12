# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


from PySide6.QtCore import QPoint, Signal
from PySide6.QtGui import QAction, QIcon
from PySide6.QtWidgets import QMenu

from tagstudio.core.library.alchemy.library import Library
from tagstudio.i18n.translations import Translations, tag_and_field_counts
from tagstudio.qt.controllers.tiles.tile_list import TileList
from tagstudio.qt.entry_state import EntryState
from tagstudio.qt.tag_lists_state import TagListsState


class TagTileList(TileList):
    """Tiles of tags grouped by category."""

    clear_requested = Signal()

    def __init__(
        self, library: Library, entry_state: EntryState, tag_lists_state: TagListsState
    ) -> None:
        super().__init__(library, tag_lists_state, has_tag_exclude=True)
        self._tag_ids: list[int] = []
        self._are_capsules_clickable = True
        entry_state.tags_edited.connect(self._on_tags_edited)

        view = self.layout()
        view.copy_action.setText(Translations["tag.copy.plural"])
        view.copy_action.setEnabled(False)
        view.copy_action.triggered.connect(lambda: self.copy_tags_requested.emit(self._tag_ids))
        separator = QAction(self)
        separator.setSeparator(True)
        clear_action = QAction(Translations["generic.clear"], self)
        clear_action.setIcon(QIcon.fromTheme(QIcon.ThemeIcon.EditClear))
        clear_action.setIconVisibleInMenu(True)
        clear_action.triggered.connect(self.clear_requested.emit)
        self._background_actions = [view.copy_action, separator, clear_action]
        view.scroll_container.customContextMenuRequested.connect(self._show_background_menu)

    def set_tag_ids(self, tag_ids: list[int]) -> None:
        """Show tiles for these tags."""
        cached_tags = (self.lib.get_cached_tag(tag_id) for tag_id in tag_ids)
        tags = [tag for tag in cached_tags if tag is not None]
        self._tag_ids = [tag.id for tag in tags]
        copy_action = self.layout().copy_action
        copy_action.setText(
            Translations.format("edit.copy_items", items=tag_and_field_counts(len(tags), 0))
            if tags
            else Translations["tag.copy.plural"]
        )
        copy_action.setEnabled(bool(tags))

        tag_groups = self.get_tag_categories(tags)
        for index, tag_group in enumerate(tag_groups):
            self.write_tag_tile(index, tag_group)
        self._hide_tiles_from(len(tag_groups))
        self._lay_out_now()
        self._update_key_navigation()

        for capsule in self._capsules:
            capsule.set_clickable(self._are_capsules_clickable)

    def set_capsules_clickable(self, clickable: bool) -> None:
        self._are_capsules_clickable = clickable
        for capsule in self._capsules:
            capsule.set_clickable(clickable)

    def _show_background_menu(self, pos: QPoint) -> None:
        background = self.layout().scroll_container
        QMenu.exec(self._background_actions, background.mapToGlobal(pos), None, background)

    def _on_tags_edited(self, tag_ids: set[int]) -> None:  # pyright: ignore[reportUnusedParameter]
        """Show the tags again after any are edited or deleted."""
        self.set_tag_ids(self._tag_ids)

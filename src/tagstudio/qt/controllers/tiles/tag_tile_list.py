# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


from PySide6.QtCore import Signal

from tagstudio.core.library.alchemy.library import Library
from tagstudio.i18n.translations import Translations, tag_and_field_counts
from tagstudio.qt.controllers.tiles.tile_list import TagGroup, TileList
from tagstudio.qt.entry_state import EntryState
from tagstudio.qt.tag_lists_state import TagListsState


class TagTileList(TileList):
    """A list of tag tiles."""

    tags_shown = Signal(list)

    def __init__(
        self,
        library: Library,
        entry_state: EntryState,
        tag_lists_state: TagListsState,
        is_grouped_by_category: bool = True,
        tiles_have_title: bool = True,
        tiles_have_hover: bool = True,
        tiles_have_copy: bool = True,
        tiles_have_pin: bool = True,
        tiles_have_unpin: bool = False,
        tags_have_exclude: bool = False,
        tags_remove_label: str | None = None,
        background_has_pin: bool = True,
        background_has_unpin: bool = False,
    ) -> None:
        super().__init__(
            library,
            tag_lists_state,
            tiles_have_title=tiles_have_title,
            tiles_have_hover=tiles_have_hover,
            tiles_have_copy=tiles_have_copy,
            tiles_have_pin=tiles_have_pin,
            tiles_have_unpin=tiles_have_unpin,
            tags_have_exclude=tags_have_exclude,
            tags_remove_label=tags_remove_label,
            background_has_pin=background_has_pin,
            background_has_unpin=background_has_unpin,
        )
        self._is_grouped_by_category = is_grouped_by_category
        self._tag_ids: list[int] = []
        self._are_capsules_clickable = True
        entry_state.tags_edited.connect(self._on_tags_edited)

        view = self.layout()
        view.copy_action.setText(Translations["edit.copy_all_tags"])
        view.copy_action.setEnabled(False)
        view.copy_action.triggered.connect(lambda: self.copy_tags_requested.emit(self._tag_ids))

    def set_tag_ids(self, tag_ids: list[int]) -> None:
        """Show tiles for these tags."""
        cached_tags = (self.lib.get_cached_tag(tag_id) for tag_id in tag_ids)
        tags = [tag for tag in cached_tags if tag is not None]
        self._tag_ids = [tag.id for tag in tags]
        copy_action = self.layout().copy_action
        copy_action.setText(
            Translations.format("edit.copy_all_items", items=tag_and_field_counts(len(tags), 0))
            if tags
            else Translations["edit.copy_all_tags"]
        )
        copy_action.setEnabled(bool(tags))
        self._set_pin_action_tag_ids(self._tag_ids)

        if self._is_grouped_by_category:
            tag_groups = self.get_tag_categories(tags)
        else:
            tag_groups = [TagGroup(Translations["entries.tags"], tags, None)] if tags else []
        for index, tag_group in enumerate(tag_groups):
            self.write_tag_tile(index, tag_group)
        self._hide_tiles_from(len(tag_groups))
        self._lay_out_now()
        self._update_key_navigation()

        for capsule in self._capsules:
            capsule.set_clickable(self._are_capsules_clickable)
        self.tags_shown.emit(self._tag_ids)

    def set_capsules_clickable(self, clickable: bool) -> None:
        self._are_capsules_clickable = clickable
        for capsule in self._capsules:
            capsule.set_clickable(clickable)

    def _on_tags_edited(self, tag_ids: set[int]) -> None:  # pyright: ignore[reportUnusedParameter]
        self.set_tag_ids(self._tag_ids)

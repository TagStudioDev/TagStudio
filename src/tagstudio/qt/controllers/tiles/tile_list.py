# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


from typing import NamedTuple, override

import structlog
from PySide6.QtCore import QCoreApplication, QEvent, Qt, Signal
from PySide6.QtGui import QAction, QResizeEvent
from PySide6.QtWidgets import QWidget

from tagstudio.core.library.alchemy.library import Library
from tagstudio.core.library.tag_cache import CachedTag
from tagstudio.i18n.translations import Translations, tag_and_field_counts
from tagstudio.qt.controllers.capsule import Capsule
from tagstudio.qt.controllers.inset_frame import InsetFrame
from tagstudio.qt.controllers.tiles.tag_data import TagData
from tagstudio.qt.controllers.tiles.tile import Tile
from tagstudio.qt.helpers.capsule_key_navigation import CapsuleKeyNavigation
from tagstudio.qt.helpers.confirm import confirm
from tagstudio.qt.helpers.scroll_overflow import overflows_with_scroll_bar
from tagstudio.qt.tag_lists_state import TagListsState
from tagstudio.qt.views.styles.stylesheets import HALF_PAD, TagShape, pin_menu_icon
from tagstudio.qt.views.tiles.tile_list_view import TileListView

logger = structlog.get_logger(__name__)


class TagGroup(NamedTuple):
    title: str
    tags: list[CachedTag]
    category: CachedTag | None


class TileList(InsetFrame):
    """A styled list of Tile widgets."""

    tag_chosen = Signal(int)
    edit_tag_requested = Signal(int)
    copy_tag_requested = Signal(int)
    copy_tags_requested = Signal(list)
    delete_tag_requested = Signal(int)
    search_for_tag = Signal(int)
    add_tag_to_others_requested = Signal(int)
    remove_tag_requested = Signal(int)
    exclude_tag_requested = Signal(int, int)  # (Tag ID, Category Tag ID)
    more_tags_requested = Signal()

    def __init__(
        self,
        library: Library,
        tag_lists_state: TagListsState,
        tiles_have_title: bool = True,
        tiles_have_hover: bool = True,
        tiles_have_copy: bool = True,
        tiles_have_pin: bool = True,
        tiles_have_unpin: bool = False,
        tags_have_exclude: bool = False,
        tags_have_add_to_others_button: bool = False,
        tags_have_remove_button: bool = False,
        tags_remove_label: str | None = None,
        background_has_pin: bool = True,
        background_has_unpin: bool = False,
    ) -> None:
        super().__init__()

        self.lib = library
        self._tag_lists_state = tag_lists_state
        self._tiles_have_title = tiles_have_title
        self._tiles_have_hover = tiles_have_hover
        self._tiles_have_copy = tiles_have_copy
        self._tiles_have_pin = tiles_have_pin
        self._tiles_have_unpin = tiles_have_unpin
        self._tags_have_exclude = tags_have_exclude
        self._tags_have_add_to_others_button = tags_have_add_to_others_button
        self._tags_have_remove_button = tags_have_remove_button
        self._tags_remove_label = tags_remove_label
        self._tiles: list[Tile] = []
        self._capsules: list[Capsule] = []
        self._pin_action_tag_ids: list[int] = []

        self.setLayout(TileListView())
        view = self.layout()
        scroll_bar = view.scroll_area.verticalScrollBar()
        scroll_bar.rangeChanged.connect(self._toggle_scroll_bar)
        view.pin_action.setVisible(background_has_pin)
        view.pin_action.setIcon(pin_menu_icon(is_pinned=False, widget=self))
        view.pin_action.triggered.connect(
            lambda: self._tag_lists_state.set_pinned(self._pin_action_tag_ids, is_pinned=True)
        )
        view.unpin_action.setVisible(background_has_unpin)
        view.unpin_action.setIcon(pin_menu_icon(is_pinned=True, widget=self))
        view.unpin_action.triggered.connect(
            lambda: self._on_unpin(self._pin_action_tag_ids, view.unpin_action.text())
        )
        self._set_pin_action_tag_ids([])
        self._key_navigation = CapsuleKeyNavigation(self, view.scroll_area, view.scroll_layout)

    @override
    def layout(self) -> TileListView:
        layout = super().layout()
        assert isinstance(layout, TileListView)
        return layout

    @property
    def background_actions(self) -> list[QAction]:
        return self.layout().scroll_container.actions()

    def add_background_actions(
        self, actions: list[QAction], is_after_pin_actions: bool = False
    ) -> None:
        """Add these actions to the background's context menu."""
        view = self.layout()
        if is_after_pin_actions:
            view.scroll_container.addActions(actions)
        else:
            view.scroll_container.insertActions(view.pin_action, actions)

    @override
    def changeEvent(self, event: QEvent) -> None:
        if event.type() == QEvent.Type.ThemeChange:
            view = self.layout()
            view.pin_action.setIcon(pin_menu_icon(is_pinned=False, widget=self))
            view.unpin_action.setIcon(pin_menu_icon(is_pinned=True, widget=self))
        super().changeEvent(event)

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

    def _tile(self, index: int) -> Tile:
        """Get the tile at this index, creating it if needed."""
        if index < len(self._tiles):
            return self._tiles[index]
        tile = Tile(has_title=self._tiles_have_title, has_hover=self._tiles_have_hover)
        self._tiles.append(tile)
        self.layout().scroll_layout.addWidget(tile)
        return tile

    def _hide_tiles_from(self, index: int) -> None:
        """Hide the tiles from this index onward."""
        for tile in self._tiles[index:]:
            tile.setHidden(True)

    def _update_key_navigation(self) -> None:
        """Set the shown tag tiles' capsules as the navigation order."""
        self._capsules = []
        for tile in self._tiles:
            tag_data = tile.get_inner_widget()
            if not tile.isHidden() and isinstance(tag_data, TagData):
                self._capsules.extend(tag_data.capsules)
        self._key_navigation.set_capsules(self._capsules)

    def _lay_out_now(self) -> None:
        """Lay out the tiles and scroll area now."""
        view = self.layout()
        # Lay out children first so no frame paints between their queued layout passes
        for widget in reversed(view.scroll_container.findChildren(QWidget)):
            if (layout := QWidget.layout(widget)) is not None:
                layout.activate()
        QCoreApplication.sendEvent(view.scroll_area, QEvent(QEvent.Type.LayoutRequest))
        view.scroll_layout.activate()

    def restyle(self) -> None:
        """Style the tag tiles' inset depending on the tag shape."""
        for tile in self._tiles:
            if isinstance(tile.get_inner_widget(), TagData):
                tile.set_content_inset(TagShape.content_inset(HALF_PAD))

    def get_tag_categories(self, tags: list[CachedTag]) -> list[TagGroup]:
        """Get the tags grouped under their category tags, everything sorted by name.

        Example:
        Tag: ["Johnny Bravo", Parent Tags: "Cartoon Network (TV)", "Character"] maps to:
        "Cartoon Network" -> Johnny Bravo",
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

        return [
            TagGroup(
                Translations["entries.tags"] if not category_tag else category_tag.name,
                sorted(category_tags, key=lambda tag: self.lib.tag_display_name(tag).casefold()),
                category_tag,
            )
            for category_tag, category_tags in sorted(
                tag_categories.items(),
                key=lambda item: (
                    item[0] is None,
                    item[0].name.casefold() if item[0] is not None else "",
                ),
            )
            if len(category_tags) > 0
        ]

    def write_tag_tile(
        self,
        index: int,
        tag_group: TagGroup,
        tag_counts: dict[int, int] | None = None,
        total: int = 0,
        tag_limit: int | None = None,
    ) -> None:
        """Update/Create tag data for a tag Tile.

        Args:
            index(int): The container index.
            tag_group(TagGroup): The title, tags, and category tag for this container.
            tag_counts(dict[int, int] | None): The counts shown beside tags, by tag ID.
            total(int): What the counts are out of.
            tag_limit(int | None): The most tags to show, or all of them if `None`.
        """
        logger.info("[TileList][write_tag_tile]", index=index)
        container = self._tile(index)

        container.set_title(tag_group.title)
        container.set_content_inset(TagShape.content_inset(HALF_PAD))

        inner_widget = container.get_inner_widget()

        if not isinstance(inner_widget, TagData):
            inner_widget = self._create_tag_data()
            container.set_inner_widget(inner_widget)
        inner_widget.set_tags(tag_group.tags[:tag_limit], tag_group.category, tag_counts, total)
        tag_ids = [tag.id for tag in tag_group.tags]
        items = tag_and_field_counts(len(tag_ids), 0)
        if self._tiles_have_copy:
            container.set_copy_callback(
                lambda: self.copy_tags_requested.emit(tag_ids),
                Translations.format("edit.copy_items", items=items),
            )
        else:
            container.set_copy_callback()
        if self._tiles_have_pin:
            container.set_pin_callback(
                lambda: self._tag_lists_state.set_pinned(tag_ids, is_pinned=True),
                Translations.format("tag.pin_items", items=items),
            )
        else:
            container.set_pin_callback()
        if self._tiles_have_unpin:
            unpin_label = Translations.format("tag.unpin_items", items=items)
            container.set_unpin_callback(lambda: self._on_unpin(tag_ids, unpin_label), unpin_label)
        else:
            container.set_unpin_callback()

        container.set_edit_callback()
        container.set_remove_callback()
        container.setHidden(False)

    def _set_pin_action_tag_ids(self, tag_ids: list[int]) -> None:
        """Set the tags for the "Pin All" and/or "Unpin All" actions."""
        self._pin_action_tag_ids = tag_ids
        items = tag_and_field_counts(len(tag_ids), 0)
        view = self.layout()
        view.pin_action.setText(
            Translations.format("tag.pin_all_items", items=items)
            if tag_ids
            else Translations["tag.pin_all"]
        )
        view.pin_action.setEnabled(bool(tag_ids))
        view.unpin_action.setText(
            Translations.format("tag.unpin_all_items", items=items)
            if tag_ids
            else Translations["tag.unpin_all"]
        )
        view.unpin_action.setEnabled(bool(tag_ids))

    def _on_unpin(self, tag_ids: list[int], label: str) -> None:
        count = len(tag_ids)
        if not confirm(
            label,
            Translations.format(
                "tag.confirm_unpin.singular" if count == 1 else "tag.confirm_unpin.plural",
                count=f"{count:,}",
            ),
            label,
        ):
            return
        self._tag_lists_state.set_pinned(tag_ids, is_pinned=False)

    def _create_tag_data(self) -> TagData:
        tag_data = TagData(
            self.lib,
            self._tag_lists_state,
            tags_have_exclude=self._tags_have_exclude,
            tags_have_add_to_others_button=self._tags_have_add_to_others_button,
            tags_have_remove_button=self._tags_have_remove_button,
            tags_remove_label=self._tags_remove_label,
        )
        tag_data.tag_chosen.connect(self.tag_chosen.emit)
        tag_data.edit_tag_requested.connect(self.edit_tag_requested.emit)
        tag_data.copy_tag_requested.connect(self.copy_tag_requested.emit)
        tag_data.delete_tag_requested.connect(self.delete_tag_requested.emit)
        tag_data.search_for_tag.connect(self.search_for_tag.emit)
        tag_data.add_tag_to_others_requested.connect(self.add_tag_to_others_requested.emit)
        tag_data.remove_tag_requested.connect(self.remove_tag_requested.emit)
        tag_data.exclude_tag_requested.connect(self.exclude_tag_requested.emit)
        tag_data.more_tags_requested.connect(self.more_tags_requested.emit)
        return tag_data

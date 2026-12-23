# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


from typing import override

import structlog
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QApplication

from tagstudio.core.constants import RESERVED_TAG_END, RESERVED_TAG_START
from tagstudio.core.library.alchemy.library import Library
from tagstudio.core.library.tag_cache import CachedTag
from tagstudio.i18n.translations import Translations
from tagstudio.qt.controllers.capsule import Capsule
from tagstudio.qt.controllers.tiles.tile_data import TileData
from tagstudio.qt.helpers.escape_text import escape_text
from tagstudio.qt.tag_lists_state import TagListsState
from tagstudio.qt.views.layouts.capsule_flow_layout import CapsuleFlowLayout
from tagstudio.qt.views.styles.tag_icons import tag_icon

logger = structlog.get_logger(__name__)


class TagData(TileData):
    """An inner widget for tags that go in a Tile widget."""

    tag_chosen = Signal(int)
    edit_tag_requested = Signal(int)
    copy_tag_requested = Signal(int)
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
        tags_have_exclude: bool = False,
        tags_have_add_to_others_button: bool = False,
        tags_have_remove_button: bool = False,
        tags_remove_label: str | None = None,
    ):
        self._lib = library
        self._tag_lists_state = tag_lists_state
        self._tags_have_exclude = tags_have_exclude
        self._tags_have_add_to_others_button = tags_have_add_to_others_button
        self._tags_have_remove_button = tags_have_remove_button
        self._tags_remove_label = tags_remove_label
        self._capsules: list[Capsule] = []
        self._tag_ids: list[int] = []
        super().__init__(CapsuleFlowLayout())
        self.setObjectName("tag_data")

    @override
    def layout(self) -> CapsuleFlowLayout:
        layout = super().layout()
        assert isinstance(layout, CapsuleFlowLayout)
        return layout

    @property
    def capsules(self) -> list[Capsule]:
        return self._capsules

    @property
    def tag_ids(self) -> list[int]:
        return self._tag_ids

    def set_tags(
        self,
        tags: list[CachedTag],
        category: CachedTag | None,
        tag_counts: dict[int, int] | None,
        total: int,
    ) -> None:
        logger.info("[TagData] Tags:", count=len(tags))
        tag_counts = tag_counts or {}

        layout = self.layout()
        focus_widget = QApplication.focusWidget()
        if focus_widget is not None and self.isAncestorOf(focus_widget):
            focus_widget.clearFocus()  # Stops edited/removed tags from resetting scroll position
        while item := layout.takeAt(0):
            if widget := item.widget():
                widget.hide()
                widget.deleteLater()

        self._capsules = []
        self._tag_ids = [tag.id for tag in tags]
        self.hide()
        for tag in tags:
            capsule = Capsule(
                edit_label=Translations["tag.edit"],
                has_add_to_others_button=self._tags_have_add_to_others_button,
                has_remove_button=self._tags_have_remove_button,
                has_pin=True,
                has_delete=True,
                search_label=Translations["tag.search_for_tag"],
                copy_label=Translations["tag.copy"],
                exclude_label=(
                    Translations.format(
                        "tag.dont_show_in_category", category=escape_text(category.name)
                    )
                    if self._tags_have_exclude and category is not None
                    else None
                ),
                remove_label=self._tags_remove_label,
                is_tag=True,
                parent=self,
            )
            capsule.set_text(self._lib.tag_display_name(tag))
            capsule.set_color_group(tag.color)
            capsule.set_icon(tag_icon(tag.id))
            capsule.set_delete_enabled(tag.id not in range(RESERVED_TAG_START, RESERVED_TAG_END))
            capsule.set_count(tag_counts.get(tag.id), total)
            capsule.on_click.connect(lambda t=tag: self.tag_chosen.emit(t.id))
            capsule.on_context_menu.connect(
                lambda capsule=capsule, t=tag: capsule.set_pinned(
                    self._tag_lists_state.is_pinned(t.id)
                )
            )
            capsule.on_pin.connect(
                lambda is_pinned, t=tag: self._tag_lists_state.set_pinned([t.id], is_pinned)
            )
            capsule.on_copy.connect(lambda t=tag: self.copy_tag_requested.emit(t.id))
            capsule.on_delete.connect(lambda t=tag: self.delete_tag_requested.emit(t.id))
            if self._tags_have_exclude and category is not None:
                capsule.on_exclude.connect(
                    lambda t=tag, c=category: self.exclude_tag_requested.emit(t.id, c.id)
                )
            capsule.on_add_to_others.connect(
                lambda t=tag: self.add_tag_to_others_requested.emit(t.id)
            )
            capsule.on_remove.connect(lambda t=tag: self.remove_tag_requested.emit(t.id))
            capsule.on_edit.connect(lambda t=tag: self.edit_tag_requested.emit(t.id))
            capsule.on_search.connect(lambda t=tag: self.search_for_tag.emit(t.id))
            layout.addWidget(capsule)
            self._capsules.append(capsule)
        self.show()

    def add_show_more_button(self, count: int) -> None:
        button = Capsule(is_tag=True, is_dashed=True)
        button.set_text(Translations.format("tag.show_more", count=f"{count:,}"))
        button.on_click.connect(self.more_tags_requested.emit)
        button.layout().button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.layout().addWidget(button)
        button.show()

# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


from typing import override

from PySide6.QtCore import QEvent, QSize
from PySide6.QtWidgets import QWidget

from tagstudio.core.library.alchemy.library import Library
from tagstudio.i18n.translations import Translations
from tagstudio.qt.app_state import AppState
from tagstudio.qt.controllers.tag_search_panel import TagSearchPanel
from tagstudio.qt.controllers.tiles.tag_tile_list import TagTileList
from tagstudio.qt.entry_state import EntryState
from tagstudio.qt.helpers.confirm import confirm
from tagstudio.qt.tag_lists_state import TagListsState
from tagstudio.qt.views.search_panel_view import SearchPanelView
from tagstudio.qt.views.styles.stylesheets import pin_menu_icon
from tagstudio.qt.views.tagging_panel_view import TaggingPanelView

_STARTING_WIDTH = 240


class TaggingPanel(QWidget):
    """A panel of tagging tools in collapsible sections."""

    def __init__(
        self, library: Library, entry_state: EntryState, tag_lists_state: TagListsState
    ) -> None:
        super().__init__()
        self._tag_lists_state = tag_lists_state
        self._copied_tag_ids: list[int] = []
        self._shown_recent_tag_ids: list[int] = []
        self.tag_search = TagSearchPanel(
            library,
            view=SearchPanelView(Translations["home.search_tags"]),
            tag_lists_state=tag_lists_state,
            has_search=True,
            has_copy=True,
            has_delete=True,
        )
        self.tag_search.setMinimumSize(0, 0)
        self.tag_search.layout().setContentsMargins(0, 0, 0, 0)
        self.pinned_tags = TagTileList(
            library,
            entry_state,
            tag_lists_state,
            tiles_have_pin=False,
            tiles_have_unpin=True,
            tags_have_exclude=True,
            background_has_pin=False,
            background_has_unpin=True,
        )
        self.pinned_tags.edit_tag_requested.connect(self.tag_search.on_item_edit)
        self.recent_tags = TagTileList(
            library,
            entry_state,
            tag_lists_state,
            is_grouped_by_category=False,
            tiles_have_title=False,
            tiles_have_hover=False,
            tiles_have_copy=False,
            tiles_have_pin=False,
            tags_remove_label=Translations["tag.remove_from_recent_tags"],
        )
        self.recent_tags.edit_tag_requested.connect(self.tag_search.on_item_edit)
        self.recent_tags.remove_tag_requested.connect(
            lambda tag_id: tag_lists_state.remove_recent_tags([tag_id])
        )
        self.recent_tags.tags_shown.connect(self._on_recent_tags_shown)
        self.setLayout(TaggingPanelView(self.tag_search, self.pinned_tags, self.recent_tags))
        pin_copied_action = self.layout().pin_copied_action
        pin_copied_action.triggered.connect(
            lambda: tag_lists_state.set_pinned(self._copied_tag_ids, is_pinned=True)
        )
        pin_copied_action.setIcon(pin_menu_icon(is_pinned=False, widget=self))
        self.pinned_tags.add_background_actions([pin_copied_action])
        clear_recent_action = self.layout().clear_recent_action
        clear_recent_action.triggered.connect(self._clear_recent_tags)
        self.recent_tags.add_background_actions(
            [self.layout().clear_recent_separator, clear_recent_action], is_after_pin_actions=True
        )
        section_splitter = self.layout().section_splitter
        section_splitter.sections[1].add_header_actions(self.pinned_tags.background_actions)
        section_splitter.sections[2].add_header_actions(self.recent_tags.background_actions)
        for index, section in enumerate(section_splitter.sections[1:], start=1):
            section_splitter.toggle_collapsed(index)
            section.finish_contents()

        tag_lists_state.pinned_tags_changed.connect(self._show_pinned_tags)
        tag_lists_state.recent_tags_changed.connect(self._show_recent_tags)

    def focus_tag_search(self) -> None:
        """Focus the tag search field if its section is expanded."""
        if not self.layout().section_splitter.sections[0].is_collapsed:
            self.tag_search.focus_search_box(select_all=True)

    def restore_state(self, app_state: AppState) -> None:
        """Set the sections' heights and whether they're expanded from the app state."""
        self.layout().section_splitter.restore(
            collapsed=[
                not app_state.tag_search_expanded,
                not app_state.pinned_tags_expanded,
                not app_state.recent_tags_expanded,
            ],
            open_heights=[
                app_state.tag_search_height,
                app_state.pinned_tags_height,
                app_state.recent_tags_height,
            ],
        )

    def record_state(self, app_state: AppState) -> None:
        """Record the sections' heights and whether they're expanded in the app state."""
        sections = self.layout().section_splitter.sections
        heights = self.layout().section_splitter.open_heights
        app_state.tag_search_expanded = not sections[0].is_collapsed
        app_state.pinned_tags_expanded = not sections[1].is_collapsed
        app_state.recent_tags_expanded = not sections[2].is_collapsed
        app_state.tag_search_height = heights[0]
        app_state.pinned_tags_height = heights[1]
        app_state.recent_tags_height = heights[2]

    def set_copied_tag_ids(self, tag_ids: list[int]) -> None:
        """Set the copied tags for the "Pin Copied Tags" action."""
        self._copied_tag_ids = tag_ids
        count = len(tag_ids)
        pin_copied_action = self.layout().pin_copied_action
        pin_copied_action.setText(
            Translations.format(
                "tag.pin_copied_count.singular" if count == 1 else "tag.pin_copied_count.plural",
                count=f"{count:,}",
            )
            if count
            else Translations["tag.pin_copied"]
        )
        pin_copied_action.setEnabled(bool(count))

    def _show_pinned_tags(self) -> None:
        """Show the pinned tags."""
        self.pinned_tags.set_tag_ids(list(self._tag_lists_state.pinned_tag_ids))

    def _show_recent_tags(self) -> None:
        """Show the recent tags."""
        self.recent_tags.set_tag_ids(self._tag_lists_state.recent_tag_ids)

    def _on_recent_tags_shown(self, tag_ids: list[int]) -> None:
        self._shown_recent_tag_ids = tag_ids
        self.layout().clear_recent_action.setEnabled(bool(tag_ids))

    def _clear_recent_tags(self) -> None:
        count = len(self._shown_recent_tag_ids)
        if not confirm(
            Translations["panel.tagging.recent_tags.clear"],
            Translations.format(
                "panel.tagging.recent_tags.confirm_clear.singular"
                if count == 1
                else "panel.tagging.recent_tags.confirm_clear.plural",
                count=count,
            ),
            Translations["generic.clear_alt"],
        ):
            return
        self._tag_lists_state.clear_recent_tags()

    @override
    def layout(self) -> TaggingPanelView:
        layout = super().layout()
        assert isinstance(layout, TaggingPanelView)
        return layout

    @override
    def sizeHint(self) -> QSize:
        return QSize(_STARTING_WIDTH, super().sizeHint().height())

    @override
    def changeEvent(self, event: QEvent) -> None:
        if event.type() == QEvent.Type.ThemeChange:
            self.layout().pin_copied_action.setIcon(pin_menu_icon(is_pinned=False, widget=self))
        super().changeEvent(event)

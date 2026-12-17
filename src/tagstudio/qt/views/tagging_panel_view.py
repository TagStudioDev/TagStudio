# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


from PySide6.QtGui import QAction, QIcon
from PySide6.QtWidgets import QVBoxLayout, QWidget

from tagstudio.i18n.translations import Translations
from tagstudio.qt.controllers.collapsible_section import CollapsibleSection
from tagstudio.qt.controllers.section_splitter import SectionSplitter
from tagstudio.qt.resource_manager import ResourceManager
from tagstudio.qt.views.styles.stylesheets import TAG_LIST_MIN_HEIGHT, WIN_PAD


class TaggingPanelView(QVBoxLayout):
    def __init__(
        self,
        tag_search: QWidget,
        pinned_tags: QWidget,
        recent_tags: QWidget,
    ) -> None:
        super().__init__()
        self.setContentsMargins(0, 0, 0, WIN_PAD)
        rm = ResourceManager()

        self.section_splitter = SectionSplitter(
            [
                CollapsibleSection(
                    rm.tag_search_icon_solid, Translations["panel.tagging.tag_search"], tag_search
                ),
                self._tag_list_section(
                    rm.pinned_tags_icon_solid,
                    Translations["panel.tagging.pinned_tags"],
                    pinned_tags,
                ),
                self._tag_list_section(
                    rm.recent_tags_icon_solid,
                    Translations["panel.tagging.recent_tags"],
                    recent_tags,
                ),
            ]
        )
        self.addWidget(self.section_splitter, stretch=1)
        self.addStretch()

        self.pin_copied_action = QAction(Translations["tag.pin_copied"], self)
        self.pin_copied_action.setIconVisibleInMenu(True)
        self.pin_copied_action.setEnabled(False)

        self.clear_recent_separator = QAction(self)
        self.clear_recent_separator.setSeparator(True)
        self.clear_recent_action = QAction(Translations["generic.clear"], self)
        self.clear_recent_action.setIcon(QIcon.fromTheme(QIcon.ThemeIcon.EditClear))
        self.clear_recent_action.setIconVisibleInMenu(True)
        self.clear_recent_action.setEnabled(False)

    def _tag_list_section(self, svg: bytes, title: str, tag_list: QWidget) -> CollapsibleSection:
        tag_list.setMinimumHeight(TAG_LIST_MIN_HEIGHT)
        return CollapsibleSection(svg, title, tag_list)

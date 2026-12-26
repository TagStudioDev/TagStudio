# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


import typing

import structlog
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QSplitter, QStackedLayout, QVBoxLayout, QWidget

from tagstudio.i18n.translations import Translations
from tagstudio.qt.controllers.field_suggest_box import FieldSuggestBox
from tagstudio.qt.controllers.file_attributes import FileAttributes
from tagstudio.qt.controllers.preview_cluster import PreviewCluster
from tagstudio.qt.controllers.preview_thumb import PreviewThumb
from tagstudio.qt.controllers.return_button import ReturnButton
from tagstudio.qt.controllers.tag_suggest_box import TagSuggestBox
from tagstudio.qt.controllers.tiles.entry_tile_list import EntryTileList
from tagstudio.qt.views.styles.stylesheets import MED_HEIGHT, PAD, RADIUS, WIN_PAD

if typing.TYPE_CHECKING:
    from tagstudio.qt.qt_driver import QtDriver

logger = structlog.get_logger(__name__)


class InspectorView(QVBoxLayout):
    def __init__(self, driver: QtDriver) -> None:
        super().__init__()
        self.setContentsMargins(0, 0, 0, WIN_PAD)
        self.setSpacing(PAD)

        self.field_suggest_box = FieldSuggestBox(
            driver.lib, driver.app_settings, Translations["home.search_or_create_fields"]
        )
        self.tag_suggest_box = TagSuggestBox(
            driver.lib,
            driver.app_settings,
            driver.entry_state,
            driver.tag_lists_state,
            Translations["home.search_or_create_tags"],
        )

        self.preview_thumb = PreviewThumb(driver)
        self.preview_cluster = PreviewCluster(driver)
        self.file_attrs = FileAttributes(driver.lib, driver)
        self.containers = EntryTileList(driver.lib, driver)

        # Visual Preview
        self.preview_section = QWidget()
        self.preview_layout = QStackedLayout(self.preview_section)
        self.preview_layout.setStackingMode(QStackedLayout.StackingMode.StackAll)
        self.preview_layout.setContentsMargins(0, 0, 0, 0)

        # File Information
        info_section = QWidget()
        info_layout = QVBoxLayout(info_section)
        info_layout.setContentsMargins(0, 0, 0, 0)
        info_layout.setSpacing(PAD)

        self.preview_splitter = QSplitter()
        self.preview_splitter.setOrientation(Qt.Orientation.Vertical)
        self.preview_splitter.setHandleWidth(PAD)

        # Add Tag/Field Buttons
        self.add_buttons_container = QWidget()
        add_buttons_layout = QHBoxLayout(self.add_buttons_container)
        add_buttons_layout.setContentsMargins(0, 0, 0, 0)
        add_buttons_layout.setSpacing(PAD)

        self.add_tag_button = ReturnButton(Translations["tag.add"])
        self.add_tag_button.setProperty("radius", RADIUS)
        self.add_tag_button.setEnabled(False)
        self.add_tag_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.add_tag_button.setMinimumHeight(MED_HEIGHT)

        self.add_field_button = ReturnButton(Translations["field.add"])
        self.add_field_button.setProperty("radius", RADIUS)
        self.add_field_button.setEnabled(False)
        self.add_field_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.add_field_button.setMinimumHeight(MED_HEIGHT)

        add_buttons_layout.addWidget(self.add_tag_button)
        add_buttons_layout.addWidget(self.add_field_button)
        add_buttons_layout.addWidget(self.tag_suggest_box)
        add_buttons_layout.addWidget(self.field_suggest_box)

        # Finalize Layout
        self.preview_layout.addWidget(self.preview_thumb)
        self.preview_layout.addWidget(self.preview_cluster)
        info_layout.addWidget(self.file_attrs)
        info_layout.addWidget(self.containers, stretch=1)
        info_layout.addStretch()

        self.preview_splitter.addWidget(self.preview_section)
        self.preview_splitter.addWidget(info_section)
        for index in range(self.preview_splitter.count()):
            self.preview_splitter.setCollapsible(index, False)  # noqa: FBT003
        self.preview_splitter.setStretchFactor(1, 2)

        self.addWidget(self.preview_splitter)
        self.addWidget(self.add_buttons_container)

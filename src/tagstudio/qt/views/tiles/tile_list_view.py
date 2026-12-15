# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QIcon
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from tagstudio.i18n.translations import Translations
from tagstudio.qt.views.styles.stylesheets import HALF_PAD, inset_container_style


class TileListView(QHBoxLayout):
    def __init__(self) -> None:
        super().__init__()
        self.setContentsMargins(0, 0, 0, 0)

        self.scroll_layout = QVBoxLayout()
        self.scroll_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.scroll_layout.setContentsMargins(HALF_PAD, HALF_PAD, HALF_PAD, HALF_PAD)
        self.scroll_layout.setSpacing(0)

        self.shared_layout = QVBoxLayout()
        self.shared_layout.setContentsMargins(0, 0, 0, 0)
        self.shared_layout.setSpacing(HALF_PAD)
        self.scroll_layout.addLayout(self.shared_layout)

        # A label, not a tile: mixed values are a section, not a field.
        self.partial_header = QLabel(Translations["preview.partial_section"])
        self.partial_header.setObjectName("partial_section_header")
        self.partial_header.setWordWrap(True)
        self.partial_header.setContentsMargins(0, HALF_PAD, 0, HALF_PAD)
        self.partial_header.setHidden(True)
        self.scroll_layout.addWidget(self.partial_header)

        self.partial_layout = QVBoxLayout()
        self.partial_layout.setContentsMargins(0, 0, 0, 0)
        self.partial_layout.setSpacing(HALF_PAD)
        self.scroll_layout.addLayout(self.partial_layout)

        self.scroll_container = QWidget()
        self.scroll_container.setObjectName("tile_scroll_container")
        self.scroll_container.setLayout(self.scroll_layout)

        self.copy_action = QAction(Translations["edit.copy_tags_and_fields"], self)
        self.copy_action.setIcon(QIcon.fromTheme(QIcon.ThemeIcon.EditCopy))
        self.copy_action.setIconVisibleInMenu(True)
        self.paste_action = QAction(Translations["edit.paste_tags_and_fields"], self)
        self.paste_action.setIcon(QIcon.fromTheme(QIcon.ThemeIcon.EditPaste))
        self.paste_action.setIconVisibleInMenu(True)
        self.scroll_container.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)

        self.scroll_area = QScrollArea()
        self.scroll_area.setObjectName("tile_scroll_area")
        self.scroll_area.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.scroll_area.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShadow(QFrame.Shadow.Plain)
        self.scroll_area.setFrameShape(QFrame.Shape.NoFrame)

        # NOTE: I would rather have this style applied to the scroll_area
        # background and NOT the scroll container background, so that the
        # rounded corners are maintained when scrolling. I was unable to
        # find the right trick to only select that particular element.
        self.scroll_area.setStyleSheet(inset_container_style("tile_scroll_container"))
        self.scroll_area.setWidget(self.scroll_container)

        self.addWidget(self.scroll_area)

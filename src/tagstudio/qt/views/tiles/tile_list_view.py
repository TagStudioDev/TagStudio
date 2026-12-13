# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QIcon
from PySide6.QtWidgets import QFrame, QHBoxLayout, QScrollArea, QSizePolicy, QVBoxLayout, QWidget

from tagstudio.i18n.translations import Translations
from tagstudio.qt.views.styles.stylesheets import HALF_PAD, inset_container_style


class TileListView(QHBoxLayout):
    def __init__(self) -> None:
        super().__init__()
        self.setContentsMargins(0, 0, 0, 0)

        self.scroll_layout = QVBoxLayout()
        self.scroll_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.scroll_layout.setContentsMargins(HALF_PAD, HALF_PAD, HALF_PAD, HALF_PAD)
        self.scroll_layout.setSpacing(HALF_PAD)

        self.scroll_container = QWidget()
        self.scroll_container.setObjectName("tile_scroll_container")
        self.scroll_container.setLayout(self.scroll_layout)

        self.copy_action = QAction(Translations["edit.copy_tags_and_fields"], self)
        self.copy_action.setIcon(QIcon.fromTheme(QIcon.ThemeIcon.EditCopy))
        self.copy_action.setIconVisibleInMenu(True)
        self.paste_action = QAction(Translations["edit.paste_tags_and_fields"], self)
        self.paste_action.setIcon(QIcon.fromTheme(QIcon.ThemeIcon.EditPaste))
        self.paste_action.setIconVisibleInMenu(True)
        self.pin_action = QAction(Translations["tag.pin.plural"], self)
        self.pin_action.setIcon(QIcon.fromTheme(QIcon.ThemeIcon.MailAttachment))
        self.pin_action.setIconVisibleInMenu(True)
        self.pin_action.setEnabled(False)
        self.scroll_container.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)

        self.scroll_area = QScrollArea()
        self.scroll_area.setObjectName("tile_scroll_area")
        self.scroll_area.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.scroll_area.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShadow(QFrame.Shadow.Plain)
        self.scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll_area.setStyleSheet(
            "QScrollArea { background: transparent; }"
            + inset_container_style("tile_scroll_container")
        )
        self.scroll_area.setWidget(self.scroll_container)

        self.addWidget(self.scroll_area)

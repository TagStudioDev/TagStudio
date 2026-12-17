# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QAction, QIcon
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from tagstudio.qt.controllers.flat_button import FlatButton
from tagstudio.qt.resource_manager import ResourceManager
from tagstudio.qt.views.styles.stylesheets import EDIT_ICON, HALF_PAD

# TODO: There should be a global button theme somewhere.
_BUTTON_SIZE = 22
_ICON_MARGIN = 4
_ICON_SIZE = QSize(_BUTTON_SIZE - _ICON_MARGIN, _BUTTON_SIZE - _ICON_MARGIN)


class TileView(QVBoxLayout):
    """The layout used for a Tile widget."""

    _rm = ResourceManager()

    def __init__(self) -> None:
        super().__init__()
        self.setContentsMargins(0, 0, 0, 0)

        self.inner_layout = QVBoxLayout()
        self.inner_layout.setContentsMargins(HALF_PAD, 0, 0, HALF_PAD)
        self.inner_layout.setSpacing(0)
        self.field_container = QWidget()
        self.field_container.setLayout(self.inner_layout)
        self.addWidget(self.field_container)

        self.title_container = QWidget()
        self.title_layout = QHBoxLayout(self.title_container)
        self.title_layout.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self.title_layout.setContentsMargins(0, 0, 0, 0)
        self.title_layout.setSpacing(0)
        self.inner_layout.addWidget(self.title_container)

        self.title_widget = QLabel()
        self.title_widget.setMinimumHeight(_BUTTON_SIZE)
        self.title_widget.setWordWrap(True)
        self.title_layout.addWidget(self.title_widget, stretch=1)
        self.title_layout.addStretch()

        self.copy_button = FlatButton(
            self._rm.copy_icon_solid, self._rm.copy_icon_solid, _ICON_SIZE, _BUTTON_SIZE
        )
        self.title_layout.addWidget(self.copy_button)
        self.copy_button.setHidden(True)

        self.unpin_button = FlatButton(
            self._rm.pin_off_icon_solid, self._rm.pin_off_icon_solid, _ICON_SIZE, _BUTTON_SIZE
        )
        self.title_layout.addWidget(self.unpin_button)
        self.unpin_button.setHidden(True)

        self.edit_action = QAction(self)
        self.edit_action.setIcon(QIcon.fromTheme(EDIT_ICON))
        self.edit_action.setIconVisibleInMenu(True)
        self.edit_action.setVisible(False)
        self.edit_separator = QAction(self)
        self.edit_separator.setSeparator(True)

        self.copy_action = QAction(self)
        self.copy_action.setIcon(QIcon.fromTheme(QIcon.ThemeIcon.EditCopy))
        self.copy_action.setIconVisibleInMenu(True)
        self.copy_action.setVisible(False)

        self.pin_action = QAction(self)
        self.pin_action.setIconVisibleInMenu(True)
        self.pin_action.setVisible(False)

        self.unpin_action = QAction(self)
        self.unpin_action.setIconVisibleInMenu(True)
        self.unpin_action.setVisible(False)

        self.remove_separator = QAction(self)
        self.remove_separator.setSeparator(True)
        self.remove_action = QAction(self)
        self.remove_action.setIcon(QIcon.fromTheme(QIcon.ThemeIcon.ListRemove))
        self.remove_action.setIconVisibleInMenu(True)
        self.remove_action.setVisible(False)

        self.edit_button = FlatButton(
            self._rm.edit_icon_solid, self._rm.edit_icon_solid, _ICON_SIZE, _BUTTON_SIZE
        )
        self.title_layout.addWidget(self.edit_button)
        self.edit_button.setHidden(True)

        self.remove_button = FlatButton(
            self._rm.trash_icon_solid, self._rm.trash_icon_solid, _ICON_SIZE, _BUTTON_SIZE
        )
        self.title_layout.addWidget(self.remove_button)
        self.remove_button.setHidden(True)

        self.data = QWidget()
        self.data_layout = QHBoxLayout()
        self.data_layout.setContentsMargins(0, 0, 0, 0)
        self.data.setLayout(self.data_layout)
        self.inner_layout.addWidget(self.data)

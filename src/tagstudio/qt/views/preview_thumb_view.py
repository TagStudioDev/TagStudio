# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


from typing import TYPE_CHECKING

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QIcon
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QStackedLayout, QWidget

from tagstudio.i18n.platform_strings import move_to_trash_str, show_in_file_manager_str
from tagstudio.i18n.translations import Translations
from tagstudio.qt.mixed.media_player import MediaPlayer
from tagstudio.qt.views.styles.corner_radius_effect import CornerRadiusEffect
from tagstudio.qt.views.styles.stylesheets import RADIUS, icon_button_style

if TYPE_CHECKING:
    from tagstudio.qt.qt_driver import QtDriver


class PreviewThumbView(QStackedLayout):
    """The layout for the file preview thumbnail widget."""

    MINIMUM_SIZE = (128, 128)

    def __init__(self, driver: QtDriver) -> None:
        super().__init__()
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setStackingMode(QStackedLayout.StackingMode.StackAll)
        self.setContentsMargins(0, 0, 0, 0)

        self.open_file_action = QAction(Translations["file.open_file"], self)
        self.open_file_action.setIcon(QIcon.fromTheme(QIcon.ThemeIcon.DocumentOpen))
        self.open_file_action.setIconVisibleInMenu(True)
        self.show_in_file_manager_action = QAction(show_in_file_manager_str(), self)
        self.show_in_file_manager_action.setIcon(QIcon.fromTheme("folder"))
        self.show_in_file_manager_action.setIconVisibleInMenu(True)
        self.jump_to_selection_action = QAction(
            Translations["settings.file_click_action.jump_to"], self
        )
        self.jump_to_selection_action.setIcon(QIcon.fromTheme(QIcon.ThemeIcon.ZoomFitBest))
        self.jump_to_selection_action.setIconVisibleInMenu(True)
        copy_separator = QAction(self)
        copy_separator.setSeparator(True)
        self.copy_filename_action = QAction(Translations["file.copy_filename"], self)
        self.copy_filename_action.setIcon(QIcon.fromTheme(QIcon.ThemeIcon.EditCopy))
        self.copy_filename_action.setIconVisibleInMenu(True)
        self.copy_path_action = QAction(Translations["file.copy_path"], self)
        self.copy_path_action.setIcon(QIcon.fromTheme(QIcon.ThemeIcon.EditCopy))
        self.copy_path_action.setIconVisibleInMenu(True)
        self.delete_separator = QAction(self)
        self.delete_separator.setSeparator(True)
        self.delete_action = QAction(move_to_trash_str(1), self)
        self.delete_action.setIcon(QIcon.fromTheme(QIcon.ThemeIcon.EditDelete))
        self.delete_action.setIconVisibleInMenu(True)
        file_actions = [
            self.open_file_action,
            self.show_in_file_manager_action,
            self.jump_to_selection_action,
            copy_separator,
            self.copy_filename_action,
            self.copy_path_action,
            self.delete_separator,
            self.delete_action,
        ]

        self.button_wrapper = QPushButton()
        self.button_wrapper.setMinimumSize(*self.MINIMUM_SIZE)
        self.button_wrapper.setFlat(True)
        self.button_wrapper.setStyleSheet(icon_button_style())
        self.button_wrapper.setContextMenuPolicy(Qt.ContextMenuPolicy.ActionsContextMenu)
        self.button_wrapper.addActions(file_actions)

        # In testing, it didn't seem possible to center the widgets directly
        # on the QStackedLayout. Adding sublayouts allows us to center the widgets.
        self.preview_img_page = QWidget()
        self._stacked_page_setup(self.preview_img_page, self.button_wrapper)

        self.preview_animation = QLabel()
        self.preview_animation.setMinimumSize(*self.MINIMUM_SIZE)
        self.preview_animation.setScaledContents(True)
        self.preview_animation.setContextMenuPolicy(Qt.ContextMenuPolicy.ActionsContextMenu)
        self.preview_animation.setCursor(Qt.CursorShape.ArrowCursor)
        self.preview_animation.addActions(file_actions)

        self.preview_animation.setGraphicsEffect(CornerRadiusEffect(self.preview_animation, RADIUS))

        self.preview_animation_page = QWidget()
        self._stacked_page_setup(self.preview_animation_page, self.preview_animation)

        self.media_player = MediaPlayer(driver)
        file_separator = QAction(self)
        file_separator.setSeparator(True)
        self.media_player.addAction(file_separator)
        self.media_player.addActions(file_actions)
        self.media_player.setGraphicsEffect(CornerRadiusEffect(self.media_player, RADIUS))

        self.media_player_page = QWidget()
        self._stacked_page_setup(self.media_player_page, self.media_player)

        self.addWidget(self.preview_img_page)
        self.addWidget(self.preview_animation_page)
        self.addWidget(self.media_player_page)

    def _stacked_page_setup(self, page: QWidget, widget: QWidget) -> None:
        layout = QHBoxLayout(page)
        layout.addWidget(widget)
        layout.setAlignment(widget, Qt.AlignmentFlag.AlignCenter)
        layout.setContentsMargins(0, 0, 0, 0)
        page.setLayout(layout)

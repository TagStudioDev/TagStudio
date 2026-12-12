# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


from typing import TYPE_CHECKING, Any, override

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QDialogButtonBox,
    QLineEdit,
)

from tagstudio.core.library.library_settings import (
    DEFAULT_CACHED_THUMB_RES,
    DEFAULT_THUMB_CACHE_SIZE,
    MAX_CACHED_THUMB_RES,
    MIN_CACHED_THUMB_RES,
    MIN_THUMB_CACHE_SIZE,
)
from tagstudio.i18n.translations import DEFAULT_TRANSLATION, LANGUAGES, Translations
from tagstudio.qt.app_settings import (
    DEFAULT_RECENT_TAGS_LIMIT,
    MAX_RECENT_TAGS_LIMIT,
    MIN_RECENT_TAGS_LIMIT,
    FileClickActionOption,
    FolderClickActionOption,
    ShowFilepathOption,
    TagClickActionOption,
    ThemeOption,
)
from tagstudio.qt.controllers.capsule import Capsule
from tagstudio.qt.controllers.modal import Modal
from tagstudio.qt.controllers.modal_content import ModalContent
from tagstudio.qt.controllers.tag_capsule_box import TagCapsuleBox
from tagstudio.qt.controllers.tag_search_panel import TagSearchPanel
from tagstudio.qt.controllers.tiles.tile_list import TileList
from tagstudio.qt.views.settings_modal_view import SettingsModalView
from tagstudio.qt.views.styles.stylesheets import TagShape

if TYPE_CHECKING:
    from tagstudio.qt.qt_driver import QtDriver


class SettingsModal(ModalContent):
    edited = Signal()

    filepath_option_map: dict[ShowFilepathOption, str] = {
        ShowFilepathOption.SHOW_FULL_PATHS: "settings.filepath.option.full",
        ShowFilepathOption.SHOW_RELATIVE_PATHS: "settings.filepath.option.relative",
    }

    theme_map: dict[ThemeOption, str] = {
        ThemeOption.SYSTEM: "settings.theme.system",
        ThemeOption.DARK: "settings.theme.dark",
        ThemeOption.LIGHT: "settings.theme.light",
    }

    tag_click_action_map: dict[TagClickActionOption, str] = {
        TagClickActionOption.OPEN_EDIT: "settings.tag_click_action.open_edit",
        TagClickActionOption.SET_SEARCH: "settings.tag_click_action.set_search",
        TagClickActionOption.ADD_TO_SEARCH: "settings.tag_click_action.add_to_search",
    }

    folder_click_action_map: dict[FolderClickActionOption, str] = {
        FolderClickActionOption.SEARCH: "settings.folder_click_action.search",
        FolderClickActionOption.OPEN: "settings.folder_click_action.open",
    }

    file_click_action_map: dict[FileClickActionOption, str] = {
        FileClickActionOption.JUMP_TO: "settings.file_click_action.jump_to",
        FileClickActionOption.OPEN: "settings.file_click_action.open",
    }

    date_format_map: dict[str, str] = {
        "%d/%m/%y": "21/08/24",
        "%d/%m/%Y": "21/08/2024",
        "%d.%m.%y": "21.08.24",
        "%d.%m.%Y": "21.08.2024",
        "%d-%m-%y": "21-08-24",
        "%d-%m-%Y": "21-08-2024",
        "%x": "08/21/24",
        "%m/%d/%Y": "08/21/2024",
        "%m-%d-%y": "08-21-24",
        "%m-%d-%Y": "08-21-2024",
        "%m.%d.%y": "08.21.24",
        "%m.%d.%Y": "08.21.2024",
        "%Y/%m/%d": "2024/08/21",
        "%Y-%m-%d": "2024-08-21",
        "%Y.%m.%d": "2024.08.21",
    }

    def __init__(self, driver: QtDriver):
        super().__init__()
        self._driver = driver
        self.setMinimumSize(540, 480)
        self.setLayout(SettingsModalView())
        view = self.layout()

        view.open_last_lib_checkbox.setChecked(driver.app_settings.open_last_loaded_on_startup)
        view.recent_tags_limit.setText(str(driver.app_settings.recent_tags_limit))

        for k in SettingsModal.filepath_option_map:
            view.filepath_combobox.addItem(Translations[SettingsModal.filepath_option_map[k]], k)
        view.filepath_combobox.setCurrentIndex(
            list(SettingsModal.filepath_option_map.keys()).index(driver.app_settings.show_filepath)
        )

        for k in SettingsModal.tag_click_action_map:
            view.tag_click_action_combobox.addItem(
                Translations[SettingsModal.tag_click_action_map[k]], k
            )
        view.tag_click_action_combobox.setCurrentIndex(
            list(SettingsModal.tag_click_action_map.keys()).index(
                driver.app_settings.tag_click_action
            )
        )

        for k in SettingsModal.folder_click_action_map:
            view.folder_click_action_combobox.addItem(
                Translations[SettingsModal.folder_click_action_map[k]], k
            )
        view.folder_click_action_combobox.setCurrentIndex(
            list(SettingsModal.folder_click_action_map.keys()).index(
                driver.app_settings.folder_click_action
            )
        )

        for k in SettingsModal.file_click_action_map:
            view.file_click_action_combobox.addItem(
                Translations[SettingsModal.file_click_action_map[k]], k
            )
        view.file_click_action_combobox.setCurrentIndex(
            list(SettingsModal.file_click_action_map.keys()).index(
                driver.app_settings.file_click_action
            )
        )

        view.edit_tag_on_create_checkbox.setChecked(driver.app_settings.edit_tag_on_create)
        view.edit_field_on_add_checkbox.setChecked(driver.app_settings.edit_field_on_add)
        view.keep_suggest_boxes_open_checkbox.setChecked(
            driver.app_settings.keep_suggest_boxes_open
        )
        view.dont_create_items_on_enter_checkbox.setChecked(
            driver.app_settings.dont_create_items_on_enter
        )
        view.sort_added_tags_last_checkbox.setChecked(driver.app_settings.sort_added_tags_last)
        view.invert_suggest_box_scroll_checkbox.setChecked(
            driver.app_settings.invert_suggest_box_scroll
        )
        view.enable_media_player_checkbox.setChecked(driver.app_settings.enable_media_player)
        view.autoplay_checkbox.setChecked(driver.app_settings.autoplay)
        view.autoplay_checkbox.setEnabled(driver.app_settings.enable_media_player)
        view.autoplay_label.setEnabled(driver.app_settings.enable_media_player)
        view.enable_media_player_checkbox.toggled.connect(view.autoplay_checkbox.setEnabled)
        view.enable_media_player_checkbox.toggled.connect(view.autoplay_label.setEnabled)

        for k in SettingsModal.theme_map:
            view.theme_combobox.addItem(Translations[SettingsModal.theme_map[k]], k)
        view.theme_combobox.setCurrentIndex(
            list(SettingsModal.theme_map.keys()).index(driver.app_settings.theme)
        )

        view.pill_shaped_tags_checkbox.setChecked(driver.app_settings.pill_shaped_tags)
        view.circular_badges_checkbox.setChecked(driver.app_settings.circular_badges)
        view.example_tag.set_is_pill(driver.app_settings.pill_shaped_tags)
        view.example_badge.set_is_circular(driver.app_settings.circular_badges)
        view.pill_shaped_tags_checkbox.toggled.connect(view.example_tag.set_is_pill)
        view.circular_badges_checkbox.toggled.connect(view.example_badge.set_is_circular)

        translated_langs = [(Translations[f"language.{lang}"], lang) for lang in LANGUAGES]
        translated_langs.sort(key=lambda x: x[0])

        for lang in translated_langs:
            view.language_combobox.addItem(lang[0], lang[1])
        current_lang: str = driver.app_settings.language
        if current_lang not in LANGUAGES:
            current_lang = DEFAULT_TRANSLATION
        view.language_combobox.setCurrentIndex([x[1] for x in translated_langs].index(current_lang))
        view.language_combobox.currentIndexChanged.connect(self._update_restart_label)

        for k in SettingsModal.date_format_map:
            view.dateformat_combobox.addItem(SettingsModal.date_format_map[k], k)
        dateformat: str = driver.app_settings.date_format
        if dateformat not in SettingsModal.date_format_map:
            dateformat = "%x"
        view.dateformat_combobox.setCurrentIndex(
            list(SettingsModal.date_format_map.keys()).index(dateformat)
        )

        view.hourformat_checkbox.setChecked(driver.app_settings.hour_format)
        view.zeropadding_checkbox.setChecked(driver.app_settings.zero_padding)

        view.sync_on_open_checkbox.setChecked(driver.lib.settings.sync_on_open)
        view.generate_thumbs.setChecked(driver.lib.settings.generate_thumbs)
        view.thumb_cache_size.setText(
            str(max(driver.lib.settings.thumb_cache_size, MIN_THUMB_CACHE_SIZE)).removesuffix(".0")
        )
        view.cached_thumb_res.setText(str(driver.lib.settings.cached_thumb_resolution))
        view.library_mode_button.setEnabled(driver.lib.library_dir is not None)

        self._mode_buttons = QButtonGroup(self)
        self._mode_buttons.addButton(view.app_mode_button)
        self._mode_buttons.addButton(view.library_mode_button)
        view.library_mode_button.toggled.connect(self._on_library_mode_toggled)

        for checkbox in self.findChildren(QCheckBox):
            checkbox.toggled.connect(self.edited)
        for combobox in self.findChildren(QComboBox):
            combobox.currentIndexChanged.connect(self.edited)
        for line_edit in self.findChildren(QLineEdit):
            line_edit.textChanged.connect(self.edited)

        self._update_restart_label()

    def _on_library_mode_toggled(self, checked: bool) -> None:
        view = self.layout()
        tab_widget = view.library_tab_widget if checked else view.app_tab_widget
        view.mode_stack.setCurrentWidget(tab_widget)

    def _update_restart_label(self):
        view = self.layout()
        show_label = view.language_combobox.currentData() != Translations.current_language
        view.restart_label.setHidden(not show_label)

    def get_app_settings(self) -> dict[str, Any]:
        view = self.layout()
        recent_tags_limit, is_limit_number = view.recent_tags_limit_validator.locale().toInt(
            view.recent_tags_limit.text() or str(DEFAULT_RECENT_TAGS_LIMIT)
        )
        if not is_limit_number:
            recent_tags_limit = self._driver.app_settings.recent_tags_limit
        return {
            "language": view.language_combobox.currentData(),
            "open_last_loaded_on_startup": view.open_last_lib_checkbox.isChecked(),
            "recent_tags_limit": min(
                max(recent_tags_limit, MIN_RECENT_TAGS_LIMIT), MAX_RECENT_TAGS_LIMIT
            ),
            "enable_media_player": view.enable_media_player_checkbox.isChecked(),
            "autoplay": view.autoplay_checkbox.isChecked(),
            "show_filepath": view.filepath_combobox.currentData(),
            "theme": view.theme_combobox.currentData(),
            "pill_shaped_tags": view.pill_shaped_tags_checkbox.isChecked(),
            "circular_badges": view.circular_badges_checkbox.isChecked(),
            "tag_click_action": view.tag_click_action_combobox.currentData(),
            "folder_click_action": view.folder_click_action_combobox.currentData(),
            "file_click_action": view.file_click_action_combobox.currentData(),
            "edit_tag_on_create": view.edit_tag_on_create_checkbox.isChecked(),
            "edit_field_on_add": view.edit_field_on_add_checkbox.isChecked(),
            "keep_suggest_boxes_open": view.keep_suggest_boxes_open_checkbox.isChecked(),
            "dont_create_items_on_enter": view.dont_create_items_on_enter_checkbox.isChecked(),
            "sort_added_tags_last": view.sort_added_tags_last_checkbox.isChecked(),
            "invert_suggest_box_scroll": view.invert_suggest_box_scroll_checkbox.isChecked(),
            "date_format": view.dateformat_combobox.currentData(),
            "hour_format": view.hourformat_checkbox.isChecked(),
            "zero_padding": view.zeropadding_checkbox.isChecked(),
        }

    def get_library_settings(self) -> dict[str, Any]:
        view = self.layout()
        thumb_cache_size, is_size_number = view.thumb_cache_size_validator.locale().toDouble(
            view.thumb_cache_size.text() or str(DEFAULT_THUMB_CACHE_SIZE)
        )
        if not is_size_number:
            thumb_cache_size = self._driver.lib.settings.thumb_cache_size
        cached_thumb_res, is_res_number = view.cached_thumb_res_validator.locale().toInt(
            view.cached_thumb_res.text() or str(DEFAULT_CACHED_THUMB_RES)
        )
        if not is_res_number:
            cached_thumb_res = self._driver.lib.settings.cached_thumb_resolution
        return {
            "sync_on_open": view.sync_on_open_checkbox.isChecked(),
            "generate_thumbs": view.generate_thumbs.isChecked(),
            "thumb_cache_size": max(thumb_cache_size, MIN_THUMB_CACHE_SIZE),
            "cached_thumb_resolution": min(
                max(cached_thumb_res, MIN_CACHED_THUMB_RES), MAX_CACHED_THUMB_RES
            ),
        }

    def has_pending_changes(self) -> bool:
        """Whether any setting here differs from the saved ones."""
        app_settings = self.get_app_settings()
        library_settings = self.get_library_settings()
        return any(
            value != getattr(self._driver.app_settings, key) for key, value in app_settings.items()
        ) or any(
            value != getattr(self._driver.lib.settings, key)
            for key, value in library_settings.items()
        )

    def update_settings(self):
        driver = self._driver
        app_settings = self.get_app_settings()

        driver.app_settings.language = app_settings["language"]
        driver.app_settings.open_last_loaded_on_startup = app_settings[
            "open_last_loaded_on_startup"
        ]
        driver.app_settings.enable_media_player = app_settings["enable_media_player"]
        driver.app_settings.autoplay = app_settings["autoplay"]
        driver.app_settings.show_filepath = app_settings["show_filepath"]
        driver.app_settings.theme = app_settings["theme"]
        driver.app_settings.pill_shaped_tags = app_settings["pill_shaped_tags"]
        driver.app_settings.circular_badges = app_settings["circular_badges"]
        driver.app_settings.tag_click_action = app_settings["tag_click_action"]
        driver.app_settings.folder_click_action = app_settings["folder_click_action"]
        driver.app_settings.file_click_action = app_settings["file_click_action"]
        driver.app_settings.edit_tag_on_create = app_settings["edit_tag_on_create"]
        driver.app_settings.edit_field_on_add = app_settings["edit_field_on_add"]
        driver.app_settings.keep_suggest_boxes_open = app_settings["keep_suggest_boxes_open"]
        driver.app_settings.dont_create_items_on_enter = app_settings["dont_create_items_on_enter"]
        driver.app_settings.sort_added_tags_last = app_settings["sort_added_tags_last"]
        driver.app_settings.invert_suggest_box_scroll = app_settings["invert_suggest_box_scroll"]
        driver.app_settings.recent_tags_limit = app_settings["recent_tags_limit"]
        driver.tag_lists_state.trim_recent_tags()
        driver.app_settings.date_format = app_settings["date_format"]
        driver.app_settings.hour_format = app_settings["hour_format"]
        driver.app_settings.zero_padding = app_settings["zero_padding"]

        driver.app_settings.save()

        lib = driver.lib
        if lib.library_dir is not None:
            library_settings = self.get_library_settings()
            lib.settings.sync_on_open = library_settings["sync_on_open"]
            lib.settings.generate_thumbs = library_settings["generate_thumbs"]
            lib.settings.thumb_cache_size = library_settings["thumb_cache_size"]
            lib.settings.cached_thumb_resolution = library_settings["cached_thumb_resolution"]
            lib.settings.save()

        # Apply changes
        if driver.applied_theme != app_settings["theme"]:
            driver.apply_theme()
        TagShape.is_pill = app_settings["pill_shaped_tags"]
        TagShape.is_circle_badge = app_settings["circular_badges"]
        # Restyle displayed tags and containers so they take the new shape and padding
        for widget in QApplication.allWidgets():
            if isinstance(widget, (Capsule, TagCapsuleBox, TagSearchPanel, TileList)):
                widget.restyle()
        # Update main_window to refresh badge shape
        driver.main_window.update()
        # Show File Path
        driver.main_window.inspector.update_from_selection()

    @classmethod
    def build_modal(cls, driver: QtDriver, show_library_settings: bool = False) -> Modal:
        settings_modal = cls(driver)
        if show_library_settings:
            settings_modal.layout().library_mode_button.setChecked(True)

        modal = Modal(
            content_widget=settings_modal,
            window_title=Translations["settings.title"],
            is_savable=True,
        )
        modal.saved.connect(settings_modal.update_settings)
        apply_button = modal.layout().button_box.addButton(
            Translations["generic.apply"], QDialogButtonBox.ButtonRole.ApplyRole
        )

        def update_apply_button() -> None:
            apply_button.setEnabled(settings_modal.has_pending_changes())

        apply_button.clicked.connect(settings_modal.update_settings)
        apply_button.clicked.connect(update_apply_button)
        settings_modal.edited.connect(update_apply_button)
        update_apply_button()

        return modal

    @override
    def layout(self) -> SettingsModalView:
        layout = super().layout()
        assert isinstance(layout, SettingsModalView)
        return layout

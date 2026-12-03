# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: MIT


"""A collection of platform-dependant strings."""

import platform

from tagstudio.i18n.translations import Translations


def show_in_file_manager_str() -> str:
    if platform.system() == "Windows":
        return Translations["file.open_location.windows"]
    elif platform.system() == "Darwin":
        return Translations["file.open_location.mac"]
    else:
        return Translations["file.open_location.generic"]


def trash_term() -> str:
    if platform.system() == "Windows":
        return Translations["trash.name.windows"]
    else:
        return Translations["trash.name.generic"]


def move_to_trash_str(count: int) -> str:
    key = (
        "menu.delete_selected_files_plural" if count > 1 else "menu.delete_selected_files_singular"
    )
    return Translations.format(key, trash_term=trash_term())

# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only

# pyright: reportPrivateUsage=false, reportAttributeAccessIssue=false

from collections.abc import Callable
from pathlib import Path

import pytest
from PySide6.QtGui import QTextDocument

from tagstudio.core.library.alchemy.library import Library
from tagstudio.core.library.alchemy.models import Entry
from tagstudio.core.utils.types import unwrap
from tagstudio.qt.app_settings import ShowFilepathOption
from tagstudio.qt.controllers.inspector import Inspector
from tagstudio.qt.qt_driver import QtDriver


# Tests to see if the file paths are being displayed correctly
@pytest.mark.parametrize(
    "filepath_option, expected_folders",
    [
        (
            ShowFilepathOption.SHOW_FULL_PATHS,
            lambda library: [
                *([Path(library.library_dir).drive] if Path(library.library_dir).drive else []),
                *Path(library.library_dir).parts[1:],
                "one",
                "two",
            ],
        ),
        (
            ShowFilepathOption.SHOW_RELATIVE_PATHS,
            lambda library: [Path(library.library_dir).name, "one", "two"],
        ),
    ],
)
def test_file_path_display(
    qt_driver: QtDriver,
    filepath_option: ShowFilepathOption,
    expected_folders: Callable[[Library], list[str]],
):
    panel = Inspector(qt_driver)
    qt_driver.app_settings.show_filepath = filepath_option
    entry = qt_driver.lib.get_entry(2)
    assert isinstance(entry, Entry)
    filename = entry.path

    panel.layout().file_attrs.update_stats(filepath=unwrap(qt_driver.lib.library_dir) / filename)

    view = panel.layout().file_attrs.layout()
    folder_text = QTextDocument()
    folder_text.setHtml(view.folder_label.text())
    folders = folder_text.toPlainText().replace("\u200b", "").split(" › ")
    assert folders == expected_folders(qt_driver.lib)

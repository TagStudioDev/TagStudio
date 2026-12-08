# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


from pathlib import Path
from typing import override

import structlog
from PySide6.QtCore import Signal
from PySide6.QtGui import QShowEvent

from tagstudio.core.constants import IGNORE_NAME, TS_FOLDER_NAME
from tagstudio.core.library.alchemy.library import Library
from tagstudio.core.library.alchemy.models import Tag
from tagstudio.core.library.ignore import Ignore
from tagstudio.qt.utils.file_opener import FileOpener
from tagstudio.qt.views.ignore_modal_view import IgnoreModalView

logger = structlog.get_logger(__name__)


# TODO: Use newer MVC style guidelines
class IgnoreModal(IgnoreModalView):
    on_edit = Signal(Tag)

    def __init__(self, library: Library, file_opener: FileOpener) -> None:
        super().__init__(library)
        self._file_opener = file_opener
        self.open_button.clicked.connect(self.__open_file)

    def __load_file(self):
        if not self.lib.library_dir:
            return
        ts_ignore: list[str] = Ignore.read_ignore_file(self.lib.library_dir)
        self.text_edit.setPlainText("".join(ts_ignore))

    def __open_file(self):
        if not self.lib.library_dir:
            return
        ts_ignore_path = Path(self.lib.library_dir / TS_FOLDER_NAME / IGNORE_NAME)
        self._file_opener.show_in_file_manager(ts_ignore_path)

    def save(self):
        if not self.lib.library_dir:
            return
        lines = self.text_edit.toPlainText().split("\n")
        lines = [f"{line}\n" for line in lines]
        Ignore.write_ignore_file(self.lib.library_dir, lines)

    @override
    def showEvent(self, event: QShowEvent) -> None:
        self.__load_file()
        return super().showEvent(event)

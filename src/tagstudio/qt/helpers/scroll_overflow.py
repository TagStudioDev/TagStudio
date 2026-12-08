# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


from PySide6.QtWidgets import QScrollArea


def overflows_with_scroll_bar(scroll_area: QScrollArea, width: int) -> bool:
    """Whether the content overflows a scroll area this wide with its vertical scroll bar shown."""
    contents = scroll_area.widget()
    assert contents is not None
    content_width = width - scroll_area.verticalScrollBar().sizeHint().width()
    content_height = max(
        contents.heightForWidth(content_width), contents.minimumSizeHint().height()
    )
    return content_height > scroll_area.viewport().height()

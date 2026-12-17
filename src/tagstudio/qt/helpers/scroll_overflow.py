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
    # NOTE: Using the viewport's height directly from scroll_area.viewport() can cause
    # a rare but ANNOYING recursion error, while this doesn't (shouldn't)
    return content_height > scroll_area.maximumViewportSize().height()

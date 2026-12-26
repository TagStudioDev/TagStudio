# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


from PySide6.QtCore import QRectF, QSize
from PySide6.QtWidgets import QVBoxLayout

from tagstudio.qt.views.styles.stylesheets import PAD


class PreviewClusterView(QVBoxLayout):
    """The layout and styling for a cluster of thumbnails."""

    THUMBS_PER_ROW = {  # Number of items in each row for the number of selected items
        2: (2,),  # Two side-by-side
        3: (1, 2),  # Triangle of three
        4: (2, 2),  # Grid of four
        5: (2, 3),  # Etc...
        6: (3, 3),
        7: (2, 3, 2),
        8: (3, 2, 3),
        9: (3, 3, 3),
        # 10+ items show as a stack
    }
    _STACK_MIN_OPACITY = 0.3  # Opacity of the thumbnail furthest back
    _STACK_OFFSET_SCALE = 0.05  # Multiplied by the full width of the stack to get the offset

    def __init__(self) -> None:
        super().__init__()
        self.setContentsMargins(0, 0, 0, 0)

    def cell_rects(self, cluster_size: QSize, count: int) -> list[QRectF]:
        """Get the square that each thumbnail fits into."""
        if count not in self.THUMBS_PER_ROW:
            stack_width = min(cluster_size.width(), cluster_size.height())
            offset = stack_width * self._STACK_OFFSET_SCALE
            thumb_size = stack_width - offset * (count - 1)
            left = (cluster_size.width() - stack_width) / 2
            return [
                QRectF(left + offset * i, offset * i, thumb_size, thumb_size) for i in range(count)
            ]

        thumbs_per_row = self.THUMBS_PER_ROW[count]
        columns = max(thumbs_per_row)
        rows = len(thumbs_per_row)
        padding = PAD

        # Get the largest thumbnail size that fits every column and row, with padding
        max_width = (cluster_size.width() - padding * (columns - 1)) / columns
        max_height = (cluster_size.height() - padding * (rows - 1)) / rows
        thumb_size = min(max_width, max_height)

        # Place the thumbnails row by row and centered
        rects: list[QRectF] = []
        total_height = thumb_size * rows + padding * (rows - 1)
        y = (cluster_size.height() - total_height) / 2
        for thumb_count in thumbs_per_row:
            row_width = thumb_size * thumb_count + padding * (thumb_count - 1)
            x = (cluster_size.width() - row_width) / 2
            for _ in range(thumb_count):
                rects.append(QRectF(x, y, thumb_size, thumb_size))
                x += thumb_size + padding
            y += thumb_size + padding
        return rects

    def stack_opacity(self, index: int, count: int) -> float:
        """Get the opacity of a stacked thumbnail. The back 1/3 of stack thumbnails are faded."""
        opacity_step = (1 - self._STACK_MIN_OPACITY) / round(count / 3)
        return min(1, self._STACK_MIN_OPACITY + opacity_step * index)

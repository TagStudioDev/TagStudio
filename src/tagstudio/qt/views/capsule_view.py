# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


from typing import override

from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout

from tagstudio.qt.controllers.capsule_button import CapsuleButton
from tagstudio.qt.resource_manager import ResourceManager
from tagstudio.qt.views.elided_button import ElidedButton
from tagstudio.qt.views.styles.stylesheets import (
    CAPSULE_HEIGHT,
    HALF_PAD,
    capsule_bottom_padding,
    capsule_side_padding,
    capsule_text_style,
    get_tag_border_color,
)


class CapsuleView(QVBoxLayout):
    # TODO: Don't hardcode values for style, but still use default from constants
    HEIGHT = CAPSULE_HEIGHT
    SHADOW_INSET = 1  # Width of the outer "shadow" color that some elements need to be inset from
    HOVER_BUTTON_SIZE = HEIGHT - SHADOW_INSET * 2
    TEXT_BORDER = 2  # The text's transparent border from tag_style
    SEPARATOR_MARGIN_H = HALF_PAD  # Space left and right of the separator
    SEPARATOR_MARGIN_V = 4  # Space above and below the separator
    SEPARATOR_WIDTH = 1

    def __init__(self) -> None:
        super().__init__()
        self.setContentsMargins(0, 0, 0, 0)

        height = self.HEIGHT
        inset = self.SHADOW_INSET
        self.button = ElidedButton()
        self.button.setFlat(True)
        self.button.setMinimumSize(height * 2, height)
        self.button.setFixedHeight(height)

        self._inner_layout = QHBoxLayout(self.button)
        self._inner_layout.setContentsMargins(inset, inset, inset, inset)
        self._inner_layout.setAlignment(Qt.AlignmentFlag.AlignLeft)

        self.remove_button: CapsuleButton | None = None
        self.add_to_others_button: CapsuleButton | None = None

        self._count_width: int | None = None
        self._side_padding = 0
        self._bottom_padding = 0

        self.addWidget(self.button)

    def create_remove_button(self) -> CapsuleButton:
        self.remove_button = CapsuleButton(ResourceManager().remove_icon, self.HOVER_BUTTON_SIZE)
        self.remove_button.setFixedWidth(self.HOVER_BUTTON_SIZE)
        self._inner_layout.addWidget(self.remove_button)
        return self.remove_button

    def create_add_to_others_button(self) -> CapsuleButton:
        # NOTE: Placed over the count instead of in the inner layout with the remove button
        self.add_to_others_button = CapsuleButton(
            ResourceManager().add_icon, self.HOVER_BUTTON_SIZE, self.button
        )
        return self.add_to_others_button

    def set_style(
        self,
        primary_color: QColor,
        border_color: QColor | None,
        highlight_color: QColor,
        text_color: QColor,
        is_pill: bool,
        icon_shrink: int | None = None,
        is_stretched: bool = False,
        count_width: int | None = None,
    ) -> None:
        self._count_width = count_width
        self._side_padding = capsule_side_padding(is_pill)
        self._bottom_padding = capsule_bottom_padding()
        left_padding = self._side_padding
        if icon_shrink is not None:
            left_padding = self.HEIGHT - self.TEXT_BORDER - icon_shrink // 2
        right_padding = left_padding if is_stretched else self._side_padding
        if count_width is not None:
            right_padding = (
                self.SEPARATOR_MARGIN_H * 2
                + self.SEPARATOR_WIDTH
                + count_width
                + self._side_padding
            )
        self.button.setStyleSheet(
            capsule_text_style(
                text_color, primary_color, left_padding, right_padding, self._bottom_padding
            )
        )
        button_border_color = border_color or get_tag_border_color(primary_color)
        for capsule_button in (self.remove_button, self.add_to_others_button):
            if capsule_button is not None:
                capsule_button.set_colors(
                    primary_color, text_color, button_border_color, highlight_color, is_pill
                )

    def count_rect(self) -> QRect | None:
        """Where the count text goes in the button, or `None` if there's no count."""
        if self._count_width is None:
            return None
        right = self.button.width() - self.TEXT_BORDER - self._side_padding
        return QRect(
            right - self._count_width,
            self.TEXT_BORDER,
            self._count_width,
            self.button.height() - self.TEXT_BORDER * 2 - self._bottom_padding,
        )

    def separator_rect(self) -> QRect | None:
        """Where the separator goes in the button, or `None` if there's no count."""
        count_rect = self.count_rect()
        if count_rect is None:
            return None
        return QRect(
            count_rect.left() - self.SEPARATOR_MARGIN_H - self.SEPARATOR_WIDTH,
            self.SEPARATOR_MARGIN_V,
            self.SEPARATOR_WIDTH,
            self.button.height() - self.SEPARATOR_MARGIN_V * 2,
        )

    @override
    def setGeometry(self, arg__1: QRect) -> None:
        super().setGeometry(arg__1)
        separator_rect = self.separator_rect()
        if self.add_to_others_button is None or separator_rect is None:
            return
        left = separator_rect.left()
        right = self.button.width() - self.SHADOW_INSET
        self.add_to_others_button.setGeometry(
            left, self.SHADOW_INSET, right - left, self.add_to_others_button.height()
        )

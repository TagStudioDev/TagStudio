# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


from typing import override

from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QLayout, QScrollArea, QWidget

from tagstudio.qt.controllers.capsule import Capsule


class CapsuleKeyNavigation(QObject):
    """Keyboard navigation across a widget's capsules."""

    def __init__(self, widget: QWidget, scroll_area: QScrollArea, scroll_layout: QLayout) -> None:
        super().__init__(widget)
        self._widget = widget
        self._scroll_area = scroll_area
        self._scroll_layout = scroll_layout
        self._capsules: list[Capsule] = []
        self._highlighted_index = 0
        widget.installEventFilter(self)

    def set_capsules(self, capsules: list[Capsule]) -> None:
        """Set the capsules in their navigation order."""
        self._capsules = capsules
        self._widget.setFocusPolicy(Qt.FocusPolicy.TabFocus if capsules else Qt.FocusPolicy.NoFocus)
        for index, capsule in enumerate(capsules):
            capsule.layout().button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            capsule.layout().button.clicked.connect(
                lambda checked=False, index=index: self._set_highlighted_index(index)
            )
        self._set_highlighted_index(0)

    def _set_highlighted_index(self, index: int) -> None:
        self._highlighted_index = max(0, min(index, len(self._capsules) - 1))
        has_focus = self._widget.hasFocus()
        for capsule_index, capsule in enumerate(self._capsules):
            capsule.set_highlighted(has_focus and capsule_index == self._highlighted_index)

    def _scroll_to_highlighted(self) -> None:
        if not self._capsules:
            return
        padding = self._scroll_layout.contentsMargins().top()
        self._scroll_area.ensureWidgetVisible(self._capsules[self._highlighted_index], 0, padding)

    @override
    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if event.type() == QEvent.Type.FocusIn:
            self._set_highlighted_index(self._highlighted_index)
            self._scroll_to_highlighted()
        elif event.type() == QEvent.Type.FocusOut:
            self._set_highlighted_index(self._highlighted_index)
        elif isinstance(event, QKeyEvent) and event.type() == QEvent.Type.KeyPress:
            return self._on_key_press(event)
        return super().eventFilter(watched, event)

    def _on_key_press(self, event: QKeyEvent) -> bool:
        key = event.key()
        modifiers = event.modifiers() & ~Qt.KeyboardModifier.KeypadModifier
        if not self._capsules:
            return False
        elif key in {Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space}:
            if not event.isAutoRepeat():
                self._capsules[self._highlighted_index].layout().button.click()
        elif (
            key in {Qt.Key.Key_Left, Qt.Key.Key_Right, Qt.Key.Key_Up, Qt.Key.Key_Down}
            and modifiers == Qt.KeyboardModifier.NoModifier
        ):
            step = -1 if key in {Qt.Key.Key_Left, Qt.Key.Key_Up} else 1
            self._set_highlighted_index(self._highlighted_index + step)
            self._scroll_to_highlighted()
        else:
            return False
        return True

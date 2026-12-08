# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


from typing import override

from PySide6.QtCore import Qt
from PySide6.QtGui import QFocusEvent, QKeyEvent
from PySide6.QtWidgets import QWidget

from tagstudio.qt.controllers.capsule import Capsule
from tagstudio.qt.views.capsule_box_view import CapsuleBoxView


class CapsuleBox(QWidget):
    """Capsules in a flow layout inside a scrolling inset frame."""

    def __init__(self) -> None:
        super().__init__()
        self._capsules: list[Capsule] = []
        self._are_capsules_clickable = True
        self._highlighted_index = 0
        self.setLayout(CapsuleBoxView())

    @override
    def layout(self) -> CapsuleBoxView:
        layout = super().layout()
        assert isinstance(layout, CapsuleBoxView)
        return layout

    def set_capsules(self, capsules: list[Capsule]) -> None:
        """Set the shown capsules."""
        view = self.layout()
        for capsule in self._capsules:
            view.capsule_layout.removeWidget(capsule)
            capsule.hide()
            capsule.deleteLater()

        self._capsules = capsules
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus if capsules else Qt.FocusPolicy.NoFocus)
        for index, capsule in enumerate(capsules):
            capsule.set_clickable(self._are_capsules_clickable)
            capsule.layout().button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            capsule.layout().button.clicked.connect(
                lambda checked=False, index=index: self._set_highlighted_index(index)
            )
            view.capsule_layout.addWidget(capsule)
            capsule.show()
        self._set_highlighted_index(self._highlighted_index)

    def set_capsules_clickable(self, clickable: bool) -> None:
        self._are_capsules_clickable = clickable
        for capsule in self._capsules:
            capsule.set_clickable(clickable)

    def _set_highlighted_index(self, index: int) -> None:
        self._highlighted_index = max(0, min(index, len(self._capsules) - 1))
        has_focus = self.hasFocus()
        for capsule_index, capsule in enumerate(self._capsules):
            capsule.set_highlighted(has_focus and capsule_index == self._highlighted_index)

    def _scroll_to_highlighted(self) -> None:
        if not self._capsules:
            return
        scroll_box_view = self.layout().scroll_box.layout()
        padding = scroll_box_view.scroll_layout.contentsMargins().top()
        scroll_box_view.scroll_area.ensureWidgetVisible(
            self._capsules[self._highlighted_index], 0, padding
        )

    @override
    def focusInEvent(self, event: QFocusEvent) -> None:
        self._set_highlighted_index(self._highlighted_index)
        self._scroll_to_highlighted()
        super().focusInEvent(event)

    @override
    def focusOutEvent(self, event: QFocusEvent) -> None:
        self._set_highlighted_index(self._highlighted_index)
        super().focusOutEvent(event)

    @override
    def keyPressEvent(self, event: QKeyEvent) -> None:
        key = event.key()
        modifiers = event.modifiers() & ~Qt.KeyboardModifier.KeypadModifier
        if not self._capsules:
            super().keyPressEvent(event)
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
            super().keyPressEvent(event)

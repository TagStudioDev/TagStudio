# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


from functools import partial
from typing import override

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QPaintEvent
from PySide6.QtWidgets import QSplitter, QSplitterHandle

from tagstudio.core.utils.types import unwrap
from tagstudio.qt.controllers.collapsible_section import CollapsibleSection
from tagstudio.qt.controllers.size_animation import SizeAnimation
from tagstudio.qt.views.styles.stylesheets import HALF_PAD, PAD
from tagstudio.qt.views.styles.tagstudio_style import set_handle_span


class _SectionHandle(QSplitterHandle):
    """A splitter handle on the bottom edge of an open section, or between collapsed titles."""

    def __init__(self, orientation: Qt.Orientation, splitter: QSplitter) -> None:
        super().__init__(orientation, splitter)
        self._is_above_collapsed = False

    @override
    def sizeHint(self) -> QSize:
        gap = HALF_PAD if self._is_above_collapsed else 0
        return QSize(gap, gap)

    @override
    def paintEvent(self, arg__1: QPaintEvent) -> None:
        if self._is_above_collapsed or (self.isEnabled() and self.underMouse()):
            super().paintEvent(arg__1)

    def set_state(self, resizable: bool, is_above_collapsed: bool) -> None:
        self.setEnabled(resizable)
        self.setCursor(Qt.CursorShape.SplitVCursor if resizable else Qt.CursorShape.ArrowCursor)
        self._is_above_collapsed = is_above_collapsed
        self.update()


class SectionSplitter(QSplitter):
    """A vertical splitter of collapsible sections."""

    def __init__(self, sections: list[CollapsibleSection]) -> None:
        super().__init__(Qt.Orientation.Vertical)
        self.sections = sections
        self.setChildrenCollapsible(False)
        self.setHandleWidth(0)
        set_handle_span(self, PAD)
        for section in sections:
            self.addWidget(section)

        self._animations = [SizeAnimation(section) for section in sections]
        for index, section in enumerate(sections):
            section.collapse_button.clicked.connect(partial(self.toggle_collapsed, index))
            self._animations[index].height_set.connect(section.fit_contents)
            self._animations[index].finished.connect(section.finish_contents)

    @override
    def createHandle(self) -> _SectionHandle:
        return _SectionHandle(self.orientation(), self)

    def toggle_collapsed(self, index: int) -> None:
        section = self.sections[index]
        section.set_collapsed(not section.is_collapsed)
        self._update_handles()
        animation = self._animations[index]
        if section.is_collapsed:
            animation.collapse_to(section.header_height)
        else:
            animation.expand_to(self._expanded_height(section, animation.full_height()))

    def _expanded_height(self, section: CollapsibleSection, remembered_height: int) -> int:
        """The height a section expands to, filling the splitter if it's the only one open."""
        others = [s for s in self.sections if s is not section]
        others_height = sum(
            s.header_height if s.is_collapsed else s.minimumSizeHint().height() for s in others
        )
        handles_height = sum(self.handle(i).sizeHint().height() for i in range(1, self.count()))
        available_height = self._fill_height() - others_height - handles_height
        if all(s.is_collapsed for s in others):
            return available_height
        return min(remembered_height, available_height)

    def _fill_height(self) -> int:
        """The splitter's height once a section is open."""
        # NOTE: self.height() doesn't return the correct height for the section
        layout = unwrap(unwrap(self.parentWidget()).layout())
        return layout.contentsRect().bottom() + 1 - self.y()

    def _update_handles(self) -> None:
        """Disable handles without an open section on both sides of them."""
        for index in range(1, len(self.sections)):
            above, below = self.sections[:index], self.sections[index:]
            handle = self.handle(index)
            assert isinstance(handle, _SectionHandle)
            handle.set_state(
                resizable=not all(s.is_collapsed for s in above)
                and not all(s.is_collapsed for s in below),
                is_above_collapsed=above[-1].is_collapsed,
            )

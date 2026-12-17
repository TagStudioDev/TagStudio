# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


from collections.abc import Callable
from typing import override
from warnings import catch_warnings

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QEnterEvent
from PySide6.QtWidgets import QPushButton, QWidget

from tagstudio.core.utils.types import unwrap
from tagstudio.qt.views.styles.stylesheets import HALF_PAD, container_style, header, pin_menu_icon
from tagstudio.qt.views.tiles.tile_view import TileView


class Tile(QWidget):
    """Wraps a title, action buttons, and data such as text or tags inside a single widget."""

    def __init__(self, title: str = "TILE", has_title: bool = True, has_hover: bool = True) -> None:
        super().__init__()
        self.setObjectName("tile")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.copy_callback: Callable[[], None] | None = None
        self.edit_callback: Callable[[], None] | None = None
        self.remove_callback: Callable[[], None] | None = None
        self.unpin_callback: Callable[[], None] | None = None
        self._is_copied = False
        self._is_menu_open = False
        self._has_hover = has_hover

        self.setLayout(TileView())
        view = self.layout()
        self.addActions(
            [
                view.edit_action,
                view.edit_separator,
                view.copy_action,
                view.pin_action,
                view.unpin_action,
                view.remove_separator,
                view.remove_action,
            ]
        )
        self.set_title(title)
        if not has_title:
            view.title_container.setHidden(True)
            margins = view.inner_layout.contentsMargins()
            margins.setTop(HALF_PAD)
            view.inner_layout.setContentsMargins(margins)
        self._restyle()

    @override
    def layout(self) -> TileView:
        layout = super().layout()
        assert isinstance(layout, TileView)
        return layout

    def set_copy_callback(
        self, callback: Callable[[], None] | None = None, label: str = ""
    ) -> None:
        view = self.layout()
        with catch_warnings(record=True):
            view.copy_button.clicked.disconnect()
            view.copy_action.triggered.disconnect()

        self.copy_callback = callback
        self._set_copied(is_copied=False)
        self._keep_button_space(view.copy_button, keep=callback is not None)
        view.copy_action.setText(label)
        view.copy_action.setVisible(callback is not None)
        view.copy_button.setToolTip(label)
        self._update_menu()
        if callback:
            view.copy_button.clicked.connect(callback)
            view.copy_button.clicked.connect(lambda: self._set_copied(is_copied=True))
            view.copy_action.triggered.connect(callback)
            view.copy_action.triggered.connect(lambda: self._set_copied(is_copied=True))

    def set_pin_callback(self, callback: Callable[[], None] | None = None, label: str = "") -> None:
        view = self.layout()
        with catch_warnings(record=True):
            view.pin_action.triggered.disconnect()

        view.pin_action.setText(label)
        view.pin_action.setVisible(callback is not None)
        self._update_menu()
        if callback:
            view.pin_action.triggered.connect(callback)

    def set_unpin_callback(
        self, callback: Callable[[], None] | None = None, label: str = ""
    ) -> None:
        view = self.layout()
        with catch_warnings(record=True):
            view.unpin_button.clicked.disconnect()
            view.unpin_action.triggered.disconnect()

        self.unpin_callback = callback
        self._keep_button_space(view.unpin_button, keep=callback is not None)
        view.unpin_button.setToolTip(label)
        view.unpin_action.setText(label)
        view.unpin_action.setVisible(callback is not None)
        self._update_menu()
        if callback:
            view.unpin_button.clicked.connect(callback)
            view.unpin_action.triggered.connect(callback)

    def _update_menu(self) -> None:
        """Update the right-click context menu."""
        view = self.layout()
        has_edit = view.edit_action.isVisible()
        has_copy = view.copy_action.isVisible()
        has_pin = view.pin_action.isVisible()
        has_unpin = view.unpin_action.isVisible()
        has_remove = view.remove_action.isVisible()
        view.edit_separator.setVisible(
            has_edit and (has_copy or has_pin or has_unpin or has_remove)
        )
        view.remove_separator.setVisible((has_copy or has_pin or has_unpin) and has_remove)
        self.setContextMenuPolicy(
            Qt.ContextMenuPolicy.ActionsContextMenu
            if has_edit or has_copy or has_pin or has_unpin or has_remove
            else Qt.ContextMenuPolicy.DefaultContextMenu
        )

    def _set_copied(self, is_copied: bool) -> None:
        if is_copied != self._is_copied:
            self._is_copied = is_copied
            self._restyle()

    def _restyle(self) -> None:
        self.setStyleSheet(
            container_style(
                is_highlighted=self._is_menu_open,
                is_copied=self._is_copied,
                has_hover=self._has_hover,
            )
        )

    def set_edit_callback(
        self, callback: Callable[[], None] | None = None, label: str = ""
    ) -> None:
        view = self.layout()
        with catch_warnings(record=True):
            view.edit_button.clicked.disconnect()
            view.edit_action.triggered.disconnect()

        self.edit_callback = callback
        self._keep_button_space(view.edit_button, keep=callback is not None)
        view.edit_action.setText(label)
        view.edit_action.setVisible(callback is not None)
        view.edit_button.setToolTip(label)
        self._update_menu()
        if callback:
            view.edit_button.clicked.connect(callback)
            view.edit_action.triggered.connect(callback)

    def set_remove_callback(
        self, callback: Callable[[], None] | None = None, label: str = ""
    ) -> None:
        view = self.layout()
        with catch_warnings(record=True):
            view.remove_button.clicked.disconnect()
            view.remove_action.triggered.disconnect()

        self.remove_callback = callback
        self._keep_button_space(view.remove_button, keep=callback is not None)
        view.remove_action.setText(label)
        view.remove_action.setVisible(callback is not None)
        view.remove_button.setToolTip(label)
        self._update_menu()
        if callback:
            view.remove_button.clicked.connect(callback)
            view.remove_action.triggered.connect(callback)

    def _keep_button_space(self, button: QPushButton, keep: bool) -> None:
        policy = button.sizePolicy()
        policy.setRetainSizeWhenHidden(keep)
        button.setSizePolicy(policy)

    def set_inner_widget(self, widget: QWidget) -> None:
        if item := self.layout().data_layout.itemAt(0):
            old: QWidget = unwrap(item.widget())
            self.layout().data_layout.removeWidget(old)
            # NOTE: Hide before deleteLater() or it paints over the new widget
            old.hide()
            old.deleteLater()

        self.layout().data_layout.addWidget(widget)
        # NOTE: Show now or the Tile is sized without it for a frame
        widget.show()

    def get_inner_widget(self) -> QWidget | None:
        if item := self.layout().data_layout.itemAt(0):
            return item.widget()
        return None

    def set_content_inset(self, inset: int) -> None:
        """Inset the tile's content from its left edge."""
        layout = self.layout()
        margins = layout.inner_layout.contentsMargins()
        margins.setLeft(inset)
        layout.inner_layout.setContentsMargins(margins)
        layout.title_layout.setContentsMargins(HALF_PAD - inset, 0, 0, 0)

    def set_title(self, title: str) -> None:
        self.layout().title_widget.setText(header(title, 4))

    @override
    def event(self, event: QEvent) -> bool:
        if (
            event.type() == QEvent.Type.ContextMenu
            and self.contextMenuPolicy() == Qt.ContextMenuPolicy.ActionsContextMenu
        ):
            view = self.layout()
            if view.pin_action.isVisible():
                view.pin_action.setIcon(pin_menu_icon(is_pinned=False, widget=self))
            if view.unpin_action.isVisible():
                view.unpin_action.setIcon(pin_menu_icon(is_pinned=True, widget=self))
            self._is_menu_open = True
            self._restyle()
            is_handled = super().event(event)
            self._is_menu_open = False
            if not self.underMouse():
                self._set_copied(is_copied=False)
            self._restyle()
            return is_handled
        return super().event(event)

    @override
    def changeEvent(self, event: QEvent) -> None:
        if event.type() == QEvent.Type.ThemeChange:
            self._restyle()
        super().changeEvent(event)

    @override
    def enterEvent(self, event: QEnterEvent) -> None:
        # NOTE: You could pass the hover event to the inner widget if needed.
        layout = self.layout()
        if self.copy_callback:
            layout.copy_button.setHidden(False)
        if self.unpin_callback:
            layout.unpin_button.setHidden(False)
        if self.edit_callback:
            layout.edit_button.setHidden(False)
        if self.remove_callback:
            layout.remove_button.setHidden(False)
        return super().enterEvent(event)

    @override
    def leaveEvent(self, event: QEvent) -> None:
        layout = self.layout()
        if self.copy_callback:
            layout.copy_button.setHidden(True)
        if self.unpin_callback:
            layout.unpin_button.setHidden(True)
        if self.edit_callback:
            layout.edit_button.setHidden(True)
        if self.remove_callback:
            layout.remove_button.setHidden(True)
        self._set_copied(is_copied=False)
        self.update()
        return super().leaveEvent(event)

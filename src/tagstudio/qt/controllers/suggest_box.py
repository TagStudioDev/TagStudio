# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only

from functools import partial
from typing import Any, override

import structlog
from PySide6.QtCore import QEvent, QThreadPool, Signal
from PySide6.QtGui import QAction, QMouseEvent, QPainter, QPaintEvent, QPixmap, QShowEvent, Qt
from PySide6.QtWidgets import QGraphicsOpacityEffect, QWidget

from tagstudio.core.library.alchemy.library import Library
from tagstudio.core.utils.types import unwrap
from tagstudio.i18n.translations import Translations
from tagstudio.qt.app_settings import AppSettings
from tagstudio.qt.controllers.autofill_line_edit import QtCore, QtGui
from tagstudio.qt.controllers.modal_content import ModalContent
from tagstudio.qt.controllers.underlined_widget import UnderlinedWidget
from tagstudio.qt.resource_manager import ResourceManager
from tagstudio.qt.views.styles.color_overlay import svg_color_overlay, theme_foreground_color
from tagstudio.qt.views.styles.stylesheets import FADED_OPACITY, RADIUS
from tagstudio.qt.views.styles.tagstudio_style import line_edit_icon_size
from tagstudio.qt.views.styles.widget_effects import SurfaceStyle, WidgetEffects
from tagstudio.qt.views.suggest_box_view import SuggestBoxView

logger = structlog.get_logger(__name__)


def _item_id(item: object) -> int:
    item_id: Any = getattr(item, "id")  # noqa: B009

    if isinstance(item_id, int):
        return item_id
    else:
        raise AttributeError()


class SuggestBox[T](QWidget):
    item_chosen = Signal(object)
    done = Signal(str)  # Query
    _items_found = Signal(int, object)  # (Search ID, Items)

    def __init__(
        self, library: Library, app_settings: AppSettings, placeholder_text: str = ""
    ) -> None:
        super().__init__()
        self._lib = library
        self._hint_icon: bytes | None = None
        self._app_settings = app_settings
        self._rm = ResourceManager()
        self._limit = 25
        self._is_shift_held = False
        self._search_results: list[T] = []
        self._selection_index = 0
        self.added: set[int] = set()
        self._effect = WidgetEffects()
        self._search_id = 0  # Generation of the search, used to invalidate stale searches
        self._shown_search_id = 0
        self._submits_when_found = False
        self._search_pool = QThreadPool(self)
        self._search_pool.setMaxThreadCount(1)
        self._items_found.connect(self._on_items_found)

        self.setLayout(SuggestBoxView(placeholder_text))
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.ActionsContextMenu)
        self._connect_callbacks()

        self._keep_box_open_action = QAction(Translations["settings.keep_suggest_boxes_open"], self)
        self._keep_box_open_action.setCheckable(True)
        self.addAction(self._keep_box_open_action)
        self.layout().search_field.addAction(self._keep_box_open_action)
        self._keep_box_open_action.triggered.connect(
            lambda checked: self._toggle_keep_open(checked)
        )

        self._dont_create_on_enter_action = QAction(
            Translations["settings.dont_create_items_on_enter"], self
        )
        self._dont_create_on_enter_action.setCheckable(True)
        self.addAction(self._dont_create_on_enter_action)
        self.layout().search_field.addAction(self._dont_create_on_enter_action)
        self._dont_create_on_enter_action.triggered.connect(
            lambda checked: self._toggle_dont_create_on_enter(checked)
        )

        self._invert_scroll_action = QAction(
            Translations["settings.invert_suggest_box_scroll"], self
        )
        self._invert_scroll_action.setCheckable(True)
        self.addAction(self._invert_scroll_action)
        self.layout().search_field.addAction(self._invert_scroll_action)
        self._invert_scroll_action.triggered.connect(
            lambda checked: self._toggle_invert_scroll(checked)
        )

    def _toggle_keep_open(self, checked: bool) -> None:
        self._app_settings.keep_suggest_boxes_open = checked
        self._app_settings.save()

    def _toggle_dont_create_on_enter(self, checked: bool) -> None:
        self._app_settings.dont_create_items_on_enter = checked
        self._app_settings.save()
        self._on_search_query_changed(self.layout().search_field.text())

    def _toggle_invert_scroll(self, checked: bool) -> None:
        self._app_settings.invert_suggest_box_scroll = checked
        self._app_settings.save()
        self.layout().scroll_area.set_inverted(checked)

    def set_placeholder_text(self, text: str) -> None:
        self.layout().search_field.setPlaceholderText(text)

    def hide_and_reset(self) -> None:
        self.hide()
        self.layout().search_field.setDisabled(True)
        self._on_shift_held(held=False)

    def _connect_callbacks(self) -> None:
        self.layout().search_field.textChanged.connect(self._on_search_query_changed)
        self.layout().search_field.focus_lost.connect(self._on_focus_lost)
        self.layout().search_field.return_pressed.connect(
            lambda: self._on_search_query_submitted(self.layout().search_field.text())
        )
        self.layout().search_field.shift_return_pressed.connect(
            lambda: self._on_search_query_submitted(
                self.layout().search_field.text(), always_create=True
            )
        )

        self.layout().search_field.holding_shift.connect(partial(self._on_shift_held))
        self.layout().search_field.index_updated.connect(partial(self._on_index_updated))

    def set_hint_icon(self, icon: bytes | None) -> None:
        self._hint_icon = icon
        if icon:
            field = self.layout().search_field
            self.layout().hint_icon_action.setIcon(
                svg_color_overlay(
                    icon,
                    theme_foreground_color(),
                    field.devicePixelRatioF(),
                    line_edit_icon_size(field),
                )
            )
        else:
            self.layout().hint_icon_action.setIcon(QPixmap())

    def _on_shift_held(self, held: bool) -> None:
        self._is_shift_held = held
        for i in range(0, self.layout().content_layout.count()):
            underlined_widget = self.layout().content_layout.itemAt(i).widget()  # pyright: ignore
            assert isinstance(underlined_widget, UnderlinedWidget)

            if held and i == self._selection_index:
                opacity_effect = QGraphicsOpacityEffect(self)
                opacity_effect.setOpacity(FADED_OPACITY)
                underlined_widget.widget.setGraphicsEffect(opacity_effect)
            elif (
                len(self._search_results) > i
                and _item_id(self._search_results[i]) not in self.added
            ):
                underlined_widget.widget.setGraphicsEffect(None)  # pyright: ignore[reportArgumentType]
        self._update_hint_icon()
        self.update()

    def _on_index_updated(self, delta: int) -> None:
        # Initialize the widget count (non-hidden)
        widget_count = 0
        for i in range(0, self.layout().content_layout.count()):
            widget = unwrap(self.layout().content_layout.itemAt(i).widget())  # pyright: ignore
            if not widget.isHidden():
                widget_count += 1
        if widget_count == 0:
            return

        # Update the index
        old_idx = self._selection_index
        max_idx = widget_count - 1
        if self._selection_index + delta < 0:
            # Can't move further left
            self._selection_index = 0
        elif self._selection_index + delta > max_idx:
            self._selection_index = max_idx
        else:
            self._selection_index = self._selection_index + delta

        # Don't update the UI if there's no index change
        if old_idx == self._selection_index:
            return

        # Draw the correct underline for the selected widget
        for i in range(0, widget_count):
            underlined_widget = self.layout().content_layout.itemAt(i).widget()  # pyright: ignore
            assert isinstance(underlined_widget, UnderlinedWidget)
            if i == self._selection_index:
                underlined_widget.toggle_underline(is_hidden=False)
                self.layout().scroll_area.ensureWidgetVisible(
                    underlined_widget, xmargin=16, ymargin=0
                )
            else:
                underlined_widget.toggle_underline(is_hidden=True)

        self._on_shift_held(self._is_shift_held)
        self._update_hint_icon()

    def _clear_search_query(self) -> None:
        self.layout().search_field.setText("")

    def _get_item_widget(self, index: int) -> QWidget:  # pyright: ignore[reportUnusedParameter]
        raise NotImplementedError()

    def _on_search_query_changed(self, query: str) -> None:
        self._update_items(query.strip())

    def _on_search_query_submitted(self, query: str, always_create: bool = False) -> None:
        # Focus search field if no query
        if not query.strip():
            self.done.emit("")
            return
        elif not self.isHidden():
            self.layout().search_field.setFocus()

        if not always_create and self._shown_search_id != self._search_id:
            self._submits_when_found = True
            return

        if always_create:
            self._on_item_create()
        elif self._search_results:
            self._on_item_chosen(self._search_results[self._selection_index])
        elif not self._app_settings.dont_create_items_on_enter:
            self._on_item_create()
        else:
            return

        self._clear_search_query()
        self._update_items()

    def _on_item_create(self) -> None:
        raise NotImplementedError()

    def _on_item_edit(self, item: T) -> None:  # pyright: ignore[reportUnusedParameter]
        raise NotImplementedError()

    def _on_item_chosen(self, item: T) -> None:  # pyright: ignore[reportUnusedParameter]
        raise NotImplementedError()

    def _is_selected_item_added(self) -> bool:
        return bool(
            len(self._search_results) > self._selection_index
            and _item_id(self._search_results[self._selection_index]) in self.added
        )

    def _has_query(self) -> bool:
        """Return whether the search field has text other than whitespace."""
        return bool(self.layout().search_field.text().strip())

    def _is_query_invalid(self) -> bool:
        """If the query is invalid, for example if "Item Creation on Enter" is toggled off."""
        return bool(
            self._app_settings.dont_create_items_on_enter
            and not self._is_shift_held
            and not self._search_results
            and self._has_query()
        )

    def _update_hint_icon(self) -> None:
        raise NotImplementedError()

    def _update_items(self, query: str | None = None) -> None:
        """Update the item list given a search query."""
        logger.info("[SuggestBox] Updating items...", limit=self._limit)
        self._submits_when_found = False
        self._search_id += 1
        search_id = self._search_id

        def search() -> None:
            if search_id != self._search_id:
                return
            try:
                items = self._search_items(query)
            except Exception as e:
                logger.error("[SuggestBox] Error searching items", query=query, error=e)
                return
            self._items_found.emit(search_id, items)

        self._search_pool.clear()
        self._search_pool.start(search)

    def _on_items_found(self, search_id: int, items: list[T]) -> None:
        if search_id != self._search_id:
            return
        self._shown_search_id = search_id
        self._selection_index = 0
        if self.layout().content_layout.count() > 0:
            self.layout().scroll_area.ensureWidgetVisible(
                self.layout().content_layout.itemAt(0).widget(),  # pyright: ignore
                xmargin=16,
                ymargin=0,
            )

        self._search_results = items
        logger.info("[SuggestBox] Search results", results=self._search_results)

        for i in range(0, self._limit):
            item: T | None = items[i] if i < len(items) else None
            self._set_item_widget(item=item, index=i)

        view = self.layout()
        view.set_suggestions_visible(not view.content_layout.isEmpty())
        self._update_hint_icon()
        self.update()

        if self._submits_when_found:
            self._submits_when_found = False
            self._on_search_query_submitted(self.layout().search_field.text())

    @override
    def paintEvent(self, event: QPaintEvent) -> None:
        view = self.layout()
        painter = QPainter(self)
        self._effect.paint_surface(painter, self.rect(), RADIUS, style=SurfaceStyle.DEBOSSED)
        if self._is_query_invalid():
            self._effect.paint_invalid_ring(painter, self.rect(), RADIUS)
        elif view.search_field.hasFocus():
            self._effect.paint_focus_ring(painter, self.rect(), RADIUS)
        painter.end()

    def _search_items(self, query: str | None) -> list[T]:  # pyright: ignore[reportUnusedParameter]
        raise NotImplementedError()

    def _set_item_widget(self, item: T | None, index: int) -> None:  # pyright: ignore[reportUnusedParameter]
        raise NotImplementedError()

    def _on_focus_lost(self, reason: Qt.FocusReason) -> None:
        if reason in {Qt.FocusReason.ActiveWindowFocusReason, Qt.FocusReason.PopupFocusReason}:
            return
        if not self._has_query():
            self.done.emit("")

    def _create_item_from_modal(self, edit_item_panel: ModalContent) -> None:  # pyright: ignore[reportUnusedParameter]
        raise NotImplementedError()

    def _edit_item(self, edit_item_panel: ModalContent) -> None:  # pyright: ignore[reportUnusedParameter]
        raise NotImplementedError()

    @override
    def changeEvent(self, event: QEvent) -> None:
        if event.type() == QEvent.Type.ThemeChange:
            self.set_hint_icon(self._hint_icon)
        super().changeEvent(event)

    @override
    def showEvent(self, event: QShowEvent) -> None:
        self._update_items()
        self._on_shift_held(held=False)
        self.layout().search_field.setDisabled(False)
        self._clear_search_query()
        self._keep_box_open_action.setChecked(self._app_settings.keep_suggest_boxes_open)
        self._dont_create_on_enter_action.setChecked(self._app_settings.dont_create_items_on_enter)
        self._invert_scroll_action.setChecked(self._app_settings.invert_suggest_box_scroll)
        self.layout().scroll_area.set_inverted(self._app_settings.invert_suggest_box_scroll)
        return super().showEvent(event)

    @override
    def layout(self) -> SuggestBoxView:
        return super().layout()  # pyright: ignore[reportReturnType]

    @override
    def mousePressEvent(self, event: QMouseEvent) -> None:
        self.layout().search_field.setFocus(Qt.FocusReason.MouseFocusReason)
        event.accept()

    @override
    def keyPressEvent(self, event: QtGui.QKeyEvent) -> None:
        # Enter follows the "Keep Open After Adding" setting
        if event.key() in {QtCore.Qt.Key.Key_Enter, QtCore.Qt.Key.Key_Return}:
            self.done.emit("*")
        # Escape always closes the box
        elif event.key() == QtCore.Qt.Key.Key_Escape:
            self.done.emit("")

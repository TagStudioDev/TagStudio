# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


from typing import override

from PySide6.QtCore import QEvent, QObject, QRect, QSize, Qt, Signal, SignalInstance
from PySide6.QtGui import (
    QAction,
    QColor,
    QEnterEvent,
    QFont,
    QFontMetrics,
    QIcon,
    QKeyEvent,
    QMouseEvent,
    QPainter,
    QPaintEvent,
)
from PySide6.QtWidgets import QGraphicsOpacityEffect, QSizePolicy, QWidget

from tagstudio.core.library.alchemy.models import TagColorGroup
from tagstudio.core.library.tag_cache import TagColor
from tagstudio.i18n.translations import Translations
from tagstudio.qt.helpers.escape_text import escape_text
from tagstudio.qt.resource_manager import ResourceManager
from tagstudio.qt.views.capsule_view import CapsuleView
from tagstudio.qt.views.styles.color_overlay import menu_icon
from tagstudio.qt.views.styles.stylesheets import (
    CAPSULE_FONT_SIZE,
    EDIT_ICON,
    FADED_OPACITY,
    RADIUS,
    TagShape,
    capsule_colors,
    pin_menu_icon,
    set_tabular_numbers,
)
from tagstudio.qt.views.styles.tag_icons import icon_shrink, paint_icon
from tagstudio.qt.views.styles.widget_effects import WidgetEffects

_DASHED_LINE_OPACITY = 0.4
_COUNT_OPACITY = 0.75
_SEPARATOR_OPACITY = 0.4


class Capsule(QWidget):
    """A generic tag-like widget used for tags, colors, field templates, etc."""

    on_add_to_others = Signal()
    on_click = Signal()
    on_context_menu = Signal()
    on_copy = Signal()
    on_delete = Signal()
    on_edit = Signal()
    on_exclude = Signal()
    on_pin = Signal(bool)
    on_remove = Signal()
    on_search = Signal()

    def __init__(
        self,
        has_add_to_others_button: bool = False,
        has_remove_button: bool = False,
        has_pin: bool = False,
        has_delete: bool = False,
        edit_label: str | None = None,
        search_label: str | None = None,
        copy_label: str | None = None,
        exclude_label: str | None = None,
        remove_label: str | None = None,
        is_tag: bool = False,
        is_stretched: bool = False,
        is_dashed: bool = False,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._color_group: TagColorGroup | TagColor | None = None
        self._colors = capsule_colors(None)
        self._effect = WidgetEffects()
        self._fade: QGraphicsOpacityEffect | None = None
        self._icon: bytes | None = None

        self._count_text: str | None = None
        self._count_font = QFont()
        self._count_font.setPixelSize(CAPSULE_FONT_SIZE)
        set_tabular_numbers(self._count_font)

        self._copy_label = copy_label
        self._edit_label = edit_label
        self._exclude_label = exclude_label
        self._remove_label = remove_label
        self._search_label = search_label

        self._has_add_to_others_button = has_add_to_others_button
        self._has_delete = has_delete
        self._has_pin = has_pin
        self.has_remove_button = has_remove_button

        self._is_clickable = True
        self._is_colorless = True
        self._is_dashed = is_dashed
        self._is_delete_enabled = True
        self._is_edit_enabled = True
        self._is_highlighted = False
        self._is_pill: bool | None = None
        self._is_pinned = False
        self._is_stretched = is_stretched
        self._is_tag = is_tag

        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Minimum)
        self.setLayout(CapsuleView())
        self.layout().button.setContextMenuPolicy(Qt.ContextMenuPolicy.ActionsContextMenu)

        self._connect_callbacks()
        self.set_color_group(None)

    def _connect_callbacks(self) -> None:
        view = self.layout()
        view.button.clicked.connect(self._on_button_clicked)
        view.button.installEventFilter(self)

    def _create_actions(self) -> None:
        """Create the context menu's actions."""
        button = self.layout().button
        for action in button.actions():
            button.removeAction(action)
            action.deleteLater()

        # TODO: Determine if the QIcon icons are acceptable on all platforms, or if we should use
        # our own custom icons. Or custom icons with fallbacks for people who really want that.
        if self._edit_label:
            edit_action = self._add_action(self._edit_label, self.on_edit)
            edit_action.setIcon(QIcon.fromTheme(EDIT_ICON))
            edit_action.setIconVisibleInMenu(True)
            edit_action.setEnabled(self._is_edit_enabled)
        if self._search_label:
            search_action = self._add_action(self._search_label, self.on_search)
            search_action.setIcon(QIcon.fromTheme(QIcon.ThemeIcon.SystemSearch))
            search_action.setIconVisibleInMenu(True)
        if self._copy_label or self._has_pin:
            self._add_separator()
        if self._copy_label:
            copy_action = self._add_action(self._copy_label, self.on_copy)
            copy_action.setIcon(QIcon.fromTheme(QIcon.ThemeIcon.EditCopy))
            copy_action.setIconVisibleInMenu(True)
        if self._has_pin:
            pin_action = QAction(Translations["tag.unpin" if self._is_pinned else "tag.pin"], self)
            pin_action.triggered.connect(lambda: self.on_pin.emit(not self._is_pinned))
            pin_action.setIcon(pin_menu_icon(self._is_pinned, self))
            pin_action.setIconVisibleInMenu(True)
            button.addAction(pin_action)
        if self._exclude_label or self._remove_label:
            self._add_separator()
        if self._exclude_label:
            exclude_action = self._add_action(self._exclude_label, self.on_exclude)
            exclude_action.setIcon(menu_icon(ResourceManager().eye_closed, self))
            exclude_action.setIconVisibleInMenu(True)
        if self._remove_label:
            remove_action = self._add_action(self._remove_label, self.on_remove)
            remove_action.setIcon(QIcon.fromTheme(QIcon.ThemeIcon.ListRemove))
            remove_action.setIconVisibleInMenu(True)
        if self._has_delete:
            self._add_separator()
            delete_action = self._add_action(
                Translations["generic.delete_from_library"], self.on_delete
            )
            delete_action.setIcon(QIcon.fromTheme(QIcon.ThemeIcon.EditDelete))
            delete_action.setIconVisibleInMenu(True)
            delete_action.setEnabled(self._is_delete_enabled)

    def _add_action(self, text: str, signal: SignalInstance) -> QAction:
        action = QAction(text, self)
        action.triggered.connect(signal.emit)
        self.layout().button.addAction(action)
        return action

    def _add_separator(self) -> None:
        button = self.layout().button
        if button.actions():
            separator = QAction(self)
            separator.setSeparator(True)
            button.addAction(separator)

    def _on_button_clicked(self) -> None:
        if self._is_clickable:
            self.on_click.emit()

    @override
    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if event.type() == QEvent.Type.ContextMenu:
            self.on_context_menu.emit()
            self._create_actions()
        if (
            isinstance(event, QKeyEvent)
            and event.type() == QEvent.Type.KeyPress
            and event.key() in {Qt.Key.Key_Return, Qt.Key.Key_Enter}
        ):
            self._on_button_clicked()
            return True
        if (
            not self._is_clickable
            and isinstance(event, QMouseEvent)
            and event.button() == Qt.MouseButton.LeftButton
        ):
            return True
        return super().eventFilter(watched, event)

    def set_clickable(self, clickable: bool) -> None:
        self._is_clickable = clickable
        if self._fade is None and not clickable:
            self._fade = QGraphicsOpacityEffect(self)
            self._fade.setOpacity(FADED_OPACITY)
            self.setGraphicsEffect(self._fade)
        if self._fade is not None:
            self._fade.setEnabled(not clickable)
        self.setCursor(
            Qt.CursorShape.PointingHandCursor if clickable else Qt.CursorShape.ArrowCursor
        )

    def set_highlighted(self, is_highlighted: bool) -> None:
        if is_highlighted != self._is_highlighted:
            self._is_highlighted = is_highlighted
            self.update()

    def set_pinned(self, is_pinned: bool) -> None:
        """Show whether the capsule item is pinned in the Pin/Unpin action."""
        self._is_pinned = is_pinned

    def set_is_tag(self, is_tag: bool) -> None:
        self._is_tag = is_tag
        self.restyle()

    def set_is_pill(self, is_pill: bool) -> None:
        self._is_pill = is_pill
        self.restyle()

    def set_edit_enabled(self, enabled: bool) -> None:
        self._is_edit_enabled = enabled

    def set_delete_enabled(self, enabled: bool) -> None:
        self._is_delete_enabled = enabled

    def set_text(self, text: str) -> None:
        self.layout().button.setText(escape_text(text))

    def set_count(self, count: int | None, total: int) -> None:
        """Show a count out of a total to the right of the capsule text, or no count if `None`."""
        count_text = None
        if count is not None:
            count_text = Translations.format(
                "generic.count_of_total", count=f"{count:,}", total=f"{total:,}"
            )
        if count_text != self._count_text:
            self._count_text = count_text
            self.restyle()

    def set_color_group(self, color_group: TagColorGroup | TagColor | None) -> None:
        """Set the colors from a tag color group, or the default tag colors if `None`."""
        self._color_group = color_group
        self._colors = capsule_colors(color_group)
        self._is_colorless = color_group is None
        self.restyle()

    def set_icon(self, icon: bytes | None) -> None:
        """Show an SVG icon left of the text."""
        if icon != self._icon:
            self._icon = icon
            self.restyle()

    def restyle(self) -> None:
        """Style the capsule with its colors, icon, and shape."""
        shrink = None
        if self._icon is not None:
            shrink = icon_shrink(self._icon, CapsuleView.HEIGHT, self._radius())
        count_width = None
        if self._count_text is not None:
            count_width = QFontMetrics(self._count_font).horizontalAdvance(self._count_text)
        self.layout().set_style(
            *self._colors,
            is_pill=self._is_pill_shaped(),
            icon_shrink=shrink,
            is_stretched=self._is_stretched,
            count_width=count_width,
        )
        self.update()

    def _is_pill_shaped(self) -> bool:
        # NOTE: Only tag capsules follow the pill-shaped tag setting
        is_pill = TagShape.is_pill if self._is_pill is None else self._is_pill
        return self._is_tag and is_pill

    def _radius(self) -> float:
        return CapsuleView.HEIGHT // 2 if self._is_pill_shaped() else RADIUS

    @override
    def paintEvent(self, event: QPaintEvent) -> None:
        # Paints the body under the button, and the button only draws the text
        primary, border, highlight, text = self._colors
        button = self.layout().button
        rect = button.geometry()
        radius = self._radius()

        painter = QPainter(self)
        is_down = self._is_clickable and button.isDown()
        is_hovered = self._is_clickable and button.underMouse()
        if self._is_dashed:
            fill = highlight if is_down else primary if is_hovered else None
            line = QColor(text)
            line.setAlphaF(1.0 if is_down or is_hovered else _DASHED_LINE_OPACITY)
            self._effect.paint_dashed_capsule(painter, rect, radius, fill, line)
        else:
            self._effect.paint_capsule(
                painter,
                rect,
                radius,
                primary,
                border,
                highlight,
                is_down=is_down,
                is_hovered=is_hovered,
                is_colorless=self._is_colorless,
            )
        view = self.layout()
        if self._icon is not None and (view.remove_button is None or view.remove_button.isHidden()):
            icon_slot = QRect(rect.topLeft(), QSize(view.HEIGHT, view.HEIGHT))
            icon_color = primary if is_down else text
            paint_icon(painter, icon_slot, radius, self._icon, icon_color)
        count_rect = view.count_rect()
        separator_rect = view.separator_rect()
        if (
            count_rect is not None
            and separator_rect is not None
            and self._count_text is not None
            and (view.add_to_others_button is None or view.add_to_others_button.isHidden())
        ):
            count_rect.translate(rect.topLeft())
            separator_rect.translate(rect.topLeft())
            count_color = QColor(primary if is_down else text)
            separator_color = QColor(count_color)
            count_color.setAlphaF(_COUNT_OPACITY)
            painter.setPen(count_color)
            painter.setFont(self._count_font)
            painter.drawText(
                count_rect,
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                self._count_text,
            )
            separator_color.setAlphaF(_SEPARATOR_OPACITY)
            painter.fillRect(separator_rect, separator_color)
        if self._is_highlighted or (
            button.hasFocus()
            and self.window().testAttribute(Qt.WidgetAttribute.WA_KeyboardFocusChange)
        ):
            self._effect.paint_focus_ring(painter, rect, radius)
        painter.end()

    @override
    def layout(self) -> CapsuleView:
        layout = super().layout()
        assert isinstance(layout, CapsuleView)
        return layout

    @override
    def changeEvent(self, event: QEvent) -> None:
        if event.type() == QEvent.Type.ThemeChange:
            self.set_color_group(self._color_group)
        super().changeEvent(event)

    @override
    def enterEvent(self, event: QEnterEvent) -> None:
        view = self.layout()
        has_new_button = False
        if self._has_add_to_others_button and self._count_text is not None:
            add_to_others_button = view.add_to_others_button
            if add_to_others_button is None:
                add_to_others_button = view.create_add_to_others_button()
                add_to_others_button.clicked.connect(self.on_add_to_others.emit)
                has_new_button = True
            add_to_others_button.setHidden(False)
        if self.has_remove_button:
            remove_button = view.remove_button
            if remove_button is None:
                remove_button = view.create_remove_button()
                remove_button.clicked.connect(self.on_remove.emit)
                has_new_button = True
            remove_button.setHidden(False)
        if has_new_button:
            self.restyle()
        self.update()
        return super().enterEvent(event)

    @override
    def leaveEvent(self, event: QEvent) -> None:
        view = self.layout()
        if view.add_to_others_button is not None:
            view.add_to_others_button.setHidden(True)
        if view.remove_button is not None:
            view.remove_button.setHidden(True)
        self.update()
        return super().leaveEvent(event)

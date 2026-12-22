# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


import math
from pathlib import Path
from typing import TYPE_CHECKING, override

import structlog
from PySide6.QtCore import (
    QAbstractAnimation,
    QEvent,
    QMimeData,
    QPoint,
    QRect,
    QRectF,
    QSignalBlocker,
    Qt,
    QUrl,
    QVariantAnimation,
)
from PySide6.QtGui import (
    QBrush,
    QColor,
    QContextMenuEvent,
    QDrag,
    QEnterEvent,
    QGuiApplication,
    QMouseEvent,
    QPainter,
    QPaintEvent,
    QPen,
    QPixmap,
    QTransform,
)
from PySide6.QtWidgets import QApplication, QWidget

from tagstudio.core.library.alchemy.enums import ItemType
from tagstudio.core.library.alchemy.library import Library
from tagstudio.core.library.library_settings import ShowLabelOption
from tagstudio.core.media_types import MediaTypes
from tagstudio.core.query_lang.file_groups import SEARCH
from tagstudio.core.utils.decompression import get_display_ext
from tagstudio.core.utils.normalization import path_on_disk
from tagstudio.core.utils.str_formatting import format_duration
from tagstudio.core.utils.types import unwrap
from tagstudio.i18n.platform_strings import move_to_trash_str
from tagstudio.previews.media_probe import is_always_video
from tagstudio.qt.views.item_thumb_view import ItemThumbView
from tagstudio.qt.views.styles.palette import Palette
from tagstudio.qt.views.styles.stylesheets import (
    OUTLINE_WIDTH,
    RADIUS,
    boxed_label_style,
    item_thumb_faded_select_color,
    item_thumb_filename_style,
    item_thumb_hover_color,
)
from tagstudio.qt.views.styles.widget_effects import WidgetEffects, rounded_rect_path

if TYPE_CHECKING:
    from tagstudio.core.library.alchemy.models import Entry
    from tagstudio.qt.qt_driver import QtDriver

logger = structlog.get_logger(__name__)


class ItemThumb(QWidget):
    """The thumbnail widget for a library item (Entry, Entry Group, etc.)."""

    _FADE_IN_MS = 75  # Fade in time for thumbnails from the loading image

    def __init__(
        self,
        mode: ItemType | None,
        library: Library,
        driver: QtDriver,
        thumb_size: tuple[int, int],
        show_filename_label: bool = False,
    ):
        super().__init__()
        self._driver = driver
        self._lib = library
        self._effect = WidgetEffects()

        self._set_theme_colors()

        self._fade = QVariantAnimation(self)
        self._fade.setDuration(self._FADE_IN_MS)
        self._fade.setStartValue(0.0)
        self._fade.setEndValue(1.0)
        self._fade_from_brush: QBrush | None = None
        self._image_hovered: bool = False
        self._image_brush: QBrush | None = None
        self._decorated_image: QPixmap | None = None
        self._decorated_image_key: tuple[float, bool] | None = None
        self._has_duration: bool = False
        self._item_path: Path | None = None
        self._mode: ItemType | None = mode
        self._press_pos: QPoint | None = None
        self._select_on_release: bool = False
        self._selected: bool = False
        self._show_filename_label: bool = show_filename_label
        self._thumb_size: tuple[int, int] = thumb_size
        self.item_id: int = -1
        self.rendered_path: Path | None = None

        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.setFixedSize(*thumb_size)
        self.setLayout(ItemThumbView(driver.entry_state.badge_tag_ids))
        view = self.layout()
        self.addActions(
            [
                view.open_file_action,
                view.show_in_file_manager_action,
                view.delete_separator,
                view.delete_action,
            ]
        )
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.ActionsContextMenu)
        self._connect_callbacks()
        self.set_filename_visibility(show_filename_label)
        self.set_mode(mode)

    @override
    def layout(self) -> ItemThumbView:
        return super().layout()  # pyright: ignore[reportReturnType]

    def _connect_callbacks(self) -> None:
        view = self.layout()
        view.open_file_action.triggered.connect(self._open_file)
        view.show_in_file_manager_action.triggered.connect(self._show_in_file_manager)
        view.delete_action.triggered.connect(self._on_delete)
        self._fade.valueChanged.connect(lambda _: self.update())
        for tag_id, badge in view.badges.items():
            badge.stateChanged.connect(lambda _, t=tag_id: self._on_badge_check(t))

    def _open_file(self) -> None:
        if self._item_path is not None:
            self._driver.file_opener.open_file(self._item_path)

    def _show_in_file_manager(self) -> None:
        if self._item_path is not None:
            self._driver.file_opener.show_in_file_manager(self._item_path)

    def _on_delete(self) -> None:
        if self.item_id != -1 and self._item_path is not None:
            self._driver.delete_files_callback(self._item_path, self.item_id)

    def _toggle_item_selection(self) -> None:
        modifiers = QGuiApplication.keyboardModifiers()
        self._driver.selection.toggle_item_selection(
            self.item_id,
            append=bool(modifiers & Qt.KeyboardModifier.ControlModifier),
            bridge=bool(modifiers & Qt.KeyboardModifier.ShiftModifier),
        )

    def _image_rect(self) -> QRect:
        return QRect(0, 0, *self._thumb_size)

    def _set_image_hovered(self, hovered: bool) -> None:
        if hovered == self._image_hovered:
            return
        self._image_hovered = hovered
        self._show_check_badges(show=hovered)
        self.update_extension_visibility()
        self.update_duration_visibility()
        if hovered:
            self.setCursor(Qt.CursorShape.PointingHandCursor)
        else:
            self.unsetCursor()
        self.update()

    def set_mode(self, mode: ItemType | None) -> None:
        view = self.layout()
        if mode is None:
            self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, on=True)
            self._set_image_hovered(hovered=False)
        elif mode == ItemType.ENTRY:
            self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, on=False)
            view.badge_container.setHidden(False)
            # Count Label depends on file extension (video length, word count)
            view.item_type_icon.setHidden(True)
            view.count_label.setStyleSheet(boxed_label_style())
            view.count_label.setHidden(True)
            view.ext_label.setHidden(True)
        elif mode == ItemType.ENTRY_GROUP:
            self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, on=False)
            view.badge_container.setHidden(True)
            view.ext_label.setHidden(True)
            view.count_label.setStyleSheet(boxed_label_style(is_large=True))
            view.count_label.setHidden(False)
            view.item_type_icon.setHidden(False)
        self._mode = mode
        self.update()

    def set_extension(self, filename: Path) -> None:
        ext = get_display_ext(filename)
        if ext and ext.startswith(".") is False:
            ext = "." + ext
        self.layout().ext_label.setText(ext.upper()[1:] or filename.stem.upper())

        self._has_duration = False
        # NOTE: .hevc files don't have a duration
        if (is_always_video(ext) and ext != ".hevc") or MediaTypes.contains("audio", ext, SEARCH):
            self._has_duration = True

        self.update_extension_visibility()
        self.update_duration_visibility()
        self._apply_label_sizes()

    def update_extension_visibility(self) -> None:
        if self._mode != ItemType.ENTRY:
            return
        ext_label = self.layout().ext_label
        is_shown = self._is_label_shown(self._driver.lib.settings.show_extensions)
        ext_label.setHidden(not ext_label.text() or not is_shown)

    def update_duration_visibility(self) -> None:
        if self._mode != ItemType.ENTRY:
            return
        is_shown = self._is_label_shown(self._driver.lib.settings.show_durations)
        self.layout().count_label.setHidden(not self._has_duration or not is_shown)

    def _is_label_shown(self, option: ShowLabelOption) -> bool:
        """Read a `ShowLabelOption` and hover state to determine if a label should be shown."""
        return option == ShowLabelOption.ALWAYS or (
            option == ShowLabelOption.ON_HOVER and self._image_hovered
        )

    def set_count(self, count: str) -> None:
        view = self.layout()
        if count:
            view.count_label.setHidden(False)
            view.count_label.setText(count)
        else:
            if self._mode == ItemType.ENTRY:
                view.ext_label.setHidden(True)
                view.count_label.setHidden(True)
        self._apply_label_sizes()

    def set_duration(self, duration: float | None) -> None:
        """Show a media duration on the count label, or "-:--" while it's unknown."""
        count_label = self.layout().count_label
        if duration is None:
            count_label.setText("-:--")
        else:
            count_label.setText(format_duration(duration))
            self._has_duration = True
        self.update_duration_visibility()
        self._apply_label_sizes()

    def _set_theme_colors(self) -> None:
        """Set the hover and selection colors for the current theme."""
        self._hover_color = item_thumb_hover_color()
        self._select_color = Palette.accent_alt()
        self._select_color_faded = item_thumb_faded_select_color()

    def set_filename_text(self, filename: Path):
        self.layout().file_label.setText(str(filename.name))
        self._apply_filename_style()
        self._apply_label_sizes()

    def _apply_filename_style(self) -> None:
        """Style the filename label as a blank placeholder while it's loading."""
        file_label = self.layout().file_label
        is_placeholder = not file_label.text() and self.rendered_path == Path()
        style = item_thumb_filename_style(is_selected=self._selected, is_placeholder=is_placeholder)
        if style != file_label.styleSheet():
            file_label.setStyleSheet(style)
        file_label.setMinimumWidth(self._thumb_size[0] if is_placeholder else 0)

    def _apply_label_sizes(self) -> None:
        self.layout().activate()

    def set_filename_visibility(self, set_visible: bool):
        """Toggle the visibility of the filename label.

        Args:
            set_visible (bool): Show the filename, true or false.
        """
        file_label = self.layout().file_label
        if set_visible:
            if file_label.isHidden():
                file_label.setHidden(False)
            self.setFixedHeight(
                self._thumb_size[1]
                + ItemThumbView.FILE_LABEL_SPACING
                + file_label.sizeHint().height()
            )
        else:
            file_label.setHidden(True)
            self.setFixedHeight(self._thumb_size[1])
        self._show_filename_label = set_visible

    def set_selected(self, value: bool) -> None:
        if value != self._selected:
            self._selected = value
            self._apply_filename_style()
            self.update()

    def set_thumb_size(self, size: int) -> None:
        self._thumb_size = (size, size)
        self.setFixedSize(size, size)
        if self._image_brush is not None:
            self._image_brush = self._scaled_image_brush(self._image_brush.texture())
            self._decorated_image = None
            self._set_badge_underlays()
        self._apply_filename_style()
        self.set_filename_visibility(self._show_filename_label)
        self.update()

    def set_image(self, image: QPixmap, file_path: Path) -> None:
        if self.rendered_path == Path() and file_path != Path():
            self._fade_from_brush = self._image_brush
            self._fade.start()
        else:
            self._fade.stop()
        self._image_brush = self._scaled_image_brush(image)
        self._decorated_image = None
        self._set_badge_underlays()
        self.rendered_path = file_path
        self._apply_filename_style()
        self.update()

    def _scaled_image_brush(self, image: QPixmap) -> QBrush:
        """A brush that paints an image scaled to the thumbnail size."""
        image_size = image.deviceIndependentSize()
        brush = QBrush(image)
        brush.setTransform(
            QTransform.fromScale(
                self._thumb_size[0] / image_size.width(), self._thumb_size[1] / image_size.height()
            )
        )
        return brush

    def clear_image(self) -> None:
        self._fade.stop()
        self._image_brush = None
        self._decorated_image = None
        self._set_badge_underlays()
        self.rendered_path = None
        self._apply_filename_style()
        self.update()

    def set_item(self, entry: Entry):
        self.set_item_id(entry.id)
        self._item_path = unwrap(self._lib.library_dir) / entry.path

    def set_item_id(self, item_id: int):
        self.item_id = item_id
        self._item_path = None

    def _set_badge_underlays(self) -> None:
        for badge in self.layout().badges.values():
            badge.set_underlay(self._image_brush, self)

    def update_badge_tag(self, tag_id: int) -> None:
        """Update the current name and color of a badge's tag."""
        self.layout().badges[tag_id].set_tag(self._lib.get_cached_tag(tag_id))

    def assign_badge(self, tag_id: int, value: bool) -> None:
        badge = self.layout().badges[tag_id]
        self.update_badge_tag(tag_id)
        if badge.isChecked() != value:
            with QSignalBlocker(badge):
                badge.setChecked(value)
            badge.setHidden(not value)

    def _show_check_badges(self, show: bool):
        if self._mode != ItemType.TAG_GROUP:
            for badge in self.layout().badges.values():
                badge.setHidden(not (show or badge.isChecked()))

    def _on_badge_check(self, tag_id: int):
        selected = self._driver.selection.selected
        entry_ids = selected if self.item_id in selected else [self.item_id]
        if self.layout().badges[tag_id].isChecked():
            self._driver.entry_state.add_tags(entry_ids, tag_id)
            self._driver.tag_lists_state.add_recent_tags([tag_id])
        else:
            self._driver.entry_state.remove_tags(entry_ids, tag_id)

    def _start_drag(self) -> None:
        drag = QDrag(self._driver)
        mimedata = QMimeData()
        selected_ids = self._driver.selection.selected
        library_dir = self._lib.library_dir
        if not library_dir:
            return

        urls: dict[int, QUrl] = {
            entry.id: QUrl.fromLocalFile(path_on_disk(library_dir / entry.path))
            for entry in self._lib.get_file_entry_tuples(selected_ids)
        }
        # Reorder the rows given from the library back into the selection order
        paths: list[QUrl] = [urls[entry_id] for entry_id in selected_ids if entry_id in urls]

        mimedata.setUrls(paths)
        drag.setMimeData(mimedata)
        drag.exec(Qt.DropAction.CopyAction)
        logger.info("[ItemThumb] Dragging Files:", entry_count=len(selected_ids))

    @override
    def paintEvent(self, event: QPaintEvent) -> None:
        if self._mode is None:
            return

        painter = QPainter(self)
        if self._image_brush is not None:
            if (
                self._fade_from_brush is not None
                and self._fade.state() == QAbstractAnimation.State.Running
            ):
                self._effect.paint_image(painter, self._image_rect(), RADIUS, self._fade_from_brush)
                painter.setOpacity(float(self._fade.currentValue()))
            painter.drawPixmap(0, 0, self._decorated_image_pixmap(self._image_brush))
            painter.setOpacity(1)

        if self._image_hovered or self._selected:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            inset = OUTLINE_WIDTH / 2
            outline = rounded_rect_path(
                QRectF(self._image_rect()).adjusted(inset, inset, -inset, -inset), RADIUS - inset
            )

            color: QColor = self._hover_color
            if self._selected:
                painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_HardLight)
                painter.setPen(QPen(self._select_color_faded, OUTLINE_WIDTH))
                painter.setBrush(self._select_color_faded)
                painter.drawPath(outline)
                if not self._image_hovered:
                    color = self._select_color
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
            painter.setPen(QPen(color, OUTLINE_WIDTH))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawPath(outline)

        painter.end()

    def _decorated_image_pixmap(self, image_brush: QBrush) -> QPixmap:
        """The image painted with its decorations."""
        pixel_ratio = self.devicePixelRatioF()
        is_dark = QGuiApplication.styleHints().colorScheme() is Qt.ColorScheme.Dark
        key = (pixel_ratio, is_dark)
        if self._decorated_image is None or self._decorated_image_key != key:
            width, height = self._thumb_size
            pixmap = QPixmap(math.ceil(width * pixel_ratio), math.ceil(height * pixel_ratio))
            pixmap.setDevicePixelRatio(pixel_ratio)
            pixmap.fill(Qt.GlobalColor.transparent)
            painter = QPainter(pixmap)
            self._effect.paint_image(painter, self._image_rect(), RADIUS, image_brush)
            painter.end()
            self._decorated_image = pixmap
            self._decorated_image_key = key
        return self._decorated_image

    @override
    def changeEvent(self, event: QEvent) -> None:
        if event.type() == QEvent.Type.ThemeChange:
            self._set_theme_colors()
            self._apply_filename_style()
            self.update()
        super().changeEvent(event)

    @override
    def enterEvent(self, event: QEnterEvent) -> None:
        self._set_image_hovered(self._image_rect().contains(event.position().toPoint()))
        return super().enterEvent(event)

    @override
    def leaveEvent(self, event: QEvent) -> None:
        self._set_image_hovered(hovered=False)
        return super().leaveEvent(event)

    @override
    def mousePressEvent(self, event: QMouseEvent) -> None:
        pos = event.position().toPoint()
        if event.button() != Qt.MouseButton.LeftButton or not self._image_rect().contains(pos):
            return super().mousePressEvent(event)

        self._press_pos = pos
        ctrl = bool(QGuiApplication.keyboardModifiers() & Qt.KeyboardModifier.ControlModifier)
        self._select_on_release = False
        if ctrl or not self._selected:
            self._toggle_item_selection()
        elif len(self._driver.selection.selected) > 1:
            # Wait for release so clicking a selected item can still drag the existing selection
            self._select_on_release = True

    @override
    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() != Qt.MouseButton.LeftButton or self._press_pos is None:
            return super().mouseReleaseEvent(event)

        self._press_pos = None
        if self._select_on_release and self._image_rect().contains(event.position().toPoint()):
            self._toggle_item_selection()

    @override
    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        if (
            event.button() != Qt.MouseButton.LeftButton
            or self._item_path is None
            or not self._image_rect().contains(event.position().toPoint())
        ):
            return super().mouseDoubleClickEvent(event)

        self._open_file()

    @override
    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        pos = event.position().toPoint()
        self._set_image_hovered(self._image_rect().contains(pos))
        if self._press_pos is None or event.buttons() != Qt.MouseButton.LeftButton:
            return super().mouseMoveEvent(event)
        if (pos - self._press_pos).manhattanLength() < QApplication.startDragDistance():
            return

        self._press_pos = None
        self._start_drag()

    @override
    def event(self, event: QEvent) -> bool:
        if isinstance(event, QContextMenuEvent):
            if self._item_path is None or not self._image_rect().contains(event.pos()):
                event.ignore()
                return False
            if not self._selected:
                self._driver.selection.toggle_item_selection(
                    self.item_id, append=False, bridge=False
                )
            self.layout().delete_action.setText(
                move_to_trash_str(len(self._driver.selection.selected))
            )
        return super().event(event)

# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


import io
import math
import time
from collections.abc import Callable
from enum import Enum, auto
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING, override

import OpenEXR
import rawpy
import structlog
from PIL import Image, UnidentifiedImageError
from PIL.Image import DecompressionBombError
from PySide6.QtCore import (
    QBuffer,
    QByteArray,
    QEvent,
    QMimeData,
    QObject,
    QPoint,
    QRectF,
    QSize,
    Qt,
    QThreadPool,
    QUrl,
    Signal,
)
from PySide6.QtGui import (
    QBrush,
    QColor,
    QDrag,
    QGuiApplication,
    QMouseEvent,
    QMovie,
    QPainter,
    QPixmap,
    QResizeEvent,
)
from PySide6.QtMultimedia import QMediaPlayer
from PySide6.QtWidgets import QApplication, QWidget
from rawpy import LibRawFileUnsupportedError, LibRawIOError  # pyright: ignore

from tagstudio.core.media_types import MediaTypes
from tagstudio.core.query_lang.file_groups import SEARCH
from tagstudio.core.utils.decompression import decompressed
from tagstudio.core.utils.normalization import path_on_disk
from tagstudio.core.utils.types import unwrap
from tagstudio.previews.media_probe import (
    get_duration,
    get_video_size,
    has_audio_stream,
    is_always_video,
    is_readable_video,
    is_transport_stream,
)
from tagstudio.qt.controllers.file_attributes import FileAttributeData
from tagstudio.qt.mixed.media_player import MediaPlayer
from tagstudio.qt.qt_file_renderer import QtFileRenderer, paint_fallback_icon_border
from tagstudio.qt.views.preview_thumb_view import PreviewThumbView
from tagstudio.qt.views.styles.stylesheets import RADIUS

if TYPE_CHECKING:
    from tagstudio.qt.qt_driver import QtDriver

logger = structlog.get_logger(__name__)
Image.MAX_IMAGE_PIXELS = None

_THUMB_SIZE_FACTOR = 2


class _PreviewType(Enum):
    """Enum for which of the Inspector's stacked pages should be displayed for a file."""

    ANIMATED = auto()
    AUDIO = auto()
    IMAGE = auto()
    TEXT = auto()
    VIDEO = auto()


class PreviewThumb(QWidget):
    """The file preview thumbnail widget."""

    _animation_loaded = Signal(Path, object)
    _video_probed = Signal(Path, object, object)
    aspect_ratio_changed = Signal()
    stats_updated = Signal(Path, FileAttributeData)

    def __init__(self, driver: QtDriver):
        super().__init__()
        self._driver = driver
        self._file_renderer = QtFileRenderer(driver.lib)
        self._render_pool = QThreadPool(self)
        self._render_pool.setMaxThreadCount(1)

        self._animation_buffer: QBuffer = QBuffer()
        self._animation_size: QSize = QSize()
        self._current_file: Path | None = None
        self._entry_id: int | None = None
        self._press_pos: QPoint | None = None
        self._date_modified: float | None = None
        self._image_ratio: float = 1.0
        self._preview_size: tuple[int, int] = PreviewThumbView.MINIMUM_SIZE
        self._render_timestamp: float = 0.0
        self._rendered_res: tuple[int, int] = (0, 0)
        self._should_render_on_resize: bool = False
        self._source_pixmap: QPixmap = QPixmap()
        self._border_color: QColor | None = None
        self._is_loading = False

        self.setMinimumSize(*self._preview_size)
        self.setLayout(PreviewThumbView(driver))
        self._connect_callbacks()

        self.hide_preview()

    @override
    def layout(self) -> PreviewThumbView:
        return super().layout()  # pyright: ignore[reportReturnType]

    def _connect_callbacks(self) -> None:
        view = self.layout()
        view.open_file_action.triggered.connect(self._open_file_action_callback)
        view.show_in_file_manager_action.triggered.connect(
            self._show_in_file_manager_action_callback
        )
        view.jump_to_selection_action.triggered.connect(self._jump_to_selection_action_callback)
        view.copy_filename_action.triggered.connect(self._copy_filename_action_callback)
        view.copy_path_action.triggered.connect(self._copy_path_action_callback)
        view.delete_action.triggered.connect(self._delete_action_callback)
        view.button_wrapper.installEventFilter(self)
        view.preview_animation.installEventFilter(self)
        view.media_player.drag_started.connect(self._start_drag)
        view.media_player.double_clicked.connect(self._open_file_action_callback)

        view.media_player.player.errorOccurred.connect(self._media_player_error_callback)
        # Need to watch for this to resize the player appropriately.
        view.media_player.player.hasVideoChanged.connect(self._media_player_video_changed_callback)

        self._file_renderer.updated.connect(self._file_renderer_updated_callback)
        self._animation_loaded.connect(self._animation_loaded_callback)
        self._video_probed.connect(self._video_probed_callback)

    def _open_file_action_callback(self) -> None:
        if self._current_file:
            self._driver.file_opener.open_file(self._current_file)

    def _show_in_file_manager_action_callback(self) -> None:
        if self._current_file:
            self._driver.file_opener.show_in_file_manager(self._current_file)

    def _jump_to_selection_action_callback(self) -> None:
        if self._entry_id is not None:
            self._driver.main_window.thumb_grid.jump_to_entry(self._entry_id)

    def _copy_filename_action_callback(self) -> None:
        if self._current_file:
            QGuiApplication.clipboard().setText(path_on_disk(self._current_file).name)

    def _copy_path_action_callback(self) -> None:
        if self._current_file:
            QGuiApplication.clipboard().setText(str(path_on_disk(self._current_file)))

    def _delete_action_callback(self) -> None:
        if self._current_file:
            self._driver.delete_files_callback(self._current_file)

    def _media_player_video_changed_callback(self) -> None:
        self._update_image_size((self.size().width(), self.size().height()))

    def _media_player_error_callback(self, _error: QMediaPlayer.Error, _message: str) -> None:
        """Callback that fires when the media player encounters an error and can't play.

        Used to display a fallback image for videos if they can't play.
        """
        filepath = self.layout().media_player.filepath
        if (
            filepath is not None
            and filepath == self._current_file
            and MediaTypes.contains("video", filepath.suffix.lower(), SEARCH)
        ):
            self._display_image(filepath, is_new_file=True)

    def _video_probed_callback(
        self, filepath: Path, preview: _PreviewType | None, stats: FileAttributeData | None
    ) -> None:
        """Callback that fires once a video's probe results are back."""
        if filepath != self._current_file and path_on_disk(filepath) != self._current_file:
            return

        if preview == _PreviewType.VIDEO and stats is not None:
            # Display the video's size and duration
            if stats.width and stats.height:
                self._set_image_ratio(stats.width / stats.height)
                self._update_image_size((self.size().width(), self.size().height()))
            self.stats_updated.emit(filepath, stats)
        elif preview == _PreviewType.AUDIO:
            # Display the album art/waveform and duration
            self._display_audio(path_on_disk(filepath), is_new_file=True, start_player=False)
        else:
            self._display_image(path_on_disk(filepath), is_new_file=True)

    def _animation_loaded_callback(
        self, filepath: Path, data: tuple[bytes, tuple[int, int]] | None
    ) -> None:
        if filepath != self._current_file:
            return

        if not (data and self._play_animation(*data)):
            self._display_image(filepath, is_new_file=False)

    def _file_renderer_updated_callback(
        self,
        timestamp: float,
        img: QPixmap,
        path: Path,
        border_color: QColor | None,
        is_loading: bool,
    ) -> None:
        if path != self._current_file or timestamp < self._render_timestamp:
            return

        self._source_pixmap = img
        self._border_color = border_color
        self._is_loading = is_loading
        if not is_loading:
            self._set_image_ratio(img.width() / img.height())
        self._update_image_size((self.size().width(), self.size().height()), refresh_icon=True)

    def _set_image_ratio(self, ratio: float) -> None:
        if ratio != self._image_ratio:
            self._image_ratio = ratio
            self.aspect_ratio_changed.emit()

    def _update_icon(self) -> None:
        button = self.layout().button_wrapper
        if self._source_pixmap.isNull():
            button.setIcon(self._source_pixmap)
            return

        ratio = self.devicePixelRatio()
        if self._is_loading:
            button.setIcon(self._centered_loading_icon(button.iconSize(), ratio))
            return
        scaled = self._source_pixmap.scaled(
            button.iconSize() * ratio,
            Qt.AspectRatioMode.IgnoreAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        scaled.setDevicePixelRatio(1)
        pixmap = QPixmap(scaled.size())
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(scaled))
        painter.drawRoundedRect(QRectF(pixmap.rect()), RADIUS * ratio, RADIUS * ratio)
        if self._border_color is not None:
            paint_fallback_icon_border(painter, QRectF(pixmap.rect()), self._border_color, ratio)
        painter.end()
        pixmap.setDevicePixelRatio(ratio)
        button.setIcon(pixmap)

    def _centered_loading_icon(self, size: QSize, ratio: float) -> QPixmap:
        """The loading graphic as a square in the middle of the preview area."""
        pixmap = QPixmap(size * ratio)
        pixmap.fill(Qt.GlobalColor.transparent)
        side = min(pixmap.width(), pixmap.height())
        icon = self._source_pixmap.scaled(
            side,
            side,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        icon.setDevicePixelRatio(1)
        painter = QPainter(pixmap)
        painter.drawPixmap(
            (pixmap.width() - icon.width()) // 2, (pixmap.height() - icon.height()) // 2, icon
        )
        painter.end()
        pixmap.setDevicePixelRatio(ratio)
        return pixmap

    def _update_image_size(self, size: tuple[int, int], refresh_icon: bool = False) -> None:
        view = self.layout()
        scaled_width: float = size[0]
        scaled_height: float = size[1]
        # Landscape
        if self._image_ratio > 1:
            scaled_height = round(size[0] / self._image_ratio)
        # Portrait
        elif self._image_ratio <= 1:
            scaled_width = round(size[1] * self._image_ratio)

        if scaled_width > size[0]:
            scaled_height = scaled_height * (size[0] / scaled_width)
            scaled_width = size[0]
        elif scaled_height > size[1]:
            scaled_width = scaled_width * (size[1] / scaled_height)
            scaled_height = size[1]

        scaled_size = QSize(int(scaled_width), int(scaled_height))

        self._preview_size = (int(scaled_width), int(scaled_height))
        view.button_wrapper.setMaximumSize(scaled_size)
        view.button_wrapper.setMinimumSize(scaled_size)
        if refresh_icon or view.button_wrapper.iconSize() != scaled_size:
            view.button_wrapper.setIconSize(scaled_size)
            self._update_icon()
        view.preview_animation.setMaximumSize(scaled_size)
        view.preview_animation.setMinimumSize(scaled_size)

        view.media_player.setMaximumSize(scaled_size)
        view.media_player.setMinimumSize(scaled_size)

        for page in (view.preview_img_page, view.preview_animation_page, view.media_player_page):
            unwrap(page.layout()).activate()

        movie = view.preview_animation.movie()
        if movie:
            max_side = max(self._animation_size.width(), self._animation_size.height())
            display_max = max(scaled_size.width(), scaled_size.height()) * self.devicePixelRatio()
            is_upscaling = max_side < display_max
            movie.setScaledSize(QSize() if is_upscaling else scaled_size)

    def _switch_preview(self, preview: _PreviewType | None) -> None:
        view = self.layout()
        if preview in [_PreviewType.AUDIO, _PreviewType.VIDEO]:
            view.media_player.show()
            view.setCurrentWidget(view.media_player_page)
            view.media_player_page.raise_()
        else:
            view.media_player.stop()
            view.media_player.hide()

        if preview in [_PreviewType.IMAGE, _PreviewType.AUDIO]:
            view.button_wrapper.show()
            current_page = (
                view.preview_img_page if preview == _PreviewType.IMAGE else view.media_player_page
            )
            view.setCurrentWidget(current_page)
            current_page.raise_()
        else:
            view.button_wrapper.hide()

        if preview == _PreviewType.ANIMATED:
            view.preview_animation.show()
            view.setCurrentWidget(view.preview_animation_page)
            view.preview_animation_page.raise_()
        else:
            if view.preview_animation.movie():
                view.preview_animation.movie().stop()
                self._animation_buffer.close()
            view.preview_animation.hide()

    def _render_preview(self, filepath: Path) -> None:
        self._should_render_on_resize = True

        screen_size = self.screen().size()
        self._rendered_res = (
            min(math.ceil(self._preview_size[0] * _THUMB_SIZE_FACTOR), screen_size.width()),
            min(math.ceil(self._preview_size[1] * _THUMB_SIZE_FACTOR), screen_size.height()),
        )
        self._render_timestamp = time.time()

        # TODO: Make driver update the cache manager reference here instead of passing the driver.
        self._render_pool.start(
            partial(
                self._file_renderer.render,
                self._driver.cache_manager,
                self._render_timestamp,
                filepath,
                self._rendered_res,
                self.devicePixelRatio(),
                date_modified=self._date_modified,
            )
        )

    def _render_placeholder(self, filepath: Path) -> None:
        """Display the file's cached thumbnail or large variant, or a loading graphic if none.

        If a file is already known to not be renderable, it'll display the default icon for it
        right away instead of a loading graphic.
        """
        side = min(self.width(), self.height())
        self._file_renderer.render(
            self._driver.cache_manager,
            time.time(),
            filepath,
            (side, side),
            self.devicePixelRatio(),
            is_placeholder=True,
            date_modified=self._date_modified,
        )

    def _update_media_player(self, filepath: Path, is_audio: bool) -> None:
        """Display either audio or video."""
        self.layout().media_player.play(path_on_disk(filepath), is_audio=is_audio)

    def _display_video(self, filepath: Path) -> None:
        """Play a video, loading its stats in the background."""
        self._should_render_on_resize = False

        self._switch_preview(_PreviewType.VIDEO)
        self._update_media_player(filepath, is_audio=False)
        self._render_pool.start(lambda: self._probe_video(filepath))

    def _probe_video(self, filepath: Path) -> None:
        """Send whether a video should display as a video, as audio, or as an image."""
        if is_readable_video(filepath):
            self._video_probed.emit(filepath, _PreviewType.VIDEO, self._get_video_stats(filepath))
        elif has_audio_stream(filepath):
            self._video_probed.emit(filepath, _PreviewType.AUDIO, None)
        else:
            self._video_probed.emit(filepath, None, None)

    def _display_audio(self, filepath: Path, is_new_file: bool, start_player: bool = True) -> None:
        """Display an audio file's art and duration, and play it unless `start_player` is False."""
        self._render_pool.start(
            lambda: self.stats_updated.emit(filepath, self._get_duration_stats(filepath))
        )
        self._switch_preview(_PreviewType.AUDIO)
        if is_new_file:
            self._render_placeholder(filepath)
        self._render_preview(filepath)
        if start_player:
            self._update_media_player(filepath, is_audio=True)

    def _play_animation(self, data: bytes, size: tuple[int, int]) -> bool:
        """Play an animated image, returning `False` if it's not actually animated."""
        self._should_render_on_resize = False

        view = self.layout()

        # Ensure that any movie and buffer from previous animations are cleared.
        if view.preview_animation.movie():
            view.preview_animation.movie().stop()
            self._animation_buffer.close()

        self._animation_size = QSize(*size)
        self._set_image_ratio(self._animation_size.width() / self._animation_size.height())

        self._animation_buffer.setData(data)
        movie = QMovie(self._animation_buffer, QByteArray())
        view.preview_animation.setMovie(movie)

        # If the animation only has 1 frame, it isn't animated and shouldn't be treated as such
        if movie.frameCount() <= 1:
            return False

        # The animation has more than 1 frame, continue displaying it as an animation
        self._switch_preview(_PreviewType.ANIMATED)
        self.resizeEvent(QResizeEvent(self._animation_size, self._animation_size))
        movie.start()
        return True

    def _display_animated_image(self, filepath: Path, is_new_file: bool) -> None:
        """Display a placeholder while the animation loads, falling back to a still image.

        The placeholder will be the cached first frame if it exists, or else a loading icon.
        """
        self._should_render_on_resize = False
        if is_new_file:
            self._switch_preview(_PreviewType.IMAGE)
            self._render_placeholder(filepath)
        self._render_pool.start(lambda: self._load_animation(filepath))

    def _load_animation(self, filepath: Path) -> None:
        """Send an animated image to be played, then its stats once its duration is known."""
        animation_data = self._get_animation_data(filepath)
        self._animation_loaded.emit(filepath, animation_data)
        if animation_data is not None:
            stats = self._get_duration_stats(filepath)
            stats.width, stats.height = animation_data[1]
            self.stats_updated.emit(filepath, stats)

    def _display_image(
        self,
        filepath: Path,
        is_new_file: bool,
        get_stats: Callable[[Path], FileAttributeData] | None = None,
    ) -> None:
        """Renders the given file as an image, no matter its media type."""
        self._switch_preview(_PreviewType.IMAGE)
        if is_new_file:
            self._render_placeholder(filepath)
        if get_stats is None:
            get_stats = self._get_image_stats
        self._render_pool.start(lambda: self.stats_updated.emit(filepath, get_stats(filepath)))
        self._render_preview(filepath)

    def hide_preview(self) -> None:
        """Completely hide the file preview."""
        self._render_pool.clear()
        self._switch_preview(None)
        self._current_file = None
        self._entry_id = None
        self._should_render_on_resize = False

    @override
    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if (
            isinstance(event, QMouseEvent)
            and event.type() == QEvent.Type.MouseButtonDblClick
            and event.button() == Qt.MouseButton.LeftButton
        ):
            self._open_file_action_callback()
            return True
        if isinstance(event, QMouseEvent):
            pos = event.position().toPoint()
            if (
                event.type() == QEvent.Type.MouseButtonPress
                and event.button() == Qt.MouseButton.LeftButton
            ):
                self._press_pos = pos
            elif event.type() == QEvent.Type.MouseButtonRelease:
                self._press_pos = None
            elif (
                event.type() == QEvent.Type.MouseMove
                and self._press_pos is not None
                and event.buttons() == Qt.MouseButton.LeftButton
                and (pos - self._press_pos).manhattanLength() >= QApplication.startDragDistance()
            ):
                self._press_pos = None
                self._start_drag()
                return True
        return super().eventFilter(watched, event)

    def _start_drag(self) -> None:
        if self._current_file is None:
            return
        mimedata = QMimeData()
        mimedata.setUrls([QUrl.fromLocalFile(path_on_disk(self._current_file))])
        drag = QDrag(self._driver)
        drag.setMimeData(mimedata)
        drag.exec(Qt.DropAction.CopyAction)

    @override
    def changeEvent(self, event: QEvent) -> None:
        if event.type() == QEvent.Type.ThemeChange:
            self._file_renderer.refresh_current_theme()
            if self._current_file is not None and self._should_render_on_resize:
                self._render_preview(self._current_file)
        super().changeEvent(event)

    @override
    def resizeEvent(self, event: QResizeEvent) -> None:
        self._update_image_size((self.size().width(), self.size().height()))

        if (
            self._current_file is not None
            and self._should_render_on_resize
            and self._rendered_res < self._preview_size
        ):
            self._render_preview(self._current_file)

        return super().resizeEvent(event)

    @property
    def preview_widget(self) -> QWidget | None:
        """The widget showing the file preview."""
        view = self.layout()
        for widget in (view.media_player, view.preview_animation, view.button_wrapper):
            if widget.isVisible():
                return widget
        return None

    @property
    def aspect_ratio(self) -> float:
        return self._image_ratio

    @property
    def media_player(self) -> MediaPlayer:
        return self.layout().media_player

    @property
    def current_file(self) -> Path | None:
        return self._current_file

    def _get_image_stats(self, filepath: Path) -> FileAttributeData:
        """Get the width and height of an image."""
        stats = FileAttributeData()

        with decompressed(filepath) as image_path:
            if image_path is None:
                return stats
            ext = image_path.suffix.lower()

            if image_path.is_dir():
                pass
            elif MediaTypes.contains("image.raster.raw", ext, SEARCH):
                try:
                    with rawpy.imread(str(image_path)) as raw:
                        sizes = raw.sizes
                        is_rotated = bool(sizes.flip & 4)
                        stats.width = sizes.height if is_rotated else sizes.width
                        stats.height = sizes.width if is_rotated else sizes.height
                except (
                    LibRawIOError,
                    LibRawFileUnsupportedError,
                    FileNotFoundError,
                ):
                    pass
            elif ext == ".exr":
                try:
                    with OpenEXR.File(str(image_path), header_only=True) as file:  # pyright: ignore
                        top_left, bottom_right = file.header()["dataWindow"]  # pyright: ignore
                        stats.width = int(bottom_right[0] - top_left[0] + 1)
                        stats.height = int(bottom_right[1] - top_left[1] + 1)
                except RuntimeError as e:
                    logger.error(
                        "[PreviewThumb] Could not get EXR image stats", filepath=filepath, error=e
                    )
            elif MediaTypes.contains("image.raster", ext, SEARCH):
                try:
                    with Image.open(str(image_path)) as image:
                        stats.width = image.width
                        stats.height = image.height
                except (
                    DecompressionBombError,
                    FileNotFoundError,
                    NotImplementedError,
                    UnidentifiedImageError,
                ) as e:
                    logger.error(
                        "[PreviewThumb] Could not get image stats", filepath=filepath, error=e
                    )
            elif MediaTypes.contains("image.vector", ext, SEARCH):
                pass  # TODO

        return stats

    def _get_animation_data(self, filepath: Path) -> tuple[bytes, tuple[int, int]] | None:
        """Return an animated image's data and size, or `None` if it isn't animated."""
        ext = filepath.suffix.lower()
        filepath = path_on_disk(filepath)

        try:
            with Image.open(filepath) as image:
                if not getattr(image, "is_animated", False):
                    return None

                size = (image.width, image.height)

                # QMovie can't play APNGs, so convert them to the fastest lossless WebP
                if ext == ".apng":
                    image_bytes_io = io.BytesIO()
                    image.save(
                        image_bytes_io,
                        "WEBP",
                        lossless=True,
                        quality=0,
                        method=0,
                        save_all=True,
                        loop=0,
                    )
                    return (image_bytes_io.getvalue(), size)

            with open(filepath, "rb") as f:
                return (f.read(), size)

        except (UnidentifiedImageError, FileNotFoundError) as e:
            logger.error("[PreviewThumb] Could not load animated image", filepath=filepath, error=e)
            return None

    def _get_duration_stats(self, filepath: Path) -> FileAttributeData:
        """Get the duration of a media file."""
        duration = get_duration(filepath)
        return FileAttributeData(duration=None if duration is None else int(duration))

    def _get_video_stats(self, filepath: Path) -> FileAttributeData:
        """Get a video's dimensions and duration."""
        stats = self._get_duration_stats(filepath)
        size = get_video_size(filepath)
        if size:
            stats.width, stats.height = size
        return stats

    def display_file(
        self, filepath: Path, entry_id: int | None = None, date_modified: float | None = None
    ) -> None:
        """Render a single file preview, sending its stats through `stats_updated`.

        `date_modified` is used to find unlinked files' cached thumbnails.
        """
        is_new_file = filepath != self._current_file
        self._current_file = filepath
        self._entry_id = entry_id
        self._date_modified = date_modified
        self._render_pool.clear()
        ext = filepath.suffix.lower()

        # Video
        if is_always_video(ext) or (
            MediaTypes.contains("video", ext, SEARCH) and is_transport_stream(filepath)
        ):
            # NOTE: .hevc files don't play in the media player
            if self._driver.app_settings.enable_media_player and ext != ".hevc":
                self._display_video(filepath)
            else:
                self._display_image(filepath, is_new_file, get_stats=self._get_video_stats)
        # Audio
        elif MediaTypes.contains("audio", ext, SEARCH):
            if self._driver.app_settings.enable_media_player:
                self._display_audio(filepath, is_new_file)
            else:
                self._display_image(filepath, is_new_file, get_stats=self._get_duration_stats)
        # Animated Images
        elif MediaTypes.contains("image.animated", ext, SEARCH):
            self._display_animated_image(filepath, is_new_file)
        # Other Types (Including Images)
        else:
            self._display_image(filepath, is_new_file)

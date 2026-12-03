# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


import typing
from pathlib import Path
from time import gmtime
from typing import override

import structlog
from PySide6.QtCore import (
    QEvent,
    QObject,
    QPoint,
    QRectF,
    QSize,
    Qt,
    QUrl,
    QVariantAnimation,
    Signal,
)
from PySide6.QtGui import (
    QAction,
    QBrush,
    QColor,
    QLinearGradient,
    QMouseEvent,
    QPen,
    QResizeEvent,
)
from PySide6.QtMultimedia import QAudioOutput, QMediaDevices, QMediaPlayer, QtAudio
from PySide6.QtMultimediaWidgets import QGraphicsVideoItem
from PySide6.QtWidgets import (
    QApplication,
    QGraphicsScene,
    QGraphicsView,
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QSlider,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from tagstudio.i18n.translations import Translations
from tagstudio.qt.controllers.clickable_slider import ClickableSlider
from tagstudio.qt.views.styles.color_overlay import svg_color_overlay
from tagstudio.qt.views.styles.palette import Palette

if typing.TYPE_CHECKING:
    from tagstudio.qt.qt_driver import QtDriver

logger = structlog.get_logger(__name__)

_PLAYER_BAR_BUFFER = 6


# TODO: Split to use MVC guidelines.
class MediaPlayer(QGraphicsView):
    """A basic media player widget.

    Gives a basic control set to manage media playback.
    """

    video_preview: VideoPreview | None = None
    drag_started = Signal()
    double_clicked = Signal()

    def __init__(self, driver: QtDriver) -> None:
        super().__init__()
        self.driver = driver
        white = QColor(Qt.GlobalColor.white)
        ratio = self.devicePixelRatioF()
        icon_size = QSize(18, 18)
        rm = self.driver.rm
        self.play_icon = svg_color_overlay(rm.bxs_right_arrow, white, ratio, icon_size)
        self.pause_icon = svg_color_overlay(rm.pause_icon, white, ratio, icon_size)
        self.mute_icon = svg_color_overlay(rm.mute_icon, white, ratio, icon_size)
        self.volume_icon = svg_color_overlay(rm.volume_icon, white, ratio, icon_size)

        slider_style = f"""
            QSlider {{
                background: transparent;
                margin-right: 6px;
            }}

            QSlider::add-page:horizontal {{
                background: #65000000;
                border-radius: 3px;
                border-style: solid;
                border-width: 1px;
                border-color: #65444444;
            }}

            QSlider::sub-page:horizontal {{
                background: {Palette.accent().name()};
                border-radius: 3px;
            }}

            QSlider::groove:horizontal {{
                background: transparent;
                height: 6px;
            }}

            QSlider::handle:horizontal {{
                background: #FFFFFF;
                width: 12px;
                margin: -3px 0;
                border-radius: 6px;
            }}
        """

        fixed_policy = QSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        retain_policy = QSizePolicy()
        retain_policy.setRetainSizeWhenHidden(True)
        self.filepath: Path | None = None
        self._press_pos: QPoint | None = None

        # Graphics Scene
        self.installEventFilter(self)
        self.setScene(QGraphicsScene(self))
        self.setViewportUpdateMode(QGraphicsView.ViewportUpdateMode.FullViewportUpdate)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setStyleSheet("""
            QGraphicsView {
               background: transparent;
               border: none;
            }
        """)
        self.setObjectName("mediaPlayer")
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.video_preview = VideoPreview()
        self.video_preview.setAcceptHoverEvents(True)
        self.video_preview.setAcceptedMouseButtons(Qt.MouseButton.RightButton)
        self.video_preview.setAcceptedMouseButtons(Qt.MouseButton.LeftButton)
        self.video_preview.installEventFilter(self)

        self.animation = QVariantAnimation(self)
        self.animation.valueChanged.connect(lambda value: self.set_tint_opacity(value))
        self.tint = self.scene().addRect(
            0,
            0,
            self.size().width(),
            12,
            QPen(QColor(0, 0, 0, 0)),
            QBrush(QColor(0, 0, 0, 0)),
        )

        # Player
        self.player = QMediaPlayer()
        self.player.setAudioOutput(QAudioOutput(QMediaDevices().defaultAudioOutput(), self.player))
        self.is_paused = (
            False  # Q MediaPlayer.PlaybackState shows StoppedState when changing tracks
        )
        self.was_playing_before_scrub = False

        self.player.positionChanged.connect(self.player_position_changed)
        self.player.mediaStatusChanged.connect(self.media_status_changed)
        self.player.playingChanged.connect(self.playing_changed)
        self.player.hasVideoChanged.connect(self.has_video_changed)
        self.player.audioOutput().mutedChanged.connect(self.muted_changed)

        # Media Controls
        self.controls = QWidget()
        self.controls.setObjectName("controls")
        root_layout = QVBoxLayout(self.controls)
        root_layout.setContentsMargins(6, 0, 6, 0)
        root_layout.setSpacing(6)
        self.controls.setStyleSheet("background: transparent;")
        self.controls.setMinimumHeight(48)

        self.timeline_slider = ClickableSlider()
        self.timeline_slider.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.timeline_slider.setTickPosition(QSlider.TickPosition.NoTicks)
        self.timeline_slider.setSingleStep(1)
        self.timeline_slider.setOrientation(Qt.Orientation.Horizontal)
        self.timeline_slider.setStyleSheet(slider_style)
        self.timeline_slider.sliderPressed.connect(self.slider_pressed)
        self.timeline_slider.sliderReleased.connect(self.slider_released)
        self.timeline_slider.valueChanged.connect(self.slider_value_changed)
        self.timeline_slider.hide()
        self.timeline_slider.setFixedHeight(12)

        root_layout.addWidget(self.timeline_slider)
        root_layout.setAlignment(self.timeline_slider, Qt.AlignmentFlag.AlignBottom)

        self.sub_controls = QWidget()
        self.sub_controls.setMouseTracking(True)
        self.sub_controls.installEventFilter(self)
        sub_layout = QHBoxLayout(self.sub_controls)
        sub_layout.setContentsMargins(0, 0, 0, 6)
        self.sub_controls.setStyleSheet("background: transparent;")
        self.sub_controls.setMinimumHeight(16)

        self.play_pause = QToolButton()
        self.play_pause.setStyleSheet("QToolButton { border: none; background: transparent; }")
        self.play_pause.setCursor(Qt.CursorShape.PointingHandCursor)
        self.play_pause.clicked.connect(self.toggle_play)
        self.load_toggle_play_icon(playing=False)
        self.play_pause.setIconSize(QSize(20, 20))
        self.play_pause.resize(20, 20)
        self.play_pause.setSizePolicy(fixed_policy)
        self.play_pause.hide()

        sub_layout.addWidget(self.play_pause)
        sub_layout.setAlignment(self.play_pause, Qt.AlignmentFlag.AlignLeft)

        self.mute_unmute = QToolButton()
        self.mute_unmute.setStyleSheet("QToolButton { border: none; background: transparent; }")
        self.mute_unmute.setCursor(Qt.CursorShape.PointingHandCursor)
        self.mute_unmute.clicked.connect(self.toggle_mute)
        self.mute_unmute.installEventFilter(self)
        self.load_mute_unmute_icon(muted=False)
        self.mute_unmute.setIconSize(QSize(20, 20))
        self.mute_unmute.resize(20, 20)
        self.mute_unmute.setSizePolicy(fixed_policy)
        self.mute_unmute.hide()

        sub_layout.addWidget(self.mute_unmute)
        sub_layout.setAlignment(self.mute_unmute, Qt.AlignmentFlag.AlignLeft)

        self.volume_slider = ClickableSlider()
        self.volume_slider.setOrientation(Qt.Orientation.Horizontal)
        self.volume_slider.setMaximum(100)
        self.volume_slider.setValue(round(self.driver.app_state.media_volume * 100))
        self.volume_slider.valueChanged.connect(self.volume_slider_changed)
        self.volume_slider_changed(self.volume_slider.value())
        self.volume_slider.setStyleSheet(slider_style)
        self.volume_slider.setSizePolicy(retain_policy)
        self.volume_slider.hide()
        self.volume_slider.setMinimumWidth(32)

        sub_layout.addWidget(self.volume_slider)
        sub_layout.setAlignment(self.volume_slider, Qt.AlignmentFlag.AlignLeft)
        sub_layout.addStretch()

        self.position_label = QLabel("0:00")
        self.position_label.setStyleSheet("color: white; font-family: Oxanium; font-weight:bold;")
        sub_layout.addWidget(self.position_label)
        root_layout.setAlignment(self.position_label, Qt.AlignmentFlag.AlignRight)
        self.position_label.hide()

        root_layout.addWidget(self.sub_controls)
        self.scene().addWidget(self.controls)

        self.setContextMenuPolicy(Qt.ContextMenuPolicy.ActionsContextMenu)
        autoplay_action = QAction(Translations["media_player.autoplay"], self)
        autoplay_action.setCheckable(True)
        self.addAction(autoplay_action)
        autoplay_action.setChecked(self.driver.app_settings.autoplay)
        autoplay_action.triggered.connect(lambda: self.toggle_autoplay())
        self.autoplay = autoplay_action

        loop_action = QAction(Translations["media_player.loop"], self)
        loop_action.setCheckable(True)
        self.addAction(loop_action)
        loop_action.setChecked(self.driver.app_settings.loop)
        loop_action.triggered.connect(lambda: self.toggle_loop())
        self.loop = loop_action
        self.toggle_loop()

        self.player.audioOutput().setMuted(self.driver.app_state.media_muted)

    def set_video_output(self, video: QGraphicsVideoItem):
        self.player.setVideoOutput(video)

    def toggle_autoplay(self) -> None:
        """Toggle the autoplay state of the video."""
        self.driver.app_settings.autoplay = self.autoplay.isChecked()
        self.driver.app_settings.save()

    def toggle_loop(self) -> None:
        self.driver.app_settings.loop = self.loop.isChecked()
        self.driver.app_settings.save()
        self.player.setLoops(-1 if self.driver.app_settings.loop else 1)

    def set_tint_opacity(self, opacity: int) -> None:
        """Set the opacity of the video player's tint.

        Args:
            opacity(int): The opacity value, from 0-255.
        """
        gradient = QLinearGradient(0, 0, 0, self.height())
        gradient.setColorAt(0.8, QColor(0, 0, 0, 0))
        gradient.setColorAt(1, QColor(0, 0, 0, opacity))
        self.tint.setBrush(QBrush(gradient))

    @override
    def underMouse(self) -> bool:  # noqa: N802
        self.animation.setStartValue(0)
        self.animation.setEndValue(160)
        self.animation.setDuration(125)
        self.animation.start()
        self.timeline_slider.show()
        self.play_pause.show()
        self.mute_unmute.show()
        self.position_label.show()

        return super().underMouse()

    @override
    def releaseMouse(self) -> None:  # noqa: N802
        self.animation.setStartValue(160)
        self.animation.setEndValue(0)
        self.animation.setDuration(125)
        self.animation.start()
        self.timeline_slider.hide()
        self.play_pause.hide()
        self.mute_unmute.hide()
        self.volume_slider.hide()
        self.position_label.hide()

        return super().releaseMouse()

    @override
    def mousePressEvent(self, event: QMouseEvent) -> None:
        # Pause media if background is clicked, with buffer around controls
        pos = event.position().toPoint()
        if (
            pos.y() < (self.height() - self.controls.height() - _PLAYER_BAR_BUFFER)
            and event.button() == Qt.MouseButton.LeftButton
        ):
            self._press_pos = pos
        return super().mousePressEvent(event)

    @override
    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        if (
            event.position().y() < (self.height() - self.controls.height() - _PLAYER_BAR_BUFFER)
            and event.button() == Qt.MouseButton.LeftButton
        ):
            self.double_clicked.emit()
            return
        return super().mouseDoubleClickEvent(event)

    @override
    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        pos = event.position().toPoint()
        if (
            self._press_pos is not None
            and event.buttons() == Qt.MouseButton.LeftButton
            and (pos - self._press_pos).manhattanLength() >= QApplication.startDragDistance()
        ):
            self._press_pos = None
            self.drag_started.emit()
            return
        return super().mouseMoveEvent(event)

    @override
    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if self._press_pos is not None and event.button() == Qt.MouseButton.LeftButton:
            self._press_pos = None
            self.toggle_play()
        return super().mouseReleaseEvent(event)

    @override
    def eventFilter(self, arg__1: QObject, arg__2: QEvent) -> bool:
        """Manage events for the media player."""
        if arg__2.type() is QEvent.Type.Enter:
            if arg__1 == self or arg__1 == self.video_preview:
                self.underMouse()
            elif arg__1 == self.mute_unmute:
                self.volume_slider.show()
        elif arg__2.type() == QEvent.Type.Leave:
            if arg__1 == self or arg__1 == self.video_preview:
                self.releaseMouse()
            elif arg__1 == self.sub_controls:
                self.volume_slider.hide()

        return super().eventFilter(arg__1, arg__2)

    def format_time(self, ms: int) -> str:
        """Format the given time.

        Formats the given time in ms to a nicer format.

        Args:
            ms: Time in ms

        Returns:
            A formatted time: "1:43"

            The formatted time will only include the hour if
            the provided time is at least 60 minutes.
        """
        time = gmtime(ms / 1000)
        return (
            f"{time.tm_hour}:{time.tm_min}:{time.tm_sec:02}"
            if time.tm_hour > 0
            else f"{time.tm_min}:{time.tm_sec:02}"
        )

    def toggle_play(self) -> None:
        """Toggle the playing state of the media."""
        if self.player.isPlaying():
            self.player.pause()
            self.is_paused = True
        else:
            self.player.play()
            self.is_paused = False

    def toggle_mute(self) -> None:
        """Toggle the mute state of the media."""
        if self.player.audioOutput().isMuted():
            self.player.audioOutput().setMuted(False)
        else:
            self.player.audioOutput().setMuted(True)

    def playing_changed(self, playing: bool) -> None:
        self.load_toggle_play_icon(playing)

    def muted_changed(self, muted: bool) -> None:
        self.load_mute_unmute_icon(muted)
        self.driver.app_state.media_muted = muted

    def has_video_changed(self, video_available: bool) -> None:
        if not self.video_preview:
            return
        if video_available:
            self.scene().addItem(self.video_preview)
            self.video_preview.setZValue(-1)
            self.player.setVideoOutput(self.video_preview)
        else:
            self.scene().removeItem(self.video_preview)

    def stop(self) -> None:
        """Clear the filepath, stop the player and release the source."""
        self.filepath = None
        self.player.setSource(QUrl())

    def play(self, filepath: Path, is_audio: bool) -> None:
        """Set the source of the QMediaPlayer and play."""
        self.filepath = filepath
        if not self.is_paused:
            self.player.stop()
            self.player.setSource(QUrl.fromLocalFile(self.filepath))
        else:
            self.player.setSource(QUrl.fromLocalFile(self.filepath))

        if self.autoplay.isChecked() and not (is_audio and self.player.audioOutput().isMuted()):
            self.player.play()

    def load_toggle_play_icon(self, playing: bool) -> None:
        self.play_pause.setIcon(self.pause_icon if playing else self.play_icon)

    def load_mute_unmute_icon(self, muted: bool) -> None:
        self.mute_unmute.setIcon(self.mute_icon if muted else self.volume_icon)

    def slider_pressed(self) -> None:
        self.was_playing_before_scrub = self.player.isPlaying()
        self.player.pause()

    def slider_value_changed(self, value: int) -> None:
        if self.timeline_slider.isSliderDown():
            self.player.setPosition(value)

        current = self.format_time(value)
        duration = self.format_time(self.player.duration())
        self.position_label.setText(f"{current} / {duration}")

    def slider_released(self) -> None:
        self.player.setPosition(self.timeline_slider.value())
        if self.was_playing_before_scrub:
            self.player.play()

    def player_position_changed(self, position: int) -> None:
        if not self.timeline_slider.isSliderDown():
            # User isn't using the slider, so update position in widgets
            self.timeline_slider.setValue(position)
            current = self.format_time(self.player.position())
            duration = self.format_time(self.player.duration())
            self.position_label.setText(f"{current} / {duration}")

    def media_status_changed(self, status: QMediaPlayer.MediaStatus) -> None:
        # We can only set the slider duration once we know the size of the media
        if status == QMediaPlayer.MediaStatus.LoadedMedia and self.filepath is not None:
            self.timeline_slider.setMinimum(0)
            self.timeline_slider.setMaximum(self.player.duration())

            current = self.format_time(self.player.position())
            duration = self.format_time(self.player.duration())
            self.position_label.setText(f"{current} / {duration}")

            # Ensures first frame of non-autoplay videos are loaded
            if not self.autoplay.isChecked():
                self.player.pause()

    def _update_controls(self, size: QSize) -> None:
        self.scene().setSceneRect(0, 0, size.width(), size.height())

        # Occupy entire scene width
        self.controls.setMinimumWidth(size.width())
        self.controls.setMaximumWidth(size.width())

        self.controls.move(0, int(self.scene().height() - self.controls.height()))

        ps_w = self.controls.width() - 5
        self.timeline_slider.setMinimumWidth(ps_w)
        self.timeline_slider.setMaximumWidth(ps_w)

        if self.video_preview:
            self.video_preview.setSize(self.size())
            if self.player.hasVideo():
                self.centerOn(self.video_preview)

        self.tint.setRect(0, 0, self.size().width(), self.size().height())

    @override
    def resizeEvent(self, event: QResizeEvent) -> None:
        self._update_controls(event.size())

    def volume_slider_changed(self, position: int) -> None:
        volume = position / 100
        self.player.audioOutput().setVolume(
            QtAudio.convertVolume(
                volume,
                QtAudio.VolumeScale.LogarithmicVolumeScale,
                QtAudio.VolumeScale.LinearVolumeScale,
            )
        )
        self.driver.app_state.media_volume = volume


class VideoPreview(QGraphicsVideoItem):
    @override
    def boundingRect(self):
        return QRectF(0, 0, self.size().width(), self.size().height())

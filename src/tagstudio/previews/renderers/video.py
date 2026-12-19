# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: MIT


from pathlib import Path
from typing import override

import av
import structlog
from av import VideoFrame
from av.error import FFmpegError  # pyright: ignore[reportMissingModuleSource]
from PIL import UnidentifiedImageError
from PIL.Image import DecompressionBombError, Image, fromarray

from tagstudio.core.media_types import MediaTypes
from tagstudio.previews.base_preview import RENDER, BasePreview
from tagstudio.previews.enums import Theme
from tagstudio.previews.media_probe import has_audio_stream, is_readable_video
from tagstudio.previews.renderers.audio import AudioPreview

logger = structlog.get_logger(__name__)


class VideoPreview(BasePreview):
    media_type_name = "video"
    priority = 70

    @override
    @classmethod
    def register_types(cls) -> None:
        # NOTE: CodePreview renders .mts and .ts, and directs detected MPEG transport streams here
        MediaTypes.register("video", ".3gp", RENDER)
        MediaTypes.register("video", ".avi", RENDER)
        MediaTypes.register("video", ".flv", RENDER)
        MediaTypes.register("video", ".gifv", RENDER)
        MediaTypes.register("video", ".hevc", RENDER)
        MediaTypes.register("video", ".m2t", RENDER)
        MediaTypes.register("video", ".m2ts", RENDER)
        MediaTypes.register("video", ".m4p", RENDER)
        MediaTypes.register("video", ".m4v", RENDER)
        MediaTypes.register("video", ".mkv", RENDER)
        MediaTypes.register("video", ".mov", RENDER)
        MediaTypes.register("video", ".mp4", RENDER)
        MediaTypes.register("video", ".webm", RENDER)
        MediaTypes.register("video", ".wmv", RENDER)

    @override
    @classmethod
    def render(
        cls,
        filepath: Path,
        is_small: bool,
        theme: Theme,
        size: tuple[int, int],
        dpi_scale: float,
    ) -> Image | None:
        if not is_readable_video(filepath) and has_audio_stream(filepath):
            return AudioPreview.render(filepath, is_small, theme, size, dpi_scale)
        return video_thumb(filepath)


def video_thumb(filepath: Path) -> Image | None:
    """Render a thumbnail for a video file.

    Args:
        filepath (Path): The path of the file.
    """
    im: Image | None = None
    frame: VideoFrame | None = None
    try:
        if is_readable_video(filepath):
            with av.open(str(filepath), timeout=10) as container:
                stream = container.streams.video[0]
                stream.cctx.thread_count = 1
                if container.duration is not None and container.start_time is not None:
                    middle = container.start_time + container.duration // 2
                    container.seek(middle)
                    frame = next(
                        (
                            f
                            for f in container.decode(stream)
                            if f.time is None or f.time >= middle / av.time_base
                        ),
                        None,
                    )
                    # NOTE: Depending on the video format, compression, and
                    # frame count, seeking halfway does not work and the thumb
                    # must be pulled from the earliest available frame.
                    if frame is None:
                        container.seek(0)
                if frame is None:
                    frame = next(container.decode(stream), None)
            if frame is not None:
                im = fromarray(frame.to_ndarray(format="rgb24"))
                if frame.rotation:
                    im = im.rotate(frame.rotation, expand=True)
    except (
        UnidentifiedImageError,
        FFmpegError,
        DecompressionBombError,
        OSError,
    ) as e:
        logger.error("Couldn't render thumbnail", filepath=filepath, error=type(e).__name__)
    return im

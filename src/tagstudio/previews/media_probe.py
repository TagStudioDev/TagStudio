# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: MIT


from functools import lru_cache
from pathlib import Path
from typing import NamedTuple

import av
import structlog
from av.error import FFmpegError  # pyright: ignore[reportMissingModuleSource]
from av.stream import Disposition  # pyright: ignore[reportMissingModuleSource]
from PIL import Image, ImageSequence

from tagstudio.core.media_types import MediaTypes
from tagstudio.core.query_lang.file_groups import SEARCH
from tagstudio.core.utils.normalization import path_on_disk
from tagstudio.core.utils.stat import get_date_modified

logger = structlog.get_logger(__name__)


class ProbeResult(NamedTuple):
    """A media file's duration in seconds and its readable streams."""

    duration: float | None
    has_video_stream: bool
    has_audio_stream: bool


def probe_file(filepath: Path) -> ProbeResult | None:
    """Return a file's duration and readable streams, or `None` if it can't be probed.

    Results are cached by path and date modified timestamp.
    """
    filepath = path_on_disk(filepath)

    try:
        mod_time = get_date_modified(filepath)
    except OSError:
        return None
    return _cached_probe(filepath, mod_time)


@lru_cache(maxsize=256)
def _cached_probe(filepath: Path, _mod_time: float) -> ProbeResult | None:
    try:
        with av.open(str(filepath), timeout=10) as container:
            duration = None if container.duration is None else container.duration / av.time_base
            # NOTE: Streams without a codec context have no decoder
            videos = [s for s in container.streams.video if s.codec_context is not None]
            audios = [s for s in container.streams.audio if s.codec_context is not None]
            if any(s.codec_context.codec_tag in ["drma", "drms", "drmi"] for s in videos + audios):
                return ProbeResult(duration, has_video_stream=False, has_audio_stream=False)
            return ProbeResult(
                duration,
                has_video_stream=any(not s.disposition & Disposition.attached_pic for s in videos),
                has_audio_stream=bool(audios),
            )
    except FFmpegError:
        return None


def get_video_size(filepath: Path) -> tuple[int, int] | None:
    """Return a readable video's width and height."""
    if not is_readable_video(filepath):
        return None
    try:
        with av.open(str(path_on_disk(filepath)), timeout=10) as container:
            frame = next(container.decode(video=0), None)
    except FFmpegError:
        return None
    if frame is None:
        return None
    is_sideways = frame.rotation % 180 != 0
    return (frame.height, frame.width) if is_sideways else (frame.width, frame.height)


def has_audio_stream(filepath: Path) -> bool:
    """Return whether a file has a readable audio stream."""
    probe = probe_file(filepath)
    return probe is not None and probe.has_audio_stream


def is_readable_video(filepath: Path | str) -> bool:
    """Test if a video is in a readable format and has a picture to display.

    Examples of unreadable videos include files with undetermined codecs, DRM-protected content,
    and audio-only files.

    Args:
        filepath (Path | str): The filepath of the video to check.
    """
    probe = probe_file(Path(filepath))
    return probe is not None and probe.has_video_stream


def _is_audio_or_video(ext: str) -> bool:
    return MediaTypes.contains("video", ext, SEARCH) or MediaTypes.contains("audio", ext, SEARCH)


def can_have_duration(filepath: Path) -> bool:
    """Return whether a file's type can have a duration (audio, video, and animated images)."""
    ext = filepath.suffix.lower()
    return _is_audio_or_video(ext) or MediaTypes.contains("image.animated", ext, SEARCH)


def get_animation_duration(image: Image.Image) -> float:
    """Return the total duration of an animated image's frames, in seconds."""
    duration_ms = 0
    for frame in ImageSequence.Iterator(image):
        frame.load()  # NOTE: Some formats only read a frame's duration once it's loaded.
        duration_ms += frame.info.get("duration", 0)
    return duration_ms / 1000


def get_duration(filepath: Path) -> float | None:
    """Return a media file's duration in seconds, or `None` if it doesn't have one.

    Results are cached by path and date modified timestamp.
    """
    filepath = path_on_disk(filepath)

    try:
        mod_time = get_date_modified(filepath)
    except OSError:
        return None
    return _cached_duration(filepath, mod_time)


@lru_cache(maxsize=1024)
def _cached_duration(filepath: Path, _mod_time: float) -> float | None:
    ext = filepath.suffix.lower()
    try:
        if _is_audio_or_video(ext):
            probe = probe_file(filepath)
            return probe.duration if probe else None
        if MediaTypes.contains("image.animated", ext, SEARCH):
            with Image.open(filepath) as image:
                if getattr(image, "is_animated", False):
                    return get_animation_duration(image)
    except Exception as e:
        logger.error("[MediaProbe] Could not read duration", filepath=filepath, error=e)
    return None

# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: MIT


from io import BytesIO
from pathlib import Path
from typing import override

import numpy as np
import structlog
from av.filter import Graph
from mutagen import flac, id3, mp4
from mutagen._util import MutagenError
from PIL import ImageDraw
from PIL.Image import Image, Resampling
from PIL.Image import new as new_image
from PIL.Image import open as open_image

from tagstudio.core.media_types import MediaTypes
from tagstudio.previews.base_preview import RENDER, BasePreview
from tagstudio.previews.effects import apply_overlay_color
from tagstudio.previews.enums import Theme
from tagstudio.qt.views.styles.palette import UiColor

logger = structlog.get_logger(__name__)

_WAVEFORM_SAMPLE_RATE = 8000  # Good enough for the waveforms while still being small bits of data


class AudioPreview(BasePreview):
    media_type_name = "audio"
    has_theme_variants = True
    has_small_variant = True
    priority = 70

    @override
    @classmethod
    def register_types(cls) -> None:
        # NOTE: Filetype equivalents (i.e. ".aif" == ".aif") are already declared internally.
        MediaTypes.register("audio", ".aac", RENDER)
        MediaTypes.register("audio", ".aif", RENDER)
        MediaTypes.register("audio", ".aifc", RENDER)
        MediaTypes.register("audio", ".caf", RENDER)
        MediaTypes.register("audio", ".flac", RENDER)
        MediaTypes.register("audio", ".m4a", RENDER)
        MediaTypes.register("audio", ".m4p", RENDER)
        MediaTypes.register("audio", ".m4r", RENDER)
        MediaTypes.register("audio", ".mp3", RENDER)
        MediaTypes.register("audio", ".ogg", RENDER)
        MediaTypes.register("audio", ".wav", RENDER)
        MediaTypes.register("audio", ".wma", RENDER)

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

        return cls.audio_album_thumb(filepath) or cls.audio_waveform_thumb(
            filepath, is_small, theme, size
        )

    @staticmethod
    def audio_album_thumb(filepath: Path) -> Image | None:
        """Return an album cover thumb from an audio file if a cover is present.

        Args:
            filepath (Path): The path of the file.
        """
        image: Image | None = None
        ext = filepath.suffix.lower()
        try:
            if not filepath.is_file():
                raise FileNotFoundError

            artwork = None
            if ext in {".mp3", ".aif", ".aiff"}:
                id3_tags: id3.ID3 = id3.ID3(filepath)
                id3_covers: list = id3_tags.getall("APIC")  # pyright: ignore[reportUnknownVariableType]
                if id3_covers:
                    artwork = open_image(BytesIO(id3_covers[0].data))
            elif ext in {".flac"}:
                flac_tags: flac.FLAC = flac.FLAC(filepath)
                flac_covers: list = flac_tags.pictures  # pyright: ignore[reportUnknownVariableType]
                if flac_covers:
                    artwork = open_image(BytesIO(flac_covers[0].data))
            elif ext in {".mp4", ".m4a", ".aac", ".alac"}:
                mp4_tags: mp4.MP4 = mp4.MP4(filepath)
                mp4_covers: list | None = mp4_tags.get("covr")  # pyright: ignore[reportUnknownVariableType]
                if mp4_covers:
                    artwork = open_image(BytesIO(mp4_covers[0]))
            if artwork:
                image = artwork
        except (
            FileNotFoundError,
            id3.ID3NoHeaderError,
            mp4.MP4MetadataError,
            mp4.MP4StreamInfoError,
            MutagenError,
        ) as e:
            logger.error("Couldn't read album artwork", path=filepath, error=type(e).__name__)
        return image

    @staticmethod
    def audio_waveform_thumb(
        filepath: Path,
        is_small: bool,
        theme: Theme,
        size: tuple[int, int],
    ) -> Image | None:
        """Render a waveform image from an audio file.

        Args:
            filepath (Path): The path of the file.
            is_small (bool): If the thumbnail has a small variant.
            theme (Theme): The system color theme.
            size (int): The size of the thumbnail.
        """
        # BASE_SCALE used for drawing on a larger image and resampling down
        # to provide an antialiased effect.
        base_scale: int = 2
        size_scaled: int = size[0] * base_scale  # TODO: Allow for non-square sizes
        allow_small_min: bool = False
        im: Image | None = None

        try:
            bar_count: int = 32 if is_small else 64
            # Build an FFmpeg filter graph to process the audio data for waveform rendering
            graph = Graph()
            graph.link_nodes(
                graph.add("amovie", filename=str(filepath)),  # Audio stream
                graph.add(
                    "aformat",
                    sample_fmts="s16",  # 16-bit samples
                    channel_layouts="mono",
                    sample_rates=str(_WAVEFORM_SAMPLE_RATE),
                ),
                # Only pull a frame every x samples to stop the threads from hogging the GIL
                graph.add("asetnsamples", nb_out_samples=str(_WAVEFORM_SAMPLE_RATE), pad="0"),
                graph.add("abuffersink"),
            ).configure()
            frame_samples: list[np.ndarray] = []
            while True:
                try:
                    frame_samples.append(graph.pull().to_ndarray()[0])
                except EOFError:
                    break
            data = np.concatenate(frame_samples)
            # Bars are twice as wide as the gaps between them, with double gaps at the edges
            bar_margin: float = size_scaled / (bar_count * 3 + 3)
            line_width: float = bar_margin * 2
            bar_height: float = size_scaled * 0.7

            # Each bar shows the RMS-adjusted waveforms of its section of the audio.
            # RMS waveforms display nicer than raw ones, especially for loud files.
            chunks = np.array_split(data, bar_count)
            levels: list[float] = [
                float(np.sqrt(np.mean(np.square(c, dtype=np.float64)))) for c in chunks
            ]
            line_ratio = max(*levels, 1) / bar_height

            im = new_image("RGB", (size_scaled, size_scaled), color="#000000")
            draw = ImageDraw.Draw(im)

            current_x = bar_margin * 2
            for item in levels:
                item_height = item / line_ratio

                # If small minimums are not allowed, raise all values
                # smaller than the line width to the same value.
                if not allow_small_min:
                    item_height = max(item_height, line_width)

                current_y = (size_scaled - item_height) // 2

                draw.rounded_rectangle(
                    (
                        current_x,
                        current_y,
                        (current_x + line_width),
                        (current_y + item_height),
                    ),
                    radius=100 * base_scale,
                    fill=("#FF0000"),
                )

                current_x = current_x + line_width + bar_margin

            im = im.resize(size, Resampling.BILINEAR)
            im = apply_overlay_color(im, UiColor.GREEN, theme)

        except Exception as e:
            logger.error("Couldn't render waveform", path=filepath.name, error=type(e).__name__)

        return im

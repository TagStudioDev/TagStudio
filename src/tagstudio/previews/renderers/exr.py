# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: MIT


from pathlib import Path
from typing import override

import numpy as np
import OpenEXR
import structlog
from PIL.Image import Image, fromarray

from tagstudio.core.media_types import MediaTypes
from tagstudio.previews.base_preview import RENDER, BasePreview
from tagstudio.previews.enums import Theme

logger = structlog.get_logger(__name__)


class ExrPreview(BasePreview):
    media_type_name = "image.raster.exr"
    priority = 60

    @override
    @classmethod
    def register_types(cls) -> None:
        MediaTypes.register("image.raster.exr", ".exr", RENDER)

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
        return exr_image_thumb(filepath)


def exr_image_thumb(filepath: Path) -> Image | None:
    """Render a thumbnail for an EXR image type.

    Args:
        filepath (Path): The path of the file.
    """
    im: Image | None = None
    try:
        with OpenEXR.File(str(filepath)) as file:
            channels = file.channels()
            # NOTE RY+BY images aren't supported since those can't be decoded easily. Y images are.
            if "Y" in channels and "RY" not in channels:
                luminance = channels["Y"].pixels.astype(np.float32)
                pixels = np.dstack([luminance, luminance, luminance])
            else:
                color = channels["RGBA"] if "RGBA" in channels else channels["RGB"]
                pixels = color.pixels.astype(np.float32)

        # Correct the gamma of the color channels
        gamma = 2.2
        pixels = np.clip(pixels, 0, 1)
        pixels[:, :, :3] = np.power(pixels[:, :, :3], 1 / gamma)

        im = fromarray((pixels * 255).astype(np.uint8))
    except Exception as e:
        logger.error("Couldn't render thumbnail", filepath=filepath, error=type(e).__name__)
    return im

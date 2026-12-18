# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: MIT


from io import BytesIO
from pathlib import Path
from typing import override

import structlog
from PIL import ImageOps, UnidentifiedImageError
from PIL.Image import DecompressionBombError, Image
from PIL.Image import open as open_image
from pillow_heif import register_heif_opener  # pyright: ignore[reportUnknownVariableType]

from tagstudio.core.media_types import MediaTypes
from tagstudio.core.utils.types import unwrap
from tagstudio.previews.base_preview import RENDER, BasePreview
from tagstudio.previews.enums import Theme

logger = structlog.get_logger(__name__)

try:
    import pillow_jxl  # noqa: F401 # pyright: ignore
except ImportError as e:
    logger.error('[ThumbRenderer] Could not import the "pillow_jxl" module', error=e)

register_heif_opener()


class RasterImagePreview(BasePreview):
    media_type_name = "image.raster"

    @override
    @classmethod
    def register_types(cls) -> None:
        # NOTE: Filetype equivalents (i.e. ".jpg" == ".jpeg") are already declared internally.
        MediaTypes.register("image.raster", ".apng", RENDER)
        MediaTypes.register("image.raster", ".avif", RENDER)
        MediaTypes.register("image.raster", ".bmp", RENDER)
        MediaTypes.register("image.raster", ".png", RENDER)
        MediaTypes.register("image.raster", ".gif", RENDER)
        MediaTypes.register("image.raster", ".jxl", RENDER)
        MediaTypes.register("image.raster", ".psd", RENDER)
        MediaTypes.register("image.raster", ".webp", RENDER)
        MediaTypes.register("image.raster", ".heif", RENDER)
        MediaTypes.register("image.raster", ".jpg2", RENDER)
        MediaTypes.register("image.raster", ".jpeg", RENDER)
        MediaTypes.register("image.raster", ".tiff", RENDER)
        MediaTypes.register("image.raster", ".icns", RENDER)
        MediaTypes.register("image.raster", ".ico", RENDER)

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
        return raster_image_thumb(filepath, size)


def raster_image_thumb(filepath: Path, size: tuple[int, int] | None = None) -> Image | None:
    """Render a thumbnail for a standard image type.

    Args:
        filepath (Path): The path of the file.
        size (tuple[int, int] | None): The size of the thumbnail, if known.
    """
    im: Image | None = None
    try:
        with filepath.open("rb") as file:
            im = image_from_bytes(BytesIO(file.read()), min_size=size)
    except (
        DecompressionBombError,
        FileNotFoundError,
        NotImplementedError,
        OSError,
        UnidentifiedImageError,
    ) as e:
        logger.error("Couldn't render thumbnail", filepath=filepath, error=type(e).__name__)
    return im


def image_from_bytes(image_data: BytesIO, min_size: tuple[int, int] | None = None) -> Image:
    """Load a raster image.

    Args:
        image_data (BytesIO): The binary image data.
        min_size (tuple[int, int] | None): The smallest size to decode the image at, if known.
            Only JPEGs can be decoded at a reduced size.

    Returns:
        Image.Image: The loaded raster image.
    """
    im: Image = open_image(image_data)
    if min_size is not None:
        im.draft(None, min_size)
    if im.mode != "RGB" and im.mode != "RGBA":
        im = im.convert(mode="RGBA")
    return unwrap(ImageOps.exif_transpose(im))

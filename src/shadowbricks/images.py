from pathlib import Path
from typing import cast

from PIL import Image

from shadowbricks.errors import InputError
from shadowbricks.model import Silhouette

MAX_AXIS = 64


def load_silhouette(path: Path, *, threshold: int = 128) -> Silhouette:
    """Load a raster at the untrusted filesystem boundary."""

    if not 0 <= threshold <= 255:
        raise InputError("The image threshold must be in the range 0..255.")

    try:
        with Image.open(path) as source:
            width, height = source.size
            if not 1 <= width <= MAX_AXIS or not 1 <= height <= MAX_AXIS:
                raise InputError(
                    f"Image '{path}' must be 1..{MAX_AXIS} pixels on each axis; "
                    f"got {width}x{height}."
                )
            image = source.convert("RGBA")
    except (OSError, Image.DecompressionBombError) as error:
        raise InputError(f"Could not read image '{path}': {error}") from error

    rows: list[str] = []
    for y in range(height):
        values: list[str] = []
        for x in range(width):
            red, green, blue, alpha = cast(tuple[int, int, int, int], image.getpixel((x, y)))
            luminance = (299 * red + 587 * green + 114 * blue) // 1000
            values.append("1" if alpha > 0 and luminance < threshold else "0")
        rows.append("".join(values))
    return Silhouette.from_strings(rows)

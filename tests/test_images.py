from pathlib import Path

import pytest
from PIL import Image

from shadowbricks.errors import InputError
from shadowbricks.images import load_silhouette
from shadowbricks.model import Silhouette


def test_raster_threshold_and_transparency_define_foreground(tmp_path: Path) -> None:
    image_path = tmp_path / "input.png"
    image = Image.new("RGBA", (3, 2), (255, 255, 255, 255))
    image.putpixel((0, 0), (127, 127, 127, 255))
    image.putpixel((1, 0), (128, 128, 128, 255))
    image.putpixel((2, 0), (0, 0, 0, 0))
    image.putpixel((1, 1), (0, 0, 0, 255))
    image.save(image_path)

    silhouette = load_silhouette(image_path, threshold=128)

    assert silhouette == Silhouette.from_strings(("100", "010"))


def test_raster_axis_limit_is_enforced_before_decode(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    image_path = tmp_path / "too-wide.png"
    Image.new("1", (65, 1), 1).save(image_path)

    def fail_convert(*args: object, **kwargs: object) -> Image.Image:
        raise AssertionError("oversized image was decoded")

    monkeypatch.setattr(Image.Image, "convert", fail_convert)

    with pytest.raises(InputError, match=r"1\.\.64 pixels"):
        load_silhouette(image_path)


def test_threshold_must_be_a_byte(tmp_path: Path) -> None:
    image_path = tmp_path / "input.png"
    Image.new("1", (1, 1), 1).save(image_path)

    with pytest.raises(InputError, match=r"0\.\.255"):
        load_silhouette(image_path, threshold=256)


def test_unreadable_raster_has_actionable_error(tmp_path: Path) -> None:
    image_path = tmp_path / "not-an-image.txt"
    image_path.write_text("no pixels here", encoding="utf-8")

    with pytest.raises(InputError, match="Could not read image"):
        load_silhouette(image_path)

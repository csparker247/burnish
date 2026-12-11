"""Load the legacy images as RGBA frames: one per toolbar-strip cell or icon image."""

from __future__ import annotations

import struct
from pathlib import Path

from PIL import Image, ImageChops

from assettools.metadata import read_metadata

# The 24 and 8 bpp toolbar strips mark transparent pixels with magenta.
MASK_COLOR = (255, 0, 255)
# Strips referenced from the .rc files hold square frames laid out left to right.
STRIP_PREFIXES = ("toolbar-", "button-close")


def frame_count(name: str, width: int, height: int) -> int:
    is_strip = Path(name).name.startswith(STRIP_PREFIXES)
    if is_strip and height and width % height == 0:
        return width // height
    return 1


def load_frames(path: Path) -> list[tuple[str, Image.Image]]:
    path = Path(path)
    info = read_metadata(path)
    if info.format == "ICO":
        return _load_ico(path, info.images)
    if info.format == "BMP" and info.bits_per_pixel == 32:
        image = _load_bmp32(path)
    elif info.format == "BMP":
        image = _mask_to_alpha(Image.open(path).convert("RGB"))
    else:
        image = Image.open(path).convert("RGBA")
    count = frame_count(path.name, image.width, image.height)
    if count == 1:
        return [("image", image)]
    size = image.height
    return [(f"frame {i}", image.crop((i * size, 0, (i + 1) * size, size))) for i in range(count)]


def _load_ico(path: Path, images: list[tuple[int, int, int]]) -> list[tuple[str, Image.Image]]:
    with Image.open(path) as icon:
        return [
            (f"{w}×{h}/{bpp}bpp", icon.ico.frame(index).convert("RGBA"))
            for index, (w, h, bpp) in enumerate(images)
        ]


def _load_bmp32(path: Path) -> Image.Image:
    # Pillow drops the alpha byte of BI_RGB 32 bpp bitmaps, so read the pixels directly.
    data = path.read_bytes()
    offset = struct.unpack_from("<I", data, 10)[0]
    width, height = struct.unpack_from("<ii", data, 18)
    size = (width, abs(height))
    pixels = data[offset : offset + width * abs(height) * 4]
    image = Image.frombuffer("RGBA", size, pixels, "raw", "BGRA", 0, -1 if height > 0 else 1).copy()
    if image.getchannel("A").getextrema() == (0, 0):
        image.putalpha(255)
    return image


def _mask_to_alpha(image: Image.Image) -> Image.Image:
    channel_matches = [
        channel.point(lambda value, target=target: 255 if value == target else 0)
        for channel, target in zip(image.split(), MASK_COLOR)
    ]
    is_mask = ImageChops.multiply(ImageChops.multiply(*channel_matches[:2]), channel_matches[2])
    rgba = image.convert("RGBA")
    rgba.putalpha(ImageChops.invert(is_mask))
    return rgba

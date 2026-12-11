"""Read format, dimensions and color depth from asset files.

Image headers are parsed directly, not through Pillow, because Pillow normalizes
modes and hides the stored bit depth, which the placeholders must reproduce.
"""

from __future__ import annotations

import io
import struct
import wave
from dataclasses import dataclass, field
from pathlib import Path

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
PNG_COLOR_TYPES = {0: ("gray", 1), 2: ("RGB", 3), 3: ("palette", 1), 4: ("gray+alpha", 2), 6: ("RGBA", 4)}
PNG_CHANNELS = {name: channels for name, channels in PNG_COLOR_TYPES.values()}


@dataclass
class AssetInfo:
    format: str
    size: int
    width: int | None = None
    height: int | None = None
    bits_per_pixel: int | None = None
    color: str | None = None
    # ICO only: (width, height, bits per pixel) of each image in the file.
    images: list[tuple[int, int, int]] = field(default_factory=list)
    # WAV and AIFF only.
    sample_rate: int | None = None
    sample_bits: int | None = None
    channels: int | None = None
    frames: int | None = None

    def describe(self) -> str:
        if self.images:
            sizes = ", ".join(f"{w}×{h}/{bpp}bpp" for w, h, bpp in self.images)
            return f"{len(self.images)} images: {sizes}"
        if self.format == "PNG" and self.width is not None:
            bits = self.bits_per_pixel // PNG_CHANNELS[self.color]
            return f"{self.width}×{self.height}, {bits}-bit {self.color}"
        if self.width is not None:
            return f"{self.width}×{self.height}, {self.bits_per_pixel} bpp"
        if self.sample_rate:
            seconds = self.frames / self.sample_rate
            return f"{self.sample_rate} Hz, {self.sample_bits}-bit, {self.channels} ch, {seconds:.1f} s"
        return f"{self.size:,} bytes"


def read_metadata(path: Path) -> AssetInfo:
    path = Path(path)
    data = path.read_bytes()
    suffix = path.suffix.lower().lstrip(".")
    info = AssetInfo(format=FORMAT_NAMES.get(suffix, suffix.upper()), size=len(data))
    reader = READERS.get(suffix)
    if reader:
        reader(data, info)
    return info


def _read_png(data: bytes, info: AssetInfo) -> None:
    if not data.startswith(PNG_SIGNATURE):
        raise ValueError("not a PNG file")
    width, height, depth, color_type = struct.unpack_from(">IIBB", data, 16)
    color, channels = PNG_COLOR_TYPES[color_type]
    info.width, info.height = width, height
    info.bits_per_pixel, info.color = depth * channels, color


def _read_bmp(data: bytes, info: AssetInfo) -> None:
    if data[:2] != b"BM":
        raise ValueError("not a BMP file")
    _read_dib(data[14:], info)


def _read_dib(dib: bytes, info: AssetInfo) -> None:
    header_size = struct.unpack_from("<I", dib)[0]
    if header_size == 12:  # OS/2 BITMAPCOREHEADER
        width, height, _, bpp = struct.unpack_from("<HHHH", dib, 4)
    else:
        width, height, _, bpp = struct.unpack_from("<iiHH", dib, 4)
    info.width, info.height, info.bits_per_pixel = width, abs(height), bpp


def _read_ico(data: bytes, info: AssetInfo) -> None:
    _, kind, count = struct.unpack_from("<HHH", data)
    if kind != 1:
        raise ValueError("not an ICO file")
    for index in range(count):
        offset = struct.unpack_from("<I", data, 6 + index * 16 + 12)[0]
        image = AssetInfo(format="", size=0)
        embedded = data[offset:]
        if embedded.startswith(PNG_SIGNATURE):
            _read_png(embedded, image)
        else:
            # Icon DIBs store the XOR and AND masks stacked, so the height is doubled.
            _read_dib(embedded, image)
            image.height //= 2
        info.images.append((image.width, image.height, image.bits_per_pixel))


def _read_wav(data: bytes, info: AssetInfo) -> None:
    with wave.open(io.BytesIO(data)) as audio:
        info.sample_rate = audio.getframerate()
        info.sample_bits = audio.getsampwidth() * 8
        info.channels = audio.getnchannels()
        info.frames = audio.getnframes()


def _read_aiff(data: bytes, info: AssetInfo) -> None:
    if data[:4] != b"FORM" or data[8:12] not in (b"AIFF", b"AIFC"):
        raise ValueError("not an AIFF file")
    offset = 12
    while offset + 8 <= len(data):
        chunk_id, chunk_size = struct.unpack_from(">4sI", data, offset)
        if chunk_id == b"COMM":
            channels, frames, bits = struct.unpack_from(">hIh", data, offset + 8)
            exponent, mantissa = struct.unpack_from(">HQ", data, offset + 16)
            info.channels, info.frames, info.sample_bits = channels, frames, bits
            info.sample_rate = round(mantissa * 2.0 ** ((exponent & 0x7FFF) - 16383 - 63))
            return
        offset += 8 + chunk_size + (chunk_size & 1)


FORMAT_NAMES = {"aif": "AIFF", "aiff": "AIFF", "htm": "HTML"}
READERS = {
    "png": _read_png,
    "bmp": _read_bmp,
    "ico": _read_ico,
    "wav": _read_wav,
    "aif": _read_aiff,
    "aiff": _read_aiff,
}

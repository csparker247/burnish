import struct

from PIL import Image

from assettools.images import MASK_COLOR, frame_count, load_frames


def _write_bmp32(path, image):
    """Write a BI_RGB 32 bpp BMP with alpha, the way the legacy toolbars are stored."""
    width, height = image.size
    pixels = image.transpose(Image.Transpose.FLIP_TOP_BOTTOM).tobytes("raw", "BGRA")
    header = struct.pack("<IiiHHIIiiII", 40, width, height, 1, 32, 0, len(pixels), 0, 0, 0, 0)
    path.write_bytes(b"BM" + struct.pack("<IHHI", 54 + len(pixels), 0, 0, 54) + header + pixels)


def test_frame_count_for_strips_and_single_images():
    assert frame_count("toolbar-main_large.bmp", 608, 32) == 19
    assert frame_count("button-close.bmp", 64, 16) == 4
    assert frame_count("background-about.bmp", 425, 390) == 1
    assert frame_count("icon-burn.bmp", 13, 13) == 1


def test_bmp32_keeps_alpha_and_splits_frames(tmp_path):
    strip = Image.new("RGBA", (48, 16), (0, 0, 0, 0))
    strip.paste((255, 0, 0, 255), (16, 0, 32, 16))
    path = tmp_path / "toolbar-track.bmp"
    _write_bmp32(path, strip)
    frames = load_frames(path)
    assert [label for label, _ in frames] == ["frame 0", "frame 1", "frame 2"]
    assert frames[0][1].getpixel((0, 0)) == (0, 0, 0, 0)
    assert frames[1][1].getpixel((0, 0)) == (255, 0, 0, 255)


def test_mask_color_becomes_transparent(tmp_path):
    strip = Image.new("P", (32, 16), 0)
    strip.putpalette([*MASK_COLOR, 0, 128, 0])
    strip.paste(1, (16, 0, 32, 16))
    path = tmp_path / "toolbar-mini_.bmp"
    strip.save(path)
    frames = load_frames(path)
    assert frames[0][1].getpixel((0, 0))[3] == 0
    assert frames[1][1].getpixel((0, 0)) == (0, 128, 0, 255)


def test_ico_yields_one_frame_per_image(tmp_path):
    path = tmp_path / "i.ico"
    Image.new("RGBA", (32, 32), (0, 0, 255, 255)).save(path, sizes=[(32, 32), (16, 16)])
    labels = sorted(label for label, _ in load_frames(path))
    assert labels == ["16×16/32bpp", "32×32/32bpp"]

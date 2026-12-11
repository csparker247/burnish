import struct
import wave

from PIL import Image

from assettools.metadata import read_metadata


def test_png_rgba(tmp_path):
    path = tmp_path / "a.png"
    Image.new("RGBA", (10, 7)).save(path)
    info = read_metadata(path)
    assert (info.format, info.width, info.height) == ("PNG", 10, 7)
    assert (info.bits_per_pixel, info.color) == (32, "RGBA")
    assert info.describe() == "10×7, 8-bit RGBA"


def test_png_palette(tmp_path):
    path = tmp_path / "p.png"
    image = Image.new("P", (16, 16))
    image.putpalette([value for value in range(256) for _ in range(3)])
    image.putdata(range(256))
    image.save(path)
    info = read_metadata(path)
    assert (info.bits_per_pixel, info.color) == (8, "palette")


def test_bmp_depths(tmp_path):
    for mode, bpp in (("RGB", 24), ("RGBA", 32), ("P", 8), ("1", 1)):
        path = tmp_path / f"{mode}.bmp"
        Image.new(mode, (48, 16)).save(path)
        info = read_metadata(path)
        assert (info.format, info.width, info.height, info.bits_per_pixel) == ("BMP", 48, 16, bpp)
    assert read_metadata(tmp_path / "RGB.bmp").describe() == "48×16, 24 bpp"


def test_bmp_top_down_height_is_positive(tmp_path):
    path = tmp_path / "td.bmp"
    Image.new("RGB", (8, 4)).save(path)
    data = bytearray(path.read_bytes())
    struct.pack_into("<i", data, 22, -4)
    path.write_bytes(bytes(data))
    assert read_metadata(path).height == 4


def test_ico_lists_every_image(tmp_path):
    path = tmp_path / "i.ico"
    Image.new("RGBA", (32, 32)).save(path, sizes=[(32, 32), (16, 16)])
    info = read_metadata(path)
    assert info.format == "ICO"
    assert sorted(info.images) == [(16, 16, 32), (32, 32, 32)]
    assert info.describe().startswith("2 images: ")


def test_wav(tmp_path):
    path = tmp_path / "a.wav"
    with wave.open(str(path), "wb") as out:
        out.setnchannels(2)
        out.setsampwidth(2)
        out.setframerate(44100)
        out.writeframes(b"\0" * 4 * 44100)
    info = read_metadata(path)
    assert info.format == "WAV"
    assert info.describe() == "44100 Hz, 16-bit, 2 ch, 1.0 s"


def _extended(value):
    # 80-bit IEEE extended, as used by AIFF for the sample rate.
    exponent = value.bit_length() - 1
    mantissa = value << (63 - exponent)
    return struct.pack(">HQ", exponent + 16383, mantissa)


def test_aiff(tmp_path):
    comm = struct.pack(">hIh", 1, 22050, 16) + _extended(22050)
    body = b"AIFF" + b"COMM" + struct.pack(">I", len(comm)) + comm
    path = tmp_path / "a.aif"
    path.write_bytes(b"FORM" + struct.pack(">I", len(body)) + body)
    assert read_metadata(path).describe() == "22050 Hz, 16-bit, 1 ch, 1.0 s"


def test_other_files_report_format_and_size(tmp_path):
    path = tmp_path / "readme.txt"
    path.write_bytes(b"x" * 1500)
    info = read_metadata(path)
    assert (info.format, info.width) == ("TXT", None)
    assert info.describe() == "1,500 bytes"

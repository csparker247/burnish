import subprocess

import pytest
from PIL import Image

from assettools.images import MASK_COLOR, load_frames
from assettools.metadata import AssetInfo, read_metadata
from assettools.manifest import check_manifest, parse_manifest
from assettools.placeholders import apply_manifest, render_placeholder


def _render(tmp_path, name, info):
    path = tmp_path / name
    path.write_bytes(render_placeholder(name, info))
    return path


def _bmp(width, height, bpp):
    return AssetInfo(format="BMP", size=0, width=width, height=height, bits_per_pixel=bpp)


def _png(width, height, color, bpp):
    return AssetInfo(format="PNG", size=0, width=width, height=height, bits_per_pixel=bpp, color=color)


@pytest.mark.parametrize(
    "name, info",
    [
        ("background-welcome_logo.png", _png(991, 346, "RGBA", 32)),
        ("screenshot_burn.png", _png(367, 392, "RGB", 24)),
        ("arrow.png", _png(9, 9, "RGBA", 32)),
        ("background-about.bmp", _bmp(425, 390, 32)),
        ("icon-burn.bmp", _bmp(13, 13, 24)),
        ("button_copy.bmp", _bmp(23, 22, 24)),
        ("toolbar-main_large.bmp", _bmp(608, 32, 32)),
        ("toolbar-main_large_.bmp", _bmp(608, 32, 24)),
        ("toolbar-mini_.bmp", _bmp(112, 16, 8)),
        ("button-close.bmp", _bmp(64, 16, 24)),
    ],
)
def test_format_dimensions_and_depth_match(tmp_path, name, info):
    path = _render(tmp_path, name, info)
    assert read_metadata(path).describe() == info.describe()
    Image.open(path).load()


def test_ico_keeps_every_image_size_and_depth(tmp_path):
    images = [(32, 32, 4), (16, 16, 4), (48, 48, 8), (32, 32, 8), (128, 128, 32), (16, 16, 32)]
    info = AssetInfo(format="ICO", size=0, images=images)
    path = _render(tmp_path, "icon-main.ico", info)
    assert read_metadata(path).images == images
    assert len(load_frames(path)) == len(images)


@pytest.mark.parametrize("name, bpp", [("toolbar-main_large.bmp", 32), ("toolbar-mini_.bmp", 8), ("button-close.bmp", 24)])
def test_strips_keep_frame_count_and_transparency(tmp_path, name, bpp):
    width, height = {"toolbar-main_large.bmp": (608, 32), "toolbar-mini_.bmp": (112, 16), "button-close.bmp": (64, 16)}[name]
    original_frames = width // height
    path = _render(tmp_path, name, _bmp(width, height, bpp))
    frames = load_frames(path)
    assert len(frames) == original_frames
    for _, frame in frames:
        assert frame.getchannel("A").getextrema() == (0, 255)


def test_masked_strips_use_the_mask_color(tmp_path):
    path = _render(tmp_path, "toolbar-track_.bmp", _bmp(48, 16, 24))
    assert Image.open(path).convert("RGB").getpixel((0, 0)) == MASK_COLOR


def test_single_images_are_opaque(tmp_path):
    path = _render(tmp_path, "background-splash.bmp", _bmp(320, 222, 32))
    assert load_frames(path)[0][1].getchannel("A").getextrema() == (255, 255)


def test_large_images_get_a_label(tmp_path):
    path = _render(tmp_path, "background-about.bmp", _bmp(425, 390, 32))
    image = load_frames(path)[0][1]
    assert len(image.getcolors(maxcolors=4096)) > 3


def test_output_is_deterministic():
    info = _png(123, 71, "RGBA", 32)
    assert render_placeholder("button-normal.png", info) == render_placeholder("button-normal.png", info)


def test_unsupported_formats_are_refused():
    with pytest.raises(ValueError, match="CHM"):
        render_placeholder("French.chm", AssetInfo(format="CHM", size=10))


def _git(repo, *args):
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)


def test_apply_manifest_replaces_removes_and_rewrites_rows(tmp_path):
    _git(tmp_path, "init", "-q")
    Image.new("RGB", (32, 16), (10, 200, 30)).save(tmp_path / "toolbar-x_.bmp")
    (tmp_path / "help.chm").write_bytes(b"ITSF")
    (tmp_path / "readme.txt").write_text("hi")
    _git(tmp_path, "add", ".")
    manifest = (
        "# Assets\n\n"
        "| Path | Format | Properties | Class | Source | Disposition | Notes |\n"
        "| --- | --- | --- | --- | --- | --- | --- |\n"
        "| `help.chm` | CHM | 4 bytes | non-tango | Kindahl | remove | Embeds restricted images. |\n"
        "| `readme.txt` | TXT | 2 bytes | gpl | Kindahl | keep | |\n"
        "| `toolbar-x_.bmp` | BMP | 32×16, 24 bpp | non-tango | Kindahl | replace | Mixed strip. |\n"
    )
    text, replaced, removed = apply_manifest(tmp_path, manifest)
    assert (replaced, removed) == (["toolbar-x_.bmp"], ["help.chm"])
    assert not (tmp_path / "help.chm").exists()
    assert Image.open(tmp_path / "toolbar-x_.bmp").convert("RGB").getpixel((0, 0)) == MASK_COLOR

    entry = parse_manifest(text)["toolbar-x_.bmp"]
    assert (entry.license_class, entry.disposition) == ("cc0-placeholder", "keep")
    assert entry.notes == "Placeholder. The original was non-tango: Mixed strip."
    assert "help.chm" not in parse_manifest(text)
    assert "| `help.chm` | non-tango | Embeds restricted images. |" in text

    _git(tmp_path, "add", "-A")
    assert check_manifest(tmp_path, text) == []

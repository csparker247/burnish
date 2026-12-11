import subprocess

import pytest
from PIL import Image

from assettools.inventory import draft_manifest, is_asset, list_assets


@pytest.mark.parametrize(
    "path, expected",
    [
        ("src/app/resources/toolbar-mini.bmp", True),
        ("doc/english/style.css", True),
        ("doc/english/stylescript.js", True),
        ("etc/translations/software/german.irl", True),
        ("readme.txt", True),
        ("license.rtf", True),
        ("src/app/main_frame.cc", False),
        ("src/app/infrarecorder.rc", False),
        ("src/setup/setup_nsis.nsi", False),
        ("dep/lame/keep_me", False),
        (".gitignore", False),
        ("README.md", False),
        ("conductor/product.md", False),
        ("tools/assettools/inventory.py", False),
        ("prototypes/disc-backend/libburn/Dockerfile", False),
        ("prototypes/disc-backend/libburn/run.sh", False),
    ],
)
def test_is_asset(path, expected):
    assert is_asset(path) is expected


def _git(repo, *args):
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)


def test_list_assets_reads_tracked_files_only(tmp_path):
    _git(tmp_path, "init", "-q")
    Image.new("RGB", (16, 16)).save(tmp_path / "icon.bmp")
    (tmp_path / "main.cc").write_text("int main() {}\n")
    (tmp_path / "untracked.png").write_bytes(b"")
    _git(tmp_path, "add", "icon.bmp", "main.cc")
    entries = list_assets(tmp_path)
    assert [path for path, _ in entries] == ["icon.bmp"]
    assert entries[0][1].describe() == "16×16, 24 bpp"


def test_draft_manifest_has_one_row_per_asset(tmp_path):
    Image.new("RGB", (16, 16)).save(tmp_path / "icon.bmp")
    (tmp_path / "readme.txt").write_text("hi")
    from assettools.metadata import read_metadata

    entries = [(name, read_metadata(tmp_path / name)) for name in ("icon.bmp", "readme.txt")]
    text = draft_manifest(entries)
    assert "| `icon.bmp` | BMP | 16×16, 24 bpp | ? | ? | ? | |" in text
    assert "| `readme.txt` | TXT | 2 bytes | ? | ? | ? | |" in text


def test_list_assets_skips_tracked_files_deleted_from_the_working_tree(tmp_path):
    _git(tmp_path, "init", "-q")
    Image.new("RGB", (16, 16)).save(tmp_path / "kept.bmp")
    (tmp_path / "gone.chm").write_bytes(b"ITSF")
    _git(tmp_path, "add", ".")
    (tmp_path / "gone.chm").unlink()
    assert [path for path, _ in list_assets(tmp_path)] == ["kept.bmp"]

import subprocess

from PIL import Image

from assettools.manifest import check_manifest, parse_manifest

HEADER = "| Path | Format | Properties | Class | Source | Disposition | Notes |\n| --- | --- | --- | --- | --- | --- | --- |\n"


def _repo(tmp_path):
    subprocess.run(["git", "-C", str(tmp_path), "init", "-q"], check=True)
    Image.new("RGB", (16, 16)).save(tmp_path / "icon.bmp")
    (tmp_path / "readme.txt").write_text("hi")
    (tmp_path / "main.cc").write_text("")
    subprocess.run(["git", "-C", str(tmp_path), "add", "."], check=True)
    return tmp_path


ICON_ROW = "| `icon.bmp` | BMP | 16×16, 24 bpp | tango | Tango 0.8.1 | keep | |\n"
README_ROW = "| `readme.txt` | TXT | 2 bytes | gpl | Kindahl | keep | |\n"


def test_parse_manifest_reads_table_rows_only():
    text = "# Assets\n\nSome text | with a pipe.\n\n" + HEADER + ICON_ROW
    entries = parse_manifest(text)
    assert list(entries) == ["icon.bmp"]
    entry = entries["icon.bmp"]
    assert (entry.format, entry.properties, entry.license_class, entry.disposition) == (
        "BMP", "16×16, 24 bpp", "tango", "keep",
    )


def test_parse_manifest_ignores_other_tables():
    classes = "| Class | License |\n| --- | --- |\n| `tango` | CC BY-SA 2.5 |\n\n"
    assert list(parse_manifest(classes + HEADER + ICON_ROW)) == ["icon.bmp"]


def test_consistent_manifest_passes(tmp_path):
    repo = _repo(tmp_path)
    assert check_manifest(repo, HEADER + ICON_ROW + README_ROW) == []


def test_unlisted_asset_fails(tmp_path):
    repo = _repo(tmp_path)
    assert check_manifest(repo, HEADER + ICON_ROW) == ["readme.txt: tracked but not listed in the manifest"]


def test_listed_file_that_is_not_tracked_fails(tmp_path):
    repo = _repo(tmp_path)
    stale = "| `gone.png` | PNG | 1×1, 8-bit RGB | gpl | x | keep | |\n"
    assert check_manifest(repo, HEADER + ICON_ROW + README_ROW + stale) == [
        "gone.png: listed in the manifest but not tracked"
    ]


def test_changed_properties_fail(tmp_path):
    repo = _repo(tmp_path)
    wrong = ICON_ROW.replace("24 bpp", "32 bpp")
    assert check_manifest(repo, HEADER + wrong + README_ROW) == [
        "icon.bmp: manifest says BMP, 16×16, 32 bpp but the file is BMP, 16×16, 24 bpp"
    ]


def test_unknown_class_and_disposition_fail(tmp_path):
    repo = _repo(tmp_path)
    bad = ICON_ROW.replace("tango", "mystery").replace("keep", "maybe")
    errors = check_manifest(repo, HEADER + bad + README_ROW)
    assert errors == [
        "icon.bmp: unknown license class 'mystery'",
        "icon.bmp: unknown disposition 'maybe'",
    ]


def test_duplicate_rows_fail(tmp_path):
    repo = _repo(tmp_path)
    errors = check_manifest(repo, HEADER + ICON_ROW + ICON_ROW + README_ROW)
    assert errors == ["icon.bmp: listed more than once"]


def test_restricted_assets_still_present_fail(tmp_path):
    repo = _repo(tmp_path)
    for license_class in ("logo", "non-tango"):
        row = ICON_ROW.replace("tango |", f"{license_class} |").replace("keep", "replace")
        assert check_manifest(repo, HEADER + row + README_ROW) == [
            f"icon.bmp: restricted ({license_class}) asset is still present; "
            "replace or remove it with asset-placeholders"
        ]

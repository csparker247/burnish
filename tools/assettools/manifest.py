"""Check ASSETS.md against the files git tracks.

Every tracked asset must have exactly one row, every row must name a tracked
file, each row's format and properties must match the file on disk, and no
file in a restricted license class may remain.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

from assettools.inventory import list_assets, repo_root
from assettools.metadata import read_metadata

LICENSE_CLASSES = {"logo", "non-tango", "tango", "gpl", "license-text", "unknown", "cc0-placeholder"}
DISPOSITIONS = {"keep", "replace", "remove", "unknown"}
# Licensed against use in derivative software, so they must not stay in the tree.
RESTRICTED_CLASSES = {"logo", "non-tango"}
ROW_PATTERN = re.compile(r"^\|\s*`([^`]+)`\s*\|")
HEADER_PATTERN = re.compile(r"^\|\s*Path\s*\|")


@dataclass
class Entry:
    path: str
    format: str
    properties: str
    license_class: str
    source: str
    disposition: str
    notes: str


def manifest_lines(text: str) -> list[tuple[str, Entry | None]]:
    """Each line of the text, paired with its entry if it's a row of a table headed "Path"."""
    lines = []
    in_manifest_table = False
    for line in text.splitlines():
        if not line.startswith("|"):
            in_manifest_table = False
        elif HEADER_PATTERN.match(line):
            in_manifest_table = True
        entry = None
        if in_manifest_table and ROW_PATTERN.match(line):
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            cells += [""] * (7 - len(cells))
            entry = Entry(cells[0].strip("`"), *cells[1:7])
        lines.append((line, entry))
    return lines


def parse_rows(text: str) -> list[Entry]:
    return [entry for _, entry in manifest_lines(text) if entry]


def format_row(entry: Entry) -> str:
    cells = [f"`{entry.path}`", entry.format, entry.properties, entry.license_class, entry.source, entry.disposition, entry.notes]
    return "|" + "|".join(f" {cell} " if cell else " " for cell in cells) + "|"


def parse_manifest(text: str) -> dict[str, Entry]:
    return {entry.path: entry for entry in parse_rows(text)}


def check_manifest(repo: Path, text: str) -> list[str]:
    errors = []
    rows = parse_rows(text)
    tracked = {path for path, _ in list_assets(repo)}
    seen: set[str] = set()
    for entry in rows:
        if entry.path in seen:
            errors.append(f"{entry.path}: listed more than once")
            continue
        seen.add(entry.path)
        errors.extend(_check_entry(repo, entry, entry.path in tracked))
    errors.extend(f"{path}: tracked but not listed in the manifest" for path in sorted(tracked - seen))
    return errors


def _check_entry(repo: Path, entry: Entry, is_tracked: bool) -> list[str]:
    if not is_tracked:
        return [f"{entry.path}: listed in the manifest but not tracked"]
    errors = []
    info = read_metadata(repo / entry.path)
    listed, actual = f"{entry.format}, {entry.properties}", f"{info.format}, {info.describe()}"
    if listed != actual:
        errors.append(f"{entry.path}: manifest says {listed} but the file is {actual}")
    if entry.license_class not in LICENSE_CLASSES:
        errors.append(f"{entry.path}: unknown license class '{entry.license_class}'")
    if entry.disposition not in DISPOSITIONS:
        errors.append(f"{entry.path}: unknown disposition '{entry.disposition}'")
    if entry.license_class in RESTRICTED_CLASSES:
        errors.append(
            f"{entry.path}: restricted ({entry.license_class}) asset is still present; "
            "replace or remove it with asset-placeholders"
        )
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repo", type=Path, help="repository root (default: current repository)")
    parser.add_argument("--manifest", type=Path, help="manifest to check (default: ASSETS.md in the repository root)")
    args = parser.parse_args(argv)
    repo = args.repo or repo_root()
    manifest = args.manifest or repo / "ASSETS.md"
    text = manifest.read_text(encoding="utf-8")
    errors = check_manifest(repo, text)
    for error in errors:
        print(error, file=sys.stderr)
    if errors:
        print(f"{len(errors)} problem(s) in {manifest.name}", file=sys.stderr)
        return 1
    print(f"{manifest.name} lists all {len(parse_rows(text))} tracked assets.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

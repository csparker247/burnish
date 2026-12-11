"""List the non-code files git tracks and write a draft asset manifest."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path, PurePosixPath

from assettools.metadata import AssetInfo, read_metadata

CODE_SUFFIXES = {
    ".c", ".cc", ".cpp", ".h", ".hh", ".hpp",
    ".rc", ".def", ".idl", ".rgs",
    ".sln", ".vcproj", ".vcxproj", ".filters", ".vspscc",
    ".bat", ".sh", ".nsi", ".wxs", ".cmake",
    ".py", ".toml", ".lock", ".json", ".yml", ".yaml",
    ".md",
}
CODE_NAMES = {"keep_me", ".gitignore", ".gitattributes", ".clang-format", "CMakeLists.txt", "Dockerfile"}
# Fork-authored tooling and project docs, covered by the repository's own license.
CODE_DIRS = {"conductor", "tools", ".github"}


def is_asset(path: str) -> bool:
    parts = PurePosixPath(path)
    if parts.parts[0] in CODE_DIRS or parts.name in CODE_NAMES:
        return False
    return parts.suffix.lower() not in CODE_SUFFIXES


def tracked_files(repo: Path) -> list[str]:
    result = subprocess.run(
        ["git", "-C", str(repo), "ls-files", "-z"], check=True, capture_output=True
    )
    return sorted(name for name in result.stdout.decode().split("\0") if name)


def list_assets(repo: Path) -> list[tuple[str, AssetInfo]]:
    """Tracked assets as they are in the working tree, so unstaged deletions count as gone."""
    paths = [path for path in tracked_files(repo) if is_asset(path) and (repo / path).is_file()]
    return [(path, read_metadata(repo / path)) for path in paths]


def draft_manifest(entries: list[tuple[str, AssetInfo]]) -> str:
    lines = [
        "| Path | Format | Properties | Class | Source | Disposition | Notes |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for path, info in entries:
        lines.append(f"| `{path}` | {info.format} | {info.describe()} | ? | ? | ? | |")
    return "\n".join(lines) + "\n"


def repo_root() -> Path:
    result = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"], check=True, capture_output=True, text=True
    )
    return Path(result.stdout.strip())


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, help="repository root (default: current repository)")
    parser.add_argument("--output", type=Path, help="write the draft here instead of stdout")
    args = parser.parse_args(argv)
    text = draft_manifest(list_assets(args.repo or repo_root()))
    if args.output:
        args.output.write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())

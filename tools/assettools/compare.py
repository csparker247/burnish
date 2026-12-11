"""Match the repository's images against a reference icon set by perceptual hash.

Writes a Markdown report of the closest reference icons for every frame, and a
contact sheet that puts each frame beside its matches for a visual check.
"""

from __future__ import annotations

import argparse
import math
import sys
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw

from assettools.images import load_frames
from assettools.inventory import list_assets, repo_root

HASH_SIZE = 8
SAMPLE_SIZE = 32
IMAGE_FORMATS = {"PNG", "BMP", "ICO"}
_COSINES = [
    [math.cos(math.pi * k * (2 * n + 1) / (2 * SAMPLE_SIZE)) for n in range(SAMPLE_SIZE)]
    for k in range(HASH_SIZE)
]


def perceptual_hash(image: Image.Image) -> int:
    """DCT hash of the image composited on white, so transparency compares consistently."""
    flat = Image.new("RGBA", image.size, (255, 255, 255, 255))
    flat.alpha_composite(image.convert("RGBA"))
    gray = flat.convert("L").resize((SAMPLE_SIZE, SAMPLE_SIZE), Image.Resampling.LANCZOS)
    pixels = list(gray.tobytes())
    rows = [pixels[y * SAMPLE_SIZE : (y + 1) * SAMPLE_SIZE] for y in range(SAMPLE_SIZE)]
    row_dct = [[sum(c * p for c, p in zip(cos, row)) for cos in _COSINES] for row in rows]
    coefficients = [
        sum(_COSINES[v][y] * row_dct[y][u] for y in range(SAMPLE_SIZE))
        for v in range(HASH_SIZE)
        for u in range(HASH_SIZE)
    ]
    median = sorted(coefficients[1:])[len(coefficients) // 2]
    return sum(1 << i for i, value in enumerate(coefficients) if value > median)


def hamming(a: int, b: int) -> int:
    return (a ^ b).bit_count()


@dataclass
class Reference:
    name: str
    image: Image.Image
    hash: int


@dataclass
class Match:
    path: str
    label: str
    image: Image.Image
    candidates: list[tuple[int, Reference]]


def load_references(root: Path) -> list[Reference]:
    references = []
    for path in sorted(root.rglob("*.png")):
        image = Image.open(path).convert("RGBA")
        references.append(Reference(str(path.relative_to(root)), image, perceptual_hash(image)))
    return references


def best_matches(image: Image.Image, references: list[Reference], count: int = 3) -> list[tuple[int, Reference]]:
    """The closest references, one per icon name, so sizes of one icon don't crowd out others."""
    target = perceptual_hash(image)
    best: dict[str, tuple[int, Reference]] = {}
    for reference in references:
        distance = hamming(target, reference.hash)
        key = Path(reference.name).name
        if key not in best or distance < best[key][0]:
            best[key] = (distance, reference)
    return sorted(best.values(), key=lambda item: item[0])[:count]


def match_repository(repo: Path, references: list[Reference]) -> list[Match]:
    matches = []
    for path, info in list_assets(repo):
        if info.format not in IMAGE_FORMATS:
            continue
        for label, image in load_frames(repo / path):
            matches.append(Match(path, label, image, best_matches(image, references)))
    return matches


def write_report(matches: list[Match], output: Path) -> None:
    lines = ["| Path | Frame | Best match | Distance | Next matches |", "| --- | --- | --- | --- | --- |"]
    for match in matches:
        (distance, first), *rest = match.candidates
        others = ", ".join(f"{ref.name} ({d})" for d, ref in rest)
        lines.append(f"| `{match.path}` | {match.label} | {first.name} | {distance} | {others} |")
    output.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_contact_sheet(matches: list[Match], output: Path, cell: int = 48) -> None:
    row_height, label_width = cell + 16, 360
    width = label_width + (cell + 150) * 4
    sheet = Image.new("RGB", (width, row_height * len(matches)), "white")
    draw = ImageDraw.Draw(sheet)
    for row, match in enumerate(matches):
        top = row * row_height
        draw.text((4, top + 4), f"{match.path}\n{match.label}", fill="black")
        images = [(match.image, "")] + [(ref.image, f"{d}: {Path(ref.name).stem}") for d, ref in match.candidates]
        for column, (image, caption) in enumerate(images):
            left = label_width + column * (cell + 150)
            thumb = image.copy()
            thumb.thumbnail((cell, cell), Image.Resampling.NEAREST if max(image.size) <= cell else Image.Resampling.LANCZOS)
            sheet.paste(thumb, (left, top + 2), thumb)
            draw.text((left, top + cell + 3), caption, fill="black")
        draw.line((0, top + row_height - 1, width, top + row_height - 1), fill=(220, 220, 220))
    sheet.save(output)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--reference", type=Path, required=True, help="folder of reference PNG icons")
    parser.add_argument("--report", type=Path, required=True, help="Markdown report to write")
    parser.add_argument("--sheet", type=Path, help="contact sheet PNG to write")
    parser.add_argument("--repo", type=Path, help="repository root (default: current repository)")
    args = parser.parse_args(argv)
    references = load_references(args.reference)
    if not references:
        parser.error(f"no PNG files found under {args.reference}")
    matches = match_repository(args.repo or repo_root(), references)
    write_report(matches, args.report)
    if args.sheet:
        write_contact_sheet(matches, args.sheet)
    return 0


if __name__ == "__main__":
    sys.exit(main())

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import cast

from shadowbricks import __version__
from shadowbricks.catalog import validate_inventory
from shadowbricks.errors import InputError, ShadowbricksError
from shadowbricks.exporters import (
    render_bom_csv,
    render_instructions_html,
    render_ldraw,
    render_projections_svg,
)
from shadowbricks.images import load_silhouette
from shadowbricks.manifest import create_manifest
from shadowbricks.planner import plan_bricks
from shadowbricks.projection import build_visual_hull
from shadowbricks.verify import verify_manifest


def main(argv: Sequence[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    handler = cast(Callable[[argparse.Namespace], int], args.handler)
    try:
        return handler(args)
    except ShadowbricksError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="shadowbricks",
        description="Build a verified brick shadow sculpture from front and side silhouettes.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)

    build = commands.add_parser("build", help="plan and export a new sculpture")
    build.add_argument("front", type=Path, help="front X/Z silhouette image")
    build.add_argument("side", type=Path, help="side Y/Z silhouette image")
    build.add_argument("-o", "--output", type=Path, required=True, help="new output directory")
    build.add_argument("--inventory", type=Path, help="finite part-count JSON object")
    build.add_argument("--threshold", type=_byte, default=128, help="foreground threshold (0..255)")
    build.add_argument("--color", type=_color, default=14, help="LDraw color code (0..511)")
    build.add_argument(
        "--max-search-nodes",
        type=_positive_integer,
        default=250_000,
        help="maximum candidate placements to explore",
    )
    build.set_defaults(handler=_run_build)

    verify = commands.add_parser("verify", help="independently verify a generated manifest")
    verify.add_argument("manifest", type=Path, help="path to manifest.json")
    verify.set_defaults(handler=_run_verify)
    return parser


def _run_build(args: argparse.Namespace) -> int:
    front_path = cast(Path, args.front)
    side_path = cast(Path, args.side)
    output = cast(Path, args.output)
    if output.exists():
        raise InputError(
            f"Output path '{output}' already exists. Choose a new path or remove it yourself."
        )

    inventory_path = cast(Path | None, args.inventory)
    inventory = _load_inventory(inventory_path) if inventory_path is not None else None
    threshold = cast(int, args.threshold)
    color = cast(int, args.color)
    front = load_silhouette(front_path, threshold=threshold)
    side = load_silhouette(side_path, threshold=threshold)
    hull = build_visual_hull(front, side)
    plan = plan_bricks(
        hull,
        inventory=inventory,
        max_search_nodes=cast(int, args.max_search_nodes),
    )
    manifest = create_manifest(
        front,
        side,
        hull,
        plan,
        front_name=front_path.name,
        side_name=side_path.name,
        threshold=threshold,
        color=color,
        inventory=inventory,
    )
    summary = verify_manifest(manifest)
    files = {
        "model.ldr": render_ldraw(plan, hull, color=color),
        "manifest.json": json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        "bom.csv": render_bom_csv(plan),
        "instructions.html": render_instructions_html(plan, hull),
        "projections.svg": render_projections_svg(front, side),
    }
    _publish_output(output, files)
    print(f"Built {summary.cells} cells with {_brick_count(summary.bricks)} in '{output}'.")
    return 0


def _run_verify(args: argparse.Namespace) -> int:
    manifest_path = cast(Path, args.manifest)
    summary = verify_manifest(_load_json_object(manifest_path))
    print(
        f"Verified {summary.cells} cells with {_brick_count(summary.bricks)} "
        f"from '{manifest_path}'."
    )
    return 0


def _load_inventory(path: Path) -> dict[str, int]:
    return validate_inventory(_load_json_object(path)) or {}


def _load_json_object(path: Path) -> Mapping[str, object]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise InputError(f"Could not read JSON '{path}': {error}") from error
    if not isinstance(value, dict):
        raise InputError(f"JSON file '{path}' must contain an object at its root.")
    return cast(dict[str, object], value)


def _publish_output(output: Path, files: Mapping[str, str]) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=f".{output.name}-", dir=output.parent) as temporary_name:
        temporary = Path(temporary_name)
        for name, contents in files.items():
            (temporary / name).write_text(contents, encoding="utf-8", newline="\n")
        temporary.rename(output)


def _byte(value: str) -> int:
    number = int(value)
    if not 0 <= number <= 255:
        raise argparse.ArgumentTypeError("must be in the range 0..255")
    return number


def _color(value: str) -> int:
    number = int(value)
    if not 0 <= number <= 511:
        raise argparse.ArgumentTypeError("must be in the range 0..511")
    return number


def _positive_integer(value: str) -> int:
    number = int(value)
    if number <= 0:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return number


def _brick_count(count: int) -> str:
    return f"{count} brick{'s' if count != 1 else ''}"

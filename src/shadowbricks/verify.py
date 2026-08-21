from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from shadowbricks.catalog import CATALOG_BY_PART, validate_inventory
from shadowbricks.errors import InventoryError, ShadowbricksError, VerificationError
from shadowbricks.manifest import SCHEMA_VERSION
from shadowbricks.model import Cell, Silhouette
from shadowbricks.planner import BrickPlacement
from shadowbricks.projection import build_visual_hull, project_visual_hull


@dataclass(frozen=True)
class VerificationSummary:
    cells: int
    bricks: int
    bom: Mapping[str, int]


def verify_manifest(manifest: Mapping[str, object]) -> VerificationSummary:
    schema_version = _integer(manifest.get("schema_version"), "schema_version")
    if schema_version != SCHEMA_VERSION:
        raise VerificationError(
            f"Expected schema_version {SCHEMA_VERSION}; got {schema_version}."
        )

    dimensions = _mapping(manifest.get("dimensions"), "dimensions")
    width = _integer(dimensions.get("width"), "dimensions.width")
    depth = _integer(dimensions.get("depth"), "dimensions.depth")
    height = _integer(dimensions.get("height"), "dimensions.height")

    sources = _mapping(manifest.get("sources"), "sources")
    front_source = _mapping(sources.get("front"), "sources.front")
    side_source = _mapping(sources.get("side"), "sources.side")
    _string(front_source.get("name"), "sources.front.name")
    _string(side_source.get("name"), "sources.side.name")
    threshold = _integer(sources.get("threshold"), "sources.threshold")
    if not 0 <= threshold <= 255:
        raise VerificationError("sources.threshold must be in the range 0..255.")
    color = _integer(manifest.get("color"), "color")
    if not 0 <= color <= 511:
        raise VerificationError("color must be in the range 0..511.")

    try:
        front = Silhouette.from_strings(_rows(front_source.get("rows"), "sources.front.rows"))
        side = Silhouette.from_strings(_rows(side_source.get("rows"), "sources.side.rows"))
        expected_hull = build_visual_hull(front, side)
    except ShadowbricksError as error:
        raise VerificationError(f"Invalid source silhouettes: {error}") from error
    if (width, depth, height) != (
        expected_hull.width,
        expected_hull.depth,
        expected_hull.height,
    ):
        raise VerificationError("Manifest dimensions do not match the source silhouettes.")

    raw_inventory = manifest.get("inventory")
    try:
        inventory = validate_inventory(
            None if raw_inventory is None else _mapping(raw_inventory, "inventory")
        )
    except InventoryError as error:
        raise VerificationError(f"Invalid inventory: {error}") from error

    raw_placements = manifest.get("placements")
    if not isinstance(raw_placements, list):
        raise VerificationError("placements must be a JSON array.")
    placements = tuple(
        _placement(_mapping(value, f"placements[{index}]"), index)
        for index, value in enumerate(raw_placements)
    )

    occupied: set[Cell] = set()
    used: Counter[str] = Counter()
    for index, placement in enumerate(placements):
        overlap = occupied & placement.cells
        if overlap:
            raise VerificationError(f"placements[{index}] causes a brick overlap.")
        occupied.update(placement.cells)
        used[placement.part] += 1
        if placement.z > 0 and not any(
            (x, y, placement.z - 1) in expected_hull.voxels
            for x, y, _ in placement.cells
        ):
            raise VerificationError(f"placements[{index}] has no stud support below it.")

    if occupied != expected_hull.voxels:
        missing = len(expected_hull.voxels - occupied)
        extra = len(occupied - expected_hull.voxels)
        raise VerificationError(
            f"3D coverage mismatch: {missing} target cells missing and {extra} extra cells covered."
        )
    if project_visual_hull(expected_hull) != (front, side):
        raise VerificationError("Reconstructed projections do not match the source silhouettes.")

    if inventory is not None:
        for part, count in used.items():
            if count > inventory.get(part, 0):
                available = inventory.get(part, 0)
                raise VerificationError(
                    f"Part usage for '{part}' ({count}) exceeds inventory ({available})."
                )

    summary = _mapping(manifest.get("summary"), "summary")
    recorded_cells = _integer(summary.get("cells"), "summary.cells")
    recorded_bricks = _integer(summary.get("bricks"), "summary.bricks")
    _integer(summary.get("explored_nodes"), "summary.explored_nodes")
    recorded_bom = _count_mapping(summary.get("bom"), "summary.bom")
    actual_bom = {part: count for part, count in sorted(used.items())}
    if (
        recorded_cells != len(expected_hull.voxels)
        or recorded_bricks != len(placements)
        or recorded_bom != actual_bom
    ):
        raise VerificationError("Recorded summary does not match the verified model.")
    return VerificationSummary(len(expected_hull.voxels), len(placements), actual_bom)


def _placement(value: Mapping[str, object], index: int) -> BrickPlacement:
    part = _string(value.get("part"), f"placements[{index}].part")
    if part not in CATALOG_BY_PART:
        raise VerificationError(f"placements[{index}] names unknown part '{part}'.")
    width = _integer(value.get("width"), f"placements[{index}].width")
    depth = _integer(value.get("depth"), f"placements[{index}].depth")
    if (width, depth) not in CATALOG_BY_PART[part].orientations:
        raise VerificationError(
            f"placements[{index}] footprint {width}x{depth} does not match '{part}'."
        )
    return BrickPlacement(
        part,
        _integer(value.get("x"), f"placements[{index}].x"),
        _integer(value.get("y"), f"placements[{index}].y"),
        _integer(value.get("z"), f"placements[{index}].z"),
        width,
        depth,
    )


def _mapping(value: object, label: str) -> Mapping[str, Any]:
    if not isinstance(value, dict):
        raise VerificationError(f"{label} must be a JSON object.")
    return value


def _integer(value: object, label: str) -> int:
    if type(value) is not int:
        raise VerificationError(f"{label} must be an integer.")
    return value


def _string(value: object, label: str) -> str:
    if not isinstance(value, str):
        raise VerificationError(f"{label} must be a string.")
    return value


def _rows(value: object, label: str) -> tuple[str, ...]:
    if not isinstance(value, list) or any(not isinstance(row, str) for row in value):
        raise VerificationError(f"{label} must be an array of binary strings.")
    return tuple(value)


def _count_mapping(value: object, label: str) -> dict[str, int]:
    mapping = _mapping(value, label)
    result: dict[str, int] = {}
    for part, count in mapping.items():
        result[part] = _integer(count, f"{label}.{part}")
    return result

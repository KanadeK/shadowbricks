import json
from typing import Any

import pytest

from shadowbricks.errors import VerificationError
from shadowbricks.manifest import create_manifest
from shadowbricks.model import Silhouette
from shadowbricks.planner import BrickPlacement, BrickPlan, plan_bricks
from shadowbricks.projection import build_visual_hull
from shadowbricks.verify import verify_manifest


def valid_manifest(*, inventory: dict[str, int] | None = None) -> dict[str, Any]:
    front = Silhouette.from_strings(("11",))
    side = Silhouette.from_strings(("11",))
    visual_hull = build_visual_hull(front, side)
    plan = plan_bricks(visual_hull, inventory=inventory)
    return create_manifest(
        front,
        side,
        visual_hull,
        plan,
        front_name="front.pbm",
        side_name="side.pbm",
        threshold=128,
        color=14,
        inventory=inventory,
    )


def clone(value: dict[str, Any]) -> dict[str, Any]:
    return json.loads(json.dumps(value))  # type: ignore[no-any-return]


def test_json_round_trip_manifest_verifies() -> None:
    manifest = clone(valid_manifest())

    summary = verify_manifest(manifest)

    assert summary.cells == 4
    assert summary.bricks == 1
    assert summary.bom == {"3003.dat": 1}


def test_missing_coverage_is_detected() -> None:
    manifest = clone(valid_manifest())
    manifest["placements"] = []

    with pytest.raises(VerificationError, match="3D coverage mismatch"):
        verify_manifest(manifest)


def test_overlapping_placements_are_detected() -> None:
    manifest = clone(valid_manifest())
    placements = manifest["placements"]
    assert isinstance(placements, list)
    placements.append(dict(placements[0]))

    with pytest.raises(VerificationError, match="overlap"):
        verify_manifest(manifest)


def test_wrong_oriented_footprint_is_detected() -> None:
    manifest = clone(valid_manifest())
    placements = manifest["placements"]
    assert isinstance(placements, list)
    placements[0]["width"] = 1

    with pytest.raises(VerificationError, match="footprint"):
        verify_manifest(manifest)


def test_inventory_overuse_is_detected() -> None:
    manifest = clone(valid_manifest(inventory={"3003.dat": 1}))
    manifest["inventory"] = {"3003.dat": 0}

    with pytest.raises(VerificationError, match="exceeds inventory"):
        verify_manifest(manifest)


def test_unsupported_upper_brick_is_detected() -> None:
    front = Silhouette.from_strings(("01", "10"))
    side = Silhouette.from_strings(("1", "1"))
    visual_hull = build_visual_hull(front, side)
    unsupported_plan = BrickPlan(
        (
            BrickPlacement("3005.dat", 0, 0, 0, 1, 1),
            BrickPlacement("3005.dat", 1, 0, 1, 1, 1),
        ),
        {"3005.dat": 2},
        2,
    )
    manifest = create_manifest(
        front,
        side,
        visual_hull,
        unsupported_plan,
        front_name="front.pbm",
        side_name="side.pbm",
        threshold=128,
        color=14,
        inventory=None,
    )

    with pytest.raises(VerificationError, match="no stud support"):
        verify_manifest(manifest)


def test_summary_tampering_is_detected() -> None:
    manifest = clone(valid_manifest())
    summary = manifest["summary"]
    assert isinstance(summary, dict)
    summary["bricks"] = 99

    with pytest.raises(VerificationError, match="summary does not match"):
        verify_manifest(manifest)


def test_unknown_manifest_schema_is_rejected() -> None:
    manifest = clone(valid_manifest())
    manifest["schema_version"] = 2

    with pytest.raises(VerificationError, match="schema_version 1"):
        verify_manifest(manifest)

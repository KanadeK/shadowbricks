from collections.abc import Mapping
from typing import Any

from shadowbricks import __version__
from shadowbricks.model import Silhouette, VisualHull
from shadowbricks.planner import BrickPlan

SCHEMA_VERSION = 1


def create_manifest(
    front: Silhouette,
    side: Silhouette,
    hull: VisualHull,
    plan: BrickPlan,
    *,
    front_name: str,
    side_name: str,
    threshold: int,
    color: int,
    inventory: Mapping[str, int] | None,
) -> dict[str, Any]:
    placements = [
        {
            "part": placement.part,
            "x": placement.x,
            "y": placement.y,
            "z": placement.z,
            "width": placement.width,
            "depth": placement.depth,
        }
        for placement in plan.placements
    ]
    return {
        "schema_version": SCHEMA_VERSION,
        "generator": {"name": "shadowbricks", "version": __version__},
        "dimensions": {
            "width": hull.width,
            "depth": hull.depth,
            "height": hull.height,
        },
        "sources": {
            "front": {"name": front_name, "rows": list(front.rows)},
            "side": {"name": side_name, "rows": list(side.rows)},
            "threshold": threshold,
        },
        "color": color,
        "inventory": dict(sorted(inventory.items())) if inventory is not None else None,
        "placements": placements,
        "summary": {
            "cells": len(hull.voxels),
            "bricks": len(plan.placements),
            "bom": dict(plan.used_inventory),
            "explored_nodes": plan.explored_nodes,
        },
    }

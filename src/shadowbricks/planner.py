from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass

from shadowbricks.catalog import CATALOG, CATALOG_BY_PART, validate_inventory
from shadowbricks.errors import NoBuildPlanError, SearchLimitError
from shadowbricks.model import Cell, VisualHull

LayerCell = tuple[int, int]


@dataclass(frozen=True, slots=True)
class BrickPlacement:
    part: str
    x: int
    y: int
    z: int
    width: int
    depth: int

    @property
    def cells(self) -> frozenset[Cell]:
        return frozenset(
            (self.x + dx, self.y + dy, self.z)
            for dx in range(self.width)
            for dy in range(self.depth)
        )


@dataclass(frozen=True)
class BrickPlan:
    placements: tuple[BrickPlacement, ...]
    used_inventory: Mapping[str, int]
    explored_nodes: int


@dataclass(slots=True)
class _SearchFrame:
    z: int
    options: list[BrickPlacement]
    next_index: int = 0
    placed: BrickPlacement | None = None


def plan_bricks(
    hull: VisualHull,
    *,
    inventory: Mapping[str, int] | None = None,
    max_search_nodes: int = 250_000,
) -> BrickPlan:
    finite_inventory = validate_inventory(inventory)
    if finite_inventory is not None:
        capacity = sum(
            count * CATALOG_BY_PART[part].area for part, count in finite_inventory.items()
        )
        if capacity < len(hull.voxels):
            raise NoBuildPlanError(
                f"No exact brick cover: inventory covers at most {capacity} of "
                f"{len(hull.voxels)} cells. Add parts or reduce the silhouettes."
            )

    targets = [
        {(x, y) for x, y, cell_z in hull.voxels if cell_z == z} for z in range(hull.height)
    ]
    uncovered = [set(layer) for layer in targets]
    placements: list[BrickPlacement] = []
    used: Counter[str] = Counter()
    explored_nodes = 0

    def available(part: str) -> bool:
        return finite_inventory is None or used[part] < finite_inventory.get(part, 0)

    def candidates(anchor: LayerCell, z: int) -> list[BrickPlacement]:
        anchor_x, anchor_y = anchor
        options: list[tuple[BrickPlacement, int]] = []
        for brick in CATALOG:
            if not available(brick.part):
                continue
            for width, depth in brick.orientations:
                for anchor_dx in range(width):
                    for anchor_dy in range(depth):
                        x = anchor_x - anchor_dx
                        y = anchor_y - anchor_dy
                        footprint = {
                            (x + dx, y + dy) for dx in range(width) for dy in range(depth)
                        }
                        if not footprint <= uncovered[z]:
                            continue
                        supported_studs = len(footprint & targets[z - 1]) if z > 0 else 0
                        if z > 0 and supported_studs == 0:
                            continue
                        options.append(
                            (
                                BrickPlacement(brick.part, x, y, z, width, depth),
                                supported_studs,
                            )
                        )
        options.sort(
            key=lambda option: (
                -(option[0].width * option[0].depth),
                -option[1],
                option[0].part,
                option[0].width,
                option[0].depth,
                option[0].y,
                option[0].x,
            )
        )
        return [placement for placement, _ in options]

    def next_layer(z: int) -> int:
        while z < hull.height and not uncovered[z]:
            z += 1
        return z

    first_layer = next_layer(0)
    solved = first_layer == hull.height
    stack: list[_SearchFrame] = []
    if not solved:
        anchor = min(uncovered[first_layer], key=lambda cell: (cell[1], cell[0]))
        stack.append(_SearchFrame(first_layer, candidates(anchor, first_layer)))

    while stack and not solved:
        frame = stack[-1]
        if frame.next_index == len(frame.options):
            stack.pop()
            if frame.placed is not None:
                footprint = {(x, y) for x, y, _ in frame.placed.cells}
                used[frame.placed.part] -= 1
                placements.pop()
                uncovered[frame.placed.z].update(footprint)
            continue

        if explored_nodes >= max_search_nodes:
            raise SearchLimitError(
                f"Brick planning reached the search limit of {max_search_nodes} placements "
                "before finding or disproving a cover. Increase --max-search-nodes, add "
                "larger parts, or reduce the silhouettes."
            )
        placement = frame.options[frame.next_index]
        frame.next_index += 1
        explored_nodes += 1
        footprint = {(x, y) for x, y, _ in placement.cells}
        uncovered[placement.z].difference_update(footprint)
        placements.append(placement)
        used[placement.part] += 1

        following_layer = next_layer(placement.z)
        if following_layer == hull.height:
            solved = True
            break
        anchor = min(uncovered[following_layer], key=lambda cell: (cell[1], cell[0]))
        stack.append(
            _SearchFrame(
                following_layer,
                candidates(anchor, following_layer),
                placed=placement,
            )
        )

    if not solved:
        raise NoBuildPlanError(
            "No exact brick cover satisfies the selected catalog, inventory, and layer-support "
            "rules. Add parts, simplify overhangs, or edit the silhouettes."
        )

    used_inventory = {part: count for part, count in sorted(used.items()) if count}
    return BrickPlan(tuple(placements), used_inventory, explored_nodes)

import pytest

from shadowbricks.catalog import CATALOG_BY_PART
from shadowbricks.errors import InventoryError, NoBuildPlanError, SearchLimitError
from shadowbricks.model import Silhouette, VisualHull
from shadowbricks.planner import plan_bricks
from shadowbricks.projection import build_visual_hull


def hull(front_rows: tuple[str, ...], side_rows: tuple[str, ...]) -> VisualHull:
    return build_visual_hull(
        Silhouette.from_strings(front_rows),
        Silhouette.from_strings(side_rows),
    )


def test_catalog_uses_the_seven_documented_ldraw_parts() -> None:
    assert set(CATALOG_BY_PART) == {
        "3001.dat",
        "3002.dat",
        "3003.dat",
        "3004.dat",
        "3005.dat",
        "3010.dat",
        "3622.dat",
    }


def test_unbounded_inventory_prefers_one_large_brick() -> None:
    visual_hull = hull(("1111",), ("11",))

    plan = plan_bricks(visual_hull)

    assert len(plan.placements) == 1
    placement = plan.placements[0]
    assert (placement.part, placement.width, placement.depth) == ("3001.dat", 4, 2)
    assert placement.cells == visual_hull.voxels


def test_finite_inventory_is_respected() -> None:
    visual_hull = hull(("11",), ("11",))

    plan = plan_bricks(visual_hull, inventory={"3003.dat": 1})

    assert [placement.part for placement in plan.placements] == ["3003.dat"]
    assert plan.used_inventory == {"3003.dat": 1}


def test_rectangular_part_can_rotate_in_the_layer() -> None:
    visual_hull = hull(("1",), ("1111",))

    plan = plan_bricks(visual_hull, inventory={"3010.dat": 1})

    assert (plan.placements[0].width, plan.placements[0].depth) == (1, 4)


def test_upper_brick_may_bridge_an_overhang_when_one_stud_is_supported() -> None:
    visual_hull = hull(("111", "010"), ("1", "1"))

    plan = plan_bricks(visual_hull)

    upper = [placement for placement in plan.placements if placement.z == 1]
    assert len(upper) == 1
    assert upper[0].part == "3622.dat"
    assert upper[0].cells & {(1, 0, 1)}


def test_unsupported_upper_cell_has_no_build_plan() -> None:
    visual_hull = hull(("01", "10"), ("1", "1"))

    with pytest.raises(NoBuildPlanError, match="No exact brick cover"):
        plan_bricks(visual_hull)


def test_insufficient_inventory_has_no_build_plan() -> None:
    visual_hull = hull(("11",), ("1",))

    with pytest.raises(NoBuildPlanError, match="inventory covers at most 1 of 2 cells"):
        plan_bricks(visual_hull, inventory={"3005.dat": 1})


def test_search_limit_is_distinct_from_infeasibility() -> None:
    visual_hull = hull(("101",), ("1",))

    with pytest.raises(SearchLimitError, match="search limit of 1"):
        plan_bricks(visual_hull, max_search_nodes=1)


@pytest.mark.parametrize(
    "inventory, message",
    [
        ({"unknown.dat": 1}, "Unknown inventory part"),
        ({"3005.dat": -1}, "non-negative integer"),
        ({"3005.dat": True}, "non-negative integer"),
    ],
)
def test_invalid_inventory_is_rejected(inventory: dict[str, int], message: str) -> None:
    visual_hull = hull(("1",), ("1",))

    with pytest.raises(InventoryError, match=message):
        plan_bricks(visual_hull, inventory=inventory)


def test_planner_is_deterministic() -> None:
    visual_hull = hull(("1111", "1111"), ("11", "11"))

    first = plan_bricks(visual_hull)
    second = plan_bricks(visual_hull)

    assert first == second


def test_sparse_plan_is_not_limited_by_python_recursion_depth() -> None:
    alternating_studs = "10" * 32
    visual_hull = hull((alternating_studs,), (alternating_studs,))

    plan = plan_bricks(visual_hull)

    assert len(plan.placements) == 1_024
    assert plan.explored_nodes == 1_024

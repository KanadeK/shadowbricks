from shadowbricks.exporters import (
    render_bom_csv,
    render_instructions_html,
    render_ldraw,
    render_projections_svg,
)
from shadowbricks.model import Silhouette
from shadowbricks.planner import plan_bricks
from shadowbricks.projection import build_visual_hull


def test_ldraw_exports_centered_part_and_one_step_per_layer() -> None:
    front = Silhouette.from_strings(("1111", "1111"))
    side = Silhouette.from_strings(("11", "11"))
    visual_hull = build_visual_hull(front, side)
    plan = plan_bricks(visual_hull)

    ldraw = render_ldraw(plan, visual_hull, color=14)

    assert "1 14 0 0 0 1 0 0 0 1 0 0 0 1 3001.dat" in ldraw
    assert "1 14 0 -24 0 1 0 0 0 1 0 0 0 1 3001.dat" in ldraw
    assert ldraw.splitlines().count("0 STEP") == 2


def test_ldraw_rotates_a_part_when_its_footprint_is_swapped() -> None:
    front = Silhouette.from_strings(("1",))
    side = Silhouette.from_strings(("1111",))
    visual_hull = build_visual_hull(front, side)
    plan = plan_bricks(visual_hull, inventory={"3010.dat": 1})

    ldraw = render_ldraw(plan, visual_hull, color=4)

    assert "1 4 0 0 0 0 0 1 0 1 0 -1 0 0 3010.dat" in ldraw


def test_bom_groups_part_counts_across_layers() -> None:
    front = Silhouette.from_strings(("1111", "1111"))
    side = Silhouette.from_strings(("11", "11"))
    visual_hull = build_visual_hull(front, side)
    plan = plan_bricks(visual_hull)

    rows = render_bom_csv(plan).splitlines()

    assert rows == ["part,footprint,count", "3001.dat,2x4,2"]


def test_instructions_are_self_contained_and_include_each_layer() -> None:
    front = Silhouette.from_strings(("11", "11"))
    side = Silhouette.from_strings(("11", "11"))
    visual_hull = build_visual_hull(front, side)
    plan = plan_bricks(visual_hull)

    html = render_instructions_html(plan, visual_hull)

    assert html.startswith("<!doctype html>")
    assert "Layer 1 · base" in html
    assert "Layer 2" in html
    assert html.count("<svg") == 2
    assert "3003" in html
    assert "<script" not in html


def test_projection_svg_draws_every_foreground_cell() -> None:
    front = Silhouette.from_strings(("10", "11"))
    side = Silhouette.from_strings(("01", "11"))

    svg = render_projections_svg(front, side)

    assert svg.startswith("<svg")
    assert "Front · X/Z" in svg
    assert "Side · Y/Z" in svg
    assert svg.count('class="stud"') == 6

import pytest

from shadowbricks.errors import IncompatibleSilhouettesError, InputError
from shadowbricks.model import Silhouette
from shadowbricks.projection import build_visual_hull, project_visual_hull


def test_visual_hull_reproduces_both_silhouettes() -> None:
    front = Silhouette.from_strings(("101", "111"))
    side = Silhouette.from_strings(("11", "10"))

    hull = build_visual_hull(front, side)

    assert hull.voxels == frozenset(
        {
            (0, 0, 0),
            (1, 0, 0),
            (2, 0, 0),
            (0, 0, 1),
            (0, 1, 1),
            (2, 0, 1),
            (2, 1, 1),
        }
    )
    assert project_visual_hull(hull) == (front, side)


def test_empty_rows_remain_empty_in_both_projections() -> None:
    front = Silhouette.from_strings(("010", "000", "111"))
    side = Silhouette.from_strings(("10", "00", "11"))

    hull = build_visual_hull(front, side)

    assert all(z != 1 for _, _, z in hull.voxels)
    assert project_visual_hull(hull) == (front, side)


def test_incompatible_row_occupancy_reports_source_rows() -> None:
    front = Silhouette.from_strings(("010", "000"))
    side = Silhouette.from_strings(("00", "01"))

    with pytest.raises(IncompatibleSilhouettesError, match="rows 1, 2"):
        build_visual_hull(front, side)


def test_height_mismatch_is_rejected() -> None:
    front = Silhouette.from_strings(("1", "1"))
    side = Silhouette.from_strings(("1",))

    with pytest.raises(IncompatibleSilhouettesError, match="same height"):
        build_visual_hull(front, side)


def test_visual_hull_cell_limit_is_enforced() -> None:
    front = Silhouette.from_strings(("1111",))
    side = Silhouette.from_strings(("1111",))

    with pytest.raises(InputError, match=r"16 cells.*limit is 15"):
        build_visual_hull(front, side, max_cells=15)


def test_blank_silhouettes_are_rejected() -> None:
    front = Silhouette.from_strings(("000",))
    side = Silhouette.from_strings(("00",))

    with pytest.raises(InputError, match="no foreground cells"):
        build_visual_hull(front, side)


@pytest.mark.parametrize("rows", [(), ("",), ("1", "11"), ("10x",)])
def test_malformed_silhouette_rows_are_rejected(rows: tuple[str, ...]) -> None:
    with pytest.raises(InputError):
        Silhouette.from_strings(rows)

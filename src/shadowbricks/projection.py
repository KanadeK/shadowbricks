from shadowbricks.errors import IncompatibleSilhouettesError, InputError
from shadowbricks.model import Silhouette, VisualHull


def build_visual_hull(
    front: Silhouette,
    side: Silhouette,
    *,
    max_cells: int = 50_000,
) -> VisualHull:
    if front.height != side.height:
        raise IncompatibleSilhouettesError(
            f"Front and side silhouettes must have the same height; got "
            f"{front.height} and {side.height}."
        )

    incompatible_rows = [
        row_index + 1
        for row_index in range(front.height)
        if bool(front.active_columns(row_index)) != bool(side.active_columns(row_index))
    ]
    if incompatible_rows:
        row_list = ", ".join(str(row) for row in incompatible_rows)
        raise IncompatibleSilhouettesError(
            f"Exact projections are impossible because foreground occupancy differs on rows "
            f"{row_list}. Make both rows empty or both non-empty."
        )

    layer_axes = [
        (front.active_columns(row_index), side.active_columns(row_index))
        for row_index in range(front.height)
    ]
    cell_count = sum(len(front_x) * len(side_y) for front_x, side_y in layer_axes)
    if cell_count == 0:
        raise InputError("The silhouettes contain no foreground cells. Add a visible shape.")
    if cell_count > max_cells:
        raise InputError(
            f"The visual hull contains {cell_count} cells, but the limit is {max_cells}. "
            "Reduce or crop one of the silhouettes."
        )

    voxels = {
        (x, y, front.height - 1 - row_index)
        for row_index, (front_x, side_y) in enumerate(layer_axes)
        for x in front_x
        for y in side_y
    }
    return VisualHull(front.width, side.width, front.height, frozenset(voxels))


def project_visual_hull(hull: VisualHull) -> tuple[Silhouette, Silhouette]:
    front_rows = [["0"] * hull.width for _ in range(hull.height)]
    side_rows = [["0"] * hull.depth for _ in range(hull.height)]
    for x, y, z in hull.voxels:
        row_index = hull.height - 1 - z
        front_rows[row_index][x] = "1"
        side_rows[row_index][y] = "1"
    return (
        Silhouette.from_strings(tuple("".join(row) for row in front_rows)),
        Silhouette.from_strings(tuple("".join(row) for row in side_rows)),
    )

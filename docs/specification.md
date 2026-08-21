# Shadowbricks v0.1 specification

Status: implementation baseline, 2026-08-21

## Success definition

Given two valid silhouettes, `shadowbricks build` must either:

1. produce an exactly covered brick model whose front and side projections match the inputs,
   whose placed parts respect the selected inventory, and whose upper-layer bricks each touch at
   least one occupied stud below; or
2. exit non-zero with a specific, actionable error and no partially published output directory.

`shadowbricks verify` must independently reconstruct those properties from `manifest.json`.

## Inputs

- Any Pillow-readable raster image; the examples use portable bitmap (`P1`) files so they remain
  human-reviewable in Git.
- Front width is the model X axis. Side width is the model Y axis. Both image heights are Z.
- A pixel is foreground when it has non-zero alpha and grayscale value below `--threshold`
  (default `128`). Transparent pixels are background.
- The two images must contain at least one foreground cell in their exact visual hull.
- Heights must be equal. Width, depth, and height must each be 1–64 studs; the visual hull must
  contain at most 50,000 cells.
- On each image row, both silhouettes must either contain foreground or both be empty. Otherwise
  an exact two-projection volume is impossible for that row and the command fails.

Image row zero is the top layer. Model layer `z = height - 1 - row`, so the last image row is the
physical base.

## Projection synthesis

Let `F(z)` be the set of front X coordinates on layer `z`, and `S(z)` the side Y coordinates.
The exact orthographic visual hull is:

```text
V = {(x, y, z) | x in F(z) and y in S(z)}
```

If row occupancy is compatible, projecting `V` onto X/Z and Y/Z reproduces both inputs exactly.
Shadowbricks does not remove interior cells in v0.1 because doing so would complicate physical
support and weaken the deterministic acceptance story.

## Brick catalog and inventory

v0.1 uses these unmodified LDraw parts in both planar orientations where distinct:

| Part | Footprint |
| --- | --- |
| `3005.dat` | 1 x 1 |
| `3004.dat` | 1 x 2 |
| `3622.dat` | 1 x 3 |
| `3010.dat` | 1 x 4 |
| `3003.dat` | 2 x 2 |
| `3002.dat` | 2 x 3 |
| `3001.dat` | 2 x 4 |

Without `--inventory`, catalog quantities are unlimited. An inventory JSON object maps exact part
file names to non-negative integer maximum counts. Omitted parts have zero availability.

The planner scans from the base upward and performs deterministic depth-first exact covering.
Candidates are ordered by footprint area, supported studs, part name, orientation, and position.
It stops after `--max-search-nodes` explored placements (default `250000`) and reports the limit
distinctly from a proven no-cover result.

Every placed brick must:

- cover only target cells;
- overlap no other brick;
- consume one available inventory item when inventory is finite; and
- on layer `z > 0`, cover at least one coordinate occupied on layer `z - 1`.

This support rule models at least one stud connection. It is not a structural strength model.

## Command-line interface

```text
shadowbricks build FRONT SIDE -o OUTPUT
    [--inventory INVENTORY.json]
    [--threshold 0..255]
    [--color LDRAW_COLOR]
    [--max-search-nodes POSITIVE_INT]

shadowbricks verify MANIFEST.json
shadowbricks --version
```

Exit codes:

- `0`: success;
- `2`: invalid input, incompatible silhouettes, unavailable cover, search limit, or failed
  verification;
- any unexpected exception is not swallowed and therefore remains distinguishable as a defect.

`build` writes to a temporary sibling directory and replaces the requested output only after
in-memory verification succeeds. It refuses to overwrite an existing output path.

## Outputs

The output directory contains:

- `model.ldr`: LDraw Type 1 part references and `0 STEP` layer boundaries;
- `manifest.json`: schema version, source projections, catalog, inventory, placements, and summary;
- `bom.csv`: required counts by part and footprint;
- `instructions.html`: self-contained layer maps and build order;
- `projections.svg`: source front and side silhouettes for quick review.

The model uses a 20 LDraw-unit stud pitch and 24-unit brick height. The base layer has part tops at
Y=0 and upper layers move in the negative Y direction. This follows the official
[LDraw file format](https://www.ldraw.org/article/218) and the official
[parts library](https://library.ldraw.org/parts/3436).

## Verification contract

`verify` fails unless all of the following hold:

1. the manifest schema and dimensions are valid;
2. every placement names a v0.1 catalog part and declares its correct oriented footprint;
3. placement cells neither overlap nor leave target cells uncovered;
4. finite inventory counts are not exceeded;
5. each upper brick has support below;
6. reconstructed front and side projections equal the stored source rows; and
7. recorded summary counts equal recomputed counts.

## Non-goals for v0.1

- arbitrary-angle lights or more than two silhouettes;
- hollowing, strength simulation, color mosaics, plates, slopes, or custom parts;
- global minimization of part count or monetary cost;
- browser UI, cloud storage, telemetry, or network access at runtime;
- automatic image cleanup or generative image creation.

## Acceptance commands

From a clean checkout with Python 3.11+ and `uv`:

```powershell
$env:UV_CACHE_DIR = "$PWD/.uv-cache"
uv sync --all-groups
uv run ruff check .
uv run mypy src tests scripts
uv run pytest --cov=shadowbricks --cov-report=term-missing
uv run python -m build
uv run shadowbricks build examples/front-heart.pbm examples/side-diamond.pbm -o build/demo
uv run shadowbricks verify build/demo/manifest.json
uv run python scripts/release_check.py
```

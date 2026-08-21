# ADR 0001: exact visual hull followed by constrained brick tiling

- Status: accepted
- Date: 2026-08-21

## Context

The project must turn two silhouettes into a real brick build while keeping projections and
failure modes independently testable. Directly optimizing geometry and bricks in one solver would
make v0.1 larger, harder to explain, and harder to verify.

## Decision

Use a two-stage deterministic architecture:

1. construct the Cartesian visual hull for each compatible image row; then
2. exactly cover that fixed voxel set with a small catalog of rectangular bricks under inventory
   and support constraints.

Core functions remain pure. Raster decoding and filesystem writes are adapters at system
boundaries. The manifest is the public interchange and verification boundary; its schema is
versioned from the first release.

The CLI is a `[project.scripts]` entry point, following the
[Python Packaging User Guide](https://packaging.python.org/en/latest/guides/writing-pyproject-toml/#creating-executable-scripts).
LDraw output uses official Type 1 sub-file references and `0 STEP`, following the
[LDraw format specification](https://www.ldraw.org/article/218).

## Consequences

- Projection correctness has a short mathematical proof and simple regression tests.
- Tiling can evolve independently without changing image interpretation.
- Interior cells may be redundant for the two shadows, so v0.1 can use more bricks than a joint
  geometry optimizer.
- Finite-inventory search remains exponential in the worst case; a visible search budget protects
  the CLI from unbounded runs without claiming an infeasibility proof when the budget is hit.

## Rejected alternatives

- **Web-first editor:** attractive screenshots but violates the real-functionality-first goal and
  adds deployment/account work unrelated to the solver.
- **Generic voxel-to-brick converter:** overlaps established projects and removes the distinctive
  two-shadow acceptance loop.
- **Single monolithic optimizer:** potentially uses fewer bricks, but obscures correctness and is
  too large for a trustworthy first release.
- **Hand-written PNG decoder:** avoids Pillow but adds brittle format code at the least valuable
  boundary. Pillow is the only runtime dependency.

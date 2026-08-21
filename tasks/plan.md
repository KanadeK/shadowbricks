# Shadowbricks v0.1 implementation plan

## Success criteria

- A fresh install exposes `shadowbricks build`, `verify`, and `--version`.
- The checked-in demo builds into LDraw, BOM, HTML, SVG, and manifest artifacts.
- Independent verification detects changed coverage, inventory, support, and summary data.
- Invalid rows, dimensions, inventory, output collisions, infeasible covers, and search exhaustion
  fail with exit code 2 and actionable text.
- Lint, strict type checking, tests, package build, demo smoke test, and release self-check pass in
  CI and locally.

## Phases

1. **Contracts and projection core**
   - package skeleton and immutable models;
   - raster boundary and compatible-row validation;
   - visual hull and projection tests.
2. **Brick planner**
   - official common-brick catalog;
   - exact-cover search with inventory and support;
   - success, infeasible, and search-limit tests.
3. **Artifacts and verification**
   - manifest schema and independent verifier;
   - LDraw, BOM, HTML instructions, and SVG exporters;
   - atomic CLI output and exit-code tests.
4. **Distribution and release**
   - examples, README, license, contribution/security guidance;
   - CI and tag release workflows;
   - local release check, review, clean-checkout acceptance, GitHub release, and Gmail notice.

## Rollback

The project has no service or data migration. If v0.1 is defective, mark the GitHub release as a
pre-release or delete only that release, fix on the development branch, rerun the full release
check, and publish v0.1.1. Existing generated directories remain self-contained and can still be
verified with the matching package version recorded in their manifest.

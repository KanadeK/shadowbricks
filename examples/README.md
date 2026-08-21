# Example data

`front-heart.pbm` and `side-diamond.pbm` are human-readable ASCII portable bitmaps. Their rows are
compatible and produce a supported 10×10×12 visual hull.

`demo-output/` was generated with:

```bash
shadowbricks build front-heart.pbm side-diamond.pbm -o demo-output
shadowbricks verify demo-output/manifest.json
```

Verified result: 568 cells, 74 bricks, and 12 build layers. `inventory-exact.json` contains exactly
the BOM required by that deterministic plan and demonstrates the finite-inventory path.

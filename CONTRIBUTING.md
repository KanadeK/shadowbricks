# Contributing

Thanks for helping make physical shadow builds easier to reproduce.

## Before opening a change

Use an issue to describe the silhouette or build problem with the smallest reproducible input.
Keep proposals inside the documented product boundary unless the issue first updates the
specification and explains the tradeoff.

## Development setup

```bash
git clone https://github.com/KanadeK/shadowbricks.git
cd shadowbricks
uv sync --all-groups --locked
uv run python scripts/release_check.py
```

## Change rules

- Add a failing behavior test before changing projection, planning, verification, or CLI behavior.
- Keep raster and JSON validation at system boundaries; core model functions should stay direct.
- Do not swallow errors or auto-delete an existing user output directory.
- Preserve deterministic placement and artifact ordering.
- Update the specification, changelog, and failure-repair guide when a public contract changes.

Pull requests should state the problem, the narrow change, verification commands, and any remaining
physical or algorithmic limitation.

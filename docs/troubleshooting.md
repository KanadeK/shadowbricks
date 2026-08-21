# Troubleshooting and repair flows

Shadowbricks exits with code `2` for expected input, planning, and verification failures. It does
not silently replace outputs or convert unexpected defects into success.

## Environment failures

### `uv` cannot initialize its default cache

Keep the cache inside the checkout, then retry the exact failed command:

```powershell
$env:UV_CACHE_DIR = "$PWD/.uv-cache"
uv sync --all-groups --locked
```

On POSIX shells:

```bash
export UV_CACHE_DIR="$PWD/.uv-cache"
uv sync --all-groups --locked
```

### Package or command is missing

Run `uv sync --all-groups --locked`, then use `uv run shadowbricks ...`. Do not copy source files
into another environment. If the lock is intentionally updated, run `uv lock`, review the lockfile
diff, and repeat the full release check.

### Dependency audit fails

If `pip-audit` names a vulnerability, update the affected direct dependency within its declared
compatibility range, regenerate `uv.lock`, and repeat the full gate. If it reports only a network
timeout, restore access to the vulnerability service and rerun; do not add an ignore ID merely to
make the release green.

## Input failures

| Error contains | Cause | Repair |
| --- | --- | --- |
| `same height` | Front and side image heights differ. | Crop or pad one image so both heights match. |
| `foreground occupancy differs on rows` | One image row has foreground while the other is empty. | Add at least one foreground pixel to the empty row or clear both rows. |
| `no foreground cells` | Both silhouettes are blank. | Add a dark shape to both images. |
| `1..64 pixels` | An image axis is outside the v0.1 limit. | Crop or downsample before building. |
| `visual hull contains ... cells` | The Cartesian hull exceeds 50,000 cells. | Reduce foreground width/depth or image height. |
| `Could not read image` | File is missing or Pillow cannot decode it. | Confirm the path and convert the source to PNG or PBM. |
| `Could not read JSON` | Inventory or manifest is unreadable JSON. | Validate the JSON syntax and UTF-8 encoding. |
| `Unknown inventory part` | Inventory names a part outside the seven-part catalog. | Replace it with a documented `.dat` name or remove that entry. |

## Planning failures

### `inventory covers at most ... cells`

This is a proven area shortfall. Add pieces, reduce foreground pixels, or omit `--inventory` to
plan with unlimited catalog quantities.

### `No exact brick cover`

The selected parts cannot exactly cover every cell while giving each upper brick at least one stud
of support. Inspect the first unsupported expansion from the base upward. Widen the layer below,
narrow the overhang, or add missing part sizes to the inventory.

### `search limit of ...`

This is not an infeasibility proof. First simplify fragmented silhouettes or add larger parts. If
the input is intentionally complex, rerun with a larger explicit budget, for example:

```bash
uv run shadowbricks build front.png side.png -o build/attempt-2 --max-search-nodes 1000000
```

Use a new output path; Shadowbricks will not overwrite the prior attempt.

## Output and verification failures

### `Output path ... already exists`

Choose a new path. Shadowbricks intentionally does not delete or merge user output. If the old
directory is disposable, remove it yourself only after checking its exact path.

### `3D coverage mismatch`, `overlap`, `footprint`, or `no stud support`

The manifest or generator output was changed or is incompatible with this verifier. Keep the
source images, regenerate into a new directory with the matching Shadowbricks version, then verify
the new manifest. Do not hand-edit placements to silence the error.

### `Recorded summary does not match`

Treat the manifest as tampered or stale. Regenerate it; the summary is acceptance evidence, not a
user-editable cache.

## Gate failure order

Run the narrow failing command first. Once repaired, run the single full gate:

```bash
uv run python scripts/release_check.py
```

The script stops on the first failing subprocess, so its last command identifies the repair target.

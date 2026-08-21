import json
from pathlib import Path
from typing import Any

import pytest

from shadowbricks.cli import main


def write_pbm(path: Path, rows: tuple[str, ...]) -> None:
    pixels = "\n".join(" ".join(row) for row in rows)
    path.write_text(f"P1\n{len(rows[0])} {len(rows)}\n{pixels}\n", encoding="ascii")


def build_args(front: Path, side: Path, output: Path) -> list[str]:
    return ["build", str(front), str(side), "--output", str(output)]


def test_build_then_verify_produces_all_real_artifacts(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    front = tmp_path / "front.pbm"
    side = tmp_path / "side.pbm"
    output = tmp_path / "result"
    write_pbm(front, ("11",))
    write_pbm(side, ("11",))

    assert main(build_args(front, side, output)) == 0
    assert {path.name for path in output.iterdir()} == {
        "bom.csv",
        "instructions.html",
        "manifest.json",
        "model.ldr",
        "projections.svg",
    }
    assert "Built 4 cells with 1 brick" in capsys.readouterr().out

    assert main(["verify", str(output / "manifest.json")]) == 0
    assert "Verified 4 cells with 1 brick" in capsys.readouterr().out


def test_build_respects_a_finite_inventory(tmp_path: Path) -> None:
    front = tmp_path / "front.pbm"
    side = tmp_path / "side.pbm"
    inventory = tmp_path / "inventory.json"
    output = tmp_path / "result"
    write_pbm(front, ("11",))
    write_pbm(side, ("11",))
    inventory.write_text('{"3003.dat": 1}', encoding="utf-8")

    args = [*build_args(front, side, output), "--inventory", str(inventory)]
    assert main(args) == 0

    manifest: dict[str, Any] = json.loads(
        (output / "manifest.json").read_text(encoding="utf-8")
    )
    assert manifest["inventory"] == {"3003.dat": 1}
    assert manifest["summary"]["bom"] == {"3003.dat": 1}


def test_existing_output_is_not_overwritten(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    front = tmp_path / "front.pbm"
    side = tmp_path / "side.pbm"
    output = tmp_path / "result"
    write_pbm(front, ("1",))
    write_pbm(side, ("1",))
    output.mkdir()
    marker = output / "keep.txt"
    marker.write_text("mine", encoding="utf-8")

    assert main(build_args(front, side, output)) == 2
    assert marker.read_text(encoding="utf-8") == "mine"
    assert "already exists" in capsys.readouterr().err


def test_domain_failure_publishes_no_partial_output(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    front = tmp_path / "front.pbm"
    side = tmp_path / "side.pbm"
    output = tmp_path / "result"
    write_pbm(front, ("1",))
    write_pbm(side, ("0",))

    assert main(build_args(front, side, output)) == 2
    assert not output.exists()
    assert "foreground occupancy differs" in capsys.readouterr().err


def test_write_failure_cleans_the_temporary_output(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    front = tmp_path / "front.pbm"
    side = tmp_path / "side.pbm"
    output = tmp_path / "result"
    write_pbm(front, ("1",))
    write_pbm(side, ("1",))

    def fail_write(*args: object, **kwargs: object) -> int:
        raise OSError("disk full")

    monkeypatch.setattr(Path, "write_text", fail_write)

    with pytest.raises(OSError, match="disk full"):
        main(build_args(front, side, output))
    assert not output.exists()
    assert not list(tmp_path.glob(".result-*"))


def test_verify_rejects_a_tampered_manifest(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    front = tmp_path / "front.pbm"
    side = tmp_path / "side.pbm"
    output = tmp_path / "result"
    write_pbm(front, ("1",))
    write_pbm(side, ("1",))
    assert main(build_args(front, side, output)) == 0
    capsys.readouterr()

    manifest_path = output / "manifest.json"
    manifest: dict[str, Any] = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["placements"] = []
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    assert main(["verify", str(manifest_path)]) == 2
    assert "3D coverage mismatch" in capsys.readouterr().err


def test_invalid_inventory_json_is_actionable(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    front = tmp_path / "front.pbm"
    side = tmp_path / "side.pbm"
    inventory = tmp_path / "inventory.json"
    output = tmp_path / "result"
    write_pbm(front, ("1",))
    write_pbm(side, ("1",))
    inventory.write_text("not json", encoding="utf-8")

    args = [*build_args(front, side, output), "--inventory", str(inventory)]
    assert main(args) == 2
    assert not output.exists()
    assert "Could not read JSON" in capsys.readouterr().err

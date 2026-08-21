from __future__ import annotations

import os
import shlex
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_DEMO_FILES = {
    "bom.csv",
    "instructions.html",
    "manifest.json",
    "model.ldr",
    "projections.svg",
}


def run(command: list[str]) -> None:
    print(f"+ {shlex.join(command)}", flush=True)
    subprocess.run(command, cwd=ROOT, check=True)


def main() -> int:
    build_directory = ROOT / "build"
    build_directory.mkdir(exist_ok=True)
    with TemporaryDirectory(
        prefix="shadowbricks-release-", dir=build_directory
    ) as temporary_name:
        temporary = Path(temporary_name)
        run([sys.executable, "-m", "ruff", "check", "."])
        run([sys.executable, "-m", "mypy", "src", "tests", "scripts"])
        run(
            [
                sys.executable,
                "-m",
                "pytest",
                "--cov=shadowbricks",
                "--cov-report=term-missing",
                "--cov-fail-under=90",
                f"--basetemp={temporary / 'pytest'}",
            ]
        )
        audit_requirements = temporary / "runtime-requirements.txt"
        run(
            [
                "uv",
                "--quiet",
                "export",
                "--locked",
                "--no-dev",
                "--no-emit-project",
                "--format",
                "requirements-txt",
                "--output-file",
                str(audit_requirements),
            ]
        )
        run(
            [
                sys.executable,
                "-m",
                "pip_audit",
                "--requirement",
                str(audit_requirements),
                "--strict",
                "--require-hashes",
            ]
        )
        run([sys.executable, "-m", "build"])

        wheel_files = list((ROOT / "dist").glob("shadowbricks-*.whl"))
        source_files = list((ROOT / "dist").glob("shadowbricks-*.tar.gz"))
        if len(wheel_files) != 1 or len(source_files) != 1:
            raise RuntimeError("Package build must produce one wheel and one source distribution.")

        package_environment = temporary / "wheel-environment"
        run(["uv", "venv", "--python", sys.executable, str(package_environment)])
        scripts_directory = package_environment / ("Scripts" if os.name == "nt" else "bin")
        package_python = scripts_directory / ("python.exe" if os.name == "nt" else "python")
        package_cli = scripts_directory / (
            "shadowbricks.exe" if os.name == "nt" else "shadowbricks"
        )
        run(
            [
                "uv",
                "pip",
                "install",
                "--python",
                str(package_python),
                str(wheel_files[0]),
            ]
        )
        run([str(package_cli), "--version"])

        demo = temporary / "demo"
        run(
            [
                str(package_cli),
                "build",
                "examples/front-heart.pbm",
                "examples/side-diamond.pbm",
                "--inventory",
                "examples/inventory-exact.json",
                "--output",
                str(demo),
            ]
        )
        run([str(package_cli), "verify", str(demo / "manifest.json")])
        actual_demo_files = {path.name for path in demo.iterdir()}
        if actual_demo_files != EXPECTED_DEMO_FILES:
            raise RuntimeError(
                f"Demo artifact set changed: expected {sorted(EXPECTED_DEMO_FILES)}, "
                f"got {sorted(actual_demo_files)}."
            )

    print(
        "Release check passed: quality gates, audit, wheel install, finite-inventory demo, "
        "and verification."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

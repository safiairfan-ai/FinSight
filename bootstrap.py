"""Create a reusable, per-user runtime away from OneDrive. No administrator access required."""

import os
import platform
import subprocess
import sys
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def install():
    if sys.version_info[:2] not in [(3, 11), (3, 12)] or sys.maxsize < 2**32:
        sys.exit(
            "Install 64-bit Python 3.12 or 3.11. Then run Start-FinSight-AI.cmd again."
        )
    home = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local") / "FinSight AI"
    version = f"{sys.version_info.major}.{sys.version_info.minor}"
    folder = home / ("python-" + version + "-v1")
    python = folder / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    marker = folder / "dependencies.txt"
    os.chdir(ROOT)
    if not python.exists():
        print("Preparing private Python environment in", folder, flush=True)
        venv.create(folder, with_pip=True)
    pip = [str(python), "-m", "pip"]
    file = "requirements.txt"
    if sys.platform == "win32" and platform.machine().lower() in ("amd64", "x86_64"):
        file = f"requirements-win-{version}.txt"
    expected = Path(file).read_text(encoding="utf-8")
    if (
        "--repair" in sys.argv
        or not marker.exists()
        or marker.read_text(encoding="utf-8") != expected
    ):
        print(
            "First setup needs an internet connection. Installing dependencies…",
            flush=True,
        )
        subprocess.check_call(
            [
                *pip,
                "install",
                "--disable-pip-version-check",
                "--prefer-binary",
                "-r",
                file,
            ]
        )
        subprocess.check_call([*pip, "check"])
        marker.write_text(expected, encoding="utf-8")
    if "--ai" in sys.argv:
        subprocess.check_call(
            [
                *pip,
                "install",
                "torch==2.10.0",
                "--index-url",
                "https://download.pytorch.org/whl/cpu",
            ]
        )
        subprocess.check_call(
            [*pip, "install", "-r", "requirements-ai.txt", "-r", file]
        )
        subprocess.check_call([*pip, "check"])
        print("Optional CPU models will download when first selected.")
    if "--test" in sys.argv:
        return subprocess.call([str(python), "-m", "pytest", "-q"])
    return subprocess.call([str(python), "run.py"])


if __name__ == "__main__":
    try:
        sys.exit(install())
    except (OSError, subprocess.CalledProcessError) as e:
        print("Could not prepare FinSight AI.", e)
        sys.exit(
            "Check the connection, free disk space and Python installation. See README.md under Troubleshooting."
        )

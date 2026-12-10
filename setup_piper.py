"""Install the local Piper environment and download the default voices."""

import subprocess
import sys
from pathlib import Path

from generate import VOICES


def main() -> int:
    root = Path(__file__).resolve().parent
    environment = root / ".piper-venv"
    python = environment / "Scripts" / "python.exe"
    try:
        if not python.is_file():
            subprocess.run([sys.executable, "-m", "venv", environment], check=True)
        # Existing environments created by uv may have been created without pip.
        has_pip = subprocess.run(
            [python, "-m", "pip", "--version"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        ).returncode == 0
        if not has_pip:
            subprocess.run([python, "-m", "ensurepip"], check=True)
        subprocess.run(
            [python, "-m", "pip", "install", "-r", root / "piper-requirements.txt"],
            check=True,
        )
        subprocess.run(
            [python, "-B", "-m", "piper_tts.download_voices", "--data-dir",
             root / ".piper-voices", *VOICES.values()],
            check=True,
        )
    except (OSError, subprocess.CalledProcessError) as exc:
        print(f"Piper setup failed: {exc}", file=sys.stderr)
        return 1

    print(r"Setup complete. In PowerShell, launch with:")
    print(r"& .\.piper-venv\Scripts\python.exe -B piper_app.py --open-browser")
    return 0


if __name__ == "__main__":
    sys.exit(main())

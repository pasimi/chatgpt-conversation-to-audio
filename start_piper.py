"""Open the local Piper app using its installed Python environment."""

import subprocess
import sys
from pathlib import Path


def main() -> int:
    root = Path(__file__).resolve().parent
    python = root / ".piper-venv" / "Scripts" / "python.exe"
    if not python.is_file():
        print("Run py setup_piper.py first.", file=sys.stderr)
        return 1
    try:
        return subprocess.call([python, "-B", root / "piper_app.py", "--open-browser", *sys.argv[1:]])
    except KeyboardInterrupt:
        return 0
    except OSError as exc:
        print(f"Could not start Piper: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

"""Set up Piper when needed and open the local app."""

import subprocess
import sys
from pathlib import Path

from generate import VOICES, conversation_voice, voice_installed
from setup_piper import main as setup


def main() -> int:
    root = Path(__file__).resolve().parent
    python = root / ".piper-venv" / "Scripts" / "python.exe"
    args = sys.argv[1:]
    try:
        if any(arg in {"-h", "--help"} for arg in args):
            return subprocess.call([sys.executable, "-B", root / "piper_app.py", *args])

        custom_models = any(arg == "--models" or arg.startswith("--models=") for arg in args)
        models_ready = custom_models or all(
            voice_installed(conversation_voice(speaker, voice_installed)) for speaker in VOICES
        )
        dependencies_ready = python.is_file() and subprocess.run(
            [python, "-B", "-c", "import piper_tts, speech_text"],
            cwd=root,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        ).returncode == 0
        if not (dependencies_ready and models_ready):
            print("Preparing Piper for this checkout…", flush=True)
            result = setup()
            if result:
                return result

        return subprocess.call([python, "-B", root / "piper_app.py", "--open-browser", *args])
    except KeyboardInterrupt:
        return 0
    except OSError as exc:
        print(f"Could not start Piper: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

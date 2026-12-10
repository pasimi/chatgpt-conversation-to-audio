"""Turn a ChatGPT Exporter Markdown conversation into a two-voice MP3 with Piper."""

import argparse
import math
import re
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path

MODELS = Path(__file__).with_name(".piper-voices")
VOICES = {"prompt": "en_US-hfc_male-medium", "response": "en_US-hfc_female-medium"}
PROMPT_FALLBACK = "en_US-amy-medium"


def parse_messages(markdown: str):
    # Only ## Prompt: / ## Response: blocks; ignore the export's header/footer.
    header = re.compile(r"^## (Prompt|Response):\s*$", re.MULTILINE)
    matches = list(header.finditer(markdown))
    for i, match in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(markdown)
        block = markdown[match.end():end]
        # Remove footer on the final message if present.
        block = re.split(r"(?m)^---\s*$", block, maxsplit=1)[0]
        block = re.sub(r"^\s*\d{2}/\d{2}/\d{4},\s*\d{2}:\d{2}:\d{2}\s*", "", block, count=1)
        speaker = match.group(1).lower()
        yield speaker, block.strip()


def clean_speech(text: str, include_actions: bool = True) -> str:
    """Prepare an exported message for speech without speaking UI markup."""
    import html

    # Don't send attachments, embedded pictures, or Markdown code to TTS.
    text = re.sub(r"(?m)^\s*\[Attachment:.*?\]\s*$", "", text)
    text = re.sub(r"!\[[^]]*\]\([^\n]*?\)", "", text)
    text = re.sub(r"```[\s\S]*?```", "", text)

    # Citations are UI metadata; WritingBlock and other containers contain
    # text that should still be spoken. Replace tags, not their contents.
    text = re.sub(r"<\s*(?:FileCite|Cite|CodeCite)\b[^>]*?/?>", "", text)
    text = re.sub(r"</?[A-Za-z][A-Za-z0-9-]*\b[^>]*>", "", text)
    text = html.unescape(text)
    text = re.sub(r"\[([^]\n]+)\]\([^\n]*?\)", r"\1", text)

    # Remove bold markers BEFORE looking for single-star roleplay actions.
    # Otherwise **bold text** can be mistaken for an action and lost.
    text = re.sub(r"\*\*([^*\n]+)\*\*", r"\1", text)
    if include_actions:
        text = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"\1", text)
    else:
        text = re.sub(r"(?<!\*)\*[^*\n]+\*(?!\*)", "", text)
    text = re.sub(r"(?m)^\s{0,3}#{1,6}\s+", "", text)
    text = re.sub(r"[🐈‍⬛🥺💗💕😿❤️‍🩹✨🌷🪴❔]+", "", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def voice_installed(name: str) -> bool:
    return all((MODELS / f"{name}{suffix}").is_file() for suffix in (".onnx", ".onnx.json"))


def ffmpeg(*args, cwd=None):
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *map(str, args)],
        check=True,
        cwd=cwd,
    )


def conversation_messages(transcript, include_actions=True):
    messages = [
        (who, clean_speech(text, include_actions=include_actions))
        for who, text in parse_messages(transcript)
    ]
    messages = [(who, text) for who, text in messages if text]
    if not messages:
        raise ValueError("No spoken messages found. Keep the ## Prompt: and ## Response: headings from the export.")
    return messages


def conversation_voice(speaker, available):
    name = VOICES[speaker]
    if speaker == "prompt" and available(PROMPT_FALLBACK) and not available(name):
        return PROMPT_FALLBACK
    return name


def check_ffmpeg():
    if shutil.which("ffmpeg") is None:
        raise ValueError("Install FFmpeg and add it to PATH to create the MP3.")


def render_conversation(messages, voices, output, pause=0.6, progress=None):
    with tempfile.TemporaryDirectory(prefix="conversation_audio_") as tmp:
        directory = Path(tmp)
        audio_files = []
        for index, (speaker, text) in enumerate(messages, 1):
            raw_audio = directory / "piper.wav"
            wav = directory / f"{index:04d}.wav"
            if progress is not None:
                progress(index, len(messages), speaker)
            with wave.open(str(raw_audio), "wb") as stream:
                voices[speaker].synthesize_wav(text, stream)
            ffmpeg("-i", raw_audio, "-ar", "24000", "-ac", "1", "-c:a", "pcm_s16le", wav)
            audio_files.append(wav)
            if pause and index != len(messages):
                silence = directory / f"pause_{index:04d}.wav"
                ffmpeg("-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono",
                       "-t", str(pause), "-c:a", "pcm_s16le", silence)
                audio_files.append(silence)
        playlist = directory / "playlist.txt"
        # Relative filenames inside our private temporary directory: no shell expansion.
        playlist.write_text("".join(f"file '{p.name}'\n" for p in audio_files), encoding="utf-8")
        ffmpeg("-f", "concat", "-i", playlist.name,
               "-c:a", "libmp3lame", "-b:a", "128k", output.resolve(), cwd=directory)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("transcript", type=Path)
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--remove-actions", action="store_true", help="Skip *roleplay actions* in speech")
    parser.add_argument("--pause", type=float, default=0.6, help="Seconds between messages")
    args = parser.parse_args()
    if not math.isfinite(args.pause) or args.pause < 0:
        parser.error("--pause must be finite and nonnegative")
    try:
        transcript = args.transcript.read_text(encoding="utf-8-sig")
        messages = conversation_messages(transcript, include_actions=not args.remove_actions)
        check_ffmpeg()
        from piper_tts import PiperVoice
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    except ModuleNotFoundError as exc:
        parser.error(f"Missing dependency: {exc.name}. Use the Piper virtual environment shown in README.md.")

    voices = {}
    for speaker in dict.fromkeys(who for who, _ in messages):
        name = conversation_voice(speaker, voice_installed)
        if not voice_installed(name):
            parser.error(f"Missing Piper voice {name} in {MODELS}. See README.md for Piper setup.")
        voices[speaker] = PiperVoice.load(MODELS / f"{name}.onnx")

    output = args.output or args.transcript.with_suffix(".mp3")
    output.parent.mkdir(parents=True, exist_ok=True)

    def report(index, total, speaker):
        print(f"Generating message {index}/{total} ({speaker})...", flush=True)

    render_conversation(messages, voices, output, pause=args.pause, progress=report)
    print(f"Created: {output.resolve()}")


if __name__ == "__main__":
    main()

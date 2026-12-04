"""Turn a ChatGPT Exporter Markdown conversation into a two-voice MP3.

Install: python -m pip install --upgrade openai
Set OPENAI_API_KEY in your environment and ensure ffmpeg is on PATH.
Run: python conversation_to_audio.py "conversation.md"
"""

import argparse
import os
import re
import subprocess
import tempfile
from pathlib import Path

from openai import OpenAI

MODEL = "gpt-4o-mini-tts"
VOICES = {"you": "echo", "sophie": "shimmer"}
INSTRUCTIONS = {
    "you": "Speak naturally, gently, and conversationally.",
    "sophie": "Speak warmly, softly, and affectionately, with natural, expressive pauses.",
}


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
        speaker = "you" if match.group(1) == "Prompt" else "sophie"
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


def chunks(text: str, limit: int = 3500):
    """Split before the API's 4096-character maximum, preferring sentence endings."""
    while len(text) > limit:
        split = max(text.rfind(mark, 0, limit) for mark in (". ", "! ", "? ", "\n", " "))
        if split < limit // 3:
            split = limit
        else:
            split += 1
        yield text[:split].strip()
        text = text[split:].strip()
    if text:
        yield text


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *map(str, args)], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("transcript", type=Path)
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--remove-actions", action="store_true", help="Skip *roleplay actions* in speech")
    parser.add_argument("--pause", type=float, default=0.6, help="Seconds between messages")
    args = parser.parse_args()
    if args.pause < 0:
        parser.error("--pause must be nonnegative")
    if not os.environ.get("OPENAI_API_KEY"):
        parser.error("Set OPENAI_API_KEY first (API billing is separate from ChatGPT).")
    messages = [(who, clean_speech(text, include_actions=not args.remove_actions)) for who, text in parse_messages(args.transcript.read_text(encoding="utf-8-sig"))]
    messages = [(who, text) for who, text in messages if text]
    if not messages:
        parser.error("No Prompt/Response messages found in this export.")
    output = args.output or args.transcript.with_suffix(".mp3")
    output.parent.mkdir(parents=True, exist_ok=True)
    client = OpenAI()
    with tempfile.TemporaryDirectory(prefix="conversation_audio_") as tmp:
        directory = Path(tmp)
        audio_files = []
        for index, (speaker, text) in enumerate(messages, 1):
            for part, piece in enumerate(chunks(text), 1):
                mp3 = directory / f"{index:04d}_{part:03d}.mp3"
                wav = directory / f"{index:04d}_{part:03d}.wav"
                print(f"Generating message {index}/{len(messages)}, part {part} ({speaker})...", flush=True)
                with client.audio.speech.with_streaming_response.create(
                    model=MODEL, voice=VOICES[speaker], input=piece,
                    instructions=INSTRUCTIONS[speaker], response_format="mp3"
                ) as response:
                    response.stream_to_file(mp3)
                ffmpeg("-i", mp3, "-ar", "24000", "-ac", "1", "-c:a", "pcm_s16le", wav)
                audio_files.append(wav)
            if args.pause and index != len(messages):
                silence = directory / f"pause_{index:04d}.wav"
                ffmpeg("-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono",
                       "-t", str(args.pause), "-c:a", "pcm_s16le", silence)
                audio_files.append(silence)
        playlist = directory / "playlist.txt"
        # Relative filenames inside our private temporary directory: no shell expansion.
        playlist.write_text("".join(f"file '{p.name}'\n" for p in audio_files), encoding="utf-8")
        ffmpeg("-f", "concat", "-safe", "0", "-i", playlist,
               "-c:a", "libmp3lame", "-b:a", "128k", output.resolve())
    print(f"Created: {output.resolve()}")


if __name__ == "__main__":
    main()

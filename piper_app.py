"""Serve the local Piper text-to-speech page."""

import argparse
import base64
import io
import json
import logging
import tempfile
import wave
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from itertools import chain
from pathlib import Path
from threading import Lock

from generate import check_ffmpeg, conversation_messages, conversation_voice, render_conversation

MAX_TEXT = 50_000
MAX_EXPORT_BYTES = 8 * 1024 * 1024
VOICES = {
    "en_US-hfc_female-medium": "HFC Female",
    "en_US-amy-medium": "Amy",
    "en_US-hfc_male-medium": "HFC Male",
}
OPTIONAL_VOICES = {"en_US-amy-medium", "en_US-hfc_male-medium"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", type=Path, default=Path(__file__).with_name(".piper-voices"),
                        help="Directory with the Piper voice models and configs")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--open-browser", action="store_true", help="Open the page in the default browser")
    args = parser.parse_args()

    try:
        from piper_tts import PiperVoice, SynthesisConfig
        from speech_text import prepare_speech
    except ModuleNotFoundError as exc:
        parser.error(f"Missing dependency: {exc.name}. See README.md for Piper setup.")

    voices = {}
    for name in VOICES:
        model = args.models / f"{name}.onnx"
        missing = next(
            (path for path in (model, model.with_suffix(".onnx.json")) if not path.is_file()),
            None,
        )
        if missing is not None:
            if name in OPTIONAL_VOICES:
                continue
            parser.error(f"Missing Piper voice file: {missing}. Run Start Piper.bat or see README.md.")
        voices[name] = PiperVoice.load(model)

    options = "\n".join(
        f'<option value="{name}">{VOICES[name]} · American English</option>'
        for name in voices
    )
    page_path = Path(__file__).with_name("piper.html")
    render_lock = Lock()

    class Handler(BaseHTTPRequestHandler):
        def send_body(self, status, content_type, body):
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def send_text(self, status, message):
            self.send_body(status, "text/plain; charset=utf-8", message.encode("utf-8"))

        def local_request(self):
            host = f"127.0.0.1:{self.server.server_port}"
            return self.headers.get("Host") == host and self.headers.get("Origin") in (None, f"http://{host}")

        def do_GET(self):
            if not self.local_request():
                self.send_text(403, "Open the page using the local URL printed in the terminal.")
            elif self.path == "/":
                try:
                    page = page_path.read_text(encoding="utf-8")
                except (OSError, UnicodeError):
                    logging.exception("Could not load the Piper page")
                    self.send_text(500, "Could not load the Piper page. Check piper.html.")
                    return
                self.send_body(200, "text/html; charset=utf-8",
                               page.replace("<!-- VOICE_OPTIONS -->", options).encode("utf-8"))
            else:
                self.send_text(404, "Page not found.")

        def do_POST(self):
            if not self.local_request():
                self.send_text(403, "Open the page using the local URL printed in the terminal.")
                return
            if self.path == "/conversation":
                self.synthesize_conversation()
                return
            if self.path != "/synthesize":
                self.send_text(404, "Page not found.")
                return
            if self.headers.get_content_type() != "application/json":
                self.send_text(415, "Expected JSON.")
                return

            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= MAX_TEXT * 12 + 1024:
                    self.send_text(413, "The request is empty or too large.")
                    return
                payload = json.loads(self.rfile.read(length))
                text = payload["text"].strip()
                voice = payload["voice"]
                speed = float(payload["speed"])
                filter_markdown = payload.get("filterMarkdown", True)
                engine = voices[voice]
                if not text or len(text) > MAX_TEXT or not 0.5 <= speed <= 2 or not isinstance(filter_markdown, bool):
                    raise ValueError
            except (AttributeError, KeyError, TypeError, ValueError):
                self.send_text(400, "Enter 1 to 50,000 characters and choose a supported voice and speed.")
                return

            sections = prepare_speech(text) if filter_markdown else [(False, text)]
            if not sections:
                self.send_text(422, "Piper found no spoken text after cleaning the Markdown.")
                return

            with render_lock:
                try:
                    config = SynthesisConfig(length_scale=engine.config.length_scale / speed)
                    chunks = (
                        (heading and index == 0, chunk)
                        for heading, spoken in sections
                        for index, chunk in enumerate(engine.synthesize(spoken, syn_config=config))
                    )
                    first = next(chunks, None)
                    if first is None:
                        self.send_text(422, "Piper found no spoken text. Try adding some words.")
                        return
                    _, audio_format = first
                    pause_frames = round(audio_format.sample_rate * 0.6)
                    heading_pause = bytes(
                        pause_frames * audio_format.sample_channels * audio_format.sample_width
                    )
                    with io.BytesIO() as audio:
                        with wave.open(audio, "wb") as output:
                            output.setnchannels(audio_format.sample_channels)
                            output.setsampwidth(audio_format.sample_width)
                            output.setframerate(audio_format.sample_rate)
                            for pause_before, chunk in chain((first,), chunks):
                                if pause_before:
                                    output.writeframes(heading_pause)
                                output.writeframes(chunk.audio_int16_bytes)
                        wav = audio.getvalue()
                except Exception:
                    logging.exception("Piper synthesis failed")
                    self.send_text(500, "Piper could not generate audio. See the terminal for details.")
                    return
            self.send_body(200, "audio/wav", wav)

        def synthesize_conversation(self):
            if self.headers.get_content_type() != "text/plain":
                self.send_text(415, "Expected a Markdown export as plain text.")
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= MAX_EXPORT_BYTES:
                    self.send_text(413, "Provide a Markdown export up to 8 MB.")
                    return
                transcript = self.rfile.read(length).decode("utf-8-sig")
                messages = conversation_messages(transcript)
            except UnicodeError:
                self.send_text(400, "Save or paste the Markdown export as UTF-8 text.")
                return
            except ValueError as exc:
                self.send_text(400, str(exc))
                return
            try:
                check_ffmpeg()
            except ValueError as exc:
                self.send_text(503, str(exc))
                return

            speaker_voices = {
                speaker: conversation_voice(speaker, voices.__contains__)
                for speaker in dict.fromkeys(who for who, _ in messages)
            }
            missing = next((name for name in speaker_voices.values() if name not in voices), None)
            if missing is not None:
                self.send_text(503, f"Missing Piper voice {missing}. Stop Piper and reopen it with Start Piper.bat.")
                return
            engines = {speaker: voices[name] for speaker, name in speaker_voices.items()}
            # HTTP/1.0 closes the connection after the final event.
            self.send_response(200)
            self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()

            def send_event(**event):
                self.wfile.write((json.dumps(event) + "\n").encode("utf-8"))

            def report(index, total, speaker):
                send_event(status=f"Generating message {index} of {total}…")

            try:
                send_event(status="Waiting for Piper…")
                with tempfile.TemporaryDirectory(prefix="piper_export_") as directory:
                    output = Path(directory) / "conversation.mp3"
                    with render_lock:
                        render_conversation(messages, engines, output, progress=report)
                    with output.open("rb") as audio:
                        while chunk := audio.read(48 * 1024):
                            send_event(audio=base64.b64encode(chunk).decode("ascii"))
                send_event(done=True)
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                return
            except Exception:
                logging.exception("Conversation synthesis failed")
                send_event(error="Piper could not generate the conversation audio. See the terminal for details.")

    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        url = f"http://127.0.0.1:{server.server_port}/"
        print(f"Piper is ready at {url}", flush=True)
        if args.open_browser and not webbrowser.open(url):
            print(f"Open {url} in your browser.", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()

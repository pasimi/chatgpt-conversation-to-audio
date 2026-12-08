"""Serve the local Kokoro text-to-speech page."""

import argparse
import io
import json
import logging
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock


MAX_TEXT = 50_000
VOICES = {"bf_emma": "en-gb", "bm_daniel": "en-gb", "af_heart": "en-us", "am_echo": "en-us"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", type=Path, required=True, help="Directory with the Kokoro model and voices")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--open-browser", action="store_true", help="Open the page in the default browser")
    args = parser.parse_args()

    model_path = args.models / "kokoro-v1.0.onnx"
    voices_path = args.models / "voices-v1.0.bin"
    for path in (model_path, voices_path):
        if not path.is_file():
            parser.error(f"Missing model file: {path}")

    try:
        import soundfile
        from kokoro_onnx import Kokoro
    except ModuleNotFoundError as exc:
        parser.error(f"Missing dependency: {exc.name}. Use the Kokoro project's Python environment.")

    page = Path(__file__).with_name("kokoro.html").read_bytes()
    kokoro = Kokoro(str(model_path), str(voices_path))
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
                self.send_body(200, "text/html; charset=utf-8", page)
            else:
                self.send_text(404, "Page not found.")

        def do_POST(self):
            if not self.local_request():
                self.send_text(403, "Open the page using the local URL printed in the terminal.")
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
                lang = VOICES[voice]
                if not text or len(text) > MAX_TEXT or not 0.5 <= speed <= 2:
                    raise ValueError
            except (AttributeError, KeyError, TypeError, ValueError):
                self.send_text(400, "Enter 1 to 50,000 characters and choose a supported voice and speed.")
                return

            with render_lock:
                try:
                    samples, rate = kokoro.create(text, voice=voice, speed=speed, lang=lang)
                    if not len(samples):
                        self.send_text(422, "Kokoro found no spoken text. Try adding some words.")
                        return
                    with io.BytesIO() as audio:
                        soundfile.write(audio, samples, rate, format="WAV")
                        wav = audio.getvalue()
                except Exception:
                    logging.exception("Kokoro synthesis failed")
                    self.send_text(500, "Kokoro could not generate audio. See the terminal for details.")
                    return
            self.send_body(200, "audio/wav", wav)

    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        url = f"http://127.0.0.1:{server.server_port}/"
        print(f"Kokoro is ready at {url}", flush=True)
        if args.open_browser and not webbrowser.open(url):
            print(f"Open {url} in your browser.", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()

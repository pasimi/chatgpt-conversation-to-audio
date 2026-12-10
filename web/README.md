# Local Speech — browser prototype

A static React/Vite proof of concept using Piper neural speech synthesis through @realtimex/piper-tts-web 1.1.1 (ONNX Runtime Web + WebAssembly). No inference server or API key. Model and runtime downloads are handled by the library; model caching uses browser origin-private storage. The actual network behavior and cache reuse need browser verification.

## Run

Use Node 22.12+ (or a newer supported LTS). In this directory:

    npm install
    npm run dev

For production:

    npm run build
    npm run preview

Commit the generated package-lock.json after a successful install.

## Cloudflare Pages (Free)

Connect the GitHub repository in Workers & Pages, select Pages, choose React/Vite, set root directory to web, build command to npm run build, output directory to dist, and NODE_VERSION to 22. Deploy this branch as a preview first. A public repository is not needed for Pages Git integration if the integration has access.

Do not upload model weights to Pages: the asset limit is 25 MiB. Inspect dist for oversize runtime assets before deploying. The runtime and model are downloaded from external hosts by the library; verify their URLs, CORS, availability, and usage terms. No paid services or Pages Functions are required.

## Before publication

- [ ] Install, build and run locally; synthesize a short and a longer passage.
- [ ] Verify WAV playback/download, failures, repeat generation, and model cache reuse in Chrome/Edge and Firefox.
- [ ] Inspect Network requests to confirm input text is not transmitted.
- [ ] Review the exact runtime/phonemizer licenses and the exact model revision downloaded by the library.
- [ ] Review existing private repository content and full history before changing visibility; use a fresh public repository with only sanitized files if necessary.
- [ ] Deploy a preview and repeat the smoke test.

Voice: en_US-joe-medium is selected for this prototype because the current upstream model card specifies CC0 training data. The runtime may fetch an older mirror; verify that exact artifact before release. HFC Female's training dataset is CC BY-NC-SA 4.0, so it is intentionally excluded pending review. Amy also requires review.

This prototype supports plain text and WAV output only. Markdown preprocessing, additional voice selection, synthesis speed, and a worker for responsive inference are follow-up work. Existing Python files are untouched. No browser execution has been verified yet.

References:
- https://github.com/therealtimex/piper-tts-web
- https://huggingface.co/rhasspy/piper-voices/blob/main/en/en_US/joe/medium/MODEL_CARD
- https://huggingface.co/rhasspy/piper-voices/blob/main/en/en_US/hfc_female/medium/MODEL_CARD
- https://developers.cloudflare.com/pages/configuration/build-configuration/
- https://developers.cloudflare.com/pages/platform/limits/

# Local Piper Text-to-Speech

Turn pasted text into a WAV or a Markdown chat export into a two-voice MP3. Piper runs on your computer and the browser connects only to the local app. Generation works offline after setup and needs no API key.

## Set up on Windows

1. Install [Python 3.12 for Windows](https://www.python.org/downloads/windows/) with the `py` launcher.
2. Open PowerShell in the repository folder and run:

   ```powershell
   py setup_piper.py
   py start_piper.py
   ```

The first command creates a virtual environment, installs dependencies, and downloads HFC Female and HFC Male from upstream. Run the second command whenever you want to open the app. Keep the terminal open while using it and press Ctrl+C to stop it.

Windows also has double-click launchers for [setup](Setup%20Piper.bat) and [start](Start%20Piper.bat).

Install [FFmpeg](https://ffmpeg.org/download.html) and add it to PATH for conversation MP3s.

## Use the app

- **Text to audio** opens by default. Paste text, choose a voice and speed, and select **Generate audio**. Play the result or download a WAV. Leave **Filter Markdown** on to strip formatting, links' URLs, and emoji while retaining readable text and pauses before headings.
- **ChatGPT conversation** includes a link to [ChatGPT Exporter](https://chromewebstore.google.com/detail/chatgpt-exporter-chatgpt/ilmdofdhpnhffldihboadndccenlnfll). Export as Markdown, then upload or paste it. Keep the `## Prompt:` and `## Response:` headings. Select **Generate MP3** to hear prompts in HFC Male and responses in HFC Female. Amy is an optional prompt fallback.

<details>
<summary>Optional command-line conversion and Amy voice setup</summary>

To convert an export from PowerShell, run the following from the repository root. The MP3 is saved beside the source by default. Use `--output` to change its path, `--pause` to set the gap in seconds, or `--remove-actions` to skip single-asterisk actions.

```powershell
& .\.piper-venv\Scripts\python.exe generate.py "C:\path\to\conversation.md"
```

To add Amy to the voice selector, download it and restart the app.

```powershell
& .\.piper-venv\Scripts\python.exe -m piper_tts.download_voices --data-dir .piper-voices en_US-amy-medium
```

</details>

## Licensing

This repository contains no voice weights. Setup downloads models directly from upstream into the ignored `.piper-voices` folder. Treat the engine and each voice as separate components when checking terms for your intended use.
The source code in this repository does not currently have a separate license.

- [Piper engine](https://github.com/OHF-Voice/piper1-gpl) is distributed under GPL-3.0.
- [HFC Female](https://huggingface.co/rhasspy/piper-voices/blob/main/en/en_US/hfc_female/medium/MODEL_CARD) and [HFC Male](https://huggingface.co/rhasspy/piper-voices/blob/main/en/en_US/hfc_male/medium/MODEL_CARD) list [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) for their training dataset. The cards also identify the Lessac training base. See the [Piper voice licensing guidance](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/COMMERCIAL_USE.md) for how to evaluate the terms.
- [Amy](https://huggingface.co/rhasspy/piper-voices/blob/main/en/en_US/amy/medium/MODEL_CARD) has separate dataset terms. Piper's guidance identifies its recordings as having no documented license.

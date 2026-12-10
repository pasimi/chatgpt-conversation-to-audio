# ChatGPT conversation to audio

## Read pasted text with Piper

Double-click [Start Piper.bat](Start%20Piper.bat) to open the local page in your default browser. Paste English text, choose HFC Female (the default), Amy, or HFC Male if installed, set a speech speed, then select **Generate audio** to play or download a WAV. Piper generates speech on your CPU using the downloaded voice models. Keep the launcher window open and press Ctrl+C to stop it.

**Filter Markdown** is on by default. With filtering on, Piper reads headings, list items, table cells, and link labels as text. It inserts 0.6 seconds of silence before each spoken heading and skips formatting markers, web addresses, and emojis. Turn filtering off to pass the pasted text directly to Piper.

On a fresh checkout, install [uv](https://docs.astral.sh/uv/getting-started/installation/) and run these one-time setup commands from this folder in PowerShell.

```powershell
uv venv --python 3.12 .piper-venv
uv pip install --python .piper-venv/Scripts/python.exe -r piper-requirements.txt
New-Item -ItemType Directory -Force .piper-voices
& .\.piper-venv\Scripts\python.exe -B -m piper_tts.download_voices --data-dir .piper-voices en_US-hfc_female-medium en_US-amy-medium en_US-hfc_male-medium
```

If Piper is already set up, run this command from the project folder and restart the launcher to add HFC Male.

```powershell
& .\.piper-venv\Scripts\python.exe -B -m piper_tts.download_voices --data-dir .piper-voices en_US-hfc_male-medium
```

## Convert an exported ChatGPT conversation

In the local page, open **ChatGPT conversation** for the export guide and Chrome extension link. Choose a UTF-8 Markdown file or paste the exported Markdown, then select **Generate MP3**. The page shows progress by message and offers playback and download when the MP3 is ready. This mode requires FFmpeg on your PATH and accepts exports up to 8 MB.

### Command-line workflow

A small Python script that turns an exported ChatGPT conversation into one MP3 using local Piper voices. It reads your prompts in HFC Male (or Amy if HFC Male is unavailable) and Sophie's replies in HFC Female, with a short pause between messages.

### 1. Export the chat as Markdown

Open the conversation in Chrome, select the messages you want to hear, and choose **Markdown** in the export menu. [Get ChatGPT Exporter from the Chrome Web Store](https://chromewebstore.google.com/detail/chatgpt-exporter-chatgpt/ilmdofdhpnhffldihboadndccenlnfll).

Save the export as `conversation.md` in this folder, or use the full path to the downloaded file in the command below. The script looks for these exact headings on their own lines.

```markdown
## Prompt:
Can you tell me a short story?

## Response:
Once upon a time, a little cat found a sunbeam.
```

### 2. Set up Piper and FFmpeg

Use the Piper setup above to install the virtual environment and voice models. Install FFmpeg and add it to your PATH. Verify that PowerShell can find it.

```powershell
ffmpeg -version
```

Piper generates speech on your computer and FFmpeg joins it into an MP3. Both steps run locally.

### 3. Generate the MP3

```powershell
& .\.piper-venv\Scripts\python.exe generate.py "conversation.md"
```

This creates `conversation.mp3` next to the Markdown file. By default, the script reads single-asterisk actions like `*purrs*` aloud and pauses for 0.6 seconds between messages.

```powershell
& .\.piper-venv\Scripts\python.exe generate.py "conversation.md" --output "chat.mp3" --remove-actions --pause 1
```

This example saves to `chat.mp3`, skips single-asterisk actions, and pauses for one second between messages. If the script reports that it found no messages, open the export in a text editor and check for the `## Prompt:` and `## Response:` headings shown above.

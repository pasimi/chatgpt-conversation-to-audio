# ChatGPT conversation to audio

## Read pasted text with Kokoro

The local Kokoro page turns pasted English text into a WAV file. Choose a voice and speech speed, select **Generate audio**, then play the result or download it. Speech generation runs on your computer.

On Windows, double-click [Start Kokoro.bat](Start%20Kokoro.bat) to reuse the existing Kokoro installation and open the page in your default browser. Keep the launcher window open while using the page and press Ctrl+C to stop it.

You can also start it from PowerShell.

```powershell
& "C:\Repositories\tts\.venv\Scripts\python.exe" kokoro_app.py --models "C:\Repositories\tts\models"
```

Open [the local Kokoro page](http://127.0.0.1:8765/) once the terminal says it is ready. Keep the terminal open while using the page and press Ctrl+C to stop it.

For a separate setup, install `kokoro-onnx` and `soundfile` in a Python environment and run `python kokoro_app.py --models "path\to\models"` from that environment. The folder needs `kokoro-v1.0.onnx` and `voices-v1.0.bin`.

## Convert an exported ChatGPT conversation

A small Python script that turns an exported ChatGPT conversation into one MP3. It reads your prompts in the `echo` voice and Sophie's replies in the `shimmer` voice, with a short pause between messages.

### 1. Export the chat as Markdown

Open the conversation in Chrome, select the messages you want to hear, and choose **Markdown** in the export menu. [Get ChatGPT Exporter from the Chrome Web Store](https://chromewebstore.google.com/detail/chatgpt-exporter-chatgpt/ilmdofdhpnhffldihboadndccenlnfll).

Save the export as `conversation.md` in this folder, or use the full path to the downloaded file in the command below. The script looks for these exact headings on their own lines.

```markdown
## Prompt:
Can you tell me a short story?

## Response:
Once upon a time, a little cat found a sunbeam.
```

### 2. Set up Python and FFmpeg

Install Python and put FFmpeg on your PATH. From this folder, run the following in PowerShell.

```powershell
python -m pip install openai
ffmpeg -version
```

Set your OpenAI API key in the same PowerShell window. This prompt hides the key as you type or paste it.

```powershell
$env:OPENAI_API_KEY = [System.Net.NetworkCredential]::new('', (Read-Host 'OpenAI API key' -AsSecureString)).Password
```

The script sends the cleaned conversation text to OpenAI's `gpt-4o-mini-tts` model. API usage is billed separately from ChatGPT. FFmpeg joins the generated audio on your computer.

### 3. Generate the MP3

```powershell
python generate.py "conversation.md"
```

This creates `conversation.mp3` next to the Markdown file. By default, the script reads single-asterisk actions like `*purrs*` aloud and pauses for 0.6 seconds between messages.

```powershell
python generate.py "conversation.md" --output "chat.mp3" --remove-actions --pause 1
```

This example saves to `chat.mp3`, skips single-asterisk actions, and pauses for one second between messages. If the script reports that it found no messages, open the export in a text editor and check for the `## Prompt:` and `## Response:` headings shown above.

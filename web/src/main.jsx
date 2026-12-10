import React, { useEffect, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import './style.css';

const VOICE = 'en_US-joe-medium';
const MAX_LENGTH = 4000;

function App() {
  const [text, setText] = useState('Hello! This speech is generated on your own device.');
  const [status, setStatus] = useState('Ready. The first run downloads the voice model.');
  const [busy, setBusy] = useState(false);
  const [audioUrl, setAudioUrl] = useState('');
  const [error, setError] = useState('');
  const lock = useRef(false);
  useEffect(() => () => { if (audioUrl) URL.revokeObjectURL(audioUrl); }, [audioUrl]);

  async function generate(event) {
    event.preventDefault();
    if (lock.current || !text.trim()) return;
    lock.current = true;
    setBusy(true);
    setError('');
    setStatus('Loading speech engine and model…');
    setAudioUrl('');
    try {
      const tts = await import('@realtimex/piper-tts-web');
      const wav = await tts.predict({ text: text.trim(), voiceId: VOICE }, (p) => {
        if (Number.isFinite(p.total) && p.total > 0) {
          setStatus('Downloading model… ' + Math.min(100, Math.round(100 * p.loaded / p.total)) + '%');
        } else {
          setStatus('Preparing voice model…');
        }
      });
      if (!(wav instanceof Blob) || !wav.size) throw new Error('The speech engine returned no audio.');
      setAudioUrl(URL.createObjectURL(wav));
      setStatus('Audio ready.');
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
      setStatus('Generation failed. Check your browser and connection, then retry.');
    } finally {
      lock.current = false;
      setBusy(false);
    }
  }

  return <main>
    <header><span className="eyebrow">ON-DEVICE AI</span><h1>Local Speech</h1>
      <p>Turn text into speech with Piper, right in your browser.</p></header>
    <form onSubmit={generate}>
      <label htmlFor="text">Your text</label>
      <textarea id="text" value={text} onChange={e => setText(e.target.value)} maxLength={MAX_LENGTH} rows={9} />
      <div className="meta"><span>English · Joe</span><span>{text.length} / {MAX_LENGTH}</span></div>
      <button disabled={busy || !text.trim()}>{busy ? 'Generating…' : 'Generate audio'}</button>
    </form>
    <p role="status" aria-live="polite" className="status">{status}</p>
    {error && <p role="alert" className="error">{error}</p>}
    {audioUrl && <section className="result"><audio controls src={audioUrl} /><a className="download" href={audioUrl} download="speech.wav">Download WAV</a></section>}
    <footer>Speech inference runs locally. The first use needs internet access to fetch the runtime and voice model. <a href="https://github.com/OHF-Voice/piper1-gpl">Piper</a> · <a href="https://github.com/therealtimex/piper-tts-web">Browser runtime</a> · <a href="https://huggingface.co/rhasspy/piper-voices/blob/main/en/en_US/joe/medium/MODEL_CARD">Voice information</a></footer>
  </main>;
}
createRoot(document.getElementById('root')).render(<App />);

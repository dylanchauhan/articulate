# Articulate

**Speak like the people who inspire you.** A speech coaching app that compares delivery techniques to your inspiration while keeping your voice your own.

## Run locally

1. Use Python 3.11 or newer and install `requirements.txt`.
2. Copy `.env.example` to `.env`; add `ELEVENLABS_API_KEY` for transcription.
3. Start the app: `python -m streamlit run app.py`.
4. Analyze a reference recording, then upload or record your own take.

WAV, MP3, M4A, MP4 and MOV are supported, up to 180 seconds and 100 MB by default. The API key is read server side. Audio and analysis remain in the active Streamlit session; no cloud database is required. Scribe transcription requires an ElevenLabs key and internet access.

## Tests

`python -m pytest -q`

The offline unit tests cover deterministic timing metrics and score behavior. Live transcription requires a configured key and is not part of the default test suite.

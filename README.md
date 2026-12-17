# Nightsounds Archiver

A local catalog for Nightsounds broadcasts. This first version finds the current
and recent broadcasts on the Nightsounds website, downloads selected audio, and
transcribes it locally with Whisper. Original air dates, topic research, and
music identification are not yet implemented; unknown values are not guesses.

## Run

Install [uv](https://docs.astral.sh/uv/) and run:

```sh
uv sync
uv run nightsounds-archiver
```

On the initial development machine, the application is also available as
**Nightsounds Archiver** in the application launcher.

Downloading and transcribing require internet access and local `ffmpeg`,
`whisper-cli`, and the English model at
`~/.local/share/whisper.cpp/models/ggml-small.en.bin`, respectively. Audio and
the SQLite database live in `$XDG_DATA_HOME/nightsounds-archiver` (normally
`~/.local/share/nightsounds-archiver`). Transcription is performed locally and
may take some time. The app does not send audio to SongRec.

| Shortcut | Action |
|---|---|
| Ctrl+R | Check for broadcasts |
| Ctrl+Q | Close after current work finishes |

Check the applicable copyright and website terms before sharing recordings or
transcripts.

## Tests

```sh
uv run python -m unittest discover -s tests -v
```

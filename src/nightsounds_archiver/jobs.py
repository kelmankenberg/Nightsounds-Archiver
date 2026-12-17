from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from urllib.request import Request, urlopen

from .broadcasts import SITE

MODEL = Path.home() / ".local/share/whisper.cpp/models/ggml-small.en.bin"


def download(url: str, directory: Path, program_id: int) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / f"{program_id}.mp3"
    if target.exists():
        raise FileExistsError(f"Audio file already exists: {target}. It was not overwritten.")
    request = Request(url, headers={"User-Agent": "NightsoundsArchiver/0.1"})
    temporary = None
    try:
        with urlopen(request, timeout=60) as response:
            if response.headers.get_content_type() not in ("audio/mpeg", "audio/mp3", "application/octet-stream"):
                raise ValueError("The server did not return an MP3 audio file.")
            with tempfile.NamedTemporaryFile(dir=directory, suffix=".part", delete=False) as out:
                temporary = Path(out.name)
                shutil.copyfileobj(response, out)
        if not temporary.stat().st_size:
            raise ValueError("The downloaded audio file is empty.")
        # A hard link avoids replacing a file created while the download ran.
        os.link(temporary, target)
        return target
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def transcribe(audio_path: Path, model: Path = MODEL) -> str:
    if not audio_path.is_file():
        raise FileNotFoundError(f"Audio file not found: {audio_path}")
    if not model.is_file():
        raise FileNotFoundError(f"Whisper model not found: {model}")
    for tool in ("ffmpeg", "whisper-cli"):
        if not shutil.which(tool):
            raise FileNotFoundError(f"Required tool not found: {tool}")
    with tempfile.TemporaryDirectory(prefix="nightsounds-") as directory:
        wav = Path(directory) / "audio.wav"
        output = Path(directory) / "transcript"
        _run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(audio_path),
              "-ar", "16000", "-ac", "1", "-c:a", "pcm_s16le", str(wav)])
        _run(["whisper-cli", "-ng", "-m", str(model), "-f", str(wav),
              "-l", "en", "-otxt", "-of", str(output), "-nt"])
        text = output.with_suffix(".txt").read_text(encoding="utf-8").strip()
        if not text:
            raise ValueError("Whisper returned an empty transcript.")
        return text


def _run(command: list[str]) -> None:
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    if result.returncode:
        detail = result.stderr.strip()[-3000:] or result.stdout.strip()[-3000:]
        raise RuntimeError(f"{Path(command[0]).name} failed: {detail}")

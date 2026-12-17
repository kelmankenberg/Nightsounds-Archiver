import tempfile
import unittest
from email.message import Message
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

from nightsounds_archiver.jobs import download, transcribe


class JobTests(unittest.TestCase):
    def test_download_saves_mp3_and_cleans_up_temporary_file(self):
        response = BytesIO(b"sample audio")
        response.headers = Message()
        response.headers["Content-Type"] = "audio/mpeg"
        with tempfile.TemporaryDirectory() as directory:
            with patch("nightsounds_archiver.jobs.urlopen", return_value=response):
                target = download("https://example.com/audio.mp3", Path(directory), 7)
            self.assertEqual(target.read_bytes(), b"sample audio")
            self.assertEqual(list(Path(directory).iterdir()), [target])

    def test_download_never_overwrites_existing_audio(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "1.mp3"
            target.write_bytes(b"existing")
            with self.assertRaises(FileExistsError):
                download("https://example.com/audio.mp3", Path(directory), 1)
            self.assertEqual(target.read_bytes(), b"existing")

    def test_transcribe_runs_tools_and_reads_output(self):
        with tempfile.TemporaryDirectory() as directory:
            audio = Path(directory) / "audio.mp3"
            model = Path(directory) / "model.bin"
            audio.touch()
            model.touch()
            commands = []

            def run(command):
                commands.append(command)
                if command[0] == "whisper-cli":
                    Path(command[command.index("-of") + 1] + ".txt").write_text("Example speech")

            with patch("nightsounds_archiver.jobs.shutil.which", return_value="/usr/bin/tool"), \
                    patch("nightsounds_archiver.jobs._run", side_effect=run):
                self.assertEqual(transcribe(audio, model), "Example speech")
            self.assertEqual([command[0] for command in commands], ["ffmpeg", "whisper-cli"])
            self.assertIn("-ng", commands[1])


if __name__ == "__main__":
    unittest.main()

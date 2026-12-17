import tempfile
import unittest
from pathlib import Path

from nightsounds_archiver.broadcasts import parse_broadcasts
from nightsounds_archiver.catalog import Catalog

HTML = """
<div><audio class="todayclip"><source src="clips/today.mp3"></audio></div>
<div class="todayclip"><h1>Today's title</h1><h3>12/17/2026</h3></div>
<div>
  <h2>Previous Broadcasts</h2>
  <div>12/15/26 - First episode</div><div><audio><source src="clips/first.mp3"></audio></div>
  <div>12/15/26 - Podcast Special - Other title</div><div><audio><source src="clips/special.mp3"></audio></div>
</div>
<div><h2>Other</h2><audio><source src="clips/other.mp3"></audio></div>
"""


class BroadcastTests(unittest.TestCase):
    def test_extracts_available_broadcasts_including_same_day_special(self):
        items = parse_broadcasts(HTML)
        self.assertEqual(len(items), 3)
        self.assertEqual(items[0]["broadcast_date"], "2026-12-17")
        self.assertEqual(items[1]["title"], "First episode")
        self.assertEqual(items[2]["title"], "Podcast Special - Other title")
        self.assertEqual(items[2]["audio_url"], "https://www.nightsoundsradio.org/clips/special.mp3")

    def test_rejects_unexpected_or_missing_sources(self):
        with self.assertRaises(ValueError):
            parse_broadcasts("<html></html>")
        with self.assertRaises(ValueError):
            parse_broadcasts(HTML.replace("clips/today.mp3", "https://elsewhere.example/test.mp3"))


class CatalogTests(unittest.TestCase):
    def test_refresh_preserves_download_transcript_and_unidentified_status(self):
        with tempfile.TemporaryDirectory() as directory:
            catalog = Catalog(Path(directory) / "catalog.db")
            items = parse_broadcasts(HTML)
            catalog.add_broadcasts(items)
            item = next(p for p in catalog.programs() if p["audio_url"].endswith("today.mp3"))
            catalog.set_audio(item["id"], Path("/tmp/example.mp3"))
            catalog.set_transcript(item["id"], "A sample transcript")
            with catalog.connection:
                catalog.connection.execute(
                    "UPDATE programs SET music_status='unidentified' WHERE id=?", (item["id"],)
                )
                catalog.connection.execute(
                    "INSERT INTO songs(program_id, status) VALUES (?, 'unidentified')", (item["id"],)
                )
            items[0]["title"] = "Corrected title"
            catalog.add_broadcasts(items)
            updated = catalog.get(item["id"])
            self.assertEqual(updated["title"], "Corrected title")
            self.assertEqual(updated["audio_path"], "/tmp/example.mp3")
            self.assertEqual(updated["transcript"], "A sample transcript")
            self.assertEqual(updated["music_status"], "unidentified")
            self.assertEqual(catalog.connection.execute("SELECT COUNT(*) FROM songs").fetchone()[0], 1)


if __name__ == "__main__":
    unittest.main()

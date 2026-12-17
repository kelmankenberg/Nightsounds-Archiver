from __future__ import annotations

import sqlite3
from pathlib import Path


class Catalog:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(path)
        self.connection.row_factory = sqlite3.Row
        self.connection.executescript(
            """
            PRAGMA foreign_keys = ON;
            CREATE TABLE IF NOT EXISTS programs (
                id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                broadcast_date TEXT NOT NULL,
                audio_url TEXT NOT NULL UNIQUE,
                audio_path TEXT,
                transcript TEXT,
                topic TEXT,
                original_air_date TEXT,
                original_air_date_source TEXT,
                music_status TEXT NOT NULL DEFAULT 'not_analyzed'
                    CHECK(music_status IN ('not_analyzed', 'identified', 'unidentified'))
            );
            CREATE TABLE IF NOT EXISTS songs (
                id INTEGER PRIMARY KEY,
                program_id INTEGER NOT NULL REFERENCES programs(id) ON DELETE CASCADE,
                start_seconds REAL,
                end_seconds REAL,
                title TEXT,
                artist TEXT,
                status TEXT NOT NULL CHECK(status IN ('identified', 'unidentified')),
                source TEXT,
                notes TEXT
            );
            """
        )
        self.connection.commit()

    def add_broadcasts(self, broadcasts: list[dict]) -> None:
        with self.connection:
            self.connection.executemany(
                """INSERT INTO programs (title, broadcast_date, audio_url)
                   VALUES (:title, :broadcast_date, :audio_url)
                   ON CONFLICT(audio_url) DO UPDATE SET
                       title=excluded.title, broadcast_date=excluded.broadcast_date""",
                broadcasts,
            )

    def programs(self) -> list[dict]:
        rows = self.connection.execute(
            "SELECT * FROM programs ORDER BY broadcast_date DESC, id DESC"
        ).fetchall()
        return [dict(row) for row in rows]

    def get(self, program_id: int) -> dict:
        row = self.connection.execute(
            "SELECT * FROM programs WHERE id = ?", (program_id,)
        ).fetchone()
        if row is None:
            raise ValueError("This program is no longer in the catalog.")
        return dict(row)

    def set_audio(self, program_id: int, path: Path) -> None:
        with self.connection:
            self.connection.execute(
                "UPDATE programs SET audio_path = ? WHERE id = ?", (str(path), program_id)
            )

    def set_transcript(self, program_id: int, transcript: str) -> None:
        with self.connection:
            self.connection.execute(
                "UPDATE programs SET transcript = ? WHERE id = ?", (transcript, program_id)
            )

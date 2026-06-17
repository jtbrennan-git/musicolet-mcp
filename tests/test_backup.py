from __future__ import annotations

import csv
import sqlite3
import zipfile
from contextlib import closing
from pathlib import Path

from Crypto.Cipher import Blowfish

from musicolet_mcp.backup import KEY, decrypt_blob, extract_metrics


def _encrypt_blob(data: bytes) -> bytes:
    pad = Blowfish.block_size - (len(data) % Blowfish.block_size)
    padded = data + bytes([pad]) * pad
    return Blowfish.new(KEY, Blowfish.MODE_ECB).encrypt(padded)


def _song_db(path: Path) -> None:
    with closing(sqlite3.connect(path)) as conn:
        conn.execute(
            """
            CREATE TABLE TABLE_SONGS (
              COL_TITLE TEXT,
              COL_ARTIST TEXT,
              COL_ALBUM TEXT,
              album_artist TEXT,
              COL_GENRE TEXT,
              COL_YEAR INTEGER,
              COL_DURATION INTEGER,
              COL_TRACK_NO INTEGER,
              COL_NUM_PLAYED INTEGER,
              COL_NUM_PLAYED_W INTEGER,
              COL_NUM_PLAYED_M INTEGER,
              COL_NUM_PLAYED_Y INTEGER,
              COL_LAST_PLAYED INTEGER,
              COL_RATING INTEGER,
              COL_LOGPATH TEXT,
              COL_PATH TEXT
            )
            """
        )
        conn.executemany(
            "INSERT INTO TABLE_SONGS VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            [
                (
                    "Synthetic Song A",
                    "Synthetic Artist",
                    "Synthetic Album",
                    "Synthetic Artist",
                    "Test",
                    2026,
                    180000,
                    1,
                    7,
                    1,
                    3,
                    7,
                    1780000000000,
                    4,
                    "Storage/primary/Music/Synthetic Song A.mp3",
                    "",
                ),
                (
                    "Synthetic Song B",
                    "Another Artist",
                    "Another Album",
                    "Another Artist",
                    "Test",
                    2026,
                    210000,
                    2,
                    2,
                    0,
                    1,
                    2,
                    1770000000000,
                    0,
                    "Storage/primary/Music/Synthetic Song B.mp3",
                    "",
                ),
            ],
        )
        conn.commit()


def _period_db(path: Path) -> None:
    with closing(sqlite3.connect(path)) as conn:
        conn.execute("CREATE TABLE PLAY_COUNTS (COL_PATH TEXT, COL_NUM_PLAYED INTEGER)")
        conn.executemany(
            "INSERT INTO PLAY_COUNTS VALUES (?,?)",
            [
                ("Storage/primary/Music/Synthetic Song A.mp3", 3),
                ("Storage/primary/Music/Synthetic Song B.mp3", 1),
            ],
        )
        conn.commit()


def _backup_zip(tmp_path: Path) -> Path:
    song_db = tmp_path / "DB_SONGS_LOG"
    period_db = tmp_path / "PCs_M_2026.6"
    _song_db(song_db)
    _period_db(period_db)
    backup = tmp_path / "synthetic_backup.zip"
    with zipfile.ZipFile(backup, "w") as zf:
        zf.writestr("DB_SONGS_LOG", _encrypt_blob(song_db.read_bytes()))
        zf.writestr("PCs_M_2026.6", _encrypt_blob(period_db.read_bytes()))
        zf.writestr("0.qstk", _encrypt_blob(b'{"synthetic": true}'))
    return backup


def test_decrypt_blob_round_trips() -> None:
    payload = b'{"hello": "world"}'
    assert decrypt_blob(_encrypt_blob(payload)) == payload


def test_extract_metrics_from_synthetic_backup(tmp_path: Path) -> None:
    backup = _backup_zip(tmp_path)
    out_dir = tmp_path / "out"

    summary = extract_metrics(backup, out_dir)

    assert summary["songs_in_db"] == 2
    assert summary["songs_with_total_plays"] == 2
    assert summary["total_play_count"] == 9
    assert summary["period_rows"] == 2
    assert not (out_dir / "decrypted").exists()

    with (out_dir / "musicolet_top_tracks.csv").open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    assert rows[0]["title"] == "Synthetic Song A"
    assert rows[0]["phone_path"] == "/storage/emulated/0/Music/Synthetic Song A.mp3"


def test_keep_decrypted_debug_output(tmp_path: Path) -> None:
    backup = _backup_zip(tmp_path)
    out_dir = tmp_path / "out"

    extract_metrics(backup, out_dir, keep_decrypted=True)

    assert (out_dir / "decrypted" / "DB_SONGS_LOG").exists()

from __future__ import annotations

import csv
import json
import re
import sqlite3
import zipfile
from collections import Counter, defaultdict
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from Crypto.Cipher import Blowfish

KEY = b"JSTMUSIC_2"
SQLITE_HEADER = b"SQLite format 3\x00"
SONG_DB_NAME = "DB_SONGS_LOG"
PERIOD_RE = re.compile(r"PCs_([MWY])_(\d{4})(?:\.(\d+))?$")


def decrypt_blob(data: bytes) -> bytes:
    """Decrypt a Musicolet backup member if it is Blowfish/ECB padded data."""
    if len(data) % Blowfish.block_size:
        return data
    cipher = Blowfish.new(KEY, Blowfish.MODE_ECB)
    plain = cipher.decrypt(data)
    if not plain:
        return plain
    pad = plain[-1]
    if 1 <= pad <= Blowfish.block_size and plain.endswith(bytes([pad]) * pad):
        plain = plain[:-pad]
    return plain


def looks_sqlite(data: bytes) -> bool:
    return data.startswith(SQLITE_HEADER)


def clean_json_bytes(data: bytes) -> bytes:
    stripped = data.strip(b"\x00\r\n\t ")
    if not stripped:
        return stripped
    end_obj = stripped.rfind(b"}")
    end_arr = stripped.rfind(b"]")
    end = max(end_obj, end_arr)
    if end >= 0:
        return stripped[: end + 1]
    return stripped


def decrypt_backup(backup_zip: str | Path, decrypted_dir: str | Path) -> list[Path]:
    backup_zip = Path(backup_zip)
    decrypted_dir = Path(decrypted_dir)
    decrypted_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    with zipfile.ZipFile(backup_zip, "r") as zf:
        for member in zf.infolist():
            if member.is_dir():
                continue
            raw = zf.read(member)
            decoded = decrypt_blob(raw)
            out_path = decrypted_dir / member.filename
            out_path.parent.mkdir(parents=True, exist_ok=True)
            if not looks_sqlite(decoded):
                decoded = clean_json_bytes(decoded)
            out_path.write_bytes(decoded)
            written.append(out_path)
    return written


def _columns(conn: sqlite3.Connection, table: str) -> set[str]:
    return {row[1] for row in conn.execute(f"PRAGMA table_info({_quote_ident(table)})")}


def _quote_ident(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def _first_table(conn: sqlite3.Connection) -> str | None:
    row = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name LIMIT 1"
    ).fetchone()
    return str(row[0]) if row else None


def _select_expr(columns: set[str], name: str, alias: str | None = None) -> str:
    alias = alias or name
    if name in columns:
        return f"{_quote_ident(name)} AS {_quote_ident(alias)}"
    return f"NULL AS {_quote_ident(alias)}"


def _duration(ms: Any) -> str:
    try:
        seconds = int(ms or 0) // 1000
    except (TypeError, ValueError):
        return ""
    if seconds <= 0:
        return ""
    minutes, rem = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{rem:02d}"
    return f"{minutes}:{rem:02d}"


def _ms_to_iso(ms: Any) -> str:
    try:
        value = int(ms or 0)
    except (TypeError, ValueError):
        return ""
    if value <= 0:
        return ""
    return datetime.fromtimestamp(value / 1000, tz=timezone.utc).isoformat()


def phone_path_from_log_path(log_path: str | None) -> str:
    if not log_path:
        return ""
    normalized = log_path.replace("\\", "/")
    marker = "Storage/primary/"
    if marker in normalized:
        return "/storage/emulated/0/" + normalized.split(marker, 1)[1]
    return normalized


def load_main_rows(db_path: str | Path) -> list[dict[str, Any]]:
    db_path = Path(db_path)
    if not db_path.exists():
        return []
    with closing(sqlite3.connect(db_path)) as conn:
        table = "TABLE_SONGS"
        tables = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        if table not in tables:
            table = _first_table(conn) or ""
        if not table:
            return []
        columns = _columns(conn, table)
        wanted = [
            ("COL_TITLE", "title"),
            ("COL_ARTIST", "artist"),
            ("COL_ALBUM", "album"),
            ("album_artist", "album_artist"),
            ("COL_GENRE", "genre"),
            ("COL_YEAR", "year"),
            ("COL_DURATION", "duration_ms"),
            ("COL_TRACK_NO", "track_no"),
            ("COL_NUM_PLAYED", "num_played_total"),
            ("COL_NUM_PLAYED_W", "num_played_week"),
            ("COL_NUM_PLAYED_M", "num_played_month"),
            ("COL_NUM_PLAYED_Y", "num_played_year"),
            ("COL_LAST_PLAYED", "last_played_ms"),
            ("COL_RATING", "rating"),
            ("COL_LOGPATH", "log_path"),
            ("COL_PATH", "path"),
        ]
        select_sql = ", ".join(_select_expr(columns, source, alias) for source, alias in wanted)
        rows = []
        for raw in conn.execute(f"SELECT {select_sql} FROM {_quote_ident(table)}"):
            item = dict(zip([alias for _, alias in wanted], raw))
            item["title"] = item.get("title") or ""
            item["artist"] = item.get("artist") or ""
            item["album"] = item.get("album") or ""
            item["duration"] = _duration(item.get("duration_ms"))
            item["last_played"] = _ms_to_iso(item.get("last_played_ms"))
            item["phone_path"] = phone_path_from_log_path(
                item.get("log_path") or item.get("path") or ""
            )
            item["musicolet_uri"] = ""
            rows.append(item)
        return rows


def _song_lookup(rows: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    lookup: dict[str, dict[str, Any]] = {}
    for row in rows:
        for key in (row.get("log_path"), row.get("path"), row.get("phone_path")):
            if key:
                lookup[str(key).replace("\\", "/")] = row
    return lookup


def _period_type(code: str) -> str:
    return {"M": "month", "W": "week", "Y": "year"}.get(code, code)


def load_period_rows(decrypted_dir: str | Path, songs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    decrypted_dir = Path(decrypted_dir)
    lookup = _song_lookup(songs)
    period_rows: list[dict[str, Any]] = []
    for candidate in sorted(decrypted_dir.rglob("PCs_*")):
        match = PERIOD_RE.match(candidate.name)
        if not match or not looks_sqlite(candidate.read_bytes()[:16]):
            continue
        code, year, bucket = match.groups()
        with closing(sqlite3.connect(candidate)) as conn:
            table = _first_table(conn)
            if not table:
                continue
            cols = _columns(conn, table)
            if "COL_PATH" not in cols or "COL_NUM_PLAYED" not in cols:
                continue
            period_values = list(
                conn.execute(f"SELECT COL_PATH, COL_NUM_PLAYED FROM {_quote_ident(table)}")
            )
            for path, plays in period_values:
                phone_path = phone_path_from_log_path(path)
                match_row = lookup.get(str(path).replace("\\", "/")) or lookup.get(phone_path)
                period_rows.append(
                    {
                        "period_file": candidate.name,
                        "period_type": _period_type(code),
                        "year": year,
                        "bucket": bucket or "",
                        "plays": int(plays or 0),
                        "title": (match_row or {}).get("title", ""),
                        "artist": (match_row or {}).get("artist", ""),
                        "album": (match_row or {}).get("album", ""),
                        "phone_path": phone_path,
                        "musicolet_uri": "",
                    }
                )
    return period_rows


def _write_csv(path: Path, rows: list[dict[str, Any]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def _sort_int(rows: list[dict[str, Any]], key: str) -> list[dict[str, Any]]:
    return sorted(rows, key=lambda row: int(row.get(key) or 0), reverse=True)


def _aggregate_period(period_rows: list[dict[str, Any]], period_type: str) -> list[dict[str, Any]]:
    totals: dict[tuple[str, str], int] = defaultdict(int)
    for row in period_rows:
        if row.get("period_type") != period_type:
            continue
        totals[(str(row.get("year") or ""), str(row.get("bucket") or ""))] += int(row.get("plays") or 0)
    return [
        {"period_type": period_type, "year": year, "bucket": bucket, "plays": plays}
        for (year, bucket), plays in sorted(totals.items())
    ]


def _summary(
    backup_zip: Path,
    songs: list[dict[str, Any]],
    period_rows: list[dict[str, Any]],
    decrypted_files: list[Path],
) -> dict[str, Any]:
    artist_counter = Counter()
    album_counter = Counter()
    for row in songs:
        plays = int(row.get("num_played_total") or 0)
        if plays <= 0:
            continue
        if row.get("artist"):
            artist_counter[str(row["artist"])] += plays
        if row.get("album"):
            album_counter[str(row["album"])] += plays
    return {
        "backup_name": backup_zip.name,
        "songs_in_db": len(songs),
        "songs_with_total_plays": sum(1 for row in songs if int(row.get("num_played_total") or 0) > 0),
        "total_play_count": sum(int(row.get("num_played_total") or 0) for row in songs),
        "songs_with_last_played": sum(1 for row in songs if row.get("last_played")),
        "period_rows": len(period_rows),
        "period_files": sorted({row["period_file"] for row in period_rows}),
        "decoded_files": [path.name for path in decrypted_files],
        "top_artists": [{"artist": name, "plays": plays} for name, plays in artist_counter.most_common(20)],
        "top_albums": [{"album": name, "plays": plays} for name, plays in album_counter.most_common(20)],
        "play_threshold_note": "Musicolet commonly counts a play after its MINPBR threshold, often 30% of track duration, depending on app settings.",
    }


def extract_metrics(
    backup_zip: str | Path,
    out_dir: str | Path,
    *,
    keep_decrypted: bool = False,
) -> dict[str, Any]:
    backup_zip = Path(backup_zip)
    out_dir = Path(out_dir)
    decrypted_dir = out_dir / "decrypted"
    out_dir.mkdir(parents=True, exist_ok=True)
    decrypted_files = decrypt_backup(backup_zip, decrypted_dir)
    songs = load_main_rows(decrypted_dir / SONG_DB_NAME)
    period_rows = load_period_rows(decrypted_dir, songs)

    all_fields = [
        "title",
        "artist",
        "album",
        "album_artist",
        "genre",
        "year",
        "duration_ms",
        "duration",
        "track_no",
        "num_played_total",
        "num_played_week",
        "num_played_month",
        "num_played_year",
        "last_played_ms",
        "last_played",
        "rating",
        "log_path",
        "path",
        "phone_path",
        "musicolet_uri",
    ]
    _write_csv(out_dir / "musicolet_all_song_stats.csv", songs, all_fields)
    _write_csv(
        out_dir / "musicolet_top_tracks.csv",
        _sort_int(songs, "num_played_total")[:500],
        all_fields,
    )
    _write_csv(
        out_dir / "musicolet_recently_played.csv",
        sorted(songs, key=lambda row: int(row.get("last_played_ms") or 0), reverse=True)[:500],
        all_fields,
    )
    period_fields = [
        "period_file",
        "period_type",
        "year",
        "bucket",
        "plays",
        "title",
        "artist",
        "album",
        "phone_path",
        "musicolet_uri",
    ]
    _write_csv(out_dir / "musicolet_period_play_counts.csv", period_rows, period_fields)
    _write_csv(out_dir / "musicolet_play_counts_by_month.csv", _aggregate_period(period_rows, "month"), ["period_type", "year", "bucket", "plays"])
    _write_csv(out_dir / "musicolet_play_counts_by_week.csv", _aggregate_period(period_rows, "week"), ["period_type", "year", "bucket", "plays"])
    _write_csv(out_dir / "musicolet_play_counts_by_year.csv", _aggregate_period(period_rows, "year"), ["period_type", "year", "bucket", "plays"])
    summary = _summary(backup_zip, songs, period_rows, decrypted_files)
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    if not keep_decrypted:
        for path in sorted(decrypted_dir.rglob("*"), reverse=True):
            if path.is_file():
                path.unlink()
            elif path.is_dir():
                path.rmdir()
        if decrypted_dir.exists():
            decrypted_dir.rmdir()
    return summary


def read_csv_dicts(path: str | Path) -> list[dict[str, str]]:
    path = Path(path)
    if not path.exists():
        return []
    with path.open("r", newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))

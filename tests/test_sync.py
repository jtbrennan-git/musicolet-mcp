from __future__ import annotations

import os
import time
from pathlib import Path

from musicolet_mcp.sync import find_latest_backup, run_latest_update

from .test_backup import _backup_zip


def test_find_latest_backup(tmp_path: Path) -> None:
    older_src = tmp_path / "older_src"
    newer_src = tmp_path / "newer_src"
    older_src.mkdir()
    newer_src.mkdir()
    older = _backup_zip(older_src)
    older.rename(tmp_path / "older.zip")
    newer = _backup_zip(newer_src)
    newer.rename(tmp_path / "newer.backup")
    now = time.time()
    os.utime(tmp_path / "older.zip", (now - 20, now - 20))
    os.utime(tmp_path / "newer.backup", (now, now))

    assert find_latest_backup(tmp_path).name == "newer.backup"


def test_run_latest_update_builds_metrics_and_dashboard(tmp_path: Path) -> None:
    backup = _backup_zip(tmp_path)
    backup.rename(tmp_path / "latest.zip")

    result = run_latest_update(tmp_path, tmp_path / "out")

    assert result["summary"]["songs_in_db"] == 2
    assert Path(result["dashboard"]).exists()
    assert (tmp_path / "out" / "musicolet_top_tracks.csv").exists()

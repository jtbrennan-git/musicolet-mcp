from __future__ import annotations

from pathlib import Path

from musicolet_mcp.dashboard import build_dashboard

from .test_backup import _backup_zip
from musicolet_mcp.backup import extract_metrics


def test_build_dashboard_from_metrics(tmp_path: Path) -> None:
    out_dir = tmp_path / "metrics"
    extract_metrics(_backup_zip(tmp_path), out_dir)

    dashboard = build_dashboard(out_dir)
    html = dashboard.read_text(encoding="utf-8")

    assert dashboard.exists()
    assert "Musicolet Listening Dashboard" in html
    assert "Synthetic Song A" in html
    assert "Track of the backup" in html
    assert "Monthly activity" in html
    assert "C:\\Users" not in html
    assert "@gmail" not in html

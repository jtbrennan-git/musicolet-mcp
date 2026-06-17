from __future__ import annotations

from pathlib import Path

from .backup import extract_metrics
from .dashboard import build_dashboard

BACKUP_PATTERNS = ("*.zip", "*.backup")


def find_latest_backup(incoming_dir: str | Path) -> Path:
    incoming = Path(incoming_dir)
    if not incoming.exists():
        raise FileNotFoundError(f"Incoming directory does not exist: {incoming}")
    candidates: list[Path] = []
    for pattern in BACKUP_PATTERNS:
        candidates.extend(path for path in incoming.glob(pattern) if path.is_file())
    if not candidates:
        raise FileNotFoundError(f"No Musicolet backup files found in: {incoming}")
    return max(candidates, key=lambda path: path.stat().st_mtime)


def run_latest_update(
    incoming_dir: str | Path,
    out_dir: str | Path,
    *,
    keep_decrypted: bool = False,
    dashboard: bool = True,
) -> dict[str, object]:
    backup = find_latest_backup(incoming_dir)
    out = Path(out_dir)
    summary = extract_metrics(backup, out, keep_decrypted=keep_decrypted)
    result: dict[str, object] = {
        "backup": str(backup),
        "out_dir": str(out),
        "summary": summary,
    }
    if dashboard:
        result["dashboard"] = str(build_dashboard(out))
    return result

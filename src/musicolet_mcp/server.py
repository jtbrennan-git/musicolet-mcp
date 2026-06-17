from __future__ import annotations

from pathlib import Path
from typing import Any

from .backup import extract_metrics
from .dashboard import build_dashboard
from .sync import run_latest_update


def _require_mcp() -> Any:
    try:
        from mcp.server.fastmcp import FastMCP
    except ImportError as exc:
        raise SystemExit(
            "The MCP server requires the optional dependency: pip install 'musicolet-mcp[mcp]'"
        ) from exc
    return FastMCP


def create_server() -> Any:
    FastMCP = _require_mcp()
    server = FastMCP("musicolet-mcp")

    @server.tool()
    def extract_musicolet_metrics(
        backup_zip: str,
        out_dir: str,
        keep_decrypted: bool = False,
    ) -> dict[str, Any]:
        """Extract CSV and JSON metrics from a local Musicolet backup zip."""
        return extract_metrics(backup_zip, out_dir, keep_decrypted=keep_decrypted)

    @server.tool()
    def build_musicolet_dashboard(metrics_dir: str, output_html: str | None = None) -> str:
        """Build a static local HTML dashboard for an extracted metrics directory."""
        return str(build_dashboard(metrics_dir, output_html))

    @server.tool()
    def read_musicolet_summary(metrics_dir: str) -> dict[str, Any]:
        """Read summary.json from an extracted metrics directory."""
        import json

        path = Path(metrics_dir) / "summary.json"
        return json.loads(path.read_text(encoding="utf-8"))

    @server.tool()
    def update_from_latest_musicolet_backup(
        incoming_dir: str,
        out_dir: str,
        keep_decrypted: bool = False,
        dashboard: bool = True,
    ) -> dict[str, Any]:
        """Extract the newest backup from a synced folder and optionally build a dashboard."""
        return run_latest_update(
            incoming_dir,
            out_dir,
            keep_decrypted=keep_decrypted,
            dashboard=dashboard,
        )

    return server


def main() -> None:
    create_server().run()


if __name__ == "__main__":
    main()

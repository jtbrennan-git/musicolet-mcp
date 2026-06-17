from __future__ import annotations

import argparse
import json
from pathlib import Path

from .backup import extract_metrics
from .dashboard import build_dashboard
from .sync import run_latest_update


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="musicolet-mcp")
    sub = parser.add_subparsers(dest="command", required=True)

    extract = sub.add_parser("extract", help="Extract metrics from a Musicolet backup zip.")
    extract.add_argument("backup_zip")
    extract.add_argument("--out-dir", required=True)
    extract.add_argument("--keep-decrypted", action="store_true")

    dash = sub.add_parser("dashboard", help="Build a static HTML dashboard from extracted metrics.")
    dash.add_argument("metrics_dir")
    dash.add_argument("--out")

    summary = sub.add_parser("summary", help="Print extracted summary.json.")
    summary.add_argument("metrics_dir")

    update = sub.add_parser(
        "update-latest",
        help="Find the newest backup in a synced folder, extract it, and build a dashboard.",
    )
    update.add_argument("incoming_dir")
    update.add_argument("--out-dir", required=True)
    update.add_argument("--keep-decrypted", action="store_true")
    update.add_argument("--no-dashboard", action="store_true")

    args = parser.parse_args(argv)
    if args.command == "extract":
        result = extract_metrics(args.backup_zip, args.out_dir, keep_decrypted=args.keep_decrypted)
        print(json.dumps(result, indent=2))
        return 0
    if args.command == "dashboard":
        output = build_dashboard(args.metrics_dir, args.out)
        print(output)
        return 0
    if args.command == "summary":
        print((Path(args.metrics_dir) / "summary.json").read_text(encoding="utf-8"))
        return 0
    if args.command == "update-latest":
        result = run_latest_update(
            args.incoming_dir,
            args.out_dir,
            keep_decrypted=args.keep_decrypted,
            dashboard=not args.no_dashboard,
        )
        print(json.dumps(result, indent=2))
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

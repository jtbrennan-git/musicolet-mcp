# Musicolet Backup Analysis

Use this skill when an agent needs to extract, inspect, summarize, dashboard, or troubleshoot Musicolet listening metrics from a local backup.

## Workflow

1. Confirm the backup path is local and readable.
2. Run extraction with `musicolet-mcp extract <backup.zip> --out-dir <output-dir>`.
3. Read `summary.json` before opening large CSVs.
4. Build the dashboard with `musicolet-mcp dashboard <output-dir> --out <output-dir>\dashboard.html` when visual review is useful.
5. For a synced folder, use `musicolet-mcp update-latest <incoming-dir> --out-dir <output-dir>`.

## References

- `references/schema.md` describes recognized backup files and output files.

## Development

Use compact fixture data when changing code or tests.

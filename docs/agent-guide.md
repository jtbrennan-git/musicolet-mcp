# Agent Guide

This guide is for agents or contributors extending the extractor, dashboard, or MCP surface.

## Rules

- Use small fixture data in tests.
- Keep extraction code generic: avoid hardcoded device names, Windows usernames, music roots, artist names, album names, or track names.
- Treat Musicolet internals as version-sensitive and unofficial.
- Prefer `musicolet_mcp.backup.extract_metrics` as the core API.

## Common Tasks

Extract metrics:

```powershell
musicolet-mcp extract data\incoming\backup.zip --out-dir outputs\latest
```

Build dashboard:

```powershell
musicolet-mcp dashboard outputs\latest --out outputs\latest\dashboard.html
```

Update from a synced folder:

```powershell
musicolet-mcp update-latest data\incoming --out-dir outputs\latest
```

Run tests:

```powershell
pytest
```

## MCP Tools

Use the MCP server when an agent should call the workflow through structured tool calls:

- `extract_musicolet_metrics`
- `build_musicolet_dashboard`
- `read_musicolet_summary`
- `update_from_latest_musicolet_backup`

## Schema Notes

The backup extractor currently recognizes:

- `DB_SONGS_LOG` SQLite song database.
- Period play-count SQLite files named like `PCs_M_2026.1`, `PCs_W_2026.23`, or `PCs_Y_2026`.
- Song columns such as `COL_TITLE`, `COL_ARTIST`, `COL_ALBUM`, `COL_NUM_PLAYED`, and `COL_LAST_PLAYED`.

See `skills/musicolet-backup-analysis/references/schema.md` for agent-facing details.

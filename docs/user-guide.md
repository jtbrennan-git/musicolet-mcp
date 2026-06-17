# User Guide

## Export a Musicolet Backup

In Musicolet, create a full backup from the app settings. Move the backup ZIP to your computer by USB cable, Syncthing, or another file transfer method.

## Extract Metrics

```powershell
musicolet-mcp extract C:\path\to\backup.zip --out-dir outputs\latest
```

The output directory contains:

- `musicolet_all_song_stats.csv`
- `musicolet_top_tracks.csv`
- `musicolet_recently_played.csv`
- `musicolet_period_play_counts.csv`
- `musicolet_play_counts_by_month.csv`
- `musicolet_play_counts_by_week.csv`
- `musicolet_play_counts_by_year.csv`
- `summary.json`

Use `--keep-decrypted` when you want to inspect the decoded backup files while troubleshooting.

## Build a Dashboard

```powershell
musicolet-mcp dashboard outputs\latest --out outputs\latest\dashboard.html
```

The dashboard is a standalone HTML file. It does not upload data or call a remote service.

## Regular Updating

For regular use, Syncthing is usually simpler than manual USB transfer because it can keep the latest backup available to the computer automatically. USB remains useful for one-off recovery, debugging, or locked-down environments.

Once backups are arriving in a folder, run:

```powershell
musicolet-mcp update-latest data\incoming --out-dir outputs\latest
```

That command finds the newest `.zip` or `.backup` file, extracts metrics, and builds the dashboard.

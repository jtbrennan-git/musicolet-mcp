# Musicolet Backup Schema Notes

Musicolet backup internals are unofficial and may change.

## Known Encodings

- Backup members may be Blowfish ECB encrypted with key `JSTMUSIC_2`.
- SQLite files start with `SQLite format 3`.
- Non-SQLite files may contain JSON-like configuration data.

## Known Files

- `DB_SONGS_LOG`: main SQLite song log.
- `PCs_M_*`: monthly play-count SQLite files.
- `PCs_W_*`: weekly play-count SQLite files.
- `PCs_Y_*`: yearly play-count SQLite files.

## Common Song Columns

- `COL_TITLE`
- `COL_ARTIST`
- `COL_ALBUM`
- `album_artist`
- `COL_GENRE`
- `COL_YEAR`
- `COL_DURATION`
- `COL_TRACK_NO`
- `COL_NUM_PLAYED`
- `COL_NUM_PLAYED_W`
- `COL_NUM_PLAYED_M`
- `COL_NUM_PLAYED_Y`
- `COL_LAST_PLAYED`
- `COL_RATING`
- `COL_LOGPATH`
- `COL_PATH`

## Outputs

- `musicolet_all_song_stats.csv`
- `musicolet_top_tracks.csv`
- `musicolet_recently_played.csv`
- `musicolet_period_play_counts.csv`
- `musicolet_play_counts_by_month.csv`
- `musicolet_play_counts_by_week.csv`
- `musicolet_play_counts_by_year.csv`
- `summary.json`

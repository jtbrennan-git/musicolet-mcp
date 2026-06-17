from __future__ import annotations

import html
import json
from collections import Counter
from pathlib import Path
from typing import Any

from .backup import read_csv_dicts


def _int(value: Any) -> int:
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return 0


def _load_payload(metrics_dir: str | Path) -> dict[str, Any]:
    metrics_dir = Path(metrics_dir)
    tracks = read_csv_dicts(metrics_dir / "musicolet_top_tracks.csv")
    recent = read_csv_dicts(metrics_dir / "musicolet_recently_played.csv")
    months = read_csv_dicts(metrics_dir / "musicolet_play_counts_by_month.csv")
    weeks = read_csv_dicts(metrics_dir / "musicolet_play_counts_by_week.csv")
    summary_path = metrics_dir / "summary.json"
    summary = json.loads(summary_path.read_text(encoding="utf-8")) if summary_path.exists() else {}
    artists = Counter()
    albums = Counter()
    genres = Counter()
    years = Counter()
    for row in tracks:
        plays = _int(row.get("num_played_total"))
        if row.get("artist"):
            artists[row["artist"]] += plays
        if row.get("album"):
            albums[row["album"]] += plays
        if row.get("genre"):
            genres[row["genre"]] += plays
        if row.get("year"):
            years[str(row["year"])] += plays
    period_peak = _period_peak(months, weeks)
    return {
        "summary": summary,
        "tracks": tracks[:200],
        "recent": recent[:200],
        "months": months,
        "weeks": weeks,
        "artists": [{"name": name, "plays": plays} for name, plays in artists.most_common(50)],
        "albums": [{"name": name, "plays": plays} for name, plays in albums.most_common(50)],
        "genres": [{"name": name, "plays": plays} for name, plays in genres.most_common(20)],
        "years": [{"name": name, "plays": plays} for name, plays in years.most_common(20)],
        "recap": _recap(summary, tracks, recent, artists, albums, genres, years, period_peak),
    }


def _period_peak(
    months: list[dict[str, str]],
    weeks: list[dict[str, str]],
) -> dict[str, Any]:
    candidates: list[dict[str, Any]] = []
    for row in months:
        label = f"{row.get('year', '')}-{str(row.get('bucket', '')).zfill(2)}"
        candidates.append({"label": label, "plays": _int(row.get("plays")), "type": "month"})
    for row in weeks:
        label = f"{row.get('year', '')} week {row.get('bucket', '')}"
        candidates.append({"label": label, "plays": _int(row.get("plays")), "type": "week"})
    return max(candidates, key=lambda row: row["plays"], default={"label": "", "plays": 0, "type": ""})


def _recap(
    summary: dict[str, Any],
    tracks: list[dict[str, str]],
    recent: list[dict[str, str]],
    artists: Counter,
    albums: Counter,
    genres: Counter,
    years: Counter,
    period_peak: dict[str, Any],
) -> dict[str, Any]:
    played_tracks = [row for row in tracks if _int(row.get("num_played_total")) > 0]
    first_recent = recent[0] if recent else {}
    last_played = first_recent.get("last_played") or ""
    last_played_day = last_played.split("T", 1)[0] if "T" in last_played else last_played
    top_year = years.most_common(1)[0][0] if years else ""
    era_label = _era_label(top_year)
    return {
        "top_track": tracks[0] if tracks else {},
        "top_artist": _counter_item(artists),
        "top_album": _counter_item(albums),
        "top_genre": _counter_item(genres),
        "top_year": {"name": top_year, "plays": years[top_year] if top_year else 0},
        "era_label": era_label,
        "period_peak": period_peak,
        "last_listening_day": last_played_day,
        "artist_count": len([name for name, plays in artists.items() if plays > 0]),
        "album_count": len([name for name, plays in albums.items() if plays > 0]),
        "played_track_count": len(played_tracks),
        "library_played_percent": _percent(
            _int(summary.get("songs_with_total_plays")),
            _int(summary.get("songs_in_db")),
        ),
    }


def _counter_item(counter: Counter) -> dict[str, Any]:
    if not counter:
        return {"name": "", "plays": 0}
    name, plays = counter.most_common(1)[0]
    return {"name": name, "plays": plays}


def _percent(part: int, whole: int) -> str:
    if whole <= 0:
        return "0%"
    return f"{round(part / whole * 100)}%"


def _era_label(year: str) -> str:
    try:
        value = int(year)
    except (TypeError, ValueError):
        return "Unknown era"
    decade = value - (value % 10)
    return f"{decade}s"


def build_dashboard(metrics_dir: str | Path, output_html: str | Path | None = None) -> Path:
    metrics_dir = Path(metrics_dir)
    output = Path(output_html) if output_html else metrics_dir / "musicolet_metrics_dashboard.html"
    payload = _load_payload(metrics_dir)
    json_payload = json.dumps(payload).replace("</", "<\\/")
    output.write_text(_html(json_payload), encoding="utf-8")
    return output


def _html(payload_json: str) -> str:
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Musicolet Listening Dashboard</title>
  <style>
    :root {{
      --bg: #f6f7f9;
      --panel: #ffffff;
      --ink: #17202a;
      --muted: #5c6670;
      --line: #d9dee5;
      --accent: #0f766e;
      --accent-2: #b45309;
      --accent-3: #4f46e5;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: Inter, ui-sans-serif, system-ui, -apple-system, Segoe UI, sans-serif;
      background: var(--bg);
      color: var(--ink);
    }}
    header {{
      padding: 28px clamp(18px, 4vw, 48px) 18px;
      border-bottom: 1px solid var(--line);
      background: var(--panel);
    }}
    h1 {{ margin: 0 0 6px; font-size: clamp(28px, 4vw, 46px); letter-spacing: 0; }}
    .sub {{ margin: 0; color: var(--muted); max-width: 860px; }}
    main {{ padding: 22px clamp(18px, 4vw, 48px) 48px; }}
    .tabs {{ display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 18px; }}
    button {{
      border: 1px solid var(--line);
      background: var(--panel);
      color: var(--ink);
      border-radius: 8px;
      padding: 9px 12px;
      cursor: pointer;
      font-weight: 650;
    }}
    button.active {{ border-color: var(--accent); color: var(--accent); }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 12px; }}
    .card {{
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 14px;
    }}
    .metric {{ color: var(--muted); font-size: 12px; text-transform: uppercase; letter-spacing: .08em; }}
    .value {{ font-size: 28px; font-weight: 780; margin-top: 4px; }}
    .view {{ display: none; }}
    .view.active {{ display: block; }}
    .section {{ margin: 18px 0; }}
    .barrow {{
      display: grid;
      grid-template-columns: minmax(130px, 260px) 1fr 58px;
      gap: 10px;
      align-items: center;
      padding: 8px 0;
      border-bottom: 1px solid var(--line);
    }}
    .bar {{ height: 12px; border-radius: 999px; background: #e5e7eb; overflow: hidden; }}
    .bar span {{ display: block; height: 100%; background: var(--accent); }}
    .barrow:nth-child(3n) .bar span {{ background: var(--accent-2); }}
    .barrow:nth-child(3n+1) .bar span {{ background: var(--accent-3); }}
    .label {{ overflow-wrap: anywhere; }}
    input {{
      width: min(520px, 100%);
      padding: 10px 12px;
      border: 1px solid var(--line);
      border-radius: 8px;
      font: inherit;
      margin: 0 0 12px;
    }}
    table {{ width: 100%; border-collapse: collapse; background: var(--panel); border: 1px solid var(--line); }}
    th, td {{ text-align: left; padding: 9px 10px; border-bottom: 1px solid var(--line); vertical-align: top; }}
    th {{ color: var(--muted); font-size: 12px; text-transform: uppercase; letter-spacing: .08em; }}
    .note {{ color: var(--muted); font-size: 13px; }}
    @media (max-width: 720px) {{
      .barrow {{ grid-template-columns: 1fr; gap: 6px; }}
      table, thead, tbody, tr, th, td {{ display: block; }}
      thead {{ display: none; }}
      td {{ border-bottom: 0; padding: 5px 10px; }}
      tr {{ border-bottom: 1px solid var(--line); padding: 6px 0; }}
    }}
  </style>
</head>
<body>
  <header>
    <h1>Musicolet Listening Dashboard</h1>
    <p class="sub">Local listening metrics from a Musicolet backup. This dashboard is static HTML and does not send data anywhere.</p>
  </header>
  <main>
    <nav class="tabs" id="tabs"></nav>
    <section id="overview" class="view active"></section>
    <section id="recap" class="view"></section>
    <section id="activity" class="view"></section>
    <section id="tracks" class="view"></section>
    <section id="recent" class="view"></section>
    <section id="artists" class="view"></section>
    <section id="albums" class="view"></section>
  </main>
  <script>
    const data = {payload_json};
    const esc = value => String(value ?? "").replace(/[&<>"']/g, ch => ({{"&":"&amp;","<":"&lt;",">":"&gt;","\\"":"&quot;","'":"&#39;"}}[ch]));
    const num = value => Number(value || 0);
    const tabs = ["overview", "recap", "activity", "tracks", "recent", "artists", "albums"];
    document.getElementById("tabs").innerHTML = tabs.map((tab, idx) => `<button class="${{idx === 0 ? "active" : ""}}" data-tab="${{tab}}">${{tab[0].toUpperCase() + tab.slice(1)}}</button>`).join("");
    document.getElementById("tabs").addEventListener("click", event => {{
      if (!event.target.dataset.tab) return;
      document.querySelectorAll(".tabs button").forEach(btn => btn.classList.toggle("active", btn === event.target));
      document.querySelectorAll(".view").forEach(view => view.classList.toggle("active", view.id === event.target.dataset.tab));
    }});

    function card(label, value) {{
      return `<div class="card"><div class="metric">${{esc(label)}}</div><div class="value">${{esc(value)}}</div></div>`;
    }}
    function bars(items, nameKey, playKey = "plays") {{
      const max = Math.max(1, ...items.map(item => num(item[playKey])));
      return `<div class="card">${{items.map(item => `<div class="barrow"><div class="label">${{esc(item[nameKey] || item.title || "Untitled")}}</div><div class="bar"><span style="width:${{Math.max(3, num(item[playKey]) / max * 100)}}%"></span></div><div>${{num(item[playKey])}}</div></div>`).join("")}}</div>`;
    }}
    function periodBars(items) {{
      const normalized = (items || []).map(item => ({{...item, label: item.bucket ? `${{item.year}}-${{String(item.bucket).padStart(2, "0")}}` : item.year}}));
      return bars(normalized.slice(-24), "label", "plays");
    }}
    function table(rows) {{
      return `<input id="search" placeholder="Search tracks, artists, albums"><table><thead><tr><th>Track</th><th>Artist</th><th>Album</th><th>Plays</th><th>Last played</th></tr></thead><tbody id="tbody">${{rows.map(row => `<tr data-q="${{esc([row.title,row.artist,row.album].join(" ").toLowerCase())}}"><td>${{esc(row.title)}}</td><td>${{esc(row.artist)}}</td><td>${{esc(row.album)}}</td><td>${{esc(row.num_played_total)}}</td><td>${{esc(row.last_played)}}</td></tr>`).join("")}}</tbody></table>`;
    }}

    const summary = data.summary || {{}};
    const recap = data.recap || {{}};
    const topTrack = data.tracks?.[0] || {{}};
    const topMonth = [...(data.months || [])].sort((a, b) => num(b.plays) - num(a.plays))[0] || {{}};
    document.getElementById("overview").innerHTML = `
      <div class="grid">
        ${{card("Songs in backup", summary.songs_in_db || 0)}}
        ${{card("Played songs", summary.songs_with_total_plays || 0)}}
        ${{card("Total plays", summary.total_play_count || 0)}}
        ${{card("Period rows", summary.period_rows || 0)}}
      </div>
      <div class="section grid">
        ${{card("Top track", topTrack.title || "No plays yet")}}
        ${{card("Top artist", data.artists?.[0]?.name || "No artist yet")}}
        ${{card("Strongest month", topMonth.year ? `${{topMonth.year}}-${{String(topMonth.bucket).padStart(2, "0")}}` : "No period data")}}
        ${{card("Library explored", recap.library_played_percent || "0%")}}
      </div>
      <div class="section"><h2>Top tracks</h2>${{bars((data.tracks || []).slice(0, 12), "title", "num_played_total")}}</div>
      <p class="note">${{esc(summary.play_threshold_note || "")}}</p>`;
    document.getElementById("recap").innerHTML = `
      <div class="grid">
        ${{card("Track of the backup", recap.top_track?.title || "No plays yet")}}
        ${{card("Artist lane", recap.top_artist?.name || "No artist yet")}}
        ${{card("Album anchor", recap.top_album?.name || "No album yet")}}
        ${{card("Genre signal", recap.top_genre?.name || "No genre yet")}}
        ${{card("Listening era", recap.era_label || "Unknown era")}}
        ${{card("Peak period", recap.period_peak?.label || "No period data")}}
        ${{card("Artists with plays", recap.artist_count || 0)}}
        ${{card("Last listening day", recap.last_listening_day || "No recent play")}}
      </div>
      <div class="section"><h2>Genre mix</h2>${{bars(data.genres || [], "name")}}</div>
      <div class="section"><h2>Release year signals</h2>${{bars(data.years || [], "name")}}</div>`;
    document.getElementById("activity").innerHTML = `
      <div class="section"><h2>Monthly activity</h2>${{periodBars(data.months || [])}}</div>
      <div class="section"><h2>Weekly activity</h2>${{periodBars(data.weeks || [])}}</div>`;
    document.getElementById("tracks").innerHTML = table(data.tracks || []);
    document.getElementById("recent").innerHTML = table(data.recent || []);
    document.getElementById("artists").innerHTML = bars(data.artists || [], "name");
    document.getElementById("albums").innerHTML = bars(data.albums || [], "name");
    document.addEventListener("input", event => {{
      if (event.target.id !== "search") return;
      const q = event.target.value.toLowerCase();
      document.querySelectorAll("#tbody tr").forEach(row => row.style.display = row.dataset.q.includes(q) ? "" : "none");
    }});
  </script>
</body>
</html>
"""


def escape_text(value: Any) -> str:
    return html.escape(str(value or ""))

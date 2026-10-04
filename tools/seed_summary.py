#!/usr/bin/env python3
"""Summarize optional seed exports into profiles/<name>/affinity.md.

Reads whatever it finds in profiles/<name>/seed/ (all optional):

  Spotify extended streaming history   Streaming_History_Audio_*.json  (ms_played)
  Spotify account data                 StreamingHistory*.json           (msPlayed)
  Last.fm scrobble CSV                 *.csv with artist + track/date   (counts only)
  Generic artist-hours CSV             *.csv with artist + hours        (already ranked)
  Letterboxd export                    ratings.csv / diary.csv / watched.csv (or the .zip)

Artists are ranked by total listening time, not play count. Play count
overweights artists with short tracks and buries ones with long tracks
(drone, ambient, classical). Last.fm has no durations, so it falls back to
counts, and the output says so.

Outputs (both stay local; seed/ is gitignored):
  profiles/<name>/affinity.md            top artists/films summary used by digest runs
  profiles/<name>/seed/artist_ranking.csv  full ranking, for checking names past the top 100
"""

from __future__ import annotations

import csv
import io
import json
import sys
import zipfile
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOP_N = 100


def load_spotify(seed: Path, seconds: Counter, plays: Counter) -> list[str]:
    used = []
    for path in sorted(seed.rglob("*.json")):
        try:
            rows = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            continue
        if not isinstance(rows, list) or not rows or not isinstance(rows[0], dict):
            continue
        first = rows[0]
        if "master_metadata_album_artist_name" in first:
            a_key, ms_key = "master_metadata_album_artist_name", "ms_played"
        elif "artistName" in first and "msPlayed" in first:
            a_key, ms_key = "artistName", "msPlayed"
        else:
            continue
        for r in rows:
            artist = r.get(a_key)
            if not artist:
                continue  # podcasts / audiobooks
            seconds[artist] += (r.get(ms_key) or 0) / 1000
            plays[artist] += 1
        used.append(path.name)
    return used


def read_csv_rows(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8", errors="replace")
    sample = text[:2048]
    has_header = csv.Sniffer().has_header(sample) if sample.strip() else False
    if has_header:
        return [{(k or "").strip().lower(): v for k, v in r.items()} for r in csv.DictReader(io.StringIO(text))]
    # headerless Last.fm export: artist, album, track, date
    return [{"artist": r[0], "album": r[1] if len(r) > 1 else "", "track": r[2] if len(r) > 2 else ""}
            for r in csv.reader(io.StringIO(text)) if r]


def load_music_csv(seed: Path, seconds: Counter, plays: Counter) -> tuple[list[str], bool]:
    used, counts_only = [], False
    for path in sorted(seed.rglob("*.csv")):
        if path.name in ("artist_ranking.csv", "ratings.csv", "diary.csv", "watched.csv", "reviews.csv",
                         "watchlist.csv", "films.csv"):
            continue
        rows = read_csv_rows(path)
        if not rows or "artist" not in rows[0]:
            continue
        if "hours" in rows[0]:
            for r in rows:
                try:
                    seconds[r["artist"]] += float(r["hours"]) * 3600
                except (TypeError, ValueError):
                    pass
        else:
            for r in rows:
                if r.get("artist"):
                    plays[r["artist"]] += 1
            counts_only = True
        used.append(path.name)
    return used, counts_only


def load_letterboxd(seed: Path) -> tuple[list[dict], list[str]]:
    files: dict[str, str] = {}
    for z in seed.rglob("*.zip"):
        with zipfile.ZipFile(z) as zf:
            for n in zf.namelist():
                base = Path(n).name
                if base in ("ratings.csv", "diary.csv", "watched.csv") and "/" not in n.strip("/"):
                    files.setdefault(base, zf.read(n).decode("utf-8", "replace"))
    for base in ("ratings.csv", "diary.csv", "watched.csv"):
        for p in seed.rglob(base):
            files.setdefault(base, p.read_text(encoding="utf-8", errors="replace"))
    films: dict[tuple, dict] = {}
    for base in ("watched.csv", "diary.csv", "ratings.csv"):  # later files add ratings
        if base not in files:
            continue
        for r in csv.DictReader(io.StringIO(files[base])):
            key = (r.get("Name"), r.get("Year"))
            f = films.setdefault(key, {"name": r.get("Name"), "year": r.get("Year"), "rating": None, "rewatch": False})
            if r.get("Rating"):
                try:
                    f["rating"] = float(r["Rating"])
                except ValueError:
                    pass
            if (r.get("Rewatch") or "").lower() == "yes":
                f["rewatch"] = True
    return list(films.values()), sorted(files)


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit("usage: python3 tools/seed_summary.py <profile>")
    name = sys.argv[1]
    pdir = ROOT / "profiles" / name
    seed = pdir / "seed"
    if not seed.is_dir():
        sys.exit(f"put export files in {seed}/ first (that folder is never committed)")

    seconds: Counter = Counter()
    plays: Counter = Counter()
    used = load_spotify(seed, seconds, plays)
    csv_used, counts_only = load_music_csv(seed, seconds, plays)
    used += csv_used
    films, film_files = load_letterboxd(seed)

    out = [f"# Affinity data: {name}", "",
           f"Summarized from seed exports on {date.today().isoformat()}. Raw exports stay in `seed/`, which is never committed. "
           "Use this to rank and break ties, never as a filter: something that isn't listed here still gets searched "
           "for by genre and theme. Don't quote these numbers in digests.", ""]

    if seconds or plays:
        if seconds:
            ranking = sorted(seconds.items(), key=lambda kv: -kv[1])
            total = sum(seconds.values()) / 3600
            metric = "listening hours"
        else:
            ranking = sorted(plays.items(), key=lambda kv: -kv[1])
            total = sum(plays.values())
            metric = "plays (scrobbles)"
        out += [f"## Top {min(TOP_N, len(ranking))} artists by {metric}", ""]
        if not seconds and counts_only:
            out += ["Last.fm exports have no track lengths, so this ranks by play count. That overweights artists "
                    "with short tracks. Treat the order loosely.", ""]
        top_share = sum(v for _, v in ranking[:TOP_N]) / (sum(v for _, v in ranking) or 1)
        out.append(f"{len(ranking)} artists in total. The top {min(TOP_N, len(ranking))} account for "
                   f"{top_share:.0%} of {metric}. For a name not listed here, check `seed/artist_ranking.csv` before "
                   "assuming there's no match. Real signal goes well past the top 100.")
        out.append("")
        for i, (artist, _) in enumerate(ranking[:TOP_N], 1):
            out.append(f"{i}. {artist}")
        out.append("")
        with (seed / "artist_ranking.csv").open("w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["rank", "artist", "hours" if seconds else "plays"])
            for i, (artist, v) in enumerate(ranking, 1):
                w.writerow([i, artist, round(v / 3600, 2) if seconds else v])
        out += ["## Genres", "",
                "Exports don't include genres. Add the person's own words from the interview here, e.g. "
                "\"mostly drone and ambient, then post-rock\". Weight ties toward the genres they listen to most.", ""]

    if films:
        rated = sorted([f for f in films if f["rating"]], key=lambda f: (-f["rating"], f["name"] or ""))
        decades = Counter((int(f["year"]) // 10 * 10) for f in films if (f.get("year") or "").isdigit())
        out += ["## Film (Letterboxd)", "",
                f"{len(films)} films logged, {len(rated)} rated."]
        if decades:
            out.append("Most-watched decades: " + ", ".join(f"{d}s ({n})" for d, n in decades.most_common(4)) + ".")
        out.append("")
        if rated:
            out.append("Highest rated (useful for spotting directors and movements to search for in repertory listings):")
            out.append("")
            for f in rated[:40]:
                out.append(f"- {f['name']} ({f['year']}): {f['rating']:g}/5" + (" (rewatched)" if f["rewatch"] else ""))
            out.append("")

    if not (seconds or plays or films):
        sys.exit("no recognised exports found in seed/ (see the docstring for supported formats)")

    (pdir / "affinity.md").write_text("\n".join(out).rstrip() + "\n")
    print(json.dumps({"affinity": str((pdir / 'affinity.md').relative_to(ROOT)),
                      "music_files": used, "film_files": film_files,
                      "artists": len(seconds or plays), "films": len(films)}, indent=2))


if __name__ == "__main__":
    main()

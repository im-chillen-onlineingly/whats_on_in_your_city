#!/usr/bin/env python3
"""Tracked-item store and digest renderer for What's On In Your City.

Standard library only (Python 3.9+). Claude does the searching and writing;
this script does the bookkeeping that should be deterministic:

  status         summary of a profile's store (counts, feedback, stale sources)
  list           print tracked items (JSON) for re-verification and dedupe
  upsert         add/update items from a JSON file, deduping and logging changes
  mark-past      set Status=past on dated items whose dates have passed
  feedback       record feedback on one item (used by /feedback)
  ingest-feedback  pull "Feedback:" lines that the user filled in inside digests
  record-sources log which sources were checked this run and what they produced
  render         write digests/<date>.md from a run file
  export-ics     write a calendar file of candidate events (no alarms)
  email          send the digest to the user's own address over SMTP

Everything lives under profiles/<name>/. Run `python3 tools/digest.py -h`.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROFILES = ROOT / "profiles"

CATEGORIES = [
    "music", "food", "film", "literary", "art", "outdoor",
    "community", "maker", "learning", "other",
]
TEMPORAL = ["this-weekend", "this-week", "save-the-date", "ongoing"]
PRIORITY = ["top-pick", "solid", "worth-knowing"]
STATUS = ["active", "past", "cancelled"]
FEEDBACK_VALUES = ["yes", "no", "neutral"]

PRIORITY_MARK = {"top-pick": "⭐", "solid": "•", "worth-knowing": "–"}
PRIORITY_LABEL = {"top-pick": "Top pick", "solid": "Solid option", "worth-knowing": "Worth knowing"}
TEMPORAL_LABEL = {
    "this-weekend": "This weekend",
    "this-week": "This week",
    "save-the-date": "Save the date",
    "ongoing": "Ongoing",
}
# Fields that, when they change on an existing item, are logged in its history.
TRACKED_FIELDS = ["start_date", "end_date", "time", "venue", "status", "url"]


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------

def today() -> dt.date:
    override = os.environ.get("DIGEST_TODAY")
    return dt.date.fromisoformat(override) if override else dt.date.today()


def die(msg: str, code: int = 1) -> None:
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(code)


def profile_dir(name: str) -> Path:
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", name):
        die(f"profile name '{name}' should be lowercase letters, digits, - or _")
    path = PROFILES / name
    if not path.is_dir():
        die(f"no profile at {path}. Run /onboard first.")
    return path


def store_path(pdir: Path) -> Path:
    return pdir / "state" / "tracked-items.json"


def load_store(pdir: Path) -> dict:
    path = store_path(pdir)
    if not path.exists():
        return {"version": 1, "items": [], "sources": {}, "runs": []}
    with path.open() as fh:
        data = json.load(fh)
    data.setdefault("items", [])
    data.setdefault("sources", {})
    data.setdefault("runs", [])
    return data


def save_store(pdir: Path, data: dict) -> None:
    path = store_path(pdir)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    with tmp.open("w") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    tmp.replace(path)


def slugify(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text.lower()).strip("-")
    return text[:60].strip("-") or "item"


def norm(text: str | None) -> str:
    """Loose key for dedupe: lowercase, drop punctuation and leading 'the'."""
    if not text:
        return ""
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    text = re.sub(r"[^a-z0-9 ]+", " ", text)
    text = re.sub(r"^the ", "", text.strip())
    return re.sub(r"\s+", " ", text).strip()


def parse_date(value: str | None, field: str, item_name: str) -> dt.date | None:
    if not value:
        return None
    try:
        return dt.date.fromisoformat(value)
    except ValueError:
        die(f"{item_name}: {field} '{value}' is not an ISO date (YYYY-MM-DD)")
    return None


def find_match(items: list[dict], new: dict) -> dict | None:
    """Same id, or same normalized name + venue, or same name + start date."""
    if new.get("id"):
        for it in items:
            if it["id"] == new["id"]:
                return it
    n_name, n_venue = norm(new.get("name")), norm(new.get("venue"))
    for it in items:
        if norm(it.get("name")) != n_name or not n_name:
            continue
        if n_venue and norm(it.get("venue")) == n_venue:
            return it
        if new.get("start_date") and it.get("start_date") == new.get("start_date"):
            return it
        if it.get("temporal") == "ongoing" and new.get("temporal") == "ongoing":
            return it
    return None


def year_check(item: dict, run_day: dt.date) -> list[str]:
    """Return problems with an item's dates. Empty list means it passes.

    Rule from experience: roundup articles from last year produce wrong dates.
    Every dated item must sit in the current year, or be a deliberate
    next-year save-the-date confirmed by a source retrieved this run.
    """
    problems = []
    name = item.get("name", "?")
    start = parse_date(item.get("start_date"), "start_date", name)
    end = parse_date(item.get("end_date"), "end_date", name) or start
    if item.get("temporal") != "ongoing" and not start:
        problems.append("dated item has no start_date (use temporal=ongoing if it recurs)")
    if start and end and end < start:
        problems.append(f"end_date {end} is before start_date {start}")
    if end and end < run_day and item.get("status", "active") == "active":
        problems.append(f"date {end} has already passed; check for a newer edition")
    if start and start.year != run_day.year:
        if not (start.year == run_day.year + 1 and item.get("year_confirmed")):
            problems.append(
                f"start_date year {start.year} is not {run_day.year}; if this is a real "
                "next-year date, set \"year_confirmed\": true after checking the source"
            )
    sources = item.get("sources") or []
    if not sources:
        problems.append("no sources: every item needs at least one {url, retrieved}")
    for src in sources:
        if not src.get("url") or not src.get("retrieved"):
            problems.append("each source needs both url and retrieved (YYYY-MM-DD)")
            break
    return problems


def validate_enum(item: dict, field: str, allowed: list[str], multi: bool = False) -> None:
    value = item.get(field)
    if value is None:
        return
    values = value if multi else [value]
    for v in values:
        if v not in allowed:
            die(f"{item.get('name')}: {field} '{v}' must be one of {allowed}")


# --------------------------------------------------------------------------
# commands
# --------------------------------------------------------------------------

def cmd_status(args) -> None:
    pdir = profile_dir(args.profile)
    data = load_store(pdir)
    items = data["items"]
    by_status = {s: sum(1 for i in items if i.get("status") == s) for s in STATUS}
    with_fb = [i for i in items if (i.get("feedback") or {}).get("value") or (i.get("feedback") or {}).get("notes")]
    user_added = [i for i in items if i.get("origin") == "user-added"]
    stale = stale_sources(data)
    out = {
        "profile": args.profile,
        "items_total": len(items),
        "by_status": by_status,
        "items_with_feedback": len(with_fb),
        "user_added_items": len(user_added),
        "runs": len(data["runs"]),
        "last_run": data["runs"][-1]["date"] if data["runs"] else None,
        "stale_sources": stale,
    }
    print(json.dumps(out, indent=2))


def cmd_list(args) -> None:
    pdir = profile_dir(args.profile)
    data = load_store(pdir)
    items = data["items"]
    if args.status:
        items = [i for i in items if i.get("status") == args.status]
    if args.upcoming:
        run_day = today()
        items = [
            i for i in items
            if i.get("status") == "active"
            and (i.get("temporal") == "ongoing"
                 or (i.get("end_date") or i.get("start_date") or "9999") >= run_day.isoformat())
        ]
    if args.with_feedback:
        items = [i for i in items if (i.get("feedback") or {}).get("value") or (i.get("feedback") or {}).get("notes")]
    if args.brief:
        items = [
            {k: i.get(k) for k in ("id", "name", "venue", "start_date", "end_date", "temporal",
                                   "priority", "category", "status", "last_checked", "url", "feedback", "origin")}
            for i in items
        ]
    print(json.dumps(items, indent=2, ensure_ascii=False))


def cmd_upsert(args) -> None:
    pdir = profile_dir(args.profile)
    data = load_store(pdir)
    run_day = today()
    with open(args.file) as fh:
        incoming = json.load(fh)
    if isinstance(incoming, dict):
        incoming = incoming.get("items", [])

    report = {"added": [], "updated": [], "unchanged": [], "rejected": []}
    for new in incoming:
        name = new.get("name")
        if not name:
            die("every item needs a name")
        validate_enum(new, "category", CATEGORIES, multi=True)
        validate_enum(new, "temporal", TEMPORAL)
        validate_enum(new, "priority", PRIORITY)
        validate_enum(new, "status", STATUS)
        if isinstance(new.get("category"), str):
            new["category"] = [new["category"]]

        problems = year_check(new, run_day)
        if problems and not args.force:
            report["rejected"].append({"name": name, "problems": problems})
            continue

        existing = find_match(data["items"], new)
        if existing is None:
            item = {
                "id": new.get("id") or unique_id(data["items"], name, new.get("start_date")),
                "name": name,
                "category": new.get("category", ["other"]),
                "temporal": new.get("temporal", "save-the-date"),
                "priority": new.get("priority", "worth-knowing"),
                "summary": new.get("summary", ""),
                "body": new.get("body", ""),
                "start_date": new.get("start_date"),
                "end_date": new.get("end_date"),
                "time": new.get("time"),
                "venue": new.get("venue"),
                "neighborhood": new.get("neighborhood"),
                "url": new.get("url"),
                "price": new.get("price"),
                "sources": new.get("sources", []),
                "status": new.get("status", "active"),
                "origin": new.get("origin", "digest"),
                "first_seen": run_day.isoformat(),
                "last_checked": run_day.isoformat(),
                "history": [],
                "feedback": new.get("feedback") or {"value": None, "notes": "", "updated": None},
                "digests": [],
                "year_confirmed": new.get("year_confirmed", False),
            }
            data["items"].append(item)
            report["added"].append(item["id"])
            continue

        changes = []
        for field in TRACKED_FIELDS:
            if field in new and new[field] and new[field] != existing.get(field):
                old = existing.get(field)
                changes.append(f"{field}: {old or '(none)'} → {new[field]}")
                existing[field] = new[field]
        for field in ("summary", "body", "priority", "temporal", "category", "neighborhood", "price",
                      "year_confirmed"):
            if field in new and new[field] not in (None, ""):
                existing[field] = new[field]
        if new.get("change_note"):
            changes.append(new["change_note"])
        known = {s["url"] for s in existing.get("sources", [])}
        for src in new.get("sources", []):
            if src["url"] in known:
                for s in existing["sources"]:
                    if s["url"] == src["url"]:
                        s["retrieved"] = src["retrieved"]
            else:
                existing.setdefault("sources", []).append(src)
        existing["last_checked"] = run_day.isoformat()
        if changes:
            existing.setdefault("history", []).append({"date": run_day.isoformat(), "changes": changes})
            report["updated"].append({"id": existing["id"], "changes": changes})
        else:
            report["unchanged"].append(existing["id"])

    save_store(pdir, data)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    if report["rejected"]:
        print("\nSome items were rejected. Fix the dates/sources (or pass --force with a reason "
              "in change_note) and upsert them again.", file=sys.stderr)


def unique_id(items: list[dict], name: str, start: str | None) -> str:
    base = slugify(name)
    if start:
        base = f"{base}-{start[:7]}"
    ids = {i["id"] for i in items}
    candidate, n = base, 2
    while candidate in ids:
        candidate, n = f"{base}-{n}", n + 1
    return candidate


def cmd_mark_past(args) -> None:
    pdir = profile_dir(args.profile)
    data = load_store(pdir)
    run_day = today()
    marked = []
    for it in data["items"]:
        if it.get("status") != "active" or it.get("temporal") == "ongoing":
            continue
        last = it.get("end_date") or it.get("start_date")
        if last and dt.date.fromisoformat(last) < run_day:
            it["status"] = "past"
            it.setdefault("history", []).append({"date": run_day.isoformat(), "changes": ["status: active → past (date passed)"]})
            marked.append(it["id"])
    save_store(pdir, data)
    print(json.dumps({"marked_past": marked}, indent=2))


def parse_feedback_text(text: str) -> tuple[str | None, str]:
    """'no - too far' -> ('no', 'too far'); 'loved it' -> (None, 'loved it')."""
    text = text.strip()
    text = re.sub(r"^[_*`\s]+|[_*`\s]+$", "", text)
    if not text:
        return None, ""
    m = re.match(r"(?i)^(yes|y|no|n|neutral|meh|maybe)\b[\s:,.;\-–—]*(.*)$", text, re.S)
    if m:
        word = m.group(1).lower()
        value = {"y": "yes", "n": "no", "meh": "neutral", "maybe": "neutral"}.get(word, word)
        return value, m.group(2).strip()
    return None, text


def apply_feedback(item: dict, value: str | None, notes: str, when: str) -> bool:
    fb = item.setdefault("feedback", {"value": None, "notes": "", "updated": None})
    if value is None and not notes:
        return False  # blank means nothing
    if fb.get("value") == value and fb.get("notes") == notes:
        return False
    fb["value"], fb["notes"], fb["updated"] = value, notes, when
    return True


def cmd_feedback(args) -> None:
    pdir = profile_dir(args.profile)
    data = load_store(pdir)
    item = next((i for i in data["items"] if i["id"] == args.id), None)
    if not item:
        die(f"no item with id {args.id}. Use `list --brief` to find ids.")
    value = args.value.lower() if args.value else None
    if value is not None and value not in FEEDBACK_VALUES:
        die(f"value must be one of {FEEDBACK_VALUES}")
    changed = apply_feedback(item, value, args.notes or "", today().isoformat())
    save_store(pdir, data)
    print(json.dumps({"id": item["id"], "feedback": item["feedback"], "changed": changed}, indent=2))


ITEM_ID_RE = re.compile(r"<!--\s*item:\s*([a-z0-9-]+)\s*-->")
FEEDBACK_RE = re.compile(r"^\s*[*_]*Feedback[*_]*\s*:[*_]*(.*)$", re.I)


def cmd_ingest_feedback(args) -> None:
    pdir = profile_dir(args.profile)
    data = load_store(pdir)
    by_id = {i["id"]: i for i in data["items"]}
    found = []
    digests = sorted((pdir / "digests").glob("*.md"))  # oldest first, so newest wins
    for path in digests:
        current = None
        for line in path.read_text().splitlines():
            m = ITEM_ID_RE.search(line)
            if m:
                current = m.group(1)
                continue
            fm = FEEDBACK_RE.match(line)
            if fm and current:
                value, notes = parse_feedback_text(fm.group(1))
                if (value or notes) and current in by_id:
                    if apply_feedback(by_id[current], value, notes, path.stem):
                        found.append({"id": current, "value": value, "notes": notes, "from": path.name})
                current = None
    save_store(pdir, data)
    all_fb = [
        {"id": i["id"], "name": i["name"], "category": i.get("category"), "priority": i.get("priority"),
         "origin": i.get("origin"), **(i.get("feedback") or {})}
        for i in data["items"]
        if (i.get("feedback") or {}).get("value") or (i.get("feedback") or {}).get("notes")
    ]
    print(json.dumps({"newly_ingested": found, "all_feedback": all_fb}, indent=2, ensure_ascii=False))


def stale_sources(data: dict) -> list[str]:
    return [name for name, s in data.get("sources", {}).items() if s.get("empty_streak", 0) >= 2]


def cmd_record_sources(args) -> None:
    """Input JSON: [{"name": "...", "url": "...", "produced": 2}, ...]"""
    pdir = profile_dir(args.profile)
    data = load_store(pdir)
    with open(args.file) as fh:
        checked = json.load(fh)
    run_day = today().isoformat()
    for src in checked:
        rec = data["sources"].setdefault(src["name"], {"url": src.get("url"), "checks": 0, "productive": 0,
                                                       "empty_streak": 0, "last_productive": None})
        same_day = rec.get("last_checked") == run_day
        rec["checks"] += 1
        rec["last_checked"] = run_day
        if src.get("url"):
            rec["url"] = src["url"]
        if src.get("produced", 0) > 0:
            rec["productive"] += 1
            rec["empty_streak"] = 0
            rec["last_productive"] = run_day
        elif not same_day:
            # The streak counts days, so two runs on one day can't flag a source.
            rec["empty_streak"] += 1
    save_store(pdir, data)
    print(json.dumps({"recorded": len(checked), "stale_sources": stale_sources(data)}, indent=2))


def cmd_render(args) -> None:
    """Run file JSON:
    {
      "date": "YYYY-MM-DD", "mode": "calibration"|"steady",
      "items": ["id", ...]              # in display order; the store holds the content
      "updated_note": {"id": "what changed"},   # optional
      "notes": ["free text for the run notes section"],
      "season": "optional in-season paragraph",
      "counts": {...}                   # optional; computed if missing
    }
    """
    pdir = profile_dir(args.profile)
    data = load_store(pdir)
    with open(args.run) as fh:
        run = json.load(fh)
    date = run.get("date") or today().isoformat()
    by_id = {i["id"]: i for i in data["items"]}
    missing = [i for i in run["items"] if i not in by_id]
    if missing:
        die(f"run lists ids not in the store: {missing}")
    # Within each timing group: top picks first, then by date. Order in the run
    # file breaks ties, so Claude can still lead with the strongest match.
    rank = {p: n for n, p in enumerate(PRIORITY)}
    order = {i: n for n, i in enumerate(run["items"])}
    items = sorted(
        (by_id[i] for i in run["items"]),
        key=lambda it: (rank.get(it.get("priority"), 9), it.get("start_date") or "9999", order[it["id"]]),
    )
    city = read_config_value(pdir, "city") or args.profile
    title = read_config_value(pdir, "digest_title") or f"{city} digest"

    lines = [f"# {title} — {human_date(date)}", ""]
    mode = run.get("mode", "calibration")
    lines.append(f"_Run on {date} · {mode} mode · {len(items)} items_")
    lines.append("")
    lines.append("> **How to give feedback:** after any item's `Feedback:` line, write `yes`, `no` or "
                 "`neutral` and/or a note (for example `Feedback: no - too far for a weeknight`). "
                 "Blank means nothing. The next run reads these. Found something we missed? Add it to "
                 "`inbox.md` in your profile folder.")
    lines.append("")
    lines.append("## At a glance")
    lines.append("")
    for group in TEMPORAL:
        group_items = [i for i in items if i.get("temporal") == group]
        if not group_items:
            continue
        lines.append(f"**{TEMPORAL_LABEL[group]}**")
        lines.append("")
        for it in group_items:
            mark = PRIORITY_MARK[it.get("priority", "worth-knowing")]
            cat = "/".join(c.capitalize() for c in it.get("category", ["other"]))
            when = short_when(it)
            when = f" ({when})" if when else ""
            note = " _(updated)_" if it["id"] in run.get("updated_note", {}) else ""
            lines.append(f"- {mark} [{cat}] **{it['name']}**{when}: {it.get('summary', '')}{note}")
        lines.append("")
    lines.append("⭐ top pick · • solid option · – worth knowing")
    lines.append("")
    if run.get("season"):
        lines.append("## In season right now")
        lines.append("")
        lines.append(run["season"])
        lines.append("")
    lines.append("## Details")
    lines.append("")
    for group in TEMPORAL:
        group_items = [i for i in items if i.get("temporal") == group]
        if not group_items:
            continue
        lines.append(f"### {TEMPORAL_LABEL[group]}")
        lines.append("")
        for it in group_items:
            mark = PRIORITY_MARK[it.get("priority", "worth-knowing")]
            cat = "/".join(c.capitalize() for c in it.get("category", ["other"]))
            lines.append(f"#### {mark} [{cat}] {it['name']}")
            lines.append(f"<!-- item: {it['id']} -->")
            facts = []
            when = long_when(it)
            if when:
                facts.append(f"**When:** {when}")
            if it.get("venue"):
                where = it["venue"] + (f" ({it['neighborhood']})" if it.get("neighborhood") else "")
                facts.append(f"**Where:** {where}")
            if it.get("price"):
                facts.append(f"**Cost:** {it['price']}")
            facts.append(f"**Priority:** {PRIORITY_LABEL[it.get('priority', 'worth-knowing')]}")
            lines.append(" · ".join(facts))
            lines.append("")
            if it["id"] in run.get("updated_note", {}):
                lines.append(f"> **Changed since last digest:** {run['updated_note'][it['id']]}")
                lines.append("")
            if it.get("body"):
                lines.append(it["body"].strip())
                lines.append("")
            srcs = it.get("sources", [])
            if it.get("url"):
                lines.append(f"Link: {it['url']}")
            if srcs:
                lines.append("Sources: " + "; ".join(f"{s['url']} (checked {s['retrieved']})" for s in srcs))
            lines.append("")
            lines.append("**Feedback:** ")
            lines.append("")
    if run.get("notes"):
        lines.append("## Run notes")
        lines.append("")
        for n in run["notes"]:
            lines.append(f"- {n}")
        lines.append("")

    out = pdir / "digests" / f"{date}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    # A second run on the same day gets its own file (2026-10-03-2.md) so feedback
    # typed into the first one is never overwritten. --overwrite replaces the file.
    n = 2
    while out.exists() and not args.overwrite:
        out = pdir / "digests" / f"{date}-{n}.md"
        n += 1
    out.write_text("\n".join(lines).rstrip() + "\n")
    for it in items:
        if date not in it.setdefault("digests", []):
            it["digests"].append(date)
    # Re-rendering the same date replaces that run's record instead of adding a second one.
    data["runs"] = [r for r in data["runs"] if r.get("file") != str(out.relative_to(ROOT))]
    data["runs"].append({"date": date, "mode": mode, "items": run["items"], "file": str(out.relative_to(ROOT))})
    save_store(pdir, data)
    print(str(out.relative_to(ROOT)))


def human_date(iso: str) -> str:
    d = dt.date.fromisoformat(iso)
    return f"{d.strftime('%A')}, {d.strftime('%B')} {d.day}, {d.year}"


def short_when(it: dict) -> str:
    if it.get("temporal") == "ongoing":
        return it.get("time") or ""
    s = it.get("start_date")
    if not s:
        return ""
    d = dt.date.fromisoformat(s)
    out = f"{d.strftime('%a')} {d.strftime('%b')} {d.day}"
    if it.get("end_date") and it["end_date"] != s:
        e = dt.date.fromisoformat(it["end_date"])
        out += f"–{e.strftime('%b')} {e.day}"
    return out


def long_when(it: dict) -> str:
    base = short_when(it) if it.get("temporal") != "ongoing" else ""
    if it.get("start_date") and it.get("temporal") != "ongoing":
        base = f"{base}, {dt.date.fromisoformat(it['start_date']).year}"
    t = it.get("time")
    if t and it.get("temporal") != "ongoing":
        base = f"{base}, {t}"
    elif t:
        base = t
    return base


def _scalar(raw: str):
    raw = raw.strip()
    if raw.startswith("[") and raw.endswith("]"):
        return [_scalar(x) for x in raw[1:-1].split(",") if x.strip()]
    if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in "\"'":
        return raw[1:-1]
    low = raw.lower()
    if low in ("true", "yes", "on"):
        return True
    if low in ("false", "no", "off"):
        return False
    if low in ("null", "~", ""):
        return None
    if re.fullmatch(r"-?\d+", raw):
        return int(raw)
    return raw


def read_config(pdir: Path) -> dict:
    """Read config.yaml without PyYAML. Supports the subset the template uses:
    nested maps by indentation, scalars, inline [a, b] lists, `- item` lists, # comments."""
    cfg = pdir / "config.yaml"
    if not cfg.exists():
        return {}
    root: dict = {}
    stack: list[tuple[int, object]] = [(-1, root)]
    last_key: list = [None]
    for raw in cfg.read_text().splitlines():
        line = re.sub(r"\s+#.*$", "", raw) if not raw.lstrip().startswith("#") else ""
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip())
        text = line.strip()
        while stack and indent <= stack[-1][0]:
            stack.pop()
        parent = stack[-1][1]
        if text.startswith("- "):
            if isinstance(parent, dict) and last_key[0] in parent and parent[last_key[0]] == {}:
                parent[last_key[0]] = []
                stack.append((indent - 1, parent[last_key[0]]))
                parent = parent[last_key[0]]
            if isinstance(parent, list):
                parent.append(_scalar(text[2:]))
            continue
        if ":" not in text or not isinstance(parent, dict):
            continue
        key, _, rest = text.partition(":")
        key = key.strip()
        if rest.strip():
            parent[key] = _scalar(rest)
        else:
            parent[key] = {}
            stack.append((indent, parent[key]))
        last_key[0] = key
    return root


def read_config_value(pdir: Path, dotted: str):
    node = read_config(pdir)
    for part in dotted.split("."):
        if not isinstance(node, dict) or part not in node:
            return None
        node = node[part]
    return node


def ics_escape(text: str) -> str:
    return (text or "").replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def cmd_export_ics(args) -> None:
    """Calendar file of candidate events. No VALARM blocks, no ATTENDEE lines, ever."""
    pdir = profile_dir(args.profile)
    data = load_store(pdir)
    priorities = set(args.priorities.split(","))
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    cal_name = read_config_value(pdir, "city") or args.profile
    out = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//whats-on-in-your-city//digest//EN",
           "CALSCALE:GREGORIAN", "METHOD:PUBLISH", f"X-WR-CALNAME:{ics_escape(cal_name)} digest (candidates)"]
    count = 0
    for it in data["items"]:
        if it.get("status") != "active" or it.get("temporal") == "ongoing" or not it.get("start_date"):
            continue
        if it.get("priority") not in priorities:
            continue
        start = dt.date.fromisoformat(it["start_date"])
        end = dt.date.fromisoformat(it.get("end_date") or it["start_date"]) + dt.timedelta(days=1)
        desc = f"{it.get('summary', '')}\n{it.get('time') or ''}\n{it.get('url') or ''}\nCandidate from your digest, not a commitment."
        out += [
            "BEGIN:VEVENT",
            f"UID:{it['id']}@whats-on-in-your-city",
            f"DTSTAMP:{stamp}",
            f"DTSTART;VALUE=DATE:{start.strftime('%Y%m%d')}",
            f"DTEND;VALUE=DATE:{end.strftime('%Y%m%d')}",
            f"SUMMARY:{ics_escape(('⭐ ' if it.get('priority') == 'top-pick' else '') + it['name'])}",
            f"DESCRIPTION:{ics_escape(desc)}",
            f"LOCATION:{ics_escape(it.get('venue') or '')}",
            "TRANSP:TRANSPARENT",
            "STATUS:TENTATIVE",
            "END:VEVENT",
        ]
        count += 1
    out.append("END:VCALENDAR")
    path = pdir / (args.output or "calendar/candidates.ics")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\r\n".join(out) + "\r\n")
    print(json.dumps({"file": str(path.relative_to(ROOT)), "events": count}, indent=2))


def cmd_email(args) -> None:
    """Send a digest to the user's own address. Reads SMTP settings from env vars:
    DIGEST_SMTP_HOST, DIGEST_SMTP_PORT (587), DIGEST_SMTP_USER, DIGEST_SMTP_PASSWORD.
    Recipient comes from config.yaml adapters.email.to; nobody else is ever added."""
    import smtplib
    from email.message import EmailMessage

    pdir = profile_dir(args.profile)
    to = read_config_value(pdir, "adapters.email.to")
    if not to or "@" not in to:
        die("set adapters.email.to in config.yaml to your own address")
    digest = Path(args.digest)
    if not digest.is_absolute():
        digest = ROOT / digest
    body = digest.read_text()
    # Only the at-a-glance layer goes in the email; the full file stays local.
    glance = body.split("## Details")[0].strip()
    prefix = read_config_value(pdir, "adapters.email.subject_prefix") or f"{read_config_value(pdir, 'city') or 'City'} Digest"
    msg = EmailMessage()
    msg["Subject"] = f"{prefix} — {digest.stem}"
    msg["To"] = to
    msg["From"] = os.environ.get("DIGEST_SMTP_FROM") or os.environ.get("DIGEST_SMTP_USER") or to
    msg.set_content(glance + f"\n\nFull digest: {digest.relative_to(ROOT)}\n")
    if args.dry_run:
        print(msg.as_string())
        return
    host = os.environ.get("DIGEST_SMTP_HOST")
    user = os.environ.get("DIGEST_SMTP_USER")
    password = os.environ.get("DIGEST_SMTP_PASSWORD")
    if not (host and user and password):
        die("set DIGEST_SMTP_HOST, DIGEST_SMTP_USER and DIGEST_SMTP_PASSWORD (see adapters/email.md)")
    with smtplib.SMTP(host, int(os.environ.get("DIGEST_SMTP_PORT", "587"))) as smtp:
        smtp.starttls()
        smtp.login(user, password)
        smtp.send_message(msg, to_addrs=[to])
    print(json.dumps({"sent_to": to, "subject": msg["Subject"]}))


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    def add(name, fn, help_):
        sp = sub.add_parser(name, help=help_)
        sp.add_argument("profile")
        sp.set_defaults(fn=fn)
        return sp

    add("status", cmd_status, "summary of the store")
    sp = add("list", cmd_list, "print tracked items as JSON")
    sp.add_argument("--status", choices=STATUS)
    sp.add_argument("--upcoming", action="store_true", help="active items not yet past, plus ongoing")
    sp.add_argument("--with-feedback", action="store_true")
    sp.add_argument("--brief", action="store_true", help="omit bodies and sources")
    sp = add("upsert", cmd_upsert, "add or update items from a JSON file")
    sp.add_argument("file")
    sp.add_argument("--force", action="store_true", help="skip the year/source check (explain why in change_note)")
    add("mark-past", cmd_mark_past, "mark passed dated items as past")
    sp = add("feedback", cmd_feedback, "record feedback on one item")
    sp.add_argument("id")
    sp.add_argument("value", nargs="?", help="yes / no / neutral (optional if you give a note)")
    sp.add_argument("--notes", default="")
    add("ingest-feedback", cmd_ingest_feedback, "read Feedback: lines from digests")
    sp = add("record-sources", cmd_record_sources, "log sources checked this run")
    sp.add_argument("file")
    sp = add("render", cmd_render, "write the dated digest Markdown")
    sp.add_argument("run")
    sp.add_argument("--overwrite", action="store_true")
    sp = add("export-ics", cmd_export_ics, "write an .ics of candidate events (no alarms)")
    sp.add_argument("--priorities", default="top-pick,solid")
    sp.add_argument("--output")
    sp = add("email", cmd_email, "email the at-a-glance digest to yourself")
    sp.add_argument("digest", help="path to the digest .md")
    sp.add_argument("--dry-run", action="store_true")

    args = p.parse_args(argv)
    args.fn(args)


if __name__ == "__main__":
    main()

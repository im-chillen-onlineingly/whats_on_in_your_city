---
name: city-digest
description: Builds a personal, taste-filtered digest of local events (music, food, film, books and talks, art, outdoors, community and maker stuff) for one person in one city, saved as dated Markdown with a tracked-items store that learns from feedback. Use when the user runs /digest, /onboard or /feedback, asks what's on in their city this week, or asks to update their taste profile or sources.
---

# City Digest

This skill produces a weekly (or other cadence) digest of things to do for **one person in one city**, filtered by their taste instead of a generic "top 10 things this weekend" list. All per-person data lives in `profiles/<name>/`. Nothing in this file is about any particular person or city. If you catch yourself assuming a city, venue or taste, read the profile instead.

Files in this folder:

| File | When to read it |
|---|---|
| `SKILL.md` (this file) | Every digest run. The workflow and the rules. |
| `onboarding.md` | `/onboard`: the interview that creates a profile. |
| `source-discovery.md` | During onboarding, and whenever sources look thin. |
| `feedback.md` | `/feedback`, and step 2 of every run. |
| `adapters/*.md` | Only for adapters enabled in the profile's `config.yaml`. |
| `templates/` | Blank profile files that onboarding fills in. |

The bookkeeping helper is `tools/digest.py` (Python 3, standard library only). Run it from the repo root as `python3 tools/digest.py <command> <profile> ...`. Use it for anything that touches the tracked store. Don't hand-edit `state/tracked-items.json`.

## Profile layout

```
profiles/<name>/
  config.yaml            city, home area, travel radius, cadence, item cap, mode, adapters
  taste-profile.md       what the person likes and doesn't, in their own words
  sources.md             where to look, by category (a starting point, not a whitelist)
  affinity.md            optional: ranked artists/genres/directors from seed exports
  inbox.md               things the person found that the digest missed
  digests/YYYY-MM-DD.md  one file per run; the person writes feedback inline
  state/tracked-items.json  the tracked store (managed by tools/digest.py)
  seed/                  optional raw exports (never committed, never quoted in output)
```

## Privacy rules (apply to every run)

- Never read the person's calendar, email, contacts or files outside their profile folder. An adapter may only touch what it created itself (see `adapters/README.md`).
- Never put raw seed data (listening history, watch logs) into a digest, a log or a commit. Use `affinity.md` summaries to rank things. Don't quote play counts or hours back in the digest.
- `taste-profile.md` holds only what the person chose to say. Don't store names of companions, health details or anything they asked you to leave out.
- Calendar and email adapters send nothing to anyone but the person, unless `config.yaml` lists other people explicitly. No reminders on candidate events.

## The digest run

Do these steps in order. In a scheduled (headless) run, nobody is there to answer questions: make the reasonable choice, note it under **Run notes**, and keep going.

### 0. Load the profile

1. Pick the profile: the argument to `/digest`, else the only folder in `profiles/` other than `example-*`, else ask (or, headless, stop with a clear message).
2. Read `config.yaml`, `taste-profile.md`, `sources.md`, and `affinity.md` if present.
3. Note today's date and **the current year**. You will check every date against it.
4. Read `mode` from config: `calibration` (default for new profiles) or `steady`. See "Calibration vs steady" below.

### 1. Housekeeping on the store

```
python3 tools/digest.py mark-past <profile>
python3 tools/digest.py ingest-feedback <profile>
python3 tools/digest.py status <profile>
```

`mark-past` closes items whose dates have passed (they stay in the store as history, never deleted). `ingest-feedback` reads any `Feedback:` lines the person filled in on earlier digests.

### 2. Read feedback before searching

Follow `feedback.md`. In short:

- **Blank means nothing.** Don't infer approval or disapproval from silence, and don't let a mostly empty feedback column push you to change anything.
- **Notes outweigh the Yes/No/Neutral value.** "No" on a jazz show could mean wrong genre, wrong night, too far or too expensive. Act on the note when there is one.
- **A user-added item is a strong signal.** Read `inbox.md`. For each new entry, investigate *now*: which source would have caught it, and which category sweep or search was missing? Add the item to the store with `origin: "user-added"` and feedback `yes`. Add the missing source to `sources.md`. Move the entry to the Processed section of `inbox.md` with a one-line note on what you changed.
- When a real pattern shows up (several consistent signals, not one data point), propose a specific edit to `taste-profile.md` or `sources.md` under Run notes. In an interactive run, make the edit if the person agrees. In a headless run, only propose it. Exception: always add new sources found through user-added items.

### 3. Re-verify tracked upcoming items

```
python3 tools/digest.py list <profile> --upcoming --brief
```

For every active dated item that hasn't happened yet, do a fresh search or fetch its page. You're looking for reschedules, cancellations, venue changes, sold-out status and new ticket links. Don't skip this because the item was found recently: this is how changes get caught.

- If something changed, include the item in this run's upsert with the new facts and a plain `change_note` ("rescheduled from Oct 15 to Oct 22", "cancelled per venue site"). Set `status: "cancelled"` for cancellations. Never silently overwrite.
- For ongoing items (market seasons, recurring nights), confirm they still run. If so, upserting them unchanged refreshes `last_checked`. If not, update the body and summary on the same item.

### 4. Sweep every category

Categories come from the profile (`taste-profile.md` sections and `sources.md` headings). **In calibration mode, sweep every category every run, even ones that rarely produce anything.** Thin categories stay in the sweep until there's enough data to know they're quiet rather than under-searched.

For each category, do all three of these as separate steps:

**a. Listed sources.** Check the relevant sources in `sources.md`. Fetch the real calendar or upcoming-events page, not the org's About page.

**b. Interest-first discovery (required, every category, every run).** Search by genre, scene, technique or theme from the taste profile, *independent of any named-artist, named-director or named-author list*. For example: "<city> doom metal show <month> <year>", "<city> ambient concert <month> <year>", "<city> repertory 35mm <month> <year>", "<city> mushroom foraging walk <month> <year>". This step exists because exact-name matching alone produced a silent filter in practice: name checks are easy searches, genre searches are harder ones, and defaulting to the easy one has the same effect as a filter. A match against `affinity.md` or a named favorite makes something a top pick. The absence of a match is never a reason something wasn't searched for.

**c. Open search.** Run at least one open web search per category that isn't tied to a listed source ("<city> <category> this weekend <month> <year>", "new <category> <neighborhood> <year>"), so new venues, blogs and orgs get a fair chance to surface.

For named favorites in `affinity.md` (artists, directors, authors), also check touring and screening announcements. A name match is a strong signal of interest, but most favorites won't be coming through town in any given week. That's expected, not a reason to stop checking.

Keep a list of every source you actually checked and how many items it produced. You'll record it in step 7.

### 5. Verify every date (year check)

**Date-sensitive questions always get a fresh web search.** Don't rely on remembered dates, and don't trust a date you didn't see on a page this run.

For every item you plan to include:

1. Find the date on a page that is clearly about **this year's** edition. Roundup articles and listings from the previous year are the most common source of wrong dates. Recurring festivals, food weeks and art walks move around year to year.
2. Confirm the page's year matches the current year. If the date is next year (a save-the-date in December, say), set `"year_confirmed": true` only after seeing the year on the source.
3. Record the source URL and today's date as `retrieved` in the item's `sources`.
4. If you can't confirm this year's date, either leave the item out or include it as `worth-knowing`, with `ongoing` timing and a body that says the date isn't announced yet. Never guess.

`tools/digest.py upsert` enforces the mechanical part. It rejects items with no source, no retrieval date, a past date or a wrong year. Treat a rejection as a sign to go back and check, not as something to `--force` past.

### 6. Filter, rank and write items

Run everything through `taste-profile.md`:

- **Priority**: `top-pick` is close to a bullseye (core interest plus the right scale or setting, or a named favorite). `solid` is a clear match on category and taste. `worth-knowing` is a partial or soft match, or something the person said they want to know exists even if they'll usually skip it.
- **Timing (`temporal`)**: `this-weekend`, `this-week` (the next seven days), `save-the-date` (further out), `ongoing` (markets, seasons, exhibitions with long runs, recurring nights).
- **Distance**: respect `travel` in config. Something replaceable that's far away is weaker than the same thing closer. Something rare can justify the trip; say so.
- **Smaller and stranger over bigger and glossier**, unless the profile says otherwise, or the person named the artist or event directly.
- **Surface scope without essays.** If there are ten shows in a genre, include the best two or three and mention in one sentence that the field is wider. Don't write a paragraph per option.
- **Flag standouts explicitly.** If something is close to a bullseye, say so plainly in the body ("This is the strongest match this week because...").
- **Cap, never pad.** Stay at or under `item_cap` from config. A quiet category stays quiet. Don't add filler to reach the cap.
- **Seasonal produce or nature**: if the profile cares, write a short "in season right now" paragraph with specifics (what's peaking, what's ending), not just "the market is open."

Write each item as a JSON object in a scratch file (for example `profiles/<name>/state/run-items.json`):

```json
{
  "name": "Event name as the venue writes it",
  "category": ["music"],
  "temporal": "this-week",
  "priority": "top-pick",
  "summary": "5 to 8 word descriptor for the glance line",
  "body": "Full write-up: what it is, why it matches (in terms of the profile), anything practical (tickets, sells out, age limits, how far).",
  "start_date": "2026-10-09",
  "end_date": null,
  "time": "8pm",
  "venue": "Venue name",
  "neighborhood": "Neighborhood",
  "url": "https://canonical-event-page",
  "price": "$18 adv",
  "sources": [{"url": "https://where-you-confirmed-it", "retrieved": "2026-10-03"}],
  "change_note": "only when updating: what changed"
}
```

Use `"category"` values from: music, food, film, literary, art, outdoor, community, maker, learning, other. If an item matches a tracked one, include its `id` so the update goes to the right item.

Then:

```
python3 tools/digest.py upsert <profile> profiles/<name>/state/run-items.json
```

Read the report. Fix and re-upsert anything rejected.

### 7. Record sources

Write the sources you checked to a scratch JSON (`[{"name": "...", "url": "...", "produced": 0}]`) and run:

```
python3 tools/digest.py record-sources <profile> profiles/<name>/state/run-sources.json
```

Any source with zero results on two consecutive runs gets flagged in the output. Mention it under Run notes ("X returned nothing two runs running; keep or drop?"). If the run found a good new **recurring** source, add it to `sources.md` under the right category, with one line on what it covers.

### 8. Render the digest

Create a run file, `profiles/<name>/state/run.json`:

```json
{
  "date": "2026-10-03",
  "mode": "calibration",
  "items": ["ids to include; the renderer groups by timing, then sorts top picks first and by date"],
  "updated_note": {"some-id": "Moved from Oct 15 to Oct 22"},
  "season": "optional in-season paragraph",
  "notes": [
    "Counts: 9 new, 2 updated, 1 cancelled, 3 marked past",
    "Sources flagged: ...",
    "Proposed profile change: ...",
    "Categories that came up empty this run: ..."
  ]
}
```

Include every new item, every updated item and every still-active top pick or solid item that's coming up soon, up to the cap. Then run:

```
python3 tools/digest.py render <profile> profiles/<name>/state/run.json
```

The renderer writes the format: an at-a-glance list first (priority marker, category, name, short descriptor), then full detail under the same headings in the same order, each item with an empty `Feedback:` line. A second run on the same day writes `YYYY-MM-DD-2.md` instead of replacing the first, so typed feedback is never lost. Don't hand-write the digest file. If the format needs to change, change the renderer.

### 9. Adapters (optional)

For each adapter with `enabled: true` in config, follow `adapters/<adapter>.md`. Adapters run after the Markdown digest exists and never replace it. If an adapter fails (connector missing, auth expired), note it under Run notes. Don't let it fail the run.

### 10. End with a short chat summary

Even if the digest file is the real output, always finish with a few lines: items added, updated, cancelled and marked past; the top two or three picks; sources flagged; any proposed profile change; the path to the digest file. The person shouldn't have to open the file to know whether anything happened.

## Calibration vs steady

**Calibration** (`mode: calibration`, the default for new profiles):
- Loose filter. Include more `worth-knowing` items than feels natural. The point is enough volume to judge the sorting.
- Sweep every category every run.
- `item_cap` around 20. Never pad.

**Steady** (`mode: steady`):
- Tighter filter. Mostly top picks and solid options.
- Categories that stayed empty through calibration *and* got no user-added items can be checked every other run instead of every run. List which ones in Run notes.
- `item_cap` around 8 to 12.

**Graduating.** Don't drift out of calibration silently. After at least four runs with real feedback, check whether the feedback is mostly consistent (for example, `worth-knowing` items mostly get no or neutral, while top picks get yes). If so, propose graduating under Run notes, listing what would get tighter. Switch `mode` only when the person agrees, either by editing `config.yaml` or through `/feedback`. They can switch back any time.

## Keeping the profile current

This is a living setup:
- A reaction from the person ("loved it", "not my thing, because...") is a signal to update `taste-profile.md`. Record what they said, not your inference.
- A new venue, org or source the person mentions goes into `sources.md` under the right category.
- A source that's dead, low-signal or wrong gets flagged, then removed once the person agrees.

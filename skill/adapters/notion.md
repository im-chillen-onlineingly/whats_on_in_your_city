# Adapter: Notion (`notion`)

Mirrors the tracked store into a Notion database (one row per item, full write-up in the page body), plus a second database with one page per digest. Notion's table view then works as the at-a-glance layer and each page as the detail.

## Setup

1. Connect **Notion** in Claude (claude.ai → Settings → Connectors). Create an empty page, for example "City Digest", and copy its link (••• → Copy link). With Notion's hosted connector there's no separate sharing step: it can reach whatever your account can. That's exactly why the adapter limits itself to this one page.
2. In `config.yaml`:
   ```yaml
   adapters:
     notion:
       enabled: true
       parent_page_url: "https://app.notion.com/p/..."   # the page you created
       items_database_url: ""      # filled in by the first run
       items_data_source: ""       # filled in by the first run
       digests_database_url: ""    # filled in by the first run
       digests_data_source: ""     # filled in by the first run
   ```
3. For scheduled runs, add the connector's fetch, create-pages, update-page and create-database tools to `profiles/<name>/allowed-tools.txt`. Don't allow its search, comment, move or user-lookup tools. The adapter doesn't need them.

## First run: create the databases

If `items_database_url` is empty, create a database under `parent_page_url` called "<city> digest items" with these properties:

| Property | Type | From the store |
|---|---|---|
| Name | title | `name` |
| Item ID | text | `id` (the matching key, so don't edit it) |
| Category | multi-select | `category` |
| Timing | select: This weekend / This week / Save the date / Ongoing | `temporal` |
| Priority | select: Top pick / Solid option / Worth knowing | `priority` |
| Summary | text | `summary` |
| Date | date (with end date) | `start_date`, `end_date` |
| Venue | text | `venue` |
| Status | select: Active / Past / Cancelled | `status` |
| Last checked | date | `last_checked` |
| Source | url | first source URL |
| Feedback | select: Yes / No / Neutral | `feedback.value` |
| Feedback notes | text | `feedback.notes` |
| Origin | select: Digest / Added by me | `origin` |

Then create "<city> digests" (Name as a title, Date, Items added as a number, Items updated as a number). Save both URLs in config. Suggested views (make them if the connector supports it, otherwise tell the person how): By timing (grouped by Timing, filtered to Status = Active), and Archive (everything, sorted by Date descending).

## Per run

1. **Pull feedback first**, before anything is written, so nothing typed in Notion is lost. Fetch the items database and, for any row whose Feedback or Feedback notes differ from the store, record it with `python3 tools/digest.py feedback <profile> <item-id> <value> --notes "..."`. Notion feedback counts the same as feedback typed into a digest. If both exist, the more recent one wins.
2. **New rows added by hand** (no Item ID) are user-added items. Handle them as in `skill/feedback.md` section 3, then fill in their Item ID.
3. **Upsert every item touched this run** (new, updated, marked past, cancelled), matching on Item ID. The page body is the item's `body`, followed by the source list and any change history. Set Status and Last checked every time.
4. **Create one page in the digests database**, titled "Digest — <run date>", using the run date rather than a date range (save-the-date items can be months out). The body is the at-a-glance section of that run's digest file. Fill in the counts.

## Connector notes (tested 2026-10-03)

- Create databases with the connector's create-database tool, `parent` set to the page ID. Keep the returned `collection://...` data-source ID: new rows go under that ID, not under the database URL. Save it in config as `items_data_source` and `digests_data_source`.
- Date properties are written as split keys: `date:Date:start`, `date:Date:end` (ranges only), `date:Date:is_datetime: 0`. Multi-select values are a JSON array string, for example `"[\"Food\", \"Outdoor\"]"`.
- To read feedback, fetch each row page you created (by the URL you stored) or query the items data source. Don't use workspace search.

## Safety

- Work only inside `parent_page_url` and the two databases. Never search the workspace, and never read other pages.
- Don't share pages, add people, or @-mention anyone.
- Notion's per-page reminders can't be set through the API, and that's fine. Don't try. For a notification, use the email adapter or the calendar's digest-ready event.

# Adapter: Google Calendar (`google_calendar`)

Creates muted all-day "candidate" events for dated top picks and solid options on a **dedicated calendar**. Optionally, it also creates one "digest ready" event per run, the only event that's allowed to notify. The point is to see options next to your week without them behaving like commitments.

## Setup

1. In Claude (claude.ai → Settings → Connectors, or the desktop app), connect **Google Calendar**. Claude Code uses the same connectors when you're signed in with your Claude account.
2. In Google Calendar, create a new calendar called **City Digest** (or whatever `calendar_name` says). Using a separate calendar means the adapter never needs to look at your real one, and you can hide all candidates with one click.
3. Set in `config.yaml`:
   ```yaml
   adapters:
     google_calendar:
       enabled: true
       calendar_name: "City Digest"
       priorities: [top-pick, solid]
       digest_ready_event: false   # true = one notifying event per run
       attendees: []               # leave empty
   ```
4. For scheduled runs, add the connector's create, update and list-calendars tools to `profiles/<name>/allowed-tools.txt` (their exact names are shown in Claude Code's `/mcp` list). Don't allow its delete or respond-to-event tools.

## Per run

1. **Find the calendar.** List calendars and pick the one whose name exactly matches `calendar_name`. Save its ID as `calendar_id` under the adapter in config the first time. If it doesn't exist, don't fall back to the primary calendar. In an interactive run, offer to create it. In a headless run, skip the adapter and note it.
2. **Find this adapter's own events.** Search only that calendar, only from today to `lookahead_weeks` ahead, and only for the marker `[city-digest:`. Map each event to an item id via its `[city-digest:<item-id>]` marker. Ignore any event without the marker. Never read other calendars.
3. **For each active, dated item at the configured priorities:**
   - Not on the calendar yet: create an all-day event (multi-day if there's an `end_date`) with:
     - title: the item name, prefixed `⭐ ` for top picks;
     - description: the summary, time, venue, link, a line saying "Candidate from your digest, not a commitment", and the marker `[city-digest:<item-id>]` on the last line;
     - **reminders: none.** Explicitly override defaults with an empty list (for example `reminders: {useDefault: false, overrides: []}`) so the calendar's default reminders don't apply;
     - **show as free** (transparency `transparent`);
     - a muted color (Graphite, colorId `8`) so candidates read as different from real plans;
     - **no attendees, and no guest notifications.**
   - Already there, and the date, time or venue changed: update the event in place and add a line to the description, for example "Moved from Oct 11 (checked Oct 10)".
   - Cancelled: update the title to start with `CANCELLED: ` and keep the event, so you can see what fell through. Don't delete events.
4. **Optional "digest ready" event.** If `digest_ready_event: true`, create one short timed event (15 minutes, starting a few minutes after the run ends) titled "<city> digest ready — <date>", with the path to the digest file and the counts in the description, and a single popup reminder at 0 minutes. That's the only event allowed to notify.

## Connector notes (tested 2026-10-03)

With the Google Calendar connector, these settings gave the right result. The event came back with `useDefaultReminders: false`, no reminder overrides, `transparency: transparent` and no attendees:

- `allDay: true`, `startTime` and `endTime` at local midnight, with `endTime` the day *after* the last day;
- `useDefaultReminders: false` and no `overrideReminders` (no reminders at all);
- `availability: AVAILABILITY_FREE`, `colorId: "8"`;
- `notificationLevel: NONE` on create and on every update;
- `calendarId` set to the saved City Digest ID, always. The connector defaults to the primary calendar when it's left out.

To find the adapter's own events, list events on that calendar with `fullText: "city-digest"` and a date range, then keep only results whose description contains the exact `[city-digest:<item-id>]` line. Updates only need the fields that changed.

## Safety

- Never add attendees. If `attendees` in config is non-empty, ask the person in an interactive run before inviting anyone, every time someone new appears. In a headless run, ignore it and note it.
- Never read, list or modify events without the marker, or on any other calendar.
- If the connector can't set "no reminders" or "free", don't create the event. Note it and fall back to the `ics` adapter.

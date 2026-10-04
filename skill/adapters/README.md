# Output adapters

The Markdown digest in `profiles/<name>/digests/` is always written first and is always the main output. Adapters copy the run's results somewhere else. Each one is optional, off by default, and set up in the profile's `config.yaml` under `adapters:`.

| Adapter | What it does | Needs |
|---|---|---|
| [`ics`](ics.md) | Writes `calendar/candidates.ics` with dated top picks and solid options. You import or subscribe to it. | Nothing |
| [`google_calendar`](google-calendar.md) | Creates muted all-day candidate events on a dedicated calendar, plus an optional single "digest ready" event that notifies. | Google Calendar connector in Claude |
| [`notion`](notion.md) | Mirrors tracked items into a Notion database, plus one page per digest. | Notion connector in Claude |
| [`email`](email.md) | Sends the at-a-glance summary to your own address (Gmail draft or send, or plain SMTP). | Gmail connector, or SMTP settings |

## Rules every adapter follows

1. **Runs after the Markdown digest exists, never instead of it.** If an adapter fails, the run still succeeds. Note the failure under Run notes and in the chat summary.
2. **Touches only what it created.** Adapters never list, read or search the person's existing calendar events, emails, contacts or Notion pages. They find their own objects by a marker (`[city-digest:<item-id>]` in a description or property) or by an ID or URL saved in `config.yaml`. If a connector only offers broad search, search only for the marker string, and ignore anything in the results that doesn't carry it.
3. **Nobody but the person.** No attendees, recipients, shares or mentions unless `config.yaml` lists them explicitly. Even then, in an interactive run, confirm with the person before the first send to anyone new. In a headless run, skip anyone new and note it.
4. **No reminders on candidates.** Candidate calendar events are created without notifications and shown as free. The only thing allowed to notify is the single, opt-in "digest ready" event or email per run.
5. **Idempotent.** Re-running an adapter updates the objects it already made (matched by item id). It doesn't duplicate them. Cancelled items are updated to say so. Past items are left alone.
6. **Nothing private in logs.** Don't echo connector responses, except for the objects the adapter created.

## Scheduled runs and connectors

Connector tools (`mcp__...`) aren't allowed in headless runs by default. To let a scheduled run use one, list the exact tool names, one per line, in `profiles/<name>/allowed-tools.txt`. `scripts/run-digest.sh` adds them to that run's allowed tools. The adapter doc for each connector names the tools it needs. Allow only those, never a whole server.

## Adding a new adapter

Create `skill/adapters/<name>.md` with these sections: what it does, setup, config keys, the per-run steps, and safety. Add the config block (off by default) to `skill/templates/config.template.yaml`, and add a row to the table above. If part of it can be deterministic (a file format, an API call with a token in an environment variable), put that part in `tools/digest.py` as a subcommand rather than in prose.

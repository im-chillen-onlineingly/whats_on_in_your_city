# Adapter: calendar file (`ics`)

Writes `profiles/<name>/calendar/candidates.ics`, a standard calendar file with every active, dated item at the chosen priorities. It needs no accounts and no connectors, so it's the safest way to see digest items in a calendar.

## Config

```yaml
adapters:
  ics:
    enabled: true
    priorities: [top-pick, solid]   # which items become events
```

## Per run

After the digest is rendered:

```
python3 tools/digest.py export-ics <profile> --priorities top-pick,solid
```

Use the `priorities` list from config, joined with commas. The file is rewritten from the whole store each run, so reschedules move, and cancelled or past items drop out.

## What's in it (and what isn't)

- All-day events, marked **tentative** and **free**, titled with the item name (⭐ for top picks). The description holds the summary, time and link, and says the event is a candidate, not a commitment.
- **No alarms** (`VALARM`) and **no attendees**. The script never writes either, so importing the file can't trigger reminders or send invites.
- Ongoing items (markets, recurring nights) aren't included. They'd clutter the calendar.

## Using the file

- **One-off import:** double-click it, or use your calendar app's import command. Import into a separate calendar (for example "City Digest") so you can hide it with one click. Re-importing updates events with the same IDs in most apps.
- **Subscription:** apps that subscribe to a URL need the file hosted somewhere. That's out of scope here. Hosting it publicly would expose your plans, so if you do, use an unguessable private URL.

# What's On In Your City

A weekly digest of things to do in your city (shows, food events, screenings, readings, art walks, outdoor and community stuff), picked for **your** taste rather than a generic top-ten list. It runs in [Claude Code](https://claude.com/claude-code) on your own computer, searches the web fresh each time, and saves a dated Markdown file you can read anywhere. It gets better as you tell it what you liked and what it missed.

Here's what a digest looks like: [`profiles/example-seattle/digests/2026-10-03.md`](profiles/example-seattle/digests/2026-10-03.md). It was made for a fictional Seattle persona called Sam.

## What you need

- **Claude Code** with a Claude subscription or API account. Install it from [claude.com/claude-code](https://claude.com/claude-code), either the desktop app or the `claude` terminal command.
- **Python 3**, which runs the small bookkeeping script. On a Mac, open Terminal and type `python3 --version`. If macOS offers to install "command line developer tools", say yes. On Windows, install it from [python.org](https://www.python.org/downloads/).
- This folder on your computer: click **Code → Download ZIP** on GitHub and unzip it, or `git clone` it.

That's all. **You don't need Notion, Google Calendar, Gmail or any other account.** The digest is a plain Markdown file in this folder. Those three are optional extras for sending the results somewhere else; see [Optional outputs](#optional-outputs).

## Try it first with the example (optional, about 10 minutes)

Before setting up your own profile, you can see a full run using **Sam**, a made-up Seattle persona that ships with the repo. Sam's folder shows every input a real user ends up with:

| File | What it is | Yours comes from |
|---|---|---|
| [`config.yaml`](profiles/example-seattle/config.yaml) | City, neighborhood, travel radius, schedule, item cap, outputs | `/onboard` |
| [`taste-profile.md`](profiles/example-seattle/taste-profile.md) | Likes and dislikes, in their own words | `/onboard` |
| [`sources.md`](profiles/example-seattle/sources.md) | Where to look for events in that city | `/onboard` (source search) |
| [`inbox.md`](profiles/example-seattle/inbox.md) | Things the digest missed (empty to start) | You, any time |
| [`onboarding-transcript.md`](profiles/example-seattle/onboarding-transcript.md) | What the interview felt like | For reference only |
| [`digests/2026-10-03.md`](profiles/example-seattle/digests/2026-10-03.md) | A finished digest | Every run |

To run it yourself, copy Sam into a scratch folder, so the committed example stays as it is. The copy is ignored by git. In Terminal, in this folder:

```bash
cp -R profiles/example-seattle profiles/try-sam
```

Then in Claude Code, in this folder, type `/digest try-sam`. You'll get a fresh digest for Sam in `profiles/try-sam/digests/`, with this week's real Seattle events. Delete `profiles/try-sam` when you're done.

## Setup (about 5 minutes, plus a 15–25 minute chat)

1. Open this folder in Claude Code. In the desktop app, start a new Code session and choose this folder. In a terminal, `cd` into the folder and run `claude`.
2. Type:
   ```
   /onboard
   ```
3. Answer the questions. Claude interviews you about your city, how far you'll travel, music, food, film, books, art, outdoors and community stuff. Skip anything you like. You can optionally share a Spotify, Last.fm or Letterboxd export. If you do, it goes in a private `seed/` folder that's never uploaded anywhere.
4. Claude searches for good event sources in your city and shows you the list. Cut or add anything.
5. Say yes when it offers to run your first digest. It takes a while (it really is searching and checking dates), then saves `profiles/<your-name>/digests/<today>.md`.

Everything about you stays in `profiles/<your-name>/` on your computer. That folder is excluded from git, so it won't be uploaded even if you publish your own copy of this repo.

## Running it

Any time, in Claude Code in this folder:

```
/digest
```

(or `/digest <name>` if there's more than one person set up on this computer).

### Schedule it weekly

Pick whichever fits:

**Mac, built-in scheduler (launchd).** In Terminal, in this folder:

```bash
scripts/install-schedule.sh <your-name>
```

That runs every Sunday at 8:00. For another day and time, add weekday (0 = Sunday), hour and minute. This example is Thursday at 18:30:

```bash
scripts/install-schedule.sh <your-name> 4 18 30
```

The Mac needs to be on. If it was asleep, the run happens when it wakes. Logs go to `logs/`. To stop it:

```bash
scripts/install-schedule.sh <your-name> --remove
```

**Linux or Mac, cron.** Run `crontab -e` and add a line like this (Sunday 8:00):

```
0 8 * * 0 /full/path/to/this/folder/scripts/run-digest.sh <your-name>
```

**Claude desktop app, scheduled task.** In a Code session in this folder, ask Claude to *"schedule `/digest <your-name>` every Sunday at 8am"*, or use the app's scheduled-tasks feature with the prompt `/digest <your-name>`. The app has to be open at that time.

Scheduled runs use the `claude` command-line tool, which has its own login, separate from the desktop app. Before the first scheduled run, open Terminal, run `claude`, type `/login` and sign in. Run `claude auth status` to check: it should say `"loggedIn": true`. A test run (`scripts/run-digest.sh <your-name>`) takes about 10 minutes, and its log is saved in `logs/`.

Scheduled runs use `scripts/run-digest.sh`, which only allows web search, reading files, writing inside your own profile folder, and the bookkeeping script. If a scheduled run needs to ask you something, it makes a sensible choice instead and notes it at the bottom of the digest under **Run notes**.

## Giving feedback (this is what makes it good)

Three ways, all optional:

1. **Write in the digest.** Every item ends with an empty `Feedback:` line. Type `yes`, `no` or `neutral` and/or a note:
   ```
   **Feedback:** no - too far for a weeknight
   **Feedback:** yes, more like this please
   **Feedback:** already had tickets
   ```
   Leaving it blank is fine. Blank means nothing, not "no". **Notes matter more than yes/no**, because "no" alone could mean wrong genre, wrong night or too far.
2. **Tell it.** In Claude Code, type `/feedback` followed by whatever you want to say, for example `/feedback stop sending me brunch things` or `/feedback the mushroom show was perfect`. It records it, and for bigger changes it shows you the exact edit to your profile before making it.
3. **Tell it what it missed.** Found something great on your own? Add a line to `profiles/<your-name>/inbox.md`. The next run treats this as the most important feedback there is: it works out *why* the item was missed and fixes its sources.

You can also edit `taste-profile.md` and `sources.md` directly at any time. They're plain text.

### Calibration, then steady

The first few digests are intentionally broad (up to about 20 items, more "worth knowing" extras) so your feedback has something to work with. After a few weeks of feedback, a digest will suggest switching to **steady** mode: fewer, tighter picks. Say yes with `/feedback switch to steady mode`, or change `mode:` in `profiles/<your-name>/config.yaml`.

## Reading a digest

- **At a glance** comes first: one line per item, grouped by *this weekend / this week / save the date / ongoing*.
  - ⭐ = top pick, a close match
  - • = solid option
  - – = worth knowing exists, fine to skip
- **Details** follow in the same order: what it is, why it matched, when and where, cost, links, and the source each date was checked against.
- **Run notes** at the bottom: what changed since last time, sources that seem dead, and any suggested changes to your profile.

The digest also keeps a running record in `state/tracked-items.json`. Reschedules and cancellations are caught and called out ("Changed since last digest: moved from Oct 15 to Oct 22"). Past events are kept as history, not deleted.

## Optional outputs

The Markdown file is always made. You can also turn on any of these in `profiles/<your-name>/config.yaml` (all are off by default):

| Output | What you get | Setup |
|---|---|---|
| `ics` | A calendar file of top picks and solid options that you can import into any calendar app. No alarms, no invites. | Set `enabled: true`. Nothing else. |
| `google_calendar` | Muted "candidate" events on a separate *City Digest* calendar, plus an optional single "digest ready" notification. | Google Calendar connector in Claude. See [`skill/adapters/google-calendar.md`](skill/adapters/google-calendar.md) |
| `notion` | A Notion database of everything tracked, plus a page per digest. | Notion connector in Claude. See [`skill/adapters/notion.md`](skill/adapters/notion.md) |
| `email` | The at-a-glance summary emailed to **you** (and only you). | Gmail connector, or any email account's SMTP settings. See [`skill/adapters/email.md`](skill/adapters/email.md) |

Safety defaults for all of them: nothing is sent to anyone but you, candidate calendar events never remind you, and the adapters never read your existing calendar, inbox, contacts or Notion pages. They only touch what they created.

## Starting over

- **Forget history but keep your taste profile:** delete `profiles/<your-name>/state/` and `profiles/<your-name>/digests/`.
- **Redo the interview:** run `/onboard <your-name>` and choose to update, or delete the whole `profiles/<your-name>/` folder and run `/onboard` again.
- **Stop scheduled runs:** `scripts/install-schedule.sh <your-name> --remove`, or remove the cron line or scheduled task.

## How it works (for the curious)

```
skill/                 the generic instructions Claude follows (no personal data)
  SKILL.md             the digest run, step by step
  onboarding.md        the /onboard interview
  source-discovery.md  how sources for a new city are found
  feedback.md          how feedback is read and acted on
  adapters/            optional outputs
  templates/           blank profile files
tools/digest.py        tracked store: dedupe, reschedule tracking, year checks, rendering, .ics, SMTP
tools/seed_summary.py  turns optional exports into a ranked affinity file
.claude/commands/      /onboard, /digest, /feedback, /find-sources
scripts/               headless run and launchd scheduling
profiles/              one private folder per person (only the fictional example is committed)
```

A few rules are built in because they mattered in practice:

- **Every date gets checked against this year.** Last year's roundup articles are the most common source of wrong dates, so the script rejects items without a source link and retrieval date, or with a date in the wrong year.
- **Search by interest, not just by name.** Each category is searched by genre or theme ("doom show", "repertory 35mm", "mushroom walk"), not only for your named favorite artists. Name-only matching quietly hides most of what you'd like.
- **Every category gets checked every week during calibration**, even quiet ones, until there's evidence they're really quiet.
- **Tracked events are re-checked** each run, to catch reschedules and cancellations.
- **Never padded.** A quiet week is a short digest.

## Contributing

Issues and pull requests are welcome, especially source-discovery tips for new cities and new output adapters (see [`skill/adapters/README.md`](skill/adapters/README.md)). Please never include anyone's real profile in a pull request.

## License

MIT. See [LICENSE](LICENSE).

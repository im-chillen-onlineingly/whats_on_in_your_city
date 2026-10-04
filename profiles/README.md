# Profiles

One folder per person. Everything in here is private by default: `.gitignore` excludes every profile except `example-seattle/`, which belongs to a made-up persona ("Sam") and exists to show what a working profile looks like.

Create your own with `/onboard` in Claude Code. Don't edit the example to make it yours. If you do, `git status` will show your changes as ready to commit.

```
profiles/<name>/
  config.yaml            city, travel, cadence, item cap, mode, adapters
  taste-profile.md       what you like and don't, in your words (edit any time)
  sources.md             where to look, by category (edit any time)
  affinity.md            optional, from exports you chose to share
  inbox.md               things the digest missed; add a line and the next run follows up
  digests/YYYY-MM-DD.md  one per run; write your feedback inline
  calendar/              .ics file if the ics adapter is on
  state/                 tracked-items.json and scratch files (managed by tools/digest.py)
  seed/                  raw exports; never committed, even for the example
```

To start over, delete your profile folder (or just `state/` and `digests/` to keep your taste profile but forget history), then run `/onboard` again.

---
description: Tell the digest what you liked, didn't, or found yourself
argument-hint: "[what you want to say]"
---

The person wants to give feedback on their city digest: "$ARGUMENTS"

Read `skill/feedback.md` and follow section 2 ("/feedback"). Work on the only non-example profile in `profiles/` (ask if there are several).

- Run `python3 tools/digest.py ingest-feedback <profile>` first, so you're working from current data.
- If $ARGUMENTS is empty, ask what they'd like to say. Offer examples: "the Thursday show was great", "fewer brunch things", "I found a market you missed", "switch to steady mode".
- Record item feedback with `tools/digest.py feedback`. Propose exact edits to `taste-profile.md`, `sources.md` or `config.yaml`, and make them once they agree.
- For something they found themselves, follow section 3 (user-added items) straight away.
- Finish by confirming in one or two lines what will change in the next run.

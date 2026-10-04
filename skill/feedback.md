# Feedback: how it's collected and how it changes future runs

Feedback is what turns a generic events list into a digest that fits one person. It comes in three ways, and all three end up in the tracked store.

## 1. Inline in a digest (the main way)

Every item in `digests/YYYY-MM-DD.md` ends with an empty line:

```
**Feedback:** 
```

The person types after the colon:

| They write | Stored as |
|---|---|
| `yes` | value yes, no note |
| `no - too far for a Tuesday` | value no, note "too far for a Tuesday" |
| `neutral, would go if a friend asked` | value neutral, note |
| `already have tickets!` | no value, note only (still counts) |
| *(nothing)* | nothing. Blank means blank. |

`y`, `n`, `meh` and `maybe` are accepted as shorthand. `python3 tools/digest.py ingest-feedback <profile>` reads every digest, oldest first, so a later answer on the same item wins.

## 2. `/feedback` (conversational)

The person says things like "the noise show was great", "stop sending me brunch stuff", or "switch me to steady mode". Handle it like this:

1. Find the item(s) with `python3 tools/digest.py list <profile> --brief`. Match on name and date. If it's ambiguous, ask.
2. Record item-level feedback with `python3 tools/digest.py feedback <profile> <id> yes|no|neutral --notes "their words"`.
3. If it's about taste in general ("no more brunch"), propose the exact line to add to or change in `taste-profile.md`, show it, and write it once they agree. Record what they said, not your interpretation of it.
4. If it's about the setup ("fewer items", "run on Thursdays", "graduate to steady"), edit `config.yaml` and say what changed.
5. If they mention something they found themselves, treat it as a user-added item (section 3).

## 3. User-added items (`inbox.md`)

When the person adds something the digest missed, either in `inbox.md` or by telling you, that's a **stronger signal than an ordinary "no"**. It points to a gap in sourcing or searching, not a taste mismatch. Act on a single instance; don't wait for a pattern.

For each one:
1. Add it to the store with `"origin": "user-added"` and `"feedback": {"value": "yes", "notes": "added by user: <their note>"}` (the usual date and source checks still apply).
2. Work out why it was missed. Which source lists it? Was the category swept? Was a genre-first search skipped? Was the travel radius too tight?
3. Fix the cause: add the source to `sources.md`, add a search pattern under that category, or propose a profile change.
4. Move the line in `inbox.md` to **Processed**, with a short note like `→ added <source> to sources.md (music)`.

## How to weigh feedback

- **Blank means nothing.** Most items won't have feedback, especially early on. Never infer approval, disapproval or indifference from silence.
- **Notes outweigh values.** A bare value is a cheap aggregate signal. The note says what actually went wrong or right. If a note complicates the value ("no, but only because I was away"), follow the note.
- **Patterns, not points.** Except for user-added items, don't change the profile from a single answer. Look for repeated, consistent signals: several "no" answers on a category or tag means tighten it, several "yes" answers on soft matches means loosen it.
- **Be specific.** When proposing a change, name the exact line in `taste-profile.md`, the category or priority rule, or the source. "Seems less into jazz" isn't a proposal. "Move big-band and trad jazz to non-interests, keep free improv (3 no's with notes on swing nights, 2 yes's on improv sets)" is.
- **Feed the calibration check.** Feedback by priority tier tells you whether the sorting works. If `worth-knowing` items keep getting "yes", the filter is too tight. If top picks keep getting "no", the profile is wrong somewhere. Say which.

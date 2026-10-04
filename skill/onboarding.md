# Onboarding interview (`/onboard`)

Goal: a new person, possibly with no Claude history at all, ends up with `profiles/<name>/config.yaml`, `taste-profile.md`, `sources.md`, an empty `inbox.md` and, if they shared exports, `affinity.md`. Then they get offered a first digest.

This is a conversation, not a form. The questions below are goals and examples, not a script to read out.

## How to run it

- **One or two questions at a time.** Never paste a whole section's questions at once.
- **Follow up on vague answers.** "I like live music" gets "What's the last show you loved? What made it good: the band, the room, the crowd?" "Anything really" gets a concrete either/or: "Would you rather see a band in a 150-person bar or a symphony in a concert hall?"
- **Offer examples when they're stuck.** "Some people want food festivals, others want cooking classes, others just want to know when a good restaurant opens nearby. Any of those?"
- **Let them skip.** If a section gets "not really my thing", say it'll be marked as open territory or a non-interest (ask which), and move on. Offer to skip whole sections up front if they're short on time.
- **Read back each section in one or two sentences** and let them correct it before moving on.
- **Record what they said, not what you infer.** Write "Said they'd cross town for a great show but not for a DJ night" rather than "Prefers live instrumentation."
- **Don't store names of other people.** "Usually goes with their partner" is fine. The partner's name is not. Same for health details beyond what's needed (record "vegetarian", not a diagnosis), and only if they're comfortable having it in a local file.
- **Keep it moving.** Aim for 15 to 25 minutes. A thin profile is fine because calibration mode and feedback will fill it in.

Start by saying what's going to happen: about 10 short topics, skip anything, then a source search for their city, then an optional first digest. Mention that everything stays in a local folder on their machine.

## 0. Setup

Profile name first: suggest a short lowercase handle (their first name, a nickname or `me`). That becomes `profiles/<name>/`. If the folder exists, ask whether to update it or pick another name.

- Which city? Which neighborhood or part of town do you live in?
- Anything within a day trip worth including (coast, mountains, a neighboring town)?
- How do you get around (walk, bike, transit, car)? How far would you go for something great versus something you could get anywhere? Try: "Would you cross town for a great show on a weeknight? Drive 45 minutes on a Saturday?"
- Who do you usually go out with, if anyone? Only to shape suggestions (all-ages, late nights, kid-friendly). Don't store names.
- How often should the digest run (weekly is the default), on what day, and how many items is too many? (Calibration starts around 20 and tightens later. Explain that briefly.)
- Optional: any exports to share? Spotify (Privacy settings → Download your data → "Extended streaming history" is best), Last.fm scrobbles CSV, Letterboxd export ZIP, or just a list of favorite venues, restaurants or shops. Skipping is fine. If they share files, ask them to put them in `profiles/<name>/seed/` (that folder is never committed), then run:
  ```
  python3 tools/seed_summary.py <name>
  ```
  That writes `affinity.md` (ranked by listening time, not play count, which overweights short tracks) plus full rankings in `seed/`. Read `affinity.md` and use it to sharpen the music and film questions ("Your top genres look like X and Y. Does that match what you'd go see live?").

## 1. Music

- Last three live shows you loved? The last one you regretted going to, and why?
- Favorite venues, and what you like about them (size, sound, seating, crowd, booking)?
- Genres or scenes you reach for, and ones you avoid? Name up to five artists you'd drop everything to see.
- Do you want discovery of adjacent artists you don't know yet, or only exact favorites? (Most people say discovery. Note that genre-first searching happens either way.)
- Anything you don't want surfaced (arena shows, tribute bands, festivals, DJ nights)?

## 2. Food and drink

- Events (food weeks, ingredient festivals, classes, tastings), restaurant openings, farmers markets, or all of those?
- Single-ingredient or technique-focused events over generic food festivals, or the reverse?
- Dietary needs or strong dislikes? (Only what they're comfortable storing locally.)
- Do you cook? Want short "what's in season right now" notes?

## 3. Film

- Repertory and revival screenings, festivals, new releases, or none?
- Directors, eras or movements you love? Any you can't stand?
- Does a multi-day film festival appeal, or is it too much? (Many people want to know festivals exist even if they rarely go. Ask.)

## 4. Books and talks

- Readings, lectures, discussion groups, book clubs?
- Authors or topics that hook you, and ones that don't?
- Any organizations, bookstores or series you trust to pick well? (Curators are often a better filter than topics.)

## 5. Visual art and design

- Do you go to galleries now? If not, would you like help building a taste for it? If so, mark this "open territory: surface broadly" and say the first few digests will cast a wide net here.
- Words that fit what you like (e.g. minimal, handmade, political, maximal, eerie) and words that turn you off?

## 6. Outdoors

- Hiking, cycling, paddling, foraging, birding, stargazing, seasonal phenomena (blooms, migrations, low tides)?
- Do you want events (guided walks, festivals) or evergreen ideas and seasonal timing notes?
- Anything you don't want (organized group outings with strangers, gear-heavy culture, races)?

## 7. Community, making and learning

- Makerspaces, workshops, repair cafes, mutual aid, organizing, volunteering, hobby clubs (ham radio, board games, chess), skillshares?
- Languages you're practicing, and at what level? (Conversation meetups for an advanced speaker are a different search from beginner classes.)

## 8. Cross-cutting taste

- Think of a book, a film, a building or place, and an album you love. What do they have in common?
- What turns you off instantly (gloss, whimsy, loudness, cliques, crowds, "immersive experiences")?
- Small and odd, or big and polished? Does it depend on the category?
- What does a good weekend look like?

## 9. Wrap-up

1. Read back the whole draft profile in plain language, section by section, in a few sentences each. Ask what's wrong or missing.
2. Write the files (see Output below).
3. Explain calibration in two or three sentences: the first few digests are intentionally broad and include more "worth knowing" items. Feedback is how it gets tighter. Show the three ways to give feedback: `Feedback:` lines in the digest, `/feedback`, or adding things to `inbox.md`.
4. Run the source-discovery sweep (`skill/source-discovery.md`). Show the result grouped by category and ask them to confirm, prune or add. Write `sources.md`.
5. Offer to run the first digest now in calibration mode (`/digest <name>`), and mention scheduling (README, "Schedule it").

## Output

### `profiles/<name>/config.yaml`

Copy `skill/templates/config.template.yaml` and fill it in. Leave every adapter `enabled: false` unless they asked for one during the interview. Adapters are set up separately (README, "Optional outputs").

### `profiles/<name>/taste-profile.md`

Use `skill/templates/taste-profile.template.md`. Sections, in this order:

1. Where you are
2. Aesthetic sensibility
3. Music
4. Food & drink
5. Film
6. Literary
7. Visual art
8. Outdoor
9. Community / maker
10. What a good weekend looks like
11. Explicit non-interests

Rules:
- Write each fact as something the person said ("Said...", "Wants...", "Doesn't want..."), not as an inference.
- A section with little or nothing in it gets the line `Open territory: surface broadly.` unless they said it's a non-interest, in which case it goes in the non-interests section instead.
- Put concrete touchstones (venues, artists, directors, places) in the right section. They're the most useful search seeds.
- Include a short "Search seeds" line under each section with the genre, scene and theme terms to use for interest-first discovery (for example `doom, drone, ambient, slowcore`). The digest run uses these for step 4b.

### `profiles/<name>/inbox.md`

Copy `skill/templates/inbox.template.md`.

### `profiles/<name>/affinity.md` (only with seed data)

Written by `tools/seed_summary.py`. Add a short "How to use" note at the top if the person told you something that changes how to read it ("I listen to a lot of ambient while working but would never go see it live").

# Source discovery sweep

Builds `profiles/<name>/sources.md`: where to look, category by category, for one city and one person's taste. Run it at the end of onboarding, and again whenever a category stays thin or the person moves.

Sources tell you *where* to look. They're never a fixed calendar and never a whitelist. Every digest run still does open searches.

## Steps

1. **Read the profile.** City, home area, travel radius and every category in `taste-profile.md`, including its search seeds.
2. **General aggregators first.** Search for the city's alt-weekly or arts weekly and its events calendar, any filterable "what's on" aggregator, and local arts journalism. Prefer outlets with category and neighborhood filters.
3. **Per category**, for every section of the taste profile (thin sections included, since they're open territory):
   - Search for curators and organizations ("<city> experimental music nonprofit", "<city> repertory cinema", "<city> reading series", "<city> makerspace", "<city> farmers market seasonal produce guide").
   - Search the person's specific interests ("<city> doom metal shows", "<city> Japanese conversation meetup advanced", "<city> mushroom society").
   - Look for the DIY and community-run layer too: show wikis, collective calendars, newsletters, Instagram-only spaces, Meetup groups, neighborhood papers. These rarely rank well in search and are often the best fit.
   - Note recurring annual events (festivals, food weeks, art walks), but **don't record their dates**. Dates move year to year, so record how to find them ("search '<event> <year>' each spring").
   - Note venues worth knowing, grouped by type, with a few words on scale and feel when you can tell.
4. **Check each source is alive.** Open its events page. Skip anything with no events listed for the current year. Note sources that look useful but were hard to read (JavaScript-only calendars, Instagram) so the digest run knows to use a search instead.
5. **Keep it short and specific.** 3 to 8 sources per category is plenty. Each entry gets one or two lines on what it covers and why it fits this person.
6. **Show it to the person** grouped by category. Ask them to confirm, cut or add, especially places they already know and like. Their own venues and orgs go in first.
7. **Write `sources.md`** using `skill/templates/sources.template.md`.

## Format for each entry

```
- **Name** (url): what it covers, and why it fits. How to use it (e.g. "has a genre filter: /tag/doom"), if useful.
```

Venues can be a single "Venues to know" line per category. Recurring events get "how to find this year's dates".

## Hard-to-source categories

Some categories (seasonal nature, low-profile art and maker spaces, language meetups) don't get aggregated well. Say so in that section of `sources.md`, list the best partial sources you found, and note that things the person finds in person (added to `inbox.md`) are the most valuable input there.

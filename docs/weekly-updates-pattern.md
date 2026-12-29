# Weekly updates window: a reusable pattern for watch sites

This note describes the "Weekly updates" window on the PoliticianWatch SA draft site (CHG-PW-052), so
other watch sites can adopt the same pattern. The window turns weekly research briefs into public,
labelled and sourced pages: an index at `/updates/` (newest first) and one page per week.

## 1. Data format

One JSON file per weekly update in `data/updates/`, named `<week_end YYYY-MM-DD>-<id>.json`.
The shape is in `schemas/weekly-updates.schema.json`.

| Field | Required | Meaning |
|---|---|---|
| `schema_version` | yes | `1` |
| `id` | yes | Series slug, for example `coalitions`. It repeats across weeks. The page is `/updates/<week_end>-<id>/`. |
| `kind` | yes | Topic of the series, for example `coalitions`. |
| `title` | yes | Page title, for example "Weekly coalition check: 28 December 2026". |
| `week_start`, `week_end`, `checked_on` | yes | `YYYY-MM-DD`. `week_start` must not be after `week_end`. |
| `summary` | yes | Two or three neutral sentences shown on the index and the week page. |
| `items[]` | yes | The week's items (may be empty if nothing happened). |
| `items[].id` | yes | Unique within the week. |
| `items[].section` | yes | Heading the item is grouped under, for example "Metros", "Other notable councils", "Court rulings". |
| `items[].date` | yes | `YYYY-MM-DD`, the date of the event. |
| `items[].date_note` | no | For example "reported 22 Dec". |
| `items[].area` | yes | Council or area, at town level. |
| `items[].headline`, `items[].body` | yes | Neutral, factual text. |
| `items[].label` | yes | One of `Confirmed`, `Reported`, `Alleged`, `Disputed`, `Unknown`. |
| `items[].label_note` | no | Why the label was chosen, for example "headline and summary only; full article not read". |
| `items[].also_labelled[]` | no | `{aspect, label, note?}` for other aspects of the same item that carry their own label, so a mixed label is kept rather than merged. |
| `items[].sources[]` | yes | At least one `{outlet, date, url, note?}`. `url` is http(s) and is kept exactly as published. `note` records limits such as "headline only". |
| `open_questions[]` | no | `{area, text, sources?}`. |
| `checked_nothing_new[]` | no | `{area, text, sources?}`: what was checked and found unchanged. |

Labels keep the meaning used in the source brief. A label may be lower than the evidence supports; it is
never higher. Items that rest on a headline or a syndicated summary keep that limit in `label_note` and in
the source `note`.

Leave out internal-only notes when moving a brief into the data: status banners, method lines about how
pages were fetched, and references to working files.

## 2. Validation (fail closed)

`pwatch dq` runs `pwatch.updates.check_updates`, and `pwatch site build` refuses to build when it fails.
It fails on:

- a missing `data/updates/` directory, no files, a non-JSON file, a subdirectory or symlink, unreadable JSON, or duplicate JSON keys;
- a file name that is not `<YYYY-MM-DD>-<slug>.json`, or whose date or slug does not match `week_end` and `id`;
- a missing required field, an unknown field, or a wrong `schema_version`;
- a missing label, or a label outside the five allowed words (main label and `also_labelled`);
- a missing or malformed date (`week_start`, `week_end`, `checked_on`, item `date`, source `date`);
- an item with no sources, a source without an outlet, date or URL, or a URL that is not http(s);
- a source URL (on an item, an open question or a "checked, nothing new" entry) whose domain is not in the
  source registry (`data/sources.json`), is `not_allowed` or `link_only`, or is outside that entry's path or
  channel limits; also when the registry itself cannot be read;
- duplicate item ids in a week, or two files that would render the same page;
- private-detail patterns (e-mail addresses, phone numbers, 13-digit numbers, private or family wording,
  forbidden field names) and internal-only wording or machine paths.

`pwatch site check` repeats the data validation and also checks the built pages:

- every rendered item (`<li class="wu-claim">`) shows one of the five labels as a badge, has a date, and
  links at least one http(s) source whose link text is `<outlet>, <date>`;
- `/updates/` exists and links every week; every week page exists; every item in the data is rendered and
  every rendered item has data behind it; no stray updates page exists;
- the home page links to `/updates/`; `sitemap.xml` lists `/updates/`.

The `wu-` class prefix keeps weekly-update items apart from other claim types on the site that use
different label sets.

Source publication dates are recorded as the calendar date in SAST, using the source's publication timestamp
where one is available.

## 3. Rendering

- `/updates/`: every week, newest first, with its date range, item count, main-label counts and summary.
- `/updates/<week_end>-<id>/`: title, date range, summary, the label key, items grouped by `section` in
  data order, "Checked, nothing new found", "Open questions", and links to the newer and older week.
- Each item shows: label badge, date (with `date_note`), area, headline, body, label note, any
  `also_labelled` aspects with their badges, and source links. Source link text is always
  `<outlet>, <date>`, so a URL or headline that names someone is never repeated in our link text, while the
  link itself is kept (watch-site privacy rule 8).
- The index is linked from the home page and from the footer of every page.
- `sitemap.xml` lists the index and every week page (it lists every built HTML page). `llms.txt` links the
  index. `manifest.json` records `updates` with the week count, item count, latest week end and label counts.
- Draft controls stay in place: `robots.txt` is `Disallow: /`, every page has `noindex, nofollow`, and the
  visible DRAFT banner.

## 4. Privacy

The ten shared watch-site privacy rules apply. Public office holders (mayors, speakers, whips, councillors,
members of parliament and provincial legislatures, ministers, municipal managers in their role) may be named
for public acts. Private people are not named. Places stay at town level. No home addresses, ID numbers,
personal contacts, family members or health information. Allegations stay labelled `Alleged`. Source links
are kept even if the URL names someone; only our link text is the outlet and date.

## 5. Adding a week

1. Write `data/updates/<week_end>-<id>.json` from the weekly brief, carrying every item, label and source link.
2. Run `uv run pwatch dq`, `uv run pwatch site build --out _site` and `uv run pwatch site check _site`.
3. Record the change under the site's change process. Publishing still needs the owner's named GO on the exact head.

## 6. Adopting the pattern on another watch site

Copy `pwatch/updates.py` (format and validation; adapt its connection to `pwatch/sources.py` to your own source registry), `pwatch/site_updates.py` (rendering and page checks) and
`schemas/weekly-updates.schema.json`. Then connect them as PoliticianWatch does: load and validate in the
site build, add the pages to the page map, add the data check to the data-quality gate, add the page checks
to the site check, and link the index from the home page, footer, `llms.txt` and sitemap. Change the site
name, URLs and series names; keep the five labels, the fail-closed rules and the outlet-and-date link text.

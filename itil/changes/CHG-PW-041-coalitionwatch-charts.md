# CHG-PW-041 — CoalitionWatch charts (static SVGs from the committed data; not published)

| Field | Value |
|---|---|
| Requested by / date (SAST) | The owner, 10 December 2026: "charts work for me. In our unique style with our unique voice." The request covers this branch and one draft pull request only. |
| Type | Normal-low (one new stdlib-only module, one test file, one folder of generated SVGs and a short method note; no change to data, the dq gate, the site build or the CLI) |
| Environment | DEV. Draft pull request only. The charts are not on the public site; the CoalitionWatch map and public page stay on hold. No merge and no deploy without the owner's named GO on the exact head. |
| Branch | `dev/chg-pw-041-coalitionwatch-charts` from `origin/main` `9d4f550e38ef3e205aef058f925f375d7eab693d` |
| Pre-change commit (rollback SHA) | `9d4f550e38ef3e205aef058f925f375d7eab693d` |
| Numbering | `CHG-PW-041`. `040` is held for a possible coalition data sweep. 035 is open pull request #29; 036 to 039 are merged. |

## Why

The coalition and scorecard data answer questions in plain numbers (who won what share, who holds which office, what the law lets a council pay). Charts show each answer at a glance. This change draws five of them in our own neutral style so they are ready if the page is later approved.

## What changes

- `pwatch/charts.py` (new): draws five static SVGs from `data/coalitions/coalitions.json` and `data/coalitions/scorecard.json`, read through the existing loaders. Standard library only; no new dependency. Run with `python -m pwatch.charts OUTPUT_DIR`. Output is deterministic (no timestamps).
- `tests/test_charts.py` (new): reads the numbers back out of each SVG (every mark carries a `data-*` value) and compares them with the source JSON; checks headlines, alt text, source notes and links, the pay caveat, that nothing is wired into the site or CLI, and that a changed value changes the headline.
- `docs/charts/coalitionwatch/` (new): the five SVGs as a snapshot, `SNAPSHOT.json` (the as-of dates they were drawn from) and a short `README.md`.
- `itil/registers/change-log.md` and `STATUS.md`: one row each.

Not changed: `data/`, `schemas/`, `pwatch/dq.py`, `pwatch/cli.py`, `pwatch/site*.py`, the built site, `coalitions.json`, `scorecard.json`. Pull request #29 is untouched.

## The five charts

1. `da-vote-share`: "The DA won more than 30% of the votes in six of the eight metros". Bars of the DA's share of valid votes (IEC seat calculations), a dashed line at 30%.
2. `da-claim-check`: "The DA finished in the top three in all eight metros and holds the mayoralty in two". A Yes or No grid for each part of the claim checked in CHG-PW-039, per metro.
3. `seats-and-majority`: "Only one metro council has a party with a majority of the seats: Cape Town". Council seats by party with the majority tick on each bar.
4. `top-offices-by-party`: "Of the 24 established top council offices, the ANC holds 11 and the DA holds 6". Executive mayor, deputy mayor, speaker and chief whip by party. Parties only, no names. Alleged and Disputed offices have a dashed outline and the word; offices not established are shown empty.
5. `pay-upper-limits`: "The upper limit for the top council grade (Grade 6) is R1,716,041 a year for an executive mayor and R642,666 for an ordinary councillor". Gazette 55749, Notice 8194. The chart says "Upper limit, not actual pay" and that the figures apply only to a council graded 6 (the highest grade in the notice); no metro's grade is recorded.

Each chart has a plain-language headline that states the finding, a one-line source note with dated links (all links are source URLs already in the data), alt text (`<title>` and `<desc>`) and a footer with the as-of dates and "E&OE". Headlines and counts are computed from the data, so they follow it.

Style: our own. A paper-ledger look (warm paper, ink text, double rule, serif headline), a fixed party palette where every coloured mark also carries its party name or a word, and no use of any other publication's charts, colours or layout.

## Rules kept

- No new facts: every number is read or counted from the two data files. The pay figures are the Grade 6 limits already in `scorecard.json`.
- Public role only. The charts name offices and parties from the data; no person's name is drawn on any chart (chart 4 shows parties only); source link addresses may contain a public official's name in the URL itself, which is kept as the source published it; no private detail, address, ID, personal contact, family or health information.
- Labels are shown where they matter (Alleged and Disputed offices; Proven pay).
- The charts are a snapshot. `SNAPSHOT.json` records the as-of dates; a test requires the committed SVGs to equal a fresh drawing only while the data's as-of dates are unchanged, so a daily sweep never has to touch them. Regenerate with `python -m pwatch.charts docs/charts/coalitionwatch` when the page is approved.

## Risk

Low. New files only. The module is not imported by the site, the CLI or the gate; a test fails if it is.

## Test plan

`uv run pytest -q`, `uv run pwatch dq`, `uv run pwatch render --check`, `pwatch site build` and `site check` (the built site is unchanged and has no chart), review kit on the exact head.

## Rollback

Leave the pull request unmerged, or `git revert` the merge (back to base `9d4f550e38ef3e205aef058f925f375d7eab693d`). The change adds files only; reverting removes them with no data migration.

## Review round 2 fixes (one forward commit)

- Chart 4 headline counts established offices only: "Of the 24 established top council offices, the ANC holds 11 and the DA holds 6". The subtitle, the alt text and the count line say that five more are alleged or disputed (ANC 3, DA 1, EFF 1) and that three are not established. The earlier headline counted the alleged and disputed offices as held.
- Chart 1 subtitle states the basis: ward and PR ballots combined, votes for parties only (the basis recorded in `scorecard.json`).
- The no-names test scans the raw SVG text of all five charts for every office-holder name and name part in the data. The five source link addresses that carry a public official's name in the URL are allow-listed by exact href; anything else name-like fails.
- A test injects `&`, `<` and `>` into labels and fails if the text is not escaped.
- Chart 5 value labels read "up to R...".
- Long subtitles wrap onto a second line.
- The "Rules kept" line above no longer says the charts name public figures.

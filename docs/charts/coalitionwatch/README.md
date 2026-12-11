# CoalitionWatch charts (CHG-PW-041)

Five static SVG charts drawn from `data/coalitions/coalitions.json` and `data/coalitions/scorecard.json`. They add no facts. They are not on the public site, and the CoalitionWatch map and public page stay on hold.

| File | Headline (as drawn from the data) |
|---|---|
| `da-vote-share.svg` | The DA won more than 30% of the votes in six of the eight metros |
| `da-claim-check.svg` | The DA finished in the top three in all eight metros and holds the mayoralty in two |
| `seats-and-majority.svg` | Only one metro council has a party with a majority of the seats: Cape Town |
| `top-offices-by-party.svg` | Of the 24 established top council offices, the ANC holds 11 and the DA holds 6 |
| `pay-upper-limits.svg` | The upper limit for the top council grade (Grade 6) is R1,716,041 a year for an executive mayor and R642,666 for an ordinary councillor |

Each chart has a headline that states the finding, a one-line source note with dated links, alt text (the SVG `title` and `desc`) and a footer with the as-of dates. Pay figures are upper limits, not actual pay.

**Snapshot.** These files were drawn from the data as of the dates in `SNAPSHOT.json`. Regenerate them with `python -m pwatch.charts docs/charts/coalitionwatch` and update `SNAPSHOT.json` when the data moves. `tests/test_charts.py` reads every number back out of the SVG and checks it against the JSON.

E&OE. Corrections and privacy requests: privacy@grokforum.site.

# CHG-PW-043 — CoalitionWatch daily sweep to 15 December 2026

| Field | Value |
|---|---|
| Requested by / date (SAST) | Daily sweep, 15 December 2026. The request covers this branch and one draft pull request only. |
| Type | Standard-low (data refresh on an existing page; no code, schema, setting or source-registry change) |
| Environment | DEV. Draft pull request only. No merge or deploy without the owner's named GO on the exact head. |
| Branch | `dev/chg-pw-043-coalition-sweep-2026-12-15` from `origin/main` `67b73f496835` |
| Pre-change commit (rollback SHA) | `67b73f496835` |
| Numbering | `CHG-PW-043`: 042 is the daily sweep to 12 December 2026 (pull request #36, merged). |
| Builds on | CHG-PW-042 and the weekly data refresh of 14 December 2026, which only stamped `data/refresh.json`. |

## What changes

`data/coalitions/coalitions.json`, `as_of` 15 December 2026, Cape Town only:

- Chief whip: label `Disputed` becomes `Proven`. The City of Cape Town's mayoral committee membership list dated 11 December 2026 lists Ald Eddie Andrews as chief whip. The earlier list, dated 1 December 2026, recorded the post as vacant; that was the only conflict behind the Disputed label. The City's mayoral committee page also lists him, and IOL (Cape Argus) reported on 11 December 2026 that the council elected him on 10 December 2026. The new City list is added as a source and the dispute note is removed; the note records the resolution.
- New event `cpt-2026-12-11-chief-whip-city-list` (correction, Proven, not adverse). `last_changed` points to it.
- The 10 December event stays as recorded on that date (Alleged, one outlet).

Johannesburg, Tshwane, Ekurhuleni, eThekwini, Nelson Mandela Bay, Buffalo City and Mangaung: no change found.

No new adverse item, so no new right-of-reply draft.

## Sources

- City of Cape Town, Executive Mayor & Mayoral Committee Membership List dated 11 December 2026: https://www.capetown.gov.za/media/3vgd1lbt/membership-list-mayoral-committee.pdf (same URL as the 1 December list, now replaced; fetched with `pwatch fetch-source` on 15 December 2026, 09:36 SAST, and logged in `data/raw/manifest.jsonl`). The list also prints office telephone numbers and a staff email address; none of these are recorded.
- No automated SAFLII request; no ElectionSePush.

## Charts and scorecard

- The office chart counts established offices only. With the Cape Town chief whip now Proven, the drawn headline moves from 24 established offices (ANC 11, DA 6) to 25 (ANC 11, DA 7). `tests/test_charts.py` pins those counts, so its expected numbers are updated. The committed SVG snapshot in `docs/charts/coalitionwatch/` is not regenerated here; its snapshot test skips because the data date has moved.
- `pwatch dq` warns that the scorecard counts 1 event for Cape Town and 1 for Mangaung while coalitions.json now has 3 and 2. Warnings only; the scorecard is not changed here.

## Tests

- `tests/test_coalitions.py`: tests that pinned the 12 December data move to 15 December (gate run date, document date, future-date check now 16 December). The Cape Town chief whip test now expects `Proven` and no dispute note. New test `test_cape_town_chief_whip_is_proven_by_the_city_list_of_11_december` pins the City source dates, the new event and the exact `last_changed` summary.
- `tests/test_charts.py`: office counts and headlines updated as above.

## Test plan

`uv run pytest -q`, `uv run pwatch dq`, `uv run pwatch render --check`, site build and `site check`, review kit on the exact head.

## Rollback

Leave the pull request unmerged, or `git revert` the merge. Pre-change commit `67b73f496835`.

## Seen, not touched

- Mangaung: no exit by the Patriotic Alliance and no appointment to the vacant Public Safety and Transport post found. The mayoral committee stays Alleged.
- Buffalo City: News24 (14 December 2026) reports an allegation that the executive mayor bypassed council process in a director's appointment; News24 (12 December 2026) reports she dismissed calls for her removal. No resignation, removal or motion outcome found.
- eThekwini: IOL (14 December 2026) reports appointments to the mayor's office (political staff, not council offices); not recorded.
- Nelson Mandela Bay: the mayoral committee presented 100-day plans on 14 December 2026; no change to offices or team.
- The metro map (unit 3) is on hold.

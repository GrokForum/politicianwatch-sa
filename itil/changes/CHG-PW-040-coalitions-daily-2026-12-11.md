# CHG-PW-040 — CoalitionWatch daily sweep to 11 December 2026

| Field | Value |
|---|---|
| Requested by / date (SAST) | Daily sweep, 11 December 2026. The request covers this branch and one draft pull request only. |
| Type | Standard-low (data refresh on an existing page, plus one owner-approved source-registry entry; no code, schema or setting change) |
| Environment | DEV. Draft pull request only. No merge or deploy without the owner's named GO on the exact head. |
| Branch | `dev/chg-pw-040-coalitions-daily-2026-12-11` from `origin/main` `9d4f550e38ef3e205aef058f925f375d7eab693d` |
| Pre-change commit (rollback SHA) | `9d4f550e38ef3e205aef058f925f375d7eab693d` |
| Numbering | `CHG-PW-040`: 039 is the council scorecard, merged as pull request #33. |
| Builds on | CHG-PW-036 (daily sweep to 8 December 2026, merged as pull request #30) and CHG-PW-039 (council scorecard, merged as pull request #33). |

## What changes

`data/coalitions/coalitions.json`, `as_of` 11 December 2026, Mangaung only:

- Mayoral team: status `not_announced` becomes `partly_announced`, label `Not established` becomes `Alleged`, announced on 10 December 2026. On that day the executive mayor, Vumile Nikelo (ANC), announced nine members. OFM (10 December 2026) lists Finance: Nthako Matiase (EFF); Community Services: Alfred Qai (AIC); Corporate Services: Ntebaleng Pholoholo (ANC); Economic Development: Eugene Mmule (ActionSA); Agriculture and Rural Development: Deliwe Mosebo (EFF); Integrated Development Planning and Performance: Nombulelo Sitoe (ANC); Planning and Human Settlements: Pule Sefaki (ANC); Technical Services: Shine Banyane (ANC); Waste and Fleet Management: Pani Twala (ATM). Public Safety and Transport stays vacant until the Patriotic Alliance nominates a representative. As for Buffalo City, the members are given as text and the `members` list stays empty.
- New event `man-2026-12-10-mayco-announced` (Alleged, not adverse). `last_changed` points to it.
- The deputy mayor entry is unchanged. OFM describes the finance member, Nthako Matiase, as also the deputy mayor; the deputy mayor is recorded as Sam Matiase (Alleged, BusinessTech). Whether these are the same person is not established.
- The chief whip stays Not established; no election was found.

Johannesburg, Tshwane, Ekurhuleni, Cape Town, eThekwini, Nelson Mandela Bay and Buffalo City: no change found.

No new adverse item, so no new right-of-reply draft. The earlier adverse items keep their pending right of reply.

## Sources

- OFM, 10 December 2026: https://www.ofm.co.za/article/centralsa/344315/mangaung-mayor-names-members-of-mayoral-committee
- OFM (`ofm.co.za`) was not in the source registry when this change was first drafted. The owner approved registering it on 11 December 2026; see the owner decision below.
- Not cited: Netwerk24, 10 December 2026 ("Burgemeester in Mangaung stel sy komitee bekend"), because the article is behind a subscription wall and its public summary does not name members; a media statement dated 10 December 2026 on a Facebook page, because social-media posts are not an allowed source; BloemNews Express, because novanews.co.za is allowed only under /peexpress/.
- No automated SAFLII request; no ElectionSePush.

## Council scorecard

The new Mangaung event makes `pwatch dq` print one scorecard warning: `scorecard.MAN.delivery.council_activity.events_logged: 1 (scorecard, as of 2026-12-08) but coalitions.json has 2 since the election`. It is a warning only; `dq` still passes. The scorecard is not changed here.

## Tests

Tests that pinned the 8 December data are moved to 11 December:

- `tests/test_coalitions.py`: the gate run date; the document date in two tests; the Mangaung team label (now Alleged, partly announced); the future-date check for national events (now 12 December). The shipped-data test expects no coalition warnings.
- `tests/test_scorecard.py`: the drift-warning test runs `dq` with the coalitions document date as the run date, so it does not depend on a fixed date.
- `tests/test_site_coalitions.py`: no metro is "not yet announced" any more, so the page check looks for "Mayoral committee: partly announced".

## Test plan

`uv run pytest -q`, `uv run pwatch dq`, `uv run pwatch render --check`, site build and `site check`, review kit on the exact head.

## Rollback

Leave the pull request unmerged, or `git revert` the merge. Pre-change commit `9d4f550e38ef3e205aef058f925f375d7eab693d`.

## Seen, not touched

- Ekurhuleni: the executive mayor posted that the final council meeting of 2026 was on 10 December; no outcome report and no filling of Human Settlements or Solid Waste found.
- Tshwane: three open portfolios; no supplementary announcement found.
- Johannesburg: no council approval of the separate water and sanitation portfolio found. The free-water proposal (Sowetan, 11 December) is a policy item, not a change to offices, arrangement, seats or team.
- eThekwini: no City source on the executive committee found.
- Buffalo City: calls for the mayor to step down and the march dispute; no resignation, removal or motion outcome found.
- The metro map (unit 3) is on hold.

## Review fixes (second review round, 11 December 2026)

- The earlier Mangaung team source, the Polity item of 4 December 2026 (Democratic Alliance statement), is linked again beside OFM.
- The Mangaung team note is rewritten as neutral public text. It no longer describes the source registry, subscription walls, search extracts or sources that are not cited.
- The Mangaung `last_changed` summary now reads "Mayoral committee partly announced", matching the team status `partly_announced`.
- `tests/test_site_coalitions.py` checks "Mayoral committee: partly announced" inside the Mangaung section only.
- New test `test_mangaung_committee_names_nine_members_and_keeps_its_earlier_source` checks the nine portfolios, names and parties, the vacant Public Safety and Transport post, and that both the OFM and Polity links are kept.
- The handling of OFM as an unregistered domain was left unchanged at that point, pending the owner's decision.

## Owner decision on OFM (11 December 2026)

- On 11 December 2026 the owner approved registering OFM: "Yes, register ofm.co.za as a source".
- `data/sources.json`: `ofm.co.za` is added as a tier-2 regional broadcaster ("OFM news", verified 2026-12-11), beside the other regional FM news stations.
- `docs/allowed-sources.md`: the status line records the 11 December 2026 approval, and a tier-2 row for OFM news is added.
- `tests/test_coalitions.py`: the expected OFM unregistered-domain warnings are removed, and the shipped-data test asserts `coalition_warnings(doc) == []`.
- The Mangaung mayoral committee label stays `Alleged`.

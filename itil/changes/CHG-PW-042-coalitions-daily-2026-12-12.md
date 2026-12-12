# CHG-PW-042 — CoalitionWatch daily sweep to 12 December 2026

| Field | Value |
|---|---|
| Requested by / date (SAST) | Daily sweep, 12 December 2026. The request covers this branch and one draft pull request only. |
| Type | Standard-low (data refresh on an existing page; no code, schema, setting or source-registry change) |
| Environment | DEV. Draft pull request only. No merge or deploy without the owner's named GO on the exact head. |
| Branch | `dev/chg-pw-042-coalitions-daily-2026-12-12` from `origin/main` `423a86318ee2` |
| Pre-change commit (rollback SHA) | `423a86318ee2` |
| Numbering | `CHG-PW-042`: 040 is the daily sweep to 11 December 2026 (pull request #35) and 041 is the CoalitionWatch charts (pull request #34), both merged. |
| Builds on | CHG-PW-040 (daily sweep to 11 December 2026, merged as pull request #35). |

## What changes

`data/coalitions/coalitions.json`, `as_of` 12 December 2026, Cape Town only:

- Chief whip: `elected_on` changes from null to 10 December 2026. IOL (Cape Argus), 11 December 2026, reports that Eddie Andrews, the former deputy mayor, was elected chief whip "yesterday" (10 December 2026) at the second meeting of the council, defeating ANC councillor Banoyolo Yawa and Cape Independence Party councillor Jack Miller. The IOL report is added as a source, and the note records that IOL describes him as a DA councillor.
- The chief whip label stays `Disputed`. The City's membership list dated 1 December 2026 records the chief whip as vacant, and no later City membership list was found. The City's mayoral committee page still lists Eddie Andrews as chief whip. The dispute note records the new report.
- New event `cpt-2026-12-10-chief-whip-elected` (office election, Alleged because one outlet reports it, not adverse). `last_changed` points to it.

Johannesburg, Tshwane, Ekurhuleni, eThekwini, Nelson Mandela Bay, Buffalo City and Mangaung: no change found.

No new adverse item, so no new right-of-reply draft. The earlier adverse items keep their pending right of reply.

## Sources

- IOL (Cape Argus), 11 December 2026: https://iol.co.za/capeargus/news/2026-12-11-eddie-andrews-elected-cape-town-council-chief-whip/ (fetched with `pwatch fetch-source` on 12 December 2026, 09:30 SAST; logged in `data/raw/manifest.jsonl`).
- A second IOL (Cape Argus) article of 11 December 2026, "Eddie Andrews takes over as Cape Town council chief whip", is from the same publisher and is not counted as independent.
- Not cited: a post on a party social-media account, because social-media posts are not an allowed source.
- No automated SAFLII request; no ElectionSePush.

## Council scorecard

The new Cape Town event makes `pwatch dq` print a second scorecard warning: `scorecard.CPT.delivery.council_activity.events_logged: 1 (scorecard, as of 2026-12-08) but coalitions.json has 2 since the election`. The Mangaung warning from CHG-PW-040 remains. Both are warnings only; `dq` still passes. The scorecard is not changed here.

## Tests

Tests that pinned the 11 December data are moved to 12 December in `tests/test_coalitions.py`: the gate run date, the document date in two tests, and the future-date check for national events (now 13 December).

New test `test_cape_town_chief_whip_election_is_recorded_and_stays_disputed` checks the chief whip's name, party, election date and Disputed label, the dispute note, the IOL link on the office and on the new event, and that `last_changed` points to the new event.

## Test plan

`uv run pytest -q`, `uv run pwatch dq`, `uv run pwatch render --check`, site build and `site check`, review kit on the exact head.

## Rollback

Leave the pull request unmerged, or `git revert` the merge. Pre-change commit `423a86318ee2`.

## Seen, not touched

- Mangaung: News24 (11 December 2026) reports that the Patriotic Alliance warned the ANC in the Free State that it may leave the governing coalition in Mangaung if an agreement to provide two MMC positions is not honoured. This is a warning, not a withdrawal, and no change to the committee, the vacant Public Safety and Transport post or the offices was found. The article is behind a subscription wall; only its public summary was read.
- eThekwini: Berea Mail (10 December 2026) lists newly elected Section 80 committee chairpersons. These are oversight committees, not the mayor, speaker, chief whip or executive committee, so they are not recorded.
- Tshwane: an IOL headline of 5 December 2026 about the EFF leaving the coalition reappeared in news listings on 12 December. The EFF exit of 4 December is already recorded.
- Johannesburg: an IOL item about the final three MMC posts is dated 1 December 2026 and is already recorded. The council approved a pay increase on 11 December; that is not a change to offices, arrangement, seats or team.
- Ekurhuleni: no filling of the open mayoral committee posts found.
- Nelson Mandela Bay and Buffalo City: no change to offices, arrangement or team found.
- The metro map (unit 3) is on hold.

## Review fixes (second review round, 12 December 2026)

- The Cape Town `last_changed` summary is reworded so that it is attributed: "IOL (Cape Argus) reported that council elected Eddie Andrews chief whip on 10 December 2026 at its second meeting; the chief whip remains Disputed."
- `test_cape_town_chief_whip_election_is_recorded_and_stays_disputed` compared the `last_changed` summary with itself. It now pins the exact summary text and checks that it contains "Disputed" and "reported".
- The scorecard counts and the charts snapshot are not changed here.

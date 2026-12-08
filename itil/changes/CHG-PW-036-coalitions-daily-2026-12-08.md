# CHG-PW-036 — CoalitionWatch daily sweep to 8 December 2026

| Field | Value |
|---|---|
| Requested by / date (SAST) | Daily sweep, 8 December 2026. The request covers this branch and one draft pull request only. |
| Type | Standard-low (data refresh on an existing page; no code, schema, setting or source-registry change) |
| Environment | DEV. Draft pull request only. No merge or deploy without the owner's named GO on the exact head. |
| Branch | `dev/chg-pw-036-coalitions-daily-2026-12-08` from `origin/main` `e972d50eb6ddefba19155331a5f346565857ab57` |
| Pre-change commit (rollback SHA) | `e972d50eb6ddefba19155331a5f346565857ab57` |
| Numbering | `CHG-PW-036`: 035 is used by open pull request #29. |
| Builds on | CHG-PW-034 (daily sweep to 7 December 2026, merged as pull request #28). |

## What changes

`data/coalitions/coalitions.json`, `as_of` 8 December 2026, Ekurhuleni only:

- Dineo Matsi (EFF) is entered as the MMC for Roads and Transport (Established: EWN and Germiston City News, both 7 December, report that the EFF reversed its 6 December withdrawal and that she remains in the post; EWN reports the executive mayor confirmed; Germiston City News reports the city spokesperson confirmed).
- Team summary and dispute note: the announcement-day count dispute stays (Disputed). After the reversal, EWN (8 December) and Germiston City News (7 December) both report two posts still unoccupied.
- New event `eku-2026-12-07-eff-reversal` (Established, not adverse). `last_changed` points to it.
- Coalition note updated: consultations among the partners continue (EWN, 8 December).

Johannesburg, Tshwane, Cape Town, eThekwini, Nelson Mandela Bay, Buffalo City and Mangaung: no change found.

No new adverse item, so no new right-of-reply draft. The earlier adverse items keep their pending right of reply.

## Sources

Allowed sources only. EWN is tier 2. Germiston City News is a Caxton local title on citizen.co.za (tier 2). No registry change. No automated SAFLII request; no ElectionSePush.

## Test plan

`uv run pytest -q`, `uv run pwatch dq`, `uv run pwatch render --check`, site build and `site check`, review kit on the exact head.

Two tests that pin the weekly refresh stamp (`test_default_refresh_is_the_recorded_data_time_not_the_build_clock`, `test_manifest_and_jekyll_config`) already fail on `origin/main` after the 7 December weekly data refresh. They are not changed here.

## Rollback

Leave the pull request unmerged, or `git revert` the merge. Pre-change commit `e972d50eb6ddefba19155331a5f346565857ab57`.

## Seen, not touched

- Ekurhuleni: no outcome of the 7 December partners' meeting found; EWN (8 December) says the EFF reports consultations continue.
- Tshwane: three open posts, no supplementary statement found.
- Mangaung: committee and chief whip still Not established.
- Johannesburg: water and sanitation portfolio council approval not found; the 7 December 100-day action plan is a service-delivery programme, not a change to offices, arrangement, seats or team, so it is not recorded.
- eThekwini: no City source on the executive committee found.
- Electoral Court cases ZAEC 25 and 26: by-hand gaps only.
- The metro map (unit 3) is on hold.

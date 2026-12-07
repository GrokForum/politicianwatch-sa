# CHG-PW-034 — CoalitionWatch daily sweep to 7 December 2026, and a backslash fix for the source path gate

| Field | Value |
|---|---|
| Requested by / date (SAST) | Owner-confirmed daily sweep, 7 December 2026. The request covers this branch and one draft pull request only. |
| Type | Standard-low (data refresh on an existing page; a small fix to an existing check; no new page, workflow, setting or source-registry change) |
| Environment | DEV. Draft pull request only. No merge or deploy without the owner's named GO on the exact head. |
| Branch | `dev/chg-pw-034-coalitions-daily-2026-12-07` from `origin/main` `a835b258d95baf9788fbcc9198093e12a66ecfda` |
| Pre-change commit (rollback SHA) | `a835b258d95baf9788fbcc9198093e12a66ecfda` |
| Numbering | `CHG-PW-034` is the next free id after 033, which is now on `origin/main`. |
| Builds on | CHG-PW-033 (CoalitionWatch catch-up) and the PE Express path limit of CHG-PW-033. |

## Why

1. **Backlog fix.** The `novanews.co.za` entry is limited to the path `/peexpress/`. A path written with a backslash, such as `/peexpress/..\bloemnewsexpress/x`, its `%5C` and double-encoded `%255C` forms, or a backslash in the host part, still passed the gate as PE Express. The gate must treat a backslash like a slash.
2. **Daily sweep.** `data/coalitions/coalitions.json` was dated 6 December 2026. Since then Ekurhuleni named its mayoral committee and the EFF withdrew its nominee (6 and 7 December), and ActionSA gave an account of why it sits in opposition in eThekwini (28 November to 1 December).

## What changes

1. **Commit 1, gate fix.** `pwatch/sources.py`: a backslash counts as a slash in the host, the path and the YouTube video-id parse, including `%5C` after repeated decoding. `tests/test_sources.py`: raw, `%5c`, `%5C`, `%255c`, host-embedded and mixed variants fail; `/peexpress\some-article/` and `/peexpress%5Csome-article/` stay allowed as PE Express. `docs/allowed-sources.md`: one sentence.
2. **Commit 2, data and documents.** `data/coalitions/coalitions.json`, `as_of` 7 December 2026:
   - Ekurhuleni: mayoral committee of seven (four ANC, three ActionSA; each member Established on Sowetan and eNCA; the team label is Disputed because outlets count eight or seven named); the EFF and MK Party statements as one Alleged adverse event with right of reply pending; deputy mayor and coalition notes; `last_changed`.
   - eThekwini: ActionSA's account of its opposition seats (Alleged, adverse, right of reply pending); coalition summary updated; `last_changed`.
   - Tshwane: note on the Rekord's different naming of the three open portfolios and its one-outlet reason for them; 7 December re-check.
   - Mangaung: re-check notes on the committee and chief whip (still Not established); the SABC News video description added as a source on the coalition partners (stays Alleged).
   - Johannesburg, Cape Town, Nelson Mandela Bay and Buffalo City: no change found. The Cape Town committee page was re-fetched and its text is unchanged from 6 December.
   - Two unsent right-of-reply drafts in `drafts/right-of-reply/CHG-PW-034/`. Both open with the NOT SENT marker.
   - `docs/coalitionwatch.md`, `STATUS.md`, `itil/registers/change-log.md` and this file.

## Sources and labels

Allowed sources only (Sowetan, eNCA, TimesLIVE, EWN, The Citizen and Rekord, IOL, Sunday Times, SABC News). Not used because they are not allowed: ElectionSePush, The National, Fullview, magzter copies, Nova News titles other than PE Express, and social-media posts. BusinessTech blocks automated requests (HTTP 403 challenge); it was not bypassed, and only the earlier 3 December fetch is cited. No automated request was made to SAFLII. Labels follow the five-label rule; drama items are Alleged or Disputed. Officials are named by public office; no private person is named.

## Test plan

`uv run pytest -q`, `uv run pwatch dq`, `uv run pwatch render --check`, `uv run pwatch site build` and `site check`, and the review kit run clean on the exact head.

## Rollback

`git revert` the merge, or leave the pull request unmerged. The pre-change commit is `a835b258d95baf9788fbcc9198093e12a66ecfda`. The drafts are unsent; nothing external changes.

## Seen, not touched

- Ekurhuleni: outcome of the 7 December partners' meeting is Unknown.
- Tshwane: the three open posts are still unassigned in the sources found.
- Mangaung: committee and chief whip still Not established; the only reports found are outside the allowed list.
- Johannesburg: council approval of the water and sanitation arrangement and the 100-day plan are not recorded.
- eThekwini: the full executive committee is not checked against a City source.
- Other councils outside the eight metros (for example Emfuleni, Lesedi, Polokwane, Mbhashe).
- A Tshwane finance-officer resignation: not coalition-related.
- Electoral Court cases ZAEC 25 and 26: by-hand gaps only; no automated SAFLII request.
- The metro map (unit 3) is on hold. The national watchlist RFC branch is not touched.
- BusinessTech, The National and Fullview cannot be cited.

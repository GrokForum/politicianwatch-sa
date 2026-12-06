# CHG-PW-033 — CoalitionWatch catch-up to 6 December 2026 (data, `last_changed`, national events)

| Field | Value |
|---|---|
| Requested by / date (SAST) | Owner GO, 6 December 2026: "Start CoalitionWatch now", relayed by the orchestrator as Unit 1, a catch-up of the eight metros from 3 December to 6 December 2026. The GO covers this branch and one draft pull request only. |
| Type | Standard-low (data refresh on an existing page; two small optional-to-required data fields; no new page, workflow, setting or source-registry change) |
| Environment | DEV. Draft pull request only. No merge or deploy without the owner's named GO on the exact head. A later merge GO is in effect a publish GO because the scheduled publish is on. |
| Branch | `dev/chg-pw-033-coalitions-catchup` from `origin/main` `d1d66e16dcfd67bca8279c80e0e540a264a251a7` |
| Pre-change commit (rollback SHA) | `d1d66e16dcfd67bca8279c80e0e540a264a251a7` |
| Numbering | `CHG-PW-033` is the next free id: 025 to 026 and 028 to 032 are on `origin/main` or open branches, and 027 is used on a local FundingWatch branch. |
| Builds on | CHG-PW-025 (CoalitionWatch). Nothing there is redesigned. |

## Why

`data/coalitions/coalitions.json` was dated 3 December 2026. Since then Tshwane announced its mayoral committee and the EFF left its coalition (4 December), Johannesburg partners aired complaints about the committee (4 December), Ekurhuleni set a date for its committee (4 December, announced for 6 December), and several committees that were missing or partly recorded (Cape Town, Nelson Mandela Bay, Buffalo City) can now be recorded. The page also had no per-metro "last changed" date and no place for the ANC's national decision on how its councils choose coalition partners.

## What changes

1. **Data.** `data/coalitions/coalitions.json`, `as_of` 6 December 2026:
   - Tshwane: nine-member mayoral committee (partly announced), EFF exit, ANC reaction, Freedom Front Plus declining to join, and an updated governing arrangement (still Disputed).
   - Johannesburg: one new Alleged event (Mail & Guardian, 4 December).
   - Ekurhuleni: mayor's vote (141 to 80), the 6 December committee date, committee still Not established.
   - Cape Town: committee (Established) and chief whip (Alleged).
   - eThekwini: first executive committee meeting, 3 December.
   - Nelson Mandela Bay: committee completed on 1 December (Alleged; names not recorded because the outlets that list them are not on the allowed-source list).
   - Buffalo City: committee announced on 24 November (Alleged, one outlet).
   - Mangaung: speaker's name corrected to the full name; committee still Not established.
   - Every metro has `last_changed` (date, the event that records it, a one-line summary).
   - One national event: the ANC NEC meeting of 23 November and what followed, labelled Disputed.
2. **Schema and gate.** `schemas/coalitions.schema.json` and `pwatch/coalitions.py`: `last_changed` is required per metro and must name one of the metro's own events with the same date and not be older than a recorded office or team date. `national_events` is an optional top-level list that follows the same event rules. The per-metro event loop became one shared helper; behaviour for metro events is unchanged.
3. **Site.** `pwatch/site_coalitions.py` shows "Last changed" in the table and in each metro section, and a "National decisions that affect the metros" section. Coverage checks include the national event.
4. **Right of reply.** Two new adverse items (Johannesburg 4 December, Tshwane 4 December) are `pending`, each with an unsent draft in `drafts/right-of-reply/CHG-PW-033/`. The owner sends personally.
5. **Provenance.** Each cited page that could be fetched was fetched with `pwatch fetch-source`; the 20 manifest rows are committed. One cited page (the Executive Mayor's Tshwane statement as carried by Politicsweb) returned HTTP 403 to the fetcher; it was read through the search tool's extract and keeps that read time in `retrieved_at`.
6. **Tests and records.** New and updated tests for `last_changed`, national events, the Tshwane committee and the rendered page; `docs/coalitionwatch.md`, the change-log row and a STATUS entry.

## What stays

No change to the workflows, robots, the profile data, the publish gate or the method page. The source registry (`data/sources.json`) was unchanged in the first commits of this change; the five outlets the owner approved on 6 December 2026 were added in a later follow-up on this branch (see below). No automated request to saflii.org or esp.info. Mayors, speakers and councillors are named; no private person is. E&OE notice, methodology link and privacy@grokforum.site are unchanged. The `changes/` history is append-only: only this new file is added.

## Open gaps and owner decisions

- Cape Town committee parties are not stated on the City's committee page, announcement or 1 December membership list, so those members are not structured. Nelson Mandela Bay members announced on 1 December are named in the summary only, because no allowed source stated their parties by name. Mangaung and Ekurhuleni committees remain Not established. Buffalo City members remain text-only (one allowed outlet). YouTube URLs are allowed only for the official SABC News channel (handle, channel id, or a verified video id in the registry).
- Ekurhuleni's committee announcement was due at 11:00 on 6 December; no names were found when this was recorded.
- Cape Town's committee members are listed as text because the sources do not state their parties; the chief whip's party (DA) is an inference from the council majority and is disclosed in the note.
- The ANC national row: no official announcement of a devolved decision was found; accounts conflict (see the row's `dispute_note`).
- The IEC seat-calculation addresses were not re-checked in this change; seat counts are unchanged from 29 November.

## Rollback

Git: leave the pull request unmerged, or revert the merge commit, or check out `d1d66e16dcfd67bca8279c80e0e540a264a251a7`. Nothing live changes until a merge and the next publish.

## Success

`uv run pytest -q`, `pwatch dq` (no failures, no warnings), `pwatch render --check`, site build and site check all pass; the review kit is CLEAN.


## Review follow-up

After the draft pull request, the recorded wording of four items was brought into line with the cited articles (data and the matching unsent right-of-reply drafts only; no new outlets added to the source registry). `jacarandafm.com` was already on the allowed-source list and was already cited on the Tshwane EFF-exit event.

1. Johannesburg partner-complaints note: dropped the claim that ActionSA's reply was not found, and recorded the reply as quoted by the Mail & Guardian (ActionSA spokesperson Matthew George).
2. Tshwane EFF-exit summary, dispute note and right-of-reply draft: added the executive mayor's response as reported by Jacaranda FM on 5 December (she defended her decision to work closely with the deputy mayor; the same report said it remained unclear whether the deputy mayor would retain the post).
3. Tshwane deputy-mayor office note: replaced the paraphrases "cannot stay" and "full confidence" with the wording as published by The Citizen and Business Day, quoted and attributed. Business Day, already used on the EFF-exit event, was added as a source on that office row.
4. National NEC-latitude dispute note: The Witness article ran on 24 November; the spokesperson's statement, as reported there, was on 23 November.

Rollback is unchanged.


## Review follow-up (sources)

The owner approved, on 6 December 2026, adding five outlets to the source registry: the City of Cape Town (`capetown.gov.za`, tier 1), Algoa FM (`algoafm.co.za`, tier 2), PE Express (the path `novanews.co.za/peexpress/` and the redirect `peexpress.co.za`, tier 2; not the wider Nova News site), the official SABC News YouTube channel (`youtube.com` and `youtu.be`, tier 2, official SABC News channel only) and Polity (`polity.org.za`, tier 2). They are recorded in `data/sources.json` and `docs/allowed-sources.md`. A later follow-up on this branch narrowed and enforced those limits (see below).

Using those outlets, this follow-up:

- Cites the City of Cape Town's committee page, 27 November announcement and 1 December membership list for the Cape Town committee names, and raises that team (and the announcement event) to Proven. Parties are not stated on those pages, so members are not entered as structured records. Councillor-hub profiles that state a party also carry contact details and were not cited. The chief whip is now Disputed: the announcement and committee page list Eddie Andrews; the 1 December list records the post as vacant.
- Cites Algoa FM, PE Express and (already allowed) Daily Maverick and The Herald for the Nelson Mandela Bay committee. Five coalition-partner members have sourced parties and are structured as Established. The five members announced on 1 December are named in the summary only, because no allowed source stated their parties by name. The team and completion event are Established.
- Re-checked Mangaung: Polity carried a 4 December DA statement that the committee names had still not been published. No committee names were found. The team stays Not established. SABC News videos found from 27–28 November cover the election of the mayor, not a committee, and were not used as a committee source.
- Re-checked Ekurhuleni on the afternoon of 6 December 2026 (Africa/Johannesburg): EWN and eNCA, re-fetched then, still described the 11:00 announcement as expected and did not list names. The team stays Not established.

Right-of-reply drafts were not sent. Rollback is unchanged.

## Review follow-up (source scope)

Two limits in the 6 December registry addition were recorded in notes but were not enforced, and one note on the Mangaung speaker was then stale.

1. The owner approved PE Express only, not the wider Nova News site. The `novanews.co.za` entry is now limited to the path `/peexpress/`. The data-quality gate and `tier_of` fail other paths on that domain (for example `/bloemnewsexpress/`). Wording that said other Nova News local titles were covered, or that the owner had approved the wider domain, was removed from `data/sources.json` and `docs/allowed-sources.md`. `peexpress.co.za` remains listed as the PE Express redirect, without a path limit.

2. A typical YouTube watch or short URL does not carry the channel, so a domain-only rule would have allowed any channel, and a channel rule cannot be applied to those URLs without fetching YouTube at data-quality time (which this gate does not do). The official SABC News channel is `@sabcdigitalnews` (channel id `UC8yH-uI81UUtEMDsowQyx1g`; the handle `@SABCNews` does not resolve). The gate therefore allows that handle, that channel id, and a small allow-list of video ids recorded in `data/sources.json` after a fetch confirmed the official channel. Other youtube.com and youtu.be URLs fail. Video `RBB4Q9XOcA4` was confirmed on 6 December 2026 via YouTube oEmbed (author_name SABC News, author_url `https://www.youtube.com/@sabcdigitalnews`) and a reader fetch of the watch page (canonical channel `UC8yH-uI81UUtEMDsowQyx1g`). `pwatch fetch-source` received HTTP 429 from YouTube, so there is no fetcher manifest row; `retrieved_at` is the reader-fetch time (6 December 2026, 13:33 SAST, Africa/Johannesburg).

3. The Mangaung speaker row (`MAN`, office speaker) had said the SABC News video was not allowed because YouTube was not on the allowed-source list. That note is now stale. The official-channel video at `https://www.youtube.com/watch?v=RBB4Q9XOcA4` is cited. Its title supports the election of ANC councillor Paseka Choue as speaker on 27 November 2026. BusinessTech spelled the surname Choeu. The election itself is not in dispute; the spelling of the surname is, so the label is Disputed and the conflict is in `dispute_note`.

Right-of-reply drafts were not sent. Rollback is unchanged.

## Review follow-up (name forms and path segments)

The Mangaung speaker election itself is not disputed: two independent tier-2 sources record that an ANC councillor was elected speaker on 27 November 2026. The name forms differ. SABC News (official YouTube channel) writes Paseka Choue; the BusinessTech article (the 3 December 2026 fetch already in the source manifest) writes Maseka Choeu, so the first name differs as well as the surname. The row is now Established, with no `dispute_note`. A name-form note, in the same style as the Cape Town committee note, records both forms and follows the SABC News form.

The PE Express path gate now rejects a URL whose decoded path contains `.` or `..` segments, including percent-encoded forms (`%2e%2e`, mixed case, and encoded slashes). A path such as `/peexpress/../bloemnewsexpress/x` therefore fails, as does the encoded variant. A normal `/peexpress/...` URL still passes.

Right-of-reply drafts were not sent. Rollback is unchanged.

## Sign-off

Merge and deploy each need a named owner GO on a reviewed head.

# CHG-PW-054 — Remove an internal name from public output

| Field | Value |
|---|---|
| Requested by / date (SAST) | Urgent fix request through the orchestrator, 29 December 2026 |
| Type | Normal-high (privacy-related output fix and new release gate) |
| Environment | DEV. Draft pull request only. No merge, publish or deploy without the owner's named GO on the exact head. |
| CIs affected | Profile data, data-quality gate, site build and site check |
| Linked records | None |
| Branch | dev/chg-pw-054-agent-name-leak from origin/main a3671016abb6fc5ba81850a3abc92cfefffd33b3 |
| Pre-change commit (rollback SHA) | a3671016abb6fc5ba81850a3abc92cfefffd33b3 |
| Numbering | CHG-PW-054: next free number. 052 is on main; 053 is used by open pull requests #46 and #47. |

## Request

Remove an internal name displayed on one City of Johannesburg 2026 councillor profile, check the repository and built site for other internal names, and block them from public output.

## Reasons

The internal attribution added no public information. Existing gates did not detect internal names.

## What changes

- data/profiles/joburg-2026/devon-steenkamp.json: the attribution now refers to an internal reviewer.
- data/profiles/joburg-2026/_hold/mthembeni-selby-mbatha.json and its held markdown: the same attribution is now neutral.
- The active profile's markdown is regenerated with pwatch render.
- config/internal-names-hashes.json: SHA-256 hashes only, with no literal internal names.
- pwatch/internal_names.py: new gate, connected to pwatch dq, pwatch site build and pwatch site check.
- tests/test_internal_names.py: synthetic-name tests for matching, fail-closed behaviour and each connection.
- itil/registers/change-log.md: new row for this change.

The gate matches case-insensitive whole words and multi-word names. Hyphens and underscores separate words. It decodes HTML entities, percent-encoding and common escape sequences, and checks file and directory names. Findings give the location without repeating the matched name. A missing, empty or invalid hash list, an unreadable file, or a symbolic link fails the gate.

Names that are also public product names or common personal names follow the existing review rule: they are blocked when used in a reviewer or author role on the same line. This preserves the site's public name and the gazetted names of public office holders.

pwatch dq scans data/, including held profiles and rendered markdown, plus any explicitly supplied input files. Local fetched source artefacts excluded by .gitignore under data/raw/ are skipped; tracked provenance files are scanned. The site build and check scan all files in the output directory.

To update the list, use the external list of internal names from the review process. Normalise each name (NFKC, casefold, split on characters other than letters and digits, join words with one space), hash each normalised name with SHA-256, and store the hashes under the number of words in the agents or context group. Sort the hashes so their order does not follow the original list.

## What stays

Facts, labels, dates and source links stay unchanged. Indexing stays off and the DRAFT banner stays. Historical ITIL and process records that are not published to the site are left as recorded. No workflow, dependency or publication setting changes.

## Risks

- A common word on the internal list could block legitimate text; the gate fails closed and a reviewer can assess it.
- Hashes of short names can be recovered by guessing dictionary words. The list is a disclosure safeguard, not a secret store, and it is not copied to the site.
- Unsupported binary output fails the gate rather than being ignored.

## Testing (evidence, not claims)

Run uv sync --frozen, uv run pytest -q, uv run pwatch dq, uv run pwatch render --check, uv run pwatch site build and uv run pwatch site check, followed by the review kit. Results are recorded in the pull request.

## Implementation plan

Open a draft pull request, obtain two plain PASS reviews on the same exact head, then the owner's GO on that head. Merge and publish only under that approval.

## How to revert

Leave the pull request unmerged, or revert its commits with a new forward commit. Reverting restores the previous data and removes the gate, so a revert would also restore the internal name in public output.

## Approval

| Role | Name | Commit approved | Date | Result |
|---|---|---|---|---|
| Author | Author bot | | | |
| Reviewer | First reviewer | | | Pending |
| Reviewer | Second reviewer | | | Pending |
| Change authority | Owner | | | Pending |

## Post-implementation review

Pending.

## Seen, not touched

Internal names remain in unpublished process documents, ITIL records, code comments and test docstrings. One match in tests is the ordinary English use of a word that is also an internal name.

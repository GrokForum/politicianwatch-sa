# CHG-PW-053: Shared watch-site footer style continuity

- **Environment**: DEV (branch `style/footer-licence-lines`, draft pull request; merge gated)
- **Rollback SHA**: `a3671016abb6fc5ba81850a3abc92cfefffd33b3`

## Goal
Align the PoliticianWatch SA footer with the shared Watch network style spec (reference pattern: LawWatch SA): render the existing `LICENCE_LINE` (`Software: AGPL-3.0. Data and text: CC BY-SA 4.0.`) in `<footer>` and order the footer lines as Watch network link, licence line, then E&OE retraction notice.

## Exact files changed
- `pwatch/site.py`: render `<p>{LICENCE_LINE}</p>` between `WATCH_BACKLINK` and `EOE_NOTICE` in `render_page()`.
- `tests/test_site.py`: assert licence line presence and footer line order.
- `itil/changes/CHG-PW-053-footer-style-continuity.md`, `STATUS.md`: change record.

## What stays
- All profiles, coalitions, weekly updates, `noindex, nofollow`, DRAFT banner, `robots.txt` (`Disallow: /`), and privacy contact remain unchanged.

## Rollback
Git revert of the merge commit on `main` restores `a3671016abb6fc5ba81850a3abc92cfefffd33b3`.

# Raw source files

Layout: `data/raw/<source_id>/<YYYY-MM-DD>/<name>` plus `manifest.jsonl` and a sidecar `.sha256` for each file.

Profile source pages fetched with `pwatch fetch-source` go to `profile-sources/` and are **not committed** (news pages can carry personal information); their manifest rows (URL, sha256, fetch time) are.

**PDFs and other bulky binaries are not committed.** Re-download them from the URLs in `manifest.jsonl` and confirm the checksum. The manifest and `.sha256` files are committed.

Do not drop files that contain ID numbers, personal phone numbers, personal emails, or home addresses into this tree. If an IEC seat-allocation extract includes a candidate ID, strip that column before any derived file is written, and keep the raw extract out of git.

## IEC party-funding reports (CHG-PW-035)

`iec_party_funding/<date>/` holds the Electoral Commission's Published Declarations Reports under the Political Party Funding Act. The PDFs are not committed. Re-download them from the URLs in `manifest.jsonl` and `config/sources.yaml`, then confirm the sidecar `.sha256`.

The reports list every disclosing party and donor, including private persons. This project records only party and entity-donor rows named in a change. Do not copy private donor names into committed files.

The Quarter 1 2026/2027 file, as received on 7 December 2026, was a valid PDF ending at `%%EOF` with a trailing HTML viewer page after that marker. The committed checksum is of the PDF through `%%EOF`. The full HTTP body hash is recorded next to the entry in `config/sources.yaml`.

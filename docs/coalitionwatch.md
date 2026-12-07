# CoalitionWatch (CHG-PW-025)

CoalitionWatch is the `/coalitions/` page of the draft site. For South Africa's eight metropolitan municipalities it records who holds the four council offices (executive mayor, deputy mayor, speaker and chief whip), which parties govern together, the council seat counts, the Johannesburg mayoral team, and a short list of dated events. It records public offices and public roles only.

## Files

| File | Purpose |
|---|---|
| `data/coalitions/coalitions.json` | The data. One object per metro, in a fixed order (JHB, TSH, EKU, CPT, ETH, NMB, BUF, MAN). |
| `schemas/coalitions.schema.json` | The JSON Schema for that file (shape, enums, required keys, no extra keys). |
| `pwatch/coalitions.py` | The gate (`check_coalitions`). `pwatch dq` runs it and exits 2 on any failure. |
| `pwatch/site_coalitions.py` | Renders the page and re-checks the built HTML (`check_coalition_claims`, `check_coalition_coverage`). |
| `drafts/right-of-reply/CHG-PW-025/`, `drafts/right-of-reply/CHG-PW-033/`, `drafts/right-of-reply/CHG-PW-034/` | Unsent right-of-reply drafts for adverse events. |

## The five labels

Every claim carries one of five labels. A label may be lower than the evidence supports. It is never higher.

| Label | Meaning | Gate rule |
|---|---|---|
| Proven | Direct primary evidence was checked, such as an IEC seat calculation or a City of Johannesburg or City of Cape Town statement. | At least one tier-1 source. |
| Established | At least two independent mainstream outlets agree and no primary record was seen. | At least two different tier-1 or tier-2 publishers. One outlet cannot count twice. |
| Alleged | Asserted by one source, by unnamed sources or by a party, and not independently confirmed. | At least one dated source. |
| Disputed | Credible sources conflict. | A `dispute_note` that states the conflict, and a dated source. |
| Not established | Not enough evidence, not yet announced or not yet found. Nothing is guessed. | May have no source. The name and party of a Not established portfolio must be `null`. |

Every other claim needs at least one source with `publisher`, `source_url` (http or https), `source_date` and `retrieved_at`. A source on a domain the registry marks `link_only` or `not_allowed` fails the gate, as it does for profiles (`data/sources.json`). A domain that is not registered only produces a warning. `retrieved_at` comes from `pwatch fetch-source`. A date-only value means the time was not logged.

### How these labels relate to the profile labels

Profile pages use six labels: Confirmed, Reported, Alleged, Disputed, Unknown and Withheld (POPIA). The CoalitionWatch labels are a separate set, and the two are never mixed in one field or converted into each other.

| Profile label | Closest CoalitionWatch label | Note |
|---|---|---|
| Confirmed | Proven | Only in spirit. Each set has its own source rule. |
| Reported | Established or Alleged | Established needs two independent publishers. Alleged is one source. |
| Alleged | Alleged | Same word, same idea. Use the label of the page you are on. |
| Disputed | Disputed | Same word, same idea. |
| Unknown | Not established | No source was found. |
| Withheld (POPIA) | none | Coalition data holds no private details, so nothing is withheld. A claim that would need it is left out. |

Coalition markup uses its own element class (`cw-claim`) so that the profile checks (`class="claim"`, six labels) do not apply to it and the two label sets cannot be confused.

## Public role only (POPIA)

The gate rejects: private-detail field names (home address, phone, email, ID number, spouse, children, health, date of birth and similar); e-mail addresses, phone numbers and 13-digit numbers in any text; family or health wording; and machine paths. Names appear only with the public office they hold. A link to a profile needs two matching details (surname, party, council), the same rule as for profile links.

## Right of reply

An adverse event is one that attributes a negative claim to a named person. It needs `adverse: true` and a `right_of_reply` object. It stays `pending`, with a blank reply field, until the owner records a send or a reply. The bot never sends. The draft opens with the marker `DRAFT: NOT SENT. The owner sends personally. The bot never sends.` The page shows "Right of reply: pending" on the item.

## Last changed and national events (CHG-PW-033)

Every metro carries `last_changed`: the date of the latest recorded change to its offices, governing arrangement, seats or mayoral team, the `event_id` of the metro event that records it, and a one-line summary. `pwatch dq` fails if the event does not exist, has a different date, or the date is older than a recorded office or team date. The page shows it in the table and in each metro section.

`national_events` is an optional top-level list for events that affect more than one metro, such as a national party decision on coalition partners. It uses the same shape, labels, sources and right-of-reply rules as a metro event, and the page shows it in its own section.

## Updating

1. Edit `data/coalitions/coalitions.json`. Use `uv run pwatch fetch-source <url>` to fetch each source so that `retrieved_at` is logged.
2. Run `uv run pwatch dq`, `uv run pwatch render --check`, then build and check the site.
3. Move a claim from Not established, Alleged or Disputed only when the new source meets the rule for the next label.

## Known limit

The IEC seat-calculation addresses cited in the data returned an origin-certificate error (HTTP 526) when tried on 3 December 2026. The seat counts were read from copies saved on 29 November 2026, and each is identified by its SHA-256. Those sources show a date-only `retrieved_at`. Re-check the links when the IEC site recovers.

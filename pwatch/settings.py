"""Paths and constants. DEV never points at a production host or database."""

from __future__ import annotations

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
ROSTER_DIR = DATA_DIR / "roster"
SCHEMA_PATH = REPO_ROOT / "schemas" / "profile.schema.json"
DRAFTS_ROR_DIR = REPO_ROOT / "drafts" / "right-of-reply"
PROFILES_ROOT = DATA_DIR / "profiles"
PROFILES_DIR = PROFILES_ROOT / "joburg-2026"
GEO_REF_LOCK_PATH = REPO_ROOT / "geo-ref.lock.json"

# Eight metropolitan municipalities in Government Gazette 55741 (13 November 2026, Notice 8183).
# Each metro expansion is a named change; ACTIVE_METROS lists the metros committed in this repo.
METRO_SPECS: dict[str, dict[str, object]] = {
    "JHB": {
        "code": "JHB",
        "mdb_code": "JHB",
        "mdb_vintage": "2021",
        "province_code": "GP",
        "slug": "joburg-2026",
        "council": "City of Johannesburg",
        "province": "Gauteng",
        "gazette_municipality": "JHB - City of Johannesburg",
        "ward_prefix": "79800",
        "expected_seats": 270,
        "expected_wards": 135,
        "majority": 136,
        "gazette_pages": "43-47",
    },
    "CPT": {
        "code": "CPT",
        "mdb_code": "CPT",
        "mdb_vintage": "2021",
        "province_code": "WC",
        "slug": "cape-town-2026",
        "council": "City of Cape Town",
        "province": "Western Cape",
        "gazette_municipality": "CPT - City of Cape Town",
        "ward_prefix": "19100",
        "expected_seats": 235,
        "expected_wards": 118,
        "majority": 118,
        "gazette_pages": "137-141",
    },
    "TSH": {
        "code": "TSH",
        "mdb_code": "TSH",
        "mdb_vintage": "2021",
        "province_code": "GP",
        "slug": "tshwane-2026",
        "council": "City of Tshwane",
        "province": "Gauteng",
        "gazette_municipality": "TSH - City of Tshwane",
        "ward_prefix": "79900",
        "expected_seats": 214,
        "expected_wards": 107,
        "majority": 108,
        "gazette_pages": "47-50",
    },
    "EKU": {
        "code": "EKU",
        "mdb_code": "EKU",
        "mdb_vintage": "2021",
        "province_code": "GP",
        "slug": "ekurhuleni-2026",
        "council": "City of Ekurhuleni",
        "province": "Gauteng",
        "gazette_municipality": "EKU - Ekurhuleni",
        "ward_prefix": "79700",
        "expected_seats": 224,
        "expected_wards": 112,
        "majority": 113,
        "gazette_pages": "40-43",
    },
    "ETH": {
        "code": "ETH",
        "mdb_code": "ETH",
        "mdb_vintage": "2021",
        "province_code": "KZN",
        "slug": "ethekwini-2026",
        "council": "eThekwini Municipality",
        "province": "KwaZulu-Natal",
        "gazette_municipality": "ETH - eThekwini",
        "ward_prefix": "59500",
        "expected_seats": 223,
        "expected_wards": 112,
        "majority": 112,
        "gazette_pages": "75-78",
    },
    "NMA": {
        "code": "NMA",
        "mdb_code": "NMA",
        "mdb_vintage": "2021",
        "province_code": "EC",
        "slug": "nelson-mandela-bay-2026",
        "council": "Nelson Mandela Bay",
        "province": "Eastern Cape",
        "gazette_municipality": "NMA - Nelson Mandela Bay",
        "ward_prefix": "29300",
        "expected_seats": 120,
        "expected_wards": 60,
        "majority": 61,
        "gazette_pages": "22-23",
    },
    "BUF": {
        "code": "BUF",
        "mdb_code": "BUF",
        "mdb_vintage": "2021",
        "province_code": "EC",
        "slug": "buffalo-city-2026",
        "council": "Buffalo City",
        "province": "Eastern Cape",
        "gazette_municipality": "BUF - Buffalo City",
        "ward_prefix": "29200",
        "expected_seats": 100,
        "expected_wards": 50,
        "majority": 51,
        "gazette_pages": "23-25",
    },
    "MAN": {
        "code": "MAN",
        "mdb_code": "MAN",
        "mdb_vintage": "2021",
        "province_code": "FS",
        "slug": "mangaung-2026",
        "council": "Mangaung",
        "province": "Free State",
        "gazette_municipality": "MAN - Mangaung",
        "ward_prefix": "49400",
        "expected_seats": 101,
        "expected_wards": 51,
        "majority": 51,
        "gazette_pages": "33-34",
    },
}
ACTIVE_METROS: tuple[str, ...] = ("joburg-2026", "cape-town-2026")
# CoalitionWatch (CHG-PW-025): metro coalitions and mayoral teams, with their own five-label set.
COALITIONS_PATH = DATA_DIR / "coalitions" / "coalitions.json"
COALITIONS_SCHEMA_PATH = REPO_ROOT / "schemas" / "coalitions.schema.json"
# Council scorecard (CHG-PW-039): DA claim check, councillor pay upper limits, delivery measures, interests rule.
SCORECARD_PATH = DATA_DIR / "coalitions" / "scorecard.json"
SCORECARD_SCHEMA_PATH = REPO_ROOT / "schemas" / "scorecard.schema.json"
# Profiles on hold (CHG-PW-003 fix 1) live in this subdirectory and/or carry status "on_hold".
# They are kept for the record but are not part of any batch: dq and render skip them.
HOLD_DIRNAME = "_hold"
# South Africa Standard Time (UTC+2, no daylight saving). Used to read date-only retrieved_at values
# and to write retrieved_at from fetch provenance.
SAST_OFFSET_HOURS = 2
# Raw copies of web pages fetched as profile sources (kept out of git; the manifest is committed).
PROFILE_SOURCES_ID = "profile-sources"
HOLD_STATUS = "on_hold"

USER_AGENT = "PoliticianWatchSA/0.1 public-interest research (politicianwatch.grokforum.site)"

# Primary sources (LGE 2026)
GAZETTE_NUMBER = "55741"
GAZETTE_DATE = "2026-11-13"
GAZETTE_NOTICE = "8183"
GAZETTE_PDF_URL = (
    "https://www.gazettefinder.co.za/gazettes/government-gazette/2026/55741/"
    "government-gazette-55741-2026-11-13.pdf"
)
GAZETTE_LANDING_URL = "https://www.gazettefinder.co.za/gazettes/government-gazette/2026/55741/"
GAZETTE_SHA256 = "cd544faf2a703a81eb4466bbfcd3618f5ade03c7b456538116b385c266058798"

IEC_EVENT_ID = "1887"
IEC_RESULTS_HOME = "https://results.elections.org.za/home/"
IEC_JHB_SEAT_CALC_URL = (
    "https://results.elections.org.za/home/LGEPublicReports/1887/"
    "Seat%20Calculation%20Detail/GP/JHB.pdf"
)
IEC_JHB_SEAT_CALC_SHA256 = "6cc25c2d0814b9dfa88e1066129df2c65b34cf0dc9ba36d497f18c4d21347aac"
IEC_NEWS_GAZETTE_URL = "https://www.elections.org.za/pw/News-And-Media/News-List/News/IECNews/5726"

COUNCIL_NAME = "City of Johannesburg"
MUNICIPALITY_ID = "JHB"
EXPECTED_SEATS = 270
EXPECTED_WARDS = 135
MAJORITY = 136

LABELS = ("Confirmed", "Reported", "Alleged", "Disputed", "Unknown", "Withheld (POPIA)")
SEAT_TYPES = ("ward", "PR")
ROR_STATUSES = ("pending", "sent", "replied", "no_response")
ADVERSE_FIELDS = ("court_matters", "scandals")
# Owner-only field value for RoR status changes (the bot never records a send or reply).
ROR_RECORDED_BY_OWNER = "owner"

# Every right-of-reply draft must carry this line at the top (CHG-PW-002).
DRAFT_MARKER = "DRAFT: NOT SENT. The owner sends personally. The bot never sends."
CV_FIELDS = ("position", "career", "candidacy", "education")
OPTIONAL_FACT_FIELDS = ("known_as", "given_names", "full_name_surname")
# Minimum independent details that must match before a non-gazette source is linked to a person.
IDENTITY_MIN_DETAILS = 2

# CHG-PW-011 (owner decision, 19 Nov 2026 18:25 SAST): rule 6 default is that a source carrying
# private personal details is not linked and the fact is Withheld (POPIA), not Unknown.
# Unknown means no source was found. The public profile holds no value and no URL. Private
# references (URL, title, date, fact key) live in private/withheld-sources.json and are never
# rendered. A fact may still link such a source only with an explicit per-fact owner approval
# and exactly this note; that exception currently has no uses.
PI_SOURCE_APPROVAL_FIELD = "owner_approved_pi_source"
PI_SOURCE_NOTE = "personal details not recorded here"
WITHHELD_LABEL = "Withheld (POPIA)"
WITHHELD_PUBLIC_TEXT = (
    "Withheld (POPIA): a source exists but carries personal details, so it is not published here."
)
PRIVATE_DIR = REPO_ROOT / "private"
WITHHELD_SOURCES_PATH = PRIVATE_DIR / "withheld-sources.json"
# Fail closed: if any profile has a Withheld (POPIA) fact, the private register
# must exist, be non-empty, and contain a matching entry. Site build and site
# check use the profiles' fact labels for this, not the words "Withheld (POPIA)"
# on the privacy page (that wording is always present). A fresh public repository
# that does not carry private/ must either omit Withheld facts from the seed, or
# point WITHHELD_SOURCES_PATH at a sidecar store outside the public tree. See
# docs/FRESH-REPO-PLAN.md. Set this to False only in tests, or in a confirmed
# seed that contains no Withheld facts.
WITHHELD_REGISTER_REQUIRED = True
# Labels that must not carry a public source URL or a public value.
SOURCELESS_LABELS = ("Unknown", WITHHELD_LABEL)

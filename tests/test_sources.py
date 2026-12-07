"""CHG-PW-004: source registry and tier rules, on synthetic fixtures (plus a registry sanity check)."""

import json
from copy import deepcopy
from datetime import date, datetime, timezone

from pwatch.dq import check_source_tiers, run
from pwatch.schema import fact
from pwatch.sources import REGISTRY_PATH, TIERS, load_registry, source_scope_error, tier_of

REG = {"gazette.test": "1", "bignews.test": "2", "smallvoice.test": "3", "aggregator.test": "not_allowed", "esp.test": "link_only", "party.test": "party"}
GAZ = "https://gazette.test/55741.pdf"
T2 = "https://www.bignews.test/a"
T3 = "https://smallvoice.test/b"
T3B = "https://blog.smallvoice.test/c"  # subdomain matches its parent domain
RET = "2026-11-17"


def _profile(linked_urls, adverse_urls=None):
    p = {
        "name": fact("THABO TEST", "Confirmed", GAZ, "2026-11-13", RET),
        "cv": [{**fact("Former synthetic MMC", "Reported", u, "2026-09-06", RET), "field": "position"} for u in linked_urls],
        "court_matters": [],
        "scandals": [],
    }
    if adverse_urls is not None:
        item = fact("A synthetic allegation", "Alleged", adverse_urls[0], "2026-09-06", RET)
        item["also_sourced"] = [{"source_url": u, "source_date": "2026-09-06", "retrieved_at": RET} for u in adverse_urls[1:]]
        p["scandals"] = [item]
    return p


def test_tier_of_matches_domain_and_subdomains():
    assert tier_of(T2, REG) == "2"
    assert tier_of(T3B, REG) == "3"
    assert tier_of("https://notbignews.test/x", REG) is None  # suffix must be a whole label
    assert tier_of("https://unknown.example/x", REG) is None


def test_adverse_item_on_tier3_only_fails_and_passes_with_tier2_corroboration():
    only3 = _profile([T2], adverse_urls=[T3, T3B])
    fails = check_source_tiers(only3, "p", REG)
    assert any("adverse item relies only on tier-3 sources" in f for f in fails)
    corroborated = _profile([T2], adverse_urls=[T3, T2])
    assert check_source_tiers(corroborated, "p", REG) == []


def test_identity_link_on_tier3_only_fails():
    fails = check_source_tiers(_profile([T3]), "p", REG)
    assert any("identity link relies only on tier-3 sources" in f for f in fails)
    assert check_source_tiers(_profile([T3, T2]), "p", REG) == []
    assert check_source_tiers(_profile([]), "p", REG) == []  # gazette only: nothing linked


def test_not_allowed_and_link_only_domains_fail():
    fails = check_source_tiers(_profile([T2, "https://aggregator.test/c", "https://esp.test/w"]), "p", REG)
    assert any("not_allowed domain" in f for f in fails)
    assert any("link_only domain" in f for f in fails)


def test_unknown_domain_warns_but_does_not_fail(synthetic_profiles, repo_root):
    p = deepcopy(synthetic_profiles[0])
    p["cv"] = [{**fact("Synthetic role", "Reported", "https://unknown.example/x", "2026-09-06", RET), "field": "position"}]
    p["identity_match"] = {"matched_details": ["full name", "party and ward"], "note": None}
    result = run([p], drafts_root=repo_root, as_of=date(2026, 11, 15))
    assert any("not in data/sources.json: https://unknown.example/x" in w for w in result["warnings"])
    assert not any("unknown.example" in f for f in result["failures"])


def test_committed_registry_is_valid_and_covers_committed_profiles(repo_root):
    data = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    domains = [e["domain"] for e in data["sources"]]
    assert len(domains) == len(set(domains)), "duplicate domain in data/sources.json"
    assert all(str(e["tier"]) in TIERS and e.get("outlet") and e.get("verified") for e in data["sources"])
    reg = load_registry()
    assert tier_of("https://www.citizen.co.za/southern-courier/x", reg) == "2"
    assert tier_of("https://www.thecommonsense.co.za/x", reg) == "3"
    assert tier_of("https://thecapeindependent.com/x", reg) == "3"
    # Official sources added on the owner's decisions: five on 20 Nov 2026 (CHG-PW-013),
    # and dpsa.gov.za on 25 Nov 2026 (CHG-PW-016).
    for url, domain in (
        ("https://api.pmg.org.za/member/", "pmg.org.za"),
        ("https://static.pmg.org.za/55741_13-11_ElectoralComm_Final.pdf", "static.pmg.org.za"),
        ("https://municipaldata.treasury.gov.za/api/cubes/officials/facts", "municipaldata.treasury.gov.za"),
        ("https://www.parliament.gov.za/register-members-interests", "parliament.gov.za"),
        ("https://www.justice.gov.za/tribunal/index.html", "justice.gov.za"),
        ("https://www.thepresidency.gov.za/tso/siu-reports", "thepresidency.gov.za"),
        ("https://www.dpsa.gov.za/dpsa2g/documents/acts&regulations/Guide_for_members_of_the_executive/Guide%20for%20Members%20of%20the%20Executive%202022.pdf", "dpsa.gov.za"),
    ):
        assert tier_of(url, reg) == "1", domain
    # every source URL in the committed CV profiles is in the registry
    import re

    text = "".join(p.read_text(encoding="utf-8") for p in (repo_root / "data" / "profiles").rglob("*.json"))
    urls = set(re.findall(r'"source_url": "([^"]+)"', text))
    assert urls and all(tier_of(u, reg) is not None for u in urls), [u for u in urls if tier_of(u, reg) is None]


PARTY = "https://party.test/statement"
UNREG = "https://unregistered.example/x"


def test_adverse_tier3_with_party_statement_fails():
    fails = check_source_tiers(_profile([T2], adverse_urls=[T3, PARTY]), "p", REG)
    assert any("adverse item relies only on tier-3 sources" in f for f in fails)


def test_adverse_tier3_with_unregistered_domain_fails():
    fails = check_source_tiers(_profile([T2], adverse_urls=[UNREG, T3]), "p", REG)
    assert any("adverse item relies only on tier-3 sources" in f for f in fails)


def test_adverse_tier3_with_tier2_passes():
    assert check_source_tiers(_profile([T2], adverse_urls=[T3, PARTY, T2]), "p", REG) == []


def test_identity_tier3_with_party_statement_fails():
    fails = check_source_tiers(_profile([T3, PARTY]), "p", REG)
    assert any("identity link relies only on tier-3 sources" in f for f in fails)


def test_identity_tier3_with_unregistered_domain_fails():
    fails = check_source_tiers(_profile([UNREG, T3]), "p", REG)
    assert any("identity link relies only on tier-3 sources" in f for f in fails)


def test_identity_tier3_with_tier2_passes():
    assert check_source_tiers(_profile([T3, PARTY, T2]), "p", REG) == []


def test_party_and_unregistered_without_tier3_are_not_a_tier3_failure():
    fails = check_source_tiers(_profile([PARTY, UNREG], adverse_urls=[PARTY, UNREG]), "p", REG)
    assert not any("tier-3" in f for f in fails)


from pwatch.coalitions import check_claim
from pwatch.dq import source_warnings

PE_EXPRESS = "https://novanews.co.za/peexpress/odendaal-completes-nelson-mandela-bay-mayoral-committee-appointments/"
BLOEM_EXPRESS = "https://novanews.co.za/bloemnewsexpress/anc-vat-hande-met-eff-vir-leierskapsrolle-in-mangaung/"
SABC_WATCH = "https://www.youtube.com/watch?v=RBB4Q9XOcA4"
SABC_SHORT = "https://youtu.be/RBB4Q9XOcA4"
SABC_HANDLE = "https://www.youtube.com/@sabcdigitalnews"
SABC_CHANNEL = "https://www.youtube.com/channel/UC8yH-uI81UUtEMDsowQyx1g"
OTHER_YT = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
OTHER_HANDLE = "https://www.youtube.com/@SomeOtherChannel"


def test_novanews_path_prefix_allows_pe_express_only():
    assert source_scope_error(PE_EXPRESS) is None
    assert tier_of(PE_EXPRESS) == "2"
    assert tier_of("https://novanews.co.za/peexpress") == "2"
    assert tier_of("https://novanews.co.za/PEExpress/foo") == "2"
    # The whole peexpress.co.za domain is the PE Express redirect; no path limit.
    assert tier_of("https://peexpress.co.za/anything") == "2"
    # Dot-segments and their percent-encoded forms must not satisfy the /peexpress/ prefix.
    for url in (
        "https://novanews.co.za/peexpress/../bloemnewsexpress/x",
        "https://novanews.co.za/peexpress/%2e%2e/bloemnewsexpress/x",
        "https://novanews.co.za/peexpress/%2E%2E/bloemnewsexpress/x",
        "https://novanews.co.za/peexpress/%2e%2E/bloemnewsexpress/x",
        "https://novanews.co.za/peexpress/%2e%2e%2fbloemnewsexpress/x",
        "https://novanews.co.za/peexpress/%2E%2e%2Fbloemnewsexpress/x",
    ):
        assert source_scope_error(url), url
        assert tier_of(url) is None, url
        assert "outside the allowed path" in source_scope_error(url)
    # A backslash counts as a slash, including %5C and double-encoded %255C.
    for url in (
        "https://novanews.co.za/peexpress/..\\bloemnewsexpress/x",
        "https://novanews.co.za/peexpress\\..\\bloemnewsexpress/x",
        "https://novanews.co.za/peexpress/%5c..%5cbloemnewsexpress/x",
        "https://novanews.co.za/peexpress/%5C..%5Cbloemnewsexpress/x",
        "https://novanews.co.za/peexpress/%255c..%255cbloemnewsexpress/x",
        "https://novanews.co.za/peexpress/..%5Cbloemnewsexpress/x",
        "https://novanews.co.za\\bloemnewsexpress\\x",
        "https://novanews.co.za/bloemnewsexpress%5Cpeexpress/x",
    ):
        assert source_scope_error(url), url
        assert tier_of(url) is None, url
    # Backslash separators inside the allowed prefix are still the PE Express path.
    assert tier_of("https://novanews.co.za/peexpress\\some-article/") == "2"
    assert tier_of("https://novanews.co.za/peexpress%5Csome-article/") == "2"
    # A normal PE Express article still passes.
    assert source_scope_error(PE_EXPRESS) is None
    assert tier_of(PE_EXPRESS) == "2"
    # Other Nova News titles on the same host, and lookalike paths, are out of scope.
    for url in (
        BLOEM_EXPRESS,
        "https://novanews.co.za/peexpress-evil/x",
        "https://novanews.co.za/?x=/peexpress/",
        "https://novanews.co.za/",
        "https://www.novanews.co.za/news/something",
    ):
        assert source_scope_error(url), url
        assert tier_of(url) is None, url
        assert "outside the allowed path" in source_scope_error(url)


def test_novanews_non_pe_express_url_fails_dq_and_does_not_warn():
    fails = check_source_tiers(_profile([BLOEM_EXPRESS]), "p", REG)
    assert any("outside the allowed path" in f and "bloemnewsexpress" in f for f in fails)
    warns = source_warnings(_profile([BLOEM_EXPRESS]), "p", REG)
    assert not any("not in data/sources.json" in w for w in warns)
    claim = {
        "label": "Alleged",
        "sources": [
            {
                "publisher": "Nova News",
                "source_url": BLOEM_EXPRESS,
                "source_date": "2026-12-01",
                "retrieved_at": "2026-12-06T12:00:00+02:00",
            }
        ],
    }
    claim_fails = check_claim(claim, "coalitions.test", registry=load_registry(), now=datetime(2026, 12, 6, 14, 0, tzinfo=timezone.utc), as_of=date(2026, 12, 6))
    assert any("outside the allowed path" in f for f in claim_fails)


def test_youtube_allows_official_sabc_news_only():
    for url in (SABC_WATCH, SABC_SHORT, SABC_HANDLE, SABC_CHANNEL, SABC_HANDLE + "/videos"):
        assert source_scope_error(url) is None, url
        assert tier_of(url) == "2", url
    for url in (
        OTHER_YT,
        OTHER_HANDLE,
        "https://www.youtube.com/channel/UCxxxxxxxxxxxxxxxxxxxxxxx",
        "https://www.youtube.com/",
        "https://youtu.be/dQw4w9WgXcQ",
        "https://www.youtube.com/shorts/dQw4w9WgXcQ",
        "https://www.youtube.com/embed/dQw4w9WgXcQ",
    ):
        err = source_scope_error(url)
        assert err, url
        assert "not from an allowed channel" in err
        assert tier_of(url) is None, url
    fails = check_source_tiers(_profile([OTHER_YT]), "p", REG)
    assert any("not from an allowed channel" in f and "dQw4w9WgXcQ" in f for f in fails)
    warns = source_warnings(_profile([OTHER_YT]), "p", REG)
    assert not any("not in data/sources.json" in w for w in warns)
    claim = {
        "label": "Alleged",
        "sources": [
            {
                "publisher": "YouTube",
                "source_url": OTHER_YT,
                "source_date": "2026-12-01",
                "retrieved_at": "2026-12-06T12:00:00+02:00",
            }
        ],
    }
    claim_fails = check_claim(claim, "coalitions.test", registry=load_registry(), now=datetime(2026, 12, 6, 14, 0, tzinfo=timezone.utc), as_of=date(2026, 12, 6))
    assert any("not from an allowed channel" in f for f in claim_fails)

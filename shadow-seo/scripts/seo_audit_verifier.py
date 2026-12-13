#!/usr/bin/env python3
"""
Shadow SEO Deterministic Audit Verifier (seo_audit_verifier.py)

Offline L0/L1 validator for:
1. Redirect maps (detects self-loops, cycles, redirect chains > 1 hop, invalid paths)
2. International hreflang clusters (reciprocity, self-reference, x-default, canonical alignment, BCP-47 check)
3. JSON-LD structured data safety (valid JSON, @context, raw '<' XSS breakout check)
4. Production SSR SEO page gate (accidental noindex, title/meta bounds, canonical https, single H1)
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "shadow-monarch" / "scripts"))
from shadow_input import InvalidInput, run_checked_cli, strict_bool

# Offline ISO 639-1 and ISO 3166-1 alpha-2 snapshot for the Google profile.
LANGUAGES = frozenset("""
aa ab ae af ak am an ar as av ay az ba be bg bh bi bm bn bo br bs ca ce ch co cr cs cu cv cy
da de dv dz ee el en eo es et eu fa ff fi fj fo fr fy ga gd gl gn gu gv ha he hi ho hr ht hu hy hz
ia id ie ig ii ik io is it iu ja jv ka kg ki kj kk kl km kn ko kr ks ku kv kw ky la lb lg li ln lo lt lu lv
mg mh mi mk ml mn mr ms mt my na nb nd ne ng nl nn no nr nv ny oc oj om or os pa pi pl ps pt qu
rm rn ro ru rw sa sc sd se sg si sk sl sm sn so sq sr ss st su sv sw ta te tg th ti tk tl tn to tr ts tt tw ty
ug uk ur uz ve vi vo wa wo xh yi yo za zh zu
""".split())
REGIONS = frozenset("""
ad ae af ag ai al am ao aq ar as at au aw ax az ba bb bd be bf bg bh bi bj bl bm bn bo bq br bs bt bv bw by bz
ca cc cd cf cg ch ci ck cl cm cn co cr cu cv cw cx cy cz de dj dk dm do dz ec ee eg eh er es et fi fj fk fm fo fr
ga gb gd ge gf gg gh gi gl gm gn gp gq gr gs gt gu gw gy hk hm hn hr ht hu id ie il im in io iq ir is it je jm jo jp
ke kg kh ki km kn kp kr kw ky kz la lb lc li lk lr ls lt lu lv ly ma mc md me mf mg mh mk ml mm mn mo mp mq mr ms mt mu mv mw mx my mz
na nc ne nf ng ni nl no np nr nu nz om pa pe pf pg ph pk pl pm pn pr ps pt pw py qa re ro rs ru rw
sa sb sc sd se sg sh si sj sk sl sm sn so sr ss st sv sx sy sz tc td tf tg th tj tk tl tm tn to tr tt tv tw tz
ua ug um us uy uz va vc ve vg vi vn vu wf ws ye yt za zm zw
""".split())
SCRIPTS = frozenset("arab cyrl deva grek hans hant hebr jpan kore latn thai".split())


def _locale_status(code: str) -> str:
    parts = code.split("-")
    if parts[0] not in LANGUAGES:
        return "INVALID"
    if len(parts) > 1 and len(parts[1]) == 4:
        if parts[1] not in SCRIPTS:
            return "UNVERIFIED"
        parts.pop(1)
    return "VALID" if len(parts) == 1 or (len(parts) == 2 and parts[1] in REGIONS) else "INVALID"


def validate_redirect_map(redirects: dict[str, str]) -> dict[str, Any]:
    issues: list[dict[str, Any]] = []
    for source, direct_target in redirects.items():
        if not source.startswith("/") or not (direct_target.startswith("/") or direct_target.startswith("https://")):
            issues.append({"source": source, "kind": "INVALID_PATH", "path": [source, direct_target]})
            continue
        if source == direct_target:
            issues.append({"source": source, "kind": "SELF_LOOP", "path": [source, direct_target]})
            continue
        chain = [source]
        seen = {source}
        cursor = direct_target
        is_cycle = False
        while cursor in redirects:
            if cursor in seen:
                issues.append({"source": source, "kind": "CYCLE", "path": [*chain, cursor]})
                is_cycle = True
                break
            seen.add(cursor)
            chain.append(cursor)
            cursor = redirects[cursor]
        if not is_cycle and len(chain) > 1:
            issues.append({"source": source, "kind": "CHAIN_GT_1_HOP", "path": [*chain, cursor]})
    return {"checked": len(redirects), "issues": issues, "passed": len(issues) == 0}


def validate_hreflang_cluster(pages: list[dict[str, Any]]) -> dict[str, Any]:
    errors: list[str] = []
    warnings = []
    unverified = []
    if not isinstance(pages, list) or not pages:
        raise InvalidInput("Expected a nonempty page array")
    by_url = {}
    for page in pages:
        if not isinstance(page, dict) or not isinstance(page.get("url"), str) or not isinstance(page.get("locale"), str):
            raise InvalidInput("Page needs a URL and locale")
        url = page["url"]
        raw = page.get("alternates")
        if not isinstance(raw, dict) or any(not isinstance(value, str) for value in raw.values()):
            raise InvalidInput("Expected alternates mapping locale to URL")
        mapping = {key.lower(): value for key, value in raw.items()}
        if len(mapping) != len(raw) or url in by_url:
            errors.append(f"{url}: duplicate locale or URL")
        by_url[url] = (page["locale"].lower(), mapping)
        if not url.startswith("https://") or page.get("canonical_url") != url:
            errors.append(f"{url}: check HTTPS URL and self canonical")

    for url, (locale, alternates) in by_url.items():
        if alternates.get(locale) != url:
            errors.append(f"{url}: missing self-referencing hreflang '{locale}'")
        if "x-default" not in alternates:
            warnings.append(f"{url}: consider x-default for unmatched locales")
        for code in {locale, *alternates}:
            if code == "x-default" and code != locale:
                continue
            status = _locale_status(code)
            if status == "INVALID":
                errors.append(f"{url}: unsupported Google hreflang '{code}'")
            elif status == "UNVERIFIED":
                unverified.append(f"{url}: confirm script code '{code}' independently")
        for code, target in alternates.items():
            if code == "x-default":
                if not target.startswith("https://"):
                    errors.append(f"{url}: x-default must be absolute https://")
                continue
            peer = by_url.get(target)
            if peer is None or peer[0] != code or peer[1].get(locale) != url:
                errors.append(f"{url}: missing, mismatched or non-reciprocal alternate '{code}'")
    return {"pages_checked": len(pages), "errors": errors, "warnings": warnings, "unverified": unverified,
            "passed": not errors and not unverified}


def validate_jsonld_script(raw_json_script: str) -> dict[str, Any]:
    errors: list[str] = []
    if "<" in raw_json_script or "</script" in raw_json_script.lower():
        errors.append("UNESCAPED_HTML_TAG: escape '<' as '\\u003c' inside <script type='application/ld+json'>")
    try:
        parsed = json.loads(raw_json_script)
    except json.JSONDecodeError as exc:
        errors.append(f"INVALID_JSON: {exc}")
        return {"errors": errors, "passed": False}
    if not isinstance(parsed, dict) or not str(parsed.get("@context", "")).startswith("https://schema.org"):
        errors.append("MISSING_SCHEMA_CONTEXT: @context must reference https://schema.org")
    if not isinstance(parsed, dict) or ("@type" not in parsed and "@graph" not in parsed):
        errors.append("MISSING_TYPE_OR_GRAPH: JSON-LD must define @type or @graph")
    return {"errors": errors, "passed": len(errors) == 0}


def validate_ssr_seo_page(page: dict[str, Any]) -> dict[str, Any]:
    errors: list[str] = []
    if not isinstance(page, dict):
        raise InvalidInput("Expected a page object")
    warnings, unverified, not_applicable = [], [], []
    url = page.get("url")
    env = page.get("environment")
    if isinstance(env, str):
        env = env.strip().lower()
    intent = page.get("expected_indexability")
    if not isinstance(url, str) or not url.strip():
        unverified.append("url")
    if not isinstance(env, str) or not env.strip():
        unverified.append("environment")
    if intent not in ("indexable", "noindex"):
        unverified.append("expected_indexability")
    reason = page.get("policy_reason")
    if not isinstance(reason, str) or not reason.strip():
        unverified.append("policy_reason")
    if "has_noindex" not in page:
        unverified.append("has_noindex")
    else:
        blocked = strict_bool(page["has_noindex"], "has_noindex")
        if env and env != "production" and not blocked:
            errors.append(f"{url}: non-production host ({env}) missing noindex")
        if intent == "indexable" and blocked:
            errors.append(f"{url}: CRITICAL accidental noindex on intended indexable route")
        if intent == "noindex" and not blocked:
            errors.append(f"{url}: missing intentional noindex")

    if intent == "indexable":
        canonical = page.get("canonical_url")
        if not isinstance(canonical, str) or not canonical.startswith("https://"):
            errors.append(f"{url}: canonical_url must be absolute https://")
        for key, limits in (("title", (15, 65)), ("meta_description", (50, 165))):
            value = page.get(key)
            low, high = limits
            if not isinstance(value, str) or not low <= len(value.strip()) <= high:
                warnings.append(f"{url}: review {key} against editorial guidance ({low}..{high})")
        if page.get("h1_count") != 1:
            warnings.append(f"{url}: review heading structure")
    else:
        not_applicable.append("indexable metadata")
    count = page.get("valid_jsonld_count", 0)
    if type(count) is not int or count < 0:
        raise InvalidInput("valid_jsonld_count must be a nonnegative integer")
    if strict_bool(page.get("jsonld_required", False), "jsonld_required") and not count:
        errors.append(f"{url}: missing required JSON-LD")
    elif not count:
        not_applicable.append("JSON-LD")
    return {"url": url, "errors": errors, "warnings": warnings, "not_applicable": not_applicable,
            "unverified": unverified, "passed": not errors and not unverified,
            "status": "FAIL" if errors else "INCOMPLETE" if unverified else "PASS"}


def run_self_test() -> dict[str, Any]:
    clean_redirects = validate_redirect_map({"/old-a": "/new-a", "/old-b": "https://example.com/new-b"})
    bad_redirects = validate_redirect_map({"/a": "/b", "/b": "/c", "/loop": "/loop", "/x": "/y", "/y": "/x"})

    clean_hreflang = validate_hreflang_cluster(
        [
            {
                "url": "https://example.com/id/harga",
                "canonical_url": "https://example.com/id/harga",
                "locale": "id-ID",
                "alternates": {
                    "id-ID": "https://example.com/id/harga",
                    "en": "https://example.com/en/pricing",
                    "x-default": "https://example.com/en/pricing",
                },
            },
            {
                "url": "https://example.com/en/pricing",
                "canonical_url": "https://example.com/en/pricing",
                "locale": "en",
                "alternates": {
                    "id-ID": "https://example.com/id/harga",
                    "en": "https://example.com/en/pricing",
                    "x-default": "https://example.com/en/pricing",
                },
            },
        ]
    )
    bad_hreflang = validate_hreflang_cluster(
        [
            {
                "url": "https://example.com/id/harga",
                "canonical_url": "https://example.com/en/pricing",
                "locale": "in-ID",
                "alternates": {"en-UK": "https://example.com/en/pricing"},
            }
        ]
    )

    safe_ld = validate_jsonld_script(r'{"@context":"https://schema.org","@type":"Product","name":"A \u003c B"}')
    xss_ld = validate_jsonld_script('{"@context":"https://schema.org","@type":"Product","name":"</script><script>x()</script>"}')
    prod_noindex = validate_ssr_seo_page(
        {
            "url": "https://example.com/",
            "environment": "production",
            "has_noindex": True,
            "expected_indexability": "indexable", "policy_reason": "public landing page",
            "title": "Valid Home Page Title Example",
            "meta_description": "A valid meta description exceeding fifty characters cleanly for testing.",
            "canonical_url": "https://example.com/",
            "h1_count": 1,
            "valid_jsonld_count": 1,
        }
    )

    probes = [
        ("PRECISION-1: Clean 1-hop redirect map passes", clean_redirects["passed"]),
        ("RECALL-1: Redirect chain, self-loop & cycle detected", not bad_redirects["passed"] and len(bad_redirects["issues"]) >= 3),
        ("PRECISION-2: Reciprocal id-ID/en/x-default hreflang cluster passes", clean_hreflang["passed"]),
        ("RECALL-2: Invalid locale (in-ID/en-UK), canonical mismatch & missing reciprocity rejected", not bad_hreflang["passed"] and len(bad_hreflang["errors"]) >= 4),
        ("PRECISION-3: Escaped JSON-LD passes", safe_ld["passed"]),
        ("RECALL-3: Unescaped </script> XSS payload in JSON-LD rejected", not xss_ld["passed"]),
        ("RECALL-4: Accidental production noindex rejected", not prod_noindex["passed"]),
    ]
    results = [{"probe": name, "passed": ok} for name, ok in probes]
    passed = sum(1 for r in results if r["passed"])
    return {
        "tool": "seo_audit_verifier.py",
        "total_probes": len(results),
        "passed": passed,
        "failed": len(results) - passed,
        "all_passed": passed == len(results),
        "results": results,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Shadow SEO Offline Audit Verifier")
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--check-redirects", default=None, help="JSON map of source -> target redirects")
    parser.add_argument("--check-hreflang", default=None, help="JSON list of localized page SEO specs")
    parser.add_argument("--check-jsonld", default=None, help="Raw JSON-LD file path")
    parser.add_argument("--check-ssr-page", default=None, help="JSON SSR SEO page payload")
    args = parser.parse_args()

    if args.self_test:
        res = run_self_test()
        print(json.dumps(res, indent=2))
        return 0 if res["all_passed"] else 1
    if args.check_redirects:
        res = validate_redirect_map(json.loads(Path(args.check_redirects).read_text(encoding="utf-8-sig")))
        print(json.dumps(res, indent=2))
        return 0 if res["passed"] else 1
    if args.check_hreflang:
        res = validate_hreflang_cluster(json.loads(Path(args.check_hreflang).read_text(encoding="utf-8-sig")))
        print(json.dumps(res, indent=2))
        return 0 if res["passed"] else 1
    if args.check_jsonld:
        res = validate_jsonld_script(Path(args.check_jsonld).read_text(encoding="utf-8-sig"))
        print(json.dumps(res, indent=2))
        return 0 if res["passed"] else 1
    if args.check_ssr_page:
        res = validate_ssr_seo_page(json.loads(Path(args.check_ssr_page).read_text(encoding="utf-8-sig")))
        print(json.dumps(res, indent=2))
        return 0 if res["passed"] else 1

    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(run_checked_cli(main))

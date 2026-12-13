from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import email_deliverability_verifier as em

DNS = {
    "spf_record": "v=spf1 ip4:192.0.2.0/24 -all", "dkim_key_bits": 2048,
    "dmarc_record": "v=DMARC1; p=reject; rua=mailto:d@example.com",
    "from_domain": "example.com", "dkim_domain": "example.com", "return_path_domain": "bounce.example.net",
}
BULK = {
    "category": "marketing_bulk",
    "headers": {"List-Unsubscribe": "<https://example.com/u>", "List-Unsubscribe-Post": "List-Unsubscribe=One-Click"},
    "dkim_signed_headers": ["List-Unsubscribe", "List-Unsubscribe-Post"],
}
ARTIFACT = {"subject": "Receipt", "from": "a@example.com", "reply_to": "b@example.com", "html": "<p>Hello</p>",
            "text": "Your receipt is attached here."}


def _codes(result: dict) -> list[str]:
    return [error.split(":")[0] for error in result["errors"]]


class DnsTests(unittest.TestCase):
    def dns(self, **changes: object) -> dict:
        return em.validate_dns_auth({**DNS, **changes})

    def spf(self, record: object, **records: str) -> list[str]:
        return _codes(self.dns(spf_record=record, spf_records=records.pop("records", records)))

    def test_clean_configuration(self) -> None:
        self.assertEqual(self.dns(), {"errors": [], "warnings": [], "passed": True})

    def test_spf_lookup_budget_is_exactly_ten(self) -> None:
        names = {f"s{i}.net": "v=spf1 -all" for i in range(11)}
        for count, expected in ((10, []), (11, ["SPF_DNS_LOOKUP_EXCEEDED"])):
            record = "v=spf1 " + " ".join(f"include:s{i}.net" for i in range(count)) + " -all"
            self.assertEqual(self.spf(record, records=names), expected)
        self.assertEqual(self.spf("v=spf1 " + "a mx " * 5 + "-all"), [])
        self.assertEqual(self.spf("v=spf1 " + "a mx " * 5 + "ptr -all"), ["SPF_DNS_LOOKUP_EXCEEDED"])

    def test_spf_nested_and_redirect_lookups_count(self) -> None:
        nested = {"x.net": "v=spf1 " + "a " * 10 + "-all"}
        self.assertEqual(self.spf("v=spf1 include:x.net -all", records=nested), ["SPF_DNS_LOOKUP_EXCEEDED"])
        self.assertEqual(self.spf("v=spf1 redirect=x.net", records={"x.net": "v=spf1 -all"}), [])
        self.assertEqual(self.spf("v=spf1 " + "a " * 10 + "redirect=x.net", records={"x.net": "v=spf1 -all"}), ["SPF_DNS_LOOKUP_EXCEEDED"])
        # `all` ends evaluation, so a redirect after it is never followed.
        self.assertEqual(self.spf("v=spf1 redirect=missing.net -all"), [])

    def test_spf_unsafe_or_invalid_records(self) -> None:
        for record, code in (
            ("v=spf1 all", "SPF_OPEN_PLUS_ALL"), ("v=spf1 +all", "SPF_OPEN_PLUS_ALL"), ("", "SPF_MISSING"), (None, "SPF_MISSING"),
            ("spf1 -all", "SPF_MISSING"), ("v=spf1 include:missing.net -all", "SPF_NESTED_UNVERIFIED"),
            ("v=spf1 include: -all", "SPF_INVALID_RECORD"), ("v=spf1 a: -all", "SPF_INVALID_RECORD"),
            ("v=spf1 exists -all", "SPF_INVALID_RECORD"), ("v=spf1 ip4:2001:db8::/32 -all", "SPF_INVALID_RECORD"),
            ("v=spf1 ip4 -all", "SPF_INVALID_RECORD"), ("v=spf1 ip6:192.0.2.1 -all", "SPF_INVALID_RECORD"),
            ("v=spf1 bogus -all", "SPF_INVALID_RECORD"), ("v=spf1 redirect=a.net redirect=b.net", "SPF_INVALID_RECORD"),
        ):
            with self.subTest(record=record):
                self.assertEqual(self.spf(record), [code])
        for record in ("v=spf1 -all", "v=spf1 ~all", "v=spf1 ?all", "v=spf1 ip6:2001:db8::/32 -all", "v=spf1 exp=x.net -all"):
            with self.subTest(record=record):
                self.assertEqual(self.spf(record), [])

    def test_spf_cycle(self) -> None:
        self.assertEqual(self.spf("v=spf1 include:a.net -all", records={"a.net": "v=spf1 include:b.net -all", "b.net": "v=spf1 include:a.net -all"}),
                         ["SPF_RECURSION_CYCLE"])

    def test_dkim_key_bounds(self) -> None:
        for bits, errors, warnings in ((1023, 1, 0), (1024, 0, 1), (2047, 0, 1), (2048, 0, 0)):
            result = self.dns(dkim_key_bits=bits)
            self.assertEqual((len(result["errors"]), len(result["warnings"])), (errors, warnings))

    def test_dmarc_record_rules(self) -> None:
        for record, codes in (
            ("p=reject; v=DMARC1", ["DMARC_MISSING"]), ("v=DMARC1; rua=mailto:a@b.c", ["DMARC_POLICY_MISSING"]),
            ("v=DMARC1; p=block", ["DMARC_POLICY_MISSING"]), ("v=DMARC1; p=none; p=reject", ["DMARC_INVALID_RECORD"]),
            ("v=DMARC1; p=none; junk", ["DMARC_INVALID_RECORD"]), ("v=DMARC1; p=none; =x", ["DMARC_INVALID_RECORD"]),
            ("v=DMARC1; p=none; sp=x", ["DMARC_INVALID_POLICY"]), ("v=DMARC1; p=none; np=x", ["DMARC_INVALID_POLICY"]),
            ("v=DMARC1; p=none; adkim=x", ["DMARC_INVALID_ALIGNMENT_MODE"]), ("v=DMARC1; p=none; aspf=x", ["DMARC_INVALID_ALIGNMENT_MODE"]),
            (None, ["DMARC_MISSING", "DMARC_POLICY_MISSING"]), ("v=DMARC1; p=QUARANTINE; sp=none;", []),
        ):
            with self.subTest(record=record):
                found = [code for code in _codes(self.dns(dmarc_record=record)) if code != "DMARC_ALIGNMENT_FAILED"]
                self.assertEqual(found, codes)
        self.assertEqual(len(self.dns(dmarc_record="v=DMARC1; p=none")["warnings"]), 1)

    def test_alignment_modes(self) -> None:
        org = {"mail.example.com": "example.com", "example.com": "example.com"}
        relaxed, strict = "v=DMARC1; p=none; rua=mailto:a@b.c", "v=DMARC1; p=none; rua=mailto:a@b.c; adkim=s; aspf=s"
        for changes, aligned in (
            ({"dkim_domain": "mail.example.com", "organizational_domains": org}, True),
            ({"dkim_domain": "mail.example.com"}, False),
            ({"dkim_domain": "mail.example.com", "organizational_domains": org, "dmarc_record": strict}, False),
            ({"dkim_domain": "esp.net", "return_path_domain": "example.com"}, True),
            ({"dkim_domain": "esp.net", "return_path_domain": "mail.example.com", "organizational_domains": org, "dmarc_record": relaxed}, True),
            ({"dkim_domain": "", "return_path_domain": ""}, False),
            ({"dkim_domain": "bad..domain"}, False),
        ):
            with self.subTest(changes=changes):
                self.assertEqual(_codes(self.dns(**changes)), [] if aligned else ["DMARC_ALIGNMENT_FAILED"])
        self.assertEqual(_codes(self.dns(from_domain=None)), ["DMARC_AUTHOR_REQUIRED"])
        self.assertEqual(_codes(self.dns(from_domain="EXAMPLE.com.")), [])

    def test_fixture_types_fail_closed(self) -> None:
        for changes in ({"spf_records": []}, {"spf_records": {"a..b": "v=spf1 -all"}}, {"spf_records": {"a.net": " "}},
                        {"spf_records": {"a.net": 1}}, {"spf_records": {"a.net": "x", "A.net": "y"}},
                        {"organizational_domains": {"a.net": "b.net"}}, {"organizational_domains": {"a.net": "-"}},
                        {"organizational_domains": {"_a.net": "a.net"}}):
            with self.subTest(changes=changes), self.assertRaises(em.InvalidInput):
                self.dns(**changes)


class UnsubscribeTests(unittest.TestCase):
    def test_bulk_requires_every_part(self) -> None:
        for category in ("marketing_bulk", "SUBSCRIBED_DIGEST"):
            self.assertEqual(em.validate_rfc8058_policy({**BULK, "category": category})["errors"], [])
        headers = BULK["headers"]
        for changes, code in (
            ({"headers": {**headers, "List-Unsubscribe": "<mailto:u@example.com>"}}, "RFC8058_MISSING_HTTPS_URL"),
            ({"headers": {"List-Unsubscribe-Post": "List-Unsubscribe=One-Click"}}, "RFC8058_MISSING_HTTPS_URL"),
            ({"headers": {**headers, "List-Unsubscribe-Post": "yes"}}, "RFC8058_MISSING_POST_HEADER"),
            ({"dkim_signed_headers": ["list-unsubscribe"]}, "RFC8058_UNSIGNED_HEADERS"),
            ({"dkim_signed_headers": ["list-unsubscribe-post"]}, "RFC8058_UNSIGNED_HEADERS"),
            ({"unsubscribe_requires_login": True}, "RFC8058_LOGIN_REQUIRED"),
        ):
            with self.subTest(changes=changes):
                self.assertEqual(_codes(em.validate_rfc8058_policy({**BULK, **changes})), [code])
        with self.assertRaises(em.InvalidInput):
            em.validate_rfc8058_policy({**BULK, "unsubscribe_requires_login": "no"})

    def test_security_mail_must_not_offer_unsubscribe(self) -> None:
        for headers in (BULK["headers"], {"List-Unsubscribe": "<https://x.y>"}, {"List-Unsubscribe-Post": "List-Unsubscribe=One-Click"}):
            result = em.validate_rfc8058_policy({"category": "TRANSACTIONAL_SECURITY", "headers": headers})
            self.assertEqual(_codes(result), ["SECURITY_MAIL_UNSUBSCRIBE_ERROR"])
            self.assertFalse(result["passed"])
        self.assertTrue(em.validate_rfc8058_policy({"category": "TRANSACTIONAL_SECURITY"})["passed"])

    def test_receipts_only_warn_on_partial_headers(self) -> None:
        for headers, warnings in (({"List-Unsubscribe": "<https://x.y>"}, 1), (BULK["headers"], 0), ({}, 0)):
            result = em.validate_rfc8058_policy({"category": "TRANSACTIONAL_RECEIPT", "headers": headers})
            self.assertEqual((result["passed"], len(result["warnings"])), (True, warnings))


class ArtifactTests(unittest.TestCase):
    def test_clean_artifact_and_size_boundary(self) -> None:
        self.assertEqual(em.validate_email_artifact(ARTIFACT)["errors"], [])
        self.assertTrue(em.validate_email_artifact({**ARTIFACT, "html": "x" * 95_000})["passed"])
        self.assertEqual(_codes(em.validate_email_artifact({**ARTIFACT, "html": "é" * 47_501})), ["GMAIL_CLIP_RISK"])

    def test_each_defect_is_reported(self) -> None:
        for field in ("subject", "from", "reply_to"):
            for char in ("\r", "\n"):
                self.assertEqual(_codes(em.validate_email_artifact({**ARTIFACT, field: f"a{char}Bcc: x"})), ["HEADER_INJECTION_CRLF"])
        for field in ("subject", "html", "text"):
            self.assertEqual(_codes(em.validate_email_artifact({**ARTIFACT, field: "Hello there, {{name}} friend"})), ["UNRESOLVED_TEMPLATE_VAR"])
        for html in ("<SVG >", "<img src='DATA:image/png;base64,AA'>"):
            self.assertEqual(_codes(em.validate_email_artifact({**ARTIFACT, "html": html})), ["UNSUPPORTED_EMAIL_MEDIA"])
        self.assertEqual(_codes(em.validate_email_artifact({**ARTIFACT, "text": "x" * 19})), ["MISSING_PLAIN_TEXT"])
        self.assertTrue(em.validate_email_artifact({**ARTIFACT, "text": "x" * 20})["passed"])


class BounceTests(unittest.TestCase):
    def test_codes_map_to_one_disposition(self) -> None:
        for code, disposition, retry, alert in (
            ("5.1.1", "SUPPRESS_PERMANENT", False, False), ("550", "PERMANENT_MESSAGE_FAILURE", False, True),
            ("5.3.4", "PERMANENT_MESSAGE_FAILURE", False, True), ("5.6.0", "PERMANENT_MESSAGE_FAILURE", False, True),
            ("5.7.26", "ALERT_REPUTATION_POLICY", False, True), ("4.2.2", "RETRY_BOUNDED_BACKOFF", True, False),
            ("421", "RETRY_BOUNDED_BACKOFF", True, False), (" 4.7.1 ", "RETRY_BOUNDED_BACKOFF", True, False),
            ("2.0.0", "ACCEPTED", False, False), ("250", "ACCEPTED", False, False),
            ("", "REVIEW_UNCLASSIFIED", False, True), ("timeout", "REVIEW_UNCLASSIFIED", False, True),
            ("5.1", "REVIEW_UNCLASSIFIED", False, True), ("5501", "REVIEW_UNCLASSIFIED", False, True), ("3.1.1", "REVIEW_UNCLASSIFIED", False, True),
        ):
            with self.subTest(code=code):
                result = em.classify_dsn_bounce(code)
                self.assertEqual((result["disposition"], result["retry"], result["alert"]), (disposition, retry, alert))
        complaint = em.classify_dsn_bounce("4.2.2", "complaint")
        self.assertEqual((complaint["disposition"], complaint["retry"], complaint["alert"]), ("SUPPRESS_PERMANENT", False, True))


class CliTests(unittest.TestCase):
    def run_cli(self, *args: str) -> tuple[int, str]:
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            return em.main(list(args)), output.getvalue()

    def test_documented_flags_and_exit_codes(self) -> None:
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "x.json"
            for flag, good, bad in (("--check-dns", DNS, {**DNS, "dkim_key_bits": 512}),
                                    ("--check-rfc8058", BULK, {**BULK, "headers": {}}),
                                    ("--check-artifact", ARTIFACT, {**ARTIFACT, "text": ""})):
                for data, code in ((good, 0), (bad, 1)):
                    path.write_text(json.dumps(data), encoding="utf-8")
                    actual, output = self.run_cli(flag, str(path))
                    self.assertEqual(actual, code)
                    self.assertEqual(json.loads(output)["passed"], code == 0)
        self.assertEqual(json.loads(self.run_cli("--classify-dsn", "550")[1])["disposition"], "PERMANENT_MESSAGE_FAILURE")
        self.assertIn("usage", self.run_cli()[1])
        code, output = self.run_cli("--self-test")
        report = json.loads(output)
        self.assertEqual((code, report["total_probes"], report["failed"]), (0, 7, 0))
        self.assertTrue(all(item["passed"] for item in report["results"]))

    def test_every_flag_in_the_docs_exists(self) -> None:
        root = Path(__file__).resolve().parents[1]
        output = io.StringIO()
        with self.assertRaises(SystemExit), contextlib.redirect_stdout(output):
            em.main(["--help"])
        for doc in (root / "SKILL.md", *(root / "references").glob("*.md")):
            for line in doc.read_text(encoding="utf-8").splitlines():
                if "email_deliverability_verifier.py" in line:
                    for word in line.split("email_deliverability_verifier.py", 1)[1].replace("`", " ").split():
                        if word.startswith("--"):
                            self.assertIn(word.rstrip(".,)"), output.getvalue().split(), doc.name)


if __name__ == "__main__":
    unittest.main()

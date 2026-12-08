"""A skill named in the request is used, with or without `/`; a named skill after a negation is never used."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "shadow-monarch" / "scripts"))
import skill_router  # noqa: E402

KNOWN = skill_router.get_known_skill_names()


def primary(prompt: str) -> str:
    return skill_router.route_prompt(prompt)["routing_decision"]["primary_skill"]


class NamedSkillTests(unittest.TestCase):
    def test_every_skill_is_reachable_by_name(self) -> None:
        for skill in sorted(KNOWN):
            for prompt in (f"/{skill} tolong bantu", f"use ${skill} here", f"pakai skill {skill} untuk ini",
                           f"use the {skill} skill here", f"Gunakan {skill} untuk modul ini"):
                with self.subTest(prompt=prompt):
                    self.assertEqual(primary(prompt), skill)

    def test_hyphenated_names_count_without_a_cue(self) -> None:
        self.assertEqual(primary("shadow-email: OTP masuk spam"), "shadow-email")
        self.assertEqual(primary("Kerjakan dengan antislop-ui saja"), "antislop-ui")

    def test_negated_names_are_not_requests(self) -> None:
        for prompt in ("jangan pakai shadow-perf, cukup review kode", "Do not use shadow-browser, just read the code",
                       "tanpa shadow-perf ya, cuma rapikan query", "no shadow-perf, use shadow-db for the slow query",
                       "skip shadow-video for now and fix the docs"):
            with self.subTest(prompt=prompt):
                named = skill_router._named_skills(prompt, KNOWN)
                self.assertFalse({"shadow-perf", "shadow-browser", "shadow-video"} & set(named))
        self.assertEqual(skill_router._named_skills("no shadow-perf, use shadow-db for the slow query", KNOWN), ["shadow-db"])

    def test_lookalikes_and_plain_words_are_not_names(self) -> None:
        for prompt in ("fix the shadow-dom polyfill", "shadow-testing of the new font", "antislop-ish gradients everywhere",
                       "our team handoff to ops is messy", "the context7 server crashed", "see /shadow-performance docs",
                       "path a/shadow-perf/b", "email@shadow-email.example"):
            with self.subTest(prompt=prompt):
                self.assertEqual(skill_router._named_skills(prompt, KNOWN), [])

    def test_two_names_keep_their_order_and_longer_names_win(self) -> None:
        self.assertEqual(skill_router._named_skills("pakai shadow-db lalu shadow-data", KNOWN), ["shadow-db", "shadow-data"])
        self.assertEqual(skill_router._named_skills("pakai skill antislop-code", KNOWN), ["antislop-code"])


if __name__ == "__main__":
    unittest.main()


class NamedGameDevTests(unittest.TestCase):
    def test_a_named_gamedev_skill_goes_to_the_gamedev_family(self) -> None:
        from unittest import mock
        with mock.patch.object(skill_router, "get_known_skill_names", return_value=KNOWN | {"gamedev-router"}):
            decision = skill_router.route_prompt("pakai gamedev-feel untuk efek pedang")["routing_decision"]
        self.assertEqual((decision["primary_skill"], decision["family_handoff"]["status"]), ("gamedev-router", "handoff"))
        missing = skill_router.route_prompt("pakai gamedev-feel untuk efek pedang")["routing_decision"]
        self.assertEqual(missing["family_handoff"]["status"], "not_installed")

    def test_negated_or_lookalike_gamedev_names_do_not_hand_off(self) -> None:
        for prompt in ("jangan pakai gamedev-feel, ini web dashboard React", "gamedev-feelings are weird", "see my-gamedev-feel notes"):
            self.assertIsNone(skill_router.route_prompt(prompt)["routing_decision"]["family_handoff"], prompt)

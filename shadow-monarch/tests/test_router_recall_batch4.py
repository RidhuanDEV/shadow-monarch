"""Batch 4 vocabulary: domain words for nine more skills load them as companions; ordinary prompts load none.

Prompts are written fresh, not copied from the evaluation scenarios, with one trigger per prompt so mutations are caught.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
REPO = Path(__file__).resolve().parents[2]

RECALL = {
    "shadow-finops": (
        "Workers send 30 TB per month through a NAT Gateway into object storage.",
        "Evaluate 3-year Reserved Instances for a batch cluster that only runs during office hours.",
        "Apply a 7-day lifecycle rule across every storage bucket to cut spend.",
        "We only check AWS billing emails at month end to spot runaway worker usage.",
    ),
    "shadow-db": (
        "Adding a foreign key constraint on the live invoices table stalled writes for three minutes.",
        "Application pods hit too many clients under normal daytime load.",
        "Concurrent balance updates throw error 40P01 intermittently.",
        "Verify the target environment before running DROP TABLE on old staging tables.",
    ),
    "shadow-prompt": (
        "Menu path: backend, API, auth, OAuth.",
        "Menu path: ops, container, deploy, rollback.",
    ),
    "shadow-concurrency": (
        "The checkout service saves the row and calls redisQueue without a fallback if Redis drops.",
        "Malformed payloads trigger an immediate requeue back onto the queue and peg CPU.",
        "A delayed retry overwrites newer order state when it arrives late.",
    ),
    "shadow-integrate": (
        "Outbound bank disbursement timed out; do not auto-retry with a brand new key.",
        "The storefront marks orders paid inside the checkout/success redirect route.",
        "Our Go worker calls a courier endpoint using http.DefaultClient with no timeout.",
    ),
    "antislop-code": (
        "Do not strip all comments from the billing handler when tidying the module.",
        "Audit stale // TODO: placeholders before shipping the cleanup branch.",
    ),
    "antislop-layoutmobile": (
        "Replace cramped 24x24px toolbar buttons so thumbs can tap them reliably.",
        "Move primary row actions out from behind :hover only states.",
    ),
    "shadow-mobile": (
        "Test upgrade paths on our mobile SQLite schema before shipping the new release.",
        "Avoid hardcoding a single leaf TLS certificate with no rotation path in the app.",
    ),
    "shadow-doc": (
        "Reject the draft while placeholder [ISI NAMA PIC] is still present.",
        "Enforce optimistic locking when two editors modify docs/SRS.json concurrently.",
        "Check that validate --strict rejects fabricated metrics in the deliverable.",
    ),
}
NINE = tuple(RECALL)


def companions(prompt: str) -> list[str]:
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    run = subprocess.run(
        [sys.executable, str(SCRIPTS / "skill_router.py"), "--route", prompt],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
        cwd=REPO,
    )
    out = json.loads(run.stdout)
    return out["companion_skills"] + out.get("always_on_ui_skills", [])


class Batch4VocabularyTests(unittest.TestCase):
    def test_recall_each_skill_loads_for_its_vocabulary(self) -> None:
        for skill, prompts in RECALL.items():
            for prompt in prompts:
                self.assertIn(skill, companions(prompt), f"{skill}: {prompt}")

    def test_precision_ordinary_prompts_bring_none_of_the_nine(self) -> None:
        for prompt in (
            "Tambah endpoint daftar produk dengan pagination.",
            "Fix the typo in the README.",
            "Explain how a hash map works.",
            "Tulis unit test untuk fungsi hitung diskon.",
            "Optimize a headless Python CLI script that converts CSV to JSON.",
            "Refactor the order service to separate tax calculation.",
            "Check git status and compare our local branch with origin/main.",
            "Deploy the app to a VPS behind nginx.",
            "Explain how a TCP three-way handshake works.",
            "Add email and password validation to the signup API.",
        ):
            listed = companions(prompt)
            for skill in NINE:
                self.assertNotIn(skill, listed, f"{skill}: {prompt}")


if __name__ == "__main__":
    unittest.main()

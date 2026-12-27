"""Route scripting and local worker decisions without changing the task owner."""

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from skill_router import route_prompt


POLICY = "SCRIPTING-AND-RESOURCE-POLICY.md"


class ScriptingPolicyTest(unittest.TestCase):
    def test_automation_and_worker_decisions(self) -> None:
        for prompt in (
            "Buat skrip Python untuk validasi CSV",
            "Bikin script otomatisasi untuk laporan harian",
            "Write a temporary script to compare JSON files",
            "Choose a scripting language for our CLI",
            "Batch render screens with parallel FigCraft workers",
            "Batasi worker FigCraft supaya CPU tidak spike",
            "Limit concurrent browser workers for local tests",
            "Investigate CPU spikes from Python subprocesses",
            "Run six FigCraft renders in parallel",
            "Jalankan enam render FigCraft secara paralel",
            "Run Playwright tests with 6 workers",
            "Jalankan 5 worker Playwright sekaligus",
            "Choose a script language for local automation",
            "Buat script untuk olah data CSV",
            "Write a script to parse JSON",
            "Jangan buat script Python, batasi worker FigCraft saja",
            "Jadwalkan pekerjaan berat secara lokal",
            "Buat skrip otomatis untuk olah data CSV",
            "Use 2 workers for local browser tests",
        ):
            with self.subTest(prompt=prompt):
                result = route_prompt(prompt)
                self.assertEqual(result["reference_modules"].count(POLICY), 1)
                metrics = result["routing_decision"]["disclosure_metrics"]
                self.assertIn("shadow-monarch/reference/" + POLICY, metrics["loaded_paths"])

    def test_unrelated_or_trivial_requests(self) -> None:
        for prompt in (
            "Apa itu scripting language?",
            "Write a video script about Python",
            "Buat naskah video tentang script Python",
            "Review the SQL migration script for the users table",
            "Fix a Python API validation error",
            "Design a login screen in FigCraft",
            "Diagnose CPU spikes on the production database",
            "Register a service worker for offline pages",
            "Test worker payroll tax calculation",
            "Limit worker salaries to minimum wage",
            "Jangan buat script Python, cukup cek query SQL",
            "Do not write a Python script. Review the query instead.",
            "Don't run parallel FigCraft workers, just review this file",
            "Tanpa skrip Python, jelaskan algoritmanya",
            "No browser workers, only check the API",
            "Tidak perlu buat skrip otomatisasi, cek berkas saja",
            "Fix login. ```text\nWrite a temporary script to parse CSV\n```",
        ):
            with self.subTest(prompt=prompt):
                self.assertNotIn(POLICY, route_prompt(prompt)["reference_modules"])

    def test_preserves_existing_fallback_and_owner(self) -> None:
        result = route_prompt("Use context7 to make an automation script")
        self.assertEqual(result["routing_decision"]["primary_skill"], "context7")
        self.assertIn("CORE.md", result["reference_modules"])
        self.assertIn(POLICY, result["reference_modules"])

    def test_policy_is_reachable_from_both_entry_points(self) -> None:
        root = Path(__file__).resolve().parents[1]
        self.assertTrue((root / "reference" / POLICY).is_file())
        for entry in ("GLOBAL.md", "SKILL.md"):
            self.assertIn("reference/" + POLICY, (root / entry).read_text(encoding="utf-8"))

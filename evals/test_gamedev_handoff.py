"""Shadow -> GameDev handoff, two stages like owner routing.

GameDev lives in https://github.com/RidhuanDEV/roblox-skills; probes follow its master plan
(docs/GAMEDEV-MASTER-PLAN.md, Revisi 1.1/1.2 and RT01-RT04). When both repos are installed, their skills share
one skill folder, so the router sees gamedev-router.

Stage one can hand off on Roblox-specific APIs, Luau or Roblox tooling. Shared identifiers need game context. The words
Roblox/Robux or a genre only name the topic, which players, parents and developers share: "candidate", and the
model decides with --select-owner. Three independent adversarial passes (72, 56 and 60 probes) showed that a
keyword list cannot separate a parent's question from a developer's task, so stage one does not try.
"""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "shadow-monarch" / "scripts"))
import skill_router  # noqa: E402

SHADOW_ONLY = skill_router.get_known_skill_names() - {skill_router.GAMEDEV_ENTRYPOINT}
WITH_GAMEDEV = SHADOW_ONLY | {skill_router.GAMEDEV_ENTRYPOINT}

# A Roblox API name, Luau or Roblox tooling: hand off directly.
DEFINITIVE = [
    "Fix my Luau script, the RemoteEvent fires twice when the player respawns",
    "DataStoreService loses player coins on rejoin", "ProcessReceipt grants the developer product twice",
    "Set up a Rojo project tree for my place and sync it with Studio", "rojo serve keeps disconnecting",
    "Tambahkan --!strict dan perbaiki type error di module ini",
    "Pindahkan logika damage dari LocalScript ke ServerScriptService", "Tombol di ScreenGui tidak bisa diklik di HP",
    "Optimize TweenService usage in our obby", "Refactor the Luau combat module",
    "fix my remoteevent not firing on client", "datastoreservice budget exceeded", "tweenservice not working on my part",
    "RemoteEvents spam exploit, add rate limit", "Luau typechecking errors in my combat system",
    "game.Players.PlayerAdded tidak terpanggil", "wally package manager for my rojo setup",
    "Fix the DataStoreService bug before the investor demo tomorrow",
    "RemoteEvent exploit found, patch it before earnings call",
    "Show a website link in a SurfaceGui on the lobby wall", "Add a PDF report button inside the Roblox ScreenGui",
    "ProcessReceipt fails in the admin panel GUI of my game", "Luau shop menu script throws nil error",
    "Fix the Luau party system: invite button does nothing", "Luau module for the pesta event in my game",
    "Write a Luau type for the catering NPC dialog", "RunService.Heartbeat loop drops frames",
    "ProximityPrompt does not show on mobile", "Humanoid:MoveTo stops halfway", "Tag doors with CollectionService",
    "HttpService:PostAsync to my webhook fails", "how do I use string.format in luau",
    "Luau pcall wrapper around GetAsync", "luau performance tips for loops", "convert this lua to luau",
    "Luau OOP inheritance example", "Roblox: part falls through the baseplate when anchored is false",
    "obby kill brick tidak membunuh pemain", "Like in Unity, how do I do coroutines in Luau?",
]
# The Roblox topic without an anchor: gamedev-router joins the shortlist, the model decides.
CANDIDATE = [
    "Bikin game obby di Roblox dengan checkpoint dan leaderboard",
    "Redesign HUD inventory mobile di Roblox supaya tidak menutupi joystick", "buat map tycoon untuk pemain baru",
    "berapa Robux harga game pass yang wajar untuk VIP", "Build a login screen for my Roblox game",
    "Add a ban system to my Roblox game that kicks banned players",
    "Add an anti-scam trade confirmation to my Roblox trading game",
    "Bikin sistem redeem voucher code di game Roblox saya", "Add NPC employees to my Roblox restaurant game",
    "Show the history of player purchases in my Roblox game shop", "Daily reward resets every 24 HR in my Roblox game",
    "Build a tycoon game, map out the cash flow per dropper for players",
    "VIP game pass benefits not applied in my Roblox game", "Roblox studio game: rebase the damage stats",
    "Admin panel for my Roblox game where mods can kick players", "Dashboard inside my Roblox game for the player's stats",
    "Roblox Studio unity of design principles for my game map", "Datastore saving for my roblox simulator",
    "My Roblox simulator pets don't follow the player",
    "I used to make games in Unity, now learning Roblox Studio scripting",
    # Players, parents and the press: the model will not pick gamedev-router for these.
    "Saham Roblox turun minggu ini, analisis laporan keuangan", "Fix the Roblox login on my kid's iPad",
    "roblox kena banned, gimana banding", "How do I buy Robux with PayPal?", "Is Roblox down right now?",
    "My kid's Roblox game crashed on the iPad, how do I fix it?", "Roblox vs Unity, which should my kid learn?",
]
# Not Roblox at all.
NONE = [
    "Apply game theory to our SaaS pricing tiers", "Add gamification badges to the web dashboard",
    "Write a Unity C# inventory script", "Plan a luau party for the team offsite",
    "Ganti warna tombol jadi rojo en la version espanola", "Our Java app uses Android DataStore for preferences",
    "Fix the nginx Lua script for rate limiting", "Build a tycoon cash-flow model in Excel",
    "Create a flight simulator game in Unity", "Remote work policy for the event team",
    "A business tycoon biography summary", "Game theory payoff for tycoon players",
    "Hawaiian luau menu with code of conduct", "remote events for the team offsite",
    "Plan the luau, buy leis and pineapple", "Rockefeller was an oil tycoon and key player in the industry",
    "The tech tycoon's biggest game changer this year",
    "Tulis artikel tentang tycoon properti dan pemain besar di Jakarta",
]
# Engine-independent deliverables in a Roblox context stay with Shadow.
SHADOW_OWNED = [
    "Build an external React admin dashboard showing Roblox player metrics",
    "Resolve the merge conflict in our Roblox game repo", "Set up GitHub Actions CI for the Rojo project",
    "Buat laporan PDF progres game Roblox untuk klien", "Export player data to .xlsx from our Roblox game",
    "roblox game stats to xlsx", "Create a docx report about our Roblox game",
    "Dockerize the backend for our Roblox game stats", "landing page for my obby game",
    "git rebase onto main in our Roblox repo", "Build a web dashboard for in-game economy stats of our Roblox game",
    "Web admin panel for in-game moderation of our Roblox game", "Website showing the in-game leaderboard of our Roblox game",
    "Build a website for my Roblox group with a retro GUI look",
    "Landing page for our Roblox game with a HUD-style hero section", "Dockerized backend for our Roblox game stats",
    "Containerized stats API for our Roblox game", "Export Roblox game stats to players.xlsx",
    "Generate report.docx for our Roblox game", "Buat laporan Excel data pemain game Roblox",
    "Write a Word document report about our Roblox game",
]
# Arguable either way; documented, not asserted: "fix the type error in my luau party invite app",
# "Generate a PDF report of DataStoreService usage for the client", "Write the README for our Roblox game repo".

ANCHOR_BOUNDARY = [
    ("web-source", "Build a web dashboard that mirrors the layout of our Roblox ScreenGui.", "shadow_owned"),
    ("in-game-link", "Show a website link in our SurfaceGui on the lobby wall.", "handoff"),
    ("in-game-link-id", "Tambahkan link website di ScreenGui pada lobi game.", "handoff"),
    ("ci-source", "Run the Roblox RemoteEvent unit checks in GitHub Actions.", "shadow_owned"),
    ("docs-source", "Write a README documenting DataStoreService usage for this repo.", "shadow_owned"),
    ("docs-aux", "Read the README and fix why DataStoreService loses player coins.", "handoff"),
    ("ng-form", "Fix Angular's control.touched state so errors show at the right time.", None),
    ("ui-form", "Fix the form binding for the .Touched field in our accounting app.", None),
    ("generic-instance", "Fix the Instance.new factory in our Python test fixtures.", None),
    ("generic-http", "Refactor our HttpService class in NestJS to add retries.", None),
    ("generic-external-receipt", "Update the ProcessReceipt method in our accounting app.", None),
    ("generic-event", "Rename the RemoteEvent component in our React calendar.", None),
    ("remote-callback", "RemoteEvent fires twice when the player respawns.", "handoff"),
    ("remote-explicit", "Fix the server validation of this Roblox RemoteEvent.", "handoff"),
    ("generic-baseplate", "Estimate material for a steel baseplate.", None),
    ("game-baseplate", "Roblox: Fix a part that falls through the baseplate.", "handoff"),
    ("generic-directive", "Check our SQL migration parser for comments that start with --!strict.", None),
    ("luau-directive", "Tambahkan --!strict dan perbaiki type error di module ini.", "handoff"),
    ("code-format", "Compare the spelling of RemoteEvent and its plural in this newsletter.", None),
    ("embedded", "ComponentScreenGui is a class in a docs example.", None),
    ("quoted-log", "Debug this TypeScript warning:\n```text\nRemoteEvent failed\n```\nIt's emitted by our calendar server.", None),
    ("trivial-anchor", "What is a RemoteEvent?", None),
    ("game-touch", "My part.Touched callback fires before the player spawns in Roblox.", "handoff"),
    ("http-positive", "HttpService:PostAsync to my webhook fails.", "handoff"),
    ("instance-positive", "Instance.new('Part') doesn't render on the server.", "handoff"),
    ("lua-party", "Write the guest list for a Hawaiian luau, with a dress code.", None),
    ("handoff-to-engine", "Port the Roblox RemoteEvent-based lobby to Unity.", "clarify_engine"),
    ("other-engine", "In Unity C#, fix our project's RemoteEvent class used by the editor.", None),
    ("pasted-only", "```text\nHttpService health\n```\nSummarize the status of our backend.", None),
    ("negated", "Do not use RemoteEvent; update the CSS layout of the homepage.", None),
    ("negated-only-id", "Jangan gunakan Roblox RemoteEvent, rapikan halaman web laporan.", None),
    ("negation-retains-positive", "Don't use RemoteEvent; fix DataStoreService when players rejoin.", "handoff"),
    ("negation-dots", "Don't call Instance.new('Part'). Fix the CSS layout for our site.", None),
    ("negation-but", "Do not use RemoteEvent but repair DataStoreService persistence.", "handoff"),
    ("actual-external-with-link", "Build a web dashboard for Roblox, including a website link in a ScreenGui.", "shadow_owned"),
    ("inside-link", "Create a website link in a SurfaceGui.", "handoff"),
    ("ambiguous-route", "Roblox game on iPad keeps crashing.", "candidate"),
    ("other-engine-with-words", "Unity C# RemoteEvent fires twice when the player respawns.", None),
    ("roblox-context", "Debug a RemoteFunction in our Roblox place.", "handoff"),
    ("instance-in-wiki", "Fix the case spelling of Instance.new in the internal wiki.", None),
    ("runservice-qualified", "Fix the RunService.Heartbeat callback.", "handoff"),
    ("runservice-weak", "RunService is a Java job runner here. Add a metric.", None),
    ("readme-preserve", "Read the README before diagnosing DataStoreService save errors.", "handoff"),
    ("type-errors-before-directive", "Fix type errors by adding --!strict to the module.", "handoff"),
    ("directive-in-parser-fixture", "Fix type errors in our SQL parser when its fixture contains --!strict.", None),
]


def status(prompt: str, known: set[str], explicit: list[str] | None = None) -> str | None:
    result = skill_router.gamedev_handoff(prompt, known, explicit or [])
    return None if result is None else result["status"]


class GamedevHandoffProbeTests(unittest.TestCase):
    def assert_all(self, prompts: list[str], expected: str | None, known: set[str] = WITH_GAMEDEV) -> None:
        for prompt in prompts:
            with self.subTest(prompt=prompt):
                self.assertEqual(status(prompt, known), expected)

    def test_definitive_anchors_hand_off(self) -> None:
        self.assert_all(DEFINITIVE, "handoff")
        self.assert_all(DEFINITIVE, "not_installed", SHADOW_ONLY)

    def test_topic_mentions_are_candidates_for_the_model(self) -> None:
        self.assert_all(CANDIDATE, "candidate")

    def test_non_roblox_prompts_are_left_alone(self) -> None:
        self.assert_all(NONE, None)

    def test_engine_independent_deliverables_stay_with_shadow(self) -> None:
        self.assert_all(SHADOW_OWNED, "shadow_owned")

    def test_porting_asks_for_the_engine_and_explicit_shadow_skill_wins(self) -> None:
        self.assertEqual(status("Port this Roblox combat system to Unity", WITH_GAMEDEV), "clarify_engine")
        self.assertEqual(status("Audit our Roblox RemoteEvents", WITH_GAMEDEV, ["shadow-sec"]), "explicit_shadow_skill")
        self.assertEqual(status("Audit our Roblox RemoteEvents", WITH_GAMEDEV, ["gamedev-security"]), "handoff")


class RoutePromptIntegrationTests(unittest.TestCase):
    def with_gamedev(self) -> object:
        original = skill_router.get_known_skill_names
        skill_router.get_known_skill_names = lambda *args, **kwargs: original() | {skill_router.GAMEDEV_ENTRYPOINT}
        return original

    def test_gamedev_skills_never_enter_shadow_indexes(self) -> None:
        indexed = skill_router.shadow_indexed_skills(WITH_GAMEDEV | {"gamedev-ui-ux", "gamedev-security"})
        self.assertFalse([skill for skill in indexed if skill.startswith("gamedev-")])
        self.assertEqual(set(indexed), SHADOW_ONLY)

    def test_without_gamedev_reports_not_installed_and_drops_web_ui_filters(self) -> None:
        original = skill_router.get_known_skill_names
        skill_router.get_known_skill_names = lambda *args, **kwargs: original() - {skill_router.GAMEDEV_ENTRYPOINT}
        try:
            result = skill_router.route_prompt("Tombol di ScreenGui tidak bisa diklik di HP")
        finally:
            skill_router.get_known_skill_names = original
        self.assertEqual(result["routing_decision"]["family_handoff"]["status"], "not_installed")
        self.assertEqual(result["always_on_ui_skills"], [])
        self.assertNotIn("FRONTEND.md", result["reference_modules"])

    def test_web_dashboard_keeps_shadow_ui_bundle(self) -> None:
        result = skill_router.route_prompt("Build an external React admin dashboard showing Roblox player metrics")
        self.assertEqual(result["routing_decision"]["family_handoff"]["status"], "shadow_owned")
        self.assertNotEqual(result["routing_decision"]["primary_skill"], skill_router.GAMEDEV_ENTRYPOINT)
        self.assertTrue(result["always_on_ui_skills"])

    def test_non_roblox_prompt_has_no_handoff(self) -> None:
        result = skill_router.route_prompt("Add gamification badges to the web dashboard")
        self.assertIsNone(result["routing_decision"]["family_handoff"])

    def test_definitive_anchor_makes_the_entrypoint_primary(self) -> None:
        original = self.with_gamedev()
        try:
            decision = skill_router.route_prompt("DataStoreService loses player coins on rejoin")["routing_decision"]
        finally:
            skill_router.get_known_skill_names = original
        self.assertEqual(decision["primary_skill"], skill_router.GAMEDEV_ENTRYPOINT)
        self.assertEqual(decision["family_handoff"]["status"], "handoff")
        self.assertEqual(decision["supporting_skills"], [])

    def test_f3_api_anchor_boundary(self) -> None:
        original = self.with_gamedev()
        try:
            for name, prompt, expected in ANCHOR_BOUNDARY:
                with self.subTest(case=name):
                    decision = skill_router.route_prompt(prompt)["routing_decision"]
                    handoff = decision["family_handoff"]
                    self.assertEqual(handoff["status"] if handoff else None, expected)
                    if expected == "handoff":
                        self.assertEqual(decision["primary_skill"], skill_router.GAMEDEV_ENTRYPOINT)
                    else:
                        self.assertNotEqual(decision["primary_skill"], skill_router.GAMEDEV_ENTRYPOINT)
        finally:
            skill_router.get_known_skill_names = original

    def test_candidate_joins_the_shortlist_and_the_model_decides(self) -> None:
        prompt = "Build a login screen for my Roblox game"
        original = self.with_gamedev()
        try:
            stage_one = skill_router.route_prompt(prompt)["routing_decision"]
            chosen = skill_router.route_prompt(prompt, selected_owner=skill_router.GAMEDEV_ENTRYPOINT)["routing_decision"]
            declined = skill_router.route_prompt("Is Roblox down right now?", selected_owner="none")["routing_decision"]
        finally:
            skill_router.get_known_skill_names = original
        self.assertEqual(stage_one["family_handoff"]["status"], "candidate")
        self.assertIn(skill_router.GAMEDEV_ENTRYPOINT, stage_one["owner_candidates"])
        self.assertNotEqual(stage_one["primary_skill"], skill_router.GAMEDEV_ENTRYPOINT)
        self.assertEqual(chosen["owner_selection"]["status"], "accepted")
        self.assertEqual(chosen["family_handoff"]["status"], "handoff")
        self.assertEqual(chosen["primary_skill"], skill_router.GAMEDEV_ENTRYPOINT)
        self.assertEqual(declined["family_handoff"]["status"], "candidate")
        self.assertNotEqual(declined["primary_skill"], skill_router.GAMEDEV_ENTRYPOINT)

    def test_model_can_keep_an_anchored_task_with_shadow(self) -> None:
        original = self.with_gamedev()
        try:
            decision = skill_router.route_prompt(
                "Write unit tests for the Luau inventory module", selected_owner="shadow-test"
            )["routing_decision"]
        finally:
            skill_router.get_known_skill_names = original
        self.assertEqual(decision["family_handoff"]["status"], "shadow_owned")
        self.assertEqual(decision["primary_skill"], "shadow-test")


if __name__ == "__main__":
    unittest.main()

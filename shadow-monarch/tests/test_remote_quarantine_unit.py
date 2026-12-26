"""remote_quarantine.py: every ssh call is mocked here, so no test ever connects to a real host."""

from __future__ import annotations

import io
from pathlib import Path
import re
import socket
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest import mock

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import remote_quarantine as rq  # noqa: E402

RUN = "20261206120000-a1b2c3"
SSH_G_OK = "user ops\nhostname vault.example.test\nport 22\n"


def done(stdout: object = "", returncode: int = 0) -> subprocess.CompletedProcess:
    return subprocess.CompletedProcess([], returncode, stdout, "")


def router(table: list[tuple[str, subprocess.CompletedProcess]]):
    """subprocess.run stand-in: the first entry whose key is in the joined command line answers."""
    calls: list[list[str]] = []

    def fake(command, **kwargs):  # noqa: ANN001
        calls.append(list(command))
        line = " ".join(command)
        for key, answer in table:
            if key in line:
                return answer
        return done()
    fake.calls = calls  # type: ignore[attr-defined]
    return fake


class AliasTests(unittest.TestCase):
    def test_default_and_custom_alias(self) -> None:
        self.assertEqual(rq.alias_from_env({}), "shadow-quarantine")
        self.assertEqual(rq.alias_from_env({"SHADOW_QUARANTINE_HOST": "lab-2"}), "lab-2")

    def test_addresses_users_and_options_are_refused(self) -> None:
        for bad in ("198.51.100.7", "203.0.113.9", "::1", "1234", "root@lab", "user@10.0.0.1", "-oProxyCommand=x",
                    "a b", "lab;ls", "", "lab/../x", "$(id)"):
            with self.subTest(bad=bad), self.assertRaises(rq.Refused):
                rq.alias_from_env({"SHADOW_QUARANTINE_HOST": bad})


class ResolveTests(unittest.TestCase):
    def test_unconfigured_alias_is_reported(self) -> None:
        with mock.patch.object(rq.subprocess, "run", router([("-G", done("hostname shadow-quarantine\nport 22\n"))])):
            with self.assertRaises(rq.NotConfigured):
                rq.resolve_alias("shadow-quarantine")
        with mock.patch.object(rq.subprocess, "run", router([("-G", done("", 255))])):
            with self.assertRaises(rq.NotConfigured):
                rq.resolve_alias("shadow-quarantine")

    def test_configured_alias_resolves_without_connecting(self) -> None:
        fake = router([("-G", done(SSH_G_OK))])
        with mock.patch.object(rq.subprocess, "run", fake):
            self.assertEqual(rq.resolve_alias("lab")["hostname"], "vault.example.test")
        self.assertEqual(fake.calls, [["ssh", "-G", "lab"]], "resolving must not open a connection")

    def test_this_machine_is_never_a_quarantine(self) -> None:
        for local in ("localhost", "127.0.0.1", "::1", socket.gethostname()):
            with self.subTest(local=local), self.assertRaises(rq.Refused):
                rq.refuse_local_host(local)
        rq.refuse_local_host("vault.example.test")


class CheckTests(unittest.TestCase):
    def test_key_login_only_and_no_address_in_output(self) -> None:
        fake = router([("-G", done("hostname 203.0.113.9\nport 2222\n")), ("uname", done("vault\nLinux 6.8\n"))])
        with mock.patch.object(rq.subprocess, "run", fake), mock.patch("sys.stdout", new_callable=io.StringIO) as out:
            self.assertEqual(rq.check("lab"), 0)
        probe = next(call for call in fake.calls if "uname -sr" in " ".join(call))
        self.assertIn("BatchMode=yes", probe)
        self.assertIn("PasswordAuthentication=no", probe)
        self.assertNotIn("203.0.113.9", out.getvalue(), "the address must not be echoed")

    def test_login_failure_is_reported_not_retried_with_a_password(self) -> None:
        fake = router([("-G", done(SSH_G_OK)), ("uname", done("", 255))])
        with mock.patch.object(rq.subprocess, "run", fake), mock.patch("sys.stderr", new_callable=io.StringIO):
            self.assertEqual(rq.check("lab"), rq.EXIT_UNREACHABLE)
        self.assertEqual(sum("uname" in " ".join(call) for call in fake.calls), 1)

    def test_remote_that_is_this_machine_is_refused(self) -> None:
        fake = router([("-G", done(SSH_G_OK)), ("uname", done(socket.gethostname() + "\nLinux\n"))])
        with mock.patch.object(rq.subprocess, "run", fake), self.assertRaises(rq.Refused):
            rq.check("lab")


class InputValidationTests(unittest.TestCase):
    def test_run_ids(self) -> None:
        self.assertEqual(rq.run_dir(RUN), f"/var/tmp/shadow-quarantine/{RUN}")
        for bad in ("../etc", "20261206120000-zzzzzz", "x", "", RUN + "/..", RUN + ";id"):
            with self.subTest(bad=bad), self.assertRaises(rq.Refused):
                rq.run_dir(bad)

    def test_report_paths(self) -> None:
        self.assertEqual(rq.safe_relative("report/summary.txt"), "report/summary.txt")
        for bad in ("../x", "/etc/passwd", "a b", "a;b", "$(id)", "a/../../b", "", "a//b", "-rf"):
            with self.subTest(bad=bad):
                if bad == "-rf":
                    self.assertEqual(rq.safe_relative(bad), bad)  # plain name; the remote command passes it after '--'
                else:
                    with self.assertRaises(rq.Refused):
                        rq.safe_relative(bad)


class RunFetchCleanupTests(unittest.TestCase):
    def setUp(self) -> None:
        patcher = mock.patch.object(rq, "ensure_remote", return_value={"hostname": "vault.example.test"})
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_run_quotes_the_command_and_bounds_it(self) -> None:
        fake = router([("bash -c", done("", 7))])
        with mock.patch.object(rq.subprocess, "run", fake):
            status = rq.run_remote("lab", RUN, ["python", "-c", "print('a; b')"], 60)
        self.assertEqual(status, 7, "the remote exit status is passed through")
        remote = fake.calls[0][-1]
        self.assertTrue(remote.startswith(
            f"cd -- /var/tmp/shadow-quarantine/{RUN} && cores=$(( $(nproc) * 80 / 100 )) && cores=$(( cores > 0 ? cores : 1 )) && "
            "SHADOW_REMOTE_QUARANTINE=1 nice -n 10 taskset -c 0-$((cores - 1)) timeout 60 bash -c "), remote)
        self.assertIn("BatchMode=yes", fake.calls[0])
        for bad_timeout in (0, 3601):
            with self.assertRaises(rq.Refused):
                rq.run_remote("lab", RUN, ["true"], bad_timeout)
        with self.assertRaises(rq.Refused):
            rq.run_remote("lab", RUN, [], 60)

    def test_fetch_never_overwrites_and_caps_size(self) -> None:
        with tempfile.TemporaryDirectory() as work:
            existing = Path(work) / "report.txt"
            existing.write_text("mine", encoding="utf-8")
            fake = router([("head -c", done(b"data"))])
            with mock.patch.object(rq.subprocess, "run", fake), self.assertRaises(rq.Refused):
                rq.fetch("lab", RUN, "report/a.txt", existing)
            self.assertEqual(fake.calls, [], "no ssh call is made when the destination exists")
            self.assertEqual(existing.read_text(encoding="utf-8"), "mine")

            raced = Path(work) / "raced.txt"

            def appears_during_fetch(command, **kwargs):  # noqa: ANN001
                raced.write_text("created meanwhile", encoding="utf-8")
                return done(b"remote data")
            with mock.patch.object(rq.subprocess, "run", appears_during_fetch), self.assertRaises(rq.Refused):
                rq.fetch("lab", RUN, "report/a.txt", raced)
            self.assertEqual(raced.read_text(encoding="utf-8"), "created meanwhile", "a file that appears mid-fetch is not overwritten")

            target = Path(work) / "new.txt"
            with mock.patch.object(rq.subprocess, "run", router([("head -c", done(b"\x00" * (rq.MAX_FETCH_BYTES + 1)))])):
                with self.assertRaises(rq.Refused):
                    rq.fetch("lab", RUN, "report/a.txt", target)
            self.assertFalse(target.exists())

            with mock.patch.object(rq.subprocess, "run", router([("head -c", done(b"report body"))])), \
                    mock.patch("sys.stdout", new_callable=io.StringIO):
                self.assertEqual(rq.fetch("lab", RUN, "report/a.txt", target), 0)
            self.assertEqual(target.read_bytes(), b"report body")

    def test_cleanup_lists_first_needs_yes_and_only_moves_the_run_folder_to_trash(self) -> None:
        fake = router([("ls -la", done("total 0\n"))])
        with mock.patch.object(rq.subprocess, "run", fake), mock.patch("sys.stdout", new_callable=io.StringIO):
            with self.assertRaises(rq.Refused):
                rq.cleanup("lab", RUN, False)
        self.assertFalse(any(" mv " in call[-1] for call in fake.calls), "nothing is moved without --yes")
        fake = router([("ls -la", done("total 0\n"))])
        with mock.patch.object(rq.subprocess, "run", fake), mock.patch("sys.stdout", new_callable=io.StringIO):
            rq.cleanup("lab", RUN, True)
        commands = [call[-1] for call in fake.calls]
        self.assertFalse(any(re.search(r"\brm\b|\bfind\b|-delete", command) for command in commands), "cleanup never deletes")
        moved = [command for command in commands if " mv " in command]
        self.assertEqual(moved, [f"mkdir -p -- /var/tmp/shadow-quarantine/.trash && mv -n -- "
                                 f"/var/tmp/shadow-quarantine/{RUN} /var/tmp/shadow-quarantine/.trash/{RUN}"])
        fake = router([])
        with mock.patch.object(rq.subprocess, "run", fake), self.assertRaises(rq.Refused):
            rq.cleanup("lab", "../..", True)
        self.assertEqual(fake.calls, [], "an invalid run id is refused before any ssh call")


class CloneAndPullTextTests(unittest.TestCase):
    def setUp(self) -> None:
        patcher = mock.patch.object(rq, "ensure_remote", return_value={"hostname": "vault.example.test"})
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_clone_only_takes_plain_https_urls_and_runs_on_the_remote(self) -> None:
        for bad in ("http://github.com/a/b", "git@github.com:a/b.git", "https://user:pw@github.com/a/b", "https://github.com:22/a/b",
                    "--upload-pack=x", "https://github.com/a/b?x=1", "file:///etc", "https://-x.com/a", "https://github.com/a b"):
            with self.subTest(bad=bad):
                fake = router([])
                with mock.patch.object(rq.subprocess, "run", fake), self.assertRaises(rq.Refused):
                    rq.clone("lab", bad, 60)
                self.assertEqual(fake.calls, [])
        fake = router([])
        out = io.StringIO()
        with mock.patch.object(rq.subprocess, "run", fake), mock.patch("sys.stdout", out):
            self.assertEqual(rq.clone("lab", "https://github.com/a/b", 90), 0)
        command = fake.calls[0][-1]
        self.assertIn("git -c core.hooksPath=/dev/null", command)
        self.assertIn("clone --depth 1 --no-tags -- https://github.com/a/b /var/tmp/shadow-quarantine/", command)
        self.assertRegex(out.getvalue().strip(), r"^[0-9]{14}-[0-9a-f]{6}$")
        with self.assertRaises(rq.Refused):
            rq.clone("lab", "https://github.com/a/b", 0)

    def test_pull_text_extracts_only_data_into_a_new_folder(self) -> None:
        archive = io.BytesIO()
        with tarfile.open(fileobj=archive, mode="w") as tar:
            for name, body in (("./README.md", b"# hi"), ("./sub/LICENSE", b"MIT")):
                info = tarfile.TarInfo(name)
                info.size = len(body)
                tar.addfile(info, io.BytesIO(body))
            evil = tarfile.TarInfo("../escape.md")
            evil.size = 1
            tar.addfile(evil, io.BytesIO(b"x"))
        with tempfile.TemporaryDirectory() as work:
            target = Path(work) / "pulled"
            fake = router([("find .", done(archive.getvalue()))])
            with mock.patch.object(rq.subprocess, "run", fake), mock.patch("sys.stdout", io.StringIO()):
                with self.assertRaises(tarfile.FilterError):
                    rq.pull_text("lab", RUN, "repo", target)
            self.assertFalse((Path(work) / "escape.md").exists(), "a path traversal member is never written")
            good = io.BytesIO()
            with tarfile.open(fileobj=good, mode="w") as tar:
                info = tarfile.TarInfo("./README.md")
                info.size = 4
                tar.addfile(info, io.BytesIO(b"# hi"))
            target2 = Path(work) / "pulled2"
            fake = router([("find .", done(good.getvalue()))])
            with mock.patch.object(rq.subprocess, "run", fake), mock.patch("sys.stdout", io.StringIO()):
                self.assertEqual(rq.pull_text("lab", RUN, "repo", target2), 0)
            self.assertEqual((target2 / "README.md").read_bytes(), b"# hi")
            self.assertIn("-iname '*.md'", fake.calls[0][-1])
            self.assertNotIn("-delete", fake.calls[0][-1])
            with self.assertRaises(rq.Refused):  # never writes into an existing folder
                rq.pull_text("lab", RUN, "repo", target2)
            with self.assertRaises(rq.Refused):
                rq.pull_text("lab", RUN, "../x", Path(work) / "p3")


class StageTests(unittest.TestCase):
    class Pipe(io.BytesIO):
        def close(self) -> None:  # keep the buffer readable after tarfile/stage close it
            self.closed_by_caller = True

    def test_missing_source_and_oversize_are_refused_before_any_ssh_call(self) -> None:
        with mock.patch.object(rq, "ensure_remote") as ensure, mock.patch.object(rq.subprocess, "Popen") as popen:
            with self.assertRaises(rq.Refused):
                rq.stage("lab", Path("definitely-missing-folder"))
            with tempfile.TemporaryDirectory() as work, mock.patch.object(rq, "tree_size", return_value=rq.MAX_STAGE_BYTES + 1):
                with self.assertRaises(rq.Refused):
                    rq.stage("lab", Path(work))
            ensure.assert_not_called()
            popen.assert_not_called()

    def test_stage_streams_a_tar_to_the_remote_and_writes_nothing_locally(self) -> None:
        pipe = self.Pipe()
        process = mock.Mock(stdin=pipe)
        process.wait.return_value = 0
        with tempfile.TemporaryDirectory() as work:
            (Path(work) / "skill").mkdir()
            (Path(work) / "skill" / "SKILL.md").write_text("untrusted", encoding="utf-8")
            before = sorted(p.name for p in Path(work).rglob("*"))
            with mock.patch.object(rq, "ensure_remote"), mock.patch.object(rq.subprocess, "Popen", return_value=process) as popen, \
                    mock.patch("sys.stdout", new_callable=io.StringIO) as out:
                self.assertEqual(rq.stage("lab", Path(work) / "skill"), 0)
            self.assertEqual(sorted(p.name for p in Path(work).rglob("*")), before, "staging leaves the local tree untouched")
        command = popen.call_args.args[0]
        self.assertEqual(command[:1], ["ssh"])
        self.assertIn("BatchMode=yes", command)
        self.assertIn("--no-same-owner", command[-1])
        self.assertRegex(out.getvalue().strip(), rq.RUN_RE.pattern)
        self.assertGreater(len(pipe.getvalue()), 0, "the archive was streamed")


class MainTests(unittest.TestCase):
    def test_unconfigured_alias_exits_3_and_says_to_continue_locally(self) -> None:
        with mock.patch.dict("os.environ", {}, clear=False), \
                mock.patch.object(rq.subprocess, "run", router([("-G", done("hostname shadow-quarantine\n"))])), \
                mock.patch("sys.stderr", new_callable=io.StringIO) as err:
            self.assertEqual(rq.main(["check"]), rq.EXIT_NOT_CONFIGURED)
        self.assertIn("optional: continue on this machine", err.getvalue())
        self.assertIn("do not ask the user to set it up", err.getvalue())
        self.assertNotIn("do not fall back", err.getvalue())

    def test_the_rules_keep_the_remote_host_optional(self) -> None:
        root = SCRIPTS.parent
        rule = next(line for line in (root / "GLOBAL.md").read_text(encoding="utf-8").splitlines() if line.startswith("29. "))
        policy = (root / "reference" / "REMOTE-QUARANTINE-POLICY.md").read_text(encoding="utf-8")
        self.assertIn("Remote Quarantine Is Optional", rule)
        self.assertIn("over SSH is optional", policy)
        for text in (rule, policy):
            self.assertNotRegex(text, r"MUST run over SSH|stop and ask the (?:user|Monarch)|never on this machine")

    def test_an_address_in_the_environment_exits_5(self) -> None:
        with mock.patch.dict("os.environ", {"SHADOW_QUARANTINE_HOST": "203.0.113.9"}), \
                mock.patch("sys.stderr", new_callable=io.StringIO):
            self.assertEqual(rq.main(["check"]), rq.EXIT_REFUSED)

    def test_the_script_holds_no_address_user_or_secret(self) -> None:
        source = (SCRIPTS / "remote_quarantine.py").read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"\b\d{1,3}(?:\.\d{1,3}){3}\b", source), "no IPv4 literal")
        self.assertIsNone(re.search(r"(?i)root@|password\s*=|passwd|sshpass|--password", source.split('"""', 2)[2]))


if __name__ == "__main__":
    unittest.main()

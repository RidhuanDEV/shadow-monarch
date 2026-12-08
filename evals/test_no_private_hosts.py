r"""An open-source repo must not ship a private server's address or credentials.

The quarantine host is reached through an alias in each user's own `~/.ssh/config`
(`reference/REMOTE-QUARANTINE-POLICY.md`). Fails when a tracked text file contains `user@<public IPv4>`
(for example `root@203.0.114.5`) or a pasted `Password: <long token>`. Loopback, private LAN and documentation
addresses (192.0.2.x, 198.51.100.x, 203.0.113.x) are allowed.
"""

from __future__ import annotations

import ipaddress
from pathlib import Path
import re
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
USER_AT_IP = re.compile(r"(?<![\w.+-])[A-Za-z_][\w.-]*@(?P<ip>\d{1,3}(?:\.\d{1,3}){3})(?![\w.])")
PASTED_PASSWORD = re.compile(r"(?i)\b(?:password|passwd|kata sandi)\b[ \t]*[:=][ \t]*`?(?P<token>[A-Za-z0-9+/=_-]{14,})`?[ \t]*$", re.M)
DOC_RANGES = [ipaddress.ip_network(n) for n in ("192.0.2.0/24", "198.51.100.0/24", "203.0.113.0/24")]
SELF = Path(__file__).resolve()
TEXT_SUFFIXES = {".md", ".json", ".py", ".txt", ".ps1", ".sh", ".mjs", ".js", ".ts", ".yml", ".yaml", ".toml", ".cfg", ".ini", ".env"}


def public_hosts(text: str) -> list[str]:
    found = []
    for match in USER_AT_IP.finditer(text):
        try:
            address = ipaddress.ip_address(match["ip"])
        except ValueError:
            continue  # not a real address, e.g. 111.222.333.44444
        if address.is_global and not any(address in network for network in DOC_RANGES):
            found.append(match[0])
    return found


def pasted_passwords(text: str) -> list[str]:
    hits = []
    for match in PASTED_PASSWORD.finditer(text):
        token = match["token"]
        # A real secret mixes letters and digits; prose and placeholders ("your-password-here") do not.
        if re.search(r"[A-Za-z]", token) and re.search(r"\d", token) and not re.search(r"(?i)example|placeholder|changeme|your|xxxx", token):
            hits.append(match[0].strip())
    return hits


def tracked_text_files() -> list[Path]:
    names = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT,
                           capture_output=True, text=True, check=True).stdout.splitlines()
    return [ROOT / name for name in names if Path(name).suffix.lower() in TEXT_SUFFIXES and (ROOT / name).is_file()]


class NoPrivateHostTests(unittest.TestCase):
    def test_detector_probes(self) -> None:
        recall_hosts = ["root@203.0.114.5", "ssh deploy@8.8.4.4 uptime", "ubuntu@52.1.2.3"]
        precision_hosts = ["postgres:pw@127.0.0.1:5432", "root@192.168.1.10", "git@10.0.0.4", "user@203.0.113.9",
                           "user@198.51.100.7", "email@111.222.333.44444", "v8@10.2.154.26-node.26", "name@example.com"]
        for sample in recall_hosts:
            with self.subTest(recall=sample):
                self.assertTrue(public_hosts(sample), sample)
        for sample in precision_hosts:
            with self.subTest(precision=sample):
                self.assertEqual(public_hosts(sample), [], sample)
        for sample in ("Password: Ab3dEf9hIj2kLm5n", "password = `Zx81Qw93Er45Ty67`", "Kata sandi: Ab3dEf9hIj2kLm5n"):
            with self.subTest(recall=sample):
                self.assertTrue(pasted_passwords(sample), sample)
        for sample in ("Password: your-password-here", "password: changeme12345678", "Password: required",
                       "password = os.environ['DB_PASSWORD']", "Password:\n  Abcdefghijklmnop"):
            with self.subTest(precision=sample):
                self.assertEqual(pasted_passwords(sample), [], sample)

    def test_repo_does_not_contain_this_machines_quarantine_host(self) -> None:
        """The real address is read from the runner's own ~/.ssh/config at run time; it is never stored in the repo."""
        try:
            result = subprocess.run(["ssh", "-G", "shadow-quarantine"], capture_output=True, text=True, timeout=20)
        except (FileNotFoundError, subprocess.TimeoutExpired):
            self.skipTest("ssh is not available")
        host = next((line.split(None, 1)[1].strip() for line in result.stdout.splitlines() if line.lower().startswith("hostname ")), "")
        if result.returncode != 0 or not host or host.lower() == "shadow-quarantine":
            self.skipTest("the shadow-quarantine alias is not configured on this machine")
        pattern = re.compile(r"(?<![\w.])" + re.escape(host) + r"(?![\w])")
        offenders = []
        for path in tracked_text_files():
            if path.resolve() == SELF:
                continue
            try:
                if pattern.search(path.read_text(encoding="utf-8")):
                    offenders.append(path.relative_to(ROOT).as_posix())
            except UnicodeDecodeError:
                continue
        self.assertEqual(offenders, [], "the private quarantine host appears in tracked files (value not shown)")

    def test_repo_contains_no_private_host_or_pasted_password(self) -> None:
        offenders: list[str] = []
        for path in tracked_text_files():
            if path.resolve() == SELF:
                continue  # the probes above are synthetic
            try:
                text = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            for hit in public_hosts(text) + pasted_passwords(text):
                offenders.append(f"{path.relative_to(ROOT).as_posix()}: {hit.split()[0][:3]}... (redacted)")
        self.assertEqual(offenders, [], "\n".join(offenders[:20]))


if __name__ == "__main__":
    unittest.main()

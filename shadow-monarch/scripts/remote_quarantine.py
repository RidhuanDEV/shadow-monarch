#!/usr/bin/env python3
"""Optional: run quarantine, risky tests and their verification on a private remote host over SSH.

The remote host is an extra, not a requirement: when `check` does not exit 0, agents continue on this machine with
the local safeguards in reference/REMOTE-QUARANTINE-POLICY.md. When it is used, untrusted code is staged, run and
verified on a host you name by an *alias* in your own `~/.ssh/config`. The script never sees an address, a user
name, a password or a key:

  * the host is an alias only (default `shadow-quarantine`, or `$SHADOW_QUARANTINE_HOST`); addresses, `user@host`
    and option-like values are refused;
  * every call uses `BatchMode=yes` and `PasswordAuthentication=no`, so it cannot prompt for or send a password;
  * nothing staged is ever executed, extracted or deleted locally, and a fetched report never overwrites a file.

Commands: check | stage SRC | clone URL | run RUN_ID -- CMD... | fetch RUN_ID PATH DEST |
          pull-text RUN_ID DIR DEST | cleanup RUN_ID [--yes]   (cleanup moves to .trash; nothing is ever deleted)
Exit codes: 0 ok, 2 usage, 3 alias not configured (optional: continue locally), 4 host unreachable or key rejected,
5 refused by a safety rule, other = the remote command's own exit status (run).
"""

from __future__ import annotations

import argparse
import datetime as dt
import io
import ipaddress
import os
from pathlib import Path, PurePosixPath
import re
import secrets
import shlex
import socket
import subprocess
import sys
import tarfile

DEFAULT_ALIAS = "shadow-quarantine"
ENV_ALIAS = "SHADOW_QUARANTINE_HOST"
REMOTE_BASE = "/var/tmp/shadow-quarantine"
ALIAS_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
RUN_RE = re.compile(r"[0-9]{14}-[0-9a-f]{6}")
REL_RE = re.compile(r"[A-Za-z0-9._@+=,-]+(?:/[A-Za-z0-9._@+=,-]+)*")
MAX_STAGE_BYTES = 200 * 1024 * 1024
MAX_FETCH_BYTES = 5 * 1024 * 1024
MAX_PULL_BYTES = 20 * 1024 * 1024
REMOTE_MARKER = "SHADOW_REMOTE_QUARANTINE=1"
# Work on the host may use at most this share of its cores, at low priority, so anything else running there wins.
CPU_PERCENT = 80
CPU_LIMIT = f"cores=$(( $(nproc) * {CPU_PERCENT} / 100 )) && cores=$(( cores > 0 ? cores : 1 ))"
LIMITED = "nice -n 10 taskset -c 0-$((cores - 1))"  # children inherit it; containers started by Docker do not
URL_RE = re.compile(r"https://[A-Za-z0-9][A-Za-z0-9.-]*/[A-Za-z0-9._~/+-]+")
TEXT_PATTERNS = ("*.md", "LICENSE*", "LICENCE*", "COPYING*")
EXIT_NOT_CONFIGURED, EXIT_UNREACHABLE, EXIT_REFUSED = 3, 4, 5
LOCAL_HINT = ("The remote host is optional: continue on this machine with the local safeguards in "
              "reference/REMOTE-QUARANTINE-POLICY.md and do not ask the user to set it up.")
SSH_OPTIONS = [
    "-o", "BatchMode=yes", "-o", "PasswordAuthentication=no", "-o", "ConnectTimeout=15",
    "-o", "ServerAliveInterval=30", "-o", "ServerAliveCountMax=4",
]


class Refused(Exception):
    """A safety rule stopped the request; nothing was run or written."""


class NotConfigured(Exception):
    """The ssh alias does not exist on this machine. The host is optional, so callers continue locally."""


def alias_from_env(environ: dict[str, str] | None = None) -> str:
    value = (environ if environ is not None else os.environ).get(ENV_ALIAS, DEFAULT_ALIAS).strip()
    if not ALIAS_RE.fullmatch(value):
        raise Refused("the quarantine host must be an alias from your ~/.ssh/config: letters, digits, '.', '_' or '-'")
    if re.fullmatch(r"[0-9.]+", value):  # IPv6 is already excluded by ALIAS_RE (no ':')
        raise Refused("an IP address is not an alias; put the address in ~/.ssh/config and use its Host name here")
    return value


def _ssh(alias: str, remote_command: str, **kwargs) -> subprocess.CompletedProcess:
    return subprocess.run(["ssh", *SSH_OPTIONS, alias, remote_command], **kwargs)


def resolve_alias(alias: str) -> dict[str, str]:
    """Read the alias from the local ssh configuration. No connection is made."""
    result = subprocess.run(["ssh", "-G", alias], capture_output=True, text=True, timeout=20)
    config: dict[str, str] = {}
    for line in result.stdout.splitlines():
        key, _, value = line.partition(" ")
        config.setdefault(key.lower(), value.strip())
    if result.returncode != 0 or not config.get("hostname") or config["hostname"].lower() == alias.lower():
        raise NotConfigured(f"ssh alias '{alias}' is not defined in ~/.ssh/config")
    return config


def refuse_local_host(hostname: str) -> None:
    lowered = hostname.lower()
    if lowered in {"localhost", "localhost.localdomain", socket.gethostname().lower()}:
        raise Refused("that alias points at this machine; a quarantine must be a different host")
    try:
        if ipaddress.ip_address(hostname).is_loopback:
            raise Refused("that alias points at this machine; a quarantine must be a different host")
    except ValueError:
        pass


def ensure_remote(alias: str) -> dict[str, str]:
    config = resolve_alias(alias)
    refuse_local_host(config["hostname"])
    return config


def check(alias: str) -> int:
    config = ensure_remote(alias)
    probe = _ssh(alias, "hostname; uname -sr", capture_output=True, text=True, timeout=45)
    if probe.returncode != 0:
        print(f"unreachable: could not log in to '{alias}' with a key. {LOCAL_HINT}", file=sys.stderr)
        return EXIT_UNREACHABLE
    remote_name = (probe.stdout.splitlines() or [""])[0].strip().lower()
    if remote_name and remote_name == socket.gethostname().lower():
        raise Refused("the remote host reports the same name as this machine; a quarantine must be a different host")
    port = config.get("port", "22")
    print(f"ok: '{alias}' is a reachable remote host (port {port}, key login). Staging base: {REMOTE_BASE}")
    return 0


def new_run_id() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d%H%M%S") + "-" + secrets.token_hex(3)


def run_dir(run_id: str) -> str:
    if not RUN_RE.fullmatch(run_id):
        raise Refused("run id must look like 20261206120000-a1b2c3")
    return f"{REMOTE_BASE}/{run_id}"


def tree_size(path: Path) -> int:
    if path.is_file():
        return path.stat().st_size
    return sum(p.stat().st_size for p in path.rglob("*") if p.is_file() and not p.is_symlink())


def stage(alias: str, source: Path) -> int:
    source = source.resolve()
    if not source.exists():
        raise Refused(f"nothing to stage: {source} does not exist")
    if source.parent == source:
        raise Refused("refusing to stage a drive root")
    if tree_size(source) > MAX_STAGE_BYTES:
        raise Refused(f"{source} is larger than {MAX_STAGE_BYTES // (1024 * 1024)} MB; stage a smaller slice")
    ensure_remote(alias)
    run_id = new_run_id()
    directory = run_dir(run_id)
    command = f"mkdir -p -- {shlex.quote(directory)} && tar -xf - --no-same-owner -C {shlex.quote(directory)}"
    process = subprocess.Popen(["ssh", *SSH_OPTIONS, alias, command], stdin=subprocess.PIPE)
    assert process.stdin is not None
    # Streamed straight to the remote host: no archive is written to this machine, and nothing is extracted here.
    with tarfile.open(fileobj=process.stdin, mode="w|") as archive:
        archive.add(source, arcname="." if source.is_dir() else source.name)
    process.stdin.close()
    status = process.wait()
    if status != 0:
        print("staging failed; nothing was run", file=sys.stderr)
        return EXIT_UNREACHABLE
    print(run_id)
    return 0


def run_remote(alias: str, run_id: str, command: list[str], timeout: int) -> int:
    directory = run_dir(run_id)
    if not command:
        raise Refused("give the command to run after '--'")
    if not 1 <= timeout <= 3600:
        raise Refused("timeout must be between 1 and 3600 seconds")
    ensure_remote(alias)
    line = " ".join(shlex.quote(part) for part in command)
    # The marker tells the audit tools they are running on the quarantine host, not on the machine that holds your files.
    remote = f"cd -- {shlex.quote(directory)} && {CPU_LIMIT} && {REMOTE_MARKER} {LIMITED} timeout {timeout} bash -c {shlex.quote(line)}"
    return _ssh(alias, remote).returncode


def clone(alias: str, url: str, timeout: int) -> int:
    """`git clone --depth 1` an untrusted repository on the REMOTE host into a new run folder; prints the run id."""
    if not URL_RE.fullmatch(url):
        raise Refused("clone only takes a plain https URL (no credentials, port, query or options)")
    if not 1 <= timeout <= 1800:
        raise Refused("timeout must be between 1 and 1800 seconds")
    ensure_remote(alias)
    run_id = new_run_id()
    directory = run_dir(run_id)
    command = (f"mkdir -p -- {shlex.quote(directory)} && {CPU_LIMIT} && GIT_TERMINAL_PROMPT=0 {LIMITED} timeout {timeout} "
               f"git -c core.hooksPath=/dev/null -c protocol.file.allow=never clone --depth 1 --no-tags -- "
               f"{shlex.quote(url)} {shlex.quote(directory + '/repo')}")
    if _ssh(alias, command).returncode != 0:
        print("clone failed on the remote host; nothing was fetched here", file=sys.stderr)
        return EXIT_UNREACHABLE
    print(run_id)
    return 0


def pull_text(alias: str, run_id: str, relative: str, destination: Path) -> int:
    """Copy only Markdown and licence files (T1 text) from a remote folder into a NEW local folder, as data."""
    directory = run_dir(run_id)
    folder = safe_relative(relative)
    if destination.exists() or destination.is_symlink():
        raise Refused(f"{destination} already exists; pull-text never writes into an existing folder")
    if not destination.parent.is_dir():
        raise Refused(f"{destination.parent} does not exist")
    if not hasattr(tarfile, "data_filter"):
        raise Refused("this Python cannot extract archives safely (needs tarfile data filter, Python 3.12+)")
    ensure_remote(alias)
    names = " -o ".join(f"-iname {shlex.quote(pattern)}" for pattern in TEXT_PATTERNS)
    remote = (f"cd -- {shlex.quote(directory + '/' + folder)} && find . -type f -not -path './.git/*' \\( {names} \\) -print0 "
              f"| tar -cf - --null -T - | head -c {MAX_PULL_BYTES + 1}")
    result = _ssh(alias, remote, capture_output=True, timeout=300)
    if result.returncode != 0 or not result.stdout:
        print("pull-text failed: the folder does not exist, has no text files, or the host is unreachable", file=sys.stderr)
        return EXIT_UNREACHABLE
    if len(result.stdout) > MAX_PULL_BYTES:
        raise Refused(f"text files exceed {MAX_PULL_BYTES // (1024 * 1024)} MB; narrow the folder on the remote host first")
    destination.mkdir()
    with tarfile.open(fileobj=io.BytesIO(result.stdout), mode="r:") as archive:
        archive.extractall(destination, filter="data")  # rejects absolute paths, '..', links and special files
    print(f"saved {sum(1 for p in destination.rglob('*') if p.is_file())} text files to {destination} (data only; nothing was executed)")
    return 0


def safe_relative(path: str) -> str:
    pure = PurePosixPath(path)
    if pure.is_absolute() or ".." in pure.parts or not REL_RE.fullmatch(path):
        raise Refused("report path must be relative, without '..' and with plain characters only")
    return path


def fetch(alias: str, run_id: str, path: str, destination: Path) -> int:
    directory = run_dir(run_id)
    relative = safe_relative(path)
    if destination.exists() or destination.is_symlink():
        raise Refused(f"{destination} already exists; a fetch never overwrites a file")
    if not destination.parent.is_dir():
        raise Refused(f"{destination.parent} does not exist")
    ensure_remote(alias)
    remote = f"head -c {MAX_FETCH_BYTES + 1} -- {shlex.quote(directory + '/' + relative)}"
    result = _ssh(alias, remote, capture_output=True, timeout=120)
    if result.returncode != 0:
        print("fetch failed: the file does not exist or the host is unreachable", file=sys.stderr)
        return EXIT_UNREACHABLE
    if len(result.stdout) > MAX_FETCH_BYTES:
        raise Refused(f"report is larger than {MAX_FETCH_BYTES // (1024 * 1024)} MB; summarise it on the remote host first")
    try:
        with open(destination, "xb") as handle:  # "x": fail rather than overwrite, even if the file appeared meanwhile
            handle.write(result.stdout)
    except FileExistsError:
        raise Refused(f"{destination} appeared while fetching; a fetch never overwrites a file") from None
    print(f"saved {len(result.stdout)} bytes to {destination} (data only; it was not executed)")
    return 0


def cleanup(alias: str, run_id: str, confirmed: bool) -> int:
    """Retire one staging folder on the REMOTE host by MOVING it to `.trash`; nothing is ever deleted.

    The folder is listed first and the move needs --yes. A moved folder stays recoverable (`mv` it back) and is
    left for the host's own temp-file reaper, so this tool never runs a recursive delete anywhere.
    """
    directory = run_dir(run_id)
    ensure_remote(alias)
    listing = _ssh(alias, f"ls -la -- {shlex.quote(directory)}", capture_output=True, text=True, timeout=60)
    sys.stdout.write(listing.stdout)
    if not confirmed:
        raise Refused("this would move the remote staging folder listed above to .trash; repeat with --yes to confirm")
    if listing.returncode != 0:
        print("nothing to retire: that run does not exist on the remote host")
        return 0
    trash = f"{REMOTE_BASE}/.trash"
    command = f"mkdir -p -- {shlex.quote(trash)} && mv -n -- {shlex.quote(directory)} {shlex.quote(trash + '/' + run_id)}"
    return _ssh(alias, command, timeout=120).returncode


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("check", help="verify the alias resolves to a different, reachable host (key login)")
    p_stage = sub.add_parser("stage", help="stream a local file or folder to a new remote run folder; prints the run id")
    p_stage.add_argument("source", type=Path)
    p_run = sub.add_parser("run", help="run a command inside a run folder on the remote host")
    p_run.add_argument("run_id")
    p_run.add_argument("--timeout", type=int, default=600)
    p_run.add_argument("argv", nargs=argparse.REMAINDER)
    p_fetch = sub.add_parser("fetch", help="copy one small report file back as data; never overwrites")
    p_fetch.add_argument("run_id")
    p_fetch.add_argument("path")
    p_fetch.add_argument("destination", type=Path)
    p_clone = sub.add_parser("clone", help="git clone --depth 1 an untrusted https repository on the remote host; prints the run id")
    p_clone.add_argument("url")
    p_clone.add_argument("--timeout", type=int, default=300)
    p_pull = sub.add_parser("pull-text", help="copy only .md and licence files from a remote folder into a NEW local folder")
    p_pull.add_argument("run_id")
    p_pull.add_argument("path", help="folder inside the run, e.g. repo")
    p_pull.add_argument("destination", type=Path)
    p_clean = sub.add_parser("cleanup", help="move one remote run folder to .trash (lists it first; needs --yes; never deletes)")
    p_clean.add_argument("run_id")
    p_clean.add_argument("--yes", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        alias = alias_from_env()
        if args.command == "check":
            return check(alias)
        if args.command == "stage":
            return stage(alias, args.source)
        if args.command == "run":
            command = args.argv[1:] if args.argv[:1] == ["--"] else args.argv
            return run_remote(alias, args.run_id, command, args.timeout)
        if args.command == "fetch":
            return fetch(alias, args.run_id, args.path, args.destination)
        if args.command == "clone":
            return clone(alias, args.url, args.timeout)
        if args.command == "pull-text":
            return pull_text(alias, args.run_id, args.path, args.destination)
        return cleanup(alias, args.run_id, args.yes)
    except NotConfigured as error:
        print(f"not configured: {error}. {LOCAL_HINT}", file=sys.stderr)
        return EXIT_NOT_CONFIGURED
    except Refused as error:
        print(f"refused: {error}", file=sys.stderr)
        return EXIT_REFUSED
    except (subprocess.TimeoutExpired, FileNotFoundError) as error:
        print(f"unreachable: {error.__class__.__name__}: is ssh installed and the host up? {LOCAL_HINT}", file=sys.stderr)
        return EXIT_UNREACHABLE


if __name__ == "__main__":
    sys.exit(main())

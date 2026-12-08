"""Claude Code PreToolUse hook: enforce the Shadow Army's hard rules on shell commands.

It reads the hook JSON from stdin. For a Bash or PowerShell call whose command publishes,
destroys or escapes scope, it prints a PreToolUse decision:

* "ask": the user must confirm. Used for git commit/push/merge/rebase/reset --hard/clean,
  global installs, infrastructure destroys, destructive SQL and blanket process kills. These need
  the Monarch's explicit approval, which the prompt collects.
* "deny": never allowed. Used for piping a downloaded script into a shell and for EVERY recursive
  delete, whatever its target: `rm -r/-rf`, `rmdir`/`rd /s`, `del /s`, `Remove-Item -Recurse`,
  `find -delete`, `rsync --delete`, `robocopy /mir|/purge`, `shutil.rmtree`/`rimraf` run from a
  script, and the same commands hidden behind `ssh`, `sudo` or `bash -c`. Targets built from a
  variable (`"$X/dir"`) are covered too: the hook cannot know the variable is empty (that is how
  `/c` gets wiped). Move to a quarantine or trash folder, or ask the user to delete by hand.

Every other command produces no output, so the normal permission flow applies. Malformed
input also produces no output: the hook never approves anything by itself.

Activate it in settings.json (see docs/claude-code-hooks.example.json); it is not enabled by
installing the skill.
"""

from __future__ import annotations

import json
import re
import shlex
import sys

SEGMENT_SPLIT = re.compile(r"\s*(?:&&|\|\||;|\||\r?\n)\s*")
GIT_ASK = {
    "push": "publishes commits", "commit": "creates a commit", "merge": "merges branches",
    "rebase": "rewrites history", "cherry-pick": "rewrites history", "am": "applies patches as commits",
}
SQL_DESTRUCTIVE = re.compile(r"\b(?:DROP\s+(?:TABLE|DATABASE|SCHEMA)|TRUNCATE\s+TABLE?|DELETE\s+FROM\s+\w+\s*(?:;|$|'|\"))", re.IGNORECASE)
REMOTE_PIPE = re.compile(r"\b(?:curl|wget|iwr|Invoke-WebRequest|irm|Invoke-RestMethod)\b[^|]*\|\s*(?:sh|bash|zsh|iex|Invoke-Expression|python\d?|node)\b", re.IGNORECASE)
ROOT_DELETE = re.compile(r"\brm\s+-[a-z]*r[a-z]*f?[a-z]*\s+(?:/|~|\$HOME|/\*)(?:\s|$)", re.IGNORECASE)
_HOME = r"(?:~|\$home|\$\{home\}|%userprofile%|\$env:userprofile)"
_DRIVE = r"(?:/mnt/[a-z]|/[a-z]|[a-z]:)"  # Git Bash "/c", WSL "/mnt/c", Windows "c:"
_PROFILE = rf"(?:{_DRIVE}/users/[^/]+|/home/[^/]+|{_HOME})"
PROTECTED_TARGET = re.compile(
    rf"^(?:/\*?|{_HOME}|{_DRIVE})(?:/\*)?$"  # filesystem root, home, a whole drive
    rf"|^{_DRIVE}/(?:users|windows|programdata|program files(?: \(x86\))?)(?:/\*)?$"
    rf"|^/(?:etc|usr|var|bin|sbin|lib|boot|home|root|opt|srv|mnt|sys|proc)(?:/\*)?$"
    rf"|^{_PROFILE}(?:/\*)?$"  # a whole user profile
    rf"|^{_PROFILE}/(?:desktop|documents|downloads|pictures|videos|music|onedrive)(?:/\*)?$"
)
_CMD_FLAGS = {"/s", "/q", "/f", "/a", "/p"}
DELETE_HEADS = {"rm", "rmdir", "rd", "del", "erase", "remove-item", "ri"}


def _normalise_target(raw: str) -> str:
    path = raw.strip("\"'").replace("\\", "/")
    while "//" in path:
        path = path.replace("//", "/")
    return (path.rstrip("/") if len(path) > 1 else path).lower()


def _is_recursive_delete(segment: str) -> bool:
    """True when the segment is a delete command with a recursive flag, whatever its targets."""
    return _delete_parse(segment)[0]


def _recursive_delete_targets(segment: str) -> list[str]:
    """Targets of a recursive delete in one command segment (Windows paths keep their backslashes)."""
    recursive, targets = _delete_parse(segment)
    return targets if recursive else []


def _delete_parse(segment: str) -> tuple[bool, list[str]]:
    try:
        words = shlex.split(segment, posix=False)
    except ValueError:
        words = segment.split()
    if not words:
        return False, []
    head = words[0].strip("\"'").rsplit("/", 1)[-1].rsplit("\\", 1)[-1].lower().removesuffix(".exe")
    if head not in DELETE_HEADS:
        return False, []
    recursive, targets = False, []
    for word in words[1:]:
        bare = word.strip("\"'")
        low = bare.lower()
        if (head in {"rm", "rmdir"} and (re.fullmatch(r"-[a-z]*r[a-z]*", low) or low == "--recursive")) \
                or (head in {"remove-item", "ri"} and (low == "-r" or low.startswith("-rec"))) \
                or (head in {"rd", "rmdir", "del", "erase"} and low == "/s"):
            recursive = True
        elif low.startswith("-") or low in _CMD_FLAGS:
            continue
        else:
            targets.append(bare)
    return recursive, targets


def _protected_delete(command: str) -> str | None:
    """The first recursive-delete target that is a drive, a profile or a system folder, else None."""
    for segment in SEGMENT_SPLIT.split(command):
        for target in _recursive_delete_targets(segment):
            if PROTECTED_TARGET.fullmatch(_normalise_target(target)):
                return target
    return None


WRAPPER_HEADS = {"ssh", "sudo", "doas", "bash", "sh", "zsh", "dash", "ksh", "xargs", "env", "nohup", "timeout", "time",
                 "cmd", "powershell", "pwsh", "wsl", "start", "call"}
SCRIPT_HEADS = {"python", "python3", "py", "node", "perl", "ruby", "php"}
INNER_RECURSIVE_DELETE = re.compile(
    r"(?<![\w./-])(?:rm|rmdir)\s+(?:-\S+\s+)*(?:-[a-zA-Z]*[rR][a-zA-Z]*|--recursive)\b"
    r"|(?<![\w-])(?:remove-item|ri)\b[^\n]*\s-r(?:ecurse)?\b|(?<![\w-])(?:rd|rmdir|del|erase)\s[^\n]*/s\b",
    re.IGNORECASE,
)
SCRIPT_TREE_DELETE = re.compile(r"\bshutil\s*\.\s*rmtree\b|\brmtree\s*\(|\brimraf\b|\bfs\.rm(?:Sync)?\s*\([^)]*recursive|\bFileUtils\.rm_rf\b", re.IGNORECASE)
MASS_DELETE_TOOLS = re.compile(r"\bfind\b[^\n]*(?:\s-delete\b|\s-exec\s+rm\b)|\brsync\b[^\n]*\s--(?:delete|remove-source-files)\b"
                               r"|\brobocopy\b[^\n]*\s/(?:mir|purge)\b", re.IGNORECASE)


def _mass_delete(command: str) -> str | None:
    """Why a command deletes a whole tree (or mirrors a deletion), else None.

    Any recursive delete counts, whatever its target: the target may be built from a variable that is empty.
    """
    if MASS_DELETE_TOOLS.search(command):
        return "find -delete / rsync --delete / robocopy /mir"
    script_runs = False
    for segment in SEGMENT_SPLIT.split(command):
        words = _words(segment)
        if not words:
            continue
        head = words[0].strip("\"'").rsplit("/", 1)[-1].rsplit("\\", 1)[-1].lower().removesuffix(".exe")
        if head in DELETE_HEADS and _is_recursive_delete(segment):
            return "a recursive delete"
        if head in WRAPPER_HEADS and INNER_RECURSIVE_DELETE.search(segment):
            return "a recursive delete run through a wrapper (ssh/sudo/bash -c ...)"
        script_runs = script_runs or head in SCRIPT_HEADS
    # `python -c "import shutil; shutil.rmtree(p)"` is cut at the ';', so the whole command is searched.
    if script_runs and SCRIPT_TREE_DELETE.search(command):
        return "a tree delete (rmtree/rimraf) run from a script"
    return None


BLANKET_KILL = re.compile(
    r"\btaskkill\b.*\s/IM\s+(?:node|python|java|claude)\S*|\bpkill\s+(?:-f\s+)?(?:node|python|java)\b|"
    r"\bkillall\s+(?:node|python|java)\b|\bStop-Process\b.*-Name\s+(?:node|python|java)\b",
    re.IGNORECASE,
)


HEREDOC_START = re.compile(r"<<(-?)\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\2")
SHELL_HEADS = {"bash", "sh", "zsh", "dash", "ksh", "fish", "pwsh", "powershell", "cmd", "source", "."}


def _strip_data_heredocs(command: str) -> str:
    """Drop heredoc bodies that are data (file text, interpreter source), keep bodies fed to a shell.

    `cat > README.md <<'EOF' ... EOF` may quote `curl ... | sh` as documentation; that text never runs
    as a command. A body fed to `bash`/`sh`/`pwsh` does run, so it stays visible to the checks.
    """
    lines = command.split("\n")
    kept: list[str] = []
    index = 0
    while index < len(lines):
        line = lines[index]
        kept.append(line)
        index += 1
        match = HEREDOC_START.search(line)
        if not match:
            continue
        before = line[: match.start()]
        segment = SEGMENT_SPLIT.split(before)[-1].strip()
        words = _words(segment)
        head = words[0].rsplit("/", 1)[-1].rsplit("\\", 1)[-1].lower().removesuffix(".exe") if words else ""
        feeds_shell = head in SHELL_HEADS
        strip_tabs, delimiter = match[1] == "-", match[3]
        while index < len(lines):
            body = lines[index]
            index += 1
            if (body.lstrip("\t") if strip_tabs else body) == delimiter:
                kept.append(body)
                break
            if feeds_shell:
                kept.append(body)
    return "\n".join(kept)


def _words(segment: str) -> list[str]:
    try:
        return shlex.split(segment, posix=True)
    except ValueError:
        return segment.split()


def _git_reason(words: list[str]) -> str | None:
    sub: str | None = None
    rest = iter(words[1:])
    for word in rest:
        if word in {"-C", "-c", "--git-dir", "--work-tree", "--namespace"}:
            next(rest, None)  # these global options take a value
            continue
        if word.startswith("-"):
            continue
        sub = word
        break
    if sub in GIT_ASK:
        return f"git {sub} {GIT_ASK[sub]}"
    if sub == "reset" and "--hard" in words:
        return "git reset --hard discards local work"
    if sub == "clean" and any(re.fullmatch(r"-[a-zA-Z]*f[a-zA-Z]*", word) for word in words):
        return "git clean -f deletes untracked files"
    if sub == "checkout" and "--" in words:
        return "git checkout -- discards local changes"
    if sub == "branch" and any(word in {"-D", "--delete", "-d"} for word in words):
        return "git branch delete removes a branch"
    if sub == "tag" and any(word in {"-d", "--delete"} for word in words):
        return "git tag delete removes a tag"
    if sub == "stash" and any(word in {"drop", "clear"} for word in words):
        return "git stash drop/clear deletes saved work"
    return None


def _segment_reason(segment: str) -> str | None:
    words = _words(segment)
    if not words:
        return None
    head = words[0].rsplit("/", 1)[-1].rsplit("\\", 1)[-1].lower().removesuffix(".exe")
    if head == "git":
        return _git_reason(words)
    if head in {"npm", "pnpm", "yarn"} and any(word in {"-g", "--global", "global"} for word in words[1:]):
        return "global package install changes the machine"
    if head in {"pip", "pip3"} and "install" in words and "--user" not in words and not any(
        word in {"-r", "-e", "."} for word in words
    ):
        return "pip install adds a dependency; confirm the package and environment"
    if head == "docker" and len(words) > 1 and (
        (words[1] == "system" and "prune" in words) or (words[1] in {"volume", "image", "network"} and "prune" in words)
        or (words[1] == "volume" and "rm" in words)
    ):
        return "docker prune/volume removal deletes shared data"
    if head == "terraform" and len(words) > 1 and words[1] in {"apply", "destroy", "import"}:
        return f"terraform {words[1]} changes infrastructure"
    if head == "kubectl" and len(words) > 1 and words[1] in {"delete", "apply", "replace", "drain", "scale"}:
        return f"kubectl {words[1]} changes a cluster"
    if head in {"psql", "mysql", "sqlite3", "sqlcmd"} and SQL_DESTRUCTIVE.search(segment):
        return "destructive SQL"
    return None


def decide(payload: object) -> dict[str, object] | None:
    """Return the hook output for one PreToolUse payload, or None to stay silent."""
    if not isinstance(payload, dict) or payload.get("hook_event_name", "PreToolUse") != "PreToolUse":
        return None
    if payload.get("tool_name") not in {"Bash", "PowerShell"}:
        return None
    tool_input = payload.get("tool_input")
    command = tool_input.get("command") if isinstance(tool_input, dict) else None
    if not isinstance(command, str) or not command.strip():
        return None
    command = _strip_data_heredocs(command)
    if REMOTE_PIPE.search(command) or ROOT_DELETE.search(command):
        return _output("deny", "Shadow guard: piping a downloaded script into a shell, or deleting the root/home directory, is never allowed.")
    protected = _protected_delete(command)
    if protected is not None:
        return _output("deny", f"Shadow guard: a recursive delete of '{protected}' (a drive, user profile, personal folder or system folder) "
                               "is never allowed. In Git Bash '/c' and '/d' are the Windows drives. Name a specific folder inside the project instead.")
    mass = _mass_delete(command)
    if mass is not None:
        return _output("deny", f"Shadow guard: {mass} is never allowed (it can wipe a drive when a path variable is empty). "
                               "Move the folder to a quarantine/trash folder, or ask the user to delete it by hand.")
    if BLANKET_KILL.search(command):
        return _output("ask", "Shadow guard: a blanket process kill can stop other projects and live MCP sessions. Kill by PID or port instead, or confirm.")
    reasons = [reason for segment in SEGMENT_SPLIT.split(command) if (reason := _segment_reason(segment))]
    if reasons:
        unique = list(dict.fromkeys(reasons))
        return _output("ask", "Shadow guard: " + "; ".join(unique) + ". This needs the Monarch's explicit approval for this task.")
    return None


def _output(decision: str, reason: str) -> dict[str, object]:
    return {"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": decision, "permissionDecisionReason": reason,
    }}


def main() -> int:
    try:
        payload = json.loads(sys.stdin.read() or "null")
    except json.JSONDecodeError:
        return 0
    result = decide(payload)
    if result is not None:
        sys.stdout.write(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())

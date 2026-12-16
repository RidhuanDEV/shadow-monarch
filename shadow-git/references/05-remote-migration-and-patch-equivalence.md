# 05 — Remote Migration, Upstream Repointing & Patch Equivalence

## 1. Purpose & Activation Conditions
Move a working repository from an old Git host to a new one (host outage, GitLab/GitHub migration, new SSH port) without losing commits, tags, LFS objects or uncommitted work, and decide per branch whether local work is already upstream. Activate when the Monarch adds a new remote, asks "aman nggak push ke remote baru", repoints upstreams, or asks whether a local commit is "sudah ada di remote".

## 2. Prerequisites
- Git `>= 2.38` (`merge-tree --write-tree`); `git stash show --only-untracked` needs `>= 2.32`.
- Adding a remote, `fetch`, and every comparison below are `L0`/`L1` (local refs only). `push`, `merge`, `stash`, `branch -u`, `remote remove` and tag pushes change state: each needs the Monarch's approval for that repo and branch.
- Access verified per host: `ssh -T -p <port> git@<host>` must greet the account. When several keys exist, test each with `-o IdentitiesOnly=yes -i <key>` and use only the key that is accepted. Never print key paths or account names into commits, MRs or reports.

## 3. Technical Principles & Constraints
- **Additive first.** `git remote add <new> <url>` and keep the old remote until the audit in §4 step 7 passes. A remote is a local pointer; removing it never touches the server, but it deletes `refs/remotes/<old>/*` and their reflogs on this machine at once.
- **Map branches by role, not only by name.** The new host may rename the integration line (for example `v1` frozen and `v1-adapter` active). Ask, or read the newest committer dates (`git for-each-ref --sort=-committerdate refs/remotes/<new>`), before assuming `<branch>` maps to `<new>/<branch>`.
- **Count, then prove content.** `rev-list --left-right --count` compares commit identity. A commit rewritten by cherry-pick, rebase or squash has a new hash with the same change, so a non-zero count is a question, not a verdict (§8).
- **Fast-forward only, no force.** Behind: `merge --ff-only`. Ahead: plain `push`, which the server rejects unless it is a fast-forward. Diverged: stop and inspect. If a rewrite is truly approved, use `push --force-with-lease=<branch>:<expected-sha> --force-if-includes`, never bare `--force`.

## 4. Architecture & Implementation

### Migration protocol (PowerShell, one repo)
```powershell
# 1. Remote + access (L0)
git remote add gitlab ssh://git@<host>:<port>/<group>/<repo>.git
git fetch gitlab --prune
git fetch gitlab --tags            # reports "would clobber existing tag" instead of moving a local tag

# 2. History sanity per branch pair (L0)
git rev-parse --is-shallow-repository          # must print false; else: git fetch --unshallow <old>
git merge-base <local> gitlab/<target>         # no output + exit 1 = unrelated histories, stop

# 3. Identity count, then content proof (L0)
git rev-list --left-right --count <local>...gitlab/<target>   # "<only-local> <only-remote>"
git cherry -v gitlab/<target> <local>          # "-" = same patch upstream, "+" = not found by patch-id
git branch -r --contains <sha>                 # same commit already on another remote branch?

# 4. Uncommitted work (after approval)
git stash push -u -m "pre-remote-migration-<yyyymmdd-hhmm>"
git merge --ff-only gitlab/<target>
git stash pop --index                          # keeps staged vs unstaged split

# 5. Repoint upstream only where a counterpart exists (after approval)
git branch -u gitlab/<target> <local>

# 6. Carry what branches do not carry (only when needed and approved)
git push gitlab --tags                         # tags never travel with "git push gitlab <branch>"
git lfs fetch --all <old>; git lfs push --all gitlab   # only if .gitattributes has filter=lfs

# 7. Audit before removing the old remote
git branch -vv
git config --get-regexp '^branch\..*\.remote$'
git for-each-ref --format='%(refname:short)' refs/remotes/<old>   # branches only the old host has
```

### Batch repoint (Bash, many branches)
Map exceptions explicitly, skip branches without a counterpart, and print every skip:
```bash
set -euo pipefail
for b in $(git for-each-ref --format='%(refname:short)' refs/heads); do
  t="$b"; [ "$b" = "v1" ] && t="v1-adapter"        # role mapping agreed with the team
  if git show-ref --verify --quiet "refs/remotes/gitlab/$t"; then
    git branch -q -u "gitlab/$t" "$b"
  else
    echo "SKIP $b: no gitlab/$t"
  fi
done
```

## 5. Platform/Vendor Variations
- **SSH on a non-22 port:** use the `ssh://git@host:2222/group/repo.git` form; the scp form `git@host:group/repo.git` cannot carry a port.
- **`~/.ssh/config` with a UTF-8 BOM** (common when saved from Windows tools) makes OpenSSH abort with `Bad configuration option: \357\273\277`. Ask the Monarch to resave it without BOM. For a one-off read-only fetch, `GIT_SSH_COMMAND="ssh -F /dev/null -o IdentitiesOnly=yes -i <key>"` bypasses it without editing the file.
- **GitLab "Initialize repository with a README"** creates a root commit unrelated to local history; `merge` refuses with `refusing to merge unrelated histories`. Do not add `--allow-unrelated-histories` without the Monarch's decision; usually the remote project should be emptied by its owner, or local history pushed to a fresh branch.
- **Case-insensitive filesystems (Windows, macOS):** remote branches `Feature/Auth` and `feature/auth` collide as loose refs. Check `git ls-remote --heads gitlab | sort -f | uniq -di` before batch loops.

## 6. Decision Matrix & Trade-Offs

| `rev-list` (local remote) | Extra check | Action |
| :--- | :--- | :--- |
| `0 0` | — | Nothing |
| `0 N` | `git log -p <local>..gitlab/<t>` | `merge --ff-only` (stash first if dirty) |
| `N 0` | `git cherry -v` all `+` | Plain `push` after approval |
| `N M`, `git cherry` all `-` | — | Local commits are already upstream by patch; fast-forward to remote after approval |
| `N M`, some `+` | Tree check (§8), `branch -r --contains` | Integrate with `merge` (shared branch) and test; never force |
| No merge-base | — | Stop; ask the Monarch |

## 7. Real Production Scenario
A government dashboard repo moved hosts after the old one failed. The local `v1` was "1 ahead" of the new remote's `v1`, which suggested a push. `git branch -r --contains <sha>` showed the commit already on `gitlab/v1-adapter`, the branch the team had moved v1 work to; pushing to `v1` would have revived a frozen branch. The fix was a fast-forward of local `v1` to `gitlab/v1-adapter` and an upstream repoint, with zero pushes.

## 8. Failure Modes & Edge Cases
Verified on Git 2.45 in a throwaway repository:

| Situation | What really happens | Correct handling |
| :--- | :--- | :--- |
| Commit cherry-picked upstream | `rev-list` `1 2`; `branch -r --contains` empty; `git cherry` prints `-` | Trust `git cherry` `-` |
| Branch squash-merged upstream | `git cherry` still prints `+` for every commit (patch-ids differ) | Prove by tree: `git diff gitlab/<t> <local> -- <files the branch touched>` is empty, or `git merge-tree --write-tree gitlab/<t> <local>` exits `0` and its first line equals `git rev-parse gitlab/<t>^{tree}`. On conflict it exits `1` and still prints a tree OID followed by conflict entries, so check the exit code before comparing |
| Unrelated histories | `rev-list` still prints counts; `merge` and `merge --ff-only` refuse | `git merge-base` first |
| Stash with an untracked file the remote also added | `stash pop` applies tracked changes, refuses the untracked file (`already exists, no checkout`), keeps the stash | Inspect with `git stash show -p --only-untracked stash@{0}` or `git show stash@{0}^3`; rename the local file, then restore only that file from `stash@{0}^3`. Do not pop again |
| Partial staging before stash | Plain `pop` unstages everything | `git stash pop --index` |
| Conflict during `pop` | Stash kept; files hold `<<<<<<<` markers | Resolve, run `git diff --check`, then `git restore --staged .`; drop the stash only after the Monarch confirms |
| Same tag name, different commit | `fetch --tags` rejects `would clobber existing tag` | Compare both SHAs and ask; never `fetch --force --tags` silently |
| `git remote remove <old>` | Deletes `refs/remotes/<old>/*` and their reflogs, and also deletes `branch.*.remote/merge` entries that pointed at it, so those branches silently lose an upstream | Run the §4 step 7 audit first; checkout or push any branch that exists only on the old host |
| New `.gitattributes` line-ending rules arrive | Many files show modified after a fast-forward | `git diff -w --stat` to confirm whitespace only; `git add --renormalize .` only with approval |

## 9. Testing & Verification
- Report per repo: branch, `rev-list` pair, `git cherry` result, action taken, and the final `git status -sb` line showing the new upstream.
- After any stash round-trip, show `git stash list` and say which backups remain; deleting them is the Monarch's call.

## 10. Operational Considerations
- Keep the old remote until every branch is accounted for; the Monarch decides when to remove it.
- Branch-only pushes leave tags, LFS objects, protected-branch rules, CI variables, webhooks and deploy keys behind; list the server-side items for the Monarch, they are not Git refs.
- Submodules with relative URLs (`../lib.git`) resolve against the superproject remote; check `.gitmodules` after the move.

## 11. Authoritative References
- Git documentation: `git-remote(1)`, `git-cherry(1)`, `git-patch-id(1)`, `git-stash(1)`, `git-push(1)` (`--force-with-lease`, `--force-if-includes`), `git-merge-base(1)`, `git-fetch(1)` (tag clobbering).
- Git LFS documentation: `git-lfs-fetch(1)`, `git-lfs-push(1)`.

## 12. Limitations & When NOT to Use
- Not for a full server-side project transfer (issues, MRs, CI settings): that is a host admin task.
- Not for rewriting history to clean up before a move; use `04-collaborative-conflict-resolution-cleanup-and-recovery.md` rules and the Monarch's `L4` approval.

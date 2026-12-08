#!/usr/bin/env bash
# Installs all Shadow Army skills (auto-discovered */SKILL.md) across Claude Code, Codex, Gemini CLI & Antigravity (macOS / Linux)
# and syncs GLOBAL.md between markers in ~/.claude/CLAUDE.md, ~/.codex/AGENTS.md, and ~/.gemini/GEMINI.md.
#
# The sync is ADDITIVE. It never deletes anything and never overwrites a file it cannot restore:
#   * a skill or file that is missing at the destination is added;
#   * a file that differs is updated only when the checkout copy is newer, and the previous copy is first
#     saved under <profile>/.skill-sync-backups/<timestamp>/;
#   * a file that is newer than the checkout copy (you edited it) is kept as it is;
#   * files that exist only at the destination are left alone;
#   * a destination that is a symlink is never written through.
#
# Usage: ./install.sh [--dry-run]
#   SHADOW_PROFILE_ROOT=<absolute dir>  place every target under that dedicated directory (for rehearsals/tests)
set -euo pipefail

usage() { echo "usage: $0 [--dry-run]" >&2; exit 2; }
DRY_RUN=0
while [[ $# -gt 0 ]]; do
  case "$1" in
    --dry-run) DRY_RUN=1 ;;
    -h|--help) usage ;;
    *) echo "error: unknown argument: $1" >&2; usage ;;
  esac
  shift
done

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SOURCE="$SCRIPT_DIR/shadow-monarch"
BEGIN="<!-- BEGIN shadow-monarch -->"
END="<!-- END shadow-monarch -->"

[ -f "$SOURCE/SKILL.md" ] || { echo "error: $SOURCE/SKILL.md not found; run from the repo root" >&2; exit 1; }

# A drive root, "/" or a bare MSYS drive mount ("/c") is never an acceptable install base.
is_drive_root() {
  [[ "$1" == "/" || "$1" =~ ^/[A-Za-z]/?$ || "$1" =~ ^[A-Za-z]:[/\\]?$ ]]
}

if [[ -n "${SHADOW_PROFILE_ROOT:-}" ]]; then
  [[ "$SHADOW_PROFILE_ROOT" == /* && -d "$SHADOW_PROFILE_ROOT" && ! -L "$SHADOW_PROFILE_ROOT" ]] ||
    { echo "error: SHADOW_PROFILE_ROOT must be an existing absolute directory" >&2; exit 1; }
  BASE_DIR="$(cd "$SHADOW_PROFILE_ROOT" && pwd -P)"
  CLAUDE_DIR="$BASE_DIR/.claude"
  CODEX_DIR="$BASE_DIR/.codex"
else
  BASE_DIR="${HOME:?HOME is not set}"
  CLAUDE_DIR="${CLAUDE_CONFIG_DIR:-$BASE_DIR/.claude}"
  CODEX_DIR="${CODEX_HOME:-$BASE_DIR/.codex}"
fi
is_drive_root "$BASE_DIR" && { echo "error: refusing to install into a drive root ($BASE_DIR); use a dedicated profile directory" >&2; exit 1; }
GEMINI_DIR="$BASE_DIR/.gemini"

TARGET_ROOTS=(
  "$GEMINI_DIR/config/skills"
  "$GEMINI_DIR/skills"
  "$CLAUDE_DIR/skills"
  "$BASE_DIR/.agents/skills"
  "$CODEX_DIR/skills"
)
for ROOT in "${TARGET_ROOTS[@]}"; do
  [[ "$ROOT" == /* ]] || { echo "error: target root is not absolute: $ROOT" >&2; exit 1; }
  is_drive_root "$ROOT" && { echo "error: refusing to use a drive root as a skill root: $ROOT" >&2; exit 1; }
done

STAMP="$(date +%Y%m%d%H%M%S)"
BACKUP_BASE="${BASE_DIR:?}/.skill-sync-backups/$STAMP"
ADDED=0; UPDATED=0; SAME=0; KEPT=0; LINKED=0

# path_has_link <dir> <relative path under it>: true when <dir> or any existing component below it is a symlink.
path_has_link() {
  local current="$1" rel="$2" part
  local -a parts
  [[ -L "$current" ]] && return 0
  IFS=/ read -r -a parts <<< "$rel"
  for part in ${parts[@]+"${parts[@]}"}; do
    [[ -n "$part" && "$part" != . ]] || continue
    current="$current/$part"
    [[ -L "$current" ]] && return 0
  done
  return 1
}

# count_files <dir>: number of files that would be synced from it (caches excluded).
count_files() { find "$1" -type f -not -path '*/__pycache__/*' | wc -l | tr -d ' '; }

# merge_file <source file> <destination file> <relative label> <backup directory for this skill>
merge_file() {
  local src="$1" dst="$2" rel="$3" backup_dir="$4"
  if [[ ! -e "$dst" && ! -L "$dst" ]]; then
    ADDED=$((ADDED + 1))
    [[ $DRY_RUN -eq 1 ]] && return 0
    mkdir -p "$(dirname "$dst")"
    cp -p "$src" "$dst"
    return 0
  fi
  if [[ -L "$dst" ]]; then LINKED=$((LINKED + 1)); return 0; fi
  if [[ "$src" -ef "$dst" ]]; then SAME=$((SAME + 1)); return 0; fi
  if [[ "$src" -nt "$dst" ]]; then
    if cmp -s "$src" "$dst"; then SAME=$((SAME + 1)); return 0; fi
    UPDATED=$((UPDATED + 1))
    if [[ $DRY_RUN -eq 1 ]]; then echo "  would update  $rel (previous copy would be backed up)"; return 0; fi
    mkdir -p "$(dirname "$backup_dir/$rel")"
    cp -p "$dst" "$backup_dir/$rel"
    [[ -f "$backup_dir/$rel" ]] || { echo "error: backup of $dst failed; not overwriting" >&2; exit 1; }
    cp -p "$src" "$dst"
    return 0
  fi
  # Destination is as new as the checkout copy or newer: identical, or edited by you. Either way, no write.
  if cmp -s "$src" "$dst"; then SAME=$((SAME + 1)); else KEPT=$((KEPT + 1)); echo "  kept          $rel (installed copy is newer or edited)"; fi
}

# merge_skill <folder name> <skill root>
merge_skill() {
  local name="$1" root="${2:?}" src dst rel file backup_dir
  [[ -n "$name" && "$name" != */* && "$name" != . && "$name" != .. ]] || { echo "error: unsafe skill folder name: $name" >&2; exit 1; }
  src="$SCRIPT_DIR/$name"
  dst="${root:?}/$name"
  backup_dir="$BACKUP_BASE/$(basename "$(dirname "$root")")-$(basename "$root")/$name"
  if [[ -L "$dst" ]]; then
    LINKED=$((LINKED + 1))
    echo "  linked        $name (a live link already points here; left untouched)"
    return 0
  fi
  if [[ ! -e "$dst" ]]; then
    ADDED=$((ADDED + $(count_files "$src")))
    [[ $DRY_RUN -eq 1 ]] && return 0
    # The destination folder is new, so nothing can be overwritten. tar keeps timestamps and skips caches.
    mkdir -p "$dst"
    tar -C "$src" --exclude='__pycache__' -cf - . | tar -C "$dst" -xpf -
    return 0
  fi
  # Fast path: nothing differs, so nothing to do for this skill.
  if diff -rq -x __pycache__ "$src" "$dst" >/dev/null 2>&1; then
    SAME=$((SAME + $(count_files "$src")))
    return 0
  fi
  while IFS= read -r -d '' file; do
    rel="${file#"$src"/}"
    if path_has_link "$dst" "$(dirname "$rel")"; then LINKED=$((LINKED + 1)); continue; fi
    merge_file "$file" "$dst/$rel" "$name/$rel" "$backup_dir"
  done < <(find "$src" -type f -not -path '*/__pycache__/*' -print0)
}

for ROOT in "${TARGET_ROOTS[@]}"; do
  [[ $DRY_RUN -eq 1 ]] || mkdir -p "${ROOT:?}"
  echo "Syncing Shadow Army skills to: $ROOT"
  for SKILL_MD in "$SCRIPT_DIR"/*/SKILL.md; do
    FOLDER="$(basename "$(dirname "$SKILL_MD")")"
    merge_skill "$FOLDER" "$ROOT"
  done
done
echo "Files: $ADDED added, $UPDATED updated, $SAME unchanged, $KEPT kept (yours/newer), $LINKED left alone (links)."
if [[ $UPDATED -gt 0 && $DRY_RUN -eq 0 ]]; then
  echo "Previous copies of updated files are saved under: $BACKUP_BASE"
fi

block="$(printf '%s\n%s\n%s\n' "$BEGIN" "$(cat "$SOURCE/GLOBAL.md")" "$END")"

INSTRUCTION_FILES=(
  "$CLAUDE_DIR/CLAUDE.md"
  "$CODEX_DIR/AGENTS.md"
  "$GEMINI_DIR/GEMINI.md"
)

for INST_FILE in "${INSTRUCTION_FILES[@]}"; do
  if [[ $DRY_RUN -eq 1 ]]; then
    if [ -f "$INST_FILE" ] && grep -qF "$BEGIN" "$INST_FILE"; then echo "Would update shadow-monarch block in $INST_FILE"
    elif [ -f "$INST_FILE" ]; then echo "Would append shadow-monarch block to $INST_FILE"
    else echo "Would create $INST_FILE"; fi
    continue
  fi
  mkdir -p "$(dirname "$INST_FILE")"
  if [ -f "$INST_FILE" ]; then
    if grep -qF "$BEGIN" "$INST_FILE"; then
      # Built in memory (the trailing x keeps final newlines); line endings alone are not a change.
      merged="$(SM_BEGIN="$BEGIN" SM_END="$END" SM_BLOCK="$block" awk '
        $0 == ENVIRON["SM_BEGIN"] { print ENVIRON["SM_BLOCK"]; skip = 1; next }
        $0 == ENVIRON["SM_END"]   { skip = 0; next }
        !skip                     { print }
      ' "$INST_FILE"; printf x)"
      merged="${merged%x}"
      if cmp -s <(printf '%s' "$merged" | tr -d '\r') <(tr -d '\r' < "$INST_FILE"); then
        echo "shadow-monarch block already current in $INST_FILE"
      else
        cp "$INST_FILE" "$INST_FILE.bak.$(date +%Y%m%d%H%M%S)"
        printf '%s' "$merged" > "$INST_FILE.tmp" && mv "$INST_FILE.tmp" "$INST_FILE"
        echo "Updated shadow-monarch block in $INST_FILE (backup saved; text outside the markers is untouched)"
      fi
    else
      cp "$INST_FILE" "$INST_FILE.bak.$(date +%Y%m%d%H%M%S)"
      printf '\n%s\n' "$block" >> "$INST_FILE"
      echo "Appended shadow-monarch block to $INST_FILE (backup saved)"
    fi
  else
    printf '%s\n' "$block" > "$INST_FILE"
    echo "Created $INST_FILE"
  fi
done

SKILL_COUNT=0
for SKILL_MD in "$SCRIPT_DIR"/*/SKILL.md; do
  [ -f "$SKILL_MD" ] && SKILL_COUNT=$((SKILL_COUNT + 1))
done
if [ -d "$SCRIPT_DIR/mcp-servers" ]; then
  echo "Verified local Shadow MCP servers under: $SCRIPT_DIR/mcp-servers"
fi
if [[ $DRY_RUN -eq 1 ]]; then
  echo "Dry run: nothing was changed. $SKILL_COUNT Shadow Army skills would be synced."
else
  echo "Done. All $SKILL_COUNT Shadow Army skills and global instruction files are synced (additive; nothing was deleted)."
fi

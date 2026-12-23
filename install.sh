#!/usr/bin/env bash
# Install local assets without downloading code or invoking an agent.
set -euo pipefail

usage() {
  cat <<'EOF'
Usage: install.sh [--dry-run] [--help]

Install trinaxsystem for existing agent configurations in HOME.
  --dry-run  Print every action without changing anything.
  --help     Show this help.
EOF
}

dry_run=0
for option in "$@"; do
  case "$option" in
    --dry-run) dry_run=1 ;;
    --help) ;; # Validate every argument before displaying help.
    *) usage >&2; exit 2 ;;
  esac
done
for option in "$@"; do
  if [ "$option" = --help ]; then usage; exit 0; fi
done

source_root=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)
destination_home=${HOME%/}
canonical="$destination_home/.agents/skills/trinaxsystem"
backup_base="$destination_home/.trinaxsystem-backup"
backup_root=""

action() {
  if [ "$dry_run" = 1 ]; then printf '[dry-run] '; fi
  printf '%s\n' "$*"
}

case "$(uname -s)" in
  MINGW*|MSYS*|CYGWIN*) windows=1 ;;
  *) windows=0 ;;
esac

exists() { [ -e "$1" ] || [ -L "$1" ]; }

backup() {
  local destination="$1" candidate stamp suffix relative
  exists "$destination" || return 0
  if [ -z "$backup_root" ]; then
    # Keep backups out of skills discovery and never follow a backup-root link.
    if [ -L "$backup_base" ]; then
      printf 'Error: backup folder must not be a symlink: %s\n' "$backup_base" >&2
      return 1
    fi
    stamp=$(date '+%Y%m%d-%H%M%S')
    suffix=0
    while :; do
      candidate="$backup_base/$stamp"
      if [ "$suffix" -gt 0 ]; then candidate="$candidate-$suffix"; fi
      if ! exists "$candidate"; then
        if [ "$dry_run" = 1 ]; then
          backup_root=$candidate
          action "Create directory $backup_root"
          break
        fi
        mkdir -p "$backup_base"
        if mkdir "$candidate" 2>/dev/null; then backup_root=$candidate; break; fi
        # A concurrent installer may have reserved the same second.
        if ! exists "$candidate"; then
          printf 'Error: cannot create backup directory: %s\n' "$candidate" >&2
          return 1
        fi
      fi
      suffix=$((suffix + 1))
    done
  fi
  relative=${destination#"$destination_home"/}
  action "Back up $destination -> $backup_root/$relative"
  if [ "$dry_run" = 0 ]; then
    mkdir -p "$(dirname "$backup_root/$relative")"
    mv "$destination" "$backup_root/$relative"
  fi
}

ensure_directory() {
  local directory="$1"
  [ -d "$directory" ] && return 0
  ensure_directory "$(dirname "$directory")"
  backup "$directory"
  action "Create directory $directory"
  if [ "$dry_run" = 0 ]; then mkdir "$directory"; fi
}

# Copy next to the destination first: a failed copy never replaces what is there.
place_copy() {
  local source="$1" destination="$2" staged="$2.new.$$"
  ensure_directory "$(dirname "$destination")"
  if [ "$dry_run" = 0 ] && ! cp -R "$source" "$staged"; then
    rm -rf "$staged"
    printf 'Error: cannot copy to %s; nothing was replaced there.\n' "$destination" >&2
    return 1
  fi
  backup "$destination"
  action "Copy $source -> $destination"
  if [ "$dry_run" = 0 ]; then mv "$staged" "$destination"; fi
}

copy_skill() {
  # A root symlink is always replaced, even when its target has identical data.
  if [ ! -L "$canonical" ] && [ -d "$canonical" ] &&
      diff -qr "$source_root/skills/trinaxsystem" "$canonical" >/dev/null 2>&1; then
    printf 'Up to date: %s\n' "$canonical"
    return
  fi
  place_copy "$source_root/skills/trinaxsystem" "$canonical"
}

copy_file() {
  local source="$1" destination="$2"
  if [ ! -L "$destination" ] && [ -f "$destination" ] &&
      cmp -s "$source" "$destination"; then
    printf 'Up to date: %s\n' "$destination"
    return
  fi
  place_copy "$source" "$destination"
}

link_skill() {
  local destination="$1"
  # The agent's skills folder may itself be a link to the shared one: then the
  # destination is the skill just copied, and replacing it would destroy it.
  if [ "$destination" -ef "$canonical" ] ||
      [ "$(dirname "$destination")" -ef "$(dirname "$canonical")" ] || {
      [ -L "$destination" ] && [ "$(readlink "$destination")" = "$canonical" ];
    }; then
    printf 'Up to date: %s\n' "$destination"
    return
  fi
  ensure_directory "$(dirname "$destination")"
  backup "$destination"
  action "Link $destination -> $canonical"
  if [ "$dry_run" = 0 ]; then
    if [ "$windows" = 1 ]; then
      # A junction needs no administrator rights, unlike a symbolic link.
      cmd //c mklink //J "$(cygpath -w "$destination")" "$(cygpath -w "$canonical")" >/dev/null
    else
      ln -s "$canonical" "$destination"
    fi
  fi
}

copy_skill
for config in .claude .codex .gemini/config .config/opencode .pi/agent .copilot .commandcode .cursor; do
  if [ -d "$destination_home/$config" ]; then
    link_skill "$destination_home/$config/skills/trinaxsystem"
  fi
done
if [ -d "$destination_home/.grok" ]; then
  printf 'Grok reads ~/.agents/skills directly; no extra link is needed.\n'
fi
if [ -d "$destination_home/.dsh" ]; then
  printf 'DeepSeek Harness reads ~/.agents/skills directly; no extra link is needed.\n'
fi

binary="$destination_home/.local/bin/ai-fallback"
copy_file "$source_root/bin/ai-fallback" "$binary"
if [ ! -x "$binary" ] || [ -L "$binary" ]; then
  action "Make executable $binary"
  if [ "$dry_run" = 0 ]; then chmod +x "$binary"; fi
fi
if [ "$windows" = 1 ]; then copy_file "$source_root/bin/ai-fallback.cmd" "$binary.cmd"; fi
case ":${PATH:-}:" in
  *":$destination_home/.local/bin:"*) ;;
  *) printf 'Warning: %s/.local/bin is not in PATH. Add it to run ai-fallback.\n' "$destination_home" >&2 ;;
esac

if [ -d "$destination_home/.claude" ]; then
  for agent in "$source_root"/agents/claude/*.md; do
    [ -f "$agent" ] || continue
    copy_file "$agent" "$destination_home/.claude/agents/$(basename "$agent")"
  done
fi

printf '\nAgent CLIs found:'
found=0
for cli in claude codex grok agy command-code opencode pi copilot dsh; do
  if command -v "$cli" >/dev/null 2>&1; then printf ' %s' "$cli"; found=1; fi
done
if [ "$found" = 0 ]; then printf ' none'; fi
printf '\n'
missing=0
for utility in jq timeout; do
  if ! command -v "$utility" >/dev/null 2>&1; then
    printf 'Warning: %s is missing; ai-fallback needs it.\n' "$utility" >&2
    missing=1
  fi
done
if [ "$missing" = 1 ] && [ "$windows" = 1 ]; then
  printf 'On Windows, install jq with: winget install jqlang.jq\n' >&2
elif [ "$missing" = 1 ] && [ "$(uname -s)" = Darwin ]; then
  printf 'On macOS, install the dependencies with: brew install coreutils jq\n' >&2
fi
cat <<'EOF'

Before you start: the writing agents run commands on this computer without asking.
Use trinaxsystem only in projects you trust. See the security section of the README.

EOF
printf 'To start: open an agent in a project and write /trinaxsystem followed by your request.\n'

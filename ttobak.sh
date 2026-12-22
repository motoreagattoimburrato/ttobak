#!/usr/bin/env bash
# ttobak launcher (Linux, macOS, WSL). Run with no arguments to collect + serve + open the board.
#
#   ./ttobak.sh                     start: run your collectors (if any), serve, open the browser
#   ./ttobak.sh serve [--port N]    serve the board on 127.0.0.1 (no browser)
#   ./ttobak.sh collect             run local/collect.sh, your own collectors (optional)
#   ./ttobak.sh build|check|new|inbox ...   same as python3 ttobak.py <command>
#   ./ttobak.sh docker up|sync|watch|down|logs|status
#   ./ttobak.sh hooks               install the git pre-commit guard (only in a git clone)
#
# Config: $TTOBAK_CONFIG, else ttobak.local.json (private, ignored by git), else ttobak.json.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$HERE"
PORT="${TTOBAK_PORT:-8888}"
URL="http://127.0.0.1:${PORT}/"

die() { echo "ttobak: $*" >&2; exit 1; }

python_cmd() {
  for p in python3 python; do
    if command -v "$p" >/dev/null 2>&1 && "$p" -c 'import sys; sys.exit(sys.version_info < (3, 8))' 2>/dev/null; then
      echo "$p"; return
    fi
  done
  die "Python 3.8+ not found"
}
PY="$(python_cmd)"

config_file() {
  if [[ -n "${TTOBAK_CONFIG:-}" ]]; then echo "$TTOBAK_CONFIG"
  elif [[ -f ttobak.local.json ]]; then echo "$HERE/ttobak.local.json"
  else echo "$HERE/ttobak.json"; fi
}

# notes folder on the host, resolved like ttobak.py does ($TTOBAK_NOTES > notes_dir, relative to the config)
notes_dir() {
  "$PY" - "$(config_file)" <<'EOF'
import json, os, sys
from pathlib import Path
cfg = Path(sys.argv[1])
raw = os.environ.get("TTOBAK_NOTES") or (json.loads(cfg.read_text(encoding="utf-8")).get("notes_dir") if cfg.exists() else None) or "notes"
p = Path(os.path.expanduser(raw))
print(p if p.is_absolute() else (cfg.parent / p).resolve())
EOF
}

open_browser() {
  for o in wslview xdg-open open; do
    if command -v "$o" >/dev/null 2>&1; then "$o" "$URL" >/dev/null 2>&1 && return; fi
  done
  if command -v explorer.exe >/dev/null 2>&1; then explorer.exe "$URL" >/dev/null 2>&1 || true; return; fi
  echo "ttobak: open $URL in your browser"
}

collect() {
  if [[ -x local/collect.sh ]]; then
    echo "ttobak: running local/collect.sh"
    local/collect.sh || echo "ttobak: local/collect.sh failed (exit $?), the board shows the notes it has" >&2
  elif [[ -f local/collect.sh ]]; then
    bash local/collect.sh || echo "ttobak: local/collect.sh failed (exit $?)" >&2
  else
    echo "ttobak: no local/collect.sh, nothing to collect (see README, 'Run your own instance')"
  fi
}

export TTOBAK_CONFIG="$(config_file)"

# ── docker: the notes are COPIED into a named volume, never bind-mounted ──
dc() { docker compose "$@"; }

docker_sync() {
  local notes cfg
  notes="$(notes_dir)"; cfg="$(config_file)"
  [[ -d "$notes" ]] || die "notes folder not found: $notes"
  [[ -n "$(dc ps -q --status running ttobak 2>/dev/null)" ]] || die "the container is not running: ./ttobak.sh docker up"
  # stream a tar of the notes into the container, as its own user: a clean mirror, deletions included
  # '*/.*' skips hidden files and folders (./.git, ./x/.DS_Store) but not the top '.' itself
  tar -C "$notes" -cf - --exclude='*/.*' . | dc exec -T ttobak sh -c \
    'set -e; rm -rf /data/notes.new; mkdir /data/notes.new; tar -C /data/notes.new -xf - --no-same-owner
     rm -rf /data/notes.old; mv /data/notes /data/notes.old; mv /data/notes.new /data/notes; rm -rf /data/notes.old'
  dc exec -T ttobak sh -c 'cat > /data/ttobak.json.new && mv /data/ttobak.json.new /data/ttobak.json' < "$cfg"
  echo "ttobak: synced $(find "$notes" -name '*.md' -not -path '*/.*' | wc -l | tr -d ' ') notes from $notes -> volume ttobak-data ($(date +%H:%M:%S))"
}

docker_cmd() {
  command -v docker >/dev/null 2>&1 || die "docker not found"
  case "${1:-up}" in
    up)     dc up -d --build && sleep 1 && docker_sync && echo "ttobak: board on $URL" ;;
    sync)   docker_sync ;;
    watch)
      echo "ttobak: copying $(notes_dir) into the container at every change (Ctrl+C to stop)"
      local last="" now
      while true; do
        now="$( (find "$(notes_dir)" -type f -name '*.md' -printf '%P %T@ %s\n' 2>/dev/null || find "$(notes_dir)" -type f -name '*.md' -exec stat -f '%N %m %z' {} +) | sort; cat "$(config_file)")"
        now="$(printf '%s' "$now" | cksum)"
        if [[ "$now" != "$last" ]]; then docker_sync || true; last="$now"; fi
        sleep "${TTOBAK_WATCH_SECONDS:-3}"
      done ;;
    down)   dc down ;;
    logs)   dc logs -f --tail 50 ;;
    status) dc ps ;;
    *)      die "docker: unknown command '$1' (up, sync, watch, down, logs, status)" ;;
  esac
}

install_hooks() {
  local gitdir
  gitdir="$(git rev-parse --git-dir 2>/dev/null)" || die "not a git repository (an instance without .git needs no hook)"
  install -m 0755 scripts/hooks/pre-commit "$gitdir/hooks/pre-commit"
  touch "$gitdir/info/denylist"
  echo "ttobak: pre-commit guard installed. Add words that must never be committed to $gitdir/info/denylist"
}

cmd="${1:-start}"; [[ $# -gt 0 ]] && shift
case "$cmd" in
  start)  collect; (sleep 2; open_browser) & exec "$PY" ttobak.py serve --port "$PORT" ;;
  serve)  exec "$PY" ttobak.py serve "$@" ;;
  collect) collect ;;
  build|check|new|inbox) exec "$PY" ttobak.py "$cmd" "$@" ;;
  docker) docker_cmd "$@" ;;
  hooks)  install_hooks ;;
  -h|--help|help) sed -n '2,12p' "$0" ;;
  *) die "unknown command '$cmd' (try: ./ttobak.sh help)" ;;
esac

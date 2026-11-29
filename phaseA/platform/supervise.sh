#!/usr/bin/env bash
# Photo Locator — Phase A supervisor loop (plain nohup-style, works on this VM).
#
# Usage (from the project root, AFTER a merge decision — see RUNBOOK.md):
#   bash phaseA/platform/supervise.sh            # foreground, logs to logs/
#   nohup bash phaseA/platform/supervise.sh >/dev/null 2>&1 &
#
# What it does:
#   * Starts `python3 app.py --port 8001` (or $PHOTO_LOCATOR_CMD).
#   * Appends stdout/stderr to logs/server-YYYY-MM-DD.log (the repo's
#     existing log convention; a new file each day, UTC date).
#   * On exit, waits with exponential backoff (5s, 10s, 20s, 40s, 60s
#     cap), then restarts. After MAX_RESTARTS_PER_HOUR (default 6)
#     restarts inside one hour it stops and exits non-zero: >3 restarts
#     in a day is a bug to fix (plan section 7.5), not a routine to
#     accept, and an infinite restart loop would hide it.
#   * Records every start/crash in the SQLite store (server_events)
#     via store.py, so GET /api/health can report restarts_today.
#
# What it does NOT do:
#   * It does NOT install itself, enable itself at boot, or create a
#     cron job. Installing a supervisor is a deployment decision for
#     the parent agent / user. The 2026-11-16 decision declining a
#     local auto-restart check stands: this script is delivered, not
#     installed, and must not be wired into cron/systemd on this VM
#     without an explicit go-ahead.
#   * It does NOT replace persistence: a restart still loses nothing
#     only because jobs live in data/photo-locator.db (store.py).
#     Crash recovery (requeue interrupted deep jobs) runs at app
#     startup via Store.requeue_interrupted().
set -u

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
# ROOT is the project root when this script lives in phaseA/platform/.
# If invoked from elsewhere, PHOTO_LOCATOR_ROOT overrides it.
ROOT="${PHOTO_LOCATOR_ROOT:-$ROOT}"
PORT="${PHOTO_LOCATOR_PORT:-8001}"
DB="${PHOTO_LOCATOR_DB:-$ROOT/data/photo-locator.db}"
MAX_RESTARTS_PER_HOUR="${MAX_RESTARTS_PER_HOUR:-6}"
CMD="${PHOTO_LOCATOR_CMD:-python3 $ROOT/app.py --port $PORT}"

mkdir -p "$ROOT/logs"
RESTARTS_FILE="$ROOT/logs/.supervisor-restarts"
: > "$RESTARTS_FILE" 2>/dev/null || true

record_event() {
    # $1 = event (started|crashed|stopped), $2 = detail. Best effort
    # only: a store failure must never kill the supervisor loop, so
    # every error is swallowed here.
    python3 -c "
import sys; sys.path.insert(0, '$ROOT/phaseA/platform')
from store import Store
s = Store('$DB')
s.record_server_event('$1', '''$2''')
s.close()
" 2>/dev/null || true
}

log_line() {
    local log="$ROOT/logs/server-$(date -u +%F).log"
    echo "$(date -u +%FT%TZ) [supervisor] $*" >> "$log"
}

backoff=5
restarts_this_hour=0
hour_start=$(date +%s)

while true; do
    now=$(date +%s)
    if [ $((now - hour_start)) -ge 3600 ]; then
        hour_start=$now
        restarts_this_hour=0
        backoff=5
    fi
    log_file="$ROOT/logs/server-$(date -u +%F).log"
    log_line "starting: $CMD"
    record_event "started" "port=$PORT cmd=$CMD"
    # shellcheck disable=SC2086
    $CMD >> "$log_file" 2>&1
    code=$?
    log_line "exited code=$code"
    record_event "crashed" "exit_code=$code"
    restarts_this_hour=$((restarts_this_hour + 1))
    if [ "$restarts_this_hour" -ge "$MAX_RESTARTS_PER_HOUR" ]; then
        log_line "STOPPING: $restarts_this_hour restarts within one hour (cap $MAX_RESTARTS_PER_HOUR). Fix the crash, do not restart blindly."
        record_event "stopped" "restart cap reached: $restarts_this_hour/hour"
        exit 1
    fi
    log_line "restarting in ${backoff}s (restart $restarts_this_hour this hour)"
    sleep "$backoff"
    backoff=$((backoff * 2))
    if [ "$backoff" -gt 60 ]; then backoff=60; fi
done

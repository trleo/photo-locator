# Phase A Platform — runbook (supervisor + startup)

## Starting the server (unchanged, today)

```bash
cd ~/workspace/photo-locator-mvp
python3 app.py --port 8001
```

## Starting it with the Phase A store (after merge)

The merge itself is a parent-agent decision (see REPORT.md). After
merge, the app must, in this order, at startup:

1. Open the store: `Store("data/photo-locator.db")`.
2. Record `server_events` → `started`.
3. Run crash recovery: `store.requeue_interrupted()` — deep jobs
   left `running` go back to `queued` (or `failed` if attempts are
   exhausted); fast jobs left `processing` become `failed` with
   "Interrupted by server restart." Log the requeued list
   (`queue.requeued` event).
4. Start the worker loop (`queue.worker_loop`) in a thread/process
   with the production runner (wrapping `deep.run_deep`).
5. Serve HTTP as today, but reading/writing jobs through the store
   instead of the in-memory dicts.

## Supervisor loop (delivered, NOT installed)

```bash
# Foreground, for a watched session:
bash phaseA/platform/supervise.sh

# Background (only with an explicit go-ahead):
nohup bash phaseA/platform/supervise.sh >/dev/null 2>&1 &
```

Environment overrides: `PHOTO_LOCATOR_PORT` (default 8001),
`PHOTO_LOCATOR_DB` (default `data/photo-locator.db`),
`PHOTO_LOCATOR_CMD` (default `python3 app.py --port 8001`),
`MAX_RESTARTS_PER_HOUR` (default 6).
Logs go to `logs/server-YYYY-MM-DD.log` (existing convention).
The loop stops itself after the restart cap and exits 1 — that is
intentional: an infinite restart loop hides the bug.

**Do not install this as a cron job or a systemd unit on this VM
without an explicit go-ahead.** The 2026-11-16 decision declining
a local auto-restart check stands. The systemd unit
(`photo-locator.service`) is for the deployment host only.

## systemd (deployment host only)

```bash
sudo cp phaseA/platform/photo-locator.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now photo-locator
sudo systemctl status photo-locator
```

Edit `WorkingDirectory`, `User`, and the venv path in the unit to
match the host before enabling. The unit assumes Postgres is
available (`After=postgresql.service`) on the deployment host.

## Verifying Gate A by hand

```bash
# 1. Upload a photo, start a deep job, then kill the server mid-run.
# 2. Restart the server.
# 3. GET /api/deep/<id> must return the stored partial job (steps so
#    far, not "job not found"), and GET /api/health must show the
#    job requeued (queue_depth >= 1) and restarts_today incremented.
# 4. The requeued job must complete on the next worker pass.
```

## Stopping

`Ctrl-C` in the foreground, or `kill <pid>` for the background loop.
The supervisor records a `stopped` event only when it exits via
its restart cap; a manual kill is a plain process exit, and the
next start's crash recovery handles any interrupted job.

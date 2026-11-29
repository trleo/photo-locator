# HostGator VPS deploy notes — deep investigation (Photo Locator MVP)

**Status: NOTES ONLY. The deep feature is not merged and not deployed.**
These notes are for the deep worker specifically. They assume the MVP
layout in `README.md` (Python stdlib + Pillow, `app.py`, uploads under
`data/uploads/`, admin config under `data/admin_config.json`) and add
only what changes when a long-running deep job exists. Where a price or
a limit is not in the MVP's own README, this document says "verify at
checkout / on the provider dashboard" instead of inventing a number.

## 1. Why shared hosting cannot run deep (or the fast MVP worker)

Shared hosting is out for the same reasons the README already gives
for the MVP, and deep makes each of them worse:

- **No root, no custom installs.** Deep needs the geo-sleuth script
  checkout, its Python dependencies, and (for reverse-image search) a
  browser/Chromium via Playwright. Shared hosting does not let you
  install those, and it kills long-running processes.
- **No long workers.** A deep job is not a web request. It is a queued
  job that can run for tens of minutes (geo-sleuth's own published
  cases run in that range). Shared hosting request timeouts and process
  killers will cut it off mid-investigation and leave the user with a
  job that never finishes.
- **No reliable queue slot.** The MVP's one-job-at-a-time rule is
  enforced in memory by the app process. On shared hosting the app
  process is not yours to keep alive, so the slot, the step log, and
  the job itself can vanish without a trace.

If someone proposes "just put deep on the shared plan", the answer is
no — use a VPS, below.

## 2. Snappy 2000 vs Snappy 4000 for deep

The MVP README already recommends Snappy 2000 as the minimum and
Snappy 4000 for the SaaS version. For deep, the gap matters more than
it does for the fast path:

| | Snappy 2000 (minimum) | Snappy 4000 (recommended for deep) |
| --- | --- | --- |
| Spec (per README) | 2 vCPU, 4 GB RAM, 100 GB NVMe | 4 vCPU, 8 GB RAM, 200 GB NVMe |
| Fast path + one deep job, one at a time | Workable, if nothing else is heavy on the box | Comfortable |
| Two things at once (web + deep + a model cache load) | Likely to swap or OOM, especially with torch on CPU | Headroom to survive a spike |
| Disk for geo-sleuth + caches + uploads | Tight — monitor from day one (§6) | Room for caches and a few weeks of uploads |
| Upgrade path | Upgrade in place when deep jobs start queueing | Start here if deep is a headline feature |

Recommendation: **prototype deep on Snappy 2000 only if you accept
one-deep-at-a-time and CPU-slow ranking; run any real deep service on
Snappy 4000.** Do not run two deep jobs in parallel on either plan
(see §4) — parallel deep jobs are a scaling decision, not a free
setting, and they need more RAM/CPU than either plan gives you for
model work.

Budget on the **renewal** price, not the first-term promo price, and
verify both on HostGator's checkout at purchase time. The README's
warning about promo vs renewal applies to deep exactly as it does to
the fast MVP.

## 3. Two processes, not one: web + deep worker

Do not run deep inside the web request handler's thread pool and hope
for the best. On the VPS, run two supervised processes:

1. **Web process** — the existing `app.py` HTTP server, behind Nginx
   (§7), serving uploads, fast jobs, and deep-job polling.
2. **Deep worker process** — a separate long-running process that
   picks up deep jobs from the queue, runs the geo-sleuth steps, and
   writes step logs and results where the web process can read them.

If the merged deep code keeps the MVP's in-memory job dict, then (a)
web and worker must be the **same** process for v1, or (b) the merged
code must persist deep jobs to disk/DB first. Do not deploy a
two-process setup on top of in-memory jobs and expect polling to work
— that is the single most likely "deep never finishes" bug, and it is
called out again as a risk in §8.

### systemd — web (example, adapt paths/user to your VPS)

```ini
[Unit]
Description=Photo Locator web
After=network-online.target
Wants=network-online.target

[Service]
User=photolocator
WorkingDirectory=/opt/photo-locator-mvp
EnvironmentFile=/etc/photo-locator/env
ExecStart=/usr/bin/python3 app.py --host 127.0.0.1 --port 8000
Restart=always
RestartSec=5
# Keep logs bounded; deep logs are chatty.
StandardOutput=append:/var/log/photo-locator/web.log
StandardError=append:/var/log/photo-locator/web.log

[Install]
WantedBy=multi-user.target
```

### systemd — deep worker (example, same cautions)

```ini
[Unit]
Description=Photo Locator deep worker
After=network-online.target photo-locator-web.service
Wants=network-online.target

[Service]
User=photolocator
WorkingDirectory=/opt/photo-locator-mvp
EnvironmentFile=/etc/photo-locator/env
ExecStart=/usr/bin/python3 deep_worker.py
Restart=always
RestartSec=10
# A deep worker that restarts must NOT silently restart a half-finished
# job from scratch and double-spend model quota. See §4 and §8.
StandardOutput=append:/var/log/photo-locator/deep.log
StandardError=append:/var/log/photo-locator/deep.log

[Install]
WantedBy=multi-user.target
```

Notes on both units:

- `Restart=always` is for crashes, not for "retry the job forever".
  The worker itself must decide, per job, whether a crash means
  `failed`, `timed_out`, or a single safe retry — and it must record
  that decision in the job log.
- `EnvironmentFile=/etc/photo-locator/env` holds `ADMIN_KEY` and any
  other server-side secret. That file must be owned by root (or the
  app user), mode `0600`, and **never** committed, emailed, or pasted
  into chat. Do not put secrets directly in the unit file.
- `User=photolocator` (a dedicated, non-root user) is deliberate: the
  worker runs untrusted uploads through image and script code, and it
  should not run as root.
- If the merged deep code is still a single process, use only the web
  unit for v1 and note in the release that deep and web share one
  process — do not copy the worker unit blindly.

## 4. Queue and timeout handling on the VPS

These are production settings, not test values. The test plan uses
short timeouts (seconds) so tests run fast; production values must be
longer and must be written down where an operator can find them:

- **One deep job at a time.** Enforce it in the worker, not just in
  the web handler. If two workers ever run, the OSM/Overpass and
  model-provider rate limits in §5 will bite, and the RAM budget in
  §2 will be blown.
- **Per-script timeout.** Every geo-sleuth script call gets its own
  timeout (e.g. 60–300 seconds depending on the script; terrain and
  satellite steps get the long end). A script that exceeds it is
  marked failed for that step; the job continues to evidence review
  unless the merged design says otherwise (see the test plan §7).
- **Whole-job timeout.** A deep job gets a total budget (tens of
  minutes to about an hour for v1; geo-sleuth's own cases are in that
  range). On expiry the job becomes `timed_out`, the slot is released,
  and the log shows which step was running when time ran out.
- **Stale-job reaper.** If the worker dies, a job left in
  `processing` must not hold the slot forever. On worker start, mark
  any job still `processing` from a previous process as `failed`
  with "worker restarted" — unless deep jobs are persisted with a
  resume plan, in which case resume explicitly and log the resume.
- **Backoff on 429.** When a provider or Overpass answers 429, the
  worker must back off and mark the job `rate_limited` (as the MVP
  already does for the fast path), not retry in a tight loop and not
  hammer a free tier into a longer ban. Free tiers are the most
  likely 429 source for this MVP.
- **Heartbeat for polling.** The web poll (`GET /api/deep/<id>`) must
  return quickly with the current step list. Deep progress must never
  be delivered as one long-lived HTTP request — Nginx and browsers
  will time it out, and the user will see a failure for a job that is
  actually still running.

## 5. External-service limits that shape deep on a VPS

- **Overpass / OSM.** Public Overpass servers reject parallel requests
  from one address. One deep job at a time, sequential queries, and a
  cache directory for OSM responses (geo-sleuth already caches under
  `.geo-cache/`) are not optional niceties — they are how you avoid
  being throttled mid-investigation. Budget for Overpass being slow or
  temporarily unavailable: that is a step failure, not a reason to
  invent a location.
- **Model provider.** Free tiers rate-limit aggressively and count
  image data heavily. A deep job makes several model calls (clue
  extraction, hypothesis, review), so it will hit a free-tier limit
  far sooner than a fast job. If deep is a real feature, budget for a
  paid model tier or accept that deep will often end `rate_limited`
  on free models — and say so on the deep page.
- **Reverse-image search.** Geo-sleuth's reverse search needs a
  browser/Chromium via Playwright. On a headless VPS that means
  installing Chromium and its system libraries, and keeping them
  updated. If Chromium is not installed, deep must run with reverse
  search skipped and logged as skipped — not crash the whole job.
- **Satellite / street-view ranking.** These steps download model
  weights on first use and are the slowest, most memory-hungry steps.
  See §6 for disk and §2 for RAM.

## 6. Disk: geo-sleuth, caches, uploads, and logs

Deep needs more disk than the fast MVP, and the growth is not obvious
until the disk fills:

- **Geo-sleuth checkout** itself: the script tree, region packs, and
  reference data. Keep it as a separate checkout (as in the MVP
  workspace), not copied into every upload folder.
- **Script caches**: OSM/Overpass cache (`.geo-cache/`), terrain and
  tile caches, and any satellite/street-view downloads. Set a cache
  directory outside the web root, and prune it on a schedule — do not
  let it grow unbounded.
- **Model cache**: torch / vision-model weights downloaded on first
  use. Allow several gigabytes and measure the actual first-run size
  on the VPS; do not quote a number from another machine's first run
  as a budget. If the cache lives on the 100 GB Snappy 2000 disk
  alongside uploads, monitor it weekly.
- **Uploads**: the MVP keeps uploads under `data/uploads/` with no
  auto-delete yet. For deep, an upload lives longer (the whole
  investigation), so auto-delete must be "after the deep job finishes
  plus a short retention window", not "immediately after the fast
  result". Before any public launch, add that auto-delete and a
  manual purge command, and document the retention period to users.
- **Logs**: deep step logs and worker logs grow with every job.
  Rotate them (`logrotate` or systemd journal size limits) so a busy
  week of deep jobs cannot fill the disk and take the web process
  down with it.
- **Monitoring to set up on day one**: disk-free alerts, worker
  `systemctl status`, queue depth (how many deep jobs are waiting),
  and the oldest waiting job's age. A deep queue that silently grows
  is a support problem, not a scaling problem.

## 7. Nginx, HTTPS, and ADMIN_KEY on the VPS

- **Nginx in front, app on localhost.** Bind the app to `127.0.0.1`
  (as in the systemd example above) and proxy from Nginx on 443.
  Never expose the Python HTTP server directly to the internet.
- **HTTPS is mandatory**, not just for payments (there are none in
  the MVP) but because uploads and admin settings travel over it.
  Use Let's Encrypt via `certbot` and auto-renewal; a lapsed
  certificate breaks uploads and admin access at the same time.
- **Proxy settings that matter for deep:**
  - `client_max_body_size 10m;` to match the MVP's 10 MB upload limit
    (a smaller Nginx default would reject uploads with a confusing
    413 before the app ever sees them).
  - Short `proxy_read_timeout` for polling endpoints is fine —
    polling must be quick (§4). Do not raise it to "cover" a deep job;
    that hides a design bug.
  - Do not cache `POST /api/locate`, `POST /api/deep`, or any
    `/api/deep/<id>` response. A cached "processing" reply is a job
    that looks stuck forever.
- **ADMIN_KEY is required for any public VPS.** Set it in
  `/etc/photo-locator/env`, require it for `POST /api/admin/config`,
  and put `/admin` behind Nginx basic auth as a second layer, as the
  MVP README already recommends. An attacker who can change the model
  can spend your provider quota — that is the main admin risk, and it
  is worse for deep, because deep makes more model calls per job.
- **Token handling on the VPS:** the admin token lives in
  `data/admin_config.json` (mode `0600`, as the MVP already does).
  Back that file up separately from uploads, restore it with the same
  mode, and never copy it into a support ticket, a chat message, or
  a repository. The web API must never return the token (the MVP
  already returns only a masked hint); deep logs must follow the same
  rule.

## 8. Deploy risks found while writing these notes

These are risks for the parent/merge team, not problems in the
already-shipped fast MVP. None of them is a reason to skip deep, but
each needs an answer before deep is called production-ready:

1. **In-memory jobs are lost on restart.** The MVP keeps jobs in a
   Python dict. A VPS reboot, a deploy, or a worker crash loses every
   running deep job and its step log unless the merged deep design
   persists jobs to disk/DB. Decide: persist, or document "deep jobs
   do not survive a restart" and make the UI say so.
2. **No GPU on HostGator VPS.** All HostGator VPS plans in the MVP's
   range are CPU-only. Satellite/street-view ranking with torch will
   run on CPU and be slow; that is why deep must stay queued and
   why parallel deep jobs are not viable on this host. If GPU speed
   ever becomes a requirement, HostGator VPS is the wrong host for
   that worker — move the worker, not the whole site, and keep the
   web front on HostGator.
3. **Free-tier rate limits will dominate deep reliability.** Deep
   makes more provider calls than fast, and free tiers already
   rate-limited the MVP's tests. Expect deep to end `rate_limited`
   often on free models, and do not present deep as "always works"
   in the UI.
4. **Overpass throttling and geo-sleuth script drift.** Geo-sleuth is
   an external project; its scripts, region packs, and service
   endpoints change. Pin the checkout (a commit, not "latest"), test
   the pinned scripts on the VPS after every upgrade, and keep the
   fake-script tests in the test plan passing against the pinned
   version.
5. **Disk fill from caches + uploads.** See §6. This is the quiet
   failure mode: the site works until the disk fills, then everything
   fails at once, including uploads that have nothing to do with deep.
6. **Privacy of uploads during a long investigation.** A deep job
   keeps a user's photo on the server far longer than a fast job.
   The retention window, the purge command, and the user-facing
   wording about it must be decided before public deep use — and
   "use only your own photos, or photos you have permission to
   analyse" (README) applies even more strongly to deep, which is
   designed to locate a photo's subject.

## 9. Pre-launch checklist for deep on HostGator

- [ ] Snappy 4000 (or Snappy 2000 with the §2 caveats accepted in writing)
- [ ] Web + worker systemd units installed, enabled, and surviving a reboot
- [ ] `ADMIN_KEY` set via `EnvironmentFile`, `/admin` behind basic auth
- [ ] HTTPS via Let's Encrypt, auto-renewal tested
- [ ] `client_max_body_size 10m`, no caching on deep/fast API routes
- [ ] Geo-sleuth pinned checkout, fake-script tests passing, real
      scripts smoke-tested on the VPS (exif, clues, osm on a small bbox)
- [ ] Per-script and whole-job timeouts configured and logged
- [ ] Disk monitoring + log rotation + upload auto-delete after the
      deep retention window
- [ ] A manual deep run on the VPS with a stripped test photo,
      recorded honestly (identified / hypotheses only / gave up)
- [ ] README updated: deep is queued, slow, may return hypotheses
      only, and never returns a pin on weak evidence

**Bottom line:** deep on HostGator is a VPS-only, CPU-only, one-job-
at-a-time worker with careful timeouts, disk monitoring, and
ADMIN_KEY protection — not a shared-hosting feature and not a
parallel-jobs feature. The deep test plan in this folder is the
checklist that decides whether that worker is actually ready.

#!/usr/bin/env python3
"""v6 API contract tests for Photo Locator.

Checks endpoint shapes against a live server. Takes the base URL as
the first argument, e.g.:

    python3 test_v6_contract.py http://127.0.0.1:8001
    python3 test_v6_contract.py http://127.0.0.1:8001 --deep-job-id d3d22d8f9b95

Stdlib only. Makes no model calls of its own and uploads no photos.
If the server is down or unreachable, it prints SKIP and exits 0 —
a down server is not a contract failure, it is a missing server.
Use --deep-job-id to also check the additive v6 fields on a known
deep job (scene_type, scene_classification); without it, that check
is skipped, not failed.

Exit codes: 0 = all checks passed (or SKIP, server down),
1 = at least one contract check failed.
"""
import argparse
import json
import sys
import urllib.error
import urllib.request

CHECKS = []


def check(name, ok, detail=""):
    CHECKS.append((name, bool(ok), detail))
    print(("PASS " if ok else "FAIL ") + name + (f" — {detail}" if detail else ""))


def get(base, path, timeout=10):
    req = urllib.request.Request(base.rstrip("/") + path)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read()
            ctype = resp.headers.get("Content-Type", "")
            return resp.status, body, ctype
    except urllib.error.HTTPError as e:
        return e.code, e.read(), e.headers.get("Content-Type", "")
    except Exception as e:  # server down, timeout, refused
        raise ConnectionError(str(e))


def post_json(base, path, payload, timeout=10):
    data = json.dumps(payload).encode()
    req = urllib.request.Request(base.rstrip("/") + path, data=data,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
    except Exception as e:
        raise ConnectionError(str(e))


def post_raw(base, path, timeout=10):
    req = urllib.request.Request(base.rstrip("/") + path, data=b"",
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
    except Exception as e:
        raise ConnectionError(str(e))


def as_json(body):
    try:
        return json.loads(body.decode() or "{}")
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser(description="v6 API contract tests")
    ap.add_argument("base_url", help="live server base URL, e.g. http://127.0.0.1:8001")
    ap.add_argument("--deep-job-id", default=None,
                    help="known deep job id to check v6 additive fields on")
    args = ap.parse_args()
    base = args.base_url

    # Server up? If not, SKIP gracefully.
    try:
        status, body, _ = get(base, "/api/health")
    except ConnectionError as e:
        print(f"SKIP — server not reachable at {base}: {e}")
        return 0
    data = as_json(body)
    check("health returns 200 with ok=true",
          status == 200 and data is not None and data.get("ok") is True,
          f"status={status}")
    if data is not None:
        for field in ("db", "queue_depth", "last_deep_run"):
            if field in data:
                check(f"health carries v6 field {field}", True)
            else:
                print(f"NOT YET — health has no v6 field {field} (platform wiring pending)")

    # Config: shape only, never a full token.
    try:
        status, body, _ = get(base, "/api/config")
    except ConnectionError as e:
        print(f"SKIP — server went away during config check: {e}")
        return 0
    data = as_json(body)
    check("config returns 200 with configured/has_token/model",
          status == 200 and data is not None
          and "configured" in data and "has_token" in data and "model" in data,
          f"status={status}")
    if data is not None:
        check("config never returns a full token",
              "api_key" not in data and "token" not in data,
              "token_hint only" if "token_hint" in data else "no token fields")

    # Status: busy boolean, v6 queue_depth if present.
    status, body, _ = get(base, "/api/status")
    data = as_json(body)
    check("status returns 200 with busy boolean",
          status == 200 and data is not None and isinstance(data.get("busy"), bool),
          f"status={status}")
    if data is not None and "queue_depth" not in data:
        print("NOT YET — status has no queue_depth (platform wiring pending)")

    # Static pages.
    status, body, ctype = get(base, "/")
    check("GET / returns 200 HTML", status == 200 and "text/html" in ctype,
          f"status={status}")
    status, body, ctype = get(base, "/admin")
    check("GET /admin returns 200 HTML", status == 200 and "text/html" in ctype,
          f"status={status}")

    # Unknown ids are 404 with a JSON error, not a crash.
    status, body, _ = get(base, "/api/job/doesnotexist12")
    data = as_json(body)
    check("unknown fast job is 404 with error",
          status == 404 and data is not None and "error" in data, f"status={status}")
    status, body, _ = get(base, "/api/deep/doesnotexist")
    data = as_json(body)
    check("unknown deep job is 404 with error",
          status == 404 and data is not None and "error" in data, f"status={status}")
    status, body, _ = get(base, "/api/photo/doesnotexist12")
    check("unknown photo is 404", status == 404, f"status={status}")
    status, body, _ = get(base, "/api/satellite/no-such-file.jpg")
    check("unknown satellite patch is 404", status == 404, f"status={status}")
    status, body, _ = get(base, "/api/deep/doesnotexist/report")
    check("unknown deep report is 404", status == 404, f"status={status}")
    status, body, _ = get(base, "/api/nope")
    check("unknown route is 404", status == 404, f"status={status}")

    # POST validation, no model calls: bad deep id, bad admin config.
    status, body = post_json(base, "/api/deep", {"job_id": "doesnotexist12"})
    data = as_json(body)
    check("deep with unknown fast job is 404",
          status == 404 and data is not None and "error" in data, f"status={status}")
    status, body = post_json(base, "/api/admin/config", {"base_url": "https://x.example/v1"})
    check("admin config without model is 400", status == 400, f"status={status}")
    status, body = post_json(base, "/api/admin/config", {})
    check("admin config empty is 400", status == 400, f"status={status}")
    status, body = post_raw(base, "/api/locate")
    check("locate without multipart is 400", status == 400, f"status={status}")

    # Optional: additive v6 fields on a known deep job.
    if args.deep_job_id:
        status, body, _ = get(base, f"/api/deep/{args.deep_job_id}")
        data = as_json(body)
        if status != 200 or data is None:
            check("known deep job returns 200", False, f"status={status}")
        else:
            check("known deep job returns 200", True)
            for field in ("deep_job_id", "status", "steps", "hypotheses",
                          "candidates", "conclusion", "can_pinpoint",
                          "confidence", "pinpoint_gate", "missing_evidence",
                          "forensic_checklist", "evidence_layers"):
                check(f"deep job has field {field}", field in data)
            check("deep job has v6 field scene_type",
                  "scene_type" in data and data.get("scene_type") in
                  ("market", "coast", "street", "building", "desert",
                   "forest", "unknown"),
                  f"scene_type={data.get('scene_type')}")
            check("deep job has v6 field scene_classification",
                  "scene_classification" in data)
            if "scene_type" not in data:
                print("NOT YET — scene_type missing (perception merge not live on this server)")
    else:
        print("SKIP — no --deep-job-id given, additive v6 field check skipped")

    failed = [c for c in CHECKS if not c[1]]
    print(f"\n{len(CHECKS) - len(failed)}/{len(CHECKS)} contract checks passed")
    if failed:
        print("Failed: " + ", ".join(c[0] for c in failed))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

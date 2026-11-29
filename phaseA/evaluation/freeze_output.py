#!/usr/bin/env python3
"""Freeze a solver output before scoring — Evaluation stream (Phase A).

Stdlib only. A solver run's output must be frozen (copied, hashed,
timestamped, append-only) BEFORE any scoring happens. Scoring reads
the frozen copy, never a live file the solver could still edit.

Usage:
  python3 freeze_output.py --solver-output <run output json> --run-id <id>
  # writes frozen/<run_id>.json and appends to frozen/manifest.jsonl
"""

import argparse
import hashlib
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def main(argv=None):
    ap = argparse.ArgumentParser(description="Freeze a solver output before scoring.")
    ap.add_argument("--solver-output", required=True)
    ap.add_argument("--run-id", required=True)
    args = ap.parse_args(argv)

    src = Path(args.solver_output)
    if not src.is_file():
        print(f"REFUSED: no such file: {src}", file=sys.stderr)
        return 2
    frozen_dir = HERE / "frozen"
    frozen_dir.mkdir(exist_ok=True)
    dest = frozen_dir / f"{args.run_id}.json"
    if dest.exists():
        print(f"REFUSED: frozen output {dest} already exists. "
              "Frozen outputs are never overwritten; use a new run id.",
              file=sys.stderr)
        return 3
    shutil.copyfile(src, dest)
    record = {
        "run_id": args.run_id,
        "frozen_at": datetime.now(timezone.utc).isoformat(),
        "source_file": str(src),
        "frozen_file": str(dest),
        "sha256": sha256_file(dest),
    }
    with open(frozen_dir / "manifest.jsonl", "a") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    print(json.dumps(record, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

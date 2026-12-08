#!/usr/bin/env python3
"""Run SAW and record proof status tied to the verified bitcode."""

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / "reports"


def main():
    REPORTS.mkdir(exist_ok=True)
    environment = os.environ.copy()
    environment["CRYPTOLPATH"] = str(ROOT / "vendor/cryptol-specs")
    saw = environment.get("SAW", "saw")
    report = REPORTS / "saw-status.json"
    report.write_text(json.dumps({"status": "running"}, indent=2) + "\n")
    command = [
        saw, "--no-color", "--detect-vacuity",
        "--summary-format", "json",
        "--summary", str(REPORTS / "saw-summary.json"), "equivalence.saw",
    ]
    with (REPORTS / "saw.log").open("w") as log:
        process = subprocess.Popen(
            command, cwd=ROOT / "proof", env=environment,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        )
        for line in process.stdout:
            print(line, end="", flush=True)
            log.write(line)
            log.flush()
        status = process.wait()
    bitcode = ROOT / "build/sbox.bc"
    version = subprocess.run([saw, "--version"], capture_output=True, text=True, check=True)
    report.write_text(json.dumps({
        "status": "passed" if status == 0 else "failed",
        "exit_code": status,
        "bitcode_sha256": hashlib.sha256(bitcode.read_bytes()).hexdigest(),
        "saw_version": (version.stdout + version.stderr).strip(),
        "cryptol_specs_commit": json.loads(
            (ROOT / "vendor/cryptol-specs/UPSTREAM.json").read_text()
        )["commit"],
        "obligations": [
            "forall input : [8]. sbox_table(input) == reference(input)",
            "forall input : [8]. sbox_ct(input) == reference(input)",
            "forall input : [8]. sbox_equivalent(input) == 1",
        ],
    }, indent=2) + "\n")
    sys.exit(status)


if __name__ == "__main__":
    main()

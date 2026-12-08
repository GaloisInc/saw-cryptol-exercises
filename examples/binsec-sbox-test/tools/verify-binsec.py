#!/usr/bin/env python3
"""Require secure/complete CT analysis and an insecure table lookup witness."""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / "reports"


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def complete_exploration(stats):
    exploration = stats.get("Exploration", {})
    paths = exploration.get("paths", {})
    completed = paths.get("completed", {})
    discontinued = paths.get("discontinued", {})
    required_discontinued = {
        "enumeration_limit", "error", "max_depth", "non_executable_code",
        "unresolved_formula",
    }
    return (
        exploration.get("instructions", 0) > 0
        and exploration.get("unique_insts", 0) > 0
        and paths.get("total", 0) > 0
        and paths.get("pending") == 0
        and completed.get("halt", 0) > 0
        and completed.get("cut") == 0
        and completed.get("assertion_failure") == 0
        and completed.get("unsatisfiable_assumption") == 0
        and required_discontinued <= discontinued.keys()
        and all(value == 0 for value in discontinued.values())
    )


def leak_witnesses(stats, output):
    report = stats.get("CT report", {})
    addresses = set(report.get("Instructions status", {}).get("insecure", []))
    memory_leaks = set(re.findall(
        r"Instruction (0x[0-9a-fA-F]+) has memory access leak", output
    ))
    witnesses = []
    for address, model in report.get("Insecurity models", {}).items():
        first = model.get("secret1", {}).get("secret_input", [])
        second = model.get("secret2", {}).get("secret_input", [])
        if (
            address in addresses & memory_leaks
            and len(first) == len(second) == 1
            and first != second
            and all(0 <= int(value, 16) <= 255 for value in first + second)
        ):
            witnesses.append({
                "instruction": address,
                "secret_input_1": first[0],
                "secret_input_2": second[0],
                "public": model.get("public", {}),
            })
    return witnesses


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--implementation", choices=["all", "ct", "table"], default="all")
    args = parser.parse_args()
    REPORTS.mkdir(exist_ok=True)
    executable = os.environ.get("BINSEC") or shutil.which("binsec")
    report_path = REPORTS / (
        "binsec-status.json" if args.implementation == "all"
        else f"binsec-{args.implementation}-status.json"
    )
    if not executable:
        report_path.write_text(json.dumps({
            "status": "blocked",
            "reason": "Binsec was not found. Put it on PATH or set BINSEC to its executable.",
            "analyses": {"ct": "not_run", "table": "not_run"},
        }, indent=2) + "\n")
        print("Binsec was not found; no constant-time check has run.", file=sys.stderr)
        return 1

    executable = str(Path(shutil.which(executable) or executable).resolve())
    environment = os.environ.copy()
    environment["PATH"] = str(Path(executable).parent) + os.pathsep + environment.get("PATH", "")
    version = subprocess.run(
        [executable, "-version"], env=environment, capture_output=True, text=True, check=True,
    )
    results = {}
    report = {
        "status": "running", "executable": executable,
        "version": (version.stdout + version.stderr).strip(),
        "executable_sha256": sha256(Path(executable)),
        "features": ["control-flow", "memory-access"],
        "analyses": results,
    }
    report_path.write_text(json.dumps(report, indent=2) + "\n")
    for implementation, expected in [("ct", "secure"), ("table", "insecure")]:
        if args.implementation not in ["all", implementation]:
            continue
        binary = ROOT / f"build/sbox_{implementation}.elf"
        config = "proof/binsec.ini" if implementation == "ct" else "proof/binsec-table.ini"
        stats_path = REPORTS / f"binsec-{implementation}.toml"
        stats_path.unlink(missing_ok=True)
        command = [
            executable, "-no-color", "-sse", "-sse-no-screen", "-checkct",
            "-checkct-features", "control-flow,memory-access",
            "-checkct-stats-file", f"reports/binsec-{implementation}.toml",
            "-sse-seed", "0",
            "-smt-solver", "z3", "-sse-depth", "10000",
            "-sse-timeout", "120", "-sse-script", config,
            f"build/sbox_{implementation}.elf",
        ]
        print(" ".join(command), flush=True)
        try:
            completed = subprocess.run(
                command, cwd=ROOT, env=environment, capture_output=True, text=True, timeout=150,
            )
            output = completed.stdout + completed.stderr
            exit_code = completed.returncode
        except subprocess.TimeoutExpired as error:
            output = (error.stdout or b"").decode() + (error.stderr or b"").decode()
            output += "\nVerification runner timed out.\n"
            exit_code = None
        except OSError as error:
            output = str(error) + "\n"
            exit_code = None
        print(output, end="", flush=True)
        (REPORTS / f"binsec-{implementation}.log").write_text(output)

        verdicts = re.findall(
            r"Program status is\s*:\s*(secure|insecure|unknown)", output, re.IGNORECASE
        )
        verdict = verdicts[-1].lower() if verdicts else "unrecognized"
        try:
            stats = tomllib.loads(stats_path.read_text())
        except (OSError, tomllib.TOMLDecodeError):
            stats = {}
        complete = complete_exploration(stats)
        instruction_status = stats.get("CT report", {}).get("Instructions status", {})
        witnesses = leak_witnesses(stats, output)
        check_counts = {}
        for kind in ["control flow", "memory access"]:
            matches = re.findall(rf"(\d+) / (\d+) {kind} checks pass", output)
            if matches:
                check_counts[kind] = tuple(map(int, matches[-1]))
        all_checks_pass = (
            len(check_counts) == 2
            and all(passed == total and total > 0 for passed, total in check_counts.values())
        )
        # A detected leak is sufficient to disprove CT even if exploration stops.
        # A secure claim additionally requires complete exploration.
        accepted = (
            exit_code == 0 and verdict == expected
            and (
                bool(witnesses) if implementation == "table"
                else complete and all_checks_pass
                and instruction_status.get("insecure") == []
                and instruction_status.get("unknown") == []
            )
        )
        results[implementation] = {
            "status": "passed" if accepted else "failed",
            "expected": expected,
            "verdict": verdict,
            "complete": complete,
            "instructions": stats.get("Exploration", {}).get("unique_insts", 0),
            "check_counts": check_counts,
            "witnesses": witnesses,
            "exit_code": exit_code,
            "binary_sha256": sha256(binary),
            "config_sha256": sha256(ROOT / config),
            "command": command,
            "log": f"reports/binsec-{implementation}.log",
            "statistics": f"reports/binsec-{implementation}.toml",
        }
        report_path.write_text(json.dumps(report, indent=2) + "\n")

    report["status"] = (
        "passed" if all(result["status"] == "passed" for result in results.values())
        else "failed"
    )
    report_path.write_text(json.dumps(report, indent=2) + "\n")
    return 0 if report["status"] == "passed" else 1


if __name__ == "__main__":
    sys.exit(main())

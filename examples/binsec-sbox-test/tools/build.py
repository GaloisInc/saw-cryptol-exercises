#!/usr/bin/env python3
"""Build verified LLVM bitcode and freestanding Linux x86-64 ELF harnesses."""

import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "build"
REPORTS = ROOT / "reports"
TARGET = "x86_64-pc-linux-gnu"


def run(command):
    print(" ".join(str(part) for part in command), flush=True)
    subprocess.run(command, cwd=ROOT, check=True)


def elf_linker():
    configured = os.environ.get("ELF_LD")
    if configured:
        executable = shutil.which(configured) or configured
        return [executable, "-flavor", "gnu"] if "rust-lld" in executable else [executable]
    if executable := shutil.which("ld.lld"):
        return [executable]
    rustc = shutil.which("rustc")
    if not rustc:
        cargo_home = Path(os.environ.get("CARGO_HOME") or Path.home() / ".cargo")
        rustc = shutil.which(str(cargo_home / "bin" / "rustc"))
    if rustc:
        sysroot = Path(
            subprocess.check_output([rustc, "--print", "sysroot"], text=True).strip()
        )
        candidates = sorted(sysroot.glob("lib/rustlib/*/bin/rust-lld"))
        if candidates:
            return [str(candidates[0]), "-flavor", "gnu"]
    raise SystemExit("An ELF linker is required. Set ELF_LD to ld.lld or rust-lld.")


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    BUILD.mkdir(exist_ok=True)
    REPORTS.mkdir(exist_ok=True)
    upstream = json.loads((ROOT / "vendor/cryptol-specs/UPSTREAM.json").read_text())
    for filename, expected in upstream["sha256"].items():
        if sha256(ROOT / "vendor/cryptol-specs" / filename) != expected:
            raise SystemExit(f"The vendored reference has changed: {filename}")
    compiler = os.environ.get("CLANG", "clang")
    common = [
        compiler, f"--target={TARGET}", "-O2", "-std=c11", "-ffreestanding",
        "-fno-stack-protector", "-fno-pic", "-fno-pie", "-fno-vectorize",
        "-fno-slp-vectorize", "-ffunction-sections", "-fdata-sections",
        "-Wall", "-Wextra", "-Werror", "-Isrc",
    ]
    run([*common, "-emit-llvm", "-c", "src/sbox.c", "-o", "build/sbox.bc"])
    # The object is generated from the exact bitcode supplied to SAW.
    run([compiler, f"--target={TARGET}", "-O2", "-fno-pic", "-fno-pie",
         "-ffunction-sections", "-fdata-sections",
         "-c", "build/sbox.bc", "-o", "build/sbox.o"])
    linker = elf_linker()
    for implementation in ["ct", "table"]:
        harness = f"build/harness_{implementation}.o"
        executable = f"build/sbox_{implementation}.elf"
        run([*common, f"-DSBOX_IMPL=sbox_{implementation}", "-c", "src/harness.c",
             "-o", harness])
        run([*linker, "-m", "elf_x86_64", "-static", "-e", "_start",
             "--build-id=none", "--gc-sections", "-o", executable,
             harness, "build/sbox.o"])
    artifacts = [
        "src/sbox.c", "src/sbox.h", "src/harness.c", "proof/SBox.cry",
        "proof/equivalence.saw", "build/sbox.bc", "build/sbox.o",
        "build/sbox_ct.elf", "build/sbox_table.elf",
        "vendor/cryptol-specs/UPSTREAM.json",
    ]
    artifacts.extend(f"vendor/cryptol-specs/{name}" for name in upstream["sha256"])
    manifest = {
        "target": TARGET,
        "compiler": subprocess.check_output([compiler, "--version"], text=True).strip(),
        "compile_flags": common[1:],
        "linker": subprocess.check_output([*linker, "--version"], text=True).strip(),
        "cryptol_specs_commit": upstream["commit"],
        "sha256": {name: sha256(ROOT / name) for name in artifacts},
    }
    (REPORTS / "build.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print("Built LLVM bitcode and both Linux x86-64 ELF harnesses.")


if __name__ == "__main__":
    main()

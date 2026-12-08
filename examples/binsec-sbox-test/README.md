# AES S-box: equivalence and constant-time proofs

This project contains two C implementations of the AES byte S-box:

- `sbox_ct` uses fixed unsigned operations to compute the finite-field inverse
  and affine transformation. It has no secret-indexed table.
- `sbox_table` indexes a 256-byte table with the secret input.

**All five verification obligations have passed.** Both implementations compute
the same AES S-box for every byte. Binsec proves that the arithmetic
implementation satisfies its constant-time model and produces a concrete
memory-access leak for the table implementation.

## What has been proved

| Claim | Tool and evidence | Result |
| --- | --- | --- |
| `sbox_table(x) == reference(x)` for every 8-bit `x` | SAW, [equivalence.saw](proof/equivalence.saw) | Proved |
| `sbox_ct(x) == reference(x)` for every 8-bit `x` | SAW, [equivalence.saw](proof/equivalence.saw) | Proved |
| `sbox_ct(x) == sbox_table(x)` for every 8-bit `x` | SAW, the `sbox_equivalent` wrapper | Proved |
| Secret input does not affect control flow or memory addresses in the arithmetic harness | Binsec `checkct`, [binsec.ini](proof/binsec.ini) | Secure; complete exploration |
| Secret input affects a memory address in the table harness | Binsec `checkct`, [binsec-table.ini](proof/binsec-table.ini) | Insecure; concrete witness |

The functional proofs cover all 256 input values, including zero. They do not
restrict the input or assume either implementation's correctness.

The constant-time claim concerns the compiled **Linux x86-64 ELF binary** and
the control-flow/memory-address leakage model described below.

## Run the proofs

Run these commands from the project root:

```sh
# Build optimized LLVM bitcode and both Linux x86-64 ELF executables.
make build

# Prove both implementations match Cryptol, then prove their equivalence.
make verify-functional

# Prove the arithmetic binary's constant-time property.
make verify-ct

# Find and record the table binary's memory-access leak.
make verify-table

# Run both Binsec checks together.
make verify-binsec

# Build and run all five obligations.
make verify
```

Each proof target builds its inputs first. `verify-table` succeeds when Binsec
reports `insecure` and supplies a concrete witness with two different secret
inputs. A `secure` verdict for the table implementation fails this target.

`make verify` succeeds only when the three functional proofs and both expected
Binsec outcomes pass. Unknown results, errors, timeouts, missing reports, and
unrecognized output fail verification. The secure result additionally requires
a nonempty, complete exploration with no cut or discontinued paths, failed
assertions, unknown instruction checks, or incomplete memory/control-flow checks.

### Installed-tool assumptions

The experiment assumes the following tools are already installed and available
on `PATH`, or selected through the executable overrides below:

- Python 3.11 or newer and `make`.
- SAW, Cryptol, and Z3.
- Clang that emits bitcode supported by the selected SAW installation.
- An ELF linker: `ld.lld`, or `rust-lld` from an installed Rust toolchain.
- Binsec with the SSE engine and `checkct` plugin.

The build cross-compiles on macOS without a container or a Linux C runtime.
`tools/build.py` automatically checks for `ld.lld` and then Rust's linker.
It looks for `rustc` on `PATH`, then in `$CARGO_HOME/bin` (defaulting to
`~/.cargo/bin`), so a standard Rust installation works even when its binaries
are not on `PATH`.

The validated environment uses:

| Tool | Version |
| --- | --- |
| SAW | `1.5.0.99`, commit `7e2e1b152` |
| Cryptol | `3.5.0.99`, commit `df6db32e2371dc90b90bd56e4e1c63049e4bb376` |
| Compiler | Apple Clang `21.0.0` |
| ELF linker | Rust LLD `22.1.2` |
| Binsec | `0.11.3` |

The tested Clang bitcode loads successfully in this SAW development build.

An existing Binsec installation can be selected explicitly:

```sh
BINSEC=/absolute/path/to/binsec make verify
```

The runner uses `BINSEC` when set and otherwise finds `binsec` on `PATH`.
For an opam installation, activate its environment before running the experiment
or set `BINSEC` to the installed executable.

`CLANG`, `SAW`, `ELF_LD`, and `PYTHON` can select the other tool executables.
The Makefile prefers an installed Python 3.11–3.14 executable over an older
system `python3`, because the Binsec report reader uses the standard TOML parser.

## How the functional proofs work

[SBox.cry](proof/SBox.cry) exposes `AES128::SBox` from the unmodified
`cryptol-specs` reference as `[8] -> [8]`. The S-box itself is independent of
the AES key size.

The required upstream files and their license are vendored at commit
`9740d622ba892f05f9840b4dca20b7a98b484b9d`. Their provenance and SHA-256 hashes
are in [UPSTREAM.json](vendor/cryptol-specs/UPSTREAM.json). The build checks those
hashes before using the reference.

The SAW script creates an unrestricted symbolic 8-bit input, executes each LLVM
function, and requires its return value to equal the Cryptol result. The table
and arithmetic functions are verified independently.

It then verifies this C wrapper using the two already-proved contracts:

```c
uint8_t sbox_equivalent(uint8_t input)
{
    return (uint8_t)(sbox_ct(input) == sbox_table(input));
}
```

### Why the SAW proof expects a hard-coded `1`

The equivalence contract contains:

```saw
llvm_return (llvm_term {{ 1 : [8] }});
```

This is the expected return value that SAW must prove. C encodes a true equality
comparison as `1`, so proving that the wrapper returns `1` for every byte proves
that the functions are equivalent. The two function contracts used during this
step were independently checked against Cryptol earlier in the script.

If the wrapper returned false, or either implementation failed to match the
reference, verification would fail. Vacuity detection is enabled.

## How the Binsec proofs work

[harness.c](src/harness.c) reads a byte from `secret_input`, calls the selected
implementation, writes its result to a fixed internal address, and calls
`analysis_done`.

Both Binsec configurations:

- Start at `_start` with a public concrete stack pointer.
- Mark the entire input byte secret, with no restrictions on its value.
- Halt at `analysis_done` and explicitly explore all paths.
- Check `control-flow` and `memory-access` leakage.

The table configuration also initializes `.rodata` from the ELF file. The
arithmetic executable has no table section to initialize.

The arithmetic analysis completes one path covering **889 machine instructions**:
all **27 memory-access checks** and its **one control-flow check** pass. The
table analysis completes one path covering **9 instructions** and finds the
secret-indexed load at **`0x2012a2`** in the validated build.

The table's TOML report records the leaking instruction, common public inputs,
and two different secret-input values. The differing lookup addresses are
`lookup + secret_input_1` and `lookup + secret_input_2`. These addresses and
instruction counts belong to this build; another compiler may produce different
ones.

The analysis uses a path-depth limit of 10,000 instructions and a 120-second
timeout. Neither limit interrupts these executions. The runner checks the
statistics and completion state, so the bounds do not silently narrow a
successful secure claim.

## Reports and proof boundaries

Generated files are under `build/` and `reports/`:

| File | Contents |
| --- | --- |
| `build/sbox.bc` | Optimized LLVM module verified by SAW |
| `build/sbox_ct.elf`, `build/sbox_table.elf` | Binaries analyzed by Binsec |
| `reports/build.json` | Compiler/linker versions, flags, reference commit, and artifact hashes |
| `reports/saw.log` | Functional proof execution log |
| `reports/saw-summary.json` | SAW proof results and dependencies |
| `reports/saw-status.json` | Functional status tied to the bitcode hash |
| `reports/binsec-status.json` | Both Binsec outcomes, versions, counts, witnesses, and artifact hashes |
| `reports/binsec-ct.log`, `reports/binsec-table.log` | Binsec execution logs |
| `reports/binsec-ct.toml`, `reports/binsec-table.toml` | Exploration statistics and leakage models |

Individual Binsec targets also write `reports/binsec-ct-status.json` or
`reports/binsec-table-status.json`.

SAW proves functional correctness of LLVM semantics. The implementation object
is generated from the same bitcode supplied to SAW. The C frontend, subsequent
compiler transformations, and linker are trusted for preservation of functional
behavior. Binsec independently checks the resulting binary's leakage behavior.

The constant-time model compares executions with different secret bytes and the
same public machine state. It observes control flow and memory addresses, while
allowing computed values to depend on the secret. The harness's output store has
a fixed address; its stored byte is not a leakage observation in this model.

The analyzed scope runs from `_start` to `analysis_done`; it excludes operating
system startup and execution after that point. The proofs rely on the specified
initialization and the implementations of Cryptol, SAW, Binsec, and the solver.
They do not establish identical wall-clock timing on every processor or cover
speculation, power, electromagnetic leakage, or other physical side channels.

# AES round verification exercise

Specify and verify a C implementation of one regular AES encryption round
using Cryptol and SAW. The C code is complete in both directories:

- `aes_round_ex/`: exercise with Cryptol and SAW TODOs.
- `aes_round_sol/`: completed specification, proofs, and explanation.
- `cryptol-specs/`: pinned GaloisInc/cryptol-specs Git submodule.
- `tests/`: native C tests shared by both implementations.

The reference comes directly from Galois's
[`AES/Specification.cry`](cryptol-specs/Primitive/Symmetric/Cipher/Block/AES/Specification.cry),
via its `AES128` instantiation, and
[`Common/GF28.cry`](cryptol-specs/Common/GF28.cry). The submodule is pinned at
`8b74f5fc2b77fc7bbb587ba2217990b1963e9d6c`. The local Cryptol files contain
representation adapters and calls to upstream functions. The S-box, field
arithmetic, and round transformations are defined upstream.

The round performs `SubBytes -> ShiftRows -> MixColumns -> AddRoundKey`.
The caller supplies an already expanded 16-byte round key. The input state
has already undergone the initial AddRoundKey. This exercise covers the
regular round used by AES-128, AES-192, and AES-256; key expansion and the
final round (which omits MixColumns) are outside its scope.

Each state and key is an array of 16 bytes in **column-major order**:
`state[4 * column + row]`. For a byte array `[b0, ..., b15]`, the state is:

```text
b0  b4  b8  b12
b1  b5  b9  b13
b2  b6  b10 b14
b3  b7  b11 b15
```

`aes_round` updates the state in place and preserves the key. The contracts
require two valid, disjoint 16-byte buffers. The S-box lookup is intended
for this verification exercise; these proofs establish functional
equivalence and memory safety under the contracts, not constant-time behavior.

## Build and run

You need a C compiler for native tests, Clang for LLVM bitcode, and SAW with
Z3 on `PATH`. The optional standalone specification check needs Cryptol.
The Clang bitcode version must be supported by your SAW installation.
Initialize the pinned reference from the repository root:

```sh
git submodule update --init --recursive
```

Then run these commands from this directory:

```sh
make test              # Test both supplied C implementations
make verify            # Build bitcode and verify the completed solution
make bitcode           # Build both exercise and solution bitcode
make verify-exercise   # Run your exercise proofs as you complete them
make check-spec        # Check the solution's Cryptol example properties
```

The unfinished exercise intentionally fails verification. Fill in the
TODOs before expecting `make verify-exercise` to pass. Generated bitcode
and native test executables are ignored by Git and removed by `make clean`.
You can select tools explicitly, for example `make verify CLANG=clang-18`.
Bitcode is compiled at `-O0` to retain calls used by the proof overrides.
The Makefile adds `cryptol-specs/` to `CRYPTOLPATH` for SAW and Cryptol.
For an interactive Cryptol session, run this from this directory:

```sh
export CRYPTOLPATH="$PWD/cryptol-specs${CRYPTOLPATH:+:$CRYPTOLPATH}"
cryptol
```

Then use `:load aes_round_ex/aes_round.cry`.

## Exercise

1. Read `aes_round_ex/aes_round.c`, the upstream AES specification, and
   the worked `xtime` and `subByte` adapters and scalar proofs. The
   references are `GF28::mult 0x02 x` and `AES::SBox x`.
2. Complete `toState` and `fromState` in `aes_round_ex/aes_round.cry`
   using upstream `msgToState` and `stateToMsg`. The C representation
   is a flat column-major array; the upstream state is a matrix of rows.
   Prove `flatStateRoundTrip` and `aesStateRoundTrip`.
3. Complete `subBytes`, `shiftRows`, `mixColumns`, `addRoundKey`, and
   `aesRound` by calling the upstream AES stages through these adapters.
   Check the argument order of `AES::AddRoundKey`. Compose `aesRound`
   in the upstream state representation, matching the regular-round
   transform inside `AES::cipher`. Check `stagesExample` and
   `roundExample` to find byte-order mistakes.
4. Complete the five memory-based SAW setups. Each must call
   `llvm_execute_func` and assert the updated state with `llvm_points_to`.
   The two setups taking a key must also assert that its contents are
   preserved. Keep every state and key byte symbolic.
5. Verify SubBytes using the proved `sub_byte_theorem` as an override,
   together with `unint_z3 ["SBox"]`. Verify MixColumns using
   `xtime_theorem` as an override. Keep upstream field multiplication
   interpreted so the solver can relate C's optimized formula to the
   upstream polynomial matrix multiplication.
6. Verify `aes_round` using the four previously proved stage contracts as
   overrides. Uninterpret upstream `SubBytes`, `ShiftRows`, `MixColumns`,
   and `AddRoundKey` with `unint_z3`, while keeping the adapters visible.
   The final proof must connect the C calls to the upstream composition.
   Use `llvm_verify` for every contract and keep the submodule unchanged.

For discussion: what calls are excluded by separate state and key
allocations? Why do the concrete example checks alone not prove
equivalence for arbitrary states and keys?

## Reference vector and validation

The C tests and Cryptol properties use the first regular round from
**FIPS 197 (November 2001), Appendix B**. Each hexadecimal string below is
the array's bytes in increasing index order:

| Value | Bytes |
| --- | --- |
| Input (after initial AddRoundKey) | `193de3bea0f4e22b9ac68d2ae9f84808` |
| Expanded round key | `a0fafe1788542cb123a339392a6c7605` |
| After SubBytes | `d42711aee0bf98f1b8b45de51e415230` |
| After ShiftRows | `d4bf5d30e0b452aeb84111f11e2798e5` |
| After MixColumns | `046681e5e0cb199a48f8d37a2806264c` |
| Output | `a49c7ff2689f352b6b5bea43026a5049` |

The native tests also exhaust all 256 inputs for `xtime` and `subByte`.
The S-box reference is computed independently using field inversion and
the affine transformation. The round tests check intermediate states, key
preservation, and buffer guard bytes.

The solution proves all seven C functions for arbitrary inputs under
their memory contracts against the upstream definitions. It also proves
both layout round-trip properties and both concrete example properties.
The regular-round stages are shared by all three AES key sizes; the
`AES128` instantiation supplies concrete module parameters.
Validation used Apple Clang 21.0.0, SAW 1.5.0.99
(`7e2e1b152`), Cryptol 3.5.0.99, and Z3.

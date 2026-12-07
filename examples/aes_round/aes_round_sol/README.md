# Solution notes

The C code is identical to the exercise. The Cryptol reference imports
the pinned GaloisInc/cryptol-specs AES128 instantiation and `Common::GF28`.
All AES operations come from upstream. The local definitions adapt C's
flat, column-major arrays to upstream's matrix of rows with `msgToState`
and `stateToMsg`. Both adapter round trips are proved symbolically.

The upstream `cipher` defines its regular-round transform locally, so
`aesRound` composes the same four exported upstream stages directly.
It uses `AES::AddRoundKey` with the key first and the transformed state
second. State and key conversions stay visible during verification.

The proof proceeds through seven verified contracts:

| C function | Upstream specification (through adapters) | Overrides | Solver |
| --- | --- | --- | --- |
| `aes_xtime` | `GF28::mult 0x02` | none | `z3` |
| `aes_sub_byte` | `AES::SBox` | none | `z3` |
| `aes_sub_bytes` | `AES::SubBytes` | `sub_byte_theorem` | `unint_z3 ["SBox"]` |
| `aes_shift_rows` | `AES::ShiftRows` | none | `z3` |
| `aes_mix_columns` | `AES::MixColumns` | `xtime_theorem` | `z3` |
| `aes_add_round_key` | `AES::AddRoundKey` | none | `z3` |
| `aes_round` | upstream regular-round composition | all four stage contracts | `unint_z3` on the four upstream stages |

An override replaces a C call with its previously verified memory and
return-value contract. Uninterpreting a Cryptol function treats it as an
arbitrary, consistent function of its arguments. Used together, they let
the solver check composition while reusing earlier correctness proofs.
Every override here comes from `llvm_verify`.

MixColumns needs more than composition. Its first C output is
`a ^ (a ^ b ^ c ^ d) ^ xtime(a ^ b)`. The upstream reference multiplies
the state by the AES matrix using `GF28::matrixMult` and polynomial
field multiplication. Equality depends on cancellation and distributivity
in GF(2^8). An arbitrary uninterpreted function need not have these
properties, so this proof keeps `GF28::mult` interpreted. The verified
`xtime` override still avoids re-executing C's byte helper.

Separate `llvm_alloc` calls constrain the state and key to disjoint
allocations. The contracts prove the in-place result and key preservation
for every pair of 16-byte values in such buffers. They make no claim about
overlapping buffers. The two concrete example properties connect the
upstream specification with published intermediate states; the symbolic
`llvm_verify` proofs establish equivalence between C and that specification.

From the parent directory, run `make test verify check-spec`.

# SIMON 32/64 top-level specification

`top_level_spec.saw` states the functional-equivalence contracts. Shared
SAW aliases and allocation helpers are defined once in `helpers.saw` and
reused by every specification and proof script.

The intended C interface is:

```c
void encrypt(const uint16_t key[4], uint16_t block[2]);
void decrypt(const uint16_t key[4], uint16_t block[2]);
```

The functions update `block` in place and do not modify `key`. Each C
`uint16_t` is one Cryptol `[16]` word. For the C arrays below, the exact
Cryptol inputs are:

| C input | Cryptol input |
| --- | --- |
| `key[0..3]` | `join [key[0], key[1], key[2], key[3]] : [64]` |
| `block[0..1]` | `join [block[0], block[1]] : [32]` |

Accordingly, the encryption contract is:

```text
block_after =
  split`{2} (Simon32_64::encrypt (join key_before) (join block_before))
key_after = key_before
```

The decryption contract substitutes `Simon32_64::decrypt` for `encrypt`.

This is a word-level interface. It does not define a byte encoding, so
host-endianness does not affect the stated equivalence. The SAW contracts
allocate `key` and `block` separately; they therefore require non-aliasing
arguments.

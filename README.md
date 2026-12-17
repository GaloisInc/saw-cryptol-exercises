<<<<<<< HEAD
# Lumberyard

Examples for SAW and Cryptol C/C++ verification associated with the DARPA BRIDGES program.
=======
# SIMON 32/64

`simon32_64.c` implements the SIMON 32/64 instance from
`cryptol-specs/Primitive/Symmetric/Cipher/Block/Simon/Instantiations/Simon32_64.cry`.

Build the LLVM bitcode consumed by SAW:

```sh
make
```

Run the complete proof:

```sh
make prove
```

The SAW scripts are arranged by responsibility:

| File | Purpose |
| --- | --- |
| `helpers.saw` | The sole definition of shared type aliases, Cryptol import, and allocation helper |
| `top_level_spec.saw` | Approved contracts for `encrypt` and `decrypt` |
| `other_specs.saw` | Contracts for `S`, `S_Inv`, `f`, `R`, `R_Inv`, `IS_Inv`, and `keySchedule` |
| `other_proofs.saw` | Subfunction proofs |
| `top_level_proof.saw` | Top-level proofs, after including the proved subfunction overrides |

`top_level_proof.saw` is the entry point. It includes `other_proofs.saw`,
which includes `helpers.saw` exactly once; therefore shared names are not
shadowed or redefined.

The interface is word-oriented:

```c
void encrypt(const uint16_t key[4], uint16_t block[2]);
void decrypt(const uint16_t key[4], uint16_t block[2]);
```

`block` is updated in place. The C key and block arrays map directly to the
Cryptol word sequences in array order. The interface deliberately has no
byte serialization convention.
>>>>>>> vibin/main

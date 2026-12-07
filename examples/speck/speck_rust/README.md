# SPECK128/256 encryption in Rust, verified through MIR

`Speck128_256.rs` is a safe Rust implementation of the encryption functions in
`../speck_sol/Speck128_256.c`. Arithmetic uses explicit wrapping addition.
`encrypt` accepts key words in C's order, `[k0, l0, l1, l2]`, and writes all 34
round keys into caller-provided scratch space. `encrypt_r` accepts key words
most significant first, matching the existing Cryptol specification.
Both APIs take the block as `[x, y]` and encrypt it in place.

`Speck.saw` loads MIR exported by `saw-rustc` and imports the existing
`../speck_sol/Speck128_256.cry` specification. It proves the round function,
key expansion, all 34 encryption rounds, and the key-reversing wrapper.
Keys, blocks, and the initial scratch contents are symbolic, so the proofs
cover every input. Encryption uses previously proved contracts as overrides
and abstracts their Cryptol functions with `unint_z3`; no contract is assumed
without verification.

From this directory, with SAW and a compatible MIR frontend on your PATH:

```sh
make verify
```

For a native frontend installation, set `SAW_RUST_LIBRARY_PATH` to its
translated Rust libraries directory. The container supplies this configuration.

The installed SAW 1.5.0.99 build (`7e2e1b152`) accepts MIR JSON schema 11.
If you do not have `saw-rustc`, the schema-11 container includes it, its Rust
compiler, and its translated standard libraries. With Podman running:

```sh
podman pull ghcr.io/galoisinc/mir-json:11
make verify-container
```

This generates `Speck128_256.linked-mir.json` in this directory and runs SAW
locally. `MIR_JSON_IMAGE`, `CONTAINER_RUNTIME`, `SAW_RUSTC`, and `SAW` can be
overridden for another installation. The MIR schema must match your SAW build.

The ordinary Rust tests exercise the published SPECK128/256 test vector with
both key conventions and check wrapping arithmetic with overflow checks:

```sh
cargo test
```

Validation on this machine: all four MIR proofs passed with the schema-11
container and SAW build above; all three tests passed with Rust 1.95.0.

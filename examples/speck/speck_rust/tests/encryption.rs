use speck128_256::{encrypt, encrypt_r, speck_round};

// SPECK128/256 test vector from "The Simon and Speck Families of
// Lightweight Block Ciphers", the reference used by Specification.cry.
const KEY: [u64; 4] = [
    0x1f1e1d1c1b1a1918,
    0x1716151413121110,
    0x0f0e0d0c0b0a0908,
    0x0706050403020100,
];
const PLAINTEXT: [u64; 2] = [0x65736f6874206e49, 0x202e72656e6f6f70];
const CIPHERTEXT: [u64; 2] = [0x4109010405c0f53e, 0x4eeeb48d9c188f43];

#[test]
fn cryptol_key_order_matches_test_vector() {
    let mut block = PLAINTEXT;
    encrypt_r(&KEY, &mut block);
    assert_eq!(block, CIPHERTEXT);
}

#[test]
fn c_key_order_matches_test_vector_and_ignores_scratch_contents() {
    let mut key = KEY;
    key.reverse();
    for initial_scratch in [0, u64::MAX] {
        let mut block = PLAINTEXT;
        let mut expanded = [initial_scratch; 34];
        encrypt(&key, &mut block, &mut expanded);
        assert_eq!(block, CIPHERTEXT);
        assert_eq!(expanded[0], key[0]);
    }
}

#[test]
fn round_addition_wraps_even_with_overflow_checks() {
    let mut block = [u64::MAX, 1];
    speck_round(0, &mut block);
    assert_eq!(block, [0, 8]);
}

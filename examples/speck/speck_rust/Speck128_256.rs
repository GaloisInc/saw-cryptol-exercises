//! SPECK128/256 encryption, using the word conventions of the C example.
#![no_std]

pub const ROUNDS: usize = 34;
pub type Key = [u64; 4];
pub type Block = [u64; 2];
pub type ExpandedKey = [u64; ROUNDS];

/// Apply one encryption round in place.
pub fn speck_round(key: u64, block: &mut Block) {
    let x = block[0].rotate_right(8).wrapping_add(block[1]) ^ key;
    let y = block[1].rotate_left(3) ^ x;
    *block = [x, y];
}

/// Expand a key in the order [k0, l0, l1, l2].
pub fn key_expansion(key: &Key, expanded: &mut ExpandedKey) {
    let [mut k, mut l0, mut l1, mut l2] = *key;
    let mut i = 0;
    while i < ROUNDS {
        expanded[i] = k;
        let l3 = k.wrapping_add(l0.rotate_right(8)) ^ (i as u64);
        k = k.rotate_left(3) ^ l3;
        l0 = l1;
        l1 = l2;
        l2 = l3;
        i += 1;
    }
}

/// Encrypt one block, with the same key word order as the C `encrypt`.
///
/// `expanded` is scratch space; its initial contents are ignored.
pub fn encrypt(key: &Key, block: &mut Block, expanded: &mut ExpandedKey) {
    key_expansion(key, expanded);
    let mut i = 0;
    while i < ROUNDS {
        speck_round(expanded[i], block);
        i += 1;
    }
}

/// Encrypt one block, with key words in Cryptol's most significant first order.
///
/// This corresponds to the C `encryptR` wrapper.
pub fn encrypt_r(key: &Key, block: &mut Block) {
    let reversed = [key[3], key[2], key[1], key[0]];
    let mut expanded = [0; ROUNDS];
    encrypt(&reversed, block, &mut expanded);
}

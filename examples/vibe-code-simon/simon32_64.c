// SIMON 32/64 implementation matching the Cryptol specification.
//
// The public word-array interface is:
//
//   void encrypt(const uint16_t key[4], uint16_t block[2]);
//   void decrypt(const uint16_t key[4], uint16_t block[2]);
//
// `key[0]` is the most-significant Cryptol key word and `block[0]` is the
// first Cryptol block word.  Encryption and decryption update block in place.

#include <stdint.h>

uint16_t S(uint16_t x, uint8_t i) {
  uint32_t amount = (uint32_t)(i & 15u);
  uint32_t inverse_amount = (16u - amount) & 15u;

  return (uint16_t)(((uint32_t)x << amount) | ((uint32_t)x >> inverse_amount));
}

uint16_t S_Inv(uint16_t x, uint8_t i) {
  uint32_t amount = (uint32_t)(i & 15u);
  uint32_t inverse_amount = (16u - amount) & 15u;

  return (uint16_t)(((uint32_t)x >> amount) | ((uint32_t)x << inverse_amount));
}

uint16_t f(uint16_t x) {
  return (uint16_t)((S(x, 1u) & S(x, 8u)) ^ S(x, 2u));
}

void R(uint16_t k, uint16_t state[2]) {
  uint16_t x = state[0];
  uint16_t y = state[1];

  state[0] = (uint16_t)(y ^ f(x) ^ k);
  state[1] = x;
}

void R_Inv(uint16_t k, uint16_t state[2]) {
  uint16_t x = state[0];
  uint16_t y = state[1];

  state[0] = y;
  state[1] = (uint16_t)(x ^ f(y) ^ k);
}

uint16_t IS_Inv(uint16_t x) {
  return (uint16_t)(x ^ S_Inv(x, 1u));
}

static uint16_t z0_bit(uint8_t i) {
  static const uint8_t z0[31] = {
      1u, 1u, 1u, 1u, 1u, 0u, 1u, 0u, 0u, 0u, 1u,
      0u, 0u, 1u, 0u, 1u, 0u, 1u, 1u, 0u, 0u, 0u,
      0u, 1u, 1u, 1u, 0u, 0u, 1u, 1u, 0u,
  };

  return z0[i % 31u];
}

void keySchedule(const uint16_t key[4], uint16_t round_keys[32]) {
  uint8_t i;

  for (i = 0; i < 4u; ++i) {
    round_keys[i] = key[i];
  }

  for (i = 0; i < 28u; ++i) {
    uint16_t tmp = (uint16_t)(S_Inv(round_keys[i + 3u], 3u) ^
                              round_keys[i + 1u]);
    round_keys[i + 4u] =
        (uint16_t)(0xfffcu ^ z0_bit(i) ^ round_keys[i] ^ IS_Inv(tmp));
  }
}

void encrypt(const uint16_t key[4], uint16_t block[2]) {
  uint16_t reversed_key[4] = {key[3], key[2], key[1], key[0]};
  uint16_t round_keys[32];
  uint8_t i;

  keySchedule(reversed_key, round_keys);
  for (i = 0; i < 32u; ++i) {
    R(round_keys[i], block);
  }
}

void decrypt(const uint16_t key[4], uint16_t block[2]) {
  uint16_t reversed_key[4] = {key[3], key[2], key[1], key[0]};
  uint16_t round_keys[32];
  uint8_t i;

  keySchedule(reversed_key, round_keys);
  for (i = 0; i < 32u; ++i) {
    R_Inv(round_keys[31u - i], block);
  }
}

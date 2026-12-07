#ifndef AES_ROUND_H
#define AES_ROUND_H

#include <stdint.h>

uint8_t aes_xtime(uint8_t x);
uint8_t aes_sub_byte(uint8_t x);
void aes_sub_bytes(uint8_t state[16]);
void aes_shift_rows(uint8_t state[16]);
void aes_mix_columns(uint8_t state[16]);
void aes_add_round_key(uint8_t state[16], const uint8_t round_key[16]);

/*
 * One regular AES encryption round, in place:
 * SubBytes -> ShiftRows -> MixColumns -> AddRoundKey.
 *
 * The state is column-major: state[4 * column + row].
 * Both buffers contain 16 bytes and must not overlap.
 * The supplied round key is already expanded and is left unchanged.
 */
void aes_round(uint8_t state[16], const uint8_t round_key[16]);

#endif

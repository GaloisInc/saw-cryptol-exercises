#ifndef SBOX_H
#define SBOX_H

#include <stdint.h>

uint8_t sbox_ct(uint8_t input);
uint8_t sbox_table(uint8_t input);
uint8_t sbox_equivalent(uint8_t input);

#endif

#include "aes_round.h"

#include <stdio.h>
#include <string.h>

static unsigned failures;

static void check(int condition, const char *message)
{
    if (!condition) {
        fprintf(stderr, "FAIL: %s\n", message);
        ++failures;
    }
}

/* Independent polynomial multiplication for testing the byte helpers. */
static uint8_t gf_multiply(uint8_t a, uint8_t b)
{
    unsigned product = 0;
    unsigned left = a;

    for (unsigned bit = 0; bit < 8; ++bit) {
        if ((b >> bit) & 1u) {
            product ^= left;
        }
        left <<= 1;
        if (left & 0x100u) {
            left ^= 0x11bu;
        }
    }
    return (uint8_t)product;
}

/* Compute the S-box by inversion and the affine map, without a table. */
static uint8_t reference_sbox(uint8_t x)
{
    uint8_t inverse = 0;

    if (x != 0) {
        inverse = 1;
        for (unsigned i = 0; i < 254; ++i) {
            inverse = gf_multiply(inverse, x);
        }
    }
    uint8_t result = inverse ^ 0x63u;
    for (unsigned rotation = 1; rotation <= 4; ++rotation) {
        result ^= (uint8_t)((inverse << rotation) |
                            (inverse >> (8 - rotation)));
    }
    return result;
}

static void test_byte_helpers(void)
{
    for (unsigned x = 0; x < 256; ++x) {
        check(aes_xtime((uint8_t)x) == gf_multiply((uint8_t)x, 2),
              "xtime matches polynomial multiplication");
        check(aes_sub_byte((uint8_t)x) == reference_sbox((uint8_t)x),
              "S-box matches inversion and affine map");
    }
}

static void test_round(void)
{
    /* FIPS 197 (2001), Appendix B, first regular round. */
    static const uint8_t input[16] = {
        0x19, 0x3d, 0xe3, 0xbe, 0xa0, 0xf4, 0xe2, 0x2b,
        0x9a, 0xc6, 0x8d, 0x2a, 0xe9, 0xf8, 0x48, 0x08
    };
    static const uint8_t key[16] = {
        0xa0, 0xfa, 0xfe, 0x17, 0x88, 0x54, 0x2c, 0xb1,
        0x23, 0xa3, 0x39, 0x39, 0x2a, 0x6c, 0x76, 0x05
    };
    static const uint8_t after_sub[16] = {
        0xd4, 0x27, 0x11, 0xae, 0xe0, 0xbf, 0x98, 0xf1,
        0xb8, 0xb4, 0x5d, 0xe5, 0x1e, 0x41, 0x52, 0x30
    };
    static const uint8_t after_shift[16] = {
        0xd4, 0xbf, 0x5d, 0x30, 0xe0, 0xb4, 0x52, 0xae,
        0xb8, 0x41, 0x11, 0xf1, 0x1e, 0x27, 0x98, 0xe5
    };
    static const uint8_t after_mix[16] = {
        0x04, 0x66, 0x81, 0xe5, 0xe0, 0xcb, 0x19, 0x9a,
        0x48, 0xf8, 0xd3, 0x7a, 0x28, 0x06, 0x26, 0x4c
    };
    static const uint8_t output[16] = {
        0xa4, 0x9c, 0x7f, 0xf2, 0x68, 0x9f, 0x35, 0x2b,
        0x6b, 0x5b, 0xea, 0x43, 0x02, 0x6a, 0x50, 0x49
    };
    uint8_t state[16];
    uint8_t round_key[16];

    memcpy(state, input, sizeof state);
    memcpy(round_key, key, sizeof round_key);
    aes_sub_bytes(state);
    check(memcmp(state, after_sub, sizeof state) == 0, "SubBytes vector");
    aes_shift_rows(state);
    check(memcmp(state, after_shift, sizeof state) == 0, "ShiftRows vector");
    aes_mix_columns(state);
    check(memcmp(state, after_mix, sizeof state) == 0, "MixColumns vector");
    aes_add_round_key(state, round_key);
    check(memcmp(state, output, sizeof state) == 0, "AddRoundKey vector");
    check(memcmp(round_key, key, sizeof key) == 0, "AddRoundKey preserves key");

    /* Guard bytes also catch writes immediately outside either buffer. */
    uint8_t guarded_state[18];
    uint8_t guarded_key[18];
    memset(guarded_state, 0xa5, sizeof guarded_state);
    memset(guarded_key, 0x5a, sizeof guarded_key);
    memcpy(guarded_state + 1, input, sizeof input);
    memcpy(guarded_key + 1, key, sizeof key);
    aes_round(guarded_state + 1, guarded_key + 1);
    check(memcmp(guarded_state + 1, output, sizeof output) == 0, "round vector");
    check(memcmp(guarded_key + 1, key, sizeof key) == 0, "round preserves key");
    check(guarded_state[0] == 0xa5 && guarded_state[17] == 0xa5,
          "round preserves state guard bytes");
    check(guarded_key[0] == 0x5a && guarded_key[17] == 0x5a,
          "round preserves key guard bytes");
}

int main(void)
{
    test_byte_helpers();
    test_round();
    if (failures != 0) {
        fprintf(stderr, "%u AES round checks failed\n", failures);
        return 1;
    }
    puts("AES round: byte helpers, intermediate states, and round vector passed.");
    return 0;
}

#include "sbox.h"

#ifndef SBOX_IMPL
#error "Build the harness with SBOX_IMPL=sbox_ct or SBOX_IMPL=sbox_table"
#endif

volatile uint8_t secret_input;
volatile uint8_t result_output;

__attribute__((noinline)) void analysis_done(void)
{
    __asm__ volatile("nop" ::: "memory");
}

/*
 * No C runtime or operating-system initialization is required.
 * Binsec supplies a public concrete stack, makes secret_input symbolic,
 * and halts at analysis_done before the loop below.
 * result_output is an internal memory location, not an observed value.
 */
__attribute__((noreturn)) void _start(void)
{
    result_output = SBOX_IMPL(secret_input);
    analysis_done();
    for (;;) {
        __asm__ volatile("pause");
    }
}

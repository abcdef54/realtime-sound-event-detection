// The loops of rsed_spectrum.c for chips with an FPU (ESP32 and ESP32-S3). They give the same bits as the C code.
//
// A result is ready four cycles after its operation starts, and a loaded value after one. The operations below are in an
// order that leaves no cycle empty.
#include <xtensa/config/core-isa.h>
#include "sdkconfig.h"

#if XCHAL_HAVE_FP && XCHAL_HAVE_LOOPS

    .text
    .literal_position

    .macro function name
    .align 4
    .global \name
    .type \name, @function
\name:
    .endm

// Load a value and move the pointer to the next one. The two chips have different instructions for this.
    .macro load_and_move value, from
#ifdef CONFIG_IDF_TARGET_ESP32
    lsi     \value, \from, 0
    addi    \from, \from, 4
#else
    lsip    \value, \from, 4
#endif
    .endm

    .macro lsi4 a, b, c, d, from, at
    lsi     \a, \from, \at
    lsi     \b, \from, \at + 4
    lsi     \c, \from, \at + 8
    lsi     \d, \from, \at + 12
    .endm

    .macro ssi4 a, b, c, d, to, at
    ssi     \a, \to, \at
    ssi     \b, \to, \at + 4
    ssi     \c, \to, \at + 8
    ssi     \d, \to, \at + 12
    .endm

    .macro mul4 p, q, r, s, a, b, c, d, k, l, m, n
    mul.s   \p, \a, \k
    mul.s   \q, \b, \l
    mul.s   \r, \c, \m
    mul.s   \s, \d, \n
    .endm

// Four samples of the window: f4 to f7 = hann x (x[1..4] - 0.97 x[0..3]). `old` holds x[0] and gets x[4].
    .macro four_samples from, hann, old
    l16si   a8, \from, 2
    l16si   a9, \from, 4
    l16si   a10, \from, 6
    l16si   a11, \from, 8
    float.s f0, a8, 15
    float.s f1, a9, 15
    float.s f2, a10, 15
    float.s f3, a11, 15
    mul4    f4, f5, f6, f7, \old, f0, f1, f2, f15, f15, f15, f15
    add.s   f4, f4, f0
    add.s   f5, f5, f1
    add.s   f6, f6, f2
    add.s   f7, f7, f3
    lsi4    f8, f9, f10, f11, \hann, 0
    mul4    f4, f5, f6, f7, f4, f5, f6, f7, f8, f9, f10, f11
    mov.s   \old, f3
    addi    \from, \from, 8
    addi    \hann, \hann, 16
    .endm

// Two samples at a4 and two at a5, which the first step of the FFT combines
    .macro two_and_two at
    l16si   a8, a2, \at + 2
    l16si   a9, a2, \at + 4
    l16si   a10, a5, \at + 2
    l16si   a11, a5, \at + 4
    float.s f0, a8, 15
    float.s f1, a9, 15
    float.s f2, a10, 15
    float.s f3, a11, 15
    mul4    f4, f5, f6, f7, f14, f0, f13, f2, f15, f15, f15, f15
    add.s   f4, f4, f0
    add.s   f5, f5, f1
    add.s   f6, f6, f2
    add.s   f7, f7, f3
    lsi     f8, a4, 2 * \at
    lsi     f9, a4, 2 * \at + 4
    lsi     f10, a6, 2 * \at
    lsi     f11, a6, 2 * \at + 4
    mul4    f4, f5, f6, f7, f4, f5, f6, f7, f8, f9, f10, f11
    mov.s   f14, f1
    mov.s   f13, f3
    add.s   f8, f4, f6
    add.s   f9, f5, f7
    sub.s   f10, f4, f6
    sub.s   f11, f5, f7
    ssi     f8, a3, 2 * \at
    ssi     f9, a3, 2 * \at + 4
    ssi     f10, a7, 2 * \at
    ssi     f11, a7, 2 * \at + 4
    .endm

// void rsed_fpu_window(const int16_t* x, float* z, const float* hann)
// The frame has 112 zeros on both sides of its 800 samples.
    .literal .Lemphasis, 0xbf7851ec     // -0.97
    function rsed_fpu_window
    entry   a1, 16
    l32r    a8, .Lemphasis
    wfr     f15, a8
    addmi   a5, a2, 800 - 32            // sample 400
    addi    a5, a5, 32
    addmi   a6, a4, 1600 - 64
    addi    a6, a6, 64
    addmi   a7, a3, 2048
    l16si   a8, a5, 0
    float.s f13, a8, 15
    movi    a12, 28
    loop    a12, 1f                     // only samples 400 to 511
    four_samples a5, a6, f13
    neg.s   f8, f4
    neg.s   f9, f5
    neg.s   f10, f6
    neg.s   f11, f7
    ssi4    f4, f5, f6, f7, a3, 0
    addi    a3, a3, 16
    ssi4    f8, f9, f10, f11, a7, 0
    addi    a7, a7, 16
1:
    l16si   a8, a2, 0
    float.s f14, a8, 15
    movi    a12, 72
    loop    a12, 2f                     // samples 0 to 287 with 512 to 799
    two_and_two 0
    two_and_two 4
    addi    a2, a2, 8
    addi    a5, a5, 8
    addi    a4, a4, 16
    addi    a6, a6, 16
    addi    a3, a3, 16
    addi    a7, a7, 16
2:
    movi    a12, 28
    loop    a12, 3f                     // only samples 288 to 399
    four_samples a2, a4, f14
    ssi4    f4, f5, f6, f7, a3, 0
    addi    a3, a3, 16
    ssi4    f4, f5, f6, f7, a7, 0
    addi    a7, a7, 16
3:
    retw.n

// Two steps of the FFT for four complex values: c and d in f4 to f7, a and b in memory. Turns: f8 and f9 for the first
// step, f10 to f13 for the second. Between the three macros, two other instructions fill the time until a result is ready.
// Results: a in f0 and f1, b in f4 and f5, c in f6 and f7, d in f2 and f3.
    .macro first_step a, at_a, b, at_b
    mul.s   f14, f8, f4
    mul.s   f15, f8, f5
    lsi     f0, \a, \at_a
    lsi     f1, \a, \at_a + 4
    madd.s  f14, f9, f5
    msub.s  f15, f9, f4
    mul.s   f4, f8, f6
    mul.s   f5, f8, f7
    lsi     f2, \b, \at_b
    lsi     f3, \b, \at_b + 4
    madd.s  f4, f9, f7
    msub.s  f5, f9, f6
    sub.s   f6, f0, f14
    sub.s   f7, f1, f15
    add.s   f0, f0, f14
    add.s   f1, f1, f15
    sub.s   f14, f2, f4
    sub.s   f15, f3, f5
    add.s   f2, f2, f4
    add.s   f3, f3, f5
    mul.s   f4, f12, f14
    mul.s   f5, f12, f15
    .endm

    .macro second_step_middle
    madd.s  f4, f13, f15
    msub.s  f5, f13, f14
    mul.s   f14, f10, f2
    mul.s   f15, f10, f3
    .endm

    .macro second_step_end
    madd.s  f14, f11, f3
    msub.s  f15, f11, f2
    sub.s   f2, f6, f4
    sub.s   f3, f7, f5
    add.s   f6, f6, f4
    add.s   f7, f7, f5
    sub.s   f4, f0, f14
    sub.s   f5, f1, f15
    add.s   f0, f0, f14
    add.s   f1, f1, f15
    .endm

// void rsed_fpu_fft(float* z, const float* turns)
    function rsed_fpu_fft
    entry   a1, 16
    mov     a13, a3
    movi    a4, 64                      // values between a and b
    movi    a5, 2                       // blocks
.Lpass:
    addi    a6, a2, -8                  // A pointer moves to a value between the load and the store.
    mov     a7, a3
    mov     a8, a3
    mov     a9, a5
.Lblock:
    addx8   a10, a4, a6
    addx8   a11, a4, a10
    addx8   a12, a4, a11
    lsi     f8, a7, 0
    lsi     f9, a7, 4
    lsi4    f10, f11, f12, f13, a8, 0
    addi    a7, a7, 8
    addi    a8, a8, 16
    loop    a4, 1f
    lsi     f4, a11, 8
    lsi     f5, a11, 12
    lsi     f6, a12, 8
    lsi     f7, a12, 12
    first_step a6, 8, a10, 8
    addi    a12, a12, 8
    addi    a11, a11, 8
    second_step_middle
    addi    a10, a10, 8
    addi    a6, a6, 8
    second_step_end
    ssi     f2, a12, 0
    ssi     f3, a12, 4
    ssi     f6, a11, 0
    ssi     f7, a11, 4
    ssi     f4, a10, 0
    ssi     f5, a10, 4
    ssi     f0, a6, 0
    ssi     f1, a6, 4
1:
    mov     a6, a12
    addi    a9, a9, -1
    bnez    a9, .Lblock
    slli    a5, a5, 2
    srli    a4, a4, 2
    bnei    a4, 1, .Lpass

    movi    a9, 128                     // In the last two steps, every group has its own turns.
    loop    a9, 2f
    lsi4    f4, f5, f6, f7, a2, 16
    lsi     f8, a3, 0
    lsi     f9, a3, 4
    lsi     f12, a13, 8
    lsi     f13, a13, 12
    first_step a2, 0, a2, 8
    lsi     f10, a13, 0
    lsi     f11, a13, 4
    second_step_middle
    addi    a3, a3, 8
    addi    a13, a13, 16
    second_step_end
    ssi     f2, a2, 24
    ssi     f3, a2, 28
    ssi     f6, a2, 16
    ssi     f7, a2, 20
    ssi     f4, a2, 8
    ssi     f5, a2, 12
    ssi     f0, a2, 0
    ssi     f1, a2, 4
    addi    a2, a2, 32
2:
    retw.n

// void rsed_fpu_split(const float* z, float* power, const void* table)
    function rsed_fpu_split
    entry   a1, 16
    addmi   a5, a3, 2048                // power[512 - k] from its end
    l16ui   a8, a4, 0
    l16ui   a9, a4, 2
    addx8   a8, a8, a2
    addx8   a9, a9, a2
    movi    a12, 256
    loop    a12, 1f
    lsi     f0, a8, 0
    lsi     f1, a8, 4
    lsi     f2, a9, 0
    lsi     f3, a9, 4
    lsi     f12, a4, 4
    lsi     f13, a4, 8
    addi    a4, a4, 12
    add.s   f8, f3, f1
    sub.s   f9, f2, f0
    add.s   f4, f0, f2
    add.s   f5, f0, f2
    sub.s   f6, f1, f3
    sub.s   f7, f3, f1
    madd.s  f4, f8, f12
    msub.s  f5, f8, f12
    madd.s  f6, f8, f13
    madd.s  f7, f8, f13
    msub.s  f4, f9, f13
    madd.s  f5, f9, f13
    madd.s  f6, f9, f12
    madd.s  f7, f9, f12
    l16ui   a8, a4, 0                   // of the next bin
    l16ui   a9, a4, 2
    mul.s   f10, f6, f6
    mul.s   f11, f7, f7
    addi    a3, a3, 4
    addi    a5, a5, -4
    madd.s  f10, f4, f4
    madd.s  f11, f5, f5
    addx8   a8, a8, a2
    addx8   a9, a9, a2
    ssi     f11, a5, 0
    ssi     f10, a3, 0
1:
    retw.n

// void rsed_fpu_bands(const rsed_spectrum_t* s, const float* power, uint8_t* out, const float* w,
//                     const uint16_t* start, const uint16_t* count)
    function rsed_fpu_bands
    entry   a1, 16
    movi    a12, (127 - 14) << 3        // the first and the last place in `guess`
    addi    a13, a12, 127
    addmi   a14, a2, 1024
    addi    a14, a14, 4
    sub     a14, a14, a12
    addi    a13, a13, 127
    addi    a13, a13, 1
    movi    a15, 128
.Lband:
    l16ui   a8, a6, 0
    l16ui   a9, a7, 0
    addi    a6, a6, 2
    addi    a7, a7, 2
    addx4   a8, a8, a3
    const.s f0, 0
    loop    a9, 1f
    lsi     f1, a5, 0
    load_and_move f2, a8
    addi    a5, a5, 4
    madd.s  f0, f1, f2
1:
    addi    a15, a15, -1
    rfr     a9, f0
    extui   a9, a9, 20, 12
    max     a9, a9, a12
    min     a9, a9, a13
    add     a9, a9, a14
    l8ui    a9, a9, 0
    addx4   a10, a9, a2
2:
    lsi     f1, a10, 4
    ole.s   b0, f1, f0
    bf      b0, 3f
    addi    a9, a9, 1
    addi    a10, a10, 4
    j       2b
3:
    s8i     a9, a4, 0
    addi    a4, a4, 1
    bnez    a15, .Lband
    retw.n

#endif

// Inner loops of rsed_net.c for the Xtensa cores with the 16-bit multiply-accumulate unit: ESP32 and ESP32-S3.
// They give the same results as rsed_net_kernels.h.
//
// One instruction multiplies, adds and loads the operand of a later product. A loaded value can be used two instructions
// later without a wait. A load can replace a register that the same instruction multiplies: the product takes the old value.
// These loads add 4 to the address first, so every pointer starts 4 bytes early.
#include "sdkconfig.h"
#include "rsed_net_mac16.h"
#if RSED_NET_MAC16

#define x       a2
#define w       a3
#define out     a4
#define step    a5
#define n       a6
#define start   a7
#define mult    a8
#define plus    a9
#define minus   a10
#define lut     a11
#define y       a12
#define t       a13
#define w0      a14
#define groups  a15

// Four products. The registers m0 and m1 hold values, m2 and m3 hold weights.
	.macro	four_products
	mula.dd.ll.ldinc m3, w, m0, m2
	mula.dd.hh.ldinc m0, x, m0, m2
	mula.dd.ll.ldinc m2, w, m1, m3
	mula.dd.hh.ldinc m1, x, m1, m3
	.endm

// The last four products of an output. They already load the first values and weights of the next output.
	.macro	last_products slide
	mula.dd.ll.ldinc m3, w, m0, m2
	.if \slide
	add	x, x, a0
	.endif
	mula.dd.hh.ldinc m0, x, m0, m2
	mov	w, w0
	mula.dd.ll.ldinc m2, w, m1, m3
	mula.dd.hh.ldinc m1, x, m1, m3
	.endm

// The sum -> the output byte. `mode`: 0 the zero point is -128, 1 any zero point, 2 with a table for the activation
	.macro	finish mode
	rsr.acclo y
	.if \mode
	mov	t, plus
	.endif
	mulsh	y, y, mult
	wsr.acclo start
	.if \mode
	movltz	t, minus, y
	add	y, y, t
	.else
	add	out, out, step
	add	y, y, plus
	.endif
	sra	y, y
	clamps	y, y, 7
	.if \mode == 2
	add	y, y, lut
	l8ui	y, y, 0
	.else
	addi	y, y, -128
	.endif
	.if \mode
	add	out, out, step
	.endif
	s8i	y, out, 0
	.endm

// n outputs of `count` groups of four products, or of any number of groups when count is 0.
// `slide`: 0 the inputs follow each other, 1 the pointer moves by a0 between two inputs.
	.macro	outputs count, mode, slide
	.align	4
.Lcode_\count\()_\mode\()_\slide:
	.if \count
	loop	n, .Lend_\count\()_\mode\()_\slide
	.rept	\count - 1
	four_products
	.endr
	last_products \slide
	finish	\mode
.Lend_\count\()_\mode\()_\slide:
	.else
	addi	groups, groups, -1
.Lnext_\mode\()_\slide:
	loop	groups, .Lsum_\mode\()_\slide
	four_products
.Lsum_\mode\()_\slide:
	last_products \slide
	finish	\mode
	addi	n, n, -1
	bnez	n, .Lnext_\mode\()_\slide
	.endif
	.if \slide
	j	.Lrow_done
	.else
	j	.Lchannel_done
	.endif
	.endm

// From a0 -> params: the start value with the shift in its low bits, then the multiplier. y = 2 x zero point + 1
	.macro	set_round
	addi	t, start, -1
	ssl	t
	sll	plus, y
	addi	plus, plus, 64
	addi	minus, plus, -128
	ssr	start
	srli	start, start, 8
	slli	start, start, 8
	.endm

	.section .iram1.rsed_net, "ax"
	.literal_position

// Every channel of a 1x1 convolution.
	.align	4
	.global	rsed_mac16_points
	.type	rsed_mac16_points, @function
rsed_mac16_points:  // (rsed_points_t*)
	entry	a1, 32
	s32i	a0, a1, 0
	mov	a0, a2
	l32i	step, a0, 16
	l32i	w0, a0, 36
	l32i	lut, a0, 44
.Lchannel:
	// The weights of the channel as 16-bit values, multiplied by 256
	l32i	w, a0, 4
	l32i	groups, a0, 28
	movi	mult, 0xff00ff00
	addi	out, w0, 4
	srli	n, groups, 1
	loopnez	n, 1f
	l32i	x, w, 0
	l32i	y, w, 4
	and	t, x, mult
	slli	x, x, 8
	and	x, x, mult
	s32i	t, out, 4
	s32i	x, out, 0
	and	t, y, mult
	slli	y, y, 8
	and	y, y, mult
	s32i	t, out, 12
	s32i	y, out, 8
	addi	w, w, 8
	addi	out, out, 16
1:	bbci	groups, 0, 2f
	l32i	x, w, 0
	addi	w, w, 4
	and	t, x, mult
	slli	x, x, 8
	and	x, x, mult
	s32i	t, out, 4
	s32i	x, out, 0
2:	s32i	w, a0, 4
	l32i	t, a0, 8
	l32i	y, a0, 40
	l32i	start, t, 0
	l32i	mult, t, 4
	addi	t, t, 8
	s32i	t, a0, 8
	set_round
	l32i	out, a0, 12
	l32i	t, a0, 20
	l32i	x, a0, 0
	l32i	n, a0, 24
	add	t, out, t
	s32i	t, a0, 12
	sub	out, out, step
	mov	w, w0
	ldinc	m0, x
	ldinc	m1, x
	ldinc	m2, w
	wsr.acclo start
	l32i	y, a0, 48
	jx	y
.Lchannel_done:
	l32i	t, a0, 32
	addi	t, t, -1
	s32i	t, a0, 32
	beqz	t, 3f
	j	.Lchannel
3:	l32i	a0, a1, 0
	retw
	.size	rsed_mac16_points, . - rsed_mac16_points

// One channel of a layer that filters each channel alone: rows of new values into the columns, then a row of outputs.
#define d       a15
	.align	4
	.global	rsed_mac16_deep
	.type	rsed_mac16_deep, @function
rsed_mac16_deep:  // (rsed_deep_t*)
	entry	a1, 32
	s32i	a0, a1, 0
	mov	d, a2
	l32i	start, d, 80
	l32i	mult, d, 84
	l32i	y, d, 88
	l32i	lut, d, 92
	set_round
	l32i	out, d, 16
	l32i	step, d, 20
	sub	out, out, step
.Lrow:
	l32i	n, d, 68
	beqz	n, .Lfed
.Lfeed:
	l32i	y, d, 12
	l32i	t, d, 52
	l32i	w, d, 64
	l32i	w0, d, 8
	beqz	y, 2f
	addi	y, y, -1
	s32i	y, d, 12
	l32i	x, d, 0
	l32i	a0, d, 4
	loop	w0, 1f
	l8ui	y, x, 0
	add	x, x, a0
	s8i	y, t, 0
	add	t, t, w
1:	s32i	x, d, 0
	j	4f
2:	l32i	y, d, 96       // the border after the last row
	loop	w0, 4f
	s8i	y, t, 0
	add	t, t, w
4:	l32i	t, d, 52
	l32i	x, d, 56
	l32i	y, d, 60
	addi	t, t, 2
	bne	t, x, 5f
	sub	t, t, y
5:	s32i	t, d, 52
	addi	n, n, -1
	bnez	n, .Lfeed
.Lfed:
	l32i	y, d, 72
	l32i	w0, d, 36
	s32i	y, d, 68
	l32i	y, d, 44
	l32i	t, d, 48
	add	y, w0, y
	blt	y, t, 6f
	l32i	x, d, 40
	sub	y, y, x
6:	s32i	y, d, 36
	l32i	x, d, 32
	l32i	a0, d, 76
	l32i	n, d, 24
	mov	w, w0
	ldinc	m0, x
	ldinc	m1, x
	ldinc	m2, w
	wsr.acclo start
	l32i	y, d, 100
	jx	y
.Lrow_done:
	l32i	t, d, 28
	addi	t, t, -1
	s32i	t, d, 28
	beqz	t, 7f
	j	.Lrow
7:	l32i	a0, a1, 0
	retw
	.size	rsed_mac16_deep, . - rsed_mac16_deep
#undef d

	.irp	mode, 0, 1, 2
	.irp	count, 0, 1, 2, 3, 4, 5, 6, 8, 12
	outputs \count, \mode, 0
	.endr
	.irp	count, 3, 8
	outputs \count, \mode, 1
	.endr
	.endr

	.macro	address_of count, mode, slide
	.word	.Lcode_\count\()_\mode\()_\slide
	.endm

	.section .rodata
	.align	4
	.global	rsed_mac16_points_code
rsed_mac16_points_code:  // [mode][groups, or 0 for any number above 1]
	.irp	mode, 0, 1, 2
	.irp	count, 0, 1, 2, 3, 4, 5, 6, 0, 8, 0, 0, 0, 12
	address_of \count, \mode, 0
	.endr
	.endr
	.global	rsed_mac16_deep_code
rsed_mac16_deep_code:  // [mode][3 groups, 8 groups]
	.irp	mode, 0, 1, 2
	.irp	count, 3, 8
	address_of \count, \mode, 1
	.endr
	.endr

// Pixels of the channels c, c + 1, ... with one factor for each channel, into every wide-th place.
	.section .iram1.rsed_net, "ax"
	.align	4
	.global	rsed_mac16_scale
	.type	rsed_mac16_scale, @function
rsed_mac16_scale:  // (const uint8_t* in, int in_step, int n, uint8_t* out, int out_step, const int32_t* round)
	entry	a1, 32         // round: factor, zero, multiplier, plus, minus, right
	l32i	a8, a7, 0
	l32i	a9, a7, 4
	l32i	a10, a7, 8
	l32i	a11, a7, 12
	l32i	a12, a7, 16
	l32i	a13, a7, 20
	ssr	a13
	sub	a5, a5, a6
	loopnez	a4, 1f
	l8ui	a13, a2, 0
	add	a5, a5, a6
	sub	a13, a13, a9
	mull	a13, a13, a8
	add	a2, a2, a3
	mulsh	a13, a13, a10
	mov	a14, a11
	movltz	a14, a12, a13
	add	a13, a13, a14
	sra	a13, a13
	clamps	a13, a13, 7
	addi	a13, a13, -128
	s8i	a13, a5, 0
1:	retw
	.size	rsed_mac16_scale, . - rsed_mac16_scale

// Four bytes at a time into 16-bit values: channels 0, 2, 1, 3.
	.section .iram1.rsed_net, "ax"
	.align	4
	.global	rsed_mac16_widen
	.type	rsed_mac16_widen, @function
rsed_mac16_widen:  // (const uint8_t* in, int words, uint8_t* out)
	entry	a1, 32
	movi	a5, 0x00ff00ff
	srli	a6, a3, 1
	beqz	a6, 2f
	loop	a6, 1f
	l32i	a7, a2, 0
	l32i	a8, a2, 4
	addi	a2, a2, 8
	and	a9, a7, a5
	srli	a7, a7, 8
	and	a7, a7, a5
	s32i	a9, a4, 0
	s32i	a7, a4, 4
	and	a9, a8, a5
	srli	a8, a8, 8
	and	a8, a8, a5
	s32i	a9, a4, 8
	s32i	a8, a4, 12
	addi	a4, a4, 16
1:
2:	bbci	a3, 0, 3f
	l32i	a7, a2, 0
	and	a9, a7, a5
	srli	a7, a7, 8
	and	a7, a7, a5
	s32i	a9, a4, 0
	s32i	a7, a4, 4
3:	retw
	.size	rsed_mac16_widen, . - rsed_mac16_widen

// n bytes from every in_step-th place to every out_step-th place
	.align	4
	.global	rsed_mac16_copy
	.type	rsed_mac16_copy, @function
rsed_mac16_copy:  // (const uint8_t* in, int in_step, int n, uint8_t* out, int out_step)
	entry	a1, 32
	srli	a9, a4, 1
	loopnez	a9, 1f
	l8ui	a7, a2, 0
	add	a2, a2, a3
	l8ui	a8, a2, 0
	add	a2, a2, a3
	s8i	a7, a5, 0
	add	a5, a5, a6
	s8i	a8, a5, 0
	add	a5, a5, a6
1:	bbci	a4, 0, 2f
	l8ui	a7, a2, 0
	s8i	a7, a5, 0
2:	retw
	.size	rsed_mac16_copy, . - rsed_mac16_copy

// n places of one channel, from `count` rows into columns of 16-bit values
	.macro	columns count, column
	.align	4
	.global	rsed_mac16_columns\count
	.type	rsed_mac16_columns\count, @function
rsed_mac16_columns\count:  // (const uint8_t* const rows[], int offset, int n, uint8_t* out)
	entry	a1, 32
	l32i	a6, a2, 0
	l32i	a7, a2, 4
	l32i	a8, a2, 8
	add	a6, a6, a3
	add	a7, a7, a3
	add	a8, a8, a3
	.if \count == 5
	l32i	a9, a2, 12
	l32i	a10, a2, 16
	add	a9, a9, a3
	add	a10, a10, a3
	.endif
	srli	a2, a4, 2
	loopnez	a2, 1f
	.irp	i, 0, 1, 2, 3
	one_place \count, \i, \column * \i
	.endr
	addi	a6, a6, 4
	addi	a7, a7, 4
	addi	a8, a8, 4
	.if \count == 5
	addi	a9, a9, 4
	addi	a10, a10, 4
	.endif
	addi	a5, a5, 4 * \column
1:	extui	a2, a4, 0, 2
	loopnez	a2, 2f
	one_place \count, 0, 0
	addi	a6, a6, 1
	addi	a7, a7, 1
	addi	a8, a8, 1
	.if \count == 5
	addi	a9, a9, 1
	addi	a10, a10, 1
	.endif
	addi	a5, a5, \column
2:	retw
	.size	rsed_mac16_columns\count, . - rsed_mac16_columns\count
	.endm

	.macro	one_place count, at, to
	l8ui	a11, a6, \at
	l8ui	a12, a7, \at
	l8ui	a13, a8, \at
	.if \count == 5
	l8ui	a14, a9, \at
	l8ui	a15, a10, \at
	.endif
	s8i	a11, a5, \to
	s8i	a12, a5, \to + 2
	s8i	a13, a5, \to + 4
	.if \count == 5
	s8i	a14, a5, \to + 6
	s8i	a15, a5, \to + 8
	.endif
	.endm

	columns	3, 8
	columns	5, 12
#endif

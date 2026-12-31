// Inner loops of rsed_net.c for the Xtensa cores with the 16-bit multiply-accumulate unit: ESP32 and ESP32-S3.
// They give the same results as rsed_net_kernels.h. One multiplication takes one cycle, and both operands load in
// parallel. A load instruction of the unit adds 4 to its address first, so every pointer starts 4 bytes early.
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

// sum in y -> the output byte. `mode`: 0 the zero point is -128, 1 any zero point, 2 with a table for the activation
	.macro	finish mode
	mulsh	y, y, mult
	.if \mode == 0
	add	y, y, plus
	.else
	mov	t, plus
	movltz	t, minus, y
	add	y, y, t
	.endif
	sra	y, y
	clamps	y, y, 7
	.if \mode == 2
	add	y, y, lut
	l8ui	y, y, 0
	.else
	addi	y, y, -128
	.endif
	s8i	y, out, 0
	add	out, out, step
	.endm

	.macro	four_products
	mula.dd.ll.ldinc m1, x, m0, m2
	mula.dd.hh.ldinc m3, w, m0, m2
	mula.dd.ll.ldinc m0, x, m1, m3
	mula.dd.hh.ldinc m2, w, m1, m3
	.endm

// n outputs. `slide`: 0 the inputs follow each other, 1 the next input starts x_step bytes after this one.
	.macro	outputs count, mode, slide
	.if \count
	loop	n, .Lend_\count\()_\mode\()_\slide
	.else
.Lnext_\count\()_\mode\()_\slide:
	.endif
	.if \slide
	ldinc	m0, x
	.endif
	ldinc	m2, w
	wsr.acclo start
	.if \count
	.rept	\count
	four_products
	.endr
	.else
	loop	groups, .Lsum_\mode\()_\slide
	four_products
.Lsum_\mode\()_\slide:
	.endif
	.if \slide
	add	x, x, a0
	.endif
	mov	w, w0
	rsr.acclo y
	finish	\mode
	.if \count
.Lend_\count\()_\mode\()_\slide:
	.else
	addi	n, n, -1
	bnez	n, .Lnext_\count\()_\mode\()_\slide
	.endif
	j	.Ldone
	.endm

	.section .iram1.rsed_net, "ax"
	.literal_position
	.align	4
	.global	rsed_mac16_dots
	.type	rsed_mac16_dots, @function
rsed_mac16_dots:  // (const rsed_dots_t*)
	entry	a1, 32
	s32i	a0, a1, 0
	mov	a13, a2
	l32i	w0, a13, 4
	l32i	out, a13, 8
	l32i	step, a13, 12
	l32i	n, a13, 16
	l32i	start, a13, 20
	l32i	mult, a13, 24
	l32i	plus, a13, 28
	l32i	minus, a13, 32
	l32i	lut, a13, 36
	l32i	groups, a13, 40
	l32i	a0, a13, 44
	l32i	y, a13, 48
	ssr	y
	l32i	y, a13, 52       // code of the loop
	l32i	x, a13, 0
	addi	w0, w0, -4
	addi	x, x, -4
	mov	w, w0
	bnez	a0, 1f
	ldinc	m0, x
1:	jx	y
.Ldone:
	l32i	a0, a1, 0
	retw
	.size	rsed_mac16_dots, . - rsed_mac16_dots

	.macro	entry_of count, mode, slide
	.align	4
.Lcode_\count\()_\mode\()_\slide:
	outputs	\count, \mode, \slide
	.endm

	.irp	mode, 0, 1, 2
	.irp	count, 0, 1, 2, 3, 4, 5, 6, 7, 8
	entry_of \count, \mode, 0
	.endr
	.irp	count, 0, 3, 8
	entry_of \count, \mode, 1
	.endr
	.endr

	.macro	address_of count, mode, slide
	.word	.Lcode_\count\()_\mode\()_\slide
	.endm

	.section .rodata
	.align	4
	.global	rsed_mac16_code
rsed_mac16_code:  // [mode][groups, or 0 for any number]
	.irp	mode, 0, 1, 2
	.irp	count, 0, 1, 2, 3, 4, 5, 6, 7, 8
	address_of \count, \mode, 0
	.endr
	.endr
	.global	rsed_mac16_slide_code
rsed_mac16_slide_code:  // [mode][any number, 3 groups, 8 groups]
	.irp	mode, 0, 1, 2
	.irp	count, 0, 3, 8
	address_of \count, \mode, 1
	.endr
	.endr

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

// The same for weights, multiplied by 256.
	.align	4
	.global	rsed_mac16_weights
	.type	rsed_mac16_weights, @function
rsed_mac16_weights:  // (const int8_t* in, int words, int16_t* out)
	entry	a1, 32
	movi	a5, 0xff00ff00
	srli	a6, a3, 1
	beqz	a6, 2f
	loop	a6, 1f
	l32i	a7, a2, 0
	l32i	a8, a2, 4
	addi	a2, a2, 8
	and	a9, a7, a5
	slli	a7, a7, 8
	and	a7, a7, a5
	s32i	a9, a4, 4
	s32i	a7, a4, 0
	and	a9, a8, a5
	slli	a8, a8, 8
	and	a8, a8, a5
	s32i	a9, a4, 12
	s32i	a8, a4, 8
	addi	a4, a4, 16
1:
2:	bbci	a3, 0, 3f
	l32i	a7, a2, 0
	and	a9, a7, a5
	slli	a7, a7, 8
	and	a7, a7, a5
	s32i	a9, a4, 4
	s32i	a7, a4, 0
3:	retw
	.size	rsed_mac16_weights, . - rsed_mac16_weights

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

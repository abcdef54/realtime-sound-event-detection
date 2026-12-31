// Inner loops of rsed_net.c for the vector unit of the ESP32-S3 (PIE). Same results as rsed_net_vector.h.
//
// One instruction multiplies 16 pairs of signed bytes, adds the products to one sum (ACCX) or to 16 sums of 20 bits
// (QACC), and loads 16 bytes. A loaded register and a sum can be used two instructions later without a wait: see table
// 1.7-2 of the ESP32-S3 Technical Reference Manual. All vectors are aligned to 16 bytes.
#include "sdkconfig.h"
#include "rsed_net_pie.h"
#if RSED_NET_PIE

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

// (y + a rounding number) >> right, then the clamp and the table. The product y is ready, and t holds `plus`.
// `mode`: 0 the zero point is -128, so a negative y always gives -128. 1 any zero point. 2 with a table
	.macro	round_y mode
	.if \mode
	movltz	t, minus, y
	add	y, y, t
	.else
	add	y, y, plus
	.endif
	sra	y, y
	clamps	y, y, 7
	.if \mode == 2
	add	y, y, lut
	l8ui	y, y, 0
	.endif
	.if \mode
	add	out, out, step
	.endif
	s8i	y, out, 0
	.endm

// ACCX -> the output byte
	.macro	finish mode
	.if \mode
	mov	t, plus
	.else
	add	out, out, step
	.endif
	rur.accx_0 y
	addx8	y, y, start
	mulsh	y, y, mult
	ee.zero.accx
	round_y	\mode
	.endm

	.macro	multiply qx, qw
	ee.vmulas.s8.accx.ld.ip \qx, x, 16, \qx, \qw
	.endm

// n outputs of 1 to 6 groups of 16 products. The weights stay in registers.
	.macro	few_groups count, mode
	.align	4
.Lcode_\count\()_\mode:
	.irp	i, 0, 1, 2, 3, 4, 5
	.if \i < \count
	ee.vld.128.ip q\i, w, 16
	.endif
	.endr
	.if \count <= 4            // each group has its own register for the pixels
	ee.vld.128.ip q4, x, 16
	.if \count > 1
	ee.vld.128.ip q5, x, 16
	.endif
	.if \count > 2
	ee.vld.128.ip q6, x, 16
	.endif
	.if \count > 3
	ee.vld.128.ip q7, x, 16
	.endif
	.elseif \count == 5
	ee.vld.128.ip q5, x, 16
	ee.vld.128.ip q6, x, 16
	.else
	ee.vld.128.ip q6, x, 16
	ee.vld.128.ip q7, x, 16
	.endif
	loopnez	n, .Lend_\count\()_\mode
	.if \count <= 4
	multiply q4, q0
	.if \count > 1
	multiply q5, q1
	.endif
	.if \count > 2
	multiply q6, q2
	.endif
	.if \count > 3
	multiply q7, q3
	.endif
	.elseif \count == 5
	multiply q5, q0
	multiply q6, q1
	multiply q5, q2
	ee.vmulas.s8.accx.ld.ip q7, x, 16, q6, q3
	ee.vmulas.s8.accx.ld.ip q6, x, 16, q5, q4
	ee.orq	q5, q7, q7
	.else
	multiply q6, q0
	multiply q7, q1
	multiply q6, q2
	multiply q7, q3
	multiply q6, q4
	multiply q7, q5
	.endif
	finish	\mode
.Lend_\count\()_\mode:
	j	.Lchannel_done
	.endm

// n outputs of any number of groups above 1
	.macro	many_groups odd, mode
	.align	4
.Lmany_\odd\()_\mode:
	ee.vld.128.ip q0, x, 16
	mov	w0, w
	ee.vld.128.ip q1, w, 16
.Lnext_\odd\()_\mode:
	loop	groups, .Lsum_\odd\()_\mode
	ee.vld.128.ip q3, w, 16
	ee.vmulas.s8.accx.ld.ip q2, x, 16, q0, q1
	ee.vld.128.ip q1, w, 16
	ee.vmulas.s8.accx.ld.ip q0, x, 16, q2, q3
.Lsum_\odd\()_\mode:
	.if \odd
	ee.vmulas.s8.accx.ld.ip q0, x, 16, q0, q1
	.endif
	mov	w, w0
	finish	\mode
	addi	n, n, -1
	ee.vld.128.ip q1, w, 16
	bnez	n, .Lnext_\odd\()_\mode
	l32i	t, a0, 20
	add	w, w0, t
	j	.Lchannel_done
	.endm

	.section .iram1.rsed_net, "ax"
	.literal_position

// Every channel of a 1x1 convolution
	.align	4
	.global	rsed_pie_points
	.type	rsed_pie_points, @function
rsed_pie_points:  // (rsed_pie_points_t*)
	entry	a1, 32
	s32i	a0, a1, 0
	mov	a0, a2
	l32i	w, a0, 4
	l32i	step, a0, 16
	l32i	groups, a0, 24
	l32i	lut, a0, 36
	ee.zero.accx
.Lchannel:
	l32i	t, a0, 8
	l32i	out, a0, 12
	l32i	x, a0, 0
	l32i	start, t, 0
	l32i	mult, t, 4
	l32i	plus, t, 8
	l32i	y, t, 12
	addi	t, t, 16
	s32i	t, a0, 8
	addi	t, out, 1
	s32i	t, a0, 12
	sub	out, out, step
	addi	minus, plus, -4
	ssr	y
	l32i	n, a0, 28
	l32i	y, a0, 40
	jx	y
.Lchannel_done:
	l32i	t, a0, 32
	addi	t, t, -1
	s32i	t, a0, 32
	beqz	t, 3f
	j	.Lchannel
3:	l32i	a0, a1, 0
	retw
	.size	rsed_pie_points, . - rsed_pie_points

	.irp	mode, 0, 1, 2
	.irp	count, 1, 2, 3, 4, 5, 6
	few_groups \count, \mode
	.endr
	many_groups 0, \mode
	many_groups 1, \mode
	.endr

// The sums of 16 channels that are filtered alone, for n windows of k places with k rows.
	.macro	window_part i, k
	.if (\i & 1) == 0
	.if \i == \k * \k - 1
	ee.vmulas.s8.qacc.ld.xp q0, a2, a8, q0, q1
	ee.vld.128.ip q1, a3, 16
	.else
	next_weight \i, \k, q3
	next_pixel \i, \k, q2, q0, q1
	.endif
	.else
	next_weight \i, \k, q1
	next_pixel \i, \k, q0, q2, q3
	.endif
	.endm

	.macro	next_weight i, k, to
	.if \i == \k * \k - 2
	ee.vld.128.ip \to, a3, -16 * (\k * \k - 1)
	.else
	ee.vld.128.ip \to, a3, 16
	.endif
	.endm

	.macro	next_pixel i, k, to, qx, qw
	.if (\i + 2) % \k == 0 && \i != \k * \k - 2
	ee.vmulas.s8.qacc.ld.xp \to, a2, a9, \qx, \qw
	.elseif \i == \k * \k - 2
	ee.vmulas.s8.qacc.ld.xp \to, a2, a10, \qx, \qw
	.else
	ee.vmulas.s8.qacc.ld.ip \to, a2, 16, \qx, \qw
	.endif
	.endm

	.macro	deep k
	.align	4
	.global	rsed_pie_deep\k
	.type	rsed_pie_deep\k, @function
rsed_pie_deep\k:  // (const int8_t* x, const int8_t* w, int column, int step, int n, uint8_t* sums)
	entry	a1, 32
	addi	a9, a4, -16 * (\k - 1)      // from the last row of a place to the first row of the next
	addi	a10, a4, 16
	movi	a8, \k - 1
	mull	a10, a10, a8
	sub	a10, a5, a10                // from the last row of the last place to the next window
	movi	a8, 16
	ee.vld.128.ip q0, a2, 16
	ee.vld.128.ip q1, a3, 16
	ee.zero.qacc
	loopnez	a6, .Ldeep_end_\k
	.irp	i, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24
	.if \i < \k * \k
	window_part \i, \k
	.endif
	.endr
	ee.st.qacc_l.l.128.ip a7, 16
	ee.st.qacc_l.h.32.ip a7, 16
	ee.st.qacc_h.l.128.ip a7, 16
	ee.st.qacc_h.h.32.ip a7, 16
	ee.zero.qacc
.Ldeep_end_\k:
	retw
	.size	rsed_pie_deep\k, . - rsed_pie_deep\k
	.endm

	deep	3
	deep	5

// n sums of one channel -> bytes. A sum has 20 bits. The channels 0, 2, ... start at a byte, and 1, 3, ... end at one.
	.macro	bytes odd, mode
	.align	4
.Lbytes_\odd\()_\mode:
	loopnez	n, .Lbytes_end_\odd\()_\mode
	l32i	y, x, 0
	addi	x, x, 64
	.if \odd
	srai	y, y, 12
	.else
	sext	y, y, 19
	.endif
	addx8	y, y, start
	mulsh	y, y, mult
	.if \mode
	mov	t, plus
	.else
	add	out, out, step
	.endif
	round_y	\mode
.Lbytes_end_\odd\()_\mode:
	retw
	.endm

	.align	4
	.global	rsed_pie_bytes
	.type	rsed_pie_bytes, @function
rsed_pie_bytes:  // (const uint8_t* sums, const int32_t* params, int8_t* out, int step, int n, const void* code), lut on the stack
	entry	a1, 32
	mov	t, a7
	l32i	lut, a1, 32
	l32i	start, a3, 0
	l32i	mult, a3, 4
	l32i	plus, a3, 8
	l32i	y, a3, 12
	sub	out, out, step
	addi	minus, plus, -4
	ssr	y
	jx	t
	.irp	mode, 0, 1, 2
	bytes	0, \mode
	bytes	1, \mode
	.endr
	.size	rsed_pie_bytes, . - rsed_pie_bytes

// n vectors to every to_step-th byte, and a second time `again` bytes later when `again` is not 0
	.align	4
	.global	rsed_pie_spread
	.type	rsed_pie_spread, @function
rsed_pie_spread:  // (const int8_t* in, int step, int n, int8_t* out, int to_step, int again)
	entry	a1, 32
	add	a8, a5, a7
	srli	a9, a4, 1
	bbci	a4, 0, 1f
	ee.vld.128.xp q0, a2, a3
	ee.vst.128.xp q0, a5, a6
	ee.vst.128.xp q0, a8, a6
1:	beqz	a7, 3f
	loopnez	a9, 2f
	ee.vld.128.xp q0, a2, a3
	ee.vld.128.xp q1, a2, a3
	ee.vst.128.xp q0, a5, a6
	ee.vst.128.xp q1, a5, a6
	ee.vst.128.xp q0, a8, a6
	ee.vst.128.xp q1, a8, a6
2:	retw
3:	loopnez	a9, 4f
	ee.vld.128.xp q0, a2, a3
	ee.vld.128.xp q1, a2, a3
	ee.vst.128.xp q0, a5, a6
	ee.vst.128.xp q1, a5, a6
4:	retw
	.size	rsed_pie_spread, . - rsed_pie_spread

	.align	4
	.global	rsed_pie_fill
	.type	rsed_pie_fill, @function
rsed_pie_fill:  // (int8_t* out, int word, int vectors)
	entry	a1, 32
	ee.movi.32.q q0, a3, 0
	ee.movi.32.q q0, a3, 1
	ee.movi.32.q q0, a3, 2
	ee.movi.32.q q0, a3, 3
	loopnez	a4, 1f
	ee.vst.128.ip q0, a2, 16
1:	retw
	.size	rsed_pie_fill, . - rsed_pie_fill

// The sums of n pixels for 16 channels, in the format of rsed_pie_deep
	.align	4
	.global	rsed_pie_sum
	.type	rsed_pie_sum, @function
rsed_pie_sum:  // (const int8_t* in, int step, int n, uint8_t* sums)
	entry	a1, 32
	movi	a8, 0x01010101
	ee.movi.32.q q2, a8, 0
	ee.movi.32.q q2, a8, 1
	ee.movi.32.q q2, a8, 2
	ee.movi.32.q q2, a8, 3
	srli	a9, a4, 1
	ee.vld.128.xp q0, a2, a3
	ee.zero.qacc
	ee.vld.128.xp q1, a2, a3
	loopnez	a9, 1f
	ee.vmulas.s8.qacc.ld.xp q0, a2, a3, q0, q2
	ee.vmulas.s8.qacc.ld.xp q1, a2, a3, q1, q2
1:	bbci	a4, 0, 2f
	ee.vmulas.s8.qacc q0, q2
2:	nop
	nop
	ee.st.qacc_l.l.128.ip a5, 16
	ee.st.qacc_l.h.32.ip a5, 16
	ee.st.qacc_h.l.128.ip a5, 16
	ee.st.qacc_h.h.32.ip a5, 16
	retw
	.size	rsed_pie_sum, . - rsed_pie_sum

// The sum of two tensors, as in add_vectors. A value moves to the high byte of 16 bits, and so does the result: the
// limits of 16 bits then clamp it to 8 bits.
	.macro	sum_half x, y, to, load
	ee.zero.qacc
	ee.vsmulas.s16.qacc \x, q6, 0
	ee.vsmulas.s16.qacc \y, q6, 1
	ee.vsmulas.s16.qacc q7, q6, 2
	ee.srcmb.s16.qacc \to, a7, 0
	.if \load
	ee.vsmulas.s16.qacc.ld.incp \x, a2, \x, q6, 3
	ee.vsmulas.s16.qacc.ld.incp \y, a3, \y, q6, 4
	.else
	ee.vsmulas.s16.qacc \x, q6, 3
	ee.vsmulas.s16.qacc \y, q6, 4
	.endif
	ee.vsmulas.s16.qacc q7, q6, 5
	ee.srcmb.s16.qacc \to, a8, 0
	.endm

	.align	4
	.global	rsed_pie_add
	.type	rsed_pie_add, @function
rsed_pie_add:  // (const int8_t* a, const int8_t* b, const int16_t* v, int vectors, int8_t* out)
	entry	a1, 32
	ee.vld.128.ip q6, a4, 16
	ee.vld.128.ip q7, a4, 16
	movi	a7, 14
	movi	a8, 12
	ee.vld.128.ip q1, a2, 16
	ee.vld.128.ip q3, a3, 16
	loopnez	a5, 1f
	ee.zero.q q0
	ee.zero.q q2
	ee.vzip.8 q0, q1
	ee.vzip.8 q2, q3
	sum_half q0, q2, q4, 0
	sum_half q1, q3, q5, 1
	ee.vunzip.8 q4, q5
	ee.vst.128.ip q5, a6, 16
1:	retw
	.size	rsed_pie_add, . - rsed_pie_add

// Pixels times the coefficients of their channels, as in scale_pixels
	.macro	scale_half x, to, free, load
	ee.vcmp.lt.s16 q3, \x, q7
	ee.vsubs.s16 \x, \x, q7
	ee.zero.qacc
	ee.vmulas.s16.qacc.ld.ip q2, a9, 16, \x, q2
	ee.srcmb.s16.qacc \free, a11, 0
	ee.vmulas.s16.qacc.ld.ip q2, a9, 16, \x, q2
	.if \load
	ee.vsmulas.s16.qacc.ld.incp q4, a2, q5, q6, 0
	.else
	ee.vsmulas.s16.qacc q5, q6, 0
	.endif
	ee.vsmulas.s16.qacc q3, q6, 1
	ee.srcmb.s16.qacc \to, a12, 0
	.endm

	.align	4
	.global	rsed_pie_scale
	.type	rsed_pie_scale, @function
rsed_pie_scale:  // (const int8_t* in, int groups, int pixels, const int16_t* split, const int16_t* head, int8_t* out)
	entry	a1, 32
	ee.vld.128.ip q6, a6, 16
	ee.vld.128.ip q5, a6, 16
	ee.vld.128.ip q7, a6, 16
	movi	a11, 14
	movi	a12, 4
	ee.vld.128.ip q4, a2, 16
2:	mov	a9, a5
	ee.vld.128.ip q2, a9, 16
	loop	a3, 1f
	ee.zero.q q1
	ee.vcmp.lt.s8 q1, q4, q1
	ee.vzip.8 q4, q1
	scale_half q4, q0, q0, 0
	scale_half q1, q1, q4, 1
	ee.vunzip.8 q0, q1
	ee.vst.128.ip q1, a7, 16
1:	addi	a4, a4, -1
	bnez	a4, 2b
	retw
	.size	rsed_pie_scale, . - rsed_pie_scale

// The windows of the first layer: first each place as 4 bytes (its rows 0, 1, 2 and a 0), then 4 places for each window.
// A window starts at the place before it, 8 bytes after the one before.
	.align	4
	.global	rsed_pie_windows
	.type	rsed_pie_windows, @function
rsed_pie_windows:  // (const rsed_pie_windows_t*)
	entry	a1, 32
	l32i	a3, a2, 0
	l32i	a4, a2, 4
	l32i	a5, a2, 8
	l32i	a6, a2, 12
	l32i	a7, a2, 16
	l32i	a8, a2, 20
	l32i	a9, a2, 24
	l32i	a10, a2, 36
	loopnez	a9, 1f
	ee.vld.128.xp q0, a3, a6
	ee.vld.128.xp q1, a4, a7
	ee.vld.128.xp q2, a5, a8
	ee.zero.q q3
	ee.vzip.8 q0, q2
	ee.vzip.8 q1, q3
	ee.vzip.8 q0, q1
	ee.vzip.8 q2, q3
	ee.vst.128.ip q0, a10, 16
	ee.vst.128.ip q1, a10, 16
	ee.vst.128.ip q2, a10, 16
	ee.vst.128.ip q3, a10, 16
1:	l32i	a9, a2, 28
	l32i	a11, a2, 32
	l32i	a10, a2, 36
	movi	a3, 16
	movi	a4, -8
	addi	a10, a10, -4
	loopnez	a9, 2f
	ee.ld.128.usar.xp q0, a10, a3
	ee.vld.128.xp q1, a10, a4
	ee.src.q q2, q0, q1
	ee.vst.128.ip q2, a11, 16
2:	retw
	.size	rsed_pie_windows, . - rsed_pie_windows

	.section .rodata
	.align	4
	.global	rsed_pie_points_code
rsed_pie_points_code:  // [mode][1 to 6 groups, an even number, an odd number]
	.irp	mode, 0, 1, 2
	.word	.Lcode_1_\mode, .Lcode_2_\mode, .Lcode_3_\mode, .Lcode_4_\mode, .Lcode_5_\mode, .Lcode_6_\mode, .Lmany_0_\mode, .Lmany_1_\mode
	.endr
	.global	rsed_pie_bytes_code
rsed_pie_bytes_code:  // [mode][even channel, odd channel]
	.irp	mode, 0, 1, 2
	.word	.Lbytes_0_\mode, .Lbytes_1_\mode
	.endr
#endif

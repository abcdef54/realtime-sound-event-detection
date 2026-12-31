#include "rsed_net.h"

#include <string.h>

#include "rsed_net_pie.h"
#if RSED_NET_VECTOR
#include "rsed_net_vector.h"
#else
#include "rsed_net_kernels.h"
static inline int pitch(int channels) { return channels; }  // bytes from one pixel to the next
#endif

#ifdef RSED_NET_CLOCK  // cycles by kind of layer: 0-5 whole tensors, 8 filters, 9 convolutions and 10 sums of rows
#include "esp_cpu.h"
extern uint32_t rsed_net_clock[128];  // from 16: each layer of the second part
#define CLOCK(k, ...)                                        \
    do {                                                     \
        const uint32_t from_ = esp_cpu_get_cycle_count();    \
        __VA_ARGS__;                                         \
        rsed_net_clock[k] += esp_cpu_get_cycle_count() - from_; \
    } while (0)
#else
#define CLOCK(k, ...) __VA_ARGS__
#endif

enum { PW, DW, ADD, MEAN, STEM, CHAIN };
enum { SKIP_IS_RING = 1, HAS_FACTORS = 2 };
#if RSED_NET_VECTOR
enum { VERSION = 3 };
#else
enum { VERSION = 2 };
#endif

// The rows of a window that depend on its start and its end, for a window of 50 rows. network.py checks these numbers.
enum { START_ROWS = 3, END_ROWS = 2, WINDOW_ROWS = 50, HALF_COLUMNS = 11 };

struct rsed_net_op {  // OP_FORMAT in network.py
    uint8_t kind, k, stride, pad;
    uint16_t ih, iw, ic, oh, ow, oc, px;  // h: time, w: frequency. px: pixels that a convolution widens at once
    uint8_t zin, zscale, zfactor, flags;
    int16_t zout, zmul;
    int32_t in, in2, out, tmp;  // places in the arena. For rows: ring, skip and save, places in the kept rows
    int32_t w, params, lut, mul, mul_right, chain;
    int32_t factors, vectors;  // of the vector layout: a place in the constants, and whether a sum has no tables
};
typedef struct rsed_net_op op_t;

static inline int up16(int n) { return (n + 15) & ~15; }

// ---- rows ----

static inline int ring_bytes(const op_t* o) { return up16(o->iw * pitch(o->ic)); }
static inline int out_bytes(const op_t* o) { return o->ow * pitch(o->oc); }  // of one row

static uint8_t* next_row(const rsed_net_pass_t* p, int i) { return p->rings + p->ops[i].in + p->pos[i] * ring_bytes(&p->ops[i]); }

static void pass_open(rsed_net_pass_t* p)
{
    p->made = 0;
    for (int i = 0; i < p->count; i++) {
        const op_t* o = &p->ops[i];
        p->pos[i] = 0;
        if (o->kind != STEM && o->kind != DW) continue;
        memset(p->rings + o->in, o->zin, o->pad * ring_bytes(o));
        p->pos[i] = o->pad;
        p->due[i] = o->k - o->pad;
    }
}

static void pass_forward(const rsed_net_t* net, rsed_net_pass_t* p, int i, const uint8_t* pixels);

// The two layouts differ in these functions. `pixels` is a row as the next convolution reads it.
static uint8_t* scratch_of(rsed_net_t* net, const op_t* ops, int count, uint8_t* at);
#if RSED_NET_VECTOR
static inline const int8_t* table_of(const rsed_net_t* net, const op_t* o) { return o->lut < 0 ? 0 : (const int8_t*)net->constants + o->lut + 128; }
static inline const rsed_channel_t* params_of(const rsed_net_t* net, const op_t* o) { return (const rsed_channel_t*)(net->constants + o->params); }
static inline const int8_t* weights_of(const rsed_net_t* net, const op_t* o) { return (const int8_t*)net->constants + o->w; }
static inline int zero_of(const op_t* o) { return (int8_t)o->zin; }
enum { OFFSET = 0 };

static void copy_frame(const uint8_t* frame, int n, uint8_t* out)
{
    for (int i = 0; i < n; i++) out[i] = frame[i] ^ 128;
}

static void convolve_row(const rsed_net_t* net, const op_t* o, const uint8_t* pixels, uint8_t* out, int by_pixel)
{
    (void)by_pixel;
    points((const int8_t*)pixels, o->ow, pitch(o->ic), weights_of(net, o), params_of(net, o), o->oc, o->zout, table_of(net, o), (int8_t*)out, pitch(o->oc));
}

static void first_row(const rsed_net_t* net, const op_t* o, const uint8_t* const* rows, uint8_t* out)
{
    single_channel(rows, o->iw, zero_of(o), (int8_t*)net->columns);
    points((const int8_t*)net->columns, o->ow, 16, weights_of(net, o), params_of(net, o), o->oc, o->zout, table_of(net, o), (int8_t*)out, pitch(o->oc));
}

static void filter_row(const rsed_net_t* net, const op_t* o, const uint8_t* const* rows, uint8_t* out, int by_pixel)
{
    (void)by_pixel;
    deep_row(rows, o->k, o->oc, o->iw, o->pad, zero_of(o), weights_of(net, o), params_of(net, o), o->zout, table_of(net, o), o->stride,
             (int8_t*)out, o->ow, (int8_t*)net->columns);
}

static const uint8_t* pixels_of_row(const rsed_net_t* net, const op_t* o, const uint8_t* row) { return (void)net, (void)o, row; }
static const uint8_t* pixels_of_tensor(const rsed_net_t* net, const op_t* o, const uint8_t* in) { return (void)net, (void)o, in; }

static void add_all(const rsed_net_t* net, const op_t* o, const uint8_t* a, const uint8_t* b, int n, uint8_t* out)
{
    const uint8_t* numbers = net->constants + o->w;
    if (o->vectors) {
        add_vectors((const int8_t*)a, (const int8_t*)b, (const int16_t*)numbers, n, (int8_t*)out);
    } else {
        add_bytes(a, b, (const int32_t*)numbers, n, out);
    }
}

static const uint8_t* add_rows(const rsed_net_t* net, const op_t* o, const uint8_t* a, const uint8_t* b)
{
    add_all(net, o, a, b, out_bytes(o), net->pixels);
    return net->pixels;
}
#else
static inline const uint8_t* table_of(const rsed_net_t* net, const op_t* o) { return o->lut < 0 ? 0 : net->constants + o->lut; }
static inline const int32_t* params_of(const rsed_net_t* net, const op_t* o) { return (const int32_t*)(net->constants + o->params); }
static inline int zero_of(const op_t* o) { return o->zin; }
enum { OFFSET = 128 };

static void copy_frame(const uint8_t* frame, int n, uint8_t* out) { memcpy(out, frame, n); }

static void convolve_row(const rsed_net_t* net, const op_t* o, const uint8_t* pixels, uint8_t* out, int by_pixel)
{
    pointwise(pixels, o->iw, o->ic, (const int8_t*)net->constants + o->w, params_of(net, o), o->oc, o->zout, table_of(net, o), out,
              by_pixel ? o->oc : 1, by_pixel ? 1 : o->ow, net->weights);
}

static void filter_rows(const rsed_net_t* net, const op_t* o, const uint8_t* const* rows, uint8_t* out, int step, int channel_step)
{
    deep_rows(rows, o->k, o->oc, o->kind == STEM ? 0 : o->iw, o->iw, o->pad, o->zin, (const int16_t*)(net->constants + o->w), params_of(net, o),
              o->zout, table_of(net, o), o->stride, out, step, channel_step, o->ow, net->columns);
}

static void first_row(const rsed_net_t* net, const op_t* o, const uint8_t* const* rows, uint8_t* out) { filter_rows(net, o, rows, out, 1, o->ow); }

static void filter_row(const rsed_net_t* net, const op_t* o, const uint8_t* const* rows, uint8_t* out, int by_pixel)
{
    filter_rows(net, o, rows, out, by_pixel ? o->oc : wide_pixel(o->oc), by_pixel);
}

static const uint8_t* pixels_of_row(const rsed_net_t* net, const op_t* o, const uint8_t* row)
{
    gather(row, o->ow, o->oc, net->pixels);
    return net->pixels;
}

static const uint8_t* pixels_of_tensor(const rsed_net_t* net, const op_t* o, const uint8_t* in)
{
    widen(in, o->iw, o->ic, net->pixels);
    return net->pixels;
}

static void add_all(const rsed_net_t* net, const op_t* o, const uint8_t* a, const uint8_t* b, int n, uint8_t* out)
{
    add_bytes(a, b, (const int32_t*)(net->constants + o->w), n, out);
}

static const uint8_t* add_rows(const rsed_net_t* net, const op_t* o, const uint8_t* a, const uint8_t* b)
{
    add_to_pixels(a, b, (const int32_t*)(net->constants + o->w), o->ow, o->oc, net->pixels);
    return net->pixels;
}
#endif

// The next row of layer i is in its ring.
static void pass_row(const rsed_net_t* net, rsed_net_pass_t* p, int i)
{
    const op_t* o = &p->ops[i];
    p->pos[i] = (uint8_t)(p->pos[i] + 1 == o->k ? 0 : p->pos[i] + 1);
    if (--p->due[i]) return;
    p->due[i] = o->stride;
    const uint8_t* rows[5] = {0};
    for (int r = 0, at = p->pos[i]; r < o->k; r++, at = at + 1 == o->k ? 0 : at + 1) rows[r] = p->rings + o->in + at * ring_bytes(o);
    if (o->kind == STEM) {
        CLOCK(8, first_row(net, o, rows, next_row(p, i + 1)));
        pass_row(net, p, i + 1);
        return;
    }
    CLOCK(8, filter_row(net, o, rows, net->pixels, 0));
    pass_forward(net, p, i + 1, net->pixels);
}

// `pixels` is the input of layer i.
static void pass_forward(const rsed_net_t* net, rsed_net_pass_t* p, int i, const uint8_t* pixels)
{
    for (;; i++) {
        const op_t* o = &p->ops[i];
        const int last = i + 1 == p->count;
        const op_t* next = last ? 0 : o + 1;
        uint8_t* out = last ? p->out + p->made % p->out_rows * up16(out_bytes(o)) : next->kind == DW ? next_row(p, i + 1) : net->row;
        if (o->out >= 0) {  // a later sum reads this row
            out = p->rings + o->out + p->pos[i] * up16(out_bytes(o));
            p->pos[i] ^= 1;
        }
        const int by_pixel = last && p->interleaved;
        if (by_pixel) out = p->out + p->made * out_bytes(o);
        CLOCK(9, convolve_row(net, o, pixels, out, by_pixel));
        if (last) {
            p->made++;
            return;
        }
        if (next->kind == DW) {
            pass_row(net, p, i + 1);
            return;
        }
        if (next->kind == PW) {
            CLOCK(10, pixels = pixels_of_row(net, o, out));
            continue;
        }
        i++;  // a sum with an older row
        const uint8_t* old;
        if (next->flags & SKIP_IS_RING) {
            const op_t* ring = &p->ops[next->in2];
            const int middle = p->pos[next->in2] + 1 == ring->k ? 0 : p->pos[next->in2] + 1;
            old = p->rings + ring->in + middle * ring_bytes(ring);
        } else {
            old = p->rings + next->in2 + p->pos[i] * up16(out_bytes(next));
            p->pos[i] ^= 1;
        }
        CLOCK(10, pixels = add_rows(net, next, out, old));
    }
}

static void pass_frame(const rsed_net_t* net, rsed_net_pass_t* p, const uint8_t* frame)
{
    copy_frame(frame, p->ops[0].iw, next_row(p, 0));
    pass_row(net, p, 0);
}

static void pass_close(const rsed_net_t* net, rsed_net_pass_t* p)  // the border after the last row
{
    for (int i = 0; i < p->count; i++) {
        const op_t* o = &p->ops[i];
        if (o->kind != STEM && o->kind != DW) continue;
        for (int n = 0; n < o->pad; n++) {
            memset(next_row(p, i), o->zin, ring_bytes(o));
            pass_row(net, p, i);
        }
    }
}

// The last layer of the first part: one row of the tensor between the parts.
static void window_column(const rsed_net_t* net, const uint8_t* const* rows, uint8_t* out)
{
    const op_t* o = &net->ops[net->file->roll_ops - 1];
    CLOCK(8, filter_row(net, o, rows, out, 1));
}

// Buffers for one row of these layers: `rows` of the layout in network.py
static uint8_t* scratch_of(rsed_net_t* net, const op_t* ops, int count, uint8_t* at)
{
    int pixels = 0, row = 0, columns = 0, weights = 0;
    for (const op_t* o = ops; o < ops + count; o++) {
#if RSED_NET_VECTOR
        if ((o->kind == DW || o->kind == ADD) && out_bytes(o) > pixels) pixels = out_bytes(o);
        const int need = o->kind == STEM ? o->ow * 16 + 32 : o->kind == DW ? (o->iw + 2 * o->pad) * o->k * 16 + 64 * (o->ow < SUMS ? o->ow : SUMS) : 0;
#else
        const int wide = o->kind == DW || o->kind == ADD ? o->ow * wide_pixel(o->oc) : o->iw * wide_pixel(o->ic);
        if (wide > pixels) pixels = wide;
        if (wide_pixel(o->ic) > weights) weights = wide_pixel(o->ic);
        const int need = o->kind == STEM || o->kind == DW ? columns_bytes(o->iw, o->pad, o->k) : 0;
#endif
        if (out_bytes(o) > row) row = out_bytes(o);
        if (need > columns) columns = need;
    }
    net->pixels = at;
    net->row = at += up16(pixels);
    net->columns = at += up16(row);
    net->weights = at += up16(columns);
    return at + up16(weights);
}

// The loops for the MAC16 unit write only the low byte of the 16-bit values in `pixels` and `columns`.
static void clear_pixels(rsed_net_t* net)
{
    if (OFFSET) memset(net->pixels, 0, net->weights - net->pixels);
}

// ---- whole tensors ----

#if RSED_NET_VECTOR
static void whole_pointwise(const rsed_net_t* net, const op_t* o)
{
    const int step = pitch(o->ic), all = o->iw * o->ih, copy = o->flags & HAS_FACTORS || o->in == o->out;
    const int8_t* in = (const int8_t*)net->arena + o->in;
    int8_t *out = (int8_t*)net->arena + o->out, *split = (int8_t*)net->arena + o->tmp;
    int8_t* pixels = split + (o->flags & HAS_FACTORS ? 4 * step : 0);
    for (int left = all; left > 0; left -= o->px) {
        const int n = !copy ? all : left < o->px ? left : o->px;
        if (o->flags & HAS_FACTORS) {
            scale_pixels(in, n, step, (const int16_t*)(net->constants + o->factors), net->arena + o->in2, (int16_t*)split, pixels);
        } else if (copy) {
            memcpy(pixels, in, n * step);
        }
        points(copy ? pixels : in, n, step, weights_of(net, o), params_of(net, o), o->oc, o->zout, table_of(net, o), out, pitch(o->oc));
        if (!copy) return;
        in += n * step;
        out += n * pitch(o->oc);
    }
}

static void whole_depthwise(const rsed_net_t* net, const op_t* o)
{
    deep_whole((const int8_t*)net->arena + o->in, o->ih, o->iw, o->ic, o->k, o->pad, o->stride, zero_of(o), weights_of(net, o), params_of(net, o), o->zout,
               table_of(net, o), (int8_t*)net->arena + o->out, o->oh, o->ow, o->px, (int8_t*)net->arena + o->tmp);
}

static inline void add_pixels(const uint8_t* in, int pixels, int channels, int32_t* sums) { add_up((const int8_t*)in, pixels, channels, sums); }
#else
static void whole_pointwise(const rsed_net_t* net, const op_t* o)
{
    const uint8_t* in = net->arena + o->in;
    uint8_t* out = net->arena + o->out;
    uint8_t *weights = net->arena + o->tmp, *pixels = weights + up16(wide_pixel(o->ic));
    const rsed_round_t q = round_of(o->mul, o->flags & HAS_FACTORS ? o->mul_right : 8, o->zmul);
    for (int left = o->iw * o->ih; left > 0; left -= o->px) {
        const int n = left < o->px ? left : o->px;
        if (o->flags & HAS_FACTORS) {
            widen_scaled(in, n, o->ic, o->zscale, net->arena + o->in2, o->zfactor, &q, pixels);
        } else {
            widen(in, n, o->ic, pixels);
        }
        pointwise(pixels, n, o->ic, (const int8_t*)net->constants + o->w, params_of(net, o), o->oc, o->zout,
                  table_of(net, o), out, o->oc, 1, weights);
        in += n * o->ic;
        out += n * o->oc;
    }
}

static void whole_depthwise(const rsed_net_t* net, const op_t* o)
{
    deep_whole(net->arena + o->in, o->ih, o->iw, o->ic, o->k, o->pad, o->stride, o->zin, (const int8_t*)net->constants + o->w, params_of(net, o), o->zout,
               table_of(net, o), net->arena + o->out, o->oh, o->ow, net->arena + o->tmp);
}

static inline void add_pixels(const uint8_t* in, int pixels, int channels, int32_t* sums) { add_up(in, pixels, channels, sums); }
#endif

static void whole_mean(const rsed_net_t* net, const op_t* o)
{
    int32_t* sums = (int32_t*)(net->arena + o->tmp);
    add_pixels(net->arena + o->in, o->ih * o->iw, o->ic, sums);
    for (int c = 0; c < o->ic; c++) {
        const int64_t sum = sums[c] - zero_of(o) * o->ih * o->iw;
        const int32_t high = (int32_t)((sum * o->mul + (1 << 30)) >> 31);
        const int right = o->mul_right - 7;
        const int32_t v = (right ? (high + (1 << (right - 1)) - (high < 0)) >> right : high) + o->zout;
        net->arena[o->out + c] = (uint8_t)((v < -128 ? -128 : v > 127 ? 127 : v) + OFFSET);
    }
}

static void whole_chain(rsed_net_t* net, const op_t* o)  // a wide block, row by row
{
    rsed_net_t part = *net;
    const op_t* first = net->ops + o->chain;
    uint8_t* at = net->arena + o->tmp;
    rsed_net_pass_t p = {.ops = first, .count = 3, .rings = at, .out = net->arena + o->out, .out_rows = o->oh, .interleaved = 1};
    scratch_of(&part, first, 3, at + first[1].k * ring_bytes(&first[1]));
    clear_pixels(&part);
    pass_open(&p);
    for (int y = 0; y < o->ih; y++) pass_forward(&part, &p, 0, pixels_of_tensor(&part, o, net->arena + o->in + y * o->iw * pitch(o->ic)));
    pass_close(&part, &p);
}

static void second_part(rsed_net_t* net)
{
    const op_t* o = net->ops + net->file->chain_ops_end;
    for (int i = 0; i < net->file->rest_ops; i++, o++) {
        CLOCK(16 + i, switch (o->kind) {
            case PW: CLOCK(0, whole_pointwise(net, o)); break;
            case DW: CLOCK(1, whole_depthwise(net, o)); break;
            case MEAN: CLOCK(3, whole_mean(net, o)); break;
            case CHAIN: CLOCK(5, whole_chain(net, o)); break;
            default: CLOCK(2, add_all(net, o, net->arena + o->in, net->arena + o->in2, o->oh * out_bytes(o), net->arena + o->out));
        });
    }
    for (int k = 0; OFFSET && k < net->file->outputs; k++) {
        for (int i = 0; i < net->out_at[net->file->outputs + k]; i++) net->arena[net->out_at[k] + i] ^= 128;
    }
}

// ---- the stream ----

static const op_t* last_row_op(const rsed_net_file_t* f) { return (const op_t*)(f + 1) + f->roll_ops - 1; }
static int column_bytes(const rsed_net_file_t* f) { return out_bytes(last_row_op(f)); }

int rsed_net_rows_bytes(const void* file)
{
    const rsed_net_file_t* f = file;
    return f->rows_bytes + up16(HALF_COLUMNS * column_bytes(f));
}

int rsed_net_arena_bytes(const void* file) { return ((const rsed_net_file_t*)file)->arena_bytes; }

int rsed_net_open(rsed_net_t* net, const void* file, uint8_t* rows, uint8_t* arena)
{
    const rsed_net_file_t* f = file;
    if (f->magic != 0x314E5352 || f->version != VERSION || f->roll_ops > RSED_NET_ROWS || f->outputs > RSED_NET_OUTPUTS) return 0;
#if RSED_NET_PIE
    if (((uintptr_t)file | (uintptr_t)rows | (uintptr_t)arena) & 15) return 0;  // The vector unit ignores these bits.
#endif
    memset(net, 0, sizeof *net);
    net->file = f;
    net->ops = (const op_t*)(f + 1);
    net->constants = (const uint8_t*)file + f->constants;
    net->out_at = (const int32_t*)(net->ops + f->chain_ops_end + f->rest_ops);
    net->arena = arena;
    net->half = rows + f->rows_bytes;
    // Between two windows the arena holds the tensor of the current window. The free parts serve the rows.
    scratch_of(net, net->ops, f->roll_ops, arena + f->free);
    uint8_t* at = arena + f->extra;
    net->main = (rsed_net_pass_t){.ops = net->ops, .count = f->roll_ops - 1, .rings = rows, .out = rows + last_row_op(f)->in, .out_rows = last_row_op(f)->k};
    net->edge = (rsed_net_pass_t){.ops = net->ops, .count = f->roll_ops - 1, .rings = at, .out = at + f->pass_bytes, .out_rows = START_ROWS};
    rsed_net_reset(net);
    return 1;
}

void rsed_net_reset(rsed_net_t* net)
{
    pass_open(&net->main);
    clear_pixels(net);
    net->rows = net->edge_open = net->finished = 0;
}

static uint8_t* kept_row(const rsed_net_t* net, int back)  // back = 1: the newest row of the first part
{
    const rsed_net_pass_t* p = &net->main;
    return p->out + (p->made + p->out_rows - back) % p->out_rows * ring_bytes(last_row_op(net->file));
}

// Column of the tensor of the window that starts `rows` rows ago
static void add_column(rsed_net_t* net, int rows, uint8_t* tensor)
{
    const int bytes = column_bytes(net->file), edge = ring_bytes(last_row_op(net->file));
    const uint8_t* e = net->edge.out;
    if (rows == 7) {  // rows 3..6 are kept, and rows 0..2 come from the pass over the start
        const uint8_t* const row[9] = {0, 0, e, e + edge, e + 2 * edge, kept_row(net, 4), kept_row(net, 3), kept_row(net, 2), kept_row(net, 1)};
        for (int k = 0; k < 3; k++) window_column(net, row + 2 * k, tensor + k * bytes);
        net->edge_open = 0;
    } else if (rows > 7 && rows % 2 && rows < WINDOW_ROWS - END_ROWS) {
        const uint8_t* const row[5] = {kept_row(net, 5), kept_row(net, 4), kept_row(net, 3), kept_row(net, 2), kept_row(net, 1)};
        window_column(net, row, tensor + (rows - 3) / 2 * bytes);
    }
}

// The outputs stay in the arena until the stream continues. Then the next window takes it.
static void next_window(rsed_net_t* net)
{
    if (!net->finished) return;
    net->finished = 0;
    net->rows -= net->file->hop_rows;
    clear_pixels(net);
    memcpy(net->arena + net->file->window, net->half, HALF_COLUMNS * column_bytes(net->file));
}

void rsed_net_frame(rsed_net_t* net, const uint8_t* frame)
{
    next_window(net);
    const int before = net->main.made;
    pass_frame(net, &net->main, frame);
    if (net->edge_open && net->edge.made < START_ROWS) pass_frame(net, &net->edge, frame);
    if (net->main.made == before) return;
    if (net->main.made == 2 * net->main.out_rows) net->main.made = net->main.out_rows;
    net->rows++;
    add_column(net, net->rows, net->arena + net->file->window);
    add_column(net, net->rows - net->file->hop_rows, net->half);
}

void rsed_net_start(rsed_net_t* net)
{
    next_window(net);
    net->edge_open = 1;
    pass_open(&net->edge);
}

void rsed_net_edge(rsed_net_t* net, const uint8_t* frame) { pass_frame(net, &net->edge, frame); }

void rsed_net_finish(rsed_net_t* net, const uint8_t* last)
{
    const rsed_net_file_t* f = net->file;
    // Continue a copy of the rows over the end of the window.
    rsed_net_pass_t end = net->main;
    end.rings = net->edge.rings;
    end.out = net->edge.out;
    end.out_rows = END_ROWS;
    end.made = 0;
    memcpy(end.rings, net->main.rings, f->pass_bytes);
    pass_frame(net, &end, last);
    pass_close(net, &end);
    const int bytes = column_bytes(f), edge = ring_bytes(last_row_op(f));
    const uint8_t* const row[7] = {kept_row(net, 4), kept_row(net, 3), kept_row(net, 2), kept_row(net, 1), end.out, end.out + edge, 0};
    window_column(net, row, net->arena + f->window + 23 * bytes);
    window_column(net, row + 2, net->arena + f->window + 24 * bytes);
    second_part(net);
    net->finished = 1;
}

const int8_t* rsed_net_output(const rsed_net_t* net, int k, int* length)
{
    if (length) *length = net->out_at[net->file->outputs + k];
    return (const int8_t*)net->arena + net->out_at[k];
}

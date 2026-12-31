#include "rsed_net.h"

#include <string.h>

#include "rsed_net_kernels.h"

enum { PW, DW, ADD, MEAN, STEM, CHAIN };
enum { SKIP_IS_RING = 1, HAS_FACTORS = 2 };

// The rows of a window that depend on its start and its end, for a window of 50 rows. gen_net.py checks these numbers.
enum { START_ROWS = 3, END_ROWS = 2, WINDOW_ROWS = 50, HALF_COLUMNS = 11 };

struct rsed_net_op {  // OP_FORMAT in gen_net.py
    uint8_t kind, k, stride, pad;
    uint16_t ih, iw, ic, oh, ow, oc, px;  // h: time, w: frequency. px: pixels that a convolution widens at once
    uint8_t zin, zscale, zfactor, flags;
    int16_t zout, zmul;
    int32_t in, in2, out, tmp;  // places in the arena. For rows: ring, skip and save, places in the kept rows
    int32_t w, params, lut, mul, mul_right, chain, reserved[2];
};
typedef struct rsed_net_op op_t;

static inline int up16(int n) { return (n + 15) & ~15; }
static inline int plane_width(const op_t* o) { return (o->iw + 2 * o->pad + 3) & ~3; }

// ---- rows ----

static inline int ring_bytes(const op_t* o) { return up16(o->iw * o->ic); }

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

static void pass_forward(const rsed_net_t* net, rsed_net_pass_t* p, int i);

// The next row of layer i is in its ring.
static void pass_row(const rsed_net_t* net, rsed_net_pass_t* p, int i)
{
    const op_t* o = &p->ops[i];
    p->pos[i] = (uint8_t)(p->pos[i] + 1 == o->k ? 0 : p->pos[i] + 1);
    if (--p->due[i]) return;
    p->due[i] = o->stride;
    const uint8_t* rows[5];
    for (int r = 0, at = p->pos[i]; r < o->k; r++, at = at + 1 == o->k ? 0 : at + 1) rows[r] = p->rings + o->in + at * ring_bytes(o);
    const int8_t* w = (const int8_t*)net->constants + o->w;
    const int32_t* params = (const int32_t*)(net->constants + o->params);
    const uint8_t* lut = o->lut < 0 ? 0 : net->constants + o->lut;
    const int width = plane_width(o), kk = o->k * o->k;
    if (o->kind == STEM) {
        uint8_t* out = next_row(p, i + 1);
        take_plane(rows, o->k, 0, 1, o->iw, o->pad, o->zin, net->plane, width);
        for (int c = 0; c < o->oc; c++) filter_row(net->plane, width, o->k, o->stride, w + kk * c, params + 2 * c, o->zout, lut, out + c * o->ow, 1, o->ow);
        pass_row(net, p, i + 1);
        return;
    }
    const int wide = ((o->oc + 3) & ~3) * 2;
    for (int c = 0; c < o->oc; c++) {
        take_plane(rows, o->k, c * o->iw, 1, o->iw, o->pad, o->zin, net->plane, width);
        filter_row(net->plane, width, o->k, o->stride, w + kk * c, params + 2 * c, o->zout, lut, net->x16 + slot16(c), wide, o->ow);
    }
    pass_forward(net, p, i + 1);
}

// The input of layer i is ready as 16-bit pixels.
static void pass_forward(const rsed_net_t* net, rsed_net_pass_t* p, int i)
{
    for (;; i++) {
        const op_t* o = &p->ops[i];
        const int last = i + 1 == p->count;
        const op_t* next = last ? 0 : o + 1;
        uint8_t* out = last ? p->out + p->made % p->out_rows * up16(o->ow * o->oc) : next->kind == DW ? next_row(p, i + 1) : net->row;
        if (o->out >= 0) {  // a later sum reads this row
            out = p->rings + o->out + p->pos[i] * up16(o->ow * o->oc);
            p->pos[i] ^= 1;
        }
        const int mixed = last && p->interleaved;
        if (mixed) out = p->out + p->made * o->ow * o->oc;
        pointwise(net->x16, o->iw, o->ic, (const int8_t*)net->constants + o->w, (const int32_t*)(net->constants + o->params), o->oc, o->zout,
                  o->lut < 0 ? 0 : net->constants + o->lut, out, mixed ? o->oc : 1, mixed ? 1 : o->ow, net->weights);
        if (last) {
            p->made++;
            return;
        }
        if (next->kind == DW) {
            pass_row(net, p, i + 1);
            return;
        }
        if (next->kind == PW) {
            gather(out, o->ow, o->oc, net->x16);
            continue;
        }
        i++;  // a sum with an older row
        const uint8_t* old;
        if (next->flags & SKIP_IS_RING) {
            const op_t* ring = &p->ops[next->in2];
            const int middle = p->pos[next->in2] + 1 == ring->k ? 0 : p->pos[next->in2] + 1;
            old = p->rings + ring->in + middle * ring_bytes(ring);
        } else {
            old = p->rings + next->in2 + p->pos[i] * up16(next->ow * next->oc);
            p->pos[i] ^= 1;
        }
        add_rows(out, old, (const int32_t*)(net->constants + next->w), next->ow, next->oc, net->x16);
    }
}

static void pass_frame(const rsed_net_t* net, rsed_net_pass_t* p, const uint8_t* frame)
{
    memcpy(next_row(p, 0), frame, p->ops[0].iw);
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
    const int width = plane_width(o);
    for (int c = 0; c < o->oc; c++) {
        take_plane(rows, o->k, c * o->iw, 1, o->iw, o->pad, o->zin, net->plane, width);
        filter_row(net->plane, width, o->k, o->stride, (const int8_t*)net->constants + o->w + o->k * o->k * c,
                   (const int32_t*)(net->constants + o->params) + 2 * c, o->zout, o->lut < 0 ? 0 : net->constants + o->lut, out + c, o->oc, o->ow);
    }
}

// ---- whole tensors ----

static void whole_pointwise(const rsed_net_t* net, const op_t* o)
{
    const uint8_t* in = net->arena + o->in;
    uint8_t* out = net->arena + o->out;
    const int wide = ((o->ic + 3) & ~3) * 2;
    uint8_t *weights = net->arena + o->tmp, *x16 = weights + up16(wide);
    const rsed_round_t q = round_of(o->mul, o->flags & HAS_FACTORS ? o->mul_right : 8, o->zmul);
    for (int left = o->iw * o->ih; left > 0; left -= o->px) {
        const int n = left < o->px ? left : o->px;
        if (o->flags & HAS_FACTORS) {
            widen_scaled(in, n, o->ic, o->zscale, net->arena + o->in2, o->zfactor, &q, x16);
        } else {
            widen(in, n, o->ic, x16);
        }
        pointwise(x16, n, o->ic, (const int8_t*)net->constants + o->w, (const int32_t*)(net->constants + o->params), o->oc, o->zout,
                  o->lut < 0 ? 0 : net->constants + o->lut, out, o->oc, 1, weights);
        in += n * o->ic;
        out += n * o->oc;
    }
}

static void whole_depthwise(const rsed_net_t* net, const op_t* o)
{
    const int width = plane_width(o), kk = o->k * o->k;
    int16_t* plane = (int16_t*)(net->arena + o->tmp);
    for (int c = 0; c < o->ic; c++) {
        const uint8_t* rows[1];
        for (int y = -o->pad; y < o->ih + o->pad; y++) {
            rows[0] = y < 0 || y >= o->ih ? 0 : net->arena + o->in + y * o->iw * o->ic;
            take_plane(rows, 1, c, o->ic, o->iw, o->pad, o->zin, plane + (y + o->pad) * width, width);
        }
        for (int y = 0; y < o->oh; y++) {
            filter_row(plane + y * o->stride * width, width, o->k, o->stride, (const int8_t*)net->constants + o->w + kk * c,
                       (const int32_t*)(net->constants + o->params) + 2 * c, o->zout, o->lut < 0 ? 0 : net->constants + o->lut,
                       net->arena + o->out + y * o->ow * o->oc + c, o->oc, o->ow);
        }
    }
}

static void whole_mean(const rsed_net_t* net, const op_t* o)
{
    int32_t* sums = (int32_t*)(net->arena + o->tmp);
    add_up(net->arena + o->in, o->ih * o->iw, o->ic, sums);
    for (int c = 0; c < o->ic; c++) {
        const int64_t sum = sums[c] - o->zin * o->ih * o->iw;
        const int32_t high = (int32_t)((sum * o->mul + (1 << 30)) >> 31);
        const int right = o->mul_right - 7;
        const int32_t v = (right ? (high + (1 << (right - 1)) - (high < 0)) >> right : high) + o->zout;
        net->arena[o->out + c] = (uint8_t)((v < -128 ? -128 : v > 127 ? 127 : v) + 128);
    }
}

static void whole_chain(rsed_net_t* net, const op_t* o)  // a wide block, row by row
{
    rsed_net_t part = *net;
    const op_t* first = net->ops + o->chain;
    uint8_t* at = net->arena + o->tmp;
    rsed_net_pass_t p = {.ops = first, .count = 3, .rings = at, .out = net->arena + o->out, .out_rows = o->oh, .interleaved = 1};
    at += first[1].k * ring_bytes(&first[1]);
    part.x16 = at;
    const int narrow = first[0].iw * ((first[0].ic + 3) & ~3), broad = first[1].ow * ((first[1].oc + 3) & ~3);
    at += up16(2 * (narrow > broad ? narrow : broad));
    part.plane = (int16_t*)at;
    at += up16(first[1].k * plane_width(&first[1]) * 2);
    part.weights = at;
    pass_open(&p);
    memset(part.x16, 0, part.weights - part.x16);  // every second byte stays 0
    for (int y = 0; y < o->ih; y++) {
        widen(net->arena + o->in + y * o->iw * o->ic, o->iw, o->ic, part.x16);
        pass_forward(&part, &p, 0);
    }
    pass_close(&part, &p);
}

static void second_part(rsed_net_t* net)
{
    const op_t* o = net->ops + net->file->chain_ops_end;
    for (int i = 0; i < net->file->rest_ops; i++, o++) {
        switch (o->kind) {
            case PW: whole_pointwise(net, o); break;
            case DW: whole_depthwise(net, o); break;
            case MEAN: whole_mean(net, o); break;
            case CHAIN: whole_chain(net, o); break;
            default: add_bytes(net->arena + o->in, net->arena + o->in2, (const int32_t*)(net->constants + o->w), o->oh * o->ow * o->oc, net->arena + o->out);
        }
    }
    for (int k = 0; k < net->file->outputs; k++) {
        for (int i = 0; i < net->out_at[net->file->outputs + k]; i++) net->arena[net->out_at[k] + i] ^= 128;
    }
}

// ---- the stream ----

static const op_t* last_row_op(const rsed_net_file_t* f) { return (const op_t*)(f + 1) + f->roll_ops - 1; }
static int column_bytes(const rsed_net_file_t* f) { return last_row_op(f)->ow * last_row_op(f)->oc; }

int rsed_net_rows_bytes(const void* file)
{
    const rsed_net_file_t* f = file;
    return f->rows_bytes + up16(HALF_COLUMNS * column_bytes(f));
}

int rsed_net_arena_bytes(const void* file) { return ((const rsed_net_file_t*)file)->arena_bytes; }

int rsed_net_open(rsed_net_t* net, const void* file, uint8_t* rows, uint8_t* arena)
{
    const rsed_net_file_t* f = file;
    if (f->magic != 0x314E5352 || f->version != 1 || f->roll_ops > RSED_NET_ROWS || f->outputs > RSED_NET_OUTPUTS) return 0;
    memset(net, 0, sizeof *net);
    net->file = f;
    net->ops = (const op_t*)(f + 1);
    net->constants = (const uint8_t*)file + f->constants;
    net->out_at = (const int32_t*)(net->ops + f->chain_ops_end + f->rest_ops);
    net->arena = arena;
    net->half = rows + f->rows_bytes;
    // Between two windows the arena holds the tensor of the current window. The free part serves the rows.
    int wide = 0, row = 0, plane = 0;
    for (int i = 0; i < f->roll_ops; i++) {
        const op_t* o = &net->ops[i];
        const int in = o->iw * ((o->ic + 3) & ~3) * 2, out = o->ow * ((o->oc + 3) & ~3) * 2;
        if (o->kind == PW && in > wide) wide = in;
        if ((o->kind == DW || o->kind == ADD) && i + 1 < f->roll_ops && out > wide) wide = out;
        if (o->ow * o->oc > row) row = o->ow * o->oc;
        if ((o->kind == DW || o->kind == STEM) && o->k * plane_width(o) * 2 > plane) plane = o->k * plane_width(o) * 2;
    }
    uint8_t* at = arena + f->free;
    net->x16 = at;
    net->row = at += up16(wide);
    net->plane = (int16_t*)(at += up16(row));
    net->weights = at += up16(plane);
    at = arena + f->free + up16(f->scratch_bytes);
    net->main = (rsed_net_pass_t){.ops = net->ops, .count = f->roll_ops - 1, .rings = rows, .out = rows + last_row_op(f)->in, .out_rows = last_row_op(f)->k};
    net->edge = (rsed_net_pass_t){.ops = net->ops, .count = f->roll_ops - 1, .rings = at, .out = at + f->pass_bytes, .out_rows = START_ROWS};
    rsed_net_reset(net);
    return 1;
}

void rsed_net_reset(rsed_net_t* net)
{
    pass_open(&net->main);
    memset(net->x16, 0, net->row - net->x16);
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
    memset(net->x16, 0, net->row - net->x16);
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

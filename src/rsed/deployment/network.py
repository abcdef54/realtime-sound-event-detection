"""Turn the INT8 feature model of a detector into the network file that rsed_c/core/rsed_net.c runs.

    python rsed_c/host/gen_net.py src/rsed/resources/detectors/strix_4.0/features_int8.tflite build/strix_4.0.net

The results equal those of TensorFlow Lite Micro for every input. The script proves the rounding of each channel for all
sums that the channel can reach, and stops when it finds a layer or a number that the engine cannot represent.
"""
import argparse
import hashlib
import itertools
import math
import struct
import zlib
from pathlib import Path

import numpy as np
from ai_edge_litert import schema_py_generated as schema

OP = schema.BuiltinOperator
PW, DW, ADD, MEAN, STEM, CHAIN = range(6)
NAMES = ("PW", "DW", "ADD", "MEAN", "STEM", "CHAIN")
MAGIC, VERSION = 0x314E5352, 2  # "RSN1"
OP_FORMAT = "<4B7H4B2h2x12i"
HEADER_FORMAT = "<19iI2f32s"


def quantized_multiplier(x):
    """QuantizeMultiplier of TensorFlow Lite."""
    if x == 0:
        return 0, 0
    fraction, exponent = math.frexp(x)
    q = math.floor(fraction * 2**31 + 0.5)
    if q == 2**31:
        q, exponent = q // 2, exponent + 1
    return (0, 0) if exponent < -31 else (q, exponent)


def scaled(x, mult, shift):
    """MultiplyByQuantizedMultiplier of TensorFlow Lite, on int64 arrays."""
    left, right = np.maximum(shift, 0), np.maximum(-shift, 0)
    high = ((x << left) * mult + (1 << 30)) >> 31
    half = np.where(right > 0, 1 << np.maximum(right - 1, 0), 0)
    return np.where(right > 0, (high + half + (high >> 63)) >> right, high)


def fits(mult, right, zero_out, low, high):
    """Whether the engine can round all sums in [low, high] with 32-bit numbers."""
    plus = 64 + ((2 * zero_out + 1) << (right + 6))
    return (low * 256 * mult >> 32) + min(plus, 0) - 128 >= -2**31 and (high * 256 * mult >> 32) + max(plus, 0) < 2**31


def same_steps(one, other, zero_out, low, high):
    """Whether two pairs (mult, right) give the same output for all sums in [low, high]. Both outputs never decrease."""
    def out(pair, x):
        return max(-128, min(127, int(scaled(np.int64(x), np.int64(pair[0]), np.int64(-pair[1]))) + zero_out))

    if out(one, low) != out(other, low) or out(one, high) != out(other, high):
        return False
    for step in range(out(one, low) + 1, out(one, high) + 1):
        a, b = low, high  # out(a) < step <= out(b)
        while b - a > 1:
            middle = (a + b) >> 1
            a, b = (a, middle) if out(one, middle) >= step else (middle, b)
        if out(other, a) >= step or out(other, b) < step:
            return False
    return True


def rounding(mult, shift, zero_out, low, high, smallest=1):
    """The numbers (start, mult, right) with which the engine rounds every sum x in [low, high] like `scaled`.

    TensorFlow Lite computes h = floor(x * mult / 2^31 + 1/2) and then rounds h / 2^right, with halves away from zero.
    The engine computes y = floor((x << 8) * mult / 2^32), which is x * mult / 2^31 with 7 more bits. Floors can be
    nested, so h = (y + 64) >> 7 exactly, and the whole result is
        (y + 64 + (2^(right - 1) << 7) - (y < 0 ? 128 : 0)) >> (right + 7).
    When y is -64..-1, h is 0 and the 128 does not change the result. Only a mean can have right = 0, which means that
    h is the result. The arguments are arrays, one value per channel.
    A channel with one possible output gets no weights. Its sum is then `start` alone.
    """
    mult, shift, low, high = (np.asarray(v, np.int64) for v in (mult, shift, low, high))
    out = lambda x: np.clip(scaled(x, mult, shift) + zero_out, -128, 127)
    first = out(low)
    constant = first == out(high)
    fixed = (first - zero_out) << 9
    mult, right = np.where(constant, 1 << 30, mult), np.where(constant, 8, -shift)
    assert ((right >= smallest) & (right <= 20)).all(), "a scale is outside of the range of the engine"
    assert (constant | (np.maximum(np.abs(low), np.abs(high)) < 2**23)).all(), "a sum does not fit in 24 bits"
    if constant.any():
        assert (np.clip(scaled(fixed, mult, -right) + zero_out, -128, 127) == first)[constant].all()
    mult, right = mult.copy(), right.copy()
    for c in range(len(mult)):
        while not fits(int(mult[c]), int(right[c]), zero_out, *([int(fixed[c])] * 2 if constant[c] else (int(low[c]), int(high[c])))):
            assert not constant[c]
            smaller = (int(mult[c]) + 1) >> 1, int(right[c]) - 1
            assert same_steps((int(mult[c]), int(right[c])), smaller, zero_out, int(low[c]), int(high[c])), "a rounding does not fit in 32 bits"
            mult[c], right[c] = smaller
    return fixed, mult, right, constant


class Model:
    def __init__(self, raw):
        self.raw = raw
        self.model = schema.ModelT.InitFromPackedBuf(raw, 0)
        graph = self.model.subgraphs[0]
        self.tensors, self.operators, self.inputs = graph.tensors, graph.operators, [int(t) for t in graph.inputs]
        self.graph_outputs = [int(t) for t in graph.outputs]

    def code(self, op):
        c = self.model.operatorCodes[op.opcodeIndex]
        return max(c.builtinCode, c.deprecatedBuiltinCode)

    def data(self, t, dtype):
        return np.frombuffer(bytes(self.model.buffers[self.tensors[t].buffer].data), dtype)

    def shape(self, t):
        s = [int(v) for v in self.tensors[t].shape]
        return [1] * (4 - len(s)) + s

    def scale(self, t):
        return float(np.float32(self.tensors[t].quantization.scale[0]))

    def zero(self, t):
        return int(self.tensors[t].quantization.zeroPoint[0])

    def lookup(self, index):
        """The 256 results of an activation function, from the reference kernel itself."""
        import flatbuffers
        from tflite_micro.python.tflite_micro import runtime

        part = schema.ModelT.InitFromPackedBuf(self.raw, 0)
        graph = part.subgraphs[0]
        op = graph.operators[index]
        ends = [graph.tensors[int(op.inputs[0])], graph.tensors[int(op.outputs[0])]]
        for t in ends:
            t.shape, t.shapeSignature = [1, 1, 1, 256], None
        op.inputs, op.outputs = [0], [1]
        graph.tensors, graph.operators, graph.inputs, graph.outputs, part.signatureDefs = ends, [op], [0], [1], None
        builder = flatbuffers.Builder(1 << 21)
        builder.Finish(part.Pack(builder), b"TFL3")
        run = runtime.Interpreter.from_bytes(bytes(builder.Output()), arena_size=1 << 18)
        run.set_input(np.arange(-128, 128, dtype=np.int8).reshape(1, 1, 1, 256), 0)
        run.invoke()
        return run.get_output(0).ravel().astype(np.int16) + 128


class Blob:
    def __init__(self):
        self.bytes, self.seen = bytearray(), {}

    def put(self, array):
        raw = np.ascontiguousarray(array).tobytes()
        if raw not in self.seen:
            self.bytes.extend(b"\0" * (-len(self.bytes) % 16))
            self.seen[raw] = len(self.bytes)
            self.bytes.extend(raw)
        return self.seen[raw]


def sum_tables(model, a, e, b):
    """Two tables for the sum of two tensors: output = (table_a[x] + table_e[y]) >> 20. Checked for all 65,536 pairs."""
    twice = 2 * max(model.scale(a), model.scale(e))
    parts = []
    for t in (a, e):
        m, s = quantized_multiplier(model.scale(t) / twice)
        parts.append(scaled((np.arange(256) - 128 - model.zero(t)) << 20, np.int64(m), np.int64(s)))
    m, s = quantized_multiplier(twice / ((1 << 20) * model.scale(b)))
    exact = np.clip(scaled(parts[0][:, None] + parts[1][None], np.int64(m), np.int64(s)) + model.zero(b), -128, 127)
    first, second = (np.floor((np.arange(256) - 128 - model.zero(t)) * (model.scale(t) / model.scale(b)) * 2**20 + 0.5).astype(np.int64) for t in (a, e))
    first += (model.zero(b) << 20) + (1 << 19)
    for _ in range(200):  # A few pairs lie on a half. Move their entries by some millionths until all pairs agree.
        total = first[:, None] + second[None]
        # how far each sum is from the values that give the exact output
        up = np.where(exact > -128, np.maximum((exact << 20) - total, 0), 0)
        down = np.where(exact < 127, np.maximum(total - ((exact + 1) << 20) + 1, 0), 0)
        if not up.any() and not down.any():
            assert np.abs(total).max() < 2**31
            return np.stack([first, second]).astype(np.int32)
        x, y = np.unravel_index(np.argmax(up + down), up.shape)
        move = int(up[x, y] - down[x, y])
        if (up[x] + down[x] > 0).sum() >= (up[:, y] + down[:, y] > 0).sum():
            first[x] += move
        else:
            second[y] += move
    raise AssertionError("no tables equal the reference sum")


def read_layers(model, blob):
    """The operators as fused layers. Time is the first axis, because audio arrives in that order."""
    alias, pads, layers = {}, {}, []
    users = {}
    for op in model.operators:
        for t in op.inputs:
            users[int(t)] = users.get(int(t), 0) + 1
    real = lambda t: alias.get(int(t), int(t))
    made = {}  # tensor -> its layer
    for index, op in enumerate(model.operators):
        code, a, b = model.code(op), real(op.inputs[0]), int(op.outputs[0])
        if code == OP.RESHAPE:
            alias[b] = a
            users[a] = users.get(a, 0) + users.get(b, 0) - 1
            continue
        if code == OP.PAD:
            p = model.data(int(op.inputs[1]), np.int32).reshape(4, 2)
            assert p[1, 0] == p[1, 1] == p[2, 0] == p[2, 1] and model.zero(a) == model.zero(b)
            alias[b], pads[b] = a, int(p[1, 0])
            continue
        if code in (OP.HARD_SWISH, OP.LOGISTIC):
            maker = made[a]
            assert users[a] == 1 and maker["kind"] in (PW, DW, STEM) and maker["lut"] < 0
            maker["lut"], maker["dst"] = blob.put(model.lookup(index).astype(np.uint8)), b
            made[b] = maker
            continue
        i, u = model.shape(a), model.shape(b)
        d = dict(n=index, src=[a], dst=b, ih=i[2], iw=i[1], ic=i[3], oh=u[2], ow=u[1], oc=u[3], k=1, stride=1, pad=0,
                 zin=model.zero(a) + 128, zout=model.zero(b), w=0, par=0, lut=-1, factors=None, mul=(0, 0, 0),
                 mul_zero=0)
        zero_out = d["zout"]
        if code in (OP.CONV_2D, OP.DEPTHWISE_CONV_2D):
            deep = code == OP.DEPTHWISE_CONV_2D
            options, kernel = op.builtinOptions, model.data(int(op.inputs[1]), np.int8).reshape(model.shape(int(op.inputs[1]))).astype(np.int64)
            d.update(k=kernel.shape[1], stride=int(options.strideH))
            assert kernel.shape[1] == kernel.shape[2] and options.strideH == options.strideW
            given = pads.get(int(op.inputs[0]))
            if given is not None:
                assert options.padding == schema.Padding.VALID
                d["pad"] = given
            elif options.padding == schema.Padding.SAME:
                both = [max(0, (d[o] - 1) * d["stride"] + d["k"] - d[n]) for o, n in (("oh", "ih"), ("ow", "iw"))]
                assert both[0] == both[1] and both[0] % 2 == 0
                d["pad"] = both[0] // 2
            assert options.fusedActivationFunction in (0, 1) and (options.fusedActivationFunction == 0 or zero_out == -128)
            w = kernel[0].transpose(2, 1, 0) if deep else kernel[..., 0].transpose(0, 2, 1) if d["k"] == 3 else kernel[:, 0, 0, :]
            w = w.reshape(d["oc"], -1)  # one row per output channel. The rows of a filter are time.
            total = model.data(int(op.inputs[2]), np.int32).astype(np.int64) - (d["zin"]) * w.sum(1)
            low, high = total + 255 * np.minimum(w, 0).sum(1), total + 255 * np.maximum(w, 0).sum(1)
            fs = np.broadcast_to(np.asarray(model.tensors[int(op.inputs[1])].quantization.scale, np.float32).astype(np.float64), (d["oc"],))
            q = [quantized_multiplier(model.scale(a) * float(v) / model.scale(b)) for v in fs]
            fixed, m, right, constant = rounding([v[0] for v in q], [v[1] for v in q], zero_out, low, high)
            w = np.where(constant[:, None], 0, w)
            start = np.where(constant, fixed, total)
            assert (np.abs(start) < 2**23).all()
            d["par"] = blob.put(np.stack([start << 8 | right + 7, m], 1).astype(np.int32))
            if deep:
                d["kind"] = DW
            elif d["k"] == 3:
                assert d["ic"] == 1 and d["stride"] == 2
                d["kind"] = STEM
            else:
                assert d["k"] == 1
                d["kind"] = PW
                w = np.pad(w, ((0, 0), (0, -w.shape[1] % 4)))
            d["filters"] = w
        elif code == OP.ADD:
            assert op.builtinOptions.fusedActivationFunction == 0
            e = real(op.inputs[1])
            d.update(kind=ADD, src=[a, e], w=blob.put(sum_tables(model, a, e, b)))
        elif code == OP.MUL:
            assert op.builtinOptions.fusedActivationFunction == 0 and users[b] == 1
            e = real(op.inputs[1])
            if np.prod(model.shape(a)) < np.prod(model.shape(e)):
                a, e = e, a
            m, s = quantized_multiplier(model.scale(a) * model.scale(e) / model.scale(b))
            za, ze = model.zero(a) + 128, model.zero(e) + 128
            corners = [(x - za) * (y - ze) for x in (0, 255) for y in (0, 255)]
            _, _, right, constant = rounding([m], [s], zero_out, [min(corners)], [max(corners)])
            assert not constant.any()
            pending = dict(a=a, factors=e, mul=(m, int(right[0]) + 7, ze), zin=za, mul_zero=zero_out)
            made[b] = pending
            continue
        elif code == OP.MEAN:
            count = d["ih"] * d["iw"]
            m, s = quantized_multiplier(model.scale(a) / model.scale(b))
            adjust = min(63 - (64 - count.bit_length()), 32, 31 + s)
            assert adjust >= 0
            m, s = (m << adjust) // count, s - adjust
            _, _, right, constant = rounding([m], [s], zero_out, [-d["zin"] * count], [(255 - d["zin"]) * count], 0)
            assert not constant.any()
            d.update(kind=MEAN, oh=1, ow=1, oc=d["ic"], mul=(m, int(right[0]) + 7, 0))
        else:
            raise SystemExit(f"The engine has no operator {code}")
        before = made.get(d["src"][0])
        if before and "kind" not in before:  # the product with the factors of a squeeze block, done while the input is read
            assert d["kind"] == PW
            d.update(factors=before["factors"], mul=before["mul"], zscale=before["zin"], mul_zero=before["mul_zero"])
            d["src"] = [before["a"], before["factors"]]
        layers.append(d)
        made[b] = d
    return layers, [real(t) for t in model.graph_outputs]


def roll_layout(roll):
    """Places of the rows that the first layers keep. Every pass over the edge of a window has its own rows, except those
    of the last layer. Returns the size of all rows and the size of one pass."""
    at = 0
    aligned = lambda d, c: (d * c + 15) & ~15
    for d in roll:
        d["save"] = d["ring"] = d["skip"] = -1
    for d in roll[:-1]:
        if d["kind"] in (STEM, DW):
            d["ring"] = at
            at += d["k"] * aligned(d["iw"], d["ic"])
    for i, d in enumerate(roll):
        if d["kind"] != ADD:
            continue
        previous = roll[i - 1]["dst"]
        other = next(t for t in d["src"] if t != previous)
        d["swap"] = d["src"][0] != previous
        maker = next(j for j, x in enumerate(roll) if x["dst"] == other)
        if roll[maker + 1]["kind"] == DW and i == maker + 3:
            d["skip"], d["skip_ring"] = maker + 1, True  # the middle row of that window
        else:
            roll[maker]["save"] = d["skip"] = at
            at += 2 * aligned(d["ow"], d["oc"])
    roll[-1]["ring"] = at
    return at + roll[-1]["k"] * aligned(roll[-1]["iw"], roll[-1]["ic"]), at


def order_layers(rest, start, outputs):
    """The second part, with every mean as early as possible, so that long-lived tensors can go."""
    order, todo, have = [], rest[:], {start}
    while todo:
        nxt = next((d for d in todo if d["kind"] == MEAN and d["src"][0] in have), todo[0])
        assert all(t in have for t in nxt["src"])
        order.append(nxt)
        todo.remove(nxt)
        have.add(nxt["dst"])
    return order


def wide_row(d):
    """Bytes of one pixel of a 1x1 convolution as 16-bit values."""
    return ((d["ic"] + 3) & ~3) * 2


def columns_bytes(d):
    """One channel of a depthwise layer as 16-bit columns, with the border and one more column."""
    return ((d["iw"] + 2 * d["pad"] + 1) * (8 if d["k"] == 3 else 12) + 4 + 15) & ~15


def wide_filters(blob, d):
    """The filters of a layer that runs row by row, as 16-bit weights in the order of the columns."""
    k, places = d["k"], 4 if d["k"] == 3 else 6
    w = np.zeros((d["oc"], 12 if k == 3 else 32), np.int16)
    for row in range(k):
        for x in range(k):
            w[:, x * places + row] = d["filters"][:, row * k + x] * 256
    d["w"] = blob.put(w)


def chain_bytes(chain):
    """Rows and scratch of an expansion, a depthwise layer and a projection that run row by row."""
    first, deep, last = chain
    d = deep
    d["ring"], d["save"], d["skip"] = 0, -1, -1
    for x in (first, last):
        x["ring"] = x["save"] = x["skip"] = -1
    return d["k"] * ((d["iw"] * d["ic"] + 15) & ~15) + row_scratch(chain)


def row_scratch(ops):
    """Scratch for one row: 16-bit pixels, a finished row, one channel as 16-bit values and the weights of one channel."""
    wide = max((d["ow"] * ((d["oc"] + 3) & ~3) if d["kind"] in (DW, ADD) else d["iw"] * ((d["ic"] + 3) & ~3)) * 2 for d in ops)
    plane = max((columns_bytes(d) for d in ops if d["kind"] in (DW, STEM)), default=0)
    row = max(d["ow"] * d["oc"] for d in ops)
    weights = max(wide_row(d) for d in ops)
    return sum((v + 15) & ~15 for v in (wide, row, plane, weights))


def place_tensors(roll, rest, outputs, apart=()):
    """Addresses of all tensors of the second part. Returns the segments and the end of the last one.

    The convolutions in `apart` do not write over their input."""
    last = {t: k for k, d in enumerate(rest, 1) for t in d["src"]}
    last.update({t: len(rest) + 1 for t in outputs})
    size = {d["dst"]: (d["oh"] * d["ow"] * d["oc"] + 15) & ~15 for d in roll + rest}
    group, segments = {}, []  # tensors that share an address, and what they occupy over time

    def add(t, first, shared=None):
        group[t] = group[shared] if shared is not None else [None]
        segments.append(dict(tensor=t, size=size[t], first=first, end=last.get(t, first), place=group[t]))

    add(roll[-1]["dst"], 0)
    for k, d in enumerate(rest, 1):
        a = d["src"][0]
        if d["kind"] == ADD and last[a] != k and last[d["src"][1]] == k:
            d["src"].reverse()
            d["swap"] = not d.get("swap", False)
            a = d["src"][0]
        # A layer can write over its input when no later layer needs it: the output never passes the input.
        inplace = last[a] == k and size[d["dst"]] <= size[a] and (d["kind"] in (ADD, DW) or (d["kind"] == PW and d["ih"] * d["iw"] > 1 and d["n"] not in apart))
        add(d["dst"], k, a if inplace else None)
    places = {id(x["place"]): x["place"] for x in segments}
    parts = {key: [x for x in segments if x["place"] is place] for key, place in places.items()}
    for key in sorted(parts, key=lambda key: (-max(x["size"] for x in parts[key]), parts[key][0]["first"])):
        busy = sorted((y["place"][0], y["place"][0] + y["size"], x["size"]) for x in parts[key] for y in segments
                      if y["place"][0] is not None and y["first"] <= x["end"] and x["first"] <= y["end"])
        candidates = [0] + sorted(y for _, y, _ in busy)
        places[key][0] = next(at for at in candidates if all(at + need <= low or high <= at for low, high, need in busy))
    return segments, max(x["place"][0] + x["size"] for x in segments), size


def plan(layers, outputs, budget, wanted):
    """Put the tensors of the second part into one arena."""
    roll_end = next(k for k, d in enumerate(layers) if d["kind"] == MEAN)
    roll, rest = layers[:roll_end], order_layers(layers[roll_end:], layers[roll_end - 1]["dst"], outputs)
    users = {t: sum(t in d["src"] for d in rest) + (t in outputs) for d in rest for t in d["src"] + [d["dst"]]}

    def minimum(d):
        if d["kind"] == PW:
            return wide_row(d) * (min(d["ih"] * d["iw"], wanted) + 1) + 32
        if d["kind"] == DW:
            return columns_bytes(d) + (4 * 24 if d["k"] == 3 else 6 * 64) + 16
        if d["kind"] == CHAIN:
            return chain_bytes(d["chain"]) + 16
        return d["ic"] * 4 + 16 if d["kind"] == MEAN else 0

    def gap(segments, k, arena):
        best, at = (0, 0), 0
        for x, y in sorted((o["place"][0], o["place"][0] + o["size"]) for o in segments if o["first"] <= k <= o["end"]) + [(arena, arena)]:
            best, at = max(best, (x - at, at), key=lambda g: g[0]), max(at, y)
        return best

    while True:
        segments, tensors, size = place_tensors(roll, rest, outputs)
        need = []
        for k, d in enumerate(rest, 1):
            alive = {}
            for o in segments:
                if o["first"] <= k <= o["end"]:
                    alive[id(o["place"])] = max(alive.get(id(o["place"]), 0), o["size"])
            need.append((sum(alive.values()) + minimum(d), k))
        k = max(need)[1] - 1
        # When an expansion is the largest step, run it row by row with the next two layers.
        block = rest[k:k + 3]
        if k and rest[k - 1]["kind"] == PW and rest[k]["kind"] == DW:
            block = rest[k - 1:k + 2]
        if [d["kind"] for d in block] != [PW, DW, PW] or any(d["factors"] for d in block) or any(users[d["dst"]] != 1 for d in block[:2]):
            break
        first, final = block[0], block[2]
        joined = dict(kind=CHAIN, n=first["n"], src=first["src"][:], dst=final["dst"], chain=block, factors=None,
                      **{name: first[name] for name in ("ih", "iw", "ic")}, **{name: final[name] for name in ("oh", "ow", "oc")})
        at = rest.index(first)
        rest[at:at + 3] = [joined]
    # A small result inside of a large old tensor can block the next large tensor. Try which layers should move their result.
    shrinking = [d["n"] for d in rest if d["kind"] == PW and d["oc"] <= d["ic"] and d["ih"] * d["iw"] > 1]
    best = min(((place_tensors(roll, rest, outputs, apart)[1], len(apart), apart)
                for count in range(3) for apart in itertools.combinations(shrinking, count)))
    segments, tensors, size = place_tensors(roll, rest, outputs, best[2])
    arena = max(tensors, budget)
    # Between two windows, the arena also holds an extra pass, its three finished rows and the scratch of a row.
    rows, one_pass = roll_layout(roll)
    between = row_scratch(roll) + one_pass + 3 * ((roll[-1]["iw"] * roll[-1]["ic"] + 15) & ~15)
    while gap(segments, 0, arena)[0] < between or any(gap(segments, k, arena)[0] < minimum(d) for k, d in enumerate(rest, 1)):
        arena += 16
    place = {x["tensor"]: x["place"][0] for x in segments}
    for k, d in enumerate(rest, 1):
        room, d["tmp"] = gap(segments, k, arena)
        d["in"], d["out"] = place[d["src"][0]], place[d["dst"]]
        d["in2"] = place[d["src"][1]] if len(d["src"]) > 1 else -1
        if d["kind"] == PW:
            d["px"] = min(d["ih"] * d["iw"], (room - 32) // wide_row(d) - 1)
        if d["kind"] == CHAIN:
            chain_bytes(d["chain"])
    window = roll[-1]["dst"]
    free = gap(segments, 0, arena)[1]
    live = sorted(((v, f"{NAMES[rest[k - 1]['kind']]} {rest[k - 1]['n']}") for v, k in need), reverse=True)
    return roll, rest, dict(arena=arena, rows=rows, one_pass=one_pass, free=free, tensors=tensors, window=place[window], window_end=place[window] + size[window],
                            out=[place[t] for t in outputs], live=live[:5],
                            out_len=[next(d["oh"] * d["ow"] * d["oc"] for d in roll + rest if d["dst"] == t) for t in outputs])


def edges(roll):
    """How many rows before the last layer depend on the start and on the end of a window."""
    low, high = 2, roll[0]["ih"] - 2  # frames 0, 1 and the last one contain reflected audio
    for d in roll[:-1]:
        if d["kind"] in (STEM, DW):
            low, high = -(-(low + d["pad"]) // d["stride"]), (high + d["pad"] - d["k"] + 1) // d["stride"]
    return low, roll[-1]["ih"] - 1 - high


def pack(roll, rest, info, blob, model, sha256):
    front, end = edges(roll)
    last = roll[-1]
    hop_rows = last["ih"] // 2
    assert (front, end, last["k"], last["stride"], last["pad"], last["ih"]) == (3, 2, 5, 2, 2, 50), "the edges differ from those in rsed_net.c"
    rows = roll + [d for x in rest if x["kind"] == CHAIN for d in x["chain"]]
    for d in rows + rest:
        if d["kind"] in (STEM, DW) and any(d is x for x in rows):
            wide_filters(blob, d)
        elif "filters" in d:
            d["w"] = blob.put(d["filters"].astype(np.int8))
    ops = b""
    for d in rows + rest:
        if d["kind"] == ADD and d.get("swap"):
            table = np.frombuffer(bytes(blob.bytes[d["w"]:d["w"] + 2048]), np.int32).reshape(2, 256)
            d["w"] = blob.put(table[::-1])
        chain = next(i for i, x in enumerate(rows) if x is d["chain"][0]) if d["kind"] == CHAIN else 0
        places = [d["ring"], d["skip"], d["save"], -1] if any(d is x for x in rows) else [d["in"], d["in2"], d["out"], (d["tmp"] + 15) & ~15]
        mul = d.get("mul", (0, 0, 0))
        ops += struct.pack(OP_FORMAT, d["kind"], d.get("k", 1), d.get("stride", 1), d.get("pad", 0), d["ih"], d["iw"], d["ic"], d["oh"], d["ow"], d["oc"],
                           d.get("px", 0), d.get("zin", 0), d.get("zscale", 0), mul[2], d.get("skip_ring", False) | (d["factors"] is not None) << 1,
                           d.get("zout", 0), d.get("mul_zero", 0), *places, d.get("w", 0), d.get("par", 0), d.get("lut", -1), mul[0], mul[1], chain, 0, 0)
    zero = model.zero(model.inputs[0]) + 128
    constants = bytes(blob.bytes) + b"\0" * (-len(blob.bytes) % 16)
    tables = ops + struct.pack(f"<{2 * len(info['out'])}i", *info["out"], *info["out_len"])
    head = struct.calcsize(HEADER_FORMAT)
    start = (head + len(tables) + 15) & ~15
    body = tables + b"\0" * (start - head - len(tables)) + constants
    header = struct.pack(HEADER_FORMAT, MAGIC, VERSION, start + len(constants), start, len(roll), len(rows), len(rest), len(info["out"]),
                         info["arena"], info["rows"], info["one_pass"], info["window"], info["window_end"], hop_rows, zero, row_scratch(roll), info["free"], 0, 0, zlib.crc32(body),
                         model.scale(model.inputs[0]), 0.0, sha256)
    return header + body


def convert(raw, budget=0, wanted=8):
    model, blob = Model(raw), Blob()
    layers, outputs = read_layers(model, blob)
    roll, rest, info = plan(layers, outputs, budget, wanted)
    return pack(roll, rest, info, blob, model, hashlib.sha256(raw).digest()), dict(info, roll=roll, rest=rest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("model", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--arena", type=int, default=0, help="smallest arena in bytes; more room means fewer passes")
    parser.add_argument("--pixels", type=int, default=8, help="pixels that a 1x1 convolution widens at once, at least")
    options = parser.parse_args()
    data, info = convert(options.model.read_bytes(), options.arena, options.pixels)
    options.output.parent.mkdir(parents=True, exist_ok=True)
    options.output.write_bytes(data)
    print(f"{options.output}: {len(data):,} bytes, arena {info['arena']:,}, tensors {info['tensors']:,}, rows {info['rows']:,}, "
          f"largest steps {info['live']}")

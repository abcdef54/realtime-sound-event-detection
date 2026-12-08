// LiteRT 2.4.0 external delegate for the fixed-shape host feature extractor.
#include "convolution.h"
#include "tflite/builtin_ops.h"
#include "tflite/core/c/builtin_op_data.h"
#include "tflite/core/c/common.h"

#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <memory>
#include <unordered_map>

namespace {
using rsed::Convolution;
using Candidates = std::unordered_map<int, Convolution>;

bool fixed_shape(const TfLiteTensor& t, int rank) {
    if (!t.dims || t.dims->size != rank || t.allocation_type == kTfLiteDynamic) return false;
    int64_t count = 1;
    for (int i = 0; i < rank; ++i) {
        if (t.dims_signature && t.dims_signature->size && t.dims_signature->data[i] < 0) return false;
        int n = t.dims->data[i];
        if (n <= 0 || count * n > INT32_MAX) return false;
        count *= n;
    }
    return true;
}

// Select only layouts whose complete integer arithmetic is implemented here.
// LiteRT's reference resolver executes every other operator.
bool configure(TfLiteContext* ctx, const TfLiteNode& node, int code, Convolution& c) {
    c.depthwise = code == kTfLiteBuiltinDepthwiseConv2d;
    if (!c.depthwise && code != kTfLiteBuiltinConv2d) return false;
    if (node.inputs->size != 3 || node.outputs->size != 1 || node.inputs->data[2] < 0) return false;
    c.input = node.inputs->data[0];
    c.output = node.outputs->data[0];
    const auto& input = ctx->tensors[c.input];
    const auto& output = ctx->tensors[c.output];
    const auto& filter = ctx->tensors[node.inputs->data[1]];
    const auto& bias = ctx->tensors[node.inputs->data[2]];
    if (input.type != kTfLiteInt8 || output.type != kTfLiteInt8 || filter.type != kTfLiteInt8 ||
        bias.type != kTfLiteInt32 || filter.sparsity || bias.sparsity || filter.allocation_type != kTfLiteMmapRo ||
        bias.allocation_type != kTfLiteMmapRo || !fixed_shape(input, 4) || !fixed_shape(output, 4) ||
        !fixed_shape(filter, 4) || !fixed_shape(bias, 1)) return false;
    const int* in = input.dims->data;
    const int* out = output.dims->data;
    const int* w = filter.dims->data;
    c.height = in[1];
    c.width = in[2];
    c.in_channels = in[3];
    c.out_height = out[1];
    c.out_width = out[2];
    c.out_channels = out[3];
    c.kernel = w[1];
    if (in[0] != 1 || out[0] != 1 || out[3] % 8 || bias.dims->data[0] != out[3]) return false;

    TfLiteFusedActivation activation;
    if (c.depthwise) {
        const auto& p = *static_cast<const TfLiteDepthwiseConvParams*>(node.builtin_data);
        if (in[3] != out[3] || w[0] != 1 || w[3] != out[3] || w[1] != w[2] ||
            (w[1] != 3 && w[1] != 5) || p.dilation_height_factor != 1 || p.dilation_width_factor != 1 ||
            p.stride_height != p.stride_width || (p.stride_width != 1 && p.stride_width != 2)) return false;
        c.stride = p.stride_width;
        if (p.padding == kTfLitePaddingSame) {
            c.pad_top = std::max(0, (out[1] - 1) * c.stride + w[1] - in[1]) / 2;
            c.pad_left = std::max(0, (out[2] - 1) * c.stride + w[2] - in[2]) / 2;
        } else if (p.padding != kTfLitePaddingValid) {
            return false;
        }
        activation = p.activation;
    } else {
        const auto& p = *static_cast<const TfLiteConvParams*>(node.builtin_data);
        if (w[0] != out[3] || w[1] != 1 || w[2] != 1 || w[3] != in[3] || in[3] % 4 ||
            in[1] != out[1] || in[2] != out[2] || p.stride_height != 1 || p.stride_width != 1) return false;
        activation = p.activation;
    }
    if (activation != kTfLiteActNone && activation != kTfLiteActRelu && activation != kTfLiteActRelu6) return false;
    if (!(input.params.scale > 0 && output.params.scale > 0)) return false;
    c.input_zero = input.params.zero_point;
    c.output_zero = output.params.zero_point;
    c.lower = activation == kTfLiteActNone ? -128 : c.output_zero;
    c.upper = 127;
    if (activation == kTfLiteActRelu6)
        c.upper = static_cast<int>(std::min(127.f, c.output_zero + std::round(6.f / output.params.scale)));

    if (filter.quantization.type != kTfLiteAffineQuantization) return false;
    const auto& q = *static_cast<const TfLiteAffineQuantization*>(filter.quantization.params);
    if (!q.scale || !q.zero_point || (q.scale->size != 1 &&
        (q.scale->size != out[3] || q.quantized_dimension != (c.depthwise ? 3 : 0)))) return false;
    if (std::any_of(q.zero_point->data, q.zero_point->data + q.zero_point->size, [](int z){ return z != 0; }))
        return false;
    if (!filter.data.int8 || filter.bytes != size_t(w[0]) * w[1] * w[2] * w[3] ||
        !bias.data.i32 || bias.bytes != sizeof(int32_t) * out[3]) return false;
    c.bias.assign(bias.data.i32, bias.data.i32 + out[3]);
    c.weights.resize(filter.bytes);
    for (int i = 0; i < out[3]; ++i) {
        double scale = double(input.params.scale) * q.scale->data[q.scale->size == 1 ? 0 : i] / output.params.scale;
        if (!(scale > 0 && scale < 1)) return false;
        int shift;
        int64_t mul = std::llround(std::frexp(scale, &shift) * (1LL << 31));
        if (mul == (1LL << 31)) {
            mul /= 2;
            ++shift;
        }
        if (shift < -31 || shift > 0) return false;
        c.multiplier.push_back(static_cast<int32_t>(mul));
        c.right_shift.push_back(-shift);
        if (!c.depthwise) {
            // dpbusd multiplies unsigned input by signed weights. XOR shifts
            // each input by 128; fold the constant correction into the bias.
            int64_t corrected = c.bias[i];
            for (int k = 0; k < in[3]; ++k) {
                int8_t weight = filter.data.int8[i * in[3] + k];
                corrected -= (128 + c.input_zero) * int(weight);
                c.weights[(i / 8 * in[3] + k / 4 * 4) * 8 + (i % 8) * 4 + k % 4] = weight;
            }
            if (corrected < INT32_MIN || corrected > INT32_MAX) return false;
            c.bias[i] = static_cast<int32_t>(corrected);
        }
    }
    if (c.depthwise) std::copy_n(filter.data.int8, filter.bytes, c.weights.begin());
    return true;
}

struct Partition {
    std::vector<Convolution> ops;
    // LiteRT owns boundary tensors; intermediate results inside the replaced
    // partition need private storage for its lifetime.
    std::unordered_map<int, std::vector<int8_t>> scratch;

    int8_t* data(TfLiteContext* ctx, int id) {
        auto it = scratch.find(id);
        return it == scratch.end() ? ctx->tensors[id].data.int8 : it->second.data();
    }
};

void* init(TfLiteContext* ctx, const char* buffer, size_t) {
    const auto& params = *reinterpret_cast<const TfLiteDelegateParams*>(buffer);
    auto& candidates = *static_cast<Candidates*>(params.delegate->data_);
    auto part = std::make_unique<Partition>();
    const auto* external = params.output_tensors;
    for (int i = 0; i < params.nodes_to_replace->size; ++i) {
        auto& op = candidates.at(params.nodes_to_replace->data[i]);
        if (std::find(external->data, external->data + external->size, op.output) == external->data + external->size)
            part->scratch[op.output].resize(ctx->tensors[op.output].bytes);
        part->ops.push_back(std::move(op));
    }
    return part.release();
}

TfLiteStatus prepare(TfLiteContext* ctx, TfLiteDelegate* delegate) {
    TfLiteIntArray* plan;
    if (ctx->GetExecutionPlan(ctx, &plan) != kTfLiteOk) return kTfLiteError;
    auto& candidates = *static_cast<Candidates*>(delegate->data_);
    candidates.clear();
    auto bytes = sizeof(TfLiteIntArray) + sizeof(int) * plan->size;
    std::unique_ptr<TfLiteIntArray, decltype(&std::free)> selected(
        static_cast<TfLiteIntArray*>(std::malloc(bytes)), std::free);
    if (!selected) return kTfLiteError;
    selected->size = 0;
    for (int i = 0; i < plan->size; ++i) {
        int index = plan->data[i];
        TfLiteNode* node;
        TfLiteRegistration* reg;
        if (ctx->GetNodeAndRegistration(ctx, index, &node, &reg) != kTfLiteOk) return kTfLiteError;
        Convolution op{};
        if (configure(ctx, *node, reg->builtin_code, op)) {
            selected->data[selected->size++] = index;
            candidates.emplace(index, std::move(op));
        }
    }
    if (selected->size == 0) return kTfLiteOk;
    TfLiteRegistration reg{};
    reg.builtin_code = kTfLiteBuiltinDelegate;
    reg.custom_name = "rsed_int8_conv";
    reg.init = init;
    reg.free = [](TfLiteContext*, void* p){ delete static_cast<Partition*>(p); };
    reg.invoke = [](TfLiteContext* ctx, TfLiteNode* node) {
        auto& part = *static_cast<Partition*>(node->user_data);
        for (const auto& op : part.ops) op.invoke(part.data(ctx, op.input), part.data(ctx, op.output));
        return kTfLiteOk;
    };
    return ctx->ReplaceNodeSubsetsWithDelegateKernels(ctx, reg, selected.get(), delegate);
}
}

extern "C" TfLiteDelegate* tflite_plugin_create_delegate(char**, char**, size_t, void (*report)(const char*)) {
    if (!__builtin_cpu_supports("avx2") || !__builtin_cpu_supports("avxvnni")) {
        if (report) report("rsed_int8 requires AVX2 and AVX-VNNI");
        return nullptr;
    }
    auto* delegate = new TfLiteDelegate{};
    delegate->data_ = new Candidates;
    delegate->Prepare = prepare;
    return delegate;
}

extern "C" void tflite_plugin_destroy_delegate(TfLiteDelegate* delegate) {
    if (delegate) delete static_cast<Candidates*>(delegate->data_);
    delete delegate;
}

// Specialized ESP32-S3 convolutions for the EfficientAT feature models.
#include <stdbool.h>
#include <stdint.h>
#include <string.h>

#include "esp_nn_defs.h"
#ifdef RSED_S3_POINTWISE_SPLIT
#include "esp_nn_multicore.h"
#endif
#if defined(RSED_STEM_BENCH) || defined(RSED_POINTWISE_BENCH)
#include "conv_check.h"
static enum conv_layer check_layer;
static enum conv_mode check_mode;
static int8_t *reference_layer;
static int compared;

void rsed_conv_check_mode(enum conv_layer layer, enum conv_mode mode, int8_t *buffer)
{
    check_layer = layer;
    check_mode = mode;
    reference_layer = buffer;
    compared = 0;
}

int rsed_conv_comparisons(void) { return compared; }

static void compare_layer(const int8_t *output, size_t bytes)
{
    if (memcmp(output, reference_layer, bytes) != 0) compared = -1;
    else if (compared >= 0) ++compared;
}
#endif

extern void __real_esp_nn_conv_s8_esp32s3(const data_dims_t *, const int8_t *,
        const data_dims_t *, const int8_t *, const int32_t *, const data_dims_t *,
        int8_t *, const conv_params_t *, const quant_data_t *);
#ifdef RSED_S3_STEM
extern int __real_esp_nn_get_conv_scratch_size_esp32s3(const data_dims_t *, const data_dims_t *,
        const data_dims_t *, const conv_params_t *);

enum { width = 100, height = 64, channels = 8, taps = 16 };
#ifdef RSED_STEM_BENCH
_Static_assert(width * height * channels == RSED_STEM_OUTPUT_BYTES, "stem comparison buffer");
#endif
static const data_dims_t row_input = {width, 1, taps, 1};
static const data_dims_t row_filter = {1, 1, taps, 0};
static const data_dims_t row_output = {width, 1, channels, 1};

static bool is_stem(const data_dims_t *in, const data_dims_t *filter,
                    const data_dims_t *out, const conv_params_t *p)
{
    return in->channels == 1 && filter->channels == 1 && out->channels == channels &&
           filter->width == 3 && filter->height == 3 && in->width == 2 * width + 2 &&
           in->height == 2 * height + 2 && out->width == width && out->height == height &&
           p->stride.width == 2 && p->stride.height == 2 && !p->padding.width && !p->padding.height &&
           p->dilation.width <= 1 && p->dilation.height <= 1;
}

int __wrap_esp_nn_get_conv_scratch_size_esp32s3(const data_dims_t *in, const data_dims_t *filter,
        const data_dims_t *out, const conv_params_t *params)
{
    int size = __real_esp_nn_get_conv_scratch_size_esp32s3(in, filter, out, params);
    if (is_stem(in, filter, out, params)) {
        conv_params_t pointwise = *params;
        pointwise.stride = (data_2d_t){1, 1};
        int row_size = __real_esp_nn_get_conv_scratch_size_esp32s3(&row_input, &row_filter, &row_output, &pointwise);
        if (row_size > size) size = row_size;
    }
    return size;
}

// Keep the staging buffer off the call stack of every other convolution.
static __attribute__((noinline)) void packed_stem(int input_width, const int8_t *input,
        const int8_t *weights, const int32_t *bias, int8_t *output,
        const conv_params_t *params, const quant_data_t *quant)
{
    // Four adjacent bytes per filter row allow word-sized copies. The fourth
    // input byte exists even at the right edge and has a zero weight.
    _Alignas(16) int8_t packed_weights[channels][taps] = {0};
    for (int c = 0; c < channels; ++c)
        for (int r = 0; r < 3; ++r)
            memcpy(&packed_weights[c][4 * r], weights + 9 * c + 3 * r, 3);

    _Alignas(16) int8_t patches[width][taps] = {0};
    conv_params_t pointwise = *params;
    pointwise.stride = (data_2d_t){1, 1};
    for (int y = 0; y < height; ++y) {
        for (int r = 0; r < 3; ++r) {
            const int8_t *row = input + (2 * y + r) * input_width;
            for (int x = 0; x < width; ++x)
                memcpy(&patches[x][4 * r], row + 2 * x, 4);
        }
        __real_esp_nn_conv_s8_esp32s3(&row_input, &patches[0][0], &row_filter, &packed_weights[0][0],
                bias, &row_output, output + y * width * channels, &pointwise, quant);
    }
}

#endif

#ifdef RSED_S3_POINTWISE_SPLIT
enum { pointwise_width = 100, pointwise_height = 64, pointwise_inputs = 8,
       half_positions = pointwise_width * pointwise_height / 2 };
#ifdef RSED_POINTWISE_BENCH
_Static_assert(2 * half_positions * 32 == RSED_POINTWISE_OUTPUT_BYTES, "pointwise comparison buffer");
#endif
extern void esp_nn_conv_s8_mult8_1x1_esp32s3(const int8_t *input, uint16_t input_wd, uint16_t input_ht,
        uint16_t in_channels, int32_t input_offset, const int8_t *weights, const int32_t *bias,
        int8_t *output, uint16_t output_wd, uint16_t output_ht, uint16_t out_channels, int32_t output_offset,
        const int32_t *out_shift, const int32_t *out_mult, int32_t activation_min, int32_t activation_max,
        void *scratch);

struct pointwise_job {
    const int8_t *input;
    const int8_t *weights;
    const int32_t *bias;
    int8_t *output;
    uint16_t out_channels;
    const conv_params_t *params;
    const quant_data_t *quant;
};

static void pointwise_half(void *arg)
{
    const struct pointwise_job *job = arg;
    const conv_params_t *p = job->params;
    // The ESP-NN SIMD implementation transposes eight positions into int16
    // workspace. Each core owns its own aligned buffer and output half.
    _Alignas(16) uint8_t scratch[16 * pointwise_inputs + 64];
    esp_nn_conv_s8_mult8_1x1_esp32s3(job->input, half_positions, 1, pointwise_inputs, p->in_offset,
            job->weights, job->bias, job->output, half_positions, 1, job->out_channels, p->out_offset,
            job->quant->shift, job->quant->mult, p->activation.min, p->activation.max, scratch);
}

static bool use_split(const data_dims_t *in, const data_dims_t *filter,
                      const data_dims_t *out, const conv_params_t *p)
{
    return in->width == pointwise_width && in->height == pointwise_height && in->channels == pointwise_inputs &&
           filter->width == 1 && filter->height == 1 && filter->channels == pointwise_inputs &&
           out->width == in->width && out->height == in->height && (out->channels == 24 || out->channels == 32) &&
           p->stride.width == 1 && p->stride.height == 1 && !p->padding.width && !p->padding.height &&
           p->in_offset >= -127 && p->dilation.width <= 1 && p->dilation.height <= 1;
}

static bool split_pointwise(const int8_t *input, const int8_t *weights, const int32_t *bias,
                            int8_t *output, uint16_t out_channels, const conv_params_t *params,
                            const quant_data_t *quant)
{
    if (!esp_nn_dual_core_begin()) return false;
    struct pointwise_job worker = {input + half_positions * pointwise_inputs, weights, bias,
                                   output + half_positions * out_channels, out_channels, params, quant};
    bool ran = esp_nn_dual_core_run(pointwise_half, &worker);
    if (ran) {
        struct pointwise_job caller = {input, weights, bias, output, out_channels, params, quant};
        pointwise_half(&caller);
        esp_nn_dual_core_wait();
    }
    esp_nn_dual_core_end();
    return ran;
}
#endif

void __wrap_esp_nn_conv_s8_esp32s3(const data_dims_t *in, const int8_t *input,
        const data_dims_t *filter, const int8_t *weights, const int32_t *bias,
        const data_dims_t *out, int8_t *output, const conv_params_t *params,
        const quant_data_t *quant)
{
#ifdef RSED_S3_POINTWISE_SPLIT
    if (esp_nn_dual_core_active() && use_split(in, filter, out, params) &&
        (((uintptr_t)input | (uintptr_t)output) & 7) == 0
#ifdef RSED_POINTWISE_BENCH
        && !(check_layer == RSED_CONV_POINTWISE && check_mode == RSED_CONV_ORIGINAL)
#endif
        && split_pointwise(input, weights, bias, output, out->channels, params, quant)) {
#ifdef RSED_POINTWISE_BENCH
        if (check_layer == RSED_CONV_POINTWISE && check_mode == RSED_CONV_COMPARE) {
            __real_esp_nn_conv_s8_esp32s3(in, input, filter, weights, bias, out, reference_layer, params, quant);
            compare_layer(output, 2 * half_positions * out->channels);
        }
#endif
        return;
    }
#endif
#ifdef RSED_S3_STEM
    if (is_stem(in, filter, out, params)
#ifdef RSED_STEM_BENCH
        && !(check_layer == RSED_CONV_STEM && check_mode == RSED_CONV_ORIGINAL)
#endif
        ) {
        packed_stem(in->width, input, weights, bias, output, params, quant);
#ifdef RSED_STEM_BENCH
        if (check_layer == RSED_CONV_STEM && check_mode == RSED_CONV_COMPARE) {
            __real_esp_nn_conv_s8_esp32s3(in, input, filter, weights, bias, out, reference_layer, params, quant);
            compare_layer(output, RSED_STEM_OUTPUT_BYTES);
        }
#endif
        return;
    }
#endif
    __real_esp_nn_conv_s8_esp32s3(in, input, filter, weights, bias, out, output, params, quant);
}

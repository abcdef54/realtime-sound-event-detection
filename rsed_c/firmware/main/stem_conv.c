// ESP32-S3: batch the single-channel, stride-2 input convolution as a 1x1
// convolution. The exported graph already includes a separate padding op.
#include <stdbool.h>
#include <stdint.h>
#include <string.h>

#include "esp_nn_defs.h"

extern void __real_esp_nn_conv_s8_esp32s3(const data_dims_t *, const int8_t *,
        const data_dims_t *, const int8_t *, const int32_t *, const data_dims_t *,
        int8_t *, const conv_params_t *, const quant_data_t *);
extern int __real_esp_nn_get_conv_scratch_size_esp32s3(const data_dims_t *, const data_dims_t *,
        const data_dims_t *, const conv_params_t *);

enum { width = 100, height = 64, channels = 8, taps = 16 };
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

#ifdef RSED_STEM_BENCH
#include "stem_check.h"
_Static_assert(width * height * channels == RSED_STEM_OUTPUT_BYTES, "stem comparison buffer");
static enum stem_mode mode;
static int8_t *reference_layer;
static int compared;
void rsed_stem_check_mode(enum stem_mode next, int8_t *buffer)
{
    mode = next;
    reference_layer = buffer;
    compared = 0;
}
int rsed_stem_comparisons(void) { return compared; }
#endif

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

void __wrap_esp_nn_conv_s8_esp32s3(const data_dims_t *in, const int8_t *input,
        const data_dims_t *filter, const int8_t *weights, const int32_t *bias,
        const data_dims_t *out, int8_t *output, const conv_params_t *params,
        const quant_data_t *quant)
{
    bool eligible = is_stem(in, filter, out, params);
#ifdef RSED_STEM_BENCH
    eligible = eligible && mode != STEM_ORIGINAL;
#endif
    if (!eligible) {
        __real_esp_nn_conv_s8_esp32s3(in, input, filter, weights, bias, out, output, params, quant);
        return;
    }
    packed_stem(in->width, input, weights, bias, output, params, quant);
#ifdef RSED_STEM_BENCH
    if (mode == STEM_COMPARE) {
        __real_esp_nn_conv_s8_esp32s3(in, input, filter, weights, bias, out, reference_layer, params, quant);
        if (memcmp(output, reference_layer, RSED_STEM_OUTPUT_BYTES) != 0) compared = -1;
        else if (compared >= 0) ++compared;
    }
#endif
}

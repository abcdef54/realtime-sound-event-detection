#include "convolution.h"

#include <cstring>
#include <immintrin.h>

namespace rsed {
namespace {
__m256i load(const void* p) {
    return _mm256_loadu_si256(static_cast<const __m256i*>(p));
}

__m256i widen8(const int8_t* p) {
    return _mm256_cvtepi8_epi32(_mm_loadl_epi64(reinterpret_cast<const __m128i*>(p)));
}

// gemmlowp's rounded high multiply followed by its signed rounding divide by
// a power of two. The low 32 bits after shifting each 64-bit product suffice.
__m256i requantize(__m256i x, __m256i multiplier, __m256i shift) {
    const auto half = _mm256_set1_epi64x(1LL << 30);
    const auto even = _mm256_mul_epi32(x, multiplier);
    const auto odd = _mm256_mul_epi32(_mm256_srli_epi64(x, 32), _mm256_srli_epi64(multiplier, 32));
    auto high = _mm256_blend_epi32(
        _mm256_srli_epi64(_mm256_add_epi64(even, half), 31),
        _mm256_slli_epi64(_mm256_srli_epi64(_mm256_add_epi64(odd, half), 31), 32), 0xaa);
    auto one = _mm256_set1_epi32(1);
    auto mask = _mm256_sub_epi32(_mm256_sllv_epi32(one, shift), one);
    auto threshold = _mm256_sub_epi32(_mm256_srli_epi32(mask, 1), _mm256_srai_epi32(high, 31));
    auto round_up = _mm256_cmpgt_epi32(_mm256_and_si256(high, mask), threshold);
    return _mm256_sub_epi32(_mm256_srav_epi32(high, shift), round_up);
}

void store8(int8_t* dst, __m256i x) {
    auto words = _mm_packs_epi32(_mm256_castsi256_si128(x), _mm256_extracti128_si256(x, 1));
    _mm_storel_epi64(reinterpret_cast<__m128i*>(dst), _mm_packs_epi16(words, words));
}
}

void Convolution::invoke(const int8_t* src, int8_t* dst) const {
    const auto input_offset = _mm256_set1_epi32(input_zero);
    const auto output_offset = _mm256_set1_epi32(output_zero);
    const auto minimum = _mm256_set1_epi32(lower - output_zero);
    const auto maximum = _mm256_set1_epi32(upper - output_zero);
    for (int c = 0; c < out_channels; c += 8) {
        const auto initial = load(&bias[c]);
        const auto scale = load(&multiplier[c]);
        const auto shift = load(&right_shift[c]);
        for (int y = 0; y < out_height; ++y) {
            for (int x = 0; x < out_width; ++x) {
                auto sum = initial;
                if (depthwise) {
                    for (int ky = 0; ky < kernel; ++ky) {
                        int iy = y * stride + ky - pad_top;
                        if (iy < 0 || iy >= height) continue;
                        for (int kx = 0; kx < kernel; ++kx) {
                            int ix = x * stride + kx - pad_left;
                            if (ix < 0 || ix >= width) continue;
                            auto a = widen8(src + (iy * width + ix) * in_channels + c);
                            auto w = widen8(&weights[(ky * kernel + kx) * out_channels + c]);
                            auto product = _mm256_mullo_epi32(_mm256_sub_epi32(a, input_offset), w);
                            sum = _mm256_add_epi32(sum, product);
                        }
                    }
                } else {
                    const auto* pixel = src + (y * width + x) * in_channels;
                    const auto* packed = &weights[c * in_channels];
                    for (int k = 0; k < in_channels; k += 4) {
                        uint32_t group;
                        std::memcpy(&group, pixel + k, sizeof(group));
                        auto a = _mm256_set1_epi32(static_cast<int32_t>(group ^ 0x80808080u));
                        sum = _mm256_dpbusd_avx_epi32(sum, a, load(packed + 8 * k));
                    }
                }
                auto scaled = requantize(sum, scale, shift);
                scaled = _mm256_max_epi32(minimum, _mm256_min_epi32(maximum, scaled));
                store8(dst + (y * out_width + x) * out_channels + c, _mm256_add_epi32(scaled, output_offset));
            }
        }
    }
}
}

#pragma once

#include <cstdint>
#include <vector>

namespace rsed {
struct Convolution {
    int input, output;
    int height, width, out_height, out_width, in_channels, out_channels;
    int kernel, stride, pad_top, pad_left;
    bool depthwise;
    int input_zero, output_zero, lower, upper;
    std::vector<int32_t> bias, multiplier, right_shift;
    std::vector<int8_t> weights;

    void invoke(const int8_t* src, int8_t* dst) const;
};
}

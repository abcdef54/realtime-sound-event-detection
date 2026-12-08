#pragma once

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif
enum { RSED_STEM_OUTPUT_BYTES = 100 * 64 * 8, RSED_POINTWISE_OUTPUT_BYTES = 100 * 64 * 32 };
enum conv_layer { RSED_CONV_STEM, RSED_CONV_POINTWISE };
enum conv_mode { RSED_CONV_FAST, RSED_CONV_ORIGINAL, RSED_CONV_COMPARE };
void rsed_conv_check_mode(enum conv_layer layer, enum conv_mode mode, int8_t *buffer);
int rsed_conv_comparisons(void);
#ifdef __cplusplus
}
#endif

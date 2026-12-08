#pragma once

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif
enum { RSED_STEM_OUTPUT_BYTES = 100 * 64 * 8 };
enum stem_mode { STEM_FAST, STEM_ORIGINAL, STEM_COMPARE };
void rsed_stem_check_mode(enum stem_mode next, int8_t *buffer);
int rsed_stem_comparisons(void);
#ifdef __cplusplus
}
#endif

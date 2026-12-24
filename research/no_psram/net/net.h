// Runs the feature network of a detector from a small arena in internal RAM.
#pragma once
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
extern const int net_arena_bytes;
// spectrum: 128 rows of 200 INT8 values, unchanged. arena: net_arena_bytes, aligned to 16 bytes.
void net_run(const int8_t* spectrum, int8_t* arena);
int net_outputs(void);
const int8_t* net_output(const int8_t* arena, int k, int* len);
#ifdef __cplusplus
}
#endif

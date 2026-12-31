// Where the large buffers live. A board with PSRAM has room for all of them. Without PSRAM they are smaller.
#pragma once
#include "esp_heap_caps.h"
#include "sdkconfig.h"

#ifdef CONFIG_SPIRAM
static constexpr bool kLowMemory = false;
static constexpr uint32_t kBigMemory = MALLOC_CAP_SPIRAM;
#else
static constexpr bool kLowMemory = true;
static constexpr uint32_t kBigMemory = MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT;
#endif

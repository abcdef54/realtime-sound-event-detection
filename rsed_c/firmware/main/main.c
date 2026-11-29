// Step 0 board check: print what the ESP32-S3 reports about itself, so we
// know the toolchain, flashing, serial console, flash and PSRAM all work.

#include <inttypes.h>
#include <stdio.h>

#include "esp_chip_info.h"
#include "esp_cpu.h"
#include "esp_flash.h"
#include "esp_heap_caps.h"
#include "esp_idf_version.h"
#include "esp_psram.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

static uint32_t measure_cpu_mhz(void)
{
    uint32_t c0 = esp_cpu_get_cycle_count();
    int64_t t0 = esp_timer_get_time();
    while (esp_timer_get_time() - t0 < 100000) {
    }
    uint32_t c1 = esp_cpu_get_cycle_count();
    int64_t t1 = esp_timer_get_time();
    return (uint32_t)((c1 - c0) / (uint32_t)(t1 - t0));
}

void app_main(void)
{
    esp_chip_info_t chip;
    esp_chip_info(&chip);

    uint32_t flash_bytes = 0;
    esp_flash_get_size(NULL, &flash_bytes);

    printf("\n=== rsed board check ===\n");
    printf("ESP-IDF        : %s\n", esp_get_idf_version());
    printf("chip           : ESP32-S3 rev v%d.%d, %d cores\n",
           chip.revision / 100, chip.revision % 100, chip.cores);
    printf("cpu clock      : %" PRIu32 " MHz (measured)\n", measure_cpu_mhz());
    printf("flash          : %" PRIu32 " MB\n", flash_bytes / (1024 * 1024));
    printf("psram          : %u MB\n", (unsigned)(esp_psram_get_size() / (1024 * 1024)));
    printf("internal heap  : %u KB free of %u KB, largest block %u KB\n",
           (unsigned)(heap_caps_get_free_size(MALLOC_CAP_INTERNAL) / 1024),
           (unsigned)(heap_caps_get_total_size(MALLOC_CAP_INTERNAL) / 1024),
           (unsigned)(heap_caps_get_largest_free_block(MALLOC_CAP_INTERNAL) / 1024));
    printf("psram heap     : %u KB free, largest block %u KB\n",
           (unsigned)(heap_caps_get_free_size(MALLOC_CAP_SPIRAM) / 1024),
           (unsigned)(heap_caps_get_largest_free_block(MALLOC_CAP_SPIRAM) / 1024));
    printf("=== end board check ===\n");

    for (int n = 1;; n++) {
        vTaskDelay(pdMS_TO_TICKS(2000));
        printf("alive %d\n", n);
    }
}

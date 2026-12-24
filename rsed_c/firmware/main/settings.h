// The settings that the board keeps without power, in the partition `nvs`.
// The partition stays untouched until the user saves a setting, so that a new board still equals its backup.
#pragma once
#include "esp_partition.h"
#include "nvs.h"
#include "nvs_flash.h"

static bool settings_blank(const esp_partition_t* part)
{
    static uint32_t words[256];
    for (size_t at = 0; at < part->size; at += sizeof words) {
        if (esp_partition_read(part, at, words, sizeof words) != ESP_OK) return true;
        for (uint32_t word : words) {
            if (word != UINT32_MAX) return false;
        }
    }
    return true;
}

static const esp_partition_t* settings(void)
{
    return esp_partition_find_first(ESP_PARTITION_TYPE_DATA, ESP_PARTITION_SUBTYPE_DATA_NVS, NVS_DEFAULT_PART_NAME);
}

static bool settings_read(const char* key, void* value, size_t size)
{
    const esp_partition_t* part = settings();
    nvs_handle_t nvs;
    if (!part || settings_blank(part) || nvs_flash_init() != ESP_OK || nvs_open("rsed", NVS_READONLY, &nvs) != ESP_OK) {
        return false;
    }
    size_t len = size;
    const bool ok = nvs_get_blob(nvs, key, value, &len) == ESP_OK && len == size;
    nvs_close(nvs);
    return ok;
}

// The old value is removed from the flash, because it can be a password.
static bool settings_write(const char* key, const void* value, size_t size)
{
    if (!settings()) return false;
    esp_err_t err = nvs_flash_init();
    if (err == ESP_ERR_NVS_NO_FREE_PAGES || err == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        err = nvs_flash_erase() == ESP_OK ? nvs_flash_init() : ESP_FAIL;
    }
    nvs_handle_t nvs;
    if (err != ESP_OK || nvs_open("rsed", NVS_READWRITE_PURGE, &nvs) != ESP_OK) return false;
    const bool ok = nvs_set_blob(nvs, key, value, size) == ESP_OK && nvs_commit(nvs) == ESP_OK;
    nvs_close(nvs);
    return ok;
}

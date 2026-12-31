// Wi-Fi of the detect app: join the saved network, come back after a loss, and read the time from the internet.
// All network work runs on core 1. The analysis on core 0 never waits for it.
#pragma once
#include <atomic>
#include <string.h>
#include <time.h>

#include "esp_event.h"
#include "esp_netif.h"
#include "esp_netif_sntp.h"
#include "esp_timer.h"
#include "esp_wifi.h"
#include "settings.h"

// Sent over USB and stored in NVS as it is. The board never sends the password back.
struct WifiConfig {
    char name[33];       // ends with 0. Empty: no network
    char password[64];   // ends with 0. Empty: a network without a password
    uint8_t reserved[3];
};
static_assert(sizeof(WifiConfig) == 100, "The PC sends 100 bytes");

enum : uint8_t { kWifiOff, kWifiJoining, kWifiJoined, kWifiWaiting, kWifiFailed };

// The reply to the PC
struct WifiStatus {
    uint8_t state;
    uint8_t reason;      // why the last connection ended, a wifi_err_reason_t. 0: it did not end
    int8_t rssi;         // dBm, 0 without a connection
    uint8_t open;        // 1: the network has no password
    uint8_t ip[4];
    uint32_t losses;     // connections that ended since power-on
    uint32_t time;       // seconds since 1970 (UTC), 0 until the first answer of the time server
    char name[36];
};
static_assert(sizeof(WifiStatus) == 52, "The PC reads 52 bytes");

static constexpr uint32_t kMaxRetryS = 300;
static constexpr time_t kClockSet = 1700000000;  // The clock starts in 1970. A later date than this one is real.

static WifiConfig g_wifi;                        // changed only by app_main before the USB task starts, then by that task
static std::atomic<uint8_t> g_wifi_state, g_wifi_reason;
static std::atomic<uint32_t> g_wifi_ip, g_wifi_losses;
static esp_timer_handle_t g_wifi_retry;

static bool wifi_config_ok(const WifiConfig& c)
{
    const size_t name = strnlen(c.name, sizeof c.name), password = strnlen(c.password, sizeof c.password);
    return name < sizeof c.name && password < sizeof c.password && (password == 0 || password >= 8) && (name || !password);
}

static void wifi_join(void*)
{
    g_wifi_state = kWifiJoining;
    esp_wifi_connect();
}

// Runs in the event task of ESP-IDF, one event at a time.
static void on_wifi_event(void*, esp_event_base_t base, int32_t id, void* data)
{
    static uint32_t retry_s;
    if (base == IP_EVENT) {
        g_wifi_ip = ((const ip_event_got_ip_t*)data)->ip_info.ip.addr;
        g_wifi_reason = 0;
        g_wifi_state = kWifiJoined;
        retry_s = 1;
        esp_netif_sntp_start();
    } else if (id == WIFI_EVENT_STA_START) {
        esp_timer_stop(g_wifi_retry);
        g_wifi_reason = 0;
        retry_s = 1;
        wifi_join(nullptr);
    } else if (id == WIFI_EVENT_STA_DISCONNECTED) {
        if (g_wifi_state == kWifiJoined) g_wifi_losses++;
        g_wifi_reason = ((const wifi_event_sta_disconnected_t*)data)->reason;
        g_wifi_state = kWifiWaiting;
        esp_timer_start_once(g_wifi_retry, retry_s * 1000000ULL);
        retry_s = retry_s * 2 > kMaxRetryS ? kMaxRetryS : retry_s * 2;
    } else if (id == WIFI_EVENT_STA_STOP) {
        esp_timer_stop(g_wifi_retry);
        g_wifi_state = kWifiOff;
    }
}

// Load the driver. This takes memory, so a board without a saved network never calls it.
static bool wifi_open(void)
{
    static const bool ok = [] {
        if (esp_netif_init() != ESP_OK || esp_event_loop_create_default() != ESP_OK) return false;
        if (!esp_netif_create_default_wifi_sta()) return false;
        const wifi_init_config_t init = WIFI_INIT_CONFIG_DEFAULT();
        const esp_timer_create_args_t retry = {.callback = wifi_join, .arg = nullptr, .dispatch_method = ESP_TIMER_TASK,
                                               .name = "wifi", .skip_unhandled_events = true};
        esp_sntp_config_t sntp = ESP_NETIF_SNTP_DEFAULT_CONFIG("pool.ntp.org");
        sntp.wait_for_sync = false;
        sntp.start = false;
        return esp_wifi_init(&init) == ESP_OK && esp_wifi_set_mode(WIFI_MODE_STA) == ESP_OK &&
               esp_timer_create(&retry, &g_wifi_retry) == ESP_OK && esp_netif_sntp_init(&sntp) == ESP_OK &&
               esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, on_wifi_event, nullptr) == ESP_OK &&
               esp_event_handler_register(IP_EVENT, IP_EVENT_STA_GOT_IP, on_wifi_event, nullptr) == ESP_OK;
    }();
    return ok;
}

// Use a network from now on, or none. The connection itself follows in the background.
static bool wifi_use(const WifiConfig& config)
{
    const bool was_on = g_wifi.name[0] != 0;
    g_wifi = config;
    if (was_on && g_wifi_state != kWifiFailed) {
        g_wifi_state = kWifiWaiting;  // The user ends this connection, so it does not count as a loss.
        esp_wifi_stop();
        // Its last event ends the old state. Without this wait, the PC could read that state for the new network.
        for (int i = 0; i < 100 && g_wifi_state != kWifiOff; i++) vTaskDelay(1);
    }
    g_wifi_state = kWifiOff;
    g_wifi_reason = 0;
    if (!config.name[0]) return true;
    wifi_config_t wifi = {};
    memcpy(wifi.sta.ssid, config.name, strlen(config.name));
    memcpy(wifi.sta.password, config.password, strlen(config.password));
    wifi.sta.scan_method = WIFI_ALL_CHANNEL_SCAN;  // The strongest access point, not the first one
    wifi.sta.threshold.authmode = config.password[0] ? WIFI_AUTH_WPA2_PSK : WIFI_AUTH_OPEN;
    wifi.sta.sae_pwe_h2e = WPA3_SAE_PWE_BOTH;
    g_wifi_state = kWifiJoining;
    const bool ok = wifi_open() && esp_wifi_set_config(WIFI_IF_STA, &wifi) == ESP_OK && esp_wifi_start() == ESP_OK;
    if (!ok) g_wifi_state = kWifiFailed;
    return ok;
}

static void wifi_start_saved(void)
{
    WifiConfig saved;
    if (settings_read("wifi", &saved, sizeof saved) && wifi_config_ok(saved)) wifi_use(saved);
}

static WifiStatus wifi_status(void)
{
    WifiStatus s = {};
    s.state = g_wifi_state;
    s.reason = g_wifi_reason;
    s.open = g_wifi.name[0] && !g_wifi.password[0];
    s.losses = g_wifi_losses;
    if (s.state == kWifiJoined) {
        int rssi = 0;
        if (esp_wifi_sta_get_rssi(&rssi) == ESP_OK) s.rssi = (int8_t)rssi;
        const uint32_t ip = g_wifi_ip;
        memcpy(s.ip, &ip, sizeof s.ip);
    }
    const time_t now = time(nullptr);
    s.time = now > kClockSet ? (uint32_t)now : 0;
    strcpy(s.name, g_wifi.name);
    return s;
}

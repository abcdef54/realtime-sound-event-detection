// The MQTT server for the alerts of the detect app: its settings, and what the PC can read about it.
#pragma once
#include <string.h>

#include "alerts.h"
#include "settings.h"

// Sent over USB and stored in NVS as it is. The board never sends the password back.
struct MqttConfig {
    char host[128];      // ends with 0. Empty: no server
    char user[64];       // ends with 0. Empty: a server without a login
    char password[128];  // ends with 0
    uint16_t port;
    uint16_t ca_bytes;   // 0: the server has a certificate from a public authority
    uint8_t ca[2048];    // the certificate of a private authority (DER)
};
static_assert(sizeof(MqttConfig) == 2372, "The PC sends 2372 bytes");

enum : uint8_t { kMqttOff, kMqttWaiting, kMqttConnecting, kMqttConnected, kMqttRetrying, kMqttFailed };

// The reply to the PC
struct MqttStatus {
    uint8_t state;
    uint8_t problem;     // why the last connection failed or ended. 0: it did not
    uint8_t own_ca;      // 1: a private authority
    uint8_t reserved;
    uint32_t port;
    uint32_t device;     // names the board in the topics, 0 before the first server. It is random and not the MAC
    uint32_t unsent;     // alerts in flash that the server does not have
    uint32_t lost;       // unsent alerts that new ones replaced since power-on
    char host[128];
    char user[64];
};
static_assert(sizeof(MqttStatus) == 212, "The PC reads 212 bytes");

static MqttConfig* g_mqtt;   // PSRAM. Changed only by app_main before the USB task starts, then by that task
static uint32_t g_device;
static uint8_t g_mqtt_state;

static bool mqtt_config_ok(const MqttConfig& c)
{
    const size_t host = strnlen(c.host, sizeof c.host), user = strnlen(c.user, sizeof c.user);
    const size_t password = strnlen(c.password, sizeof c.password);
    if (host == sizeof c.host || user == sizeof c.user || password == sizeof c.password || c.ca_bytes > sizeof c.ca) return false;
    return host ? c.port && (user || !password) : !user && !password && !c.ca_bytes;
}

static void mqtt_use(const MqttConfig& config)
{
    *g_mqtt = config;
    g_mqtt_state = config.host[0] ? kMqttWaiting : kMqttOff;
}

static void mqtt_start_saved(void)
{
    g_mqtt = (MqttConfig*)heap_caps_calloc(2, sizeof(MqttConfig), MALLOC_CAP_SPIRAM);
    if (!g_mqtt) return;
    MqttConfig& saved = g_mqtt[1];
    settings_read("device", &g_device, sizeof g_device);
    if (settings_read("mqtt", &saved, sizeof saved) && mqtt_config_ok(saved)) mqtt_use(saved);
}

// Save a server and use it from now on, or none.
static bool mqtt_save(const MqttConfig& config)
{
    if (!g_mqtt) return false;
    if (config.host[0]) {
        if (!g_device) {
            uint32_t device;
            do device = esp_random(); while (!device);
            if (!settings_write("device", &device, sizeof device)) return false;
            g_device = device;
        }
        // The first server gets the alerts from now on. Another password or address must not skip unsent alerts.
        // Before the settings, so that a power cut in between does no harm.
        if (!g_mqtt->host[0]) {
            LogLock lock;
            log_start_now(kReaderServer);
        }
    }
    if (!settings_write("mqtt", &config, sizeof config)) return false;
    mqtt_use(config);
    return true;
}

static MqttStatus mqtt_status(void)
{
    MqttStatus s = {};
    s.device = g_device;
    if (!g_mqtt || !g_mqtt->host[0]) return s;
    s.state = g_mqtt_state;
    s.own_ca = g_mqtt->ca_bytes != 0;
    s.port = g_mqtt->port;
    s.unsent = g_log.end - g_log.unread[kReaderServer].first;
    s.lost = g_log.unread[kReaderServer].lost;
    memcpy(s.host, g_mqtt->host, sizeof s.host);
    memcpy(s.user, g_mqtt->user, sizeof s.user);
    return s;
}

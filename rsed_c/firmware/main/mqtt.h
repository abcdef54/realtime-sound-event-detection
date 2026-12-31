// Send the alerts in flash to an MQTT server over TLS, and tell the server that the board is alive.
//
// An alert counts as sent only when the server confirms it. Until then it stays in flash, so a loss of the network, the
// server or the power only delays it. The server can get an alert twice, with the same `id`.
// All of this runs on core 1. The analysis on core 0 never waits for it.
#pragma once
#include <atomic>
#include <string.h>

#include "alerts.h"
#include "esp_crt_bundle.h"
#include "esp_tls_errors.h"
#include "mqtt_client.h"
#include "mqtt_message.h"
#include "settings.h"
#include "wifi.h"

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
enum : uint8_t { kNoProblem, kBadAddress, kBadCertificate, kBadLogin, kLost };
enum : uint8_t { kNoTest, kTestWaiting, kTestConfirmed, kTestFailed };

// The reply to the PC
struct MqttStatus {
    uint8_t state;
    uint8_t problem;     // why the last connection failed or ended. 0: it did not
    uint8_t own_ca;      // 1: a private authority
    uint8_t test;        // the last test message since power-on
    uint32_t port;
    uint32_t device;     // names the board in the topics, 0 before the first server. It is random and not the MAC
    uint32_t unsent;     // alerts in flash that the server does not have
    uint32_t lost;       // unsent alerts that new ones replaced since power-on
    char host[128];
    char user[64];
};
static_assert(sizeof(MqttStatus) == 212, "The PC reads 212 bytes");

static constexpr uint32_t kMaxServerRetryS = 60;
static constexpr uint32_t kAliveS = 60;       // between two status messages
static constexpr int kKeepAliveS = 30;        // The server notices a dead board after 1.5 times this.
static constexpr int kConfirmMs = 20000;      // the longest wait for the confirmation of the server
static constexpr uint32_t kSendTogether = kLowMemory ? 4 : 16;  // The client keeps each one until the server confirms it.

static SemaphoreHandle_t g_mqtt_lock = xSemaphoreCreateMutex();
static MqttConfig* g_mqtt;                    // Written by the USB task, copied by the MQTT task, both with the lock
static bool g_mqtt_new;                       // with the lock: the MQTT task has not seen these settings
static uint32_t g_device;
static std::atomic<uint8_t> g_mqtt_state, g_mqtt_problem, g_mqtt_test;

struct MqttLock {
    MqttLock() { xSemaphoreTake(g_mqtt_lock, portMAX_DELAY); }
    ~MqttLock() { xSemaphoreGive(g_mqtt_lock); }
};

// Written by the task of the MQTT client
static std::atomic<bool> g_link_up, g_link_down;
static std::atomic<uint32_t> g_confirmed;
static std::atomic<uint8_t> g_link_problem;

static const char* restart_cause(void);

static bool mqtt_config_ok(const MqttConfig& c)
{
    const size_t host = strnlen(c.host, sizeof c.host), user = strnlen(c.user, sizeof c.user);
    const size_t password = strnlen(c.password, sizeof c.password);
    if (host == sizeof c.host || user == sizeof c.user || password == sizeof c.password || c.ca_bytes > sizeof c.ca) return false;
    return host ? c.port && (user || !password) : !user && !password && !c.ca_bytes;
}

static bool mqtt_ready(void)
{
    return g_wifi_state == kWifiJoined && time(nullptr) > kClockSet;  // Certificates need the time.
}

// The state belongs to the newest settings. The MQTT task can still be busy with the old ones.
static void mqtt_show(uint8_t state, int problem = -1)
{
    MqttLock lock;
    if (g_mqtt_new) return;
    g_mqtt_state = state;
    if (problem >= 0) g_mqtt_problem = problem;
}

static uint8_t link_problem(const esp_mqtt_error_codes_t& e)
{
    if (e.error_type == MQTT_ERROR_TYPE_CONNECTION_REFUSED) {
        return e.connect_return_code == MQTT_CONNECTION_REFUSE_BAD_USERNAME ||
               e.connect_return_code == MQTT_CONNECTION_REFUSE_NOT_AUTHORIZED ? kBadLogin : kBadAddress;
    }
    return e.esp_tls_cert_verify_flags || e.esp_tls_last_esp_err == ESP_ERR_MBEDTLS_SSL_HANDSHAKE_FAILED ? kBadCertificate
                                                                                                        : kBadAddress;
}

static void on_mqtt_event(void*, esp_event_base_t, int32_t id, void* data)
{
    if (id == MQTT_EVENT_CONNECTED) {
        g_link_up = true;
    } else if (id == MQTT_EVENT_PUBLISHED) {
        g_confirmed++;
    } else if (id == MQTT_EVENT_ERROR) {
        if (!g_link_up) g_link_problem = link_problem(*((esp_mqtt_event_handle_t)data)->error_handle);
    } else if (id == MQTT_EVENT_DISCONNECTED) {
        g_link_down = true;
    }
}

// The lowest on core 1. TLS keeps the core busy for longer than the USB buffer lasts.
static constexpr int kMqttPriority = 1;

static esp_mqtt_client_handle_t link_open(const MqttConfig& config)
{
    static char id[16], status[32], gone[48];  // The client only copies some of its settings.
    snprintf(id, sizeof id, "rsed-%08x", (unsigned)g_device);
    snprintf(gone, sizeof gone, "{\"online\":false,\"device\":\"%08x\"}", (unsigned)g_device);
    topic(status, g_device, "status");
    esp_mqtt_client_config_t c = {};
    c.broker.address.transport = MQTT_TRANSPORT_OVER_SSL;
    c.broker.address.hostname = config.host;
    c.broker.address.port = config.port;
    if (config.ca_bytes) {
        c.broker.verification.certificate = (const char*)config.ca;
        c.broker.verification.certificate_len = config.ca_bytes;
    } else {
        c.broker.verification.crt_bundle_attach = esp_crt_bundle_attach;
    }
    c.credentials.client_id = id;
    if (config.user[0]) {
        c.credentials.username = config.user;
        c.credentials.authentication.password = config.password;
    }
    c.session.last_will.topic = status;  // The server sends this one when the board disappears.
    c.session.last_will.msg = gone;
    c.session.last_will.qos = 1;
    c.session.last_will.retain = 1;
    c.session.keepalive = kKeepAliveS;
    c.session.message_retransmit_timeout = 2 * kConfirmMs;  // This file sends again, after a new connection.
    c.network.disable_auto_reconnect = true;
    c.network.timeout_ms = 10000;
    c.task.priority = kMqttPriority;
    g_link_up = g_link_down = false;
    g_link_problem = kBadAddress;
    esp_mqtt_client_handle_t link = esp_mqtt_client_init(&c);
    if (!link) return nullptr;
    if (esp_mqtt_client_register_event(link, MQTT_EVENT_ANY, on_mqtt_event, nullptr) != ESP_OK ||
        esp_mqtt_client_start(link) != ESP_OK) {
        esp_mqtt_client_destroy(link);
        return nullptr;
    }
    return link;
}

static bool link_good(void)
{
    return g_link_up && !g_link_down && g_wifi_state == kWifiJoined;
}

static bool send_status(esp_mqtt_client_handle_t link)
{
    static Text text;
    char where[32];
    const time_t now = time(nullptr);
    const WifiStatus wifi = wifi_status();
    text.length = 0;
    add(text, "{\"online\":true,\"device\":\"%08x\"", (unsigned)g_device);
    add_time(text, now);
    add(text, ",\"uptime_s\":%u,\"last_start\":\"%s\",\"detector\":\"%s\",\"profile\":\"%s\",\"microphone\":\"%s\"",
        (unsigned)(esp_timer_get_time() / 1000000), restart_cause(), kCfg->name, kCfg->sites[g_mic.site].name, mic_state());
    add(text, ",\"alert_log\":\"%s\",\"unsent\":%u,\"lost\":%u,\"wifi_dbm\":%d}", g_log.ok ? "ok" : "error",
        (unsigned)(g_log.end - g_log.unread[kReaderServer].first), (unsigned)g_log.unread[kReaderServer].lost, wifi.rssi);
    topic(where, g_device, "status");
    return esp_mqtt_client_publish(link, where, text.data, text.length, 0, 1) >= 0;
}

static bool wait_confirmed(uint32_t count)
{
    for (const int64_t end = esp_timer_get_time() + kConfirmMs * 1000LL; g_confirmed < count; vTaskDelay(1)) {
        if (!link_good() || esp_timer_get_time() > end) return false;
    }
    return true;
}

// The user asks whether alerts reach the server. The message takes the way of an alert, but it is not in the alert log.
static bool send_test(esp_mqtt_client_handle_t link)
{
    static Text text;
    static uint32_t number;
    char where[32];
    LogAlert nothing = {};
    nothing.time = time(nullptr);
    nothing.seconds = esp_timer_get_time() / 1000000;
    nothing.boot = g_log.boot;
    nothing.sounds = g_mic.site << 12;
    alert_message(text, *kCfg, g_device, ++number, nothing, true);
    topic(where, g_device, "alerts");
    g_confirmed = 0;
    if (esp_mqtt_client_publish(link, where, text.data, text.length, 1, 0) < 0 || !wait_confirmed(1)) return false;
    g_mqtt_test = kTestConfirmed;
    return true;
}

// Send the oldest alerts and wait until the server has them. One record in flash then confirms all of them.
static bool send_alerts(esp_mqtt_client_handle_t link)
{
    static LogAlert alerts[kSendTogether];
    static uint32_t numbers[kSendTogether];
    static Text text;
    char where[32];
    uint32_t next, count;
    {
        LogLock lock;
        count = log_read(kReaderServer, alerts, kSendTogether, &next, numbers);
    }
    topic(where, g_device, "alerts");
    g_confirmed = 0;
    for (uint32_t i = 0; i < count; i++) {
        LogAlert& alert = alerts[i];
        // The alert can be newer than the record in flash that dates the alerts of this power-on.
        if (!alert.time && alert.boot == g_log.boot) {
            alert.time = time(nullptr) - (uint32_t)(esp_timer_get_time() / 1000000 - alert.seconds);
        }
        alert_message(text, *kCfg, g_device, numbers[i], alert);
        if (esp_mqtt_client_publish(link, where, text.data, text.length, 1, 0) < 0) return false;
    }
    if (!wait_confirmed(count)) return false;
    LogLock lock;
    log_done(kReaderServer, next);
    return true;
}

static void mqtt_task(void*)
{
    MqttConfig& config = g_mqtt[1];  // The client uses the texts and the certificate in it.
    esp_mqtt_client_handle_t link = nullptr;
    bool greeted = false;
    uint32_t retry_s = 1;
    int64_t next_try = 0, next_status = 0;
    const auto close = [&] {
        if (link) esp_mqtt_client_destroy(link);
        link = nullptr;
        greeted = false;
        if (g_mqtt_test == kTestWaiting) g_mqtt_test = kTestFailed;
    };
    for (;; vTaskDelay(pdMS_TO_TICKS(100))) {
        const int64_t now = esp_timer_get_time();
        bool fresh;
        {
            MqttLock lock;
            fresh = g_mqtt_new;
        }
        if (fresh) {
            // The user ends this connection, so the server gets the news from the board.
            if (greeted && link_good()) {
                char where[32], gone[48];
                topic(where, g_device, "status");
                snprintf(gone, sizeof gone, "{\"online\":false,\"device\":\"%08x\"}", (unsigned)g_device);
                esp_mqtt_client_publish(link, where, gone, 0, 0, 1);
            }
            close();
            MqttLock lock;
            config = *g_mqtt;
            g_mqtt_new = false;
            retry_s = 1;
            next_try = 0;
        }
        if (!config.host[0]) continue;
        if (!mqtt_ready()) {
            mqtt_show(kMqttWaiting);
            close();
            retry_s = 1;
            next_try = 0;
            continue;
        }
        if (!link) {
            if (now < next_try) continue;
            mqtt_show(kMqttConnecting);
            link = link_open(config);
            if (!link) {
                mqtt_show(kMqttFailed);
                next_try = now + kMaxServerRetryS * 1000000LL;
            }
            continue;
        }
        if (g_link_up && !greeted) {
            mqtt_show(kMqttConnected, kNoProblem);
            greeted = true;
            next_status = 0;
        }
        bool good = !g_link_down;
        if (good && greeted) {
            if (g_mqtt_test == kTestWaiting) good = send_test(link);
            if (good && g_log.unread[kReaderServer].first != g_log.end) {
                good = send_alerts(link);
                if (good) retry_s = 1;
            }
            if (good && now >= next_status) {
                good = send_status(link);
                if (good && next_status) retry_s = 1;  // This connection lived for a full period.
                next_status = now + kAliveS * 1000000LL;
            }
        }
        if (!good) {
            const uint8_t problem = greeted ? (uint8_t)kLost : g_link_problem.load();
            mqtt_show(kMqttRetrying, problem);
            close();
            next_try = esp_timer_get_time() + retry_s * 1000000LL;
            retry_s = retry_s * 2 > kMaxServerRetryS ? kMaxServerRetryS : retry_s * 2;
        }
    }
}

// Use these settings from now on. A board without a server never starts the task.
static bool mqtt_use(const MqttConfig& config)
{
    static TaskHandle_t task;
    {
        MqttLock lock;
        *g_mqtt = config;
        g_mqtt_new = true;
        g_mqtt_problem = kNoProblem;
        g_mqtt_state = !config.host[0] ? kMqttOff : mqtt_ready() ? kMqttConnecting : kMqttWaiting;
    }
    if (task || !config.host[0]) return true;
    if (xTaskCreatePinnedToCore(mqtt_task, "alerts_out", 4096, nullptr, kMqttPriority, &task, 1) == pdPASS) return true;
    g_mqtt_state = kMqttFailed;
    return false;
}

static void mqtt_start_saved(void)
{
    g_mqtt = (MqttConfig*)heap_caps_calloc(2, sizeof(MqttConfig), kBigMemory);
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

// Send one test message in the background. False: there is no connection.
static bool mqtt_test(void)
{
    if (g_mqtt_state != kMqttConnected) return false;
    g_mqtt_test = kTestWaiting;
    return true;
}

static MqttStatus mqtt_status(void)
{
    MqttStatus s = {};
    s.device = g_device;
    if (!g_mqtt || !g_mqtt->host[0]) return s;
    s.state = g_mqtt_state;
    s.problem = g_mqtt_problem;
    s.own_ca = g_mqtt->ca_bytes != 0;
    s.test = g_mqtt_test;
    s.port = g_mqtt->port;
    s.unsent = g_log.end - g_log.unread[kReaderServer].first;
    s.lost = g_log.unread[kReaderServer].lost;
    memcpy(s.host, g_mqtt->host, sizeof s.host);
    memcpy(s.user, g_mqtt->user, sizeof s.user);
    return s;
}

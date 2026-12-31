// Prints the messages that the board sends to an MQTT server, one on each line. The test reads them as JSON.
#include <stdint.h>
#include <stdlib.h>

#include "../firmware/main/mqtt_message.h"
#include "models/strix_4_0.h"

static bool log_flash_read(uint32_t, void*, uint32_t) { return false; }
static bool log_flash_write(uint32_t, const void*, uint32_t) { return false; }
static bool log_flash_erase(uint32_t) { return false; }

int main(void)
{
    static Text text;
    char where[32];
    topic(where, 0xA1B2C3D, "alerts");
    puts(where);
    const auto show = [](const LogAlert& alert, uint32_t number) {
        alert_message(text, rsed_cfg_strix_4_0, 0xA1B2C3D, number, alert);
        puts(text.data);
        if (strlen(text.data) != text.length) exit(1);
    };
    show({1798679742, 86412, 1 << 12 | 0b10, 0b10, 0x1F}, 127);        // the second profile
    show({0, 5, 0b11, 0b01, 0xFFFFFFFF}, UINT32_MAX);                   // no time, one sound is silenced
    show({UINT32_MAX, UINT32_MAX, 0x0FFF, 0, UINT32_MAX}, UINT32_MAX);  // the longest message
    show({1, 1, 0xF001, 1, 1}, 1);                                      // a profile that this detector does not have
    alert_message(text, rsed_cfg_strix_4_0, 0xA1B2C3D, 3, {1798679742, 60, 1 << 12, 0, 0x1F}, true);
    puts(text.data);
    for (int i = 0; i < 500; i++) add(text, "%s", "0123456789");        // Too much text stays inside the buffer.
    if (text.length != sizeof text.data - 1 || text.data[text.length]) return 1;
    (void)log_mount, (void)log_alert, (void)log_clock, (void)log_start_now, (void)log_read;
    return 0;
}

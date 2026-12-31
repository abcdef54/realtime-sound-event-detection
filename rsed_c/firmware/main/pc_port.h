// The serial line to the PC. An ESP32-S3 has USB in the chip. The original ESP32 has UART0, which its board connects to a
// USB adapter.
#pragma once
#include "board_memory.h"
#include "freertos/FreeRTOS.h"
#include "soc/soc_caps.h"

#if SOC_USB_SERIAL_JTAG_SUPPORTED
#include "driver/usb_serial_jtag.h"

static void pc_open(size_t receive, size_t send)
{
    usb_serial_jtag_driver_config_t cfg = USB_SERIAL_JTAG_DRIVER_CONFIG_DEFAULT();
    cfg.rx_buffer_size = receive;
    cfg.tx_buffer_size = send;
    usb_serial_jtag_driver_install(&cfg);
}

static int pc_read(void* data, size_t n, TickType_t wait) { return usb_serial_jtag_read_bytes(data, n, wait); }
static int pc_write(const void* data, size_t n, TickType_t wait) { return usb_serial_jtag_write_bytes(data, n, wait); }

#else
#include "driver/uart.h"

// Audio takes 640 kbit/s. Every common USB adapter supports this rate. The boot messages before it use 115,200.
static constexpr int kPcBaud = 921600;

static void pc_open(size_t receive, size_t send)
{
    uart_wait_tx_done(UART_NUM_0, pdMS_TO_TICKS(100));
    uart_config_t cfg = {};
    cfg.baud_rate = kPcBaud;
    cfg.data_bits = UART_DATA_8_BITS;
    cfg.parity = UART_PARITY_DISABLE;
    cfg.stop_bits = UART_STOP_BITS_1;
    cfg.flow_ctrl = UART_HW_FLOWCTRL_DISABLE;
    uart_driver_install(UART_NUM_0, receive, send, 0, nullptr, 0);
    uart_param_config(UART_NUM_0, &cfg);
    // The hardware holds 128 bytes. Half of them leave 0.7 ms for an interrupt that comes late.
    uart_set_rx_full_threshold(UART_NUM_0, 64);
    // A request that came during the start can be incomplete. The PC asks again.
    uart_flush_input(UART_NUM_0);
}

static int pc_read(void* data, size_t n, TickType_t wait) { return uart_read_bytes(UART_NUM_0, data, n, wait); }
static int pc_write(const void* data, size_t n, TickType_t) { return uart_write_bytes(UART_NUM_0, data, n); }

#endif

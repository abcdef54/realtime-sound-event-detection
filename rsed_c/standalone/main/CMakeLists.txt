idf_component_register(SRCS "main.cc" REQUIRES esp_partition app_update esp_timer esp_driver_uart
    esp_driver_usb_serial_jtag mbedtls espressif__esp-tflite-micro)

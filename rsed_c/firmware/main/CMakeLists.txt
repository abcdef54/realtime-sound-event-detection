# Models and golden files are staged into ../models by rsed_c/host/stage_models.py.
file(GLOB RSED_MODEL_FILES "${CMAKE_CURRENT_LIST_DIR}/../models/*.tflite"
                           "${CMAKE_CURRENT_LIST_DIR}/../models/*.bin")
idf_component_register(SRCS "main.cc"
                       INCLUDE_DIRS "."
                       REQUIRES esp_psram spi_flash esp_timer esp_hw_support heap espressif__esp-tflite-micro espressif__esp-nn
                       EMBED_FILES ${RSED_MODEL_FILES})

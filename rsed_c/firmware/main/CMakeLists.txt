# Two apps share this component; pick one with  idf.py -D RSED_APP=serve ...  (default: bench).
#   bench  times every staged model and checks it against its golden output (step 1)
#   serve  receives audio over USB, runs the C mel front end and the staged models, returns the results (step 2)
# Models and golden files are staged into ../models by rsed_c/host/stage_models.py.
set(RSED_APP "bench" CACHE STRING "Firmware app: bench or serve")
file(GLOB RSED_MODEL_FILES "${CMAKE_CURRENT_LIST_DIR}/../models/*.tflite"
                           "${CMAKE_CURRENT_LIST_DIR}/../models/*.bin")
set(RSED_CORE "${CMAKE_CURRENT_LIST_DIR}/../../core")
if(RSED_APP STREQUAL "serve")
    set(RSED_SRCS "serve.cc" "${RSED_CORE}/rsed_mel.c")
else()
    set(RSED_SRCS "bench.cc")
endif()
idf_component_register(SRCS ${RSED_SRCS}
                       INCLUDE_DIRS "." "${RSED_CORE}"
                       REQUIRES esp_psram spi_flash esp_timer esp_hw_support heap esp_driver_usb_serial_jtag
                                espressif__esp-tflite-micro espressif__esp-nn espressif__esp-dsp
                       EMBED_FILES ${RSED_MODEL_FILES})
# The C mel front end uses esp-dsp's optimised FFT on the board (portable FFT elsewhere).
target_compile_definitions(${COMPONENT_LIB} PRIVATE RSED_MEL_ESP_DSP=1)

# Three apps share this component; pick one with  idf.py -D RSED_APP=serve ...  (default: bench).
#   bench   times every staged model and checks it against its golden output (step 1)
#   serve   receives audio over USB, runs the C mel front end and the staged models, returns the results (step 2)
#   detect  the complete detector on a continuous audio stream; the detector configuration is
#           rsed_c/core/models/<RSED_DETECTOR>.h (rsed build c-header), the staged model must be its feature model
# Models and golden files are staged into ../models by rsed_c/host/stage_models.py.
set(RSED_APP "bench" CACHE STRING "Firmware app: bench, serve or detect")
set(RSED_DETECTOR "strix_3_2" CACHE STRING "Detector configuration for the detect app (rsed_c/core/models/<name>.h)")
file(GLOB RSED_MODEL_FILES "${CMAKE_CURRENT_LIST_DIR}/../models/*.tflite"
                           "${CMAKE_CURRENT_LIST_DIR}/../models/*.bin")
set(RSED_CORE "${CMAKE_CURRENT_LIST_DIR}/../../core")
if(RSED_APP STREQUAL "serve")
    set(RSED_SRCS "serve.cc" "${RSED_CORE}/rsed_mel.c")
elseif(RSED_APP STREQUAL "detect")
    set(RSED_SRCS "detect.cc" "${RSED_CORE}/rsed_mel.c" "${RSED_CORE}/rsed_detector.c")
else()
    set(RSED_SRCS "bench.cc")
endif()
idf_component_register(SRCS ${RSED_SRCS}
                       INCLUDE_DIRS "." "${RSED_CORE}"
                       REQUIRES esp_psram spi_flash esp_timer esp_hw_support heap esp_driver_usb_serial_jtag mbedtls
                                espressif__esp-tflite-micro espressif__esp-nn espressif__esp-dsp
                       EMBED_FILES ${RSED_MODEL_FILES})
# FFT of the C mel front end: esp-dsp (optimised) or portable (the same code as on the PC, whose mel matches the
# PyTorch front end); -D RSED_MEL_FFT=portable|esp_dsp
set(RSED_MEL_FFT "esp_dsp" CACHE STRING "FFT of the C mel front end: esp_dsp or portable")
if(RSED_MEL_FFT STREQUAL "esp_dsp")
    target_compile_definitions(${COMPONENT_LIB} PRIVATE RSED_MEL_ESP_DSP=1)
endif()
if(RSED_APP STREQUAL "detect")
    target_compile_definitions(${COMPONENT_LIB} PRIVATE "RSED_DETECTOR_HEADER=\"models/${RSED_DETECTOR}.h\""
                                                        RSED_DETECTOR_CFG=rsed_cfg_${RSED_DETECTOR})
    # the detector's sums must round like Python (no fused multiply-add)
    set_source_files_properties("${RSED_CORE}/rsed_detector.c" PROPERTIES COMPILE_OPTIONS "-ffp-contract=off")
endif()

# Two apps share this component; pick one with  idf.py -D RSED_APP=detect ...  (default: bench).
#   bench   times every staged model and checks it against its golden output
#   detect  the complete detector on a continuous audio stream; the detector configuration is
#           rsed_c/core/models/<RSED_DETECTOR>.h (rsed build c-header), the staged model must be its feature model
# Models and golden files are staged into ../models by rsed_c/host/stage_models.py.
# The detect app has two engines; pick one with  -D RSED_ENGINE=stream  (default: tflm).
#   tflm    TensorFlow Lite Micro with the .tflite file, for boards with PSRAM
#   stream  rsed_stream.c in internal RAM, with ../models/network.net from rsed_c/host/gen_net.py
set(RSED_APP "bench" CACHE STRING "Firmware app: bench, waveform or detect")
set(RSED_ENGINE "tflm" CACHE STRING "Engine of the detect app: tflm or stream")
set(RSED_DETECTOR "strix_4_0" CACHE STRING "Detector configuration for the detect app (rsed_c/core/models/<name>.h)")
file(GLOB RSED_MODEL_FILES "${CMAKE_CURRENT_LIST_DIR}/../models/*.tflite"
                           "${CMAKE_CURRENT_LIST_DIR}/../models/*.bin")
set(RSED_CORE "${CMAKE_CURRENT_LIST_DIR}/../../core")
if(RSED_APP STREQUAL "waveform")
    set(RSED_SRCS "waveform.cc")
    set(RSED_MODEL_FILES "")
elseif(RSED_APP STREQUAL "detect" AND RSED_ENGINE STREQUAL "stream")
    set(RSED_SRCS "detect.cc" "${RSED_CORE}/rsed_detector.c" "${RSED_CORE}/rsed_stream.c" "${RSED_CORE}/rsed_net.c"
                  "${RSED_CORE}/rsed_net_mac16.S" "${RSED_CORE}/rsed_net_pie.S" "${RSED_CORE}/rsed_spectrum.c"
                  "${RSED_CORE}/rsed_spectrum_fpu.S")
    set(RSED_MODEL_FILES "")
elseif(RSED_APP STREQUAL "detect")
    set(RSED_SRCS "detect.cc" "${RSED_CORE}/rsed_mel.c" "${RSED_CORE}/rsed_detector.c")
else()
    set(RSED_SRCS "bench.cc")
endif()
option(RSED_S3_STEM "Batch the ESP32-S3 single-channel input convolution" ON)
option(RSED_DETECT_DUAL_CORE "Enable the ESP-NN worker in the detector app" OFF)
option(RSED_S3_POINTWISE_SPLIT "Split the early ESP32-S3 pointwise convolution when the ESP-NN worker is active" ON)
if(CONFIG_IDF_TARGET_ESP32S3 AND CONFIG_NN_OPTIMIZED AND NOT RSED_ENGINE STREQUAL "stream" AND
   CONFIG_ESP_TFLITE_MICRO_USE_ESP_NN AND NOT CONFIG_NN_SKIP_NUDGE)
    if(RSED_S3_STEM)
        set(build_s3_stem TRUE)
    endif()
    if(RSED_S3_POINTWISE_SPLIT AND NOT CONFIG_FREERTOS_UNICORE)
        set(build_s3_pointwise_split TRUE)
    endif()
    if(build_s3_stem OR build_s3_pointwise_split)
        list(APPEND RSED_SRCS "esp32s3_conv.c")
    endif()
endif()
idf_component_register(SRCS ${RSED_SRCS}
                       INCLUDE_DIRS "." "${RSED_CORE}"
                       REQUIRES esp_psram spi_flash esp_timer esp_hw_support heap esp_driver_usb_serial_jtag esp_driver_uart mbedtls
                                esp_driver_gpio esp_driver_i2s esp_partition nvs_flash esp_wifi esp_netif esp_event
                                espressif__esp-tflite-micro espressif__esp-nn espressif__esp-dsp espressif__mqtt esp-tls
                       EMBED_FILES ${RSED_MODEL_FILES})
# FFT of the C mel front end: esp-dsp (optimised) or portable (the same code as on the PC, whose mel matches the
# PyTorch front end); -D RSED_MEL_FFT=portable|esp_dsp
set(RSED_MEL_FFT "esp_dsp" CACHE STRING "FFT of the C mel front end: esp_dsp or portable")
if(RSED_MEL_FFT STREQUAL "esp_dsp")
    target_compile_definitions(${COMPONENT_LIB} PRIVATE RSED_MEL_ESP_DSP=1)
endif()
if(RSED_APP STREQUAL "detect")
    if(RSED_ENGINE STREQUAL "stream")
        # The vector unit of the ESP32-S3 reads 16 bytes at a multiple of 16.
        target_add_binary_data(${COMPONENT_LIB} "${CMAKE_CURRENT_LIST_DIR}/../models/network.net" BINARY ALIGN 16)
        target_compile_definitions(${COMPONENT_LIB} PRIVATE RSED_ENGINE_STREAM=1)
    elseif(RSED_DETECT_DUAL_CORE)
        if(NOT CONFIG_IDF_TARGET_ESP32S3 OR NOT CONFIG_NN_OPTIMIZED OR
           NOT CONFIG_ESP_TFLITE_MICRO_USE_ESP_NN OR CONFIG_FREERTOS_UNICORE)
            message(FATAL_ERROR "RSED_DETECT_DUAL_CORE requires optimized ESP-NN and both ESP32-S3 cores")
        endif()
        target_compile_definitions(${COMPONENT_LIB} PRIVATE RSED_DETECT_DUAL_CORE=1)
    endif()
    target_compile_definitions(${COMPONENT_LIB} PRIVATE "RSED_DETECTOR_HEADER=\"models/${RSED_DETECTOR}.h\""
                                                        RSED_DETECTOR_CFG=rsed_cfg_${RSED_DETECTOR})
    # the detector's sums must round like Python (no fused multiply-add)
    set_source_files_properties("${RSED_CORE}/rsed_detector.c" "${RSED_CORE}/rsed_spectrum.c"
                                PROPERTIES COMPILE_OPTIONS "-ffp-contract=off")
endif()

if(build_s3_stem OR build_s3_pointwise_split)
    # Extract the wrapper object from libmain even when only TFLM references it.
    target_link_options(${COMPONENT_LIB} INTERFACE "-Wl,-u,__wrap_esp_nn_conv_s8_esp32s3"
        "-Wl,--wrap=esp_nn_conv_s8_esp32s3")
endif()
if(build_s3_stem)
    target_link_options(${COMPONENT_LIB} INTERFACE "-Wl,--wrap=esp_nn_get_conv_scratch_size_esp32s3")
    target_compile_definitions(${COMPONENT_LIB} PRIVATE RSED_S3_STEM=1)
    if(RSED_APP STREQUAL "bench")
        target_compile_definitions(${COMPONENT_LIB} PRIVATE RSED_STEM_BENCH=1)
    endif()
endif()
if(build_s3_pointwise_split)
    target_compile_definitions(${COMPONENT_LIB} PRIVATE RSED_S3_POINTWISE_SPLIT=1)
    if(RSED_APP STREQUAL "bench")
        target_compile_definitions(${COMPONENT_LIB} PRIVATE RSED_POINTWISE_BENCH=1)
    endif()
endif()

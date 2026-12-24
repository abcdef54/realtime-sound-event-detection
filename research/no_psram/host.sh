#!/bin/bash
# host.sh ESP_NN_DIR [PYTHON]: build the PC libraries, then make the tables of Strix 4.0
set -eo pipefail
H=$(cd "$(dirname "$0")"; pwd); NN=$(cd "$1"; pwd); PY=${2:-python}; cd "$H/../.."
INC="-I$H/host -I$NN/include -I$NN/src/common"
gcc -O2 -shared -fPIC $INC "$NN/src/convolution/esp_nn_scratch_sizes_esp32s3.c" -o "$H/host/scratch.so"
$PY "$H/gen.py" src/rsed/resources/detectors/strix_4.0/features_int8.tflite "$H/net" 8  # 8 channels at a time, as measured
printf '.section .rodata\n.balign 16\n.global net_blob\nnet_blob: .incbin "%s/net/net_blob.bin"\n.section .note.GNU-stack,"",@progbits\n' "$H" > "$H/host/blob.S"
gcc -O2 -shared -fPIC -DNET_HOST -Wl,-Bsymbolic $INC -I"$H/net" "$H/net/net.c" "$H/host/blob.S" \
	"$NN"/src/convolution/esp_nn_{conv,depthwise_conv}_ansi.c "$NN"/src/basic_math/esp_nn_{add,mul}_ansi.c -o "$H/host/net.so"

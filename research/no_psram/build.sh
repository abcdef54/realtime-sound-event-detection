#!/bin/bash
# build.sh vector|plain|mac16 DIR [cache32]: make a detector firmware without PSRAM in DIR. Run host.sh first.
#   vector  the ESP32-S3 kernels of ESP-NN
#   plain   the portable kernels of ESP-NN, for chips without vector instructions
#   mac16   the kernels in net/fast.h, for chips with the 16-bit multiplier (ESP32, ESP32-S3)
set -eo pipefail
H=$(cd "$(dirname "$0")"; pwd); KIND=$1; mkdir -p "$2"; OUT=$(cd "$2"; pwd); BASE=1130013
[ -z "$(ls -A "$OUT")" ] || { echo "$OUT is not empty"; exit 1; }
git -C "$H" archive "$(git -C "$H" rev-parse $BASE):rsed_c" --prefix=rsed_c/ | tar -x -C "$OUT"
patch -s -d "$OUT" -p1 < "$H/firmware.patch"
MAIN=$OUT/rsed_c/firmware/main; cp "$H"/net/{net.h,net_table.h,net_blob.bin} "$MAIN/"
case $KIND in
	vector) cp "$H/net/net.c" "$MAIN/" ;;
	plain) { printf '#include "sdkconfig.h"\n#undef CONFIG_IDF_TARGET_ESP32S3\n'; cat "$H/net/net.c"; } > "$MAIN/net.c" ;;
	mac16) cp "$H/net/net_mac16.c" "$MAIN/net.c"; cp "$H/net/fast.h" "$MAIN/"; echo 'extern int net_us[8];' >> "$MAIN/net.h"
		patch -s -d "$OUT" -p1 < "$H/mac16_times.patch" ;;
	*) echo "vector, plain or mac16"; exit 1 ;;
esac
. "${IDF_PATH:-$HOME/esp/esp-idf}/export.sh" > /dev/null 2>&1
cd "$OUT/rsed_c/firmware"
idf.py -D IDF_TARGET=esp32s3 -D "SDKCONFIG_DEFAULTS=sdkconfig.defaults;variants/release.defaults${3:+;variants/$3.defaults}" -D PROJECT_VER=nopsram build

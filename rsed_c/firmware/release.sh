#!/usr/bin/env bash
# Build the detect firmware of each packaged detector for Desktop, two at a time.
# Run in an ESP-IDF 6.1.1 shell from the repository root. Pass the Python of the Full environment.
#
#     bash rsed_c/firmware/release.sh .venv/bin/python build/firmware strix_4.0 strix_3.5
#     python rsed_c/firmware/package.py build/firmware
set -euo pipefail

python=$(realpath -s "$1")
mkdir -p "$2"
out=$(realpath "$2")
shift 2
root=$(git rev-parse --show-toplevel)
cd "$root"

# Every detector gets its own copy, because staging replaces the model inside the source tree.
for name in "$@"
do
	rm -rf "${out:?}/$name"
	mkdir -p "$out/$name"
	git ls-files -z rsed_c/core rsed_c/firmware rsed_c/host | xargs -0 cp --parents -t "$out/$name"
	if [ -d rsed_c/firmware/managed_components ]
	then
		cp -R rsed_c/firmware/managed_components "$out/$name/rsed_c/firmware/"
	fi
	ln -s "$root/data" "$out/$name/data"
	PYTHONPATH="$root/src" "$python" "$out/$name/rsed_c/host/stage_models.py" \
		"src/rsed/resources/detectors/$name/features_int8.tflite"
done

build() {
	cd "$1/$2/rsed_c/firmware"
	if ! { idf.py -B build -D IDF_TARGET=esp32s3 -D SDKCONFIG=build/sdkconfig \
		-D "SDKCONFIG_DEFAULTS=sdkconfig.defaults;variants/release.defaults" \
		-D PROJECT_VER="$2" -D RSED_APP=detect -D RSED_DETECTOR="${2//./_}" reconfigure && ninja -C build -j 8 all
	} > "$1/$2/build.log" 2>&1
	then
		tail -20 "$1/$2/build.log"
		return 1
	fi
	echo "built $2"
}
export -f build
printf '%s\n' "$@" | xargs -P 2 -I{} bash -c 'build "$0" "$1"' "$out" {}

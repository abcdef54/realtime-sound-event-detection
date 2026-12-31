#!/usr/bin/env bash
# Build the detect firmware of each packaged detector for each kind of board, with a boot area for each flash size.
# Run in an ESP-IDF 6.1.1 shell from the repository root. Pass the Python of the Full environment.
#
#     bash rsed_c/firmware/release.sh .venv/bin/python build/firmware strix_4.0 strix_3.5
#     python rsed_c/firmware/package.py build/firmware
#
# KINDS="esp32" builds only one kind.
set -euo pipefail

python=$(realpath -s "$1")
mkdir -p "$2"
out=$(realpath "$2")
shift 2
root=$(git rev-parse --show-toplevel)
cd "$root"
export python root PYTHONPATH="$root/src"

build() {
	set -euo pipefail
	out=$1 kind=$2
	shift 2
	target=${kind%-psram}
	defaults="sdkconfig.defaults;variants/release.defaults"
	engine=tflm
	sizes=16
	if [ "$kind" = "$target" ]
	then
		defaults+=";variants/internal_ram.defaults"
		engine=stream
		sizes="4 8 16"
	fi
	if [ "$target" = esp32 ]
	then
		defaults+=";variants/esp32.defaults"
	fi

	# Every kind gets its own copy, because staging replaces the model inside the source tree.
	rm -rf "${out:?}/$kind"
	mkdir -p "$out/$kind/source"
	cd "$root"
	git ls-files -z rsed_c/core rsed_c/firmware rsed_c/host | xargs -0 cp --parents -t "$out/$kind/source"
	if [ -d rsed_c/firmware/managed_components ]
	then
		cp -R rsed_c/firmware/managed_components "$out/$kind/source/rsed_c/firmware/"
	fi
	ln -s "$root/data" "$out/$kind/source/data"
	cd "$out/$kind/source/rsed_c/firmware"
	configure() {
		idf.py -B "$1" -D IDF_TARGET="$target" -D SDKCONFIG="$1/sdkconfig" -D "SDKCONFIG_DEFAULTS=$2" \
			-D PROJECT_VER="$3" -D RSED_APP=detect -D RSED_ENGINE=$engine -D RSED_DETECTOR="${3//./_}" reconfigure
	}

	for name in "$@"
	do
		model=$root/src/rsed/resources/detectors/$name/features_int8.tflite
		if [ $engine = stream ]
		then
			"$python" ../host/gen_net.py "$target" "$model" models/network.net
		else
			"$python" ../host/stage_models.py "$model"
		fi
		configure build "$defaults" "$name"
		ninja -C build -j 8 all
		cp build/rsed_fw.bin "$out/$kind/$name.bin"
		echo "built $kind $name" >&3
	done
	cp build/config/sdkconfig.json "$out/$kind/"
	for size in $sizes
	do
		flash=
		if [ "$size" != 16 ]
		then
			flash=";variants/flash_${size}mb.defaults"
		fi
		configure "boot_$size" "$defaults$flash" "$name"
		ninja -C "boot_$size" -j 8 bootloader partition_table_bin
		cp "boot_$size/bootloader/bootloader.bin" "$out/$kind/bootloader_$size.bin"
		cp "boot_$size/partition_table/partition-table.bin" "$out/$kind/partitions_$size.bin"
	done
}

export -f build

# A new shell for each kind, because a function after `||` would continue after an error.
start() {
	bash -c 'build "$@"' build "$@" 3>&1 > "$1/logs/$2" 2>&1 || { tail -20 "$1/logs/$2" | cut -c1-300; exit 1; }
}
mkdir -p "$out/logs"
pids=()
for kind in ${KINDS:-esp32s3-psram esp32s3 esp32}
do
	start "$out" "$kind" "$@" &
	pids+=($!)
done
for pid in "${pids[@]}"
do
	wait "$pid"
done

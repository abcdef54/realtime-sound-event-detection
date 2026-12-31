"""Package a self-contained ESP-IDF project of the detector firmware for the ESP32-S3."""
import argparse
import hashlib
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from rsed.deployment.network import convert, layout_of

ROOT = Path(__file__).resolve().parents[2]
NAME = "rsed-embedded-strix_4.0"
FILES = (
    "core/rsed_detector.c", "core/rsed_detector.h", "core/rsed_mel_tables.h", "core/models/strix_4_0.h", "core/rsed_net.c", "core/rsed_net.h",
    "core/rsed_net_glue.h", "core/rsed_net_kernels.h", "core/rsed_net_mac16.S", "core/rsed_net_mac16.h", "core/rsed_net_pie.S",
    "core/rsed_net_pie.h", "core/rsed_net_vector.h", "core/rsed_spectrum.c", "core/rsed_spectrum.h", "core/rsed_spectrum_fpu.S",
    "core/rsed_spectrum_tables.h", "core/rsed_stream.c", "core/rsed_stream.h",
    "firmware/CMakeLists.txt", "firmware/dependencies.lock.esp32s3", "firmware/partitions.csv", "firmware/partitions_4mb.csv",
    "firmware/partitions_8mb.csv", "firmware/sdkconfig.defaults", "firmware/variants/flash_4mb.defaults",
    "firmware/variants/flash_8mb.defaults", "firmware/variants/internal_ram.defaults",
    "firmware/main/CMakeLists.txt", "firmware/main/detect.cc", "firmware/main/usb_frames.h",
    "firmware/main/alert_log.h", "firmware/main/alerts.h", "firmware/main/board_memory.h", "firmware/main/engine.h",
    "firmware/main/mic_input.h", "firmware/main/mqtt.h", "firmware/main/mqtt_message.h", "firmware/main/pc_port.h",
    "firmware/main/settings.h", "firmware/main/usb_audio.h", "firmware/main/usb_commands.h", "firmware/main/wifi.h",
    "firmware/main/idf_component.yml",
)
README = b"""# Strix 4.0 for ESP32-S3

Open an ESP-IDF 6.1 shell in this folder. The first build downloads the
managed components. The detector and its network are already included.

    cd firmware
    idf.py -D IDF_TARGET=esp32s3 -D RSED_APP=detect build

This command is for a module with 16 MB of flash and octal PSRAM, such as
the N16R8. For another ESP32-S3 module, add the matching files. The
quotation marks are necessary. This example is for 8 MB of flash without
octal PSRAM:

    idf.py -D IDF_TARGET=esp32s3 -D RSED_APP=detect -D "SDKCONFIG_DEFAULTS=sdkconfig.defaults;variants/internal_ram.defaults;variants/flash_8mb.defaults" build

The detector accepts 32 kHz mono int16 PCM over the native USB serial port
using the RSED board protocol. It can also read an I2S or PDM microphone.
Use the RSED desktop app on the host to send recordings over USB and to
choose the microphone pins.
"""


def package(output: Path) -> None:
    files = {name: (ROOT / "rsed_c" / name).read_bytes() for name in FILES}
    model = (ROOT / "src/rsed/resources/detectors/strix_4.0/features_int8.tflite").read_bytes()
    if hashlib.sha256(model).hexdigest().encode() not in files["core/models/strix_4_0.h"]:
        raise ValueError("Strix 4.0 feature model does not match the detector header")
    files["firmware/models/network.net"] = convert(model, layout_of("esp32s3"))[0]
    files["README.md"] = README
    cmake = "firmware/main/CMakeLists.txt"
    files[cmake] = b'set(RSED_APP "detect" CACHE STRING "Bundled detector")\n' + files[cmake]
    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output, "w") as archive:
        for name, data in sorted(files.items()):
            info = ZipInfo(f"{NAME}/{name}")
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data, compress_type=ZIP_DEFLATED)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "exports" / f"{NAME}.zip")
    args = parser.parse_args()
    package(args.out)
    print(args.out)

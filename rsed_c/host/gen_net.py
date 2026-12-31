"""Write the network file of a detector for a firmware build with the engine for internal RAM.

    python rsed_c/host/gen_net.py esp32s3 src/rsed/resources/detectors/strix_4.0/features_int8.tflite rsed_c/firmware/models/network.net

rsed.deployment.network explains the format.
"""
import argparse
from pathlib import Path

from rsed.deployment.network import convert, layout_of

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("chip", choices=("esp32", "esp32s3"), help="each chip has its own layout of the file")
    parser.add_argument("model", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--arena", type=int, default=0, help="smallest arena in bytes; more room means fewer passes")
    parser.add_argument("--pixels", type=int, default=8, help="pixels that a 1x1 convolution widens at once, at least")
    options = parser.parse_args()
    data, info = convert(options.model.read_bytes(), layout_of(options.chip), options.arena, options.pixels)
    options.output.parent.mkdir(parents=True, exist_ok=True)
    options.output.write_bytes(data)
    print(f"{options.output}: {len(data):,} bytes, arena {info['arena']:,}, tensors {info['tensors']:,}, rows {info['rows']:,}, "
          f"largest steps {info['live']}")

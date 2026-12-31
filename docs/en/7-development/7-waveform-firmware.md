# Test firmware Waveform v1

[Documentation](../README.md) › Part 7. Development › Page 7 of 10 · [Tiếng Việt](../../vi/7-development/7-waveform-firmware.md)

Most people do not need this page. To run your own INT8 detector on a board, read [Run your detector on an ESP32](../5-custom-detectors/6-run-on-esp32.md).

Use an ESP32-S3 N16R8 dedicated to testing trusted INT8 waveform classifiers. This app replaces the running detector if flashed. It accepts graphs over USB into PSRAM, checks the FlatBuffer and returns a SHA-256 digest. The desktop checks that digest before sending windows. Each reply includes the raw scores and inference time. The host prepares audio and applies thresholds.

Build in an ESP-IDF 6.1 shell from the repository root.

~~~sh
cd rsed_c/firmware
idf.py -B build_wave -D IDF_TARGET=esp32s3 -D SDKCONFIG=build_wave/sdkconfig -D "SDKCONFIG_DEFAULTS=sdkconfig.defaults;variants/tflm.defaults" -D RSED_APP=waveform build
~~~

**Preserve the original firmware first.** Verify the port, board identity, flash size, actual partition table and a complete restorable backup. Keep all backups outside the repository. The tested setup used an unencrypted 16 MiB device with the partition table of RSED 0.25, where the active app is `ota_0` with 6 MiB at 0x20000. Do not use these offsets with a different layout. See the [backup and recovery procedure](#back-up-write-and-recover).

For that layout only, an app-only write uses the following command. Replace PORT with the real serial port. Close other serial clients and maintain power.

~~~sh
esptool --chip esp32s3 -p PORT write-flash 0x20000 build_wave/rsed_fw.bin
~~~

Check **5 → U** for RSED Waveform v1. On **4**, select the INT8 package and **Run on ESP32**. Compare raw differences, on-board inference time and accuracy. When restoring the original app, replace **all sectors touched by the test image** with the corresponding original bytes. Verify the entire flash against the backup and check the detector and model hashes with **5 → U**.

## Back up, write and recover

Waveform v1 runs a custom model from the PSRAM of an ESP32-S3 N16R8. The PC still prepares the audio, compares the INT8 output, joins events and saves scores. In each run the app checks the firmware type, sends the model over USB and compares the SHA-256 digest. The Strix firmware does not accept models over USB. USB tests do not write to the flash.

**Replacing the app on the board stops the current firmware.** Prefer a separate test board. Follow these steps only after you confirm that the active app is `ota_0` with 6 MiB at `0x20000`, 16 MiB of unencrypted flash and a backup that you can restore. Stop if your setup differs. Close the RSED app and every serial monitor before you write. Keep the power connected while you write.

1. Open an ESP-IDF 6.1 terminal. On Windows, use ESP-IDF PowerShell. On Linux or macOS, source `export.sh` from the installation. Build from the root folder of the repository.

```sh
cd rsed_c/firmware
idf.py -B build_wave -D IDF_TARGET=esp32s3 -D SDKCONFIG=build_wave/sdkconfig -D "SDKCONFIG_DEFAULTS=sdkconfig.defaults;variants/tflm.defaults" -D RSED_APP=waveform build
```

2. Create a private folder outside the Git repository and copy `build_wave/rsed_fw.bin` to it. Open that folder in the terminal. Replace `PORT` with the real port. Use a new file name for each backup. Verify the backup before you continue.

```sh
esptool --chip esp32s3 -p PORT flash-id
esptool --chip esp32s3 -p PORT read-flash 0 0x1000000 original.bin
esptool --chip esp32s3 -p PORT verify-flash 0 original.bin
```

3. Print the partition table with the ESP-IDF tool. In this project the table is in the sector at 0x8000. This command only reads the backup.

```sh
python -c "import os,sys,subprocess; from pathlib import Path; p=Path('partitions-copy.bin'); p.open('xb').write(Path('original.bin').read_bytes()[32768:36864]); subprocess.run([sys.executable,Path(os.environ['IDF_PATH'])/'components/partition_table/gen_esp32part.py',p],check=True)"
```

After you confirm the board and this layout, write only the app image.

```sh
esptool --chip esp32s3 -p PORT write-flash 0x20000 rsed_fw.bin
```

4. Open RSED again, press **5 → U** and check for **RSED Waveform v1**. On page **4**, select the INT8 model and **Run on ESP32**. Read the time, the number of outputs that differ from the PC and the tensor memory. Run the same set on the PC. To use Strix again, close RSED and restore the original app with the next step.

5. Create a file with only the sectors that the test image wrote. The Python command works in both kinds of terminal. `original.bin` must come from this board and this test. Use the same `rsed_fw.bin` that you flashed.

```sh
python -c "from pathlib import Path as P; b=P('original.bin').read_bytes(); n=(P('rsed_fw.bin').stat().st_size+4095)//4096*4096; assert len(b)==16777216 and 0<n<=6291456; P('app-original.bin').open('xb').write(b[131072:131072+n])"
esptool --chip esp32s3 -p PORT write-flash 0x20000 app-original.bin
esptool --chip esp32s3 -p PORT verify-flash 0 original.bin
```

6. Press **5 → U** to check the original name and hash. If the verification fails, keep the backup. Check the port, the identity of the board, the partitions and the log before you do anything else.

---

**Previous:** [Build the ESP32 firmware](6-firmware.md) · **Next:** [Detector examples](8-detector-examples.md)

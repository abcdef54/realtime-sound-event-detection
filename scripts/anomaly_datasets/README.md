# SINS Node 1 and FSD50K

Run the downloader with the project virtual environment on Linux or WSL. It uses `curl` for small metadata files and HTTP byte ranges for the audio archives. Re-run the same command to resume from completed ranges.

```sh
python scripts/anomaly_datasets/download.py all --data-root data
python scripts/anomaly_datasets/verify.py --data-root data
```

Pass `sins` or `fsd50k` instead of `all` to download one dataset. Run the verifier with `--wait` in a second terminal to have it exit when both datasets have been downloaded and validated.

| Dataset | Local location | Verified on the downloaded copy |
| --- | --- | --- |
| [SINS Node 1](https://zenodo.org/records/2546677) | `data/sins/Node1/` | 8,936 mono FLACs at 16 kHz, 148.73 hours of audio and 644 annotation intervals |
| [FSD50K](https://zenodo.org/records/4060432) | `data/fsd50k/` | 40,966 dev WAV entries and 10,231 eval WAV entries across 8 audio archive parts, with matching ground-truth IDs |

SINS retains the first microphone channel and the original timestamps. The downloader retrieves about 32.3 GB of compressed audio and stages one package at a time. The first six packages are checked against the published MD5 sums. The mixed audio and synchronization package is downloaded by WAV entry and checked with the per-entry CRCs. The remaining packages contain synchronization data for the sensor network. The retained FLACs and labels occupy about 4.9 GiB.

FSD50K retains the official split archives and extracts the annotations, license and metadata. The downloader verifies all 11 archives against the published MD5 sums. The verification script checks the audio IDs in both splits and decodes the headers of 1,027 clips labeled `Screaming`, `Shatter` or `Crying_and_sobbing`. The retained FSD50K folder takes about 24 GiB.

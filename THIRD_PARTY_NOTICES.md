# Third-party notices

The [MIT License](LICENSE) covers the code of RSED. The parts on this page come from other people and keep their own terms.

## EfficientAT

The audio features, the network code in `src/rsed/models` and the INT8 networks in `src/rsed/resources/detectors` and `src/rsed/resources/esp32s3` derive from [EfficientAT](https://github.com/fschmid56/EfficientAT) and its pretrained AudioSet checkpoints.

	MIT License

	Copyright (c) 2022 Florian Schmid

	Permission is hereby granted, free of charge, to any person obtaining a copy
	of this software and associated documentation files (the "Software"), to deal
	in the Software without restriction, including without limitation the rights
	to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
	copies of the Software, and to permit persons to whom the Software is
	furnished to do so, subject to the following conditions:

	The above copyright notice and this permission notice shall be included in all
	copies or substantial portions of the Software.

	THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
	IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
	FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
	AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
	LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
	OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
	SOFTWARE.

## Firmware for the ESP32 family

The images in `src/rsed/resources/esp32s3` and `src/rsed/resources/standalone` include code from Espressif Systems, the TensorFlow authors and Google under the Apache License 2.0. Each folder has a `NOTICE.txt` with the components and the licence.

## Sample recordings

Each file in `src/rsed/resources/samples` is a 10-second mix of one sound and one background. These files keep the terms of their sources.

| File | Sound | Licence of the sound |
|---|---|---|
| `glass_break.mp3` | [027.wav](https://freesound.org/people/gevaroy/sounds/173618/) by gevaroy | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| `dog_bark.mp3` | [dog.wav](https://freesound.org/people/PHetish/sounds/398885/) by PHetish | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| `alarm.mp3` | [Bell better mic off axis2.wav](https://freesound.org/people/jameswrowles/sounds/323238/) by jameswrowles | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |

The backgrounds come from [SINS Node 1](https://zenodo.org/records/2546677) by KU Leuven and Vrije Universiteit Brussel. The record names CC BY 4.0 and includes a `license.pdf` with more conditions. Read both before you share these files. SINS asks you to cite this paper.

> Gert Dekkers, Steven Lauwereins, Bart Thoen, Mulu Weldegebreal Adhana, Henk Brouckxon, Toon van Waterschoot, Bart Vanrumste, Marian Verhelst, and Peter Karsmakers. "The SINS database for detection of daily activities in a home environment using an acoustic sensor network". Proceedings of the DCASE 2017 Workshop, pages 32 to 36, November 2017.

The sounds in `src/rsed/resources/demo` and `examples/detectors/fixtures` are generated tones.

## Datasets

The built-in detectors were trained, tuned or tested with the datasets below. RSED does not include them. Each one has its own terms.

- [AudioSet](https://research.google.com/audioset/download.html), which is also the source of the class names in `src/rsed/metadata/audioset_class_labels_indices.csv`
- [FSD50K](https://zenodo.org/records/4060432)
- [ESC-50](https://github.com/karolpiczak/ESC-50)
- [Dataset-AOB](https://zenodo.org/records/4319802)
- [SINS](https://zenodo.org/records/2546677)
- [CochlScene](https://zenodo.org/records/7080122)

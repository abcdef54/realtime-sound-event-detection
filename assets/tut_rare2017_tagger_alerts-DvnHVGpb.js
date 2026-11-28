var e=`Command: \`rsed context alerts --taggers mn02 mn04 --no-progress --workers 2 --max-windows 128 --max-rss-mb 3000\`

## Tagger-only detection, benchmark protocol (1 s windows, hop 0.5 s)

Thresholds per class from the background-only mixtures of rare-devtest (budget split equally over the three classes), fixed on rare-evaltest. Events = detected events / all events (alert episode starting in a window overlapping the event). FA/h = alert episodes per hour of background-only audio. Clip-level accuracy / precision / F1: event mixture TP if detected, background-only mixture FP if it has any alert. Mapping: babycry [23]; glassbreak [441, 442, 443, 469, 470]; gunshot [427, 428, 429, 430, 431].

| tagger | budget (dev) | events | recall | recall <=1 s | FA/h | accuracy | precision | F1 | babycry | glassbreak | gunshot | median delay |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| mn02 | 3/h | 278/750 | 37.1% | 24.7% | 3.36 | 67.1% | 93.0% | 0.530 | 158/250 | 103/250 | 17/250 | 0.88 s |
| mn02 | 6/h | 326/750 | 43.5% | 30.8% | 7.20 | 69.3% | 90.1% | 0.586 | 186/250 | 116/250 | 24/250 | 0.83 s |
| mn02 | 12/h | 375/750 | 50.0% | 37.9% | 23.68 | 69.1% | 81.0% | 0.618 | 197/250 | 142/250 | 36/250 | 0.79 s |
| mn04 | 3/h | 231/750 | 30.8% | 21.3% | 3.84 | 64.1% | 92.0% | 0.462 | 106/250 | 70/250 | 55/250 | 0.81 s |
| mn04 | 6/h | 373/750 | 49.7% | 37.1% | 9.12 | 71.3% | 87.6% | 0.634 | 224/250 | 83/250 | 66/250 | 0.75 s |
| mn04 | 12/h | 398/750 | 53.1% | 41.9% | 13.92 | 71.7% | 84.5% | 0.652 | 226/250 | 102/250 | 70/250 | 0.65 s |
`;export{e as t};
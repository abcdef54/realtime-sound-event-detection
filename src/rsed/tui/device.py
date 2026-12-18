"""Separate measured inference deadlines from accuracy and transport timing."""


def verdict(device, perf, tr):
    if device == "PC":
        return tr("PC · ESP32 not measured")
    if device != "ESP32":
        return device
    hop, peak = perf.get("hop_ms"), perf.get("max_step_ms")
    if not hop or peak is None:
        return tr("ESP32 · no deadline measurement")
    status = tr("Within hop") if peak <= hop else tr("Over hop")
    text = f"ESP32 · {status} · {peak:.2f}/{hop:g} ms"
    if "tensor_arena_bytes" in perf:
        text += f" · arena {perf['tensor_arena_bytes']/1024:.1f} KiB"
    if "output_errors" in perf:
        text += f" · {tr('INT8 differences')} {int(perf['output_errors'])}"
    return text


def board_details(info, tr):
    lines = []
    if info.get("standalone") == "1":
        windows = info.get("windows", "?")
        if "previous_windows" in info:
            windows = f"{info['previous_windows']} → {windows}"
        lines.extend([info.get("model_id", "?") + " · " + tr("Local audio loop · flash"),
                      tr("Windows {n} · Above threshold {hits}", n=windows, hits=info.get("hits", "?")),
                      tr("Longest step {ms:.2f} ms · Hop {hop:.2f} ms",
                         ms=int(info.get("peak_us", 0))/1000, hop=int(info.get("hop_us", 0))/1000)])
    for label, used, total in (("Tensor arena used", "arena", "arena_reserved"),
                               ("Internal heap free", "internal_free", "internal_total"),
                               ("PSRAM free", "psram_free", "psram_total")):
        if str(info.get(used, "")).isdigit():
            value = f"{int(info[used])/1024:,.1f}"
            if str(info.get(total, "")).isdigit():
                value += f" / {int(info[total])/1024:,.1f}"
            lines.append(f"{tr(label):<24}{value} KiB")
    for key, label in (("sites", "Profiles"), ("hazards", "Sounds")):
        if info.get(key):
            lines.append(tr(label) + " · " + ", ".join(info[key]))
    for key in ("model_sha256", "bundle_sha256"):
        if info.get(key):
            lines.append(key + " · " + info[key])
    return lines


def waveform_hint(info, tr):
    if info.get("standalone") == "1":
        return tr("The board loops its saved audio. Page 5 checks progress. USB datasets require Waveform v1.")
    if info.get("waveform") == "1":
        return tr("Waveform v1 detected. Use page 4 to measure INT8 on ESP32.")
    if info.get("detector"):
        return tr("Last check · {name} only runs its built-in model. Run this INT8 on PC or use a board with Waveform v1.",
                  name=info["detector"])
    return tr("Try this INT8 on PC first. ESP32 needs Waveform v1 firmware to receive custom models. Strix cannot load them.")

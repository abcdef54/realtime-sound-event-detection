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

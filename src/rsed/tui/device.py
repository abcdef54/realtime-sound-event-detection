"""Separate measured inference deadlines from accuracy and transport timing."""


def chip_name(chip):
    return chip.upper().replace("ESP32", "ESP32-").rstrip("-")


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


def running(info):
    minutes = int(info["uptime_s"]) // 60
    return f"{minutes // 60} h {minutes % 60} min"


# Why the board started last. The firmware sends the key.
RESTARTS = {
    "power": "Power on or reset button", "watchdog": "Watchdog. The firmware had stopped.", "crash": "Firmware error",
    "voltage": "Low supply voltage", "usb": "USB", "software": "Software", "other": "Unknown",
}


def board_details(info, tr):
    lines = []
    if info.get("standalone") == "1":
        lines.append(info.get("chip", "ESP32").upper())
        windows = info.get("windows", "?")
        if "previous_windows" in info:
            windows = f"{info['previous_windows']} → {windows}"
        lines.extend([info.get("model_id", "?") + " · " + tr("Local audio loop · flash"),
                      tr("Windows {n} · Above threshold {hits}", n=windows, hits=info.get("hits", "?")),
                      tr("Longest step {ms:.2f} ms · Hop {hop:.2f} ms",
                         ms=int(info.get("peak_us", 0))/1000, hop=int(info.get("hop_us", 0))/1000)])
    if "mic" in info:
        state = {"none": "Not set up", "error": "Cannot start. Check the pins."}.get(info["mic"], info["mic"].upper())
        lines.append(f"{tr('ESP32 microphone'):<24}{tr(state)}")
        lines.append(f"{tr('Alerts not read yet'):<24}{info.get('events', '0')}")
        if info.get("mic_dropped", "0") != "0" or info.get("mic_overflows", "0") != "0":
            lines.append(f"{tr('Lost audio'):<24}{info.get('mic_dropped')} s · {info.get('mic_overflows')}")
    if "wifi" in info:
        from ..reallife.board_wifi import STATES
        lines.append(f"{'Wi-Fi':<24}{tr(STATES[info['wifi']])}")
    if "mqtt" in info:
        from ..reallife.board_mqtt import STATES as MQTT_STATES
        lines.append(f"{'MQTT':<24}{tr(MQTT_STATES[info['mqtt']])}")
    if "restart" in info:
        lines.append(f"{tr('Last start'):<24}{tr(RESTARTS.get(info['restart'], info['restart']))}")
        lines.append(f"{tr('Running for'):<24}{running(info)}")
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


def waveform_hint(info, tr, doc=None):
    from ..adapters.waveform_board import installed
    name = info.get("model_id") or info.get("detector")
    if info.get("standalone") == "1":
        if doc and not installed(doc, info):
            return tr("ESP32 runs {name}. Flash the selected model on page 8.", name=name)
        if info.get("usb_invoke") == "1":
            return tr("ESP32 runs {name}. Ready for USB tests and offline use.", name=name)
        return tr("Update the ESP32 on page 8 to enable USB testing.")
    if info.get("waveform") == "1":
        return tr("Waveform v1 detected. Use page 4 to measure INT8 on ESP32.")
    if name:
        return tr("ESP32 runs {name}. Flash the selected model on page 8.", name=name)
    return tr("Check ESP32 on page 5 or flash your model on page 8.")

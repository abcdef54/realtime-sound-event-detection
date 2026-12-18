"""Flash tests use synthetic bytes and a simulated serial transport."""
import hashlib
import json
import struct

import pytest

from rsed.deployment import flash


def test_backup_roundtrip_and_tampering(tmp_path, monkeypatch):
    esptool = pytest.importorskip("esptool")
    monkeypatch.setenv("RSED_HOME", str(tmp_path))
    data = bytes(2**20)
    board = dict(chip="esp32s3", size=len(data), mac="00:11:22:33:44:55", revision=2, octal=True)
    monkeypatch.setattr(esptool, "read_flash", lambda *a, **kw: data)
    monkeypatch.setattr(flash, "matches", lambda *a: True)
    folder = flash.snapshot(None, board, lambda _: None)
    assert flash.load_backup(folder)[1] == data
    (folder / "flash.bin").write_bytes(data[:-1] + b"x")
    with pytest.raises(ValueError, match="checksum"):
        flash.load_backup(folder)

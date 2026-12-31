# Back up, restore or erase the board

[Documentation](../README.md) › Part 4. ESP32-S3 › Page 4 of 6 · [Tiếng Việt](../../vi/4-esp32/4-backup-restore-erase.md)

## Back up the firmware

On page **5**, select **Back up firmware**. The board restarts, and RSED copies the whole flash to the computer and compares the copy with the board. This takes about 90 seconds for a 16 MB board.

Backups are in `RSED/firmware-backups` in your home folder. If an identical copy exists, RSED reuses it.

> **Warning**
> A backup can contain private data from the old firmware, such as the passwords of the Wi-Fi network and the MQTT server. Do not put it in Git and do not share it.

## Restore old firmware

On page **5**, select **Backups and restore**.

![List of firmware backups on the computer](../../images/en/esp32-backups.png)

1. Choose a backup by name and time. **This board** means that the backup belongs to the connected board.
2. Press **Enter** to restore it.
3. **Delete** deletes the copy on the computer. The board does not change.

![Confirmation to restore firmware](../../images/en/esp32-restore.png)

1. Check the name of the detector, the time and the port.
2. Select **Restore firmware**.

You can only restore a backup to the board that it came from. If you use a USB adapter, the list does not mark your board, so compare the MAC address.

RSED checks that the backup belongs to the board and writes only the app. If the bootloader, the partition table or the saved settings changed after the backup, RSED asks before it returns the whole flash. After the write, RSED compares the whole flash with the backup.

You can restore any backup of the board, even after you installed several other detectors. If the board does not start afterwards, hold **BOOT** while you connect it and restore again.

## Erase the board

Use this step to start from zero. On page **5**, select **Erase board**.

![Confirmation to erase the whole flash](../../images/en/esp32-erase.png)

1. This removes the bootloader, the app, the detector and the microphone settings.
2. Select **Erase board** to confirm.

To use an ESP32-S3 again, [install a built-in detector](2-install-a-detector.md), which brings the bootloader. For the chips that have [no built-in detector](1-prepare-the-board.md#check-your-board), the app has no bootloader. Back them up before you erase them.

---

**Previous:** [Add a microphone to the board](3-board-microphone.md) · **Next:** [Control the board with commands](5-board-commands.md)

# Capturing the ZENGGE app's BLE traffic

No sniffer hardware is needed — Android can log all Bluetooth traffic itself.

1. **Phone choice.** Most Android phones (Xiaomi, Samsung, Pixel…) put the HCI log into a bug report.
   **Huawei/Honor do not** (the log goes to a protected folder) — use another phone.
2. Enable *Developer options* → **Bluetooth HCI snoop log = Enabled**, then toggle Bluetooth off/on.
3. Enable USB or wireless debugging and connect with `adb`.
4. Open ZENGGE, connect to the controller and perform the actions slowly (5+ s apart).
   Write down the order and time of each action.
5. Pull the log:
   ```bash
   adb bugreport br.zip
   unzip -l br.zip | grep btsnoop        # FS/data/misc/bluetooth/logs/btsnoop_hci_*.log
   ```
   If `adb` says the report could not be copied, wait until the file on the phone stops growing and
   `adb pull` it from `/data/user_de/0/com.android.shell/files/bugreports/`.
6. List what the app wrote to the controller:
   ```bash
   tshark -r btsnoop_hci_*.log -Y "btatt.opcode==0x52" -T fields -e frame.time_epoch -e btatt.value
   ```
   Note: the timestamps in Android's btsnoop file are local time stored as UTC.

Tip: with `adb shell input tap` and `uiautomator dump` you can let a script walk through every scene
in the app and log the tap times, then match them to the writes.

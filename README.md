# Zengge "BT SPI LED Controller" (IOTBT…) — BLE protocol and scenes

Reverse-engineered BLE protocol for the cheap USB-powered **Zengge "BT SPI LED Controller"**
(pixel / "symphony" controller, `PIXEL QTY < 2048`, QR model `ZJ_YBCUAS_HCQ2_1K`),
controlled by the **ZENGGE** Android/iOS app (`com.zengge.blev2`).

It advertises as `IOTBTxxxx` (e.g. `IOTBTD82`) with service data / manufacturer id `0x5A00`.
Existing integrations (e.g. [LEDnetWF BLE](https://github.com/8none1/lednetwf_ble)) can switch it on/off,
but its effects did not work. This repo documents the commands the official app actually sends,
captured from the app's Bluetooth HCI log, and ships all **46 built-in scenes** of the app.

Everything here was verified on a real device (December 2026).

> **Home Assistant users:** scene support for these controllers is already in
> [LEDnetWF BLE](https://github.com/8none1/lednetwf_ble) **2.0.1-beta** pre-releases
> (`build_iotbt_segment_effect_command`, same 46 scenes). Install the latest beta instead of patching.

## What's here

| Path | What |
|---|---|
| `scenes.json` | All 46 scenes from the ZENGGE app ("Life", "Landscape", "Festival", "Feeling" tabs): raw payload + decoded effect id, speed, direction and color palette |
| `tools/zengge_spi.py` | Small CLI (Python + [bleak](https://github.com/hbldh/bleak)) to power on/off and play scenes |
| `docs/capture.md` | How to capture the app's BLE traffic yourself (Android HCI snoop log + `adb bugreport` + `tshark`) |

## GATT

| | UUID |
|---|---|
| Service | `0000ffff-0000-1000-8000-00805f9b34fb` |
| Write (without response) | `0000ff01-0000-1000-8000-00805f9b34fb` |
| Notify (state / replies) | `0000ff02-0000-1000-8000-00805f9b34fb` |

## Packet framing

Every command is wrapped in an 8-byte header:

```
00 [seq] 80 00 [len_hi] [len_lo] [len+1] [cmd] [payload…]
```

- `seq` — incrementing sequence number (1…255)
- `len` — payload length
- `cmd` — `0x0B` for control commands (scenes, power), `0x0A` for queries

The device answers on `FF02` with a JSON blob, e.g.
`04 [seq] 80 00 00 4D 4E 0C {"code":0,"payload":"EA8101…"}`.
`code: 0` means the command was accepted.

## Commands

### Power (cmd `0x0B`, last byte is a checksum = sum of the previous bytes & 0xFF)

```
ON : 3B 23 00 00 00 00 00 00 00 32 00 00 90
OFF: 3B 24 00 00 00 00 00 00 00 32 00 00 91
```

### Scene / effect (cmd `0x0B`, **no checksum**)

```
E1 01 00 [bri] [effect] [dir] 01 64 [speed] 00  A1 00 00 00  [n]  n × (A1 [hs_hi] [hs_lo] [val])
```

| Field | Meaning |
|---|---|
| `bri` | brightness, 1–100 |
| `effect` | built-in animation id (seen: 0x01–0x16, 0x65, 0x66) |
| `dir` | direction / variant (0, 1, 2) |
| `speed` | 1–100 (the app's speed slider) |
| `A1 00 00 00` | background color (off) |
| `n` | number of palette colors |
| `hs` | `(hue << 7) \| saturation`, big-endian, hue 0–359, saturation 0–100 |
| `val` | color brightness 0–100 |

Example — scene "Party" (вечеринка): effect 3, 5 colors:

```
E1 01 00 64 03 00 01 64 50 00 A1 00 00 00 05 A1 0C 64 64 A1 1E 64 64 A1 5A 64 64 A1 6C E4 64 A1 96 64 64
```

The **effect id alone is not the scene**: a scene is the effect + its palette. Replaying the exact
payloads from `scenes.json` reproduces the app's scenes; you can change `bri` (byte 3) and `speed` (byte 8).

### Per-pixel color (cmd `0x0B`, no checksum) — observed, not fully decoded

The color picker sends one color per point (20 points in the captures):

```
E1 03 00 14 00 00 14  20 × (A1 [hs_hi] [hs_lo] [val])
```

### Startup exchange sent by the app (not required for scenes)

```
cmd 0x07: 22 22
cmd 0x0B: 10 14 1A 0C 01 12 1E 18 02 00 0F A4      (time sync)
cmd 0x0A: EA 81                                   (state query)
```

### Commands that do **not** work on this controller

Tried and ignored by the device: `38 id speed bri cs`, `61 id speed 0F cs`, `61 id16 speed 0F cs`,
`E0 02 …` (IOTBT), `E1 09 …` and `E5 02 …` (found in the app code, used by other models).

## Using the CLI

```bash
pip install bleak
python tools/zengge_spi.py AA:BB:CC:DD:EE:FF on
python tools/zengge_spi.py AA:BB:CC:DD:EE:FF scene "вечеринка" --speed 70 --bri 80
python tools/zengge_spi.py AA:BB:CC:DD:EE:FF list
```

## Home Assistant

Use [LEDnetWF BLE](https://github.com/8none1/lednetwf_ble) 2.0.1-beta or newer — it sends exactly these
`E1 01` scene payloads (see upstream issues #83 and #97). The stable 2.0.0 sends a different layout
and the device ignores it.

## Credits / disclaimer

Protocol captured from the device's own BLE traffic for interoperability. Not affiliated with Zengge.
Scene names are the app's Russian names (as shown on the test phone).

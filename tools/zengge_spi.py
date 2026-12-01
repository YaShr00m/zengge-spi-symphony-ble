#!/usr/bin/env python3
"""Control a Zengge "BT SPI LED Controller" (IOTBT…) over BLE.

Usage:
  zengge_spi.py MAC on|off
  zengge_spi.py MAC list
  zengge_spi.py MAC scene NAME_OR_INDEX [--speed 1-100] [--bri 1-100]
"""
import argparse
import asyncio
import json
import pathlib
import sys

from bleak import BleakClient

WRITE = "0000ff01-0000-1000-8000-00805f9b34fb"
NOTIFY = "0000ff02-0000-1000-8000-00805f9b34fb"
SCENES = json.loads((pathlib.Path(__file__).resolve().parent.parent / "scenes.json").read_text(encoding="utf-8"))


class Frame:
    def __init__(self):
        self.seq = 0

    def wrap(self, payload: bytes, cmd: int = 0x0B) -> bytes:
        self.seq = self.seq % 255 + 1
        n = len(payload)
        return bytes([0x00, self.seq, 0x80, 0x00, (n >> 8) & 0xFF, n & 0xFF, (n + 1) & 0xFF, cmd]) + payload


def with_checksum(p: list[int]) -> bytes:
    return bytes(p + [sum(p) & 0xFF])


def power(on: bool) -> bytes:
    return with_checksum([0x3B, 0x23 if on else 0x24, 0, 0, 0, 0, 0, 0, 0, 0x32, 0, 0])


def scene(item: dict, speed: int | None, bri: int | None) -> bytes:
    p = bytearray.fromhex(item["payload_hex"])
    if bri is not None:
        p[3] = max(1, min(100, bri))
    if speed is not None:
        p[8] = max(1, min(100, speed))
    return bytes(p)


def find_scene(key: str) -> dict:
    if key.isdigit():
        return SCENES[int(key) - 1]
    for s in SCENES:
        if s["name_ru"].lower() == key.lower():
            return s
    sys.exit(f"unknown scene: {key} (try 'list')")


async def run(args):
    if args.cmd == "list":
        for i, s in enumerate(SCENES, 1):
            print(f"{i:2d}  {s['category_ru']:10s} {s['name_ru']}")
        return
    if args.cmd in ("on", "off"):
        payload = power(args.cmd == "on")
    else:
        payload = scene(find_scene(args.name), args.speed, args.bri)
    frame = Frame()
    async with BleakClient(args.mac, timeout=25) as c:
        replies = []
        await c.start_notify(NOTIFY, lambda _, d: replies.append(d))
        await c.write_gatt_char(WRITE, frame.wrap(payload), response=False)
        await asyncio.sleep(1.5)
        print("accepted" if replies else "sent (no reply)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mac")
    ap.add_argument("cmd", choices=["on", "off", "list", "scene"])
    ap.add_argument("name", nargs="?")
    ap.add_argument("--speed", type=int)
    ap.add_argument("--bri", type=int)
    args = ap.parse_args()
    if args.cmd == "scene" and not args.name:
        ap.error("scene needs a name or index")
    asyncio.run(run(args))


if __name__ == "__main__":
    main()

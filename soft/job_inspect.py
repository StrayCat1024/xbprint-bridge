#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""job_inspect.py — 拆解一个 PCL3GUI 作业：列出命令骨架、还原光栅、导出 PNG 预览。

用法:
  python job_inspect.py job.prn                 # 骨架 + 统计
  python job_inspect.py job.prn --png out.png   # 还原位图并导出（黑白，1=有墨）
  python job_inspect.py job.prn --max 40        # 只列前 40 条命令

支持：mode 0（不压缩）、mode 2（PackBits）、mode 9（差量，按 hpcups 位格式）。
遇到不认识的压缩（比如真驱动用的那种），会明确告诉你"解不了"，而不是瞎猜。
"""
from __future__ import annotations

import argparse
import sys

ESC = 0x1B


def _read_vli(payload, i):
    total = 0
    while i < len(payload):
        b = payload[i]
        i += 1
        total += b
        if b != 255:
            break
    return total, i


def unpackbits(payload: bytes, width: int):
    out = bytearray()
    i = 0
    while i < len(payload) and len(out) < width:
        n = payload[i]
        i += 1
        if n >= 0x80:
            cnt = 257 - n
            if i >= len(payload):
                return None
            out += bytes([payload[i]]) * cnt
            i += 1
        else:
            cnt = n + 1
            out += payload[i:i + cnt]
            i += cnt
    return bytes(out[:width])


def decode_mode9(payload: bytes, seed: bytes):
    row = bytearray(seed)
    pos = 0
    i = 0
    try:
        while i < len(payload):
            cmd = payload[i]
            i += 1
            if cmd & 0x80:
                roff = (cmd >> 5) & 0x03
                cnt = cmd & 0x1F
                if roff == 3:
                    v, i = _read_vli(payload, i); off = 3 + v
                else:
                    off = roff
                if cnt == 31:
                    v, i = _read_vli(payload, i); count = 33 + v
                else:
                    count = cnt + 2
                val = payload[i]; i += 1
                pos += off
                if pos + count > len(row):
                    return None
                row[pos:pos + count] = bytes([val]) * count
                pos += count
            else:
                roff = (cmd >> 3) & 0x0F
                cnt = cmd & 0x07
                if roff == 15:
                    v, i = _read_vli(payload, i); off = 15 + v
                else:
                    off = roff
                if cnt == 7:
                    v, i = _read_vli(payload, i); count = 8 + v
                else:
                    count = cnt + 1
                pos += off
                if pos + count > len(row):
                    return None
                row[pos:pos + count] = payload[i:i + count]
                i += count
                pos += count
    except IndexError:
        return None
    return bytes(row)


def parse(data: bytes):
    """→ (events, rows, meta)。events 是 (kind, text, payload)。"""
    events = []
    rows = []
    mode = None
    width = None
    seed = None
    i = 0
    n = len(data)
    while i < n:
        if data[i] != ESC:
            j = i
            while j < n and data[j] != ESC:
                j += 1
            chunk = data[i:j]
            events.append(("DATA", "%d raw bytes" % len(chunk), b""))
            i = j
            continue
        if i + 1 >= n:
            break
        c = data[i + 1]
        if bytes([c]) in (b"*", b"&", b"o", b"%"):
            k = i + 2
            sub = data[k] if k < n else 0
            k += 1
            num = bytearray()
            if k < n and data[k] == 0x2D:
                num.append(data[k]); k += 1
            while k < n and 0x30 <= data[k] <= 0x39:
                num.append(data[k]); k += 1
            letter = data[k] if k < n else 0
            k += 1
            val = int(num) if num and bytes(num) != b"-" else 0
            payload = b""
            if val > 0 and letter in (0x57, 0x56):
                payload = data[k:k + val]
                k += val
            text = (bytes([c, sub]) + bytes(num) + bytes([letter])).decode("latin1")
            events.append(("CMD", text, payload))
            # 跟踪光栅参数
            if c == 0x2A and sub == ord("b") and letter == ord("M"):
                mode = val
            elif c == 0x2A and sub == ord("r") and letter == ord("S"):
                width = val
                seed = bytes((val + 7) // 8)
            elif c == 0x2A and sub == ord("b") and letter in (0x57, 0x56):
                wb = (width + 7) // 8 if width else 603
                if mode == 2:
                    r = unpackbits(payload, wb)
                elif mode == 0:
                    r = payload[:wb]
                elif mode == 9:
                    r = decode_mode9(payload, seed or bytes(wb)) if payload else None
                else:
                    r = None
                if r is not None:
                    if mode == 9:
                        seed = r
                    rows.append(r)
                else:
                    rows.append(None)
            i = k
            continue
        events.append(("ESC", "ESC %c" % c, b""))
        i += 2
    return events, rows, {"mode": mode, "width": width}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--png")
    ap.add_argument("--max", type=int, default=60)
    args = ap.parse_args(argv)

    data = open(args.file, "rb").read()
    events, rows, meta = parse(data)
    print("文件: %s  %d 字节" % (args.file, len(data)))
    print("光栅宽: %s 点   压缩方式: %s   行数: %d" %
          (meta["width"], meta["mode"], len(rows)))
    bad = sum(1 for r in rows if r is None)
    if bad:
        print("!! 有 %d 行解不开（压缩格式可能不是 0/2/9，需要真机实测）" % bad)
    print("-" * 62)
    cnt = 0
    for kind, text, payload in events:
        if kind == "CMD" and text.startswith("*b") and text.endswith("W"):
            continue           # 行数据太多，单独统计
        print("%-4s %s" % (kind, text))
        cnt += 1
        if cnt >= args.max:
            print("…")
            break
    if args.png and rows and bad == 0:
        from PIL import Image
        w = meta["width"] or 4821
        h = len(rows)
        img = Image.new("L", (w, h), 255)
        px = img.load()
        for y, row in enumerate(rows):
            for xb, b in enumerate(row):
                if not b:
                    continue
                for bit in range(8):
                    if b & (0x80 >> bit):
                        x = xb * 8 + bit
                        if x < w:
                            px[x, y] = 0
        img.save(args.png)
        print("已导出预览 %s (%dx%d)" % (args.png, w, h))
    return 0


if __name__ == "__main__":
    sys.exit(main())
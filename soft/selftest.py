#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""selftest.py — 编码器自检（不需要打印机）。

验证：
  1. packbits (mode 2) 编解码闭环；
  2. mode 9 差量编码闭环（用同一套位格式写解码器）；
  3. 生成的作业能被自己的解析器读回，行数/位图与原始一致；
  4. 页面头结构与真机黄金作业 driver_page.prn 的关键命令一致。
"""
from __future__ import annotations

import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcl3gui as P

ESC = 0x1B


def unpackbits(payload: bytes, width: int) -> bytes:
    out = bytearray()
    i = 0
    while i < len(payload) and len(out) < width:
        n = payload[i]
        i += 1
        if n >= 0x80:
            cnt = 257 - n
            val = payload[i]
            i += 1
            out += bytes([val]) * cnt
        else:
            cnt = n + 1
            out += payload[i:i + cnt]
            i += cnt
    return bytes(out[:width])


def _read_vli(payload, i):
    total = 0
    while i < len(payload):
        b = payload[i]
        i += 1
        total += b
        if b != 255:
            break
    return total, i


def decode_mode9(payload: bytes, seed: bytes) -> bytes:
    row = bytearray(seed)
    pos = 0
    i = 0
    while i < len(payload):
        cmd = payload[i]
        i += 1
        if cmd & 0x80:                      # 重复替换
            roff = (cmd >> 5) & 0x03
            cnt = cmd & 0x1F
            if roff == 3:
                v, i = _read_vli(payload, i)
                off = 3 + v
            else:
                off = roff
            if cnt == 31:
                v, i = _read_vli(payload, i)
                count = 33 + v
            else:
                count = cnt + 2
            val = payload[i]
            i += 1
            pos += off
            assert pos + count <= len(row), "重复替换越界"
            row[pos:pos + count] = bytes([val]) * count
            pos += count
        else:                               # 普通替换
            roff = (cmd >> 3) & 0x0F
            cnt = cmd & 0x07
            if roff == 15:
                v, i = _read_vli(payload, i)
                off = 15 + v
            else:
                off = roff
            if cnt == 7:
                v, i = _read_vli(payload, i)
                count = 8 + v
            else:
                count = cnt + 1
            pos += off
            assert pos + count <= len(row), "普通替换越界"
            row[pos:pos + count] = payload[i:i + count]
            i += count
            pos += count
    return bytes(row)


def parse_job(data: bytes):
    """把作业拆成 [(command, payload)] 便于检查。"""
    events = []
    i = 0
    n = len(data)
    while i < n:
        if data[i] != ESC:
            j = i
            while j < n and data[j] != ESC:
                j += 1
            events.append((b"RAW", data[i:j]))
            i = j
            continue
        if i + 1 >= n:
            break
        c = data[i + 1]
        if bytes([c]) in (b"*", b"&", b"o", b"%"):   # ESC <参数类> ...
            k = i + 2
            sub = data[k] if k < n else 0
            k += 1
            num = bytearray()
            if k < n and data[k] == 0x2D:             # '-'
                num.append(data[k]); k += 1
            while k < n and (0x30 <= data[k] <= 0x39):
                num.append(data[k])
                k += 1
            letter = data[k] if k < n else 0
            k += 1
            val = int(num) if num and bytes(num) != b"-" else 0
            cmd = bytes([c, sub]) + bytes(num) + bytes([letter])
            if val > 0 and letter in (0x57, 0x56):    # W/V 带负载
                events.append((cmd, data[k:k + val]))
                k += val
            else:
                events.append((cmd, b""))
            i = k
            continue
        events.append((bytes([c]), b""))
        i += 2
    return events


def test_packbits():
    random.seed(7)
    for trial in range(200):
        w = 603
        row = bytes(random.choice([0x00, 0xFF, 0xAA, 0x0F, 0x55]) for _ in range(w))
        if trial % 3 == 0:
            row = bytes(w)
        if trial % 3 == 1:
            row = b"\xff" * w
        enc = P.packbits_mode2(row)
        dec = unpackbits(enc, w)
        assert dec == row, "packbits 闭环失败 trial=%d" % trial
    print("  [ok] mode 2 packbits 闭环 200 轮")


def test_mode9():
    random.seed(11)
    seed = bytes(603)
    for trial in range(60):
        rows = []
        cur = bytearray(603)
        for k in range(30):
            if trial % 4 == 0:
                pass
            else:
                for _ in range(random.randint(0, 6)):
                    x = random.randrange(603)
                    n = min(random.randint(1, 8), 603 - x)
                    cur[x:x + n] = bytes(
                        random.choice([0x00, 0xFF, 0x3C, 0x81]) for _ in range(n))
            rows.append(bytes(cur))
        enc = P.mode9_encode_rows(rows, 603)
        prev = bytes(603)
        for r, e in zip(rows, enc):
            dec = decode_mode9(e, prev) if e else prev
            assert dec == r, "mode9 闭环失败 trial=%d" % trial
            prev = dec
    print("  [ok] mode 9 差量闭环 60 组")


def test_job_roundtrip():
    rows, meta = P.text_rows("自检 SELFTEST 0123", font_pt=10)
    # 截一段非空行（text_rows 返回整页高度）
    nz = [i for i, r in enumerate(rows) if any(r)]
    assert nz, "文本渲染出来是空白"
    page = P.page_bytes(rows, mode=2)
    data = P.job_bytes([page])
    ev = parse_job(data)
    raster = [(c, p) for c, p in ev if c.startswith(b"*b") and c.endswith(b"W")]
    got = [unpackbits(p, 603) for c, p in raster]
    body = rows[nz[0]:nz[-1] + 1]
    assert len(got) == len(body), "行数不符 %d != %d" % (len(got), len(body))
    for a, b in zip(got, body):
        assert a == b, "行内容不符"
    print("  [ok] 作业往返: %d 行, 作业 %d 字节" % (len(got), len(data)))


def test_golden_structure():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "driver_page.prn")
    if not os.path.exists(path):
        print("  [skip] 没有黄金作业")
        return
    with open(path, "rb") as f:
        golden = f.read()
    ev = parse_job(golden)
    kinds = [c for c, _ in ev]
    stars = [c for c in kinds if c.startswith(b"*")]
    print("  [ok] 黄金作业: %d 字节, %d 个事件, 光栅行 %d" %
          (len(golden), len(ev), sum(1 for c in stars if c.endswith(b"W"))))
    # 我们生成的页面头应当也包含这些关键命令
    page = P.page_bytes([bytes(603) for _ in range(3)], mode=2, crd_format=2)
    mine = [c for c, _ in parse_job(page)]
    for need in [b"&l0S", b"&l1H", b"*o5W", b"&l26A", b"&u600D", b"*t600R", b"*r4821S",
                 b"*g8W", b"*r1A", b"*b2M", b"*b0S", b"*rC"]:
        assert any(c.startswith(need) for c in mine), "生成页缺命令 %s" % need
    # CRD format 6 必须与真机抓到的 12 字节载荷逐字节一致
    page6 = P.page_bytes([bytes(603) for _ in range(3)], mode=2, crd_format=6)
    g6 = [p for c, p in parse_job(page6) if c.startswith(b"*g12W")]
    assert g6 and g6[0] == bytes.fromhex("0607000102580258 0a012001".replace(" ", "")), \
        "CRD format6 载荷与真机不一致: %s" % (g6[0].hex() if g6 else "无")
    print("  [ok] 页面头命令齐全，CRD format6 与真机抓包一致")


if __name__ == "__main__":
    print("编码器自检")
    test_packbits()
    test_mode9()
    test_job_roundtrip()
    test_golden_structure()
    print("全部通过")
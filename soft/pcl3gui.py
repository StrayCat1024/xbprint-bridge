#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pcl3gui.py — HP PCL3GUI 作业生成器（纯标准库 + 可选 Pillow 渲染）

设计目标
  * 把"页面内容"编码成 HP DeskJet 2300 系列（2380）能直接吃的 PCL3GUI 字节流；
  * 压缩方式、CRD 格式都可切换，方便在真机上一格格试出可用的组合；
  * 不依赖任何 HP 驱动。

命令序（依据 hpcups Pcl3Gui::StartPage + 真机抓包 driver_page.prn 校正）
  作业: ESC E  UEL  @PJL ... ENTER LANGUAGE=PCL3GUI  ESC E
  页面: ESC&l0S ESC&l1H ESC*o5W 0D 03 00 xx xx ESC*o0M ESC&l26A ESC&l0M
        ESC&u600D ESC*t600R ESC*r<w>S  <CRD>  ESC&l-2H ESC*r1A
        ESC*b<mode>M ESC*b0S ESC*p<top>Y
        [ESC*b<skip>Y] ESC*b<len>W ... ESC*rC FF
  结束: ESC E  UEL

坐标约定
  rows 是"每行 width_bytes 字节、1 = 有墨"的列表，宽度由 ESC*r<n>S 决定。
"""
from __future__ import annotations

import os
import sys

ESC = b"\x1b"
UEL = b"\x1b%-12345X"
RESET = b"\x1bE"
FF = b"\x0c"

# PCL5 纸张代码
PAPER = {"A4": 26, "LETTER": 2, "A5": 25, "A6": 24, "B5": 45, "LEGAL": 3}
PAPER_MM = {"A4": (210.0, 297.0), "LETTER": (215.9, 279.4), "A5": (148.0, 210.0),
            "A6": (105.0, 148.0), "B5": (176.0, 250.0), "LEGAL": (215.9, 355.6)}

# PCL3GUI 光栅可打印区域（600dpi, A4）：宽度 4821 点 = 204.1mm（与真机抓包一致）
A4_600_WIDTH = 4821
A4_600_HEIGHT = 7016


# --------------------------------------------------------------------------
# 压缩
# --------------------------------------------------------------------------
def packbits_mode2(row: bytes) -> bytes:
    """PCL Mode 2（TIFF/PackBits 变体）。

    重复串: 首字节 0x81..0xFF 表示重复 (257-首字节) 次，后跟 1 个字节值
    字面串: 首字节 0x00..0x7F 表示后跟 (首字节+1) 个原始字节
    （之前写成 256-首字节，多重复 1 个字节，每行都变长一点，打印出来就是字越往右越飘）
    """
    out = bytearray()
    n = len(row)
    i = 0
    while i < n:
        # 重复串
        if i + 1 < n and row[i] == row[i + 1]:
            run = 1
            while i + run < n and run < 127 and row[i + run] == row[i]:
                run += 1
            if run >= 2:
                out.append((257 - run) & 0xFF)
                out.append(row[i])
                i += run
                continue
        # 字面串
        start = i
        lit = 0
        while i < n and lit < 128:
            if i + 1 < n and row[i] == row[i + 1]:
                break
            lit += 1
            i += 1
        if lit == 0:            # 理论上到不了这里，兜底
            lit = 1
            i += 1
        out.append(lit - 1)
        out += row[start:start + lit]
    return bytes(out)


def _vli(value: int) -> bytes:
    """hpcups 风格的可变长度整数：255 表示"继续"，末字节 <255 结束。"""
    out = bytearray()
    while value:
        step = min(value, 255)
        out.append(step)
        value -= step
        if value == 0 and step == 255:
            out.append(0)       # 以 255 结尾时补一个 0 作为终止符
    if not out:
        out.append(0)
    return bytes(out)


def mode9_encode_rows(rows, width_bytes: int) -> list[bytes]:
    """Mode 9（相对种子行的差量压缩）。返回每行压缩后的载荷（空 bytes = 与上一行相同）。

    命令字（x86 位序，对应 hpcups Mode9.cpp 的 bitf0/bitf1）：
      普通替换  type=0: bit7=0, bits6..3=相对偏移(0..14, 15=扩展), bits2..0=替换字节数-1(7=扩展)
      重复替换  type=1: bit7=1, bits6..5=相对偏移(0..2, 3=扩展),  bits4..0=重复次数-2(31=扩展)
    扩展值：偏移 = 上限 + VLI；替换字节数 = 上限+1 + VLI。
    """
    seed = bytearray(width_bytes)
    out_rows = []
    for row in rows:
        row = bytes(row)
        # 找第一个 / 最后一个差异
        first = -1
        last = -1
        for i in range(width_bytes):
            if row[i] != seed[i]:
                if first < 0:
                    first = i
                last = i
        if first < 0:
            out_rows.append(b"")
            continue
        # 判断整段是否都是一个字节（用重复替换更省）
        seg = row[first:last + 1]
        payload = bytearray()
        if len(seg) >= 2 and seg.count(seg[0]) == len(seg):
            off, cnt = first, len(seg)
            cfield = cnt - 2 if cnt <= 32 else 31
            roff = off if off <= 2 else 3
            payload.append(0x80 | (roff << 5) | cfield)
            if roff == 3:
                payload += _vli(off - 3)
            if cnt > 32:
                payload += _vli(cnt - 33)
            payload.append(seg[0])
        else:
            off, cnt = first, len(seg)
            cfield = cnt - 1
            if off > 14:
                cmd = (0x0F << 3) | (cfield if cfield < 7 else 7)
                payload.append(cmd)
                payload += _vli(off - 15)
            else:
                cmd = (off << 3) | (cfield if cfield < 7 else 7)
                payload.append(cmd)
            if cfield >= 7:
                payload += _vli(cnt - 8)
            payload += seg
        out_rows.append(bytes(payload))
        seed[first:last + 1] = seg
    return out_rows


def encode_raster_mode2(rows) -> bytes:
    out = bytearray()
    for row in rows:
        if not row or not any(row):
            # 全空行也用 mode2 发（2 字节），保持行数与页面一致
            pass
        payload = packbits_mode2(bytes(row))
        out += b"\x1b*b" + str(len(payload)).encode() + b"W" + payload
    return bytes(out)


def encode_raster_mode0(rows) -> bytes:
    out = bytearray()
    for row in rows:
        payload = bytes(row)
        out += b"\x1b*b" + str(len(payload)).encode() + b"W" + payload
    return bytes(out)


def encode_raster_mode9(rows, width_bytes: int) -> bytes:
    out = bytearray()
    for payload in mode9_encode_rows(rows, width_bytes):
        out += b"\x1b*b" + str(len(payload)).encode() + b"W" + payload
    return bytes(out)


# --------------------------------------------------------------------------
# 页面 / 作业
# --------------------------------------------------------------------------
def crd(format_: int, dpi: int = 600, planes: int = 1) -> bytes:
    """Configure Raster Data。

    format 2 = PCL5 标准逐平面描述（hpcups 用这个）：
        02 <planes> [resX(2) resY(2) levels(2)] * planes
    format 6 = Windows 驱动实际发出的 12 字节版本（单色 600dpi）：
        06 07 00 01 0000 0000 0A 01 20 01
    """
    if format_ == 2:
        payload = bytearray([0x02, planes])
        for _ in range(planes):
            payload += dpi.to_bytes(2, "big") + dpi.to_bytes(2, "big")
            payload += (2).to_bytes(2, "big")     # 1bit/像素 → levels = 2
    elif format_ == 6:
        if dpi != 600:
            raise ValueError("CRD format6 只按 600dpi 实测过")
        payload = bytes([0x06, 0x07, 0x00, 0x01,
                         0x02, 0x58, 0x02, 0x58, 0x0A, 0x01, 0x20, 0x01])
    else:
        raise ValueError("CRD format 只支持 2 / 6")
    return b"\x1b*g" + str(len(payload)).encode() + b"W" + payload


def page_bytes(rows, width_dots: int = A4_600_WIDTH, paper: str = "A4",
               dpi: int = 600, mode: int = 2, crd_format: int = 2,
               top_margin_rows: int = 0, skip_blank: bool = True,
               media_subtype: int = 0x0000, quality: int = 0) -> bytes:
    """把一页 rows 编成页面字节（不含作业头）。"""
    width_bytes = (width_dots + 7) // 8
    rows = [bytes(r) for r in rows]
    if skip_blank:
        first = 0
        while first < len(rows) and not any(rows[first]):
            first += 1
        last = len(rows)
        while last > first and not any(rows[last - 1]):
            last -= 1
        top_margin_rows += first
        rows = rows[first:last]

    out = bytearray()
    out += b"\x1b&l0S"                                   # 单面
    out += b"\x1b&l1H"                                   # 进纸来源 1
    out += b"\x1b*o5W\x0d\x03\x00" + media_subtype.to_bytes(2, "big")
    out += b"\x1b*o" + str(quality).encode() + b"M"
    out += b"\x1b&l" + str(PAPER[paper.upper()]).encode() + b"A"
    out += b"\x1b&l0M"                                   # 介质类型 0
    out += b"\x1b&u" + str(dpi).encode() + b"D"
    out += b"\x1b*t" + str(dpi).encode() + b"R"
    out += b"\x1b*r" + str(width_dots).encode() + b"S"
    out += crd(crd_format, dpi)
    out += b"\x1b&l-2H"                                  # 介质预加载
    out += b"\x1b*r1A"                                   # 进入光栅
    out += b"\x1b*b" + str(mode).encode() + b"M"         # 压缩方式
    out += b"\x1b*b0S"                                   # 种子行清零
    if top_margin_rows > 0:
        out += b"\x1b*p" + str(top_margin_rows).encode() + b"Y"

    if mode == 2:
        out += encode_raster_mode2(rows)
    elif mode == 0:
        out += encode_raster_mode0(rows)
    elif mode == 9:
        out += encode_raster_mode9(rows, width_bytes)
    else:
        raise ValueError("mode 只支持 0 / 2 / 9")

    out += b"\x1b*rC" + FF
    return bytes(out)


def job_bytes(pages, job_name: str = "xb print", user: str = "xb",
              leading_zeros: int = 0) -> bytes:
    """作业头 + 若干页面 + 收尾。"""
    out = bytearray()
    if leading_zeros:
        out += b"\x00" * leading_zeros
    out += RESET + UEL
    out += b"@PJL SET STRINGCODESET=UTF8\n"
    out += b'@PJL JOB NAME="' + job_name.encode("utf-8", "replace") + b'"\n'
    out += b'@PJL SET JOB NAME="' + job_name.encode("utf-8", "replace") + b'"\n'
    out += b'@PJL COMMENT="xb pcl3gui bridge"\n'
    out += b'@PJL SET USERNAME="' + user.encode("utf-8", "replace") + b'"\n'
    out += b"@PJL ENTER LANGUAGE=PCL3GUI\n"
    out += RESET
    for p in pages:
        out += p
    out += RESET + UEL
    return bytes(out)


# --------------------------------------------------------------------------
# 渲染（需要 Pillow；缺失时只用内置 8x8 字模的 ASCII 回退）
# --------------------------------------------------------------------------
def _pil():
    try:
        from PIL import Image, ImageDraw, ImageFont
        return Image, ImageDraw, ImageFont
    except Exception as e:      # pragma: no cover
        raise RuntimeError("需要 Pillow 才能渲染文字/图片: %s" % e)


FONT_CANDIDATES = [
    r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\msyhl.ttc",
    r"C:\Windows\Fonts\simhei.ttf", r"C:\Windows\Fonts\simsun.ttc",
    r"C:\Windows\Fonts\consola.ttf", r"C:\Windows\Fonts\arial.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
]


def find_font(prefer=None):
    Image, _, _ = _pil()
    for p in ([prefer] if prefer else []) + FONT_CANDIDATES:
        if p and os.path.exists(p):
            return p
    return None


def _wrap_lines(text, font, max_px, draw):
    """按像素宽度折行；中文按字断行，西文尽量按空格断行。"""
    lines = []
    for raw in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        if not raw:
            lines.append("")
            continue
        cur = ""
        for ch in raw:
            trial = cur + ch
            try:
                w = draw.textlength(trial, font=font)
            except Exception:
                w = len(trial) * font.size * 0.6
            if w > max_px and cur:
                if ch == " " or ch.isascii() and ch.isalnum():
                    cut = cur.rfind(" ")
                    if cut > 0 and len(cur) - cut < 24:
                        lines.append(cur[:cut])
                        cur = cur[cut + 1:] + ch
                        continue
                lines.append(cur)
                cur = "" if ch == " " else ch
            else:
                cur = trial
        lines.append(cur)
    return lines


def text_pages(text: str, dpi: int = 600, width_dots: int = A4_600_WIDTH,
               height_dots: int = A4_600_HEIGHT, margin_mm: float = 12.0,
               font_pt: float = 10.0, font_path: str = None,
               line_spacing: float = 1.5, max_pages: int = 30):
    """把文本按页渲染成 [rows, ...]（1 = 有墨），超长自动分页。返回 (pages, meta)。"""
    Image, ImageDraw, ImageFont = _pil()
    px_per_mm = dpi / 25.4
    margin = int(margin_mm * px_per_mm)
    max_w = width_dots - 2 * margin
    fpath = font_path or find_font()
    fsize = max(8, int(font_pt / 72.0 * dpi))
    if fpath:
        font = ImageFont.truetype(fpath, fsize)
    else:                       # 极端回退
        font = ImageFont.load_default()

    probe = Image.new("1", (width_dots, 8), 1)
    lines = _wrap_lines(text, font, max_w, ImageDraw.Draw(probe))
    ascent, descent = font.getmetrics() if hasattr(font, "getmetrics") else (fsize, fsize // 4)
    line_h = max(1, int((ascent + descent) * line_spacing))
    per_page = max(1, (height_dots - 2 * margin) // line_h)
    total = max(1, min(max_pages, (len(lines) + per_page - 1) // per_page))

    pages = []
    for p in range(total):
        img = Image.new("1", (width_dots, height_dots), 1)
        draw = ImageDraw.Draw(img)
        y = margin
        for ln in lines[p * per_page:(p + 1) * per_page]:
            draw.text((margin, y), ln, font=font, fill=0)
            y += line_h
        pages.append(image_to_rows(img))
    meta = {"lines": len(lines), "per_page": per_page, "line_h": line_h,
            "font": fpath or "default", "px": fsize, "pages": total}
    return pages, meta


def text_rows(text: str, dpi: int = 600, width_dots: int = A4_600_WIDTH,
              height_dots: int = A4_600_HEIGHT, margin_mm: float = 12.0,
              font_pt: float = 10.0, font_path: str = None,
              line_spacing: float = 1.5):
    """单页版本（兼容旧调用）。返回 (rows, meta)。"""
    pages, meta = text_pages(text, dpi, width_dots, height_dots, margin_mm,
                             font_pt, font_path, line_spacing)
    return pages[0], meta


def image_to_rows(img) -> list[bytes]:
    """PIL 图像 → 1-bit 行列表（1 = 有墨）。图像里黑色(0)视为有墨。"""
    img = img.convert("1")
    w, h = img.size
    stride = (w + 7) // 8
    px = img.load()
    rows = []
    for y in range(h):
        row = bytearray(stride)
        for x in range(w):
            if px[x, y] == 0:
                row[x >> 3] |= 0x80 >> (x & 7)
        rows.append(bytes(row))
    return rows


def image_rows(path: str, dpi: int = 600, width_dots: int = A4_600_WIDTH,
               height_dots: int = A4_600_HEIGHT, margin_mm: float = 10.0,
               dither: bool = True, fit: str = "fit"):
    """图片 → 1-bit 行列表。

    fit="fit"  整张塞进版心，不变形，水平垂直都居中（默认）
    fit="fill" 铺满整页：按短边放大，超出部分裁掉（照片不留白）
    fit="top"  靠上（老行为）
    """
    if fit not in ("fit", "fill", "top"):
        raise ValueError("fit 只支持 fit / fill / top")
    Image, _, _ = _pil()
    src = Image.open(path)
    if src.mode in ("RGBA", "LA", "P"):
        src = src.convert("RGBA")
        bg = Image.new("RGBA", src.size, (255, 255, 255, 255))
        src = Image.alpha_composite(bg, src)
    src = src.convert("L")
    px_per_mm = dpi / 25.4
    margin = int(margin_mm * px_per_mm)
    max_w = width_dots - 2 * margin
    max_h = height_dots - 2 * margin
    if fit == "fill":
        scale = max(max_w / src.width, max_h / src.height)
        nw, nh = max(1, int(src.width * scale)), max(1, int(src.height * scale))
        src = src.resize((nw, nh), Image.LANCZOS)
        left = max(0, (nw - max_w) // 2)
        top = max(0, (nh - max_h) // 2)
        src = src.crop((left, top, left + max_w, top + max_h))
        nw, nh = src.size
        x = (width_dots - nw) // 2
        y = (height_dots - nh) // 2
    else:
        scale = min(max_w / src.width, max_h / src.height)
        nw, nh = max(1, int(src.width * scale)), max(1, int(src.height * scale))
        src = src.resize((nw, nh), Image.LANCZOS)
        x = (width_dots - nw) // 2
        y = margin if fit == "top" else (height_dots - nh) // 2
    if dither:
        src = src.convert("1")                       # Floyd–Steinberg
    else:
        src = src.point(lambda v: 0 if v < 160 else 255, "1")
    canvas = Image.new("1", (width_dots, height_dots), 1)
    canvas.paste(src, (x, y))
    return image_to_rows(canvas), {"w": nw, "h": nh}


# --------------------------------------------------------------------------
# 彩色（实验）：PCL5 "simple color" —— 3 个平面 C/M/Y，每平面 1 bit
# --------------------------------------------------------------------------
def image_color_planes(path: str, dpi: int = 600, width_dots: int = A4_600_WIDTH,
                       height_dots: int = A4_600_HEIGHT, margin_mm: float = 10.0,
                       fit: str = "fit", dither: bool = True):
    """图片 → 3 个 1-bit 平面（C, M, Y；1 = 该色上墨）。"""
    Image, _, _ = _pil()
    src = Image.open(path).convert("RGB")
    px_per_mm = dpi / 25.4
    margin = int(margin_mm * px_per_mm)
    max_w = width_dots - 2 * margin
    max_h = height_dots - 2 * margin
    if fit == "fill":
        scale = max(max_w / src.width, max_h / src.height)
    else:
        scale = min(max_w / src.width, max_h / src.height)
    nw, nh = max(1, int(src.width * scale)), max(1, int(src.height * scale))
    src = src.resize((nw, nh), Image.LANCZOS)
    if fit == "fill":
        left = max(0, (nw - max_w) // 2)
        top = max(0, (nh - max_h) // 2)
        src = src.crop((left, top, left + max_w, top + max_h))
        nw, nh = src.size
        x, y = (width_dots - nw) // 2, (height_dots - nh) // 2
    else:
        x, y = (width_dots - nw) // 2, margin if fit == "top" else (height_dots - nh) // 2
    canvas = Image.new("RGB", (width_dots, height_dots), (255, 255, 255))
    canvas.paste(src, (x, y))
    planes = []
    for ch in (0, 1, 2):          # R→C, G→M, B→Y
        band = canvas.split()[ch]
        ink = band.point(lambda v: 255 - v)          # 墨量
        if dither:
            one = ink.convert("1")
        else:
            one = ink.point(lambda v: 0 if v > 96 else 255, "1")
        planes.append(image_to_rows(one))
    return planes, {"w": nw, "h": nh, "x": x, "y": y}


def page_bytes_color(planes, width_dots: int = A4_600_WIDTH, paper: str = "A4",
                     dpi: int = 600, mode: int = 2, crd_format: int = 2,
                     media_subtype: int = 0x0000, quality: int = 0) -> bytes:
    """彩色页面：CRD format 2 三平面（C/M/Y 各 1bit）。

    行数据按 hpcups Pcl3Gui 的做法：一行里前 n-1 个平面用 `ESC*b#V`（按平面续传），
    最后一个平面用 `ESC*b#W`（收行）。只发 V 不发 W 的话打印机会一直攒着不落墨，
    结果就是"白纸吐出来"。
    """
    if crd_format != 2:
        raise ValueError("彩色只支持 CRD format 2（多平面）")
    width_bytes = (width_dots + 7) // 8
    h = len(planes[0])
    top = 0
    while top < h and not any(any(r) for p in planes for r in p[top:top + 1]):
        top += 1
    bottom = h
    while bottom > top and not any(any(r) for p in planes for r in p[bottom - 1:bottom]):
        bottom -= 1
    out = bytearray()
    out += b"\x1b&l0S"
    out += b"\x1b&l1H"
    out += b"\x1b*o5W\x0d\x03\x00" + media_subtype.to_bytes(2, "big")
    out += b"\x1b*o" + str(quality).encode() + b"M"
    out += b"\x1b&l" + str(PAPER[paper.upper()]).encode() + b"A"
    out += b"\x1b&l0M"
    out += b"\x1b&u" + str(dpi).encode() + b"D"
    out += b"\x1b*t" + str(dpi).encode() + b"R"
    out += b"\x1b*r" + str(width_dots).encode() + b"S"
    out += crd(crd_format, dpi, planes=3)
    out += b"\x1b&l-2H"
    out += b"\x1b*b" + str(mode).encode() + b"M"
    out += b"\x1b*b0S"
    if top:
        out += b"\x1b*p" + str(top).encode() + b"Y"
    pack = {0: lambda r: bytes(r),
            2: lambda r: packbits_mode2(bytes(r)),
            9: None}[mode]
    if pack is None:
        raise ValueError("彩色暂不支持 mode 9")
    last = len(planes) - 1
    for y in range(top, bottom):
        for i, pl in enumerate(planes):
            payload = pack(pl[y])
            cmd = b"W" if i == last else b"V"
            out += b"\x1b*b" + str(len(payload)).encode() + cmd + payload
    out += b"\x1b*rC" + FF
    return bytes(out)


# --------------------------------------------------------------------------
# 彩色（正式）：PCL3GUI2 RGB 光栅 + Bert 压缩
# --------------------------------------------------------------------------
def crd_rgb(dpi: int = 600, both: bool = True) -> bytes:
    """CRD format 6（hpcups Pcl3Gui2::configureRasterData 原样复刻）。

    both=True  -> crd_sequence_both（26 字节，2 个分量：K 平面 + RGB 平面）
                  06 1F 00 02 | resX resY | 09 00 01 01 | resX resY | 0A 01 20 01
    both=False -> crd_sequence_color（12 字节，只有 RGB 平面）
                  06 07 00 01 | resX resY | 0A 01 20 01

    HP 自己的驱动（hpcups）发彩色时用的是 both，并且每一行都先发一个
    ESC*b<n>V（黑平面，纯色图通常是 0 字节）再发 ESC*b<n>W（彩色平面）。
    """
    res = bytes([(dpi >> 8) & 0xFF, dpi & 0xFF]) * 2
    if both:
        payload = (bytes([0x06, 0x1F, 0x00, 0x02]) + res
                   + bytes([0x09, 0x00, 0x01, 0x01]) + res
                   + bytes([0x0A, 0x01, 0x20, 0x01]))
    else:
        payload = (bytes([0x06, 0x07, 0x00, 0x01]) + res
                   + bytes([0x0A, 0x01, 0x20, 0x01]))
    return b"\x1b*g" + str(len(payload)).encode() + b"W" + payload


def page_bytes_rgb(rows, width_dots: int = A4_600_WIDTH, paper: str = "A4",
                   dpi: int = 600, media_subtype: int = 0x0000,
                   quality: int = 0, both: bool = True) -> bytes:
    """彩色页面：每行 width_dots*3 字节 RGB（255=白），Bert 压缩逐行发。

    只发有内容的那一段，上边留白用 ESC*p<行数>Y 跳过。
    """
    import bert

    if not isinstance(rows, list):
        rows = list(rows)
    white = b"\xff" * (width_dots * 3)
    first = 0
    while first < len(rows) and rows[first] == white:
        first += 1
    last = len(rows)
    while last > first and rows[last - 1] == white:
        last -= 1

    out = bytearray()
    out += b"\x1b&l0H"                                   # 进纸来源（hpcups 顺序）
    out += b"\x1b&l0M"                                   # 介质类型
    out += b"\x1b&l" + str(PAPER[paper.upper()]).encode() + b"A"
    out += b"\x1b*o" + str(quality).encode() + b"M"
    out += b"\x1b*o5W\x0d\x03\x00" + media_subtype.to_bytes(2, "big")
    out += crd_rgb(dpi, both=both)
    out += b"\x1b&u" + str(dpi).encode() + b"D"
    out += b"\x1b*t" + str(dpi).encode() + b"R"
    out += b"\x1b*r" + str(width_dots).encode() + b"S"
    out += b"\x1b*o5W\x0e\x0d\x00\x00\x01"            # speed mech end（hpcups 同款）
    out += b"\x1b&l-2H"
    out += b"\x1b*r1A"
    out += b"\x1b*p" + str(first).encode() + b"Y"

    seed = bytearray(b"\xff" * (width_dots * 3))
    for y in range(first, last):
        enc = bert.encode_row(bytearray(rows[y]), seed)
        seed = bytearray(rows[y])
        if both:
            out += b"\x1b*b0V"                            # 黑平面（空；彩色由打印机合成）
        out += b"\x1b*b" + str(len(enc)).encode() + b"W" + enc
    out += b"\x1b*rC" + FF
    return bytes(out)


def a4_dots(dpi: int = 600):
    """A4 在给定 dpi 下的光栅尺寸（宽 = 204.1mm 可打印宽度）。"""
    w = int(round(A4_600_WIDTH * dpi / 600.0))
    h = int(round(A4_600_HEIGHT * dpi / 600.0))
    return w, h


def image_rgb_rows(path: str, dpi: int = 300, width_dots: int = None,
                   height_dots: int = None, margin_mm: float = 10.0,
                   fit: str = "fit"):
    """图片 → 整页 RGB 行（彩色打印用，打印机自己做半色调）。"""
    Image, _, _ = _pil()
    if width_dots is None or height_dots is None:
        width_dots, height_dots = a4_dots(dpi)
    src = Image.open(path).convert("RGB")
    px_per_mm = dpi / 25.4
    margin = int(margin_mm * px_per_mm)
    max_w = width_dots - 2 * margin
    max_h = height_dots - 2 * margin
    if fit == "fill":
        scale = max(max_w / src.width, max_h / src.height)
    else:
        scale = min(max_w / src.width, max_h / src.height)
    nw, nh = max(1, int(src.width * scale)), max(1, int(src.height * scale))
    src = src.resize((nw, nh), Image.LANCZOS)
    if fit == "fill":
        left = max(0, (nw - max_w) // 2)
        top = max(0, (nh - max_h) // 2)
        src = src.crop((left, top, left + max_w, top + max_h))
        nw, nh = src.size
        x, y = (width_dots - nw) // 2, (height_dots - nh) // 2
    else:
        x, y = (width_dots - nw) // 2, margin if fit == "top" else (height_dots - nh) // 2
    canvas = Image.new("RGB", (width_dots, height_dots), (255, 255, 255))
    canvas.paste(src, (x, y))
    raw = canvas.tobytes()
    stride = width_dots * 3
    return [raw[i * stride:(i + 1) * stride] for i in range(height_dots)], {"w": nw, "h": nh, "x": x, "y": y}


def rgb_test_rows(width_dots: int = A4_600_WIDTH, height_dots: int = A4_600_HEIGHT,
                  dpi: int = 600):
    """彩色测试页：8 个色块 + 两行字，整页 RGB 行。"""
    Image, ImageDraw, ImageFont = _pil()
    img = Image.new("RGB", (width_dots, height_dots), (255, 255, 255))
    d = ImageDraw.Draw(img)
    colors = [(255, 0, 0), (0, 160, 0), (0, 0, 255), (0, 0, 0),
              (255, 255, 0), (0, 255, 255), (255, 0, 255), (255, 255, 255)]
    s = dpi / 600.0
    bw, bh = width_dots // 4, height_dots // 10
    for i, rgb in enumerate(colors):
        x0 = int((i % 4) * bw + 60 * s)
        y0 = int((i // 4) * bh + 260 * s)
        box = (x0, y0, int(x0 + bw - 120 * s), int(y0 + bh - 200 * s))
        d.rectangle(box, fill=rgb)
        if rgb == (255, 255, 255):
            d.rectangle(box, outline=(0, 0, 0), width=4)
    fpath = find_font()
    try:
        font = ImageFont.truetype(fpath, int(14 / 72.0 * dpi)) if fpath else ImageFont.load_default()
    except Exception:
        font = ImageFont.load_default()
    d.text((int(200 * s), int(120 * s)), "XB COLOR TEST  R G B", font=font, fill=(0, 0, 0))
    d.text((int(200 * s), int((260 + (height_dots // 10) * 2 - 140) * s)),
           "red green blue black / yellow cyan magenta white",
           font=font, fill=(0, 0, 0))
    raw = img.tobytes()
    stride = width_dots * 3
    return [raw[y * stride:(y + 1) * stride] for y in range(height_dots)]


def color_test_planes(width_dots: int = A4_600_WIDTH, height_dots: int = A4_600_HEIGHT,
                      dpi: int = 600):
    """彩色测试页：四条色块 + 文字区（每平面都画，验证平面顺序）。"""
    Image, ImageDraw, ImageFont = _pil()
    w, h = width_dots, height_dots
    C = Image.new("L", (w, h), 0)
    M = Image.new("L", (w, h), 0)
    Y = Image.new("L", (w, h), 0)
    colors = [((255, 0, 0), "C"), ((0, 160, 0), "M"), ((0, 0, 255), "Y"),
              ((0, 0, 0), "CMY"), ((255, 255, 0), "CM"), ((0, 255, 255), "MY"),
              ((255, 0, 255), "CY"), ((255, 255, 255), "none")]
    bw, bh = w // 4, h // 10
    for i, (rgb, name) in enumerate(colors):
        x0 = (i % 4) * bw + 40
        y0 = (i // 4) * bh + 200
        box = (x0, y0, x0 + bw - 80, y0 + bh - 160)
        for plane, ch in ((C, 0), (M, 1), (Y, 2)):
            ink = 255 - rgb[ch]
            ImageDraw.Draw(plane).rectangle(box, fill=ink)
    # 文字（黑）
    fpath = find_font()
    try:
        font = ImageFont.truetype(fpath, int(11 / 72.0 * dpi)) if fpath else ImageFont.load_default()
    except Exception:
        font = ImageFont.load_default()
    for plane in (C, M, Y):
        ImageDraw.Draw(plane).text((200, 120), "XB COLOR TEST  C M Y", font=font, fill=255)
    planes = []
    for plane in (C, M, Y):
        planes.append(image_to_rows(plane.convert("1")))
    return planes


# --------------------------------------------------------------------------
# 自检工具
# --------------------------------------------------------------------------
def crop_to_content(rows):
    """裁掉四周空白（按字节 8 像素取整），预览时内容才够大。"""
    if not rows:
        return rows
    top, bottom, left, right = -1, -1, None, -1
    for y, row in enumerate(rows):
        any_ink = False
        for xb, b in enumerate(row):
            if b:
                any_ink = True
                if left is None or xb < left:
                    left = xb
                if xb > right:
                    right = xb
        if any_ink:
            if top < 0:
                top = y
            bottom = y
    if top < 0 or left is None or right < left:
        return rows
    w = right - left + 1
    return [row[left:left + w] for row in rows[top:bottom + 1]]


def rows_to_image(rows, invert: bool = False):
    """行列表 → PIL 灰度图（1 = 有墨 = 黑）。"""
    Image, _, _ = _pil()
    h = len(rows)
    w = len(rows[0]) * 8 if h else 8
    img = Image.new("L", (w, h), 0 if invert else 255)
    px = img.load()
    for y, row in enumerate(rows):
        for xb, b in enumerate(row):
            if not b:
                continue
            for bit in range(8):
                if b & (0x80 >> bit):
                    x = xb * 8 + bit
                    if x < w:
                        px[x, y] = 255 if invert else 0
    return img


def rows_to_png(rows, path: str, invert: bool = False):
    """把行列表画成 PNG（预览/调试用）。"""
    rows_to_image(rows, invert).save(path)


if __name__ == "__main__":
    # 极简自检：生成一张测试页并打印统计
    rows, meta = text_rows("净印 PCL3GUI 自检\nHELLO 0123\n第二行中文测试",
                           font_pt=12.0)
    print("text meta", meta, "rows", len(rows))
    data = job_bytes([page_bytes(rows)])
    print("job bytes", len(data))
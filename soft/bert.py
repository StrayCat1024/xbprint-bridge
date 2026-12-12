# -*- coding: utf-8 -*-
"""HP "Bert" 彩色光栅压缩（PCL3GUI2 / hpcups Mode10）的 Python 实现。

命令行作业里彩色平面（CRD format 6，compr=0x0A，32bit/px）用的就是这个格式：
每行 RGB 三字节像素，相对上一行（种子行）做 RLE / 字面量编码。

这里同时给了编码器和解码器：解码器用来把真机抓到的 .prn 还原成图，
以便验证实现是否和打印机一致（encoder / decoder 必须能互相对上）。
"""

KWHITE = 0xFFFFFF


def _get(buf, i):
    o = i * 3
    return (buf[o] << 16) | (buf[o + 1] << 8) | buf[o + 2]


def _put(buf, i, pix):
    o = i * 3
    buf[o] = (pix >> 16) & 0xFF
    buf[o + 1] = (pix >> 8) & 0xFF
    buf[o + 2] = pix & 0xFF


def _short_delta(pix, seed):
    dr = ((pix >> 16) & 0xFF) - ((seed >> 16) & 0xFF)
    dg = ((pix >> 8) & 0xFF) - ((seed >> 8) & 0xFF)
    db = (pix & 0xFF) - (seed & 0xFF)
    if -16 <= dr <= 15 and -16 <= dg <= 15 and -32 <= db <= 30:
        return (((dr << 10) & 0x7C00) | ((dg << 5) & 0x03E0)
                | ((db >> 1) & 0x001F) | 0x8000)
    return 0


def _emit_pixel(out, pix, seed, shift=True):
    d = _short_delta(pix, seed)
    if d:
        out.append((d >> 8) & 0xFF)
        out.append(d & 0xFF)
    else:
        v = (pix >> 1) if shift else pix
        out.append((v >> 16) & 0xFF)
        out.append((v >> 8) & 0xFF)
        out.append(v & 0xFF)


def _put_vli(out, number):
    while True:
        v = min(number, 255)
        out.append(v)
        if v == number:
            if v == 255:
                out.append(0)
            return
        number -= v


def _get_vli(data, off):
    total = 0
    while True:
        b = data[off]
        off += 1
        total += b
        if b != 255:
            return total, off


def encode_row(cur, seed):
    """cur / seed 都是长度 3N 的 RGB bytearray；返回这一行的 Bert 载荷。

    命令尽量长（照片一行十几条命令就够）：打印机对「一行里命令条数太多」的页面
    会解错，照片上表现为大片蓝紫斑块。
      * seedCopy：和上一行相同的开头像素（>=3 个用 VLI 写个数）
      * RLE：连续相同颜色，长度不限（第 9 个起用续数值）
      * 字面量：连续的不重复像素，长度不限（第 8 个起每 255 个补一个续数值）
    """
    n = len(cur) // 3
    out = bytearray()
    pos = 0
    while pos < n:
        start = pos
        while pos < n and _get(seed, pos) == _get(cur, pos):
            pos += 1
        seed_copy = pos - start
        if pos >= n:
            break

        v = _get(cur, pos)
        run = 1
        while pos + run < n and _get(cur, pos + run) == v:
            run += 1
        if run >= 2:
            out.append(0x80 | (min(3, seed_copy) << 3) | min(7, run - 2))
            if seed_copy >= 3:
                _put_vli(out, seed_copy - 3)
            _emit_pixel(out, v, _get(seed, pos))
            if run - 2 >= 7:
                _put_vli(out, run - 9)
            pos += run
        else:
            lit_start = pos
            pos += 1
            while pos < n:
                if _get(cur, pos) == _get(seed, pos):
                    break
                if pos + 1 < n and _get(cur, pos) == _get(cur, pos + 1):
                    break
                pos += 1
            lit = pos - lit_start
            out.append(0x00 | (min(3, seed_copy) << 3) | min(7, lit - 1))
            if seed_copy >= 3:
                _put_vli(out, seed_copy - 3)
            for k in range(lit):
                _emit_pixel(out, _get(cur, lit_start + k), _get(seed, lit_start + k))
                up = k + 1
                if (up - 8) % 255 == 0:
                    out.append(min(255, lit - up))   # 单字节续数
    return bytes(out)


# ---------------------------------------------------------------- 解码（验证用）
def _se(v, bits):
    return v - (1 << bits) if v & (1 << (bits - 1)) else v


def _read_pixel(data, off, seed):
    v = (data[off] << 8) | data[off + 1]
    if v & 0x8000:
        dr = _se((v >> 10) & 0x1F, 5)
        dg = _se((v >> 5) & 0x1F, 5)
        db = _se(v & 0x1F, 5) << 1
        r = max(0, min(255, ((seed >> 16) & 0xFF) + dr))
        g = max(0, min(255, ((seed >> 8) & 0xFF) + dg))
        b = max(0, min(255, (seed & 0xFF) + db))
        return (r << 16) | (g << 8) | b, off + 2
    b0, b1, b2 = data[off], data[off + 1], data[off + 2]
    return ((b0 << 16) | (b1 << 8) | b2) << 1, off + 3


def decode_row(data, off, end, seed, n):
    """解一行（data[off:end] 是这一行的 `ESC*b<len>W` 载荷），返回 (RGB, 新偏移)。

    行尾剩下的像素按种子行处理（编码器不发这段）。
    """
    cur = bytearray(b"\xff" * (n * 3))
    cached = KWHITE
    pos = 0
    while off < end:
        cb = data[off]
        off += 1
        roff = (cb >> 3) & 3
        if roff == 3:
            seed_copy, off = _get_vli(data, off)
            seed_copy += 3
        else:
            seed_copy = roff
        for _ in range(seed_copy):
            if pos < n:
                _put(cur, pos, _get(seed, pos))
                pos += 1

        src = (cb >> 5) & 3
        cnt = cb & 7
        if (cb & 0x80) == 0:
            # 字面量：cmd / [seedCopy 的 VLI] / 像素…
            # 超过 8 个像素时，总量靠第 8、263… 个像素后面的续数字节给出：
            # 续数字节 = 当前 up 之后还剩多少像素（hpcups Mode10 的写法）
            count = cnt + 1
            up = 1
            if src != 0:
                if src == 1:
                    pix = _get(cur, pos - 1)
                elif src == 2:
                    pix = _get(seed, pos + 1) if pos + 1 < n else KWHITE
                else:
                    pix = cached
                if pos < n:
                    _put(cur, pos, pix)
                pos += 1
                up = 2
            while up <= count:
                pix, off = _read_pixel(data, off, _get(seed, pos))
                if up == 1:
                    cached = pix
                if pos < n:
                    _put(cur, pos, pix)
                pos += 1
                if ((up - 8) % 255) == 0:
                    count = up + data[off]
                    off += 1
                up += 1
        else:
            # RLE：cmd / [seedCopy 的 VLI] / [像素] / [总量 VLI]
            if src == 0:
                pix, off = _read_pixel(data, off, _get(seed, pos))
                cached = pix
            elif src == 1:
                pix = _get(cur, pos - 1)
            elif src == 2:
                pix = _get(seed, pos + 1) if pos + 1 < n else KWHITE
            else:
                pix = cached
            if cnt < 7:
                count = cnt + 2
            else:
                count, off = _get_vli(data, off)
                count += 9
            for _ in range(count):
                if pos < n:
                    _put(cur, pos, pix)
                    pos += 1
    while pos < n:
        _put(cur, pos, _get(seed, pos))
        pos += 1
    return cur, off
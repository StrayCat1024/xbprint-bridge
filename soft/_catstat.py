import sys
sys.path.insert(0, r"C:\Users\38110\Documents\deepseek_harness\xb\soft")
import pcl3gui, bert
w, h = pcl3gui.a4_dots(300)
page = open(r"C:\Users\38110\Documents\deepseek_harness\xb\out\cat_page.prn", "rb").read()
start = page.find(b"\x1b*r1A")
start = page.index(b"Y", start + 3) + 1
rows = []
i = start
while i < len(page):
    if page[i:i+3] != b"\x1b*b":
        break
    j = i + 3
    num = b""
    while page[j:j+1].isdigit():
        num += page[j:j+1]; j += 1
    cmd = page[j:j+1]; j += 1
    n = int(num) if num else 0
    if cmd == b"W":
        rows.append(page[j:j+n]); i = j + n
    elif cmd == b"V":
        i = j
    else:
        break

zero_delta = 0
delta_px = 0
lit_px = 0
seed_px = 0
for payload in rows:
    off = 0
    pos = 0
    end = len(payload)
    while off < end:
        cb = payload[off]; off += 1
        roff = (cb >> 3) & 3
        if roff == 3:
            sc, off = bert._get_vli(payload, off); sc += 3
        else:
            sc = roff
        seed_px += sc; pos += sc
        src = (cb >> 5) & 3
        cnt = cb & 7
        if (cb & 0x80) == 0:
            count = cnt + 1
            up = 1
            if src != 0:
                pos += 1; up = 2
            while up <= count:
                v = (payload[off] << 8) | payload[off+1]
                if v & 0x8000:
                    delta_px += 1
                    if v == 0x8000: zero_delta += 1
                    off += 2
                else:
                    lit_px += 1
                    off += 3
                pos += 1
                if ((up - 8) % 255) == 0:
                    count = up + payload[off]; off += 1
                up += 1
        else:
            if src == 0:
                v = (payload[off] << 8) | payload[off+1]
                if v & 0x8000:
                    delta_px += 1
                    if v == 0x8000: zero_delta += 1
                    off += 2
                else:
                    lit_px += 1; off += 3
            if cnt < 7:
                count = cnt + 2
            else:
                count = 9; off += 1
            pos += count
print("pixels seed", seed_px, "literal", lit_px, "delta", delta_px, "zero-delta", zero_delta)
print("zero-delta share of deltas", round(100.0*zero_delta/max(delta_px,1),1), "%")

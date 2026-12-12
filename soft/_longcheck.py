import sys
sys.path.insert(0, r"C:\Users\38110\Documents\deepseek_harness\xb\soft")
import pcl3gui, bert
w, h = pcl3gui.a4_dots(300)
rows, info = pcl3gui.image_rgb_rows(r"C:\Users\38110\.dsh\attachments\v1\objects\83\835e7640dcfbbbab2794a7081bca31f860f51926f8aaeb032254e73e0b812d59", dpi=300, width_dots=w, height_dots=h, fit="fit")
seed = bytearray(b"\xff" * (w * 3))
tot = 0
cmds = []
dec_seed = bytearray(b"\xff" * (w * 3))
maxd = 0
for y in range(len(rows)):
    row = bytearray(rows[y])
    enc = bert.encode_row(row, seed)
    seed = bytearray(row)
    tot += len(enc)
    # 数命令条数
    i = 0; c = 0
    while i < len(enc):
        cb = enc[i]; i += 1
        roff = (cb >> 3) & 3
        if roff == 3:
            _, i = bert._get_vli(enc, i)
        src = (cb >> 5) & 3
        cnt = cb & 7
        if cb & 0x80:
            if src == 0:
                v = (enc[i] << 8) | enc[i+1]; i += 2 if (v & 0x8000) else 3
            if cnt >= 7:
                _, i = bert._get_vli(enc, i)
        else:
            count = cnt + 1
            up = 1
            if src != 0:
                up = 2
            while up <= count:
                v = (enc[i] << 8) | enc[i+1]
                i += 2 if (v & 0x8000) else 3
                if (up - 8) % 255 == 0:
                    count = up + enc[i]; i += 1
                up += 1
        c += 1
    cmds.append(c)
    cur, _ = bert.decode_row(enc, 0, len(enc), dec_seed, w)
    for k in range(w*3):
        if cur[k] != rows[y][k]:
            maxd = max(maxd, abs(cur[k]-rows[y][k]))
    dec_seed = bytearray(cur)
print("page", tot, "MB", round(tot/1048576,2))
print("commands per row: avg", sum(cmds)//len(cmds), "max", max(cmds))
print("round-trip max delta", maxd)

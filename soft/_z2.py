from PIL import Image
im = Image.open(r"C:\Users\38110\.dsh\attachments\v1\objects\30\308f52f0e15faf7a1133511ba80d0ff587014d884b2e7072e2b3a29b7a4b67fc").convert("RGB")
box = (30, 520, 620, 1250)
reg = im.crop(box)
px = reg.load()
hits = []
for y in range(0, reg.height, 2):
    for x in range(0, reg.width, 2):
        r, g, b = px[x, y]
        if b - (r + g) / 2 > 25:
            hits.append((x + box[0], y + box[1], r, g, b))
print("blue-ish px", len(hits))
if hits:
    xs = [h[0] for h in hits]; ys = [h[1] for h in hits]
    print("bbox", min(xs), min(ys), max(xs), max(ys))
    cx = sum(xs) // len(xs); cy = sum(ys) // len(ys)
    print("center", cx, cy)
    print(im.crop((cx-60, cy-60, cx+60, cy+60)).resize((600,600), Image.NEAREST).save(r"C:\Users\38110\Documents\deepseek_harness\xb\out\zblue2.png"))

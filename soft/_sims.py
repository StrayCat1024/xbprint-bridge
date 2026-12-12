from PIL import Image
src = Image.open(r"C:\Users\38110\.dsh\attachments\v1\objects\83\835e7640dcfbbbab2794a7081bca31f860f51926f8aaeb032254e73e0b812d59").convert("RGB")
w = 480
h = int(src.height * w / src.width)
base = src.resize((w, h))

def save(img, name):
    img.save(r"C:\Users\38110\Documents\deepseek_harness\xb\out\sim_" + name + ".png")

def ch(img, fn):
    b = img.tobytes()
    out = bytearray(b)
    for i in range(0, len(b), 3):
        r, g, bl = b[i], b[i+1], b[i+2]
        nr, ng, nb = fn(r, g, bl)
        out[i], out[i+1], out[i+2] = nr, ng, nb
    return Image.frombytes("RGB", img.size, bytes(out))

save(ch(base, lambda r,g,b: (r, g, 255-b)), "binv")
save(ch(base, lambda r,g,b: (b, g, r)), "rbswap")
save(ch(base, lambda r,g,b: (255-r, 255-g, 255-b)), "cmy")
save(ch(base, lambda r,g,b: (255-r, 255-g, b)), "cmY")

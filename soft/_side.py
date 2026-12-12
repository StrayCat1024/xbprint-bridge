from PIL import Image
src = Image.open(r"C:\Users\38110\.dsh\attachments\v1\objects\83\835e7640dcfbbbab2794a7081bca31f860f51926f8aaeb032254e73e0b812d59").convert("RGB")
pr = Image.open(r"C:\Users\38110\.dsh\attachments\v1\objects\30\308f52f0e15faf7a1133511ba80d0ff587014d884b2e7072e2b3a29b7a4b67fc")
b = pr.crop((30, 520, 620, 1250))   # B 区域
h = 700
b = b.resize((int(b.width * h / b.height), h))
s = src.resize((int(src.width * h / src.height), h))
out = Image.new("RGB", (s.width + b.width + 10, h), (255, 255, 255))
out.paste(s, (0, 0))
out.paste(b, (s.width + 10, 0))
out.save(r"C:\Users\38110\Documents\deepseek_harness\xb\out\side.png")
print(out.size)

from PIL import Image
im = Image.open(r"C:\Users\38110\.dsh\attachments\v1\objects\83\835e7640dcfbbbab2794a7081bca31f860f51926f8aaeb032254e73e0b812d59").convert("RGB")
w = 900
h = int(im.height * w / im.width)
im.resize((w, h), Image.LANCZOS).save(r"C:\Users\38110\Documents\deepseek_harness\xb\soft\android\assets\diag_cat.jpg", quality=86)
print(w, h)

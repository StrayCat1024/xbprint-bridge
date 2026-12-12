from PIL import Image
im = Image.open(r"C:\Users\38110\.dsh\attachments\v1\objects\30\308f52f0e15faf7a1133511ba80d0ff587014d884b2e7072e2b3a29b7a4b67fc")
print(im.size)
im.crop((20, 500, 640, 1260)).save(r"C:\Users\38110\Documents\deepseek_harness\xb\out\diagB.png")
im.crop((600, 500, 1150, 1260)).save(r"C:\Users\38110\Documents\deepseek_harness\xb\out\diagC.png")
im.crop((0, 1300, 1376, 1950)).save(r"C:\Users\38110\Documents\deepseek_harness\xb\out\diagDEF.png")

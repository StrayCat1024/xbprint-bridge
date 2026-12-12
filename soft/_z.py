from PIL import Image
im = Image.open(r"C:\Users\38110\.dsh\attachments\v1\objects\30\308f52f0e15faf7a1133511ba80d0ff587014d884b2e7072e2b3a29b7a4b67fc")
im.crop((300, 950, 380, 1030)).resize((640, 640), Image.NEAREST).save(r"C:\Users\38110\Documents\deepseek_harness\xb\out\zblue.png")
im.crop((120, 620, 200, 700)).resize((640, 640), Image.NEAREST).save(r"C:\Users\38110\Documents\deepseek_harness\xb\out\zfur.png")
print(im.getpixel((340, 990)), im.getpixel((160, 660)))

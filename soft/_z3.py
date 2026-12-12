from PIL import Image
im = Image.open(r"C:\Users\38110\.dsh\attachments\v1\objects\30\308f52f0e15faf7a1133511ba80d0ff587014d884b2e7072e2b3a29b7a4b67fc").convert("RGB")
for xy in [(150,950),(200,1000),(250,1050),(120,880),(300,1080),(420,700),(520,620),(560,760)]:
    print(xy, im.getpixel(xy))
im.crop((100, 880, 400, 1120)).resize((900, 720), Image.LANCZOS).save(r"C:\Users\38110\Documents\deepseek_harness\xb\out\zpatch.png")

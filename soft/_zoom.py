from PIL import Image
im = Image.open(r"C:\Users\38110\.dsh\attachments\v1\objects\d9\d9b1ed9f9ce25c1bfe0362cd289e06cbad76205267cc3633a8233fdefd3aa586")
im.crop((900, 500, 1060, 660)).resize((640, 640), Image.NEAREST).save(r"C:\Users\38110\Documents\deepseek_harness\xb\out\zoom1.png")
im.crop((1350, 400, 1510, 560)).resize((640, 640), Image.NEAREST).save(r"C:\Users\38110\Documents\deepseek_harness\xb\out\zoom2.png")
print("ok")

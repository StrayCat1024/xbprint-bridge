from PIL import Image
im = Image.open(r"C:\Users\38110\.dsh\attachments\v1\objects\d9\d9b1ed9f9ce25c1bfe0362cd289e06cbad76205267cc3633a8233fdefd3aa586")
print(im.size)
im.resize((1520, 686)).save(r"C:\Users\38110\Documents\deepseek_harness\xb\out\print_all.png")
# 中间那张整页
im.crop((470, 0, 1330, 1376)).save(r"C:\Users\38110\Documents\deepseek_harness\xb\out\print_cat_full.png")
# 右边那张整页
im.crop((1280, 0, 2100, 1376)).save(r"C:\Users\38110\Documents\deepseek_harness\xb\out\print_bld_full.png")

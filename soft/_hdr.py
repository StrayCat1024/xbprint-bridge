import binascii
for path in [r"C:\Users\38110\Documents\deepseek_harness\xb\out\cmp\ref.prn",
             r"C:\Users\38110\Documents\deepseek_harness\xb\soft\out\t_photo.prn",
             r"C:\Users\38110\Documents\deepseek_harness\xb\out\cat_page.prn"]:
    d = open(path, "rb").read(260)
    print("==", path.split("\\")[-1], len(open(path,"rb").read()))
    print(repr(d))
    print()

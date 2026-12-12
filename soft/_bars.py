from PIL import Image
im = Image.open(r"C:\Users\38110\.dsh\attachments\v1\objects\d9\d9b1ed9f9ce25c1bfe0362cd289e06cbad76205267cc3633a8233fdefd3aa586")
# 左边那张测试页的色带区（原图坐标）
im.crop((0, 330, 620, 620)).resize((1240, 580)).save(r"C:\Users\38110\Documents\deepseek_harness\xb\out\bars.png")
# 取第三条色带中间偏多的采样点
for xy in [(60, 470), (100, 470), (200, 480), (60, 520), (200, 545)]:
    print(xy, im.getpixel(xy))

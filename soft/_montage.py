
from PIL import Image
ims = [Image.open(r"C:\Users\38110\Documents\deepseek_harness\xb\soft\out\cap13\p%d.png" % i) for i in range(1,6)]
w = 900
out = Image.new("RGB", (w, sum(int(i.height*w/i.width) for i in ims)+40), (255,255,255))
y = 0
for i, im in enumerate(ims):
    h = int(im.height*w/im.width)
    out.paste(im.resize((w,h)), (0,y)); y += h + 8
out.save(r"C:\Users\38110\Documents\deepseek_harness\xb\soft\out\cap13\all.png")
print(out.size)

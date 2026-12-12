
from PIL import Image, ImageDraw
import numpy as np
PW, PH = 3508, 2300          # 横版内容坐标系
RW, RH = 2300, 3508          # 竖光栅
page = Image.new("RGB", (PW, PH), "white")
d = ImageDraw.Draw(page)
inset = int(12/25.4*300)
d.rectangle([inset, inset, PW-inset, PH-inset], outline="black", width=5)
for k in range(0, 40):
    x = inset + k*100
    if x > PW-inset: break
    h = 40 if k % 5 == 0 else 18
    d.line([x, inset, x, inset+h], fill="black", width=2)
    if k % 5 == 0: d.text((x+5, inset+45), str(k*100), fill="black")
d.text((inset+60, inset+150), "LANDSCAPE 横版", fill="black")
d.text((inset+60, 400), "TOP-LEFT 在这头", fill="black")
d.text((PW-inset-300, PH-inset-60), "BOTTOM-RIGHT 在这头", fill="black")
for (x,y) in [(inset,inset),(PW-inset-40,inset),(inset,PH-inset-40),(PW-inset-40,PH-inset-40)]:
    d.rectangle([x,y,x+40,y+40], fill="black")
page.save(r"C:\Users\38110\Documents\deepseek_harness\xb\out\land_page.png")

P = np.array(page)
R = P[::-1, :, :].transpose(1, 0, 2)     # raster[Y][X] = page[R-1-X][Y]
Image.fromarray(R).save(r"C:\Users\38110\Documents\deepseek_harness\xb\out\land_raster.png")
# 用户把纸逆时针转 90° 看
Image.fromarray(np.rot90(R, 1)).save(r"C:\Users\38110\Documents\deepseek_harness\xb\out\land_view_ccw.png")
print(R.shape)

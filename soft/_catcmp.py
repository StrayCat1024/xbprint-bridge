import sys
from PIL import Image
src = Image.open(r"C:\Users\38110\.dsh\attachments\v1\objects\83\835e7640dcfbbbab2794a7081bca31f860f51926f8aaeb032254e73e0b812d59").convert("RGB")
pr = Image.open(r"C:\Users\38110\.dsh\attachments\v1\objects\d9\d9b1ed9f9ce25c1bfe0362cd289e06cbad76205267cc3633a8233fdefd3aa586").convert("RGB")
def avg(im, box):
    r=im.crop(box).resize((32,32))
    px=list(r.getdata())
    n=len(px)
    return tuple(round(sum(p[i] for p in px)/n) for i in range(3))
print("src avg", avg(src,(0,0,src.width,src.height)))
print("print cat avg", avg(pr,(520,180,1240,1370)))
print("print wall avg", avg(pr,(560,200,700,320)))
print("print building avg", avg(pr,(1300,200,1980,1300)))
print("src wall-ish avg", avg(src,(0,0,400,300)))

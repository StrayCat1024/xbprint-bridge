
from PIL import Image, ImageDraw, ImageFont
im = Image.new("RGB", (1240, 1754), "white")
d = ImageDraw.Draw(im)
d.text((140, 200), "DIRECT 9100 TEST", font=ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 80), fill="black")
d.text((140, 340), "192.168.1.112:9100 -> PDF passthrough", font=ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 44), fill=(40,40,40))
d.rectangle([140, 500, 1100, 1400], outline=(180,180,180), width=4)
im.save("probe.pdf", "PDF", resolution=150.0)
print("ok")

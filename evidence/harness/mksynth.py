
import random, struct
random.seed(7)
W=2410
rows=[]
# random noise rows (worst case for literals)
for i in range(40):
    rows.append(bytes(random.getrandbits(8) for _ in range(W*3)))
# smooth gradient rows
for i in range(40):
    y=i
    b=bytearray()
    for x in range(W):
        b += bytes(((x*255)//W, (y*6)&255, 255-((x*255)//W)))
    rows.append(bytes(b))
# duplicated rows (all seed-copy)
for i in range(40):
    rows.append(rows[-1])
open(r'C:\Users\38110\Documents\deepseek_harness\xb\out\exact\synth.raw','wb').write(b''.join(rows))
print("rows",len(rows))

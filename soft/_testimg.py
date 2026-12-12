import sys, struct
w,h = int(sys.argv[1]), int(sys.argv[2])
out = bytearray()
for y in range(h):
    for x in range(w):
        if y < h//3:
            out += bytes((255,0,0)) if (x//40 + y//40) % 2 == 0 else bytes((255,255,255))
        elif y < 2*h//3:
            g = int(255*x/(w-1))
            out += bytes((g,g,g))
        else:
            out += bytes(((x*7)%256, (y*5)%256, (x*y)%256))
sys.stdout.buffer.write(out)

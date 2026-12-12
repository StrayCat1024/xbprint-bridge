d = open(r"C:\Users\38110\Documents\deepseek_harness\xb\out\cmp\ref.prn", "rb").read()
for key in [b"\x1b*g", b"\x1b&u", b"\x1b*t", b"\x1b*r", b"\x1b*o5W", b"\x1b&l"]:
    i = d.find(key)
    print(key, i)
i = d.find(b"\x1b*r1A")
print(repr(d[max(0,i-400):i+8]))

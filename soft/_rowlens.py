import sys
sys.path.insert(0, r"C:\Users\38110\Documents\deepseek_harness\xb\soft")

def rows_of(path):
    data = open(path, "rb").read()
    i = data.find(b"\x1b*r1A")
    i = data.index(b"Y", i + 3) + 1
    rows = []
    while i < len(data):
        if data[i:i+3] != b"\x1b*b":
            break
        j = i + 3
        num = b""
        while data[j:j+1].isdigit():
            num += data[j:j+1]; j += 1
        cmd = data[j:j+1]; j += 1
        n = int(num) if num else 0
        if cmd == b"W":
            rows.append(data[j:j+n]); i = j + n
        elif cmd == b"V":
            i = j
        else:
            break
    return rows

ours = [len(r) for r in rows_of(r"C:\Users\38110\Documents\deepseek_harness\xb\out\cmp2\java_page.prn")]
d = open(r"C:\Users\38110\Documents\deepseek_harness\xb\out\cmp2\m10_cat.bin", "rb").read()
i = 0; hp = []
while i < len(d):
    j = d.index(b"\n", i); n = int(d[i:j]); i = j + 1
    hp.append(n); i += n
for name, v in (("ours", ours), ("hpcups", hp)):
    v2 = sorted(v)
    print(name, "n", len(v), "avg", sum(v)//len(v), "max", v2[-1],
          "p95", v2[int(len(v2)*0.95)], "p99", v2[int(len(v2)*0.99)],
          "over2048", sum(1 for x in v if x > 2048), "over4096", sum(1 for x in v if x > 4096))

def rows_of(path):
    data = open(path, "rb").read()
    rows = []
    i = 0
    while i < len(data):
        j = data.index(b"\n", i)
        n = int(data[i:j]); i = j + 1
        rows.append(data[i:i+n]); i += n
    return rows
a = rows_of(r"C:\Users\38110\Documents\deepseek_harness\xb\out\cmp2\hp_java.bin")
b = rows_of(r"C:\Users\38110\Documents\deepseek_harness\xb\out\ab_m10.bin")
print(len(a), len(b), sum(len(x) for x in a), sum(len(x) for x in b))
bad = [k for k in range(min(len(a), len(b))) if a[k] != b[k]]
print("differing rows", len(bad), bad[:10])
if bad:
    k = bad[0]
    x, y = a[k], b[k]
    m = 0
    while m < min(len(x), len(y)) and x[m] == y[m]:
        m += 1
    print("row", k, "len ours", len(x), "ref", len(y), "first diff at", m)
    print("ours", x[max(0,m-8):m+16].hex(" "))
    print("ref ", y[max(0,m-8):m+16].hex(" "))

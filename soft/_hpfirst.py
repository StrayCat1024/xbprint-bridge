import os
D = r"C:\Users\38110\Documents\deepseek_harness\xb\out\cmp2"
def rows_of(path):
    data = open(path, "rb").read()
    rows = []
    i = 0
    while i < len(data):
        j = data.index(b"\n", i)
        n = int(data[i:j]); i = j + 1
        rows.append(data[i:i+n]); i += n
    return rows
a = rows_of(os.path.join(D, "hp_java.bin"))[461]
b = rows_of(os.path.join(D, "m10_cat.bin"))[461]
print("ours0", a[:16].hex(" "))
print("ref 0", b[:16].hex(" "))

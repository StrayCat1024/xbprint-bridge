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

a = rows_of(r"C:\Users\38110\Documents\deepseek_harness\xb\out\cat_page.prn")
b = rows_of(r"C:\Users\38110\Documents\deepseek_harness\xb\out\cmp2\java_page.prn")
print(len(a), len(b))
# 去掉 java 前面的空行
while b and not b[0]:
    b.pop(0)
while a and not a[0]:
    a.pop(0)
print("after trim", len(a), len(b))
diff = sum(1 for x, y in zip(a, b) if x != y)
print("rows differing", diff, "first", next(((k, len(a[k]), len(b[k])) for k in range(min(len(a), len(b))) if a[k] != b[k]), None))

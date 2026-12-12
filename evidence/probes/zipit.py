
import os, zipfile, hashlib
src = r"C:\Users\38110\AppData\Local\Temp\xb_pkg"
out = r"C:\Users\38110\Desktop\净印-USB打印桥工具包.zip"
if os.path.exists(out):
    os.remove(out)
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for root, dirs, files in os.walk(src):
        for f in sorted(files):
            full = os.path.join(root, f)
            rel = os.path.relpath(full, src)
            z.write(full, rel)
print("size", round(os.path.getsize(out)/1024, 1), "KB")
with zipfile.ZipFile(out) as z:
    for n in z.namelist():
        print("  ", n)
print("sha256", hashlib.sha256(open(out,"rb").read()).hexdigest()[:32])

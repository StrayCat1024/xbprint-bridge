
def make(path, n=5):
    objs = []
    kids = " ".join("%d 0 R" % (3 + 2*i) for i in range(n))
    objs.append("<< /Type /Catalog /Pages 2 0 R >>")
    objs.append("<< /Type /Pages /Kids [%s] /Count %d >>" % (kids, n))
    font_obj = 3 + 2*n
    for i in range(n):
        content = "BT /F1 60 Tf 60 700 Td (PAGE %d / %d) Tj ET" % (i+1, n)
        objs.append("<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 %d 0 R >> >> /Contents %d 0 R >>" % (font_obj, 4 + 2*i))
        objs.append("<< /Length %d >>\nstream\n%s\nendstream" % (len(content), content))
    objs.append("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    out = bytearray(b"%PDF-1.4\n")
    offs = []
    for i, o in enumerate(objs):
        offs.append(len(out))
        out += ("%d 0 obj\n%s\nendobj\n" % (i+1, o)).encode("latin-1")
    xref = len(out)
    out += ("xref\n0 %d\n" % (len(objs)+1)).encode()
    out += b"0000000000 65535 f \n"
    for o in offs:
        out += ("%010d 00000 n \n" % o).encode()
    out += ("trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs)+1, xref)).encode()
    open(path, "wb").write(out)
    print("wrote", path, len(out))

make(r"C:\Users\38110\Documents\deepseek_harness\xb\soft\out\pages5.pdf", 5)


RS=2410*3
f=open(r'C:\Users\38110\Documents\deepseek_harness\xb\out\cmp2\rows.raw','rb')
for idx in (461,462):
    f.seek(idx*RS)
    d=f.read(RS)
    print("row",idx,"head", " ".join('%02x%02x%02x'%(d[3*x],d[3*x+1],d[3*x+2]) for x in range(6)))
    print("   p444", '%02x%02x%02x'%(d[444*3],d[444*3+1],d[444*3+2]))

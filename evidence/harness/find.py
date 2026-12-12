
W=2410; RS=W*3
d=open(r'C:\Users\38110\Documents\deepseek_harness\xb\out\cmp2\rows.raw','rb').read()
def row(i):
    b=d[i*RS:(i+1)*RS]
    return [ (b[3*x]<<16)|(b[3*x+1]<<8)|b[3*x+2] for x in range(W)]
def sd(p,s):
    dr=((p>>16)&255)-((s>>16)&255); dg=((p>>8)&255)-((s>>8)&255); db=(p&255)-(s&255)
    if dr<=15 and dr>=-16 and dg<=15 and dg>=-16 and db<=30 and db>=-32:
        return (((dr<<10)&0x7C00)|((dg<<5)&0x03E0)|((db>>1)&0x1F)|0x8000)
    return 0
cur=row(462); seed=row(461)
hits=[i for i in range(400,520) if sd(cur[i],seed[i])==0x801F]
print("indices with delta 801F in 400..520:",hits)
for i in hits:
    print(i,'%06x'%cur[i],'%06x'%seed[i])
print("len",len(d)//RS)

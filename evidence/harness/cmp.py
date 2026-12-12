
import sys
def parse(p):
    d=open(p,'rb').read(); i=0; rows=[]
    while i<len(d):
        j=d.index(b'\n',i)
        n=int(d[i:j]); i=j+1
        rows.append(d[i:i+n]); i+=n
    return rows
a=parse(sys.argv[1]); b=parse(sys.argv[2])
print("rows",len(a),len(b))
tot=0
for k in range(min(len(a),len(b))):
    if a[k]!=b[k]:
        tot+=1
        if tot<=8:
            x,y=a[k],b[k]
            p=next((i for i in range(min(len(x),len(y))) if x[i]!=y[i]), min(len(x),len(y)))
            print("row",k,"len ours",len(x),"hp",len(y),"firstdiff",p)
            print("  ours",x[max(0,p-12):p+12].hex(' '))
            print("  hp  ",y[max(0,p-12):p+12].hex(' '))
print("differing rows",tot,"of",len(a))
print("sizes",sum(map(len,a)),sum(map(len,b)))

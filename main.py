# Tiny checkers engine.
import json,os,sys,urllib.request as R
E=os.environ["MAKEFUN_ENV_URL"]
CAP=10000
XY=[((i%4)*2+(i//4)%2,i//4) for i in range(32)]
SQ={xy:i for i,xy in enumerate(XY)}
NB=[[(SQ.get((x+dx,y+dy),-1),SQ.get((x+2*dx,y+2*dy),-1)) for dx,dy in [(-1,1),(1,1),(-1,-1),(1,-1)]] for x,y in XY]
MID={(i,l):n for i in range(32) for n,l in NB[i] if l>=0}
NM=["abcdefgh"[x]+str(y+1) for x,y in XY]
V={1:100,2:300,-1:-100,-2:-300}
TT={};nodes=0
class Abort(Exception):pass
def ds(p):return range(4) if abs(p)==2 else (0,1) if p>0 else (2,3)
def gen(b,s):
    def jumps(bd,i,p,path):
        out=[]
        for d in ds(p):
            n,l=NB[i][d]
            if l>=0 and bd[n]*p<0 and bd[l]==0:
                nb=bd[:];nb[i]=0;nb[n]=0
                cr=abs(p)==1 and XY[l][1] in (0,7)
                nb[l]=p*2 if cr else p
                if cr:out.append(path+[l])
                else:
                    more=jumps(nb,l,p,path+[l]);out.extend(more if more else [path+[l]])
        return out
    caps=[m for i,p in enumerate(b) if p*s>0 for m in jumps(b,i,p,[i])]
    if caps:return caps
    return [[i,n] for i,p in enumerate(b) if p*s>0 for d in ds(p) for n in [NB[i][d][0]] if n>=0 and b[n]==0]
def apply(b,path):
    nb=b[:];p=nb[path[0]];nb[path[0]]=0;cap=False
    for a,c in zip(path,path[1:]):
        m=MID.get((a,c))
        if m is not None:nb[m]=0;cap=True
    if abs(p)==1 and XY[path[-1]][1] in (0,7):p*=2
    nb[path[-1]]=p;return nb,cap
def ev(b):
    v=mat=pc=0
    for i,p in enumerate(b):
        if not p:continue
        pc+=1;x,y=XY[i]
        if abs(p)==1:
            a=y if p>0 else 7-y
            val=100+a*5+(a>4)*(a-4)*8+(a==0)*6+(2<=x<=5 and 2<=y<=5)*5
        else:val=300+(7-abs(2*x-7))+(7-abs(2*y-7))
        v+=val if p>0 else -val;mat+=V[p]
    return v+(mat//8 if pc<=12 else 0)
def search(b,s,d,al,be,nc,ply):
    global nodes
    nodes+=1
    if nodes>CAP:raise Abort
    if nc>=40:return 0
    ms=gen(b,s)
    if not ms:return -100000+ply
    if d<=0 and (MID.get((ms[0][0],ms[0][1])) is None or ply>60):return s*ev(b)
    key=(bytes(x+2 for x in b),s);ent=TT.get(key);tm=None
    if ent:
        tm=ent[3]
        if ent[0]>=d:
            if ent[2]==0:return ent[1]
            if ent[2]==1:al=max(al,ent[1])
            else:be=min(be,ent[1])
            if al>=be:return ent[1]
    def order(m):
        return (-100000 if m==tm else 0)-sum(abs(V[b[MID[a,c]]]) for a,c in zip(m,m[1:]) if (a,c) in MID)-(50 if abs(b[m[0]])==1 and XY[m[-1]][1] in (0,7) else 0)
    ms.sort(key=order)
    best=-10**9;bm=ms[0];a0=al
    for m in ms:
        nb,cp=apply(b,m)
        val=-search(nb,-s,d-1,-be,-al,0 if cp else nc+1,ply+1)
        if val>best:best=val;bm=m
        if best>al:al=best
        if al>=be:break
    TT[key]=(d,best,2 if best<=a0 else 1 if best>=be else 0,bm)
    return best
def choose(pos,legal):
    global nodes
    pt=pos.split()
    b=[{".":0,"b":1,"B":2,"w":-1,"W":-2}[c] for c in pt[0]]
    s=1 if pt[1]=="b" else -1;nc=int(pt[2]) if len(pt)>2 else 0
    if len(legal)==1:return legal[0]
    ls=set(legal)
    named=[(n,m) for m in gen(b,s) for n in ["".join(NM[i] for i in m)] if n in ls]
    if not named:return legal[0]
    TT.clear();nodes=0;best=named[0][0]
    for depth in range(1,40):
        try:
            scored=[];al=-10**9
            for name,m in named:
                nb,cp=apply(b,m)
                val=-search(nb,-s,depth-1,-10**9,-al,0 if cp else nc+1,1)
                scored.append((val,name,m));al=max(al,val)
        except Abort:break
        scored.sort(key=lambda t:-t[0]);best=scored[0][1];named=[(n,m) for _,n,m in scored]
    return best
def post(p,bd):
    q=R.Request(E+p,data=json.dumps(bd).encode(),headers={"content-type":"application/json"})
    with R.urlopen(q) as r:return json.load(r)
while True:
    g=post("/game",{})
    if g["status"]=="done":break
    while g["status"]=="your_move":
        g=post("/move",{"game":g["game"],"move":choose(g["position"],g["legal_moves"])})

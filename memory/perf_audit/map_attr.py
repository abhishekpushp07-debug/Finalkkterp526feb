import json,sys,re,collections,glob,os
B64={c:i for i,c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/')}
def vlq(seg):
    out=[];v=0;sh=0
    for ch in seg:
        d=B64[ch]; c=d&32; d&=31; v+=d<<sh
        if c: sh+=5
        else:
            neg=v&1; v>>=1; out.append(-v if neg else v); v=0; sh=0
    return out
def attr(js,mp):
    code=open(js).read().split('\n'); m=json.load(open(mp)); src=m['sources']
    sizes=collections.Counter(); si=0
    for li,line in enumerate(m['mappings'].split(';')):
        if li>=len(code): break
        gl=len(code[li]); col=0; segs=[]
        for seg in line.split(','):
            if not seg: continue
            f=vlq(seg); col+=f[0]
            if len(f)>1: si+=f[1]
            segs.append((col, si if len(f)>1 else None))
        for i,(c,s) in enumerate(segs):
            end=segs[i+1][0] if i+1<len(segs) else gl
            if s is not None: sizes[src[s]]+=end-c
    return sizes
def pkg(p):
    p=p.replace('webpack://frontend/','').replace('webpack:///','')
    m=re.search(r'node_modules/((@[^/]+/)?[^/]+)',p)
    return 'npm:'+m.group(1) if m else 'src:'+'/'.join(p.split('/')[:3])
if __name__=='__main__':
    d=sys.argv[1]; target=sys.argv[2]
    files=sorted(glob.glob(f'{d}/static/js/{target}'))
    for js in files:
        s=attr(js,js+'.map'); tot=sum(s.values())
        g=collections.Counter()
        for k,v in s.items(): g[pkg(k)]+=v
        print('==',os.path.basename(js),'attributed',tot,'of',os.path.getsize(js))
        for k,v in g.most_common(int(sys.argv[3]) if len(sys.argv)>3 else 25): print(f'{v:>8} {k}')

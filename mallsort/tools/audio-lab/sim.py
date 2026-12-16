import numpy as np, json, re
src=open('/home/claude/work/stockroom/src/data/scapes.js').read()
i=src.index('const SCAPES = ')+15; S=json.loads(src[i:src.rindex(']')+1]); R=[s for s in S if s['id']=='mall'][0]['room']
fs=48000; LINES=[37.1,43.7,51.3,59.9,67.1,73.7,83.3,93.1]
L=[max(16,round(m*R['scale']*fs/1000)) for m in LINES]
H=np.array([[(-1)**bin(i&j).count('1') for j in range(8)] for i in range(8)])
for extra in [0,128]:
    D=[n+extra for n in L]; bufs=[np.zeros(d) for d in D]; w=[0]*8; lp=np.zeros(8); r8=1/np.sqrt(8)
    g=[10**(-3*n/(R['rt']*fs)) for n in L]; w8=2*np.pi*8000/fs; a=[]
    for n in L:
        e=10**(-3*n/(R['rt']*fs)*(1/R['hf']-1)); e2=e*e; A=1-e2; B=-2*(1-e2*np.cos(w8)); a.append((-B-np.sqrt(B*B-4*A*A))/(2*A))
    N=fs*3; en=[]
    acc=0
    for t in range(N):
        u=1.0 if t==0 else 0.0
        y=np.array([bufs[i][w[i]] for i in range(8)])
        lp=np.array([(1-a[i])*g[i]*r8*y[i]+a[i]*lp[i] for i in range(8)])
        z=H@lp+u
        for i in range(8): bufs[i][w[i]]=z[i]; w[i]=(w[i]+1)%D[i]
        acc+=z@z
        if t%(fs//4)==fs//4-1: en.append(round(10*np.log10(acc+1e-30))); acc=0
    print(extra, en)

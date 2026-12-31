# word times of each sentence in the new recording -> words.json   usage: words.py <film>
import sys, os, glob
import json, subprocess, numpy as np
from scipy.fft import dct
SR=16000; H=160
load=lambda f: np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-ac','1','-ar','16000','-f','f32le','-'],capture_output=True).stdout,np.float32).astype(float)
mel=lambda f:2595*np.log10(1+f/700); inv=lambda m:700*(10**(m/2595)-1); pts=np.floor(513*inv(np.linspace(mel(80),mel(7600),42))/SR*2*512/513).astype(int)
FB=np.zeros((40,513)); 
for i in range(40):
    a,b,c=pts[i],pts[i+1],pts[i+2]; FB[i,a:b+1]=np.linspace(0,1,b-a+1); FB[i,b:c+1]=np.maximum(FB[i,b:c+1],np.linspace(1,0,c-b+1))
def feat(x):
    n=1+max(0,(len(x)-400)//H); F=np.stack([x[i*H:i*H+400]*np.hanning(400) for i in range(n)]); S=np.abs(np.fft.rfft(F,1024))**2; L=np.log(S@FB.T+1e-7); C=dct(L,axis=1,norm='ortho')[:,1:14]; C=(C-C.mean(0))/(C.std(0)+1e-6); d=np.gradient(C,axis=0); e=L.mean(1); e=(e-e.mean())/e.std(); return np.hstack([C,d*1.2,e[:,None]*2.5])
def dtw(A,B):
    D=((A[:,None]-B[None])**2).sum(2)**.5; n,m=D.shape; C=np.full((n+1,m+1),1e18); C[0,0]=0; T=np.zeros((n,m),int)
    for i in range(n):
        for j in range(m):
            o=(C[i,j]+D[i,j]*1.0,C[i,j+1]+D[i,j]*1.15,C[i+1,j]+D[i,j]*1.15); k=int(np.argmin(o)); C[i+1,j+1]=o[k]; T[i,j]=k
    i,j=n-1,m-1; path=[(i,j)]
    while i or j:
        k=T[i,j]; i,j=(i-1,j-1) if k==0 else ((i-1,j) if k==1 else (i,j-1)); i=max(i,0); j=max(j,0); path.append((i,j))
    return np.array(path[::-1])
SEN={1:{'a1':(.02,2.13),'a2':(2.49,5.67),'b1':(6.10,10.91),'c1':(11.18,14.09),'d1':(14.51,17.1)},2:{'a1':(.02,3.22),'b1':(3.70,6.77),'c1':(7.31,11.55),'c2':(12.04,14.82),'d1':(15.38,18.66)},3:{'a1':(.02,1.31),'b1':(1.55,4.52),'c1':(4.97,7.77),'c2':(8.06,11.33),'d1':(11.68,14.10),'d2':(14.38,17.11)},
4:{'a1':(.02,2.02),'b1':(2.28,5.05),'b2':(5.44,6.87),'c1':(7.14,11.23),'d1':(11.70,14.9)},5:{'a1':(.02,2.33),'b1':(2.62,6.20),'b2':(6.55,7.58),'c1':(7.98,10.92),'c2':(11.25,14.81),'d1':(15.24,18.05)}}
n=int(sys.argv[1]); V=os.path.dirname(os.path.abspath(__file__))+f'/{n}/'; W=json.load(open(V+'words_edge.json')); new=[f for f in glob.glob(V+'*.mp3') if f.split('/')[-1][0].isupper()][0]; N=load(new); out={}
e=np.array([np.sqrt((N[i:i+320]**2).mean()) for i in range(0,len(N)-320,160)]); q=20*np.log10(e/e.max()+1e-6)<-34; ks=list(SEN[n]); assert ks==list(W)
gaps=[];i=0
while i<len(q):
    if q[i]:
        j=i
        while j<len(q) and q[j]: j+=1
        if j-i>=9: gaps.append((i/100,j/100))
        i=j
    i+=1
for h,k in enumerate(ks):
    p,z=SEN[n][k]; w=W[k]['words']; T=load(V+W[k]['file']); t0,t1=max(0,w[0][0]),w[-1][1]+.03; path=dtw(feat(T[int(t0*SR):int(t1*SR)]),feat(N[int(p*SR):int(z*SR)])); m=path[:,0].max(); to=lambda x: p+float(np.median(path[np.abs(path[:,0]-min(m,max(0,round((x-t0)*100))))<=1,1]))/100
    s=[p]+[to(a+.02) for a,_,_ in w[1:]]
    for g0,g1 in gaps:   # a real pause sits between two words: the nearest word starts where it ends
        if p<g0 and g1<z:
            d=[abs(x-g1) for x in s]; i=int(np.argmin(d[1:]))+1
            if d[i]<.3: s[i]=g1-.01
    s=[max(x,s[i-1]+.08) if i else x for i,x in enumerate(s)]; en=[min(to(b),s[i+1] if i+1<len(s) else z) for i,(_,b,_) in enumerate(w)]; en[-1]=z
    nx=SEN[n][ks[h+1]][0] if h+1<len(ks) else len(N)/SR; out[k]={'file':new.split('/')[-1],'from':round(max(0,p-.07),3),'to':round(min(z+.2,nx-.08,len(N)/SR),3),'words':[[round(a,3),round(max(b,a+.05),3),x] for a,b,(_,_,x) in zip(s,en,w)]}
    print(n,k,out[k]['from'],out[k]['to'],' '.join(f'{x}@{a:.2f}' for a,_,x in out[k]['words']))
json.dump(out,open(V+'words.json','w'),ensure_ascii=False,indent=1)

from bake_loco import *; import json,gzip,struct
def shot(n,t0,t1,fps=20,loop=0,fade=.5,face=None,mirror=0):
    c=load(n); f=c['fps']; a=max(1,int(t0*f)); b=min(c['N']-1,int(t1*f)); yaw=np.unwrap(yawof(c['g']['hips'][a:b])).mean() if face is None else face
    Y=R.from_euler('y',-yaw); idx=np.arange(a,b); G={h:Y*c['g'][h][idx] for h in HB}; hp=c['p']['hips'][idx]; leg=.86; H=Y.apply(hp-hp.mean(0)*[1,0,1])/leg
    if mirror: G={h:mir(G[swap(h)]) for h in HB}; H=H*[-1,1,1]
    N=b-a; k=int(round(N/f*fps)); x=np.linspace(0,N-1,k); 
    def sm(r):
        q=r.as_quat().copy()
        for i in range(1,len(q)):
            if (q[i]*q[i-1]).sum()<0: q[i]*=-1
        w=np.hanning(int(f*.09)|1); w/=w.sum(); m=len(w)//2; Qp=np.concatenate([np.repeat(q[:1],m,0),q,np.repeat(q[-1:],m,0)]); return R.from_quat(np.stack([np.convolve(Qp[:,j],w,'valid') for j in range(4)],1))
    G={h:Slerp(np.arange(N),sm(G[h]))(x) for h in HB}; H=np.stack([np.interp(x,np.arange(N),H[:,i]) for i in range(3)],1)
    if loop:
        # تقاطع ناعم بين النهاية والبداية
        m=int(fade*fps); K=k-m; w=(np.arange(m)+.5)/m; w=w*w*(3-2*w)
        for h in HB:
            A=G[h][K:]; B=G[h][:m]; d=(A.inv()*B).as_rotvec()*w[:,None]; J=A*R.from_rotvec(d); G[h]=R.from_quat(np.concatenate([J.as_quat(),G[h][m:K].as_quat()]))
        H=np.concatenate([H[K:]*(1-w[:,None])+H[:m]*w[:,None],H[m:K]])
    L={h:(G[h] if PAR[h] is None else G[PAR[h]].inv()*G[h]) for h in HB}; Q=np.stack([L[h].as_quat() for h in HB],1)
    return dict(Q=Q,H=H,low=np.zeros(len(Q)),ratio=0,cyc=len(Q)/fps,loop=loop)
def save(C,out):
    hd=[];body=b''
    for n,c in C.items():
        Q=c['Q'].copy(); K=len(Q)
        for i in range(K):
            s=np.sign((Q[i]*(Q[i-1] if i else np.array([0,0,0,1.]))).sum(1)); s[s==0]=1; Q[i]*=s[:,None]
        A=np.concatenate([np.round(Q.reshape(K,-1)*32767),np.round(c['H']*1e4),np.round(c['low'][:,None]*1e4)],1).astype(np.int64); d=np.diff(A,axis=0,prepend=0); z=((d<<1)^(d>>63))&0xffff; z=z.T.reshape(-1).astype(np.uint16); body+=(z&255).astype(np.uint8).tobytes()+(z>>8).astype(np.uint8).tobytes(); hd.append([n,K,round(c['cyc'],4),round(c['ratio'],4),c['loop']])
    j=json.dumps(hd).encode(); raw=struct.pack('<I',len(j))+j+body; g=gzip.compress(raw,9,mtime=0); open(out,'wb').write(g); print(out,len(raw),len(g)); [print(' ',h) for h in hd]

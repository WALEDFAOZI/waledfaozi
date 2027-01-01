from mc import *; import json
NF=32; SW={'left':'right','right':'left'}
def swap(h):
    for a,b in SW.items():
        if h.startswith(a): return b+h[len(a):]
    return h
def mir(r): q=r.as_quat().copy(); q[...,1]*=-1; q[...,2]*=-1; return R.from_quat(q)   # انعكاس حول مستوى YZ
def avg(a,b,w=.5): d=(a.inv()*b).as_rotvec()*w; return a*R.from_rotvec(d)
def feet(c,g,p,leg):
    # أخفض نقطة في القدمين
    out=[]
    for s in('left','right'):
        f=g[s+'Foot']; a=p[s+'Foot']; out.append(a[:,1]+f.apply([0,-.085,-.05])[:,1]); out.append(a[:,1]+f.apply([0,-.085,.0])[:,1]); out.append(p[s+'Toes'][:,1]-.03)
    return np.stack(out,1)
def loco(n,a,T,sym=1.0):
    c=load(n); hp=c['p']['hips']; v=hp[a+T]-hp[a]; yaw=np.arctan2(v[0],v[2]); stride=np.hypot(v[0],v[2])
    leg=np.median(np.linalg.norm(c['p']['leftUpperLeg']-c['p']['leftLowerLeg'],axis=1)+np.linalg.norm(c['p']['leftLowerLeg']-c['p']['leftFoot'],axis=1))
    K=T//6
    Y=R.from_euler('y',-yaw); idx=np.arange(a,a+T+1); G={h:Y*c['g'][h][idx] for h in HB}; P={h:Y.apply(c['p'][h][idx]-hp[a]*[1,0,1]) for h in HB}
    # توزيع خطأ الإغلاق على الدورة كلها
    t=np.linspace(0,1,T+1)
    for h in HB: e=(G[h][-1].inv()*G[h][0]).as_rotvec(); G[h]=G[h]*R.from_rotvec(np.outer(t-.5,e))
    H=P['hips'].copy(); H[:,2]-=np.linspace(0,stride,T+1); H-= np.outer(t,H[-1]-H[0]); H[:,0]-=H[:,0].mean(); H[:,2]-=H[:,2].mean()
    fl=feet(c,c['g'],c['p'],leg); base=np.percentile(fl[a:a+T].min(1),12); low=np.clip(fl[idx].min(1)-base,0,None); low-=t*(low[-1]-low[0])
    # ملامسة القدم اليسرى = بداية الدورة
    lf=c['p']['leftFoot'][idx]; z=(Y.apply(lf-hp[idx]))[:,2]; k=int(np.argmax(z))
    x=np.linspace(0,T,NF*4+1)[:-1]; ro=lambda r:Slerp(np.arange(T+1),r)((x+k)%T); G={h:ro(G[h]) for h in HB}; it=lambda v:np.interp((x+k)%T,np.arange(T+1),v); H=np.stack([it(H[:,i]) for i in range(3)],1); low=it(low)
    if sym:
        m=NF*2; G2={h:mir(G[swap(h)][np.roll(np.arange(NF*4),-m)]) for h in HB}; G={h:avg(G[h],G2[h],.5*sym) for h in HB}; H2=np.roll(H,-m,0)*[-1,1,1]; H=H+(H2-H)*.5*sym; low=(low+np.roll(low,-m))/2
    # تنعيم خفيف ثم أخذ العينات
    def sm(r):
        q=r.as_quat(); 
        for i in range(1,len(q)):
            if (q[i]*q[i-1]).sum()<0: q[i]*=-1
        s=1 if (q[0]*q[-1]).sum()>0 else -1; w=[.06,.24,.4,.24,.06]; Q=np.concatenate([q[-2:]*s,q,q[:2]*s]); return R.from_quat(sum(w[j]*Q[j:j+len(q)] for j in range(5)))
    G={h:sm(G[h])[::4] for h in HB}; L={h:(G[h] if PAR[h] is None else G[PAR[h]].inv()*G[h]) for h in HB}
    Q=np.stack([L[h].as_quat() for h in HB],1)
    return dict(Q=Q,loop=1,H=H[::4]/leg,low=low[::4]/leg,ratio=stride/leg,cyc=T/c['fps'],v=stride/(T/c['fps'])/leg)

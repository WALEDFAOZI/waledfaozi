from mc import *
for n in sys.argv[1:]:
    c=load(n); f=c['fps']; h=c['p']['hips']; 
    # أسرع ثانية مستقرة
    F=np.stack([(c['p'][b]-h) for b in('leftFoot','rightFoot','leftHand','rightHand','leftLowerLeg','rightLowerLeg')],1).reshape(c['N'],-1); best=None
    for T in range(int(f*.5),int(f*1.35)):
        for a in range(2,c['N']-T-2,4):
            d=np.linalg.norm(F[a]-F[a+T])+.15*f/10*np.linalg.norm((F[a+1]-F[a-1])-(F[a+T+1]-F[a+T-1]))
            if best is None or d<best[0]: best=(d,a,T)
    if not best: print(n,'short',c['N']); continue
    d,a,T=best; v=h[a+T]-h[a]; v[1]=0; s=np.linalg.norm(v); leg=np.median(np.linalg.norm(c['p']['leftUpperLeg']-c['p']['leftLowerLeg'],axis=1)+np.linalg.norm(c['p']['leftLowerLeg']-c['p']['leftFoot'],axis=1))
    k=np.degrees([2*np.arccos(np.clip(np.abs(c['g']['leftUpperLeg'][i].inv()*c['g']['leftLowerLeg'][i]).as_quat()[3] if 0 else abs((c['g']['leftUpperLeg'][i].inv()*c['g']['leftLowerLeg'][i]).as_quat()[3]),0,1)) for i in range(a,a+T,3)])
    print(n,'N',c['N'],'err %.3f a %d T %d cyc %.2fs speed %.2f stride %.2f leg %.2f ratio %.2f knee %.0f'%(d,a,T,T/f,s/(T/f),s,leg,s/leg,k.max()))

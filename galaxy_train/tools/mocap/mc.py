import os,re,sys,numpy as np
from scipy.spatial.transform import Rotation as R, Slerp
D=os.environ.get('CMU','packs_src/cmu')   # مجلد ملفات bvh من مكتبة CMU لالتقاط الحركة
MAP=dict(hips='Hips',spine='LowerBack',chest='Spine',upperChest='Spine1',neck='Neck',head='Head',leftShoulder='LeftShoulder',leftUpperArm='LeftArm',leftLowerArm='LeftForeArm',leftHand='LeftHand',rightShoulder='RightShoulder',rightUpperArm='RightArm',rightLowerArm='RightForeArm',rightHand='RightHand',leftUpperLeg='LeftUpLeg',leftLowerLeg='LeftLeg',leftFoot='LeftFoot',leftToes='LeftToeBase',rightUpperLeg='RightUpLeg',rightLowerLeg='RightLeg',rightFoot='RightFoot',rightToes='RightToeBase')
HB=list(MAP); PAR=dict(hips=None,spine='hips',chest='spine',upperChest='chest',neck='upperChest',head='neck',leftShoulder='upperChest',leftUpperArm='leftShoulder',leftLowerArm='leftUpperArm',leftHand='leftLowerArm',rightShoulder='upperChest',rightUpperArm='rightShoulder',rightLowerArm='rightUpperArm',rightHand='rightLowerArm',leftUpperLeg='hips',leftLowerLeg='leftUpperLeg',leftFoot='leftLowerLeg',leftToes='leftFoot',rightUpperLeg='hips',rightLowerLeg='rightUpperLeg',rightFoot='rightLowerLeg',rightToes='rightFoot')
U=.05644
def load(n):
    L=open(f'{D}/{n}.bvh').read().split('\n'); J=[];st=[];i=0;ch=0
    while not L[i].startswith('MOTION'):
        t=L[i].split()
        if t and t[0] in('ROOT','JOINT'): J.append([t[1],st[-1] if st else -1,None,None,None]); cur=len(J)-1
        elif t and t[0]=='End': cur=-9
        elif t and t[0]=='{': st.append(cur)
        elif t and t[0]=='}': st.pop()
        elif t and t[0]=='OFFSET' and st[-1]>=0: J[st[-1]][2]=np.array([float(x) for x in t[1:4]])
        elif t and t[0]=='CHANNELS': J[st[-1]][3]=ch; J[st[-1]][4]=t[2:]; ch+=int(t[1])
        i+=1
    ft=float(L[i+2].split()[2]); M=np.array([[float(x) for x in l.split()] for l in L[i+3:] if l.strip()]); N=len(M)
    G=[];P=[]
    for nm,p,off,c,names in J:
        pos=None
        if len(names)==6: pos=M[:,c:c+3]; c+=3; names=names[3:]
        o=''.join(x[0] for x in names); r=R.from_euler(o,M[:,c:c+3],degrees=True)
        G.append(r if p<0 else G[p]*r); P.append(pos if p<0 else P[p]+G[p].apply(np.tile(off,(N,1))))
    ix={j[0]:k for k,j in enumerate(J)}; g={h:G[ix[MAP[h]]]*G[ix[MAP[h]]][0].inv() for h in HB}; pos={h:P[ix[MAP[h]]]*U for h in HB}
    return dict(n=n,fps=1/ft,N=N,g=g,p=pos)
def yawof(r): f=r.apply([0,0,1]); return np.arctan2(f[...,0],f[...,2])
def local(c,a,b,yaw,step=1):
    Y=R.from_euler('y',-yaw); g={h:Y*c['g'][h][a:b:step] for h in HB}
    return {h:(g[h] if PAR[h] is None else g[PAR[h]].inv()*g[h]) for h in HB},g
def resamp(q,n,loop=True):
    N=len(q); t=np.arange(N); return Slerp(t,q)(np.linspace(0,N-1,n+1)[:-1] if loop else np.linspace(0,N-1,n))

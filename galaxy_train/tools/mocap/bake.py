from pack import *
def close(c,i0,i1):
    # يغلق الفرق بين إطار i1 وإطار i0 على طول المقطع حتى يتكرر بلا قفزة
    Q=c['Q']; n=i1-i0
    for h in range(Q.shape[1]):
        a=R.from_quat(Q[i0:i1+1,h]); e=(a[-1].inv()*a[0]).as_rotvec(); t=np.linspace(0,1,n+1); t=t*t*(3-2*t); Q[i0:i1+1,h]=(a*R.from_rotvec(np.outer(t,e))).as_quat()
    d=c['H'][i0]-c['H'][i1]; c['H'][i0:i1+1]+=np.outer(np.linspace(0,1,n+1),d); return c
def best(c,a0,a1,b0,b1,bones):
    Q=c['Q'][:,[HB.index(h) for h in bones]]; r=[]
    for i in range(a0,a1):
        for j in range(b0,min(b1,len(Q)-1)):
            f=lambda x,y:np.degrees(2*np.arccos(np.clip(np.abs((Q[x]*Q[y]).sum(-1)),0,1))).sum(); r.append((f(i,j)+f(max(0,i-1),j-1)+f(i+1,j+1),i,j))
    return min(r)
C=dict(walk=loco('07_01',98,130),jog=loco('35_18',66,93),run=loco('16_46',46,81))
ARM=['rightUpperArm','rightLowerArm','rightHand']; F=24
w=shot('141_16',.04,2.3,F); e,i,j=best(w,int(.42*F),int(.8*F),int(1.0*F),int(1.5*F),ARM); print('wave',e,i/F,j/F); w=close(w,i,j); w={**w,'Q':w['Q'][:j+1],'H':w['H'][:j+1],'low':w['low'][:j+1],'cyc':j/F,'ratio':i/F}; C['wave']=w
w=shot('111_37',.02,2.25,F); e,i,j=min(best(w,a,a+1,a+int(.7*F),int(2.2*F),ARM) for a in range(0,int(.7*F))); print('wave2',e,i/F,j/F); w=close(w,i,j); C['wave2']={**w,'Q':w['Q'][i:j],'H':w['H'][i:j],'low':w['low'][i:j],'cyc':(j-i)/F,'loop':1}
C['idle']=shot('113_21',.8,11.2,8,1,1.4)
C['talk']=shot('19_08',9.9,17.2,14,1,.7); C['talk2']=shot('19_08',.5,8.6,14,1,.7)
C['laugh']=shot('14_18',1.5,6.5,14,1,.7); C['laugh']['H']=C['laugh']['H']*[.12,1,.12]
d=shot('93_03',.915,2.27,20); d=close(d,0,len(d['Q'])-1); C['dance']={**d,'Q':d['Q'][:-1],'H':d['H'][:-1],'low':d['low'][:-1],'cyc':1.333,'loop':1}
C['bow']=shot('113_02',.35,3.0,16); C['yawn']=shot('141_13',.35,2.6,16); C['scared']=shot('79_73',2.3,5.2,12,1,.5)
c=load('93_03'); fl=feet(c,c['g'],c['p'],.87); base=np.percentile(fl.min(1),10); m=np.clip(fl.min(1)-base,0,None)/.87; x=np.linspace(.915,2.25,len(C['dance']['Q'])+1)[:-1]*c['fps']; C['dance']['low']=np.interp(x,np.arange(c['N']),m); print('dance lift',C['dance']['low'].round(2).max())
C['jump']=shot('13_39',1.10,2.36,20)
C['leap']=shot('127_06',.98,1.335,30); C['leap2']=shot('127_06',.98,1.335,30,mirror=1)
# الجلوس والقيام: الاتجاه من الوقفة الأمامية نفسها، لا من متوسط اللقطة
def face(n,t): c=load(n); return float(yawof(c['g']['hips'][int(t*c['fps']):int(t*c['fps'])+1])[0])
C['sitd']=shot('14_31',1.36,3.15,20,face=face('14_31',2.4)); C['situ']=shot('14_31',6.62,7.84,20,face=face('14_31',7.2))
for n in ('sitd','situ'): print(n,C[n]['H'][::3].round(2).tolist())
save(C,'packs/moves.bin')

# يولّد خرائط السماء والكواكب (تشغيل مرة واحدة): python3 tools/mkspace.py [اسم] [مقياس]
import numpy as np, sys
from PIL import Image
from concurrent.futures import ProcessPoolExecutor
f=np.float32
def hsh(ix,iy,iz,s):
    h=(ix.astype(np.uint32)*np.uint32(374761393)+iy.astype(np.uint32)*np.uint32(668265263)+iz.astype(np.uint32)*np.uint32(2147483647)+np.uint32(s*1274126177&0xffffffff))
    h=(h^(h>>np.uint32(13)))*np.uint32(1274126177); h^=h>>np.uint32(16); return h
G=np.array([[1,1,0],[-1,1,0],[1,-1,0],[-1,-1,0],[1,0,1],[-1,0,1],[1,0,-1],[-1,0,-1],[0,1,1],[0,-1,1],[0,1,-1],[0,-1,-1],[1,1,0],[-1,1,0],[0,-1,1],[0,-1,-1]],f)
def noise(p,s=0):
    i=np.floor(p); w=p-i; i=i.astype(np.int64); u=w*w*w*(w*(w*6-15)+10); o=0
    for c in range(8):
        d=(c&1,(c>>1)&1,c>>2); g=G[hsh(i[...,0]+d[0],i[...,1]+d[1],i[...,2]+d[2],s)&np.uint32(15)]
        v=(w[...,0]-d[0])*g[...,0]+(w[...,1]-d[1])*g[...,1]+(w[...,2]-d[2])*g[...,2]
        for k in range(3): v=v*(u[...,k] if d[k] else 1-u[...,k])
        o=o+v
    return o.astype(f)
def fbm(p,o=6,s=0,g=.5,l=2.03):
    a=1;r=0;t=0
    for k in range(o): r=r+a*noise(p,s+k*17); t+=a; a*=g; p=p*f(l)+f(11.3)
    return r/t*1.6
def ridge(p,o=6,s=0,g=.5,l=2.07):
    a=1;r=0;t=0;w=1
    for k in range(o): n=1-np.abs(noise(p,s+k*17))*2; n=n*n*w; w=np.clip(n*1.6,0,1); r=r+a*n; t+=a; a*=g; p=p*f(l)+f(7.7)
    return r/t
def vor(p,s=0):
    i=np.floor(p); w=p-i; i=i.astype(np.int64); d1=np.full(p.shape[:-1],9,f); d2=d1.copy(); idv=np.zeros(p.shape[:-1],np.uint32)
    for x in(-1,0,1):
        for y in(-1,0,1):
            for z in(-1,0,1):
                h=hsh(i[...,0]+x,i[...,1]+y,i[...,2]+z,s); a=(h&np.uint32(1023))/f(1023); b=((h>>np.uint32(10))&np.uint32(1023))/f(1023); c=((h>>np.uint32(20))&np.uint32(1023))/f(1023)
                d=(x+a-w[...,0])**2+(y+b-w[...,1])**2+(z+c-w[...,2])**2; m=d<d1; d2=np.where(m,d1,np.minimum(d2,d)); d1=np.where(m,d,d1); idv=np.where(m,h,idv)
    return np.sqrt(d1).astype(f),np.sqrt(d2).astype(f),idv
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
mix=lambda a,b,t:a+(b-a)*t
def C(h): h=h.lstrip('#'); return (np.array([int(h[i:i+2],16) for i in(0,2,4)],f)/255)**2.2
def ramp(t,st):
    t=np.clip(t,0,1)[...,None]; o=np.broadcast_to(C(st[0][1]),t.shape[:-1]+(3,)).copy()
    for (a,ca),(b,cb) in zip(st,st[1:]): k=np.clip((t-a)/(b-a),0,1); k=k*k*(3-2*k); o=np.where(t>=a,mix(C(ca),C(cb),k),o)
    return o.astype(f)
def sph(w,h,y0,y1):
    lat=(np.arange(y0,y1,dtype=f)+.5)/h*np.pi; lon=(np.arange(w,dtype=f)+.5)/w*2*np.pi; la,lo=np.meshgrid(lat,lon,indexing='ij')
    return np.stack([-np.sin(la)*np.cos(lo),np.cos(la),np.sin(la)*np.sin(lo)],-1).astype(f),la,lo
def v3(p,a=.5,o=4,s=0,k=1): return np.stack([fbm(p*f(k),o,s),fbm(p*f(k)+5.2,o,s+31),fbm(p*f(k)+9.1,o,s+67)],-1)*f(a)
# ───────── السماء
def sky(p,la,lo,w,h):
    q=p+v3(p,.55,5,1,1.1); q2=p*1.7+v3(q,.9,5,40,1.4)
    n1=fbm(q*1.5,7,3); n2=fbm(q2*1.25,7,90); rd=ridge(q*1.7+n2[...,None]*.5,7,200)
    ax=np.array([.28,.90,.34],f); ax/=np.linalg.norm(ax); b=p@ax; wob=b+.10*fbm(p*1.7,4,9); band=np.exp(-(wob/.20)**2); band2=np.exp(-(wob/.42)**2)
    t=np.arctan2(p[...,2],p[...,0]); hue=.5+.5*np.sin(t*1.0+.8+n1*1.4); hue2=.5+.5*np.sin(t*2-1.1+n2*2)
    dens=np.clip(.28+n1*.75+band2*.42,0,2)**1.9; fil=np.clip(rd*1.25-.18,0,1)**2.1
    colA=mix(C('#1b3fae'),C('#0b8f9e'),hue[...,None]); colB=mix(C('#8a1f9c'),C('#e0486a'),hue2[...,None]); colC=C('#ffb36b')
    k=np.clip(.5+n2*1.15,0,1)[...,None]; base=mix(colA,colB,k); base=mix(base,base**.75,.5)
    o=C('#04050f')*.9+base*dens[...,None]*.66+base*fil[...,None]*(dens[...,None]*1.1+.14)*1.35
    core=np.clip(band*(.55+.8*n1)+.15*band,0,2); o=o+mix(C('#ff8f5a'),C('#fff0d8'),np.clip(core,0,1)[...,None])*(core**2.2*.62)[...,None]
    o=o+colC*(fil**2*band2*.55)[...,None]
    dust=ss(.50,.78,ridge(p*2.3+v3(p,.5,4,300,2.0),6,310)*(.35+.9*band)); dust2=ss(.05,.5,fbm(q*2.4,6,400)+band*.35-.15); o=o*(1-.82*dust[...,None])*(1-.55*(dust2*band)[...,None])
    o=o+C('#ff4d3a')*(dust*(1-dust)*band*.35)[...,None]
    # مجرة حلزونية بعيدة
    gd=np.array([-.62,.46,-.63],f); gd/=np.linalg.norm(gd); u=np.cross(gd,[0,1,0]); u/=np.linalg.norm(u); vv=np.cross(gd,u); c=p@gd; x=(p@u)/np.maximum(c,.05)/.34; y=(p@vv)/np.maximum(c,.05)/.34; an=.55; x,y=x*np.cos(an)-y*np.sin(an),x*np.sin(an)+y*np.cos(an); y=y/.42; r=np.sqrt(x*x+y*y)+1e-4; th=np.arctan2(y,x)
    gn=fbm(np.stack([x*2.2,y*2.2,np.zeros_like(x)],-1),6,500); arm=(.5+.5*np.cos(2*th-5.2*np.log(r+.06)+gn*1.5))**2.0; disc=np.exp(-r*2.3)*(c>0); gal=disc*(.25+1.6*arm*(.7+gn)); cr=np.exp(-(r/.16)**1.3)*(c>0)
    gc=mix(C('#ffd9a8'),C('#6fb0ff'),np.clip(r*1.25,0,1)[...,None]); gal=np.clip(gal,0,3); o=o*(1-np.clip(disc*1.0,0,.6))[...,None]+gc*(gal*1.15)[...,None]+C('#fff1d6')*(cr*1.5)[...,None]+C('#ff5f9a')*(np.clip(arm*disc*ss(.25,.6,gn),0,1)*.6)[...,None]
    # نجوم دقيقة
    for sc,pw,am,sd in((210,60,1.6,1),(120,90,2.4,2),(330,40,.9,3)):
        d1,_,i=vor(p*f(sc),sd); br=((i>>np.uint32(3))&np.uint32(255))/f(255); tint=mix(C('#ff9d5c'),C('#9cc4ff'),(((i>>np.uint32(14))&np.uint32(255))/f(255))[...,None]); tint=mix(tint,1,.55); o=o+tint*(np.exp(-(d1/.16)**2)*br**(5-3*np.clip(band,0,1))*am*(1-.8*dust))[...,None]
    return o
# ───────── الكواكب  → (لون خطي، بيانات: ارتفاع، إضاءة ذاتية، لمعان)
def cities(p,mask,s):
    d1,d2,i=vor(p*26,s); big=np.exp(-(d1/.20)**2)*((i&np.uint32(7))==0); d3,d4,j=vor(p*110,s+5); dots=np.exp(-(d3/.22)**2)*(((j>>np.uint32(4))&np.uint32(3))>0); road=np.exp(-((d4-d3)/.05)**2)*.55; dens=np.exp(-(d1/.42)**2)*((i&np.uint32(3))==0); return np.clip((dots+road)*dens+big*.9*(.4+dots),0,1)*mask
def nirvana(p,la,lo,w,h):
    q=p+v3(p,.38,5,11,1.5); e=fbm(q*1.75,8,21)+.30*ridge(q*3.2,6,77)-.115; land=ss(.035,.075,e); hgt=np.clip((e-.04)*1.9,0,1); sh=ss(-.24,.035,e+.05*fbm(q*6,5,5))
    c=ramp(sh,[(0,'#03245a'),(.45,'#045d98'),(.8,'#0aa9b8'),(.95,'#5fe6d0'),(1,'#a8ffe6')]); m=fbm(q*5,5,55); lc=ramp(np.clip(hgt*1.5+m*.3,0,1),[(0,'#f0d9a6'),(.08,'#7fb56a'),(.3,'#3f8a5b'),(.5,'#c0649a'),(.72,'#8d6f8f'),(.9,'#f6f2ff')]); lc=mix(lc,C('#e07ab0'),(ss(.05,.35,fbm(q*3.3,5,88))*.55*(1-ss(.5,.8,hgt)))[...,None])
    o=mix(c,lc*(.72+.5*ridge(q*9,4,61))[...,None],land[...,None]); ice=ss(.925,.965,np.abs(p[...,1])+.10*m); o=mix(o,C('#eef8ff'),ice[...,None]); city=cities(p,land*(1-ss(.45,.7,hgt))*(1-ice),7); return o,np.clip(hgt*land,0,1),city,(1-land)*(1-ice)
def ember(p,la,lo,w,h):
    q=p+v3(p,.30,5,12,2.0); d1,d2,i=vor(q*5.5,3); cr=np.exp(-((d2-d1)/.055)**1.1); d3,d4,_=vor(q*15+v3(p,.5,3,5,6),9); cr2=np.exp(-((d4-d3)/.06)**1.2); m=fbm(q*2.1,6,33); lake=ss(.20,.34,m); g=ridge(q*6,6,19); hgt=np.clip(.35+.5*g-.5*cr-lake*.5,0,1)
    o=ramp(np.clip(g*.9+m*.25,0,1),[(0,'#0a0708'),(.4,'#241512'),(.7,'#4a2a20'),(1,'#8a5a42')]); em=np.clip(cr*(.35+.9*ss(-.25,.3,m))+cr2*.5*ss(-.05,.35,m)+lake*(.55+.45*ridge(q*12,4,41)),0,1); return o,hgt,em,lake*.3
def crystala(p,la,lo,w,h):
    q=p+v3(p,.22,4,13,2.2); d1,d2,i=vor(q*4.2,13); ed=np.exp(-((d2-d1)/.035)**1.0); d3,d4,j=vor(q*13,23); e2=np.exp(-((d4-d3)/.05)); sh=((i>>np.uint32(5))&np.uint32(255))/f(255); m=fbm(q*2.4,7,37); g=ridge(q*7,5,43)
    o=ramp(np.clip(.38+m*.6+.28*(sh-.5)+g*.18,0,1),[(0,'#123a7a'),(.3,'#2f7fc4'),(.55,'#86cdf0'),(.78,'#d6f3ff'),(1,'#ffffff')]); o=mix(o,C('#0d2f8f'),(ed*.75)[...,None]); o=o*(1-.25*e2[...,None]); o=mix(o,C('#c58bff'),(ss(.15,.5,fbm(q*1.4,4,71))*.28)[...,None]); hgt=np.clip(.5+.3*(sh-.5)+.3*g-.4*ed,0,1); return o,hgt,np.clip(ed*.55*ss(0,.4,m+.2),0,1),.55+.3*(1-g)
def orion(p,la,lo,w,h):
    lat=p[...,1]; q=p.copy(); 
    for k in range(4):
        s=.16/(k+1); u=fbm(q*f(3.0*(1.7**k))*np.array([1,2.6,1],f),3,90+k); ang=u*s*3.2*np.cos(lat*9+k); ca,sa=np.cos(ang),np.sin(ang); q=np.stack([q[...,0]*ca-q[...,2]*sa,q[...,1]+u*s*.34,q[...,0]*sa+q[...,2]*ca],-1).astype(f)
    sp=np.array([.62,-.33,.71],f); sp/=np.linalg.norm(sp); x=(p[...,0]*sp[2]-p[...,2]*sp[0]); y=(p[...,1]-sp[1])*1.9; r=np.sqrt(x*x+y*y)/.30; on=(p@sp>0); sw=np.exp(-r**2*1.3)*on; 
    t=q[...,1]*1.0+.02*fbm(q*np.array([6,26,6],f),5,7); b=.5+.5*np.sin(t*21+2.2*np.sin(t*7.3)+.9*fbm(np.stack([t*5,t*0,t*0],-1),4,3)); fine=fbm(np.stack([q[...,0]*3,t*46,q[...,2]*3],-1),6,15)
    o=ramp(np.clip(b*.82+fine*.34+.06,0,1),[(0,'#5a2a1e'),(.22,'#a85a34'),(.42,'#e0a066'),(.6,'#f6dcae'),(.78,'#d98f5c'),(1,'#fff3da')]); o=mix(o,C('#3d5a8f'),(ss(.72,.98,np.abs(lat))*.75)[...,None]); th=np.arctan2(y,x)+6*np.exp(-r*1.2); spn=fbm(np.stack([np.cos(th)*r*3,np.sin(th)*r*3,r*2],-1),5,27); o=mix(o,ramp(np.clip(.45+spn*.9,0,1),[(0,'#7a1f16'),(.5,'#d8552f'),(1,'#ffd0a0')]),np.clip(sw*1.5,0,1)[...,None]); return o,np.clip(.5+fine*.3,0,1),b*0,b*0
def phantom(p,la,lo,w,h):
    q=p+v3(p,.8,5,14,1.2); q=p+v3(q,.6,5,64,1.6); m=fbm(q*1.6,7,43); r=ridge(q*2.3,7,53); o=ramp(np.clip(.45+m*.9,0,1),[(0,'#07041a'),(.3,'#22104d'),(.55,'#4b1f8a'),(.8,'#8a3fc0'),(1,'#e59af0')]); em=np.clip((r-.55)*2.4,0,1)**1.6; d1,d2,i=vor(p*34,31); em=np.clip(em+np.exp(-(d1/.13)**2)*ss(.1,.4,m)*.9,0,1); return o,np.clip(.4+.5*r,0,1),em,ss(.1,.4,m)*.3
def moon(p,la,lo,w,h):
    hg=.5+.25*fbm(p*2.5,7,5); 
    for sc,s,am in((3,1,.34),(7,2,.22),(15,3,.14),(34,4,.08)):
        d1,_,i=vor(p*sc+v3(p,.08,3,s,4),s*7); R=.18+.28*(((i>>np.uint32(6))&np.uint32(255))/f(255)); on=((i>>np.uint32(2))&np.uint32(3))>0; x=d1/R; hg=hg+on*am*(np.where(x<1,(x*x-1)*.9,0)+np.exp(-((x-1.02)/.13)**2)*.55+.0)
    al=.48+.55*fbm(p*1.6,6,9)+.9*(hg-.5); o=ramp(np.clip(al,0,1),[(0,'#4a4856'),(.5,'#8f8c9a'),(1,'#dcd8dd')]); return o,np.clip(hg,0,1),al*0,al*0
def clouds(p,la,lo,w,h):
    q=p.copy()
    q=p*np.array([1,1.35,1],f)+v3(p,.42,5,60,1.3); q=q+v3(q,.20,4,160,3.1); a=fbm(q*2.1,8,71,.56); b=ridge(q*3.4,6,91); d=ss(.02,.60,a+.38*(b-.35)+.09*np.cos(p[...,1]*10)); return np.repeat(d[...,None],3,-1),d,d*0,d*0
JOB={'sky':(4096,sky),'nirvana':(3072,nirvana),'ember':(3072,ember),'crystala':(3072,crystala),'orion':(3072,orion),'phantom':(2560,phantom),'moon':(1536,moon),'clouds':(2048,clouds)}
def strip(a): n,w,y0,y1=a; p,la,lo=sph(w,w//2,y0,y1); r=JOB[n][1](p,la,lo,w,w//2); return [np.asarray(x,f) for x in(r if isinstance(r,tuple) else (r,))]
if __name__=='__main__':
    which=sys.argv[1].split(',') if len(sys.argv)>1 and sys.argv[1]!='all' else list(JOB); sc=float(sys.argv[2]) if len(sys.argv)>2 else 1; R=np.random.default_rng(1)
    with ProcessPoolExecutor(4) as ex:
        for n in which:
            w=int(JOB[n][0]*sc)//8*8; h=w//2; st=max(16,h//32); parts=list(ex.map(strip,[(n,w,y,min(h,y+st)) for y in range(0,h,st)])); o=[np.concatenate(x,0) for x in zip(*parts)]; c=o[0]
            if n=='sky': c=c/(1+.35*c)   # طيّ خفيف للذروة؛ اللعبة تعيد توسيعها
            c8=np.clip(np.clip(c,0,1)**(1/2.2)*255+R.uniform(-.5,.5,c.shape),0,255).round().astype(np.uint8); out=f'packs/{n}.webp'
            if n=='clouds': Image.fromarray(c8).save(out,quality=70,method=6)
            else: Image.fromarray(c8).save(out,quality=84 if n=='sky' else 76,method=6)
            if n not in('sky','clouds'):
                d=np.stack(o[1:4],-1); d8=(np.clip(d,0,1)*255).round().astype(np.uint8); Image.fromarray(d8).resize((w//3*2//8*8,h//3*2//8*8),Image.LANCZOS).save(f'packs/{n}_d.webp',quality=70,method=6)
            import os; print(n,w,os.path.getsize(out)//1024,'KB',(os.path.getsize(f'packs/{n}_d.webp')//1024 if os.path.exists(f'packs/{n}_d.webp') else 0),'KB',flush=True)

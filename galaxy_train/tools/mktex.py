# خامات قابلة للتكرار: لون + (ميل x, ميل y, خشونة)
import numpy as np, sys
from PIL import Image, ImageFilter
N=512; f=np.float32; yy,xx=np.mgrid[0:N,0:N].astype(f)/N; R=np.random.default_rng(4)
def pn(fx,fy,s,o=4,g=.5):
    r=0;a=1;t=0
    for k in range(o):
        gx,gy=int(fx*2**k),int(fy*2**k); rg=np.random.default_rng(s+k); an=rg.uniform(0,2*np.pi,(gy,gx)); X=xx*gx;Y=yy*gy; i=X.astype(int);j=Y.astype(int); u=X-i;v=Y-j; U=u*u*u*(u*(u*6-15)+10);V=v*v*v*(v*(v*6-15)+10)
        def d(a_,b_): A=an[(j+b_)%gy,(i+a_)%gx]; return np.cos(A)*(u-a_)+np.sin(A)*(v-b_)
        n=(d(0,0)*(1-U)+d(1,0)*U)*(1-V)+(d(0,1)*(1-U)+d(1,1)*U)*V; r=r+a*n;t+=a;a*=g
    return r/t*1.6
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def save(n,c,h,ro,st=2.0,q=82):
    c=np.clip(c,0,1); c=c if c.ndim==3 else np.repeat(c[...,None],3,-1); Image.fromarray((c*255).astype(np.uint8)).save(f'packs/t_{n}.webp',quality=q,method=6)
    gx=(np.roll(h,-1,1)-np.roll(h,1,1))*N/64*st; gy=(np.roll(h,-1,0)-np.roll(h,1,0))*N/64*st; l=np.sqrt(gx*gx+gy*gy+1); d=np.stack([.5-gx/l*.5,.5+gy/l*.5,np.clip(np.broadcast_to(ro,h.shape),0,1)],-1); Image.fromarray((d*255).round().astype(np.uint8)).save(f'packs/n_{n}.webp',quality=86,method=6)
# خشب: ألياف على امتداد x
w=pn(1,3,1,3); g=pn(2,42,10,4,.6); ring=np.sin((yy*9+w*1.6+g*.25)*2*np.pi)*.5+.5; fib=pn(4,120,30,2,.6); por=ss(.25,.6,pn(6,150,40,1)); v=.66+.22*ring+.12*g+.10*fib-.22*por; save('wood',np.stack([v*1.0,v*.93,v*.86],-1),ring*.02+fib*.05-por*.08,.34+.14*(1-ring)+.2*por,1.5)
# باركيه متعرّج (هيرنجبون)
def herring():
    n=8; u=xx*n; vv=yy*n; L=4; X=np.floor(u).astype(int); Y=np.floor(vv).astype(int); k=(X-Y)%(2*L); hor=k<L; bx=np.where(hor,X-k,X); by=np.where(hor,Y,Y-(2*L-1-k)); lu=np.where(hor,(u-bx)/L,(vv-by)/L); lv=np.where(hor,vv-Y,u-X); idd=((bx%n)*31+(by%n)*17+hor*7)%23
    return lu,lv,idd
lu,lv,idd=herring(); gr=np.zeros_like(xx)
rg=np.random.default_rng(7); tone=rg.uniform(.72,1.05,23).astype(f)[idd]; off=rg.uniform(0,9,23).astype(f)[idd]
g1=np.sin((lv*5+off+np.sin(lu*5+off)*.5)*2*np.pi)*.5+.5; fine=np.sin((lv*23+off*3+np.sin(lu*9+off*2)*.4)*2*np.pi)*.5+.5; ed=np.minimum(np.minimum(lv,1-lv),np.minimum(lu,1-lu)*4); gap=ss(.0,.045,ed); v=tone*(.80+.13*g1+.07*fine)*(.35+.65*gap); save('parquet',np.stack([v,v*.92,v*.84],-1),gap*.35+fine*.012,.26+.12*(1-g1)+.5*(1-gap),1.0)
# رخام: مربعات كبيرة بعروق وإطار نحاسي
def marble(s): n=pn(2,2,s,6,.55); n2=pn(3,3,s+50,6,.55); ve=1-np.abs(np.sin((xx*2+n*1.3)*np.pi)); ve2=1-np.abs(n2)*2.4; return np.clip(.93+.10*n-.30*np.clip(ve,0,1)**14-.25*np.clip(ve2,0,1)**16,0,1)
chk=((np.floor(xx*2)+np.floor(yy*2))%2); m=np.where(chk>0,marble(100),marble(200)*.58); tx=np.abs((xx*2)%1-.5);ty=np.abs((yy*2)%1-.5); e=np.maximum(tx,ty); gr=ss(.488,.494,e); dia=(np.abs(((xx*2+.5)%1)-.5)+np.abs(((yy*2+.5)%1)-.5)); br=ss(.105,.098,dia); c=np.stack([m,m*.985,m*.97],-1)*(1-.55*gr[...,None]); c=c*(1-br[...,None])+np.array([.95,.74,.42],f)*br[...,None]; save('marble',c,-gr*.15+br*.05,.13+.35*gr+.12*br,1.0)
# مخمل: ملمس وبر ناعم
p=pn(64,64,300,2,.6); q=pn(5,5,310,4); save('velvet',.90+.07*q+.05*p,p*.12+q*.03,.82+.1*q,1.2,76)
# جلد
d=np.full((N,N),9.,f); d2=d.copy(); G=34; rg=np.random.default_rng(9); ox,oy=rg.uniform(0,1,(G,G)),rg.uniform(0,1,(G,G)); cx=np.floor(xx*G).astype(int); cy=np.floor(yy*G).astype(int)
for a in(-1,0,1):
    for b in(-1,0,1):
        i=(cx+a)%G;j=(cy+b)%G; dd=np.hypot(cx+a+ox[j,i]-xx*G,cy+b+oy[j,i]-yy*G); d2=np.where(dd<d,d,np.minimum(d2,dd)); d=np.minimum(d,dd)
cell=ss(0,.22,d2-d); save('leather',.72+.24*cell+.06*q,cell*.28,.42+.2*(1-cell),1.0,76)
# ورق جدران دمشقي
def dam(u,v):
    u=np.abs(u); r=np.hypot(u*1.25,v); a=np.arctan2(v,u+1e-6); leaf=np.zeros_like(u)
    for (cx0,cy0,an,l,w_) in((.0,.30,1.57,.17,.07),(.12,.16,.9,.16,.055),(.2,-.02,.25,.15,.05),(.13,-.2,-.75,.17,.055),(.0,-.33,-1.57,.13,.06),(.07,.02,1.2,.10,.04),(.29,.17,1.9,.10,.035),(.27,-.2,-.1,.1,.035)):
        x=u-cx0;y=v-cy0; X=x*np.cos(an)+y*np.sin(an);Y=-x*np.sin(an)+y*np.cos(an); leaf=np.maximum(leaf,1-ss(.85,1.1,np.hypot(X/l,Y/(w_*(1-.55*X/l)+1e-4))))
    sc=np.abs(np.hypot(u-.33,np.abs(v)-.36)-.10); leaf=np.maximum(leaf,1-ss(.008,.02,sc)*1.0) if True else leaf; ogee=np.abs(u-(.36+.10*np.cos(v*2*np.pi))); return np.clip(np.maximum(leaf,1-ss(.006,.016,ogee)),0,1)
n=2; U=xx*n;Vv=yy*n; a=dam((U%1)-.5,(Vv%1)-.5); b=dam(((U+.5)%1)-.5,((Vv+.5)%1)-.5)*0; D=np.maximum(a,b); wv=pn(128,128,500,1); save('wall',.60+.34*D+.03*wv,D*.10+wv*.03,.72-.38*D,1.0,80)
# سجادة ممر: زخرفة + إطار
u=xx-.5; v=yy; med=dam(u*1.15,(v%1)-.5); bd=ss(.36,.372,np.abs(u))*(1-ss(.392,.404,np.abs(u))); bd2=ss(.42,.43,np.abs(u))*(1-ss(.47,.48,np.abs(u))); st=(np.abs(((v*12)%1)-.5)+np.abs((np.abs(u)-.45)*12)<.32); gold=np.clip(np.maximum(med*(np.abs(u)<.35),np.maximum(bd,bd2*st)),0,1); wv=pn(96,96,600,2,.7); base=.62+.1*wv; c=np.stack([base]*3,-1)*(1-gold[...,None])+np.array([1.5,1.18,.62],f)*.8*gold[...,None]*(.9+.2*wv[...,None]); save('carpet',c/1.35,gold*.06+wv*.16,.93-.1*gold,1.2,82)
# سجادة دائرية
r=np.hypot(xx-.5,yy-.5)*2; th=np.arctan2(yy-.5,xx-.5); k=16; pet=np.zeros_like(xx)
for (rr,kk,ww) in((.28,8,.13),(.52,12,.10),(.76,20,.07)): a=((th*kk/(2*np.pi))%1-.5)*2*np.pi/kk*rr; pet=np.maximum(pet,1-ss(.8,1.1,np.hypot(a/(ww*.55),(r-rr)/ww))); 
rings=sum((1-ss(.006,.014,np.abs(r-q))) for q in(.10,.14,.405,.64,.665,.87,.9,.97)); gold=np.clip(np.maximum(pet*.85,rings),0,1); c=np.stack([base]*3,-1)*(1-gold[...,None])+np.array([1.2,.94,.5],f)*gold[...,None]; save('carpetR',c/1.35,gold*.06+wv*.16,np.full_like(xx,.9),1.2,80)
# سقف: سماء مرسومة بالذهب
N=1024; yy,xx=np.mgrid[0:N,0:N].astype(f)/N; bg=np.stack([.055+.03*pn(3,3,700,4),.085+.045*pn(3,3,710,4),.215+.07*pn(3,3,720,4)],-1); gold=np.zeros((N,N),f); rg=np.random.default_rng(12); pts=rg.uniform(0,1,(70,2)); 
def dist(px,py): dx=np.abs(xx-px);dx=np.minimum(dx,1-dx);dy=np.abs(yy-py);dy=np.minimum(dy,1-dy); return dx,dy
for i,(px,py) in enumerate(pts): dx,dy=dist(px,py); s=.006+.010*rg.uniform(); rr=np.hypot(dx,dy); star=np.exp(-(rr/s*1.9)**2)+np.exp(-(dx/s*.55)**2-(dy/s*6)**2)+np.exp(-(dy/s*.55)**2-(dx/s*6)**2); gold=np.maximum(gold,np.clip(star,0,1))
for i in range(len(pts)):
    o=np.argsort(np.hypot(*(pts-pts[i]).T))[1:3]
    for j in o[:1+(i%2)]:
        a,b=pts[i],pts[j]; 
        if np.hypot(*(a-b))>.2: continue
        ab=b-a; t=np.clip(((xx-a[0])*ab[0]+(yy-a[1])*ab[1])/(ab@ab),.08,.92); gold=np.maximum(gold,.55*(1-ss(.0006,.0016,np.hypot(xx-a[0]-ab[0]*t,yy-a[1]-ab[1]*t))))
for q in(.06,.94): gold=np.maximum(gold,.8*(1-ss(.002,.0035,np.abs(xx-q))))
c=bg*(1-gold[...,None])+np.array([1.0,.74,.36],f)*gold[...,None]; save('ceil',c,gold*.08,.62-.34*gold,1.0,86)
# أوراق الساكورا (شفافية)
N=256; yy,xx=np.mgrid[0:N,0:N].astype(f)/N; A=np.zeros((N,N),f); L=np.zeros((N,N),f); rg=np.random.default_rng(3)
for i in range(15):
    cx0,cy0=rg.uniform(.2,.8,2); s=rg.uniform(.10,.16); ro=rg.uniform(0,6); X=xx-cx0;Y=yy-cy0; r=np.hypot(X,Y); th=np.arctan2(Y,X)+ro; R5=s*(.62+.38*np.abs(np.cos(th*2.5))**.6)*(1-.16*np.exp(-((np.abs(np.cos(th*2.5))-1)/.03)**2)); m=1-ss(-.008,.004,r-R5); sh=.78+.3*np.clip(r/s,0,1)-.35*np.exp(-(r/(s*.22))**2)+rg.uniform(-.06,.06); L=np.where(m>.5,sh,L); A=np.maximum(A,m)
L=np.where(A>.02,L,.95); im=np.dstack([np.clip(L,0,1)]*3+[A]); Image.fromarray((im*255).astype(np.uint8),'RGBA').save('packs/t_blos.webp',quality=82,method=6)
import glob,os; print(sum(os.path.getsize(x) for x in glob.glob('packs/[tn]_*.webp'))//1024,'KB')

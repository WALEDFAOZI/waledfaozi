# كتابة ملفات MIDI وعزفها بمكتبة أصوات FluidR3 ثم مزجها
import struct,subprocess,os,sys,random,numpy as np
from scipy.signal import fftconvolve,butter,sosfilt
from scipy.io import wavfile
SR=44100; SF='/usr/share/sounds/sf2/FluidR3_GM.sf2'; WET=1.05; LEV=.42; TMP=os.environ.get('MTMP','/tmp/music'); os.makedirs(TMP,exist_ok=True)
def vl(n):
    b=[n&127]; n>>=7
    while n: b.append((n&127)|128); n>>=7
    return bytes(reversed(b))
class Stem:
    def __init__(s,name,prog,gain=1,pan=0,rev=.3,ch=0,lp=0,hp=0,bank=0): s.__dict__.update(name=name,prog=prog,gain=gain,pan=pan,rev=rev,ch=ch,lp=lp,hp=hp,N=[],C=[])
    def n(s,t,d,p,v=70): s.N.append((t,d,p,v))
    def cc(s,t,c,v): s.C.append((t,c,int(max(0,min(127,v)))))
    def swell(s,t,d,a,b,c=None,k=10):
        # نفَس الوتريات: صعود ثم نزول
        for i in range(k+1):
            x=i/k; v=a+(b-a)*x if c is None else (a+(b-a)*min(1,x*2) if x<.5 else b+(c-b)*(x-.5)*2); s.cc(t+d*x,11,v)
def midi(stem,tempo,rnd,jit):
    T=480; ev=[]
    for b,bpm in tempo: ev.append((int(b*T),0,b'\xff\x51\x03'+struct.pack('>I',int(6e7/bpm))[1:]))
    c=stem.ch; ev.append((0,1,bytes([0xC0|c,stem.prog])));
    for t,k,v in stem.C: ev.append((max(0,int(t*T)),1,bytes([0xB0|c,k,v])))
    for t,d,p,v in stem.N:
        o=rnd.gauss(0,jit); a=max(0,int((t+o)*T)); v=int(max(8,min(124,v+rnd.gauss(0,3)))); ev.append((a,3,bytes([0x90|c,p,v]))); ev.append((a+max(20,int(d*T)),2,bytes([0x80|c,p,0])))
    ev.sort(key=lambda e:(e[0],e[1])); o=b''; l=0
    for t,_,m in ev: o+=vl(t-l)+m; l=t
    o+=vl(0)+b'\xff\x2f\x00'; return b'MThd'+struct.pack('>IHHH',6,0,1,T)+b'MTrk'+struct.pack('>I',len(o))+o
def secs(tempo,beat):
    s=0
    for i,(b,bpm) in enumerate(tempo):
        e=tempo[i+1][0] if i+1<len(tempo) else 1e9
        if beat<=b: break
        s+=(min(beat,e)-b)*60/bpm
    return s
def ir(T=3.6,seed=4,dark=.55):
    r=np.random.default_rng(seed); n=int(T*SR); t=np.arange(n)/SR; out=[]
    for h in range(2):
        x=r.standard_normal(n)*np.exp(-t*6.9/T)*np.minimum(1,t/.018); y=np.zeros(n); 
        lo=sosfilt(butter(2,1700,'low',fs=SR,output='sos'),x); mi=sosfilt(butter(2,5200,'low',fs=SR,output='sos'),x); y=lo*.8+mi*dark*np.exp(-t*1.8); y=sosfilt(butter(2,170,'high',fs=SR,output='sos'),y); out.append(y/np.sqrt((y**2).sum()))
    return np.stack(out,1)
def render(name,stems,tempo,beats,tail=4.5,seed=7,jit=.012,target=-17.5,out='music',kb=96,post=None):
    rnd=random.Random(seed); L=secs(tempo,beats); n=int((L+tail)*SR); mix=np.zeros((n,2)); send=np.zeros((n,2)); ps=[]
    for s in stems:
        f=f'{TMP}/{name}_{s.name}'; open(f+'.mid','wb').write(midi(s,tempo,rnd,jit if s.prog<200 else 0)); ps.append((s,f,subprocess.Popen(['fluidsynth','-ni','-q','-F',f+'.wav','-r',str(SR),'-g','0.6','-R','0','-C','0',SF,f+'.mid'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)))
    for s,f,p in ps:
        p.wait(); sr,x=wavfile.read(f+'.wav'); x=x.astype(np.float64)/32768; x=np.pad(x[:n],((0,max(0,n-len(x))),(0,0)))
        if s.lp: x=sosfilt(butter(2,s.lp,'low',fs=SR,output='sos'),x,axis=0)
        if s.hp: x=sosfilt(butter(2,s.hp,'high',fs=SR,output='sos'),x,axis=0)
        a=(s.pan+1)*np.pi/4; x=x*[np.cos(a)*1.414,np.sin(a)*1.414]*s.gain; mix+=x; send+=x*s.rev
    if post: post(mix,send,L)
    I=ir(); wet=np.stack([fftconvolve(send[:,h],I[:,h])[:n] for h in(0,1)],1); wet=wet*[1,1]*.72+wet[:,::-1]*.28; y=mix+wet*WET; e=np.sqrt(fftconvolve((y**2).mean(1),np.hanning(int(5*SR))/np.hanning(int(5*SR)).sum(),'same').clip(1e-9)); g=(e/np.percentile(e,70)).clip(.05,4)**-LEV; y=y*g[:,None];  y=sosfilt(butter(2,32,'high',fs=SR,output='sos'),y,axis=0)
    f=np.ones(n); m=int(.6*SR); f[-m:]=np.linspace(1,0,m)**1.5; y*=f[:,None]
    w=f'{TMP}/{name}.wav'; wavfile.write(w,SR,(y/np.abs(y).max()*.9).astype(np.float32)); r=subprocess.run(['ffmpeg','-hide_banner','-i',w,'-af','ebur128=framelog=quiet','-f','null','-'],capture_output=True,text=True).stderr; I_=float(r.split('I:')[-1].split('LUFS')[0]); g=target-I_; os.makedirs(out,exist_ok=True)
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i',w,'-af',f'volume={g:.2f}dB,alimiter=limit=0.89:attack=5:release=120:level=0','-map_metadata','-1','-fflags','+bitexact','-c:a','libmp3lame','-b:a',f'{kb}k','-joint_stereo','1','-write_xing','1',f'{out}/{name}.mp3'],check=True); print(name,'طول الدورة %.2f'%L,'الملف %.1fث'%(L+tail),os.path.getsize(f'{out}/{name}.mp3')//1024,'KB','LUFS قبل %.1f'%I_); return L

# عينات بيانو للعب: أربع نغمات، كل واحدة ٢.٦ ثانية، في ملف واحد
import sys,os,subprocess,struct,numpy as np
T=os.environ.get('MTMP','/tmp'); N=[62,74,80,86]; SF='/usr/share/sounds/sf2/FluidR3_GM.sf2'
def v(n):
    o=[n&127]; n>>=7
    while n: o.insert(0,(n&127)|128); n>>=7
    return bytes(o)
ev=b'\0\xc0\0'
for n in N: ev+=b'\0'+bytes([0x90,n,84])+v(int(2.5*960))+bytes([0x80,n,0])+v(int(1.5*960))+bytes([0xb0,64,0])
ev+=b'\0\xff\x2f\0'; open(T+'/keys.mid','wb').write(b'MThd'+struct.pack('>IHHH',6,0,1,480)+b'MTrk'+struct.pack('>I',len(ev))+ev)
subprocess.run(['fluidsynth','-ni','-q','-R','0','-C','0','-g','.8','-r','44100','-F',T+'/keys.wav','-T','wav',SF,T+'/keys.mid'],check=True)
x=np.frombuffer(subprocess.run(['ffmpeg','-loglevel','error','-i',T+'/keys.wav','-f','f32le','-ac','1','-'],capture_output=True).stdout,np.float32); R=44100; L=int(2.6*R); out=[]
for i in range(len(N)):
    s=x[int(i*4*R):int(i*4*R)+L].copy(); s*=.8/np.abs(s).max(); s[-int(.5*R):]*=np.linspace(1,0,int(.5*R))**1.5; out.append(s)
y=np.concatenate(out); subprocess.run(['ffmpeg','-y','-loglevel','error','-f','f32le','-ar','44100','-ac','1','-i','-','-c:a','libmp3lame','-b:a','48k','-write_xing','1','packs/keys.mp3'],input=y.astype(np.float32).tobytes(),check=True); print(os.path.getsize('packs/keys.mp3'),[round(float(np.abs(s[:2000]).max()),2) for s in out])

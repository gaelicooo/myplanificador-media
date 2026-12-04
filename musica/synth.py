import numpy as np, subprocess, imageio_ffmpeg, sys
SR=44100
rng=np.random.default_rng(7)
def env(n,a=0.005,d=0.3):
    t=np.arange(n)/SR; e=np.minimum(1,t/a)*np.exp(-t/d); return e
def tone(f,dur,kind="marimba",vol=0.3):
    n=int(dur*SR); t=np.arange(n)/SR
    if kind=="marimba": s=np.sin(2*np.pi*f*t)+0.25*np.sin(2*np.pi*4*f*t)*np.exp(-t/0.05); e=env(n,0.002,0.25)
    elif kind=="pluck": s=sum(np.sin(2*np.pi*f*k*t)/k**1.3 for k in range(1,7)); e=env(n,0.002,0.18)
    elif kind=="bell": s=np.sin(2*np.pi*f*t)+0.4*np.sin(2*np.pi*2.76*f*t)*np.exp(-t/0.3); e=env(n,0.002,0.6)
    elif kind=="bass": s=np.tanh(1.5*np.sin(2*np.pi*f*t)); e=env(n,0.005,0.35)
    elif kind=="pad": s=sum(np.sin(2*np.pi*f*(1+dt)*t) for dt in (-0.004,0,0.005))/3; e=np.minimum(1,t/0.3)*np.minimum(1,(dur-t)/0.3).clip(0)
    elif kind=="whistle": s=np.sin(2*np.pi*f*t+0.004*np.sin(2*np.pi*5*t)*f/5); e=np.minimum(1,t/0.03)*np.exp(-t/0.5)
    return vol*s*e
def kick(): n=int(0.25*SR);t=np.arange(n)/SR; return 0.9*np.sin(2*np.pi*(50+90*np.exp(-t/0.03))*t)*np.exp(-t/0.12)
def snare(): n=int(0.2*SR);t=np.arange(n)/SR; return 0.35*rng.standard_normal(n)*np.exp(-t/0.06)+0.2*np.sin(2*np.pi*190*t)*np.exp(-t/0.05)
def hat(v=0.12): n=int(0.05*SR);t=np.arange(n)/SR; x=rng.standard_normal(n); x=np.diff(np.r_[0,x]); return v*x*np.exp(-t/0.012)
def clap(): n=int(0.15*SR);t=np.arange(n)/SR; return 0.3*rng.standard_normal(n)*(np.exp(-t/0.04)+0.5*np.exp(-((t-0.012)%0.01)/0.003)*(t<0.03))
def m(note): return 440*2**((note-69)/12)
def render(bpm,bars,chords,mel_fn,inst,drums,pad=True,bass=True,swing=0.0):
    beat=60/bpm; total=int(bars*4*beat*SR)+SR*2; L=np.zeros(total); R=np.zeros(total)
    def add(sig,t,pan=0.0):
        i=int(t*SR); j=min(total,i+len(sig)); 
        L[i:j]+=sig[:j-i]*(1-pan)/1; R[i:j]+=sig[:j-i]*(1+pan)/1
    for b in range(bars):
        ch=chords[b%len(chords)]; t0=b*4*beat
        if pad:
            for k,nn in enumerate(ch): add(tone(m(nn),4*beat,"pad",0.07),t0,(k-1)*0.3)
        if bass:
            for q in range(4):
                if q in (0,2) or (q==3 and b%2): add(tone(m(ch[0]-12),beat*0.9,"bass",0.22),t0+q*beat)
        for (st,nn,du) in mel_fn(b,ch): add(tone(m(nn),du*beat+0.4,inst,0.18),t0+st*beat+ (swing*beat if (st*2)%2==1 else 0),0.2)
        for e in range(8):
            tt=t0+e*beat/2+(swing*beat if e%2 else 0)
            if "h" in drums: add(hat(0.10 if e%2 else 0.06),tt,-0.3)
        for q in range(4):
            tt=t0+q*beat
            if "k" in drums and q in (0,2): add(kick(),tt)
            if "s" in drums and q in (1,3): add(snare(),tt)
            if "c" in drums and q in (1,3): add(clap(),tt,0.1)
    x=np.stack([L,R],1); x/=np.abs(x).max()*1.12; return x
def save(x,name):
    pcm=(x*32767).astype(np.int16); raw=name+".raw"; pcm.tofile(raw)
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),"-y","-v","error","-f","s16le","-ar",str(SR),"-ac","2","-i",raw,"-af","afade=t=in:d=0.3,afade=t=out:st=%f:d=1.5"%(len(x)/SR-2),"-c:a","aac","-b:a","160k",name+".m4a"],check=True)
# 1) "curioso": marimba saltarina, 112 bpm, C - Am - F - G
C=[[60,64,67],[57,60,64],[53,57,60],[55,59,62]]
sc=[60,62,64,67,69,72,74,76]
def mel1(b,ch):
    pat=[(0,0),(0.5,2),(1,4),(1.5,2),(2,5),(3,4),(3.5,2)] if b%2==0 else [(0,4),(0.5,5),(1,7),(2,5),(2.5,4),(3,2)]
    base=sc.index(ch[0]) if ch[0] in sc else 0
    return [(s, ch[0]+12 if i==0 else sc[(base+d)%len(sc)]+ (12 if sc[(base+d)%len(sc)]<64 else 0), 0.5) for i,(s,d) in enumerate(pat)]
save(render(112,32,C,mel1,"marimba","khc",swing=0.06),"curioso_marimba")
# 2) "lofi": 85 bpm, Fmaj7-Em7-Dm7-Cmaj7, pluck suave
L2=[[53,57,60,64],[52,55,59,62],[50,53,57,60],[48,52,55,59]]
def mel2(b,ch):
    return [(0.5,ch[3]+12,1),(1.5,ch[2]+12,0.5),(2.5,ch[1]+12,1)] if b%2==0 else [(0,ch[2]+12,1.5),(2,ch[3]+12,0.5),(3,ch[1]+24,0.5)]
save(render(85,22,L2,mel2,"pluck","khs",swing=0.12),"lofi_suave")
# 3) "misterio divertido": 120 bpm, Am - F - Dm - E, campanitas
M=[[57,60,64],[53,57,60],[50,53,57],[52,56,59]]
def mel3(b,ch):
    return [(q*0.5,ch[(q%3)]+12,0.5) for q in range(8) if q not in (3,7)]
save(render(120,34,M,mel3,"bell","khc"),"misterio_campanitas")

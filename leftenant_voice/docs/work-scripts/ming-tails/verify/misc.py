import numpy as np, soundfile as sf
V="wip/ming-tails/verify"; sr=44100
def db(x): return 20*np.log10(np.sqrt((x**2).mean())+1e-9)
for n in ("ming-slow","ming-slowref_tts","ming-slowref_tts-fixed"):
    a,_=sf.read(f"{V}/{n}.wav"); fr=int(.05*sr); lv=np.array([db(a[i:i+fr]) for i in range(0,len(a)-fr,fr)])
    q=lv<-60; best=cur=0
    for x in q: cur=cur+1 if x else 0; best=max(best,cur)
    z=np.abs(a)<1e-6; b2=c2=0
    for x in z[::441]: c2=c2+1 if x else 0; b2=max(b2,c2)
    print(n,"dur",round(len(a)/sr,2),"peak",round(float(np.abs(a).max()),4),"longest run below -60 dB (s)",round(best*.05,2),"longest near-zero run (s)",round(b2*.01,2))
b,_=sf.read("wip/ming-tails/before-slowref_tts.wav"); m,_=sf.read(f"{V}/ming-slowref_tts.wav"); n=min(len(b),len(m))
print("before wav vs slowref mp3 decode: len",len(b),len(m),"corr",float(np.corrcoef(b[:n],m[:n])[0,1]))

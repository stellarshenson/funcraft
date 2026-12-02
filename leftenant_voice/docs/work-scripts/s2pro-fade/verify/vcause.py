import sys, glob, numpy as np, soundfile as sf
def v(a):
    s=600; p=np.mean(a[:len(a)//s*s].reshape(-1,s)**2,axis=1); p=p[10*np.log10(p+1e-12)>-50]; return 10*np.log10(p.mean())
for f in sorted(glob.glob("wip/s2pro-fade/cause/*.wav")):
    a,r=sf.read(f); n=int(5*r)
    print(f.split('/')[-1], f"{len(a)/r:.1f}s", [round(v(a[i:i+n]),1) for i in range(0,len(a)-n//2,n)] if "sent" not in f else round(v(a),1))

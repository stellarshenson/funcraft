import glob, numpy as np, soundfile as sf
def fl(a,r):
    s=int(.025*r); p=np.mean(a[:len(a)//s*s].reshape(-1,s)**2,axis=1); return 10*np.log10(p+1e-12)
rows=[]
for v in ["plain","a4","b3","a3"]:
    d=[];g=[]
    for f in sorted(glob.glob(f"wip/s2pro-fade/pieces/{v}-p*s*.wav")):
        a,r=sf.read(f); b,_=sf.read(f.replace("/pieces/","/pieces-leveled/"))
        la,lb=fl(a,r),fl(b,r); k=la>-90
        # in-piece quiet frames (10th pct of frames louder than -90 dB)
        pa,pb=np.percentile(la[k],10),np.percentile(lb[k],10); d.append(pb-pa)
        g.append(np.mean(lb[k]-la[k]))
    print(v,"gain range %.1f..%.1f"%(min(g),max(g)),"10th-pct frame change per piece %.1f..%.1f"%(min(d),max(d)))

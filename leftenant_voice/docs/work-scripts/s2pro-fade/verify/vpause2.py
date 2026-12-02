import glob, numpy as np, soundfile as sf
def fl(a,r):
    s=int(.025*r); p=np.mean(a[:len(a)//s*s].reshape(-1,s)**2,axis=1); return 10*np.log10(p+1e-12)
for v in ["plain","a4","b3","a3"]:
    best=None
    for f in sorted(glob.glob(f"wip/s2pro-fade/pieces/{v}-p*s*.wav")):
        a,r=sf.read(f); b,_=sf.read(f.replace("/pieces/","/pieces-leveled/")); la,lb=fl(a,r),fl(b,r)
        g=lb.mean()-la.mean()
        if best is None or g>best[0]: best=(g,f.split('/')[-1],np.percentile(la,10),np.percentile(lb,10),np.sum(la<-60)/len(la))
    print(v,"largest gain %.1f %s 10thpct %.1f -> %.1f dBFS, frames<-60dB %.2f"%best)
    ps=[]
    for f in sorted(glob.glob(f"wip/s2pro-fade/pieces/{v}-p*s*.wav")):
        a,r=sf.read(f); la=fl(a,r); ps.append(np.percentile(la,10))
    print("  pieces 10th pct range",round(min(ps),1),round(max(ps),1))

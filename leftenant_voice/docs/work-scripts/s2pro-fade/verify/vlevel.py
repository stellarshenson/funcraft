import sys, json, re, numpy as np, soundfile as sf
sys.path.insert(0,"src"); sys.path.insert(0,"src/fish")
from measure_fish import map_words
from wer import words
from speak_text import split_sentences
asr=json.load(open("wip/s2pro-fade/verify/asr.json"))
txt=open("tmp/workflows/ming-status/status-plain.txt").read()
paras=[" ".join(b.split()) for b in re.split(r"\n\s*\n",txt) if b.strip()]
sents=[(n,words(s)) for n,p in enumerate(paras,1) for s in split_sentences(p)]
ALL=[w for _,s in sents for w in s]
def vdb(a,r):
    s=int(.025*r); p=np.mean(a[:len(a)//s*s].reshape(-1,s)**2,axis=1); p=p[10*np.log10(p+1e-12)>-50]; return 10*np.log10(p.mean())
res={}
for wav,h in asr.items():
    a,r=sf.read(wav); m=map_words(ALL,h["words"]); ws=h["words"]
    i=0; lv=[]
    for n,s in sents:
        idx=[m[j] for j in range(i,i+len(s)) if j in m]; i+=len(s)
        if not idx: continue
        t0,t1=ws[min(idx)]["start"],ws[max(idx)]["end"]
        lv.append((n,vdb(a[int(t0*r):int(t1*r)],r)))
    per={n:[v for k,v in lv if k==n] for n in sorted({k for k,_ in lv})}
    allv=[v for _,v in lv]
    # first/last sentence of each paragraph
    res[wav.split('/')[-1]]={"n_sent":len(lv),"para_range":{n:round(max(v)-min(v),1) for n,v in per.items()},"file_range":round(max(allv)-min(allv),1),
      "min":round(min(allv),1),"max":round(max(allv),1),"first_last_para":{n:(round(v[0],1),round(v[-1],1)) for n,v in per.items()}}
    print(wav.split('/')[-1],json.dumps(res[wav.split('/')[-1]]))
json.dump(res,open("wip/s2pro-fade/verify/levels.json","w"),indent=1)

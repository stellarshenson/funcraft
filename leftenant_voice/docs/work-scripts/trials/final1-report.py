import json,re,sys
sys.path.insert(0,'src')
from wer import word_error_rate
import soundfile as sf, numpy as np
h=json.load(open('wip/trials/final1-words.json')); sp=json.load(open('wip/trials/final1-speaker.json'))
txt=open('texts/inspiring-speech-controlled.txt').read()
clean=re.sub(r"\{[^}]*\}|\[[^\]]*\]","",txt)
for v in ['dijkstra','vesemir','setrakian','grimaldus']:
    print('==',v)
    for r in json.load(open(f'wip/trials/ctl-{v}-table.json')):
        print(r['paragraph'],r['task'],'wer',r['wer'],'own',r['similarity_own'],'max_other',r['similarity_max_other'],'wps',r['words_per_second'],'dB',r['level_dbfs'])
    o=f'out/inspiring-speech-{v}-controlled.wav'
    a,rate=sf.read(o)
    sil=(np.abs(a)<0.002).astype(np.int8)
    e=np.flatnonzero(np.diff(np.concatenate(([0],sil,[0]))))
    best=max((b-a_ for a_,b in zip(e[::2],e[1::2])),default=0)
    print('FILE',round(len(a)/rate,1),'peak',round(float(np.abs(a).max()),3),'maxsil',round(best/rate,2),'wer',round(word_error_rate(clean,h[o]),3),'own',round(sp[o][v],3),'maxother',round(max(s for k,s in sp[o].items() if k!=v),3))
    print('tags',[(t['tag'],t['audible']) for t in json.load(open(f'wip/trials/tags-{v}.json'))])
    for p in (2,4,5,6): print('  p',p,h[f'wip/trials/ctl-{v}/p-{p:02d}.wav'][:90])

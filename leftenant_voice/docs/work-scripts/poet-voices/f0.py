import librosa, numpy as np
y,sr = librosa.load("wip/voices/cosmo/full-16k.wav", sr=16000)
for a,b in [(11,53),(57,100),(101,109),(126,134),(136,147),(172,178),(186,195),(226,234)]:
    f0,v,_ = librosa.pyin(y[a*sr:b*sr], fmin=60, fmax=400, sr=sr)
    f=f0[~np.isnan(f0)]
    print(a,b,"median f0",np.median(f),"p10",np.percentile(f,10),"p90",np.percentile(f,90))

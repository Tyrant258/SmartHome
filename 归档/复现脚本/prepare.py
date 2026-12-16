"""从公开源文件构造独立训练与测试分区。命令行见 README。"""
import csv, io, zipfile, tarfile, json, sys, hashlib
from pathlib import Path
from collections import Counter, defaultdict
import numpy as np
R=Path(sys.argv[1] if len(sys.argv)>1 else 'raw')
OUT=Path('data')
WORDS=['Quieter','Play','Switch off the lights','Bring the newspaper','Lights on','Turn the lights on in the kitchen']
def sound(file):
    import librosa
    x,_=librosa.load(file,sr=16000,mono=True)
    if len(x)<1600 or np.max(abs(x))<1e-5: raise ValueError('无有效语音')
    x=librosa.effects.trim(x,top_db=26,frame_length=512,hop_length=160)[0][:48000]
    # 对每个频带扣除较低分位数噪声底，再将时长归一化。
    m=librosa.feature.melspectrogram(y=x,sr=16000,n_fft=512,hop_length=160,n_mels=40,fmin=60,fmax=7800)
    m=np.maximum(m-.7*np.quantile(m,.1,axis=1,keepdims=True),1e-9)
    m=librosa.power_to_db(m,ref=np.max,top_db=70)
    return np.array([np.interp(np.linspace(0,len(v)-1,96),np.arange(len(v)),v) for v in (m-m.mean())/(m.std()+1e-5)],np.float32)
def relative(p,base,visible=None):
    p=np.array(p,float)-base
    if visible is not None:p[~visible]=0
    return (p/(np.abs(p).max()+1e-8)).astype('f')
def visual(rgb,hand=True,detector=None):
    from contextlib import nullcontext
    import mediapipe as mp
    if hand:
        with (nullcontext(detector) if detector is not None else mp.solutions.hands.Hands(static_image_mode=True,max_num_hands=1)) as detector:
            pts=detector.process(rgb).multi_hand_landmarks
            if not pts:raise ValueError('请把手掌放到画面中心')
            a=np.array([(p.x*rgb.shape[1],p.y*rgb.shape[0]) for p in pts[0].landmark])
            return relative(a,a[0]).T
    with (nullcontext(detector) if detector is not None else mp.solutions.pose.Pose(static_image_mode=True)) as detector:
        pts=detector.process(rgb).pose_landmarks
        if not pts:raise ValueError('请拍摄全身')
        a=np.array([(p.x,p.y,p.visibility) for p in pts.landmark])[[0,2,5,7,8,11,12,13,14,15,16,23,24,25,26,27,28]]
        if min(a[[5,6,11,12,13,14],2])<.5:raise ValueError('请确保肩、髋、膝可见')
        return relative(a[:,:2],a[11:13,:2].mean(0),a[:,2]>.5).T
def make():
    OUT.mkdir(exist_ok=True)
    arrays=defaultdict(list); manifest=[]; rng=np.random.default_rng(42); seen=set()
    def add(kind,part,x,y,identity):
        x=np.asarray(x,dtype='f')
        if not np.isfinite(x).all():raise ValueError(identity)
        digest=hashlib.sha256(x.tobytes()).hexdigest()
        if digest in seen:return False
        seen.add(digest)
        arrays[kind+part].append(x);arrays[kind+part+'y'].append(int(y))
        manifest.append([kind,part,identity,int(y),digest]);return True
    for part in ['train','test']:
        rows=list(csv.DictReader(open(R/(part+'.csv'),encoding='utf-8-sig')))
        if part=='train': sp={r['speakerId'] for r in rows}
        else:assert sp.isdisjoint({r['speakerId'] for r in rows})
        for r in rows:
            if r['transcription'] in WORDS:
                add('audio',part,sound(R/'fluent_speech_commands_dataset'/r['path']),WORDS.index(r['transcription']),r['path'])
        with tarfile.open(R/('librispeech.tar.gz' if part=='train' else 'openslr.tar.gz'),'r|gz') as t:
            per=Counter()
            for m in t:
                if m.name.endswith('.flac'):
                    s=m.name.split('/')[2]
                    if per[s]>=6:continue
                    add('audio',part,sound(io.BytesIO(t.extractfile(m).read())),6,m.name);per[s]+=1
                    if sum(per.values())>=(96 if part=='train' else 24):break
        print(part,'audio',Counter(arrays['audio'+part+'y']),flush=True)
    hand=np.loadtxt(R/'key.csv',delimiter=',')
    # 按类别内的连续行留出尾段，避免逐帧随机划分。
    for c in range(4):
        ids=np.flatnonzero(hand[:,0]==c)
        for n,i in enumerate(ids):
            add('hand','train' if n<int(.8*len(ids)) else 'test',hand[i,1:].reshape(21,2).T,c,'key.csv#'+str(i+1))
    with zipfile.ZipFile(R/'coco-pose.zip') as z:
        for part,sub,limit in [('train','train2017',420),('test','val2017',85)]:
            count=Counter()
            for name in sorted(z.namelist()):
                if '/'+sub+'/' not in name or not name.endswith('.txt'):continue
                for j,line in enumerate(z.read(name).splitlines()):
                    v=np.fromstring(line.decode(),sep=' ')
                    if len(v)!=56:continue
                    a=v[5:].reshape(17,3);p=a[:,:2]
                    if min(a[[5,6,9,10,11,12,13,14,15,16],2])<1:continue
                    shoulder,hip,knee,ankle=[p[k:k+2].mean(0) for k in [5,11,13,15]]
                    h=hip[1]-shoulder[1]
                    if h<.07:continue
                    if p[9:11,1].min()<shoulder[1]-.1*h:c=2
                    elif knee[1]-hip[1]<.38*h and ankle[1]-knee[1]>.35*h:c=0
                    elif knee[1]-hip[1]>.62*h and ankle[1]-knee[1]>.5*h:c=1
                    else:continue
                    if count[c]<limit:
                        count[c]+=add('pose',part,relative(p,hip,a[:,2]>0).T,c,name+'#'+str(j+1))
                        break
                if sum(count.values())==3*limit:break
            print(part,'pose',count,flush=True)
    with zipfile.ZipFile(R/'occ.zip') as z:
        for part,name in [('train','datatraining.txt'),('test','datatest.txt')]:
            for row in list(csv.reader(io.StringIO(z.read(name).decode())))[1:]:
                add('env',part,row[2:5],row[-1],name+'#'+row[1])
    with zipfile.ZipFile(R/'har.zip') as outer,zipfile.ZipFile(io.BytesIO(outer.read('UCI HAR Dataset.zip'))) as z:
        for part in ['train','test']:
            def read(k):return np.loadtxt(io.BytesIO(z.read('UCI HAR Dataset/'+part+'/'+k+'_'+part+'.txt')))
            for i,(x,y) in enumerate(zip(read('X'),read('y'))):
                add('har',part,x[:6],y-1,'X_'+part+'.txt#'+str(i+1))
    with open(OUT/'manifest.csv','w',newline='',encoding='utf-8-sig') as f:
        csv.writer(f).writerows([['modality','split','source','label','feature_sha256']]+manifest)
    print(Counter((r[0],r[1]) for r in manifest))
    np.savez_compressed(OUT/'samples.npz',**arrays)
if __name__=='__main__':make()

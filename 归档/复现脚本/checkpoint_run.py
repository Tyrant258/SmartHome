"""归档复现实验。在融合阶段保存第 1 和 34 轮参数与训练曲线。"""
"""公开单模态样本训练 + 按场景脚本配对的特征级融合实验。"""
import csv,json
from pathlib import Path
import numpy as np, torch
from torch import nn
from torch.nn import functional as F
from sklearn.metrics import confusion_matrix
from sklearn.tree import DecisionTreeClassifier
from prepare import WORDS
torch.set_num_threads(2)
M=Path('model')
# 休息、观影、睡眠、阅读、会客、用餐 → 手型、身体几何类别
PAIR=[(1,0),(3,0),(1,1),(2,0),(0,2),(0,1)]
class Audio(nn.Module):
    def __init__(self):
        super().__init__()
        seq=[];c=1
        for k in [12,24,32]:
            seq.extend([nn.Conv2d(c,k,3,padding=1),nn.BatchNorm2d(k),nn.ReLU(),nn.MaxPool2d(2)])
            c=k
        self.cnn=nn.Sequential(*seq)
        self.lstm=nn.LSTM(160,24,batch_first=True,bidirectional=True)
        self.head=nn.Linear(48,7)
    def encode(self,x):
        x=self.cnn(x[:,None]).flatten(1,2).transpose(1,2)
        return self.lstm(x)[0].mean(1)
    def forward(self,x):return self.head(self.encode(x))
class Points(nn.Module):
    def __init__(self,n,k):
        super().__init__()
        self.encoder=nn.Sequential(nn.Conv1d(2,24,3,padding=1),nn.ReLU(),
            nn.Conv1d(24,24,3,padding=1),nn.ReLU(),nn.Flatten(),nn.Linear(24*n,24),nn.ReLU())
        self.head=nn.Linear(24,k)
    def encode(self,x):return self.encoder(x)
    def forward(self,x):return self.head(self.encode(x))
def nets():return dict(audio=Audio(),hand=Points(21,4),pose=Points(17,3))
def fit(model,x,y,epochs,lr=.003):
    opt=torch.optim.AdamW(model.parameters(),lr=lr)
    curve=[]
    for epoch in range(epochs):
        for i in torch.randperm(len(x)).split(48):
            inp=x[i]
            if isinstance(model,Audio):
                inp=inp+torch.randn_like(inp)*.07
                j=torch.randint(0,37,()).item();inp[:,j:j+3]=0
            elif isinstance(model,Points):inp=inp+torch.randn_like(inp)*.012
            loss=F.cross_entropy(model(inp),y[i])
            opt.zero_grad();loss.backward();opt.step()
        if epochs==34:
            with torch.no_grad():
                output=model(x)
                curve.append([epoch+1,F.cross_entropy(output,y).item(),float((output.argmax(1)==y).float().mean())])
            if epoch in (0,33):
                ckpt={**partial, "layers":[(l.weight,l.bias) for l in (model[0],model[2])]}
                with open(f"fusion_{epoch+1:02d}.json","w") as f: json.dump(ckpt,f,default=plain,separators=(',',':'))
    if curve:
        with open("training_curve.csv","w",newline="") as f:csv.writer(f).writerows([["epoch","train_loss","train_accuracy"]]+curve)
    model.eval()
def metric(y,p):
    return dict(correct=int((y==p).sum()),n=len(y),accuracy=float((y==p).mean()),confusion=confusion_matrix(y,p).tolist())
def plain(obj):
    if isinstance(obj,torch.Tensor):return obj.detach().numpy().tolist()
    if isinstance(obj,np.ndarray):return obj.tolist()
    raise TypeError()
def main():
    torch.manual_seed(42);rng=np.random.default_rng(42);M.mkdir(exist_ok=True)
    a=dict(np.load('data/samples.npz'));model=nets();stats={};bundle={'prototypes':{},'pair':PAIR,'words':WORDS}
    codes={};pred={}
    for kind,net in model.items():
        x,y=[torch.tensor(a[kind+'train'+s]) for s in ('','y')]
        fit(net,x,y,26 if kind=='audio' else 16)
        torch.save(net.state_dict(),M/(kind+'.pt'))
        for part in ['train','test']:
            key=kind+part
            with torch.no_grad():
                code=net.encode(torch.tensor(a[key]))
                pred[key]=net.head(code).argmax(1).numpy()
                codes[key]=F.normalize(code,dim=1).numpy()
        stats[kind]=metric(a[key+'y'],pred[key]);print(kind,stats[kind],flush=True)
        # 应用使用训练集类别中心作为手动输入的代表特征。
        bundle['prototypes'][kind]=[codes[kind+'train'][y==c].mean(0) for c in range(int(y.max())+1)]
    mu=a['envtrain'].mean(0);sd=a['envtrain'].std(0)
    for part in ['train','test']:
        key='env'+part
        codes[key]=np.clip((a[key]-mu)/sd,-3,3)
    tree=DecisionTreeClassifier(max_depth=4,min_samples_leaf=30,random_state=42).fit(codes['envtrain'],a['envtrainy'])
    stats['env']=metric(a['envtesty'],tree.predict(codes['envtest']));print('env',stats['env'])
    t=tree.tree_
    bundle['env']=dict(mean=mu,sd=sd,left=t.children_left,right=t.children_right,feature=t.feature,threshold=t.threshold,occupied=(t.value[:,0,1]/t.value[:,0].sum(1)))
    # 先拆分数据再构造配对。每段语音在对应分区只使用一次。
    def pairs(part):
        y=a['audio'+part+'y'];sel=np.where(y<6)[0]
        pool={k:[np.flatnonzero(a[k+part+'y']==c) for c in range(n)] for k,n in [('hand',4),('pose',3)]}
        xx=[];index=[]
        for i in sel:
            h,p=PAIR[y[i]]
            # 两种视觉线索各自有 15% 随机扰动，室内光照不参与标签分配
            if rng.random()<.15:h=rng.integers(4)
            if rng.random()<.15:p=rng.integers(3)
            j=rng.choice(pool['hand'][h]);l=rng.choice(pool['pose'][p]);e=rng.integers(len(codes['env'+part]))
            xx.append(np.concatenate([codes['audio'+part][i],codes['hand'+part][j],codes['pose'+part][l],codes['env'+part][e]*.05]))
            index.append([part,i,j,l,e,y[i]])
        return torch.tensor(np.stack(xx)),torch.tensor(y[sel]),index
    x,y,idx=pairs('train');xt,yt,idt=pairs('test')
    with open('data/pairs.csv','w',newline='') as f:
        csv.writer(f).writerows([['split','audio','hand','pose','env','scene']]+idx+idt)
    fusion=nn.Sequential(nn.Linear(99,32),nn.ReLU(),nn.Linear(32,6))
    global partial
    partial=bundle
    fit(fusion,x,y,34)
    bundle['layers']=[(l.weight,l.bias) for l in (fusion[0],fusion[2])]
    with torch.no_grad():
        prob=fusion(xt).softmax(1).numpy();yy=yt.numpy()
    stats['fusion']=metric(yy,prob.argmax(1))
    pa=pred['audiotest'][a['audiotesty']<6]
    stats['voice_only']=metric(yy,pa)
    choice=np.where((prob.max(1)>=.70)&(pa!=6),prob.argmax(1),6)
    stats['scene']=metric(yy,choice)
    stats['scene']['rejected']=int(sum(choice==6))
    stats['scene']['wrong_commands']=int(sum((choice!=6)&(choice!=yy)))
    stats['scene']['wrong_rate']=stats['scene']['wrong_commands']/len(yy)
    for k in ['fusion','scene']:print(k,stats[k])
    with open(M/'bundle.json','w') as f:json.dump(bundle,f,default=plain,separators=(',',':'))
    Path('metrics.json').write_text(json.dumps(stats,indent=2))
    with open('data/predictions.csv','w',newline='') as f:
        csv.writer(f).writerows([['true','audio','fusion','confidence','scene_6_is_reject'],*zip(yy,pa,prob.argmax(1),prob.max(1),choice)])
if __name__=='__main__':main()

"""下载公开数据到 raw/。仅在已阅读上游许可、用于非商业学术实验时执行。"""
from pathlib import Path
import tarfile,shutil,hashlib,urllib.request,sys
URLS={
'key.csv':('https://raw.githubusercontent.com/kinivi/hand-gesture-recognition-mediapipe/main/model/keypoint_classifier/keypoint.csv','b26bd6a7cf83b5658ff19d998844a0208432ffbcf3f91acd1bbd4cd73ab54059'),
'occ.zip':('https://archive.ics.uci.edu/static/public/357/occupancy+detection.zip','4ae3f46aa98eedff564a9f6924d1635173e2fd2c816004342a9be93076d3a81a'),
'har.zip':('https://archive.ics.uci.edu/static/public/240/human+activity+recognition+using+smartphones.zip','c00b803081a5c797cd5e4b83700a9810b38d53d9d84e01917e090e1fdbc81031'),
'coco-pose.zip':('https://github.com/ultralytics/assets/releases/download/v0.0.0/coco2017labels-pose.zip','a088116a01f10202d3697467a1d43b26c1cfe3f76dc997ac3f57f6a0c0bece86'),
'librispeech.tar.gz':('https://www.openslr.org/resources/31/dev-clean-2.tar.gz','176ec501490eced2d6c1f89f4f0ddc7dfe799e649e5322f8ba49fe3ff50c8012'),
'openslr.tar.gz':('https://www.openslr.org/resources/12/test-clean.tar.gz','39fde525e59672dc6d1551919b1478f724438a95aa55f874b576be21967e6c23'),
'fluent.tar.gz':('https://huggingface.co/datasets/leo19941227/fluent_speech_commands/resolve/main/fluent.tar.gz','c9fd67f2efa078daa84daddcad2de937eb96581c140e3131ed8cd06fbae9ba1b'),
'handimg':('https://storage.googleapis.com/mediapipe-tasks/hand_landmarker/woman_hands.jpg',None),
'poseimg':('https://storage.googleapis.com/mediapipe-assets/pose.jpg',None)}
def download(root):
    root.mkdir(exist_ok=True)
    for name,(url,expected) in URLS.items():
        path=root/name
        if not path.exists():
            print('下载',name,flush=True)
            tmp=root/(name+'.part')
            with urllib.request.urlopen(url,timeout=180) as src,tmp.open('wb') as dest:
                shutil.copyfileobj(src,dest)
            tmp.replace(path)
        if expected:
            with path.open('rb') as f:
                if hashlib.file_digest(f,'sha256').hexdigest()!=expected:raise ValueError(name+' 与实验版本不匹配，请核对来源与版本')
    with tarfile.open(root/'fluent.tar.gz') as z:
        z.extractall(root,filter='data')
    for part in ('train','test'):
        shutil.copyfile(root/'fluent_speech_commands_dataset'/('data/'+part+'_data.csv'),root/(part+'.csv'))
if __name__=='__main__':
    if '--academic' not in sys.argv:sys.exit('请先阅读 README 中的数据许可说明，非商业学术实验使用 python fetch.py --academic')
    download(Path('raw'))

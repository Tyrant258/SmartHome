from pathlib import Path
import json,sys,base64
p=Path(__file__).resolve().parent
root=p.parent
sys.path.insert(0,str(root))
from home.controller import B,NAMES,DEFAULT
def data(path,mime):
 return 'data:image/'+mime+';base64,'+base64.b64encode((p/path).read_bytes()).decode()
def dump(v):return json.dumps(v,ensure_ascii=False,separators=(',',':'))
rules=[dict(name=n,params=v,auto=True) for n,v in zip(NAMES,DEFAULT)]
engine=(p/'engine.js').read_text(encoding='utf-8').replace('__MODEL__',dump(B)).replace('__PRESETS__',dump(rules))
ui=(p/'ui.js').read_text(encoding='utf-8').replace('__PHOTOS__',dump([data('images/%d.jpg'%i,'jpeg') for i in [21,20,25,28,0,32]])).replace('__DEVICES__',dump([data('%d.png'%i,'png') for i in range(4)]))
html=(p/'main.tpl').read_text(encoding='utf-8').replace('__CSS__',(p/'style.css').read_text(encoding='utf-8')).replace('__UI__',ui).replace('__ENGINE__',engine)
(root/'HomeSense.html').write_text(html,encoding='utf8')

print("HomeSense.html 已更新")

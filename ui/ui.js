const paths={
 profile:'M16 8a4 4 0 1 1-8 0 4 4 0 0 1 8 0ZM4 21q0-6 8-6t8 6',
 grid:'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
 layers:'m12 3 10 5-10 5L2 8zM2 12l10 5 10-5M2 16l10 5 10-5',
 history:'M3 11a9 9 0 1 1 2.1 7M3 5v6h6M12 7v5l3 2',
 moon:'M20.7 14A9 9 0 0 1 10 3.3 9 9 0 1 0 20.7 14Z',
 sun:'M17 12a5 5 0 1 1-10 0 5 5 0 0 1 10 0ZM12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.4 1.4m11.2 11.2L19 19M5 19l1.4-1.4M17.6 6.4 19 5',
 pin:'M20 10q0 5-8 12-8-7-8-12a8 8 0 0 1 16 0ZM15 10a3 3 0 1 1-6 0 3 3 0 1 1 6 0',
 signal:'M3 20v-3m5 3v-7m5 7V9m5 11V4',temp:'M15 13V5a3 3 0 0 0-6 0v8a5 5 0 1 0 6 0ZM12 9v8',
 drop:'M12 2c-1 4-7 9-7 13a7 7 0 0 0 14 0c0-4-6-9-7-13ZM9 15q0 2 2 3',
 tune:'M3 7h4m4 0h10M3 17h10m4 0h4M11 7a2 2 0 1 0-4 0 2 2 0 0 0 4 0M17 17a2 2 0 1 0-4 0 2 2 0 0 0 4 0',
 wave:'M2 10v4M7 6v12M12 2v20M17 7v10M22 10v4',
 plus:'M12 5v14M5 12h14',minus:'M5 12h14',x:'m5 5 14 14M19 5 5 19',right:'m9 6 6 6-6 6',undo:'M4 10a8 8 0 1 1 1 7M4 4v6h6',
 sofa:'M5 10V8q0-4 4-4h6q4 0 4 4v2M2 12a2.5 2.5 0 0 1 5 0v2h10v-2a2.5 2.5 0 0 1 5 0v4q0 3-3 3H5q-3 0-3-3zM5 19v2m14-2v2',
 movie:'M3 10h18v9q0 2-2 2H5q-2 0-2-2zM3 10 2 6l18-4 1 4zM7 5l3 3m3-4 3 3',
 book:'M12 6Q8 3 2 5v14q6-2 10 1 4-3 10-1V5q-6-2-10 1v14',
 people:'M14 8a4 4 0 1 1-8 0 4 4 0 0 1 8 0ZM2 20q0-5 6-5h4q6 0 6 5M17 4q5 4 0 8m2 3q3 1 3 5',
 meal:'M4 3v6q0 3 3 3t3-3V3M7 3v18m12 0V3q-5 3-5 10h5',
 star:'M12 2q1 9 10 10-9 1-10 10-1-9-10-10 9-1 10-10Z',
 edit:'M4 16 17 3l4 4L8 20l-5 1zM14 6l4 4',
 blind:'M2 4h20M4 5v15h5l-2-8 2-7M20 5v15h-5l2-8-2-7',
 sound:'M3 9h5l5-4v14l-5-4H3zM16 9q3 3 0 6M19 6q6 6 0 12',
 ac:'M12 2v20M3.3 7l17.4 10M3.3 17 20.7 7M9 4l3 3 3-3M9 20l3-3 3 3M4 10l4-1-1-4m13 9-4 1 1 4M4 14l4 1-1 4M20 10l-4-1 1-4'
};
const $=id=>document.getElementById(id),pop=$('pop'),form=$('form'),online=document.documentElement.dataset.backend==='mqtt';
const esc=x=>String(x).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
function icon(key,size=18){
 return '<svg aria-hidden="true" width="'+size+'" height="'+size+'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="'+(key==='signal'?2.8:size>21?1.55:1.8)+'"><path d="'+paths[key]+'"/></svg>'
}
document.querySelectorAll('[data-i]').forEach(el=>el.innerHTML=icon(el.dataset.i));
const photos=__PHOTOS__,assets=__DEVICES__,sceneIcons=['sofa','movie','moon','book','people','meal'];
const fields=['light','curtain','volume','ac'],titles=['智能灯光','电动窗帘','智能音响','智能空调'],values=['亮度','开度','音量','设定温度'],units=['%','%','%','°C'];
const gestures=['张掌','握拳','指向','OK 手势'],poses=['屈膝或坐姿','直立','举手'];
const defaults=[55,70,30,25];
let s,busy=false,timer;
function msg(t){
 const el=$('toast');el.textContent=t;el.classList.add('open');clearTimeout(timer);timer=setTimeout(()=>el.classList.remove('open'),2800)
}
function theme(dark){
 document.documentElement.classList.toggle('dark',dark);
 $('theme').innerHTML=icon(dark?'sun':'moon',20);
 try{localStorage.setItem('zhiju.dark',dark?'1':'0')}catch{}
}
let dark=false;try{dark=localStorage.getItem('zhiju.dark')==='1'}catch{}theme(dark);
$('theme').onclick=()=>theme(!document.documentElement.classList.contains('dark'));
$('backend').textContent=online?'MQTT 模拟':'离线模拟';
function page(){
 const id=location.hash.slice(1);
 document.querySelectorAll('main>section').forEach(el=>el.hidden=el.id!==(['logs','rules'].includes(id)?id:'home'));
 document.querySelectorAll('nav a').forEach(el=>{if($(el.dataset.page).hidden)el.removeAttribute('aria-current');else el.setAttribute('aria-current','page')});
 window.scrollTo(0,0)
}
onhashchange=page;page();
async function api(path,d={}){
 if(!online)return offlineApi(path,d);
 const res=await fetch(path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)});
 const body=await res.json();if(!res.ok)throw Error(body.error);return body
}
async function perform(action){
 if(busy)return;busy=true;
 try{await action()}catch(e){
  const text=e instanceof TypeError && online?'未连接到本机服务，请重新运行 web.py':e.message;
  if(pop.open)$('error').textContent=text;else msg(text);
 }finally{busy=false}
}
function pattern(i){return s.rules[i].trigger||[i,...s.pair[i]]}
function signalText(x){return [(s.words[x[0]]||'无关朗读'),gestures[x[1]],poses[x[2]]].join(' · ')}
function confidence(v){return Math.min(100,100*v).toFixed(1)+'%'}
function running(){return s.rules.findIndex(r=>r.name===s.active.scene)}
function events(rows){return rows.map(x=>{
 const idx=s.rules.findIndex(r=>r.name===x.scene);
 return '<div class="row"><time>'+esc(x.clock)+'</time><span class="tile">'+icon(x.manual?'tune':sceneIcons[idx]||'star',22)+'</span><div><h3>'+esc(x.scene)+(x.manual?' · 手动调节':'')+'</h3><small>'+esc(x.note)+' · '+esc(x.source)+(x.confidence==null?'':' · '+confidence(x.confidence))+(x.ms==null?'':' · '+x.ms.toFixed(2)+' ms')+'</small></div><span class="tag '+(x.accepted?'':'neutral')+'">'+(x.accepted?'已执行':'保持原状')+'</span></div>'
}).join('')}
function render(){
 const a=s.active,i=running(),img=Math.max(0,i<6?i:0);
 const pic=$('picture');
 if(pic.dataset.scene!==String(img)){
  pic.dataset.scene=img;pic.style.backgroundImage='url("'+photos[img]+'")';pic.style.backgroundPosition='center '+[72,62,64,64,62,66][img]+'%';
  pic.style.filter=['none','brightness(.62) saturate(.8)','brightness(.65)','none','none','none'][img];
  if(!matchMedia('(prefers-reduced-motion:reduce)').matches)pic.animate([{opacity:.55},{opacity:1}],{duration:320})
 }
 $('room').textContent=['客厅','影音区','卧室','阅读区','客厅','餐厅'][img];
 $('title').textContent=a.scene+(/模式$/.test(a.scene)?'':'模式');
 $('score').textContent=a.confidence==null?'自定义规则已匹配':'识别置信度  '+confidence(a.confidence);
 $('manual').textContent=s.manual?'手动调节中':'';
 $('metrics').innerHTML=s.env.map((n,k)=>'<div><span>'+icon(['temp','drop','sun'][k],16)+['室内温度','相对湿度','光照强度'][k]+'</span><strong>'+n+'</strong><small>'+['°C','%','lx'][k]+'</small></div>').join('');
 $('scenes').innerHTML=s.rules.map((r,k)=>'<button aria-pressed="'+(i===k)+'" onclick="activate('+k+')">'+icon(sceneIcons[k]||'star',27)+'<span>'+esc(r.name)+'</span></button>').join('');
 $('devices').innerHTML=fields.map((key,k)=>{
  const val=s.devices[key];
  if(val)defaults[k]=val;
  return '<article class="device"><div class="devhead"><h3>'+titles[k]+'</h3><button role="switch" aria-label="'+titles[k]+'" aria-checked="'+!!val+'" class="switch" onclick="toggleDevice('+k+')"></button></div><div class="dmid '+(val?'':'closed')+'"><strong id="num'+k+'"></strong><small id="desc'+k+'"></small><img alt="" src="'+assets[k]+'"></div><div class="control"><button aria-label="降低'+values[k]+'" onclick="stepDevice('+k+',-1)">'+icon('minus',16)+'</button>'+slide('range'+k,k,k===3&&!val?16:val,'preview('+k+',this)','sendDevice('+k+',+this.value)')+'<button aria-label="增加'+values[k]+'" onclick="stepDevice('+k+',1)">'+icon('plus',16)+'</button></div></article>'
 }).join('');
 fields.forEach((key,k)=>{const el=$('range'+k);el.value=s.devices[key]||(k===3?16:0);preview(k,el,s.devices[key])});
 $('events').innerHTML=events(s.log);$('latest').innerHTML=events(s.log.slice(0,1));
 $('ruleList').innerHTML=s.rules.map((r,k)=>'<article class="rule"><div class="rHead"><span class="tile">'+icon(sceneIcons[k]||'star',23)+'</span><h3>'+esc(r.name)+'</h3><span class="tag '+(r.auto?'':'neutral')+'">'+(r.auto?'环境自适应':'固定参数')+'</span></div><p>'+r.params.map((n,j)=>['灯光','窗帘','音量','空调'][j]+' '+n+units[j]).join('　')+'</p><small>'+esc(signalText(pattern(k)))+'</small><div class="rFoot"><button onclick="edit('+k+')">'+icon('edit',16)+'编辑规则</button><button onclick="activate('+k+')">启用场景 '+icon('right',16)+'</button></div></article>').join('');
}
function slide(id,k,val,oninput,onchange=''){
 return '<input id="'+id+'" aria-label="'+values[k]+'" type="range" min="'+(k===3?16:0)+'" max="'+(k===3?30:100)+'" value="'+val+'" oninput="'+oninput+'" onchange="'+onchange+'">'
}
function progress(el){el.style.setProperty('--v',100*(el.value-el.min)/(el.max-el.min)+'%')}
function preview(k,el,v=+el.value){
 progress(el);
 $('num'+k).innerHTML=v===0&&k===3?'关闭':v+'<sup>'+units[k]+'</sup>';
 $('desc'+k).textContent=v?(k===3&&s.devices.dry?'除湿开启':values[k]):['已关灯','已合拢','已静音','已关机'][k]
}
function toggleDevice(k){sendDevice(k,s.devices[fields[k]]?0:defaults[k])}
function stepDevice(k,dir){
 const v=s.devices[fields[k]];
 if(k===3&&!v&&dir<0)return;
 sendDevice(k,Math.max(k===3?16:0,Math.min(k===3?30:100,v+(k===3?1:5)*dir)))
}
function sendDevice(k,v){
 if(busy){render();return}
 const focus=document.activeElement.id;
 perform(async()=>{
  try{s=await api('/manual',{k,v})}finally{render();if(focus==='range'+k)$(focus).focus()}
 })
}
async function run(signals,env,quiet=false){
 s=await api('/run',{signals,env});render();pop.close();location.hash='home';
 const r=s.result;
 if(!quiet)msg(r.accepted?r.scene+' · '+r.note:r.note)
}
function activate(k){perform(()=>run(pattern(k),s.env))}
function restore(){perform(()=>run(s.active.signals,s.env))}
function dialog(title,html,action,callback,remove){
 $('popTitle').textContent=title;$('content').innerHTML=html;$('error').textContent='';
 $('buttons').innerHTML=(remove?'<button type="button" class="danger" id="remove">删除场景</button>':'')+(callback?'<button type="button" class="secondary" onclick="pop.close()">取消</button>':'')+'<button class="accent" type="submit">'+action+'</button>';
 if(remove)$('remove').onclick=remove;
 form.onsubmit=e=>{e.preventDefault();$('error').textContent='';perform(callback||(()=>pop.close()))};
 if(!pop.open)pop.showModal();pop.scrollTop=0
}
function info(){
 dialog('关于知居','<p>HomeSense 3.0 · '+(online?'本机 MQTT 模拟':'浏览器离线模拟')+'</p><p class="help">六种场景通过样例特征进行识别。环境数值可手动调整，设备均为模拟设备。置信度代表单次预测分数。</p><p class="help">'+(online?'场景配置存放在项目的 home/my_rules.json 中。':'场景配置保存在当前浏览器中。')+' 设备的手动调整仅维持到下一次场景联动。</p>','知道了')
}
function environment(){
 dialog('环境调节',['室内温度（°C）','相对湿度（%）','光照强度（lx）'].map((label,k)=>'<label for="env'+k+'">'+label+'</label><input id="env'+k+'" required type="number" step="any" min="'+[-30,0,0][k]+'" max="'+[65,100,200000][k]+'" value="'+s.env[k]+'">').join('')+'<p class="help">保存后重新执行当前场景。启用自适应时，系统会根据照度调光，在高温时降温，高湿时启动除湿。</p>','应用环境',()=>run(s.active.signals,[0,1,2].map(k=>+$('env'+k).value)))
}
function selects(signals,custom){
 return [custom?s.words:s.words.concat(['无关朗读']),gestures,poses].map((arr,j)=>'<label for="signal'+j+'">'+['语音口令','手势','人体姿态'][j]+'</label><select id="signal'+j+'">'+arr.map((v,i)=>'<option value="'+i+'" '+(signals[j]===i?'selected':'')+'>'+esc(v)+'</option>').join('')+'</select>').join('')
}
function readSignals(){return [0,1,2].map(k=>+$('signal'+k).value)}
function recognize(){
 dialog('意图识别','<p class="help">选择三种行为样例，结合当前环境进行融合识别。无关语音或置信度低于 70% 时，设备保持原状。</p>'+selects(s.result.signals,false)+'<p class="help">当前环境　'+s.env[0]+' °C　'+s.env[1]+' %　'+s.env[2]+' lx</p>','识别并联动',()=>run(readSignals(),s.env))
}
function freePattern(){
 for(let i=0;i<6;i++)for(let g=0;g<4;g++)for(let p=0;p<3;p++){
  const sig=[i,g,p];
  if(!s.rules.some((_,k)=>String(pattern(k))===String(sig)))return sig
 }
}
function output(k,el){progress(el);$('out'+k).textContent=el.value+units[k]}
function edit(i=s.rules.length){
 const existing=s.rules[i],r=existing||{name:'',trigger:freePattern(),params:[40,60,0,25],auto:true};
 if(!existing&&!r.trigger)return msg('可用的触发组合已全部设置');
 const trigger=i>=6?'<p class="help">请选择一组未被占用的口令、手势和姿态。</p>'+selects(r.trigger,true):'<p class="help">'+esc(signalText(pattern(i)))+'</p>';
 dialog(existing?'编辑场景':'添加场景','<label for="name">场景名称</label><input id="name" required maxlength="12" value="'+esc(r.name)+'" placeholder="例如，夜间起身">'+trigger+
 r.params.map((v,k)=>'<label class="between" for="param'+k+'">'+titles[k]+'<output id="out'+k+'"></output></label>'+slide('param'+k,k,v,'output('+k+',this)')).join('')+'<label class="between" for="auto">根据环境自动调节<input id="auto" type="checkbox" '+(r.auto?'checked':'')+'></label>','保存规则',async()=>{
  const trigger=i>=6?readSignals():undefined;
  if(trigger&&s.rules.slice(0,6).some((_,k)=>String(pattern(k))===String(trigger)))throw Error('该组合已用于内置场景，请更换手势或姿态');
  const active=running()===i;
  s=await api('/save',{index:i,name:$('name').value.trim(),params:fields.map((_,k)=>+$('param'+k).value),trigger,auto:$('auto').checked});
  if(active)s=await api('/run',{signals:pattern(i),env:s.env});
  render();pop.close();msg('已保存 '+s.rules[i].name)
 },existing&&i>=6?()=>dialog('删除场景','确认删除“'+esc(r.name)+'”吗？'+(running()===i?'删除后将切换到休息场景。':''),'确认删除',async()=>{
  const active=running()===i;
  s=await api('/delete',{index:i});if(active)s=await api('/run',{signals:pattern(0),env:s.env});
  render();pop.close();msg('场景已删除')
 }):null);
 fields.forEach((_,k)=>output(k,$('param'+k)))
}
perform(async()=>{s=await api('/status');if(!s.active)s=await api('/run',{signals:pattern(0),env:s.env});render()});

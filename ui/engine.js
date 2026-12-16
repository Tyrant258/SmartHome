// 离线演示在当前浏览器中运行。设备状态为内存模拟，不访问网络。
const bundle=__MODEL__;
const presets=__PRESETS__;
let preferences;
try {preferences=JSON.parse(localStorage.getItem("zhiju.studio.v3"));}catch{}
let simulation={rules:preferences||presets, env:[26,52,180], devices:{},result:null,log:[], pair:bundle.pair,words:bundle.words};
function storeRules(){
  try{localStorage.setItem("zhiju.studio.v3",JSON.stringify(simulation.rules))}
  catch{msg("浏览器未允许本地存储，设置仅本次有效")}
}
function model(signals,env){
 const b=bundle,e=b.env;
 const z=env.map((v,i)=>Math.max(-3,Math.min(3,(v-e.mean[i])/e.sd[i])));
 let j=0;
 while(e.left[j]!==-1) j=z[e.feature[j]]<=e.threshold[j]?e.left[j]:e.right[j];
 let x=['audio','hand','pose'].flatMap((k,i)=>b.prototypes[k][signals[i]]).concat(z.map(v=>.05*v));
 for (const [level,[weight,bias]] of b.layers.entries()){
   x=weight.map((r,i)=>r.reduce((t,w,k)=>t+w*x[k],bias[i]));
   if(level===0)x=x.map(t=>Math.max(0,t));
 }
 const top=Math.max(...x);
 const confidence=1/x.reduce((s,l)=>s+Math.exp(l-top),0);
 return [x.indexOf(top),confidence,e.occupied[j]];
}
async function offlineApi(path,d){
 const s=simulation;
 if(path==='/save'){
   d.name=d.name.trim();
   if(!d.name || s.rules.some((r,i)=>r.name===d.name&&i!==d.index)) throw Error('请填写不重复的场景名');
   if(d.params.some((v,i)=>!Number.isInteger(v)|| v<(i===3?16:0) || v>(i===3?30:100)))throw Error('百分比范围 0 至 100，空调范围 16 至 30 °C');
   if(d.index<6)delete d.trigger;
   else if(s.rules.some((r,i)=>i!==d.index&&r.trigger&&String(r.trigger)===String(d.trigger)))throw Error('自定义组合重复');
   s.rules[d.index]=d;
   storeRules()
 }
 if(path==='/delete'&&d.index>=6){s.rules.splice(d.index,1);storeRules()}
 if(path==='/manual'){
   const {k,v}=d;
   s.devices[fields[k]]=v;
   if(k===3&&!v)s.devices.dry=false;
   s.manual=true;
   s.log=[{scene:s.active.scene,manual:true,accepted:true,source:'本机模拟',note:titles[k]+' · '+(v?v+units[k]:'关闭'),clock:new Date().toTimeString().slice(0,8)},...s.log].slice(0,10)
 }
 if(path==='/run'){
   const before=performance.now();
   const [t,h,l]=d.env;
   if(!d.env.every(Number.isFinite)||t< -30||t>65||h<0||h>100||l<0||l>200000) throw Error("请检查温度、湿度与照度范围");
   s.env=d.env;
   const [best,conf,occ]=model(d.signals,d.env);
   const custom=s.rules.find(r=>r.trigger&&String(r.trigger)===String(d.signals));
   const rule=custom||s.rules[best];
   const unrelated=d.signals[0]===6;
   const ok=!unrelated&&(!!custom||conf>=.7);
   let note=unrelated?'无关朗读，保持原状':'置信度不足，保持原状';
   if(ok){
     let [light,curtain,volume,ac]=rule.params,adjust=[];
     const dry=rule.auto&&h>=75;
     if(rule.auto){
       if(light&&l<100){light=Math.min(100,light+10);adjust.push('低照度补光')}
       if(light&&l>600){light=Math.max(1,light-15);adjust.push('日光充足，调暗')}
       if(t>=29){ac=Math.max(16,ac-1);adjust.push('高温降温')}
       if(dry)adjust.push('开启除湿')
     }
     s.devices={light,curtain,volume,ac,dry};
     note=adjust.join('、')||'按预设参数执行'
   }
   s.result={scene:ok?rule.name:'待确认',confidence:(custom||unrelated)?null:conf,source:custom?'自定义规则':'样例特征',
    occupied:occ,accepted:ok,note,signals:d.signals,clock:new Date().toTimeString().slice(0,8),ms:performance.now()-before};
   if(ok){s.active=s.result;s.manual=false}
   s.log=[s.result,...s.log].slice(0,10);
 }
 return s
}

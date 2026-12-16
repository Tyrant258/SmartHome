<!doctype html>
<html lang="zh-CN" data-backend="local">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark"><title>知居 · HomeSense</title>
<style>__CSS__</style></head>
<body>
<header><div class="wrap top">
 <a href="#home" class="brand"><svg width="38" height="38" viewBox="0 0 40 40" fill="none"><rect width="40" height="40" rx="13" fill="#e96b33"/><path d="M8 29V17.7L20 8l12 9.7V29M14 29v-9l6-4.8 6 4.8v9M20 23v6" stroke="#fff" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg><strong>知居</strong><span>HomeSense</span></a>
 <nav><a href="#home" data-page="home"><i data-i="grid"></i>空间总览</a><a href="#rules" data-page="rules"><i data-i="layers"></i>场景管理</a><a href="#logs" data-page="logs"><i data-i="history"></i>联动记录</a></nav>
 <div class="end"><button id="mode" onclick="info()"><b class="led"></b><span id="backend"></span></button><button id="theme" class="circle" aria-label="切换深浅模式" title="切换深浅模式"></button><button class="avatar" aria-label="关于知居" onclick="info()"><i data-i="profile"></i></button></div>
</div></header>
<main class="wrap">
<section id="home">
 <div class="hero">
  <div id="picture"></div>
  <div class="intro">
   <div class="loc"><i data-i="pin"></i>我的家<span>/</span><span id="room">客厅</span></div>
   <h1 id="title">休息模式</h1>
   <div class="conf"><i data-i="signal"></i><span id="score"></span><span id="manual"></span></div>
  </div>
  <div class="heroFoot"><div class="metrics" id="metrics"></div>
   <div class="actions"><button class="glass" onclick="environment()"><i data-i="tune"></i>环境调节</button><button class="solid" onclick="recognize()"><i data-i="wave"></i>意图识别</button></div>
  </div>
 </div>
 <div class="line"><h2>快捷场景</h2><button onclick="edit()"><i data-i="plus"></i>添加场景</button></div>
 <div id="scenes"></div>
 <div class="line"><h2>设备控制</h2><button id="reset" onclick="restore()"><i data-i="undo"></i>恢复场景设置</button></div>
 <div id="devices"></div>
 <div class="line"><h2>最近联动</h2><a href="#logs">查看全部<i data-i="right"></i></a></div>
 <div id="latest" class="list"></div>
</section>
<section id="rules" hidden><div class="line sectionHead"><h2>场景管理</h2><button class="accent" onclick="edit()"><i data-i="plus"></i>添加场景</button></div><div id="ruleList"></div></section>
<section id="logs" hidden><div class="line sectionHead"><h2>联动记录</h2><small>本次运行 · 最近 10 条</small></div><div class="list" id="events"></div></section>
</main>
<dialog id="pop"><form id="form"><div class="line"><h2 id="popTitle"></h2><button class="circle" type="button" aria-label="关闭" onclick="pop.close()"><i data-i="x"></i></button></div><div id="content"></div><p id="error" role="alert"></p><div class="buttons" id="buttons"></div></form></dialog>
<div role="status" id="toast"></div>
<script>
__ENGINE__
__UI__
</script></body></html>

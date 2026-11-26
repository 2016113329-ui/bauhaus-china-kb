# -*- coding: utf-8 -*-
"""把知识库数据生成自包含的交互式图谱 HTML（不依赖 CDN）。"""
import json, os

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(BASE, "data")
VIZ = os.path.join(BASE, "viz")
os.makedirs(VIZ, exist_ok=True)

entities = json.load(open(os.path.join(DATA, "entities.json"), encoding="utf-8"))["entities"]
relations = json.load(open(os.path.join(DATA, "relations.json"), encoding="utf-8"))["relations"]
stats = json.load(open(os.path.join(DATA, "stats.json"), encoding="utf-8"))

emap = {e["id"]: e for e in entities}
nodes = []
for i, e in enumerate(entities):
    nodes.append({
        "id": e["id"], "name": e["name"], "cat": e["category"],
        "desc": e.get("desc", ""), "alias": e.get("alias", []),
        "sources": e.get("sources", []), "group": i % 6,
    })

links = []
for r in relations:
    obj = r.get("object", "")
    if obj in emap:
        links.append({
            "source": r["subject"], "target": obj,
            "type": r["predicate"], "label": r.get("relation", ""),
            "time": r.get("time", ""), "note": r.get("note", ""),
            "evidence": r.get("evidence", []), "id": r["id"],
        })

payload = {"nodes": nodes, "links": links, "stats": stats}

html = r'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>包豪斯在华接受史 · 知识图谱</title>
<style>
  * { box-sizing: border-box; }
  body { margin:0; font-family: -apple-system,"PingFang SC","Microsoft YaHei",sans-serif; background:#f7f8fa; color:#222; }
  header { padding:18px 26px; background:#fff; border-bottom:1px solid #e5e7eb; }
  h1 { margin:0 0 6px; font-size:20px; font-weight:600; }
  .sub { color:#666; font-size:13px; }
  .stats { display:flex; gap:22px; margin-top:12px; font-size:13px; color:#444; }
  .stats b { font-size:17px; color:#185FA5; margin-right:4px; }
  .wrap { display:flex; height:calc(100vh - 118px); }
  #canvas { flex:1; position:relative; overflow:hidden; }
  svg { width:100%; height:100%; }
  .side { width:340px; background:#fff; border-left:1px solid #e5e7eb; padding:18px; overflow-y:auto; }
  .side h2 { font-size:15px; margin:0 0 12px; }
  .side h3 { font-size:13px; margin:18px 0 8px; color:#555; }
  .legend { display:flex; flex-wrap:wrap; gap:8px 14px; font-size:12px; }
  .legend span { display:flex; align-items:center; gap:6px; }
  .dot { width:10px; height:10px; border-radius:50%; display:inline-block; }
  .ctrl { display:flex; gap:8px; flex-wrap:wrap; margin:12px 0; }
  button { font-size:12px; padding:6px 12px; border:1px solid #d1d5db; background:#fff; border-radius:6px; cursor:pointer; }
  button:hover { background:#eef4fb; }
  button.active { background:#185FA5; color:#fff; border-color:#185FA5; }
  input[type=text] { flex:1; min-width:140px; padding:6px 10px; border:1px solid #d1d5db; border-radius:6px; font-size:12px; }
  #info { font-size:13px; line-height:1.7; }
  #info .name { font-size:16px; font-weight:600; margin-bottom:6px; }
  #info .tag { display:inline-block; font-size:11px; padding:2px 7px; border-radius:4px; background:#eef4fb; color:#185FA5; margin-bottom:8px; }
  #info .row { margin:5px 0; padding-left:10px; border-left:2px solid #e5e7eb; }
  .node { cursor:pointer; }
  .node:hover circle { stroke-width:3; }
  .link { stroke-opacity:.55; }
  text { pointer-events:none; user-select:none; }
</style>
</head>
<body>
<header>
  <h1>包豪斯在华接受史 · 专题知识图谱</h1>
  <div class="sub">节点＝实体，连线＝可核验的知识元（关系）。点击节点查看著录信息与关联证据。</div>
  <div class="stats">
    <span><b>__S_SOURCES__</b>文献</span>
    <span><b>__S_ENTITIES__</b>实体</span>
    <span><b>__S_RELATIONS__</b>知识元</span>
    <span><b>__S_CONNECTED__</b>实体已连通</span>
  </div>
</header>
<div class="wrap">
  <div id="canvas"><svg id="svg"></svg></div>
  <div class="side">
    <h2>视图控制</h2>
    <div class="ctrl">
      <input type="text" id="search" placeholder="搜索人物 / 机构 / 概念…">
      <button id="reset">重置视图</button>
    </div>
    <div class="ctrl" id="catBtns"></div>
    <h3>实体分类</h3>
    <div class="legend" id="catLegend"></div>
    <h3>关系类型</h3>
    <div class="legend" id="relLegend"></div>
    <h3>详情</h3>
    <div id="info">点击任一节点查看著录信息、关联的知识元与证据来源。</div>
  </div>
</div>
<script>
const DATA = __PAYLOAD__;
const COLORS = {"人物":"#185FA5","机构":"#0F6E56","作品/出版物":"#BA7517","概念/议题":"#993556","事件":"#534AB7","地点":"#5F5E5A"};
const RELCOL = {"师承/影响":"#185FA5","提出/阐释":"#993556","著录/引证":"#5F5E5A","演变/转化":"#0F6E56","批评/回应":"#A32D2D","组织/任职":"#BA7517","时空关联":"#888780"};
const CATS = Object.keys(COLORS);
const svg = document.getElementById('svg');
const NS = "http://www.w3.org/2000/svg";
let W=0,H=0, transform={x:0,y:0,k:1}, activeCats=new Set(CATS), selected=null, sim=null;
let positions={}, velocities={}, alpha=1;

function el(tag,attrs){const e=document.createElementNS(NS,tag); for(const k in attrs) e.setAttribute(k,attrs[k]); return e;}

function buildLegend(){
  const cl=document.getElementById('catLegend');
  cl.innerHTML=CATS.map(c=>`<span><i class="dot" style="background:${COLORS[c]}"></i>${c}</span>`).join('');
  const rl=document.getElementById('relLegend');
  rl.innerHTML=Object.keys(RELCOL).map(c=>`<span><i class="dot" style="background:${RELCOL[c]}"></i>${c}</span>`).join('');
  const cb=document.getElementById('catBtns');
  cb.innerHTML=CATS.map(c=>`<button data-cat="${c}" class="active">${c}</button>`).join('');
  cb.querySelectorAll('button').forEach(b=>b.onclick=()=>{
    const c=b.dataset.cat;
    if(activeCats.has(c)){activeCats.delete(c);b.classList.remove('active')}else{activeCats.add(c);b.classList.add('active')}
    applyFilter();
  });
}

function initPositions(){
  const n=DATA.nodes.length;
  const cols=Math.ceil(Math.sqrt(n*1.6));
  DATA.nodes.forEach((d,i)=>{
    const a=i*2.399963; const r=40+Math.sqrt(i)*46;
    positions[d.id]={x:W/2+Math.cos(a)*r, y:H/2+Math.sin(a)*r};
    velocities[d.id]={x:0,y:0};
  });
}

function visible(d){return activeCats.has(d.cat);}

function forceTick(){
  const n=DATA.nodes.length;
  for(let i=0;i<n;i++){
    for(let j=i+1;j<n;j++){
      const a=DATA.nodes[i],b=DATA.nodes[j];
      if(!visible(a)||!visible(b))continue;
      let dx=positions[b.id].x-positions[a.id].x, dy=positions[b.id].y-positions[a.id].y;
      let d2=dx*dx+dy*dy; if(d2<1){dx=Math.random();dy=Math.random();d2=1}
      const d=Math.sqrt(d2); const rep=2600/d2*alpha;
      const fx=dx/d*rep, fy=dy/d*rep;
      velocities[a.id].x-=fx; velocities[a.id].y-=fy;
      velocities[b.id].x+=fx; velocities[b.id].y+=fy;
    }
  }
  DATA.links.forEach(l=>{
    const a=DATA.nodes.find(x=>x.id===l.source), b=DATA.nodes.find(x=>x.id===l.target);
    if(!a||!b||!visible(a)||!visible(b))return;
    const dx=positions[b.id].x-positions[a.id].x, dy=positions[b.id].y-positions[a.id].y;
    const d=Math.sqrt(dx*dx+dy*dy)||1; const att=(d-110)*0.006*alpha;
    const fx=dx/d*att, fy=dy/d*att;
    velocities[a.id].x+=fx; velocities[a.id].y+=fy;
    velocities[b.id].x-=fx; velocities[b.id].y-=fy;
  });
  DATA.nodes.forEach(d=>{
    if(!visible(d))return;
    const p=positions[d.id],v=velocities[d.id];
    v.x+=(W/2-p.x)*0.0009*alpha; v.y+=(H/2-p.y)*0.0009*alpha;
    v.x*=0.86; v.y*=0.86;
    p.x+=Math.max(-14,Math.min(14,v.x)); p.y+=Math.max(-14,Math.min(14,v.y));
    p.x=Math.max(30,Math.min(W-30,p.x)); p.y=Math.max(30,Math.min(H-30,p.y));
  });
  alpha*=0.994; if(alpha<0.02)alpha=0.02;
}

function render(){
  W=svg.clientWidth;H=svg.clientHeight;
  svg.setAttribute('viewBox',`0 0 ${W} ${H}`);
  svg.innerHTML='';
  const defs=el('defs');
  const marker=el('marker',{id:'ar',viewBox:'0 0 10 10',refX:'9',refY:'5',markerWidth:'5',markerHeight:'5',orient:'auto-start-reverse'});
  marker.appendChild(el('path',{d:'M0 0 L10 5 L0 10 z',fill:'#9ca3af'}));
  defs.appendChild(marker);svg.appendChild(defs);
  const g=el('g',{id:'viewport',transform:`translate(${transform.x},${transform.y}) scale(${transform.k})`});
  svg.appendChild(g);
  const gl=el('g'),gn=el('g'),gt=el('g');
  g.appendChild(gl);g.appendChild(gn);g.appendChild(gt);
  DATA.links.forEach(l=>{
    const a=DATA.nodes.find(x=>x.id===l.source),b=DATA.nodes.find(x=>x.id===l.target);
    if(!a||!b||!visible(a)||!visible(b))return;
    const p1=positions[a.id],p2=positions[b.id];
    const line=el('line',{x1:p1.x,y1:p1.y,x2:p2.x,y2:p2.y,stroke:RELCOL[l.type]||'#888',"stroke-width": (l.id===selected?2.6:1.1),'class':'link','marker-end':'url(#ar)'});
    line.dataset.link=l.id; gl.appendChild(line);
  });
  DATA.nodes.forEach(d=>{
    if(!visible(d))return;
    const p=positions[d.id]; const grp=el('g',{class:'node'});
    const r=d.cat==='人物'?9:d.cat==='概念/议题'?8:7;
    const c=el('circle',{cx:p.x,cy:p.y,r:r,fill:COLORS[d.cat],stroke:selected===d.id?'#111':'#fff',"stroke-width":selected===d.id?2.6:1.4});
    grp.appendChild(c);
    const t=el('text',{x:p.x,y:p.y-r-5,'text-anchor':'middle',"font-size":d.cat==='人物'?12:10.5,fill:'#333'});
    t.textContent=d.name;grp.appendChild(t);
    grp.onclick=(ev)=>{ev.stopPropagation();selected=d.id;showInfo(d);render()};
    gn.appendChild(grp);
  });
}

function showInfo(d){
  const related=DATA.links.filter(l=>l.source===d.id||l.target===d.id);
  const emap={};DATA.nodes.forEach(n=>emap[n.id]=n.name);
  const rows=related.map(l=>{
    const other=l.source===d.id?l.target:l.source;
    const arrow=l.source===d.id?'→':'←';
    return `<div class="row"><b style="color:${RELCOL[l.type]}">${l.type}</b> ${arrow} ${emap[other]||other}<br><span style="color:#666">${l.label} ${l.time?'· '+l.time:''}</span><br><span style="color:#999;font-size:11px">证据：${l.evidence.join(', ')}</span></div>`;
  }).join('');
  document.getElementById('info').innerHTML=`<div class="name">${d.name}</div><span class="tag">${d.cat}</span><div style="color:#555">${d.desc}</div><h3>关联知识元（${related.length}）</h3>${rows}`;
}

function applyFilter(){render()}

function loop(){
  if(alpha>0.021){forceTick();render()}
  requestAnimationFrame(loop);
}

document.getElementById('reset').onclick=()=>{transform={x:0,y:0,k:1};alpha=1;initPositions();render()};
document.getElementById('search').oninput=(e)=>{
  const q=e.target.value.trim();
  if(!q){selected=null;document.getElementById('info').innerHTML='点击任一节点查看著录信息、关联的知识元与证据来源。';render();return}
  const d=DATA.nodes.find(n=>n.name.includes(q)||n.alias.some(a=>a.includes(q)));
  if(d){if(!activeCats.has(d.cat)){activeCats.add(d.cat);document.querySelector(`[data-cat="${d.cat}"]`).classList.add('active')}selected=d.id;alpha=0.6;showInfo(d);render()}
};
let drag=null;
svg.addEventListener('mousedown',e=>{drag={x:e.clientX,y:e.clientY,tx:transform.x,ty:transform.y}});
window.addEventListener('mousemove',e=>{if(drag){transform.x=drag.tx+(e.clientX-drag.x);transform.y=drag.ty+(e.clientY-drag.y);render()}});
window.addEventListener('mouseup',()=>drag=null);
svg.addEventListener('wheel',e=>{e.preventDefault();const f=e.deltaY>0?0.92:1.08;transform.k=Math.max(0.3,Math.min(3,transform.k*f));render()},{passive:false});

buildLegend();initPositions();render();loop();
window.__kbReady=true;
window.__kbFocus=(cat)=>{CATS.forEach(c=>{if(c===cat)activeCats.add(c);else activeCats.delete(c);document.querySelector(`[data-cat="${c}"]`).classList.toggle('active',c===cat)});alpha=0.9;render()};
</script>
</body>
</html>'''

html = html.replace("__PAYLOAD__", json.dumps(payload, ensure_ascii=False))
html = html.replace("__S_SOURCES__", str(stats["sources"]))
html = html.replace("__S_ENTITIES__", str(stats["entities"]))
html = html.replace("__S_RELATIONS__", str(stats["relations"]))
html = html.replace("__S_CONNECTED__", str(stats["connected_entities"]))

out = os.path.join(VIZ, "index.html")
with open(out, "w", encoding="utf-8") as f:
    f.write(html)
print("已生成", out, os.path.getsize(out), "字节")

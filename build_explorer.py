"""Create a self-contained SVG explorer from figure layouts and aggregate links.
Only the Python standard library is needed. No licensed source records are read.
"""
from pathlib import Path
from collections import Counter
import argparse, csv, json, math, re

def readcsv(file):
    with file.open(encoding='utf-8-sig', newline='') as source:
        return list(csv.DictReader(source))

def build(n, kind, maps, edges):
    nodes = []
    lookup = {}
    for row in readcsv(maps / f'fig{n}.csv'):
        raw = row['name']
        if raw in lookup:
            raise ValueError(f'Duplicate node {raw}')
        lookup[raw] = len(nodes)
        label = row['label'].strip().replace('\\n','\n') or raw
        title = ' '.join(label.split())
        if kind == 'journals' and not any(c.isupper() for c in title):
            # Some on-map labels use shorter journal names.
            title = ' '.join(w if i and w in ('and','of') else w.capitalize()
                             for i, w in enumerate(raw.split()))
        d = dict(raw=raw, label=label, title=title, color=row['color'], bold=bool(int(row.get('bold',0))),
                 show=row['show'].strip().lower() in ('1','1.0','true','yes'),
                 tls=int(float(row['TLS'])), group=int(float(row['cluster'])))
        if not re.fullmatch('#[0-9a-fA-F]{6}', d['color']):
            raise ValueError(f'Expected a hex color for {raw}')
        for key in ('x','y','r','lx','ly','font'):
            value = float(row.get(key) or 'nan')
            if not math.isfinite(value):
                if d['show'] or key in ('x','y','r'):
                    raise ValueError(f'Missing {key} for {raw}')
                value = 0
            d[key] = round(value, 3)
        nodes.append(d)
    counts = Counter()
    pairs = {}
    for row in readcsv(edges / f'links_{kind}.csv'):
        a,b = sorted((lookup[row['entity_1']], lookup[row['entity_2']]))
        w = int(row['weight'])
        if a == b or w <= 0 or (a,b) in pairs:
            raise ValueError(f'Unexpected edge {row}')
        pairs[a,b] = w
        counts[a] += w
        counts[b] += w
    for i, node in enumerate(nodes):
        if counts[i] != node['tls']:
            raise ValueError(f'Inconsistent link strength for {node["raw"]}')
    lines = sorted(([a,b,w] for (a,b),w in pairs.items()), key=lambda x:x[2])
    weight = sum(pairs.values())
    # Weighted modularity, with each undirected edge counted once.
    within = sum(w for (a,b),w in pairs.items() if nodes[a]['group']==nodes[b]['group'])
    bygroup = Counter()
    for d in nodes:
        bygroup[d['group']] += d['tls']
    q = within/weight - sum((s/(2*weight))**2 for s in bygroup.values())
    print(f'Figure {n}: {len(nodes)} nodes, {len(lines)} links, total weight {weight}, Q = {q:.3f}')
    return dict(n=n, kind=kind.title(), nodes=nodes, edges=lines, weight=weight, q=f'{q:.3f}')

HTML = r"""<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light">
<title>Direct citation networks · Inotuzumab ozogamicin · 2010–2024</title>
<style>
*{box-sizing:border-box}
:root{--ink:#16364c;--dim:#526778;--green:#01685f;--rule:#d6e1e4;--soft:#eef6f5;--white:#fff}
body{margin:0;font:15px/1.45 system-ui,-apple-system,"Segoe UI",sans-serif;color:var(--ink);background:#f6f8f8;border-top:5px solid var(--ink)}
main{max-width:1460px;margin:auto;padding:26px clamp(14px,4vw,60px)}
header,.bar,.network,.actions,nav,.row,.caption,.titlebar{display:flex;align-items:center}
header,.bar,.row,.titlebar{justify-content:space-between;gap:10px}
.eyebrow,.small{font-size:11px;letter-spacing:.12em;font-weight:720;text-transform:uppercase;color:var(--green)}
.eyebrow{display:flex;align-items:center;gap:9px}
header a,footer a{color:var(--green);text-underline-offset:4px}
header a{font-size:13px}
h1,h2,h3,p{margin:0}
h1{font:normal clamp(27px,3vw,42px)/1.18 Georgia,serif;margin:10px 0 4px;letter-spacing:-.02em}
.sub{color:var(--dim);font-size:15px}
button,input{font:inherit;color:inherit;background:transparent}
button{cursor:pointer;border:none;padding:0;touch-action:manipulation}
button:hover{color:var(--green)}
button:focus-visible,input:focus-visible,summary:focus-visible,a:focus-visible{outline:3px solid #3779b9;outline-offset:2px}
nav{margin-top:22px;gap:6px;flex-wrap:wrap}
nav button{border:1px solid transparent;font-size:15px;line-height:1.3;font-weight:640;color:var(--dim);padding:10px 16px;border-radius:5px}
nav button b{font-size:11px;font-weight:480;letter-spacing:.04em;margin-right:7px}
nav button[aria-pressed=true]{background:var(--ink);color:white}
nav button:hover:not([aria-pressed=true]){background:#e4eeed}
.grid{display:grid;grid-template-columns:minmax(0,1fr) minmax(315px,27%);margin-top:12px;border:1px solid var(--rule);border-radius:8px;overflow:hidden;background:white}
figure{margin:0;min-width:0;display:flex;flex-direction:column}
.bar{border-bottom:1px solid var(--rule);padding:12px 18px;font-size:13px;flex-wrap:wrap}
.network{gap:5px 14px;color:var(--dim);flex-wrap:wrap;font-variant-numeric:tabular-nums}
.network strong{color:var(--ink);font-weight:690}
.actions{gap:4px}
.actions button,#back{border:1px solid var(--rule);border-radius:5px;min-width:34px;line-height:30px;font-weight:550}
.actions button:disabled{color:#a8b6bf;cursor:default}
#minus,#plus{font-size:20px}
#fit,#back{padding:0 10px;font-size:13px}
#viewport{position:relative;overflow:auto;align-content:safe center;min-height:275px;height:clamp(360px,41vw,600px);flex:auto;scrollbar-width:thin}
#plot{display:block;width:100%;height:auto;max-width:none;overflow:visible}
#plot text{font-family:Arial,sans-serif;fill:var(--ink);font-weight:400;paint-order:stroke;stroke:white;stroke-width:5px;stroke-linejoin:round;cursor:pointer}
#plot text.heavy{font-weight:700}
.item{cursor:pointer;outline:none}
.halo{fill:none;stroke:var(--ink);stroke-width:2.7;opacity:0}
.item:is(:hover,:focus-visible,[aria-pressed=true]) .halo{opacity:1}
#plot .item:hover text,#plot .item:focus-visible text,#plot .item[aria-pressed=true] text{font-weight:700}
.item:hover,.item:focus-visible{opacity:1!important}
#tip{position:fixed;pointer-events:none;z-index:5;color:white;background:#132f43;box-shadow:0 2px 8px #19364b24;max-width:min(310px,90vw);padding:8px 12px;font-size:13px;border-radius:5px}
#tip strong{display:block}
figcaption{padding:12px 18px 14px;border-top:1px solid var(--rule);font-size:13px;color:var(--dim)}
.caption{flex-wrap:wrap;gap:6px 18px;line-height:1.2;margin-bottom:8px}
.caption span{display:inline-flex;align-items:center;gap:6px}
.caption svg{width:35px;height:18px}
#palette{display:inline-flex;gap:4px}
.dot{display:inline-block;width:10px;height:10px;background:var(--tint);border-radius:50%;flex:none}
aside{min-width:0;border-left:1px solid var(--rule);padding:18px;display:flex;flex-direction:column;gap:12px}
#back{border:1px solid var(--rule);color:var(--green);flex-shrink:0}
#focus h2{font:normal 24px/1.18 Georgia,serif;overflow-wrap:anywhere}
#focus p{margin-top:6px;color:var(--dim);font-size:13px}
#search{padding:9px 12px 9px 35px;border:1px solid #bdcbd2;border-radius:5px;width:100%;font-size:14px;min-width:0}
.searchbox{position:relative}
.searchbox svg{position:absolute;left:11px;top:12px;width:16px;height:16px}
#ranking{position:relative;flex:1;min-height:240px}
#list{position:absolute;inset:0;overflow:auto;scrollbar-width:thin;padding-right:4px}
#ranking .row{position:relative;font-size:13px;text-align:left;padding:10px 4px 12px;line-height:1.25;width:100%;border-bottom:1px solid #ebeff1;overflow-wrap:anywhere}
#ranking .row:focus-visible{outline-offset:-2px}
.row .name{flex:1}
.row .amount{font-variant-numeric:tabular-nums;font-weight:660}
.row .rail{position:absolute;bottom:4px;height:2px;left:24px;background:var(--tint);max-width:calc(100% - 24px);opacity:.72}
.row:hover{background:var(--soft)}
.head{font-size:12px;color:var(--dim);font-weight:650}
#list .empty{font-size:14px;color:var(--dim);margin:12px 0}
footer{margin:16px 0 10px;color:var(--dim);font-size:13px}
summary{cursor:pointer;color:var(--ink);font-size:14px;font-weight:660}
.method{display:grid;gap:16px;grid-template-columns:1fr 1fr;margin:12px 0 15px;max-width:1150px}
.method h3{margin-bottom:4px;font-size:14px;color:var(--ink)}
footer>p{margin-top:9px}
@media(max-width:940px){
 .grid{display:block}aside{border-top:1px solid var(--rule);border-left:0}
 #viewport{height:auto;min-height:0;max-height:68vw}
 #ranking{min-height:265px}
 nav{display:grid;grid-template-columns:repeat(4,minmax(0,1fr))}
 nav button{padding:8px 2px;font-size:14px}nav button b{display:block;margin:0 0 3px}
 .method{grid-template-columns:1fr}
}
@media(max-width:570px){
 body{font-size:14px}main{padding:14px 10px}
 nav{grid-template-columns:1fr 1fr;gap:4px;margin-top:14px}
 nav button b{display:inline;margin-right:7px}
 .bar{padding:8px 10px}.network{gap:4px 8px;font-size:12px}
 figcaption,aside{padding:12px}
 header a{font-size:12px}
 .sub{font-size:13px}
 .eyebrow,.small{letter-spacing:.07em;font-size:10px}
 #search{font-size:16px}
}
@media print{body{background:white;border:0}main{padding:0}.grid{display:block;border:none}aside,.actions,nav button[aria-pressed=false],#tip,#hint,details{display:none}#viewport{height:auto;max-height:none;overflow:visible}#plot{width:100%!important}.bar{padding:6px 0}h1{font-size:23px}}
</style></head>
<body>
<main>
<header>
<div class="eyebrow"><svg width="30" height="24" viewBox="0 0 30 24" aria-hidden="true"><path d="M5 18 15 4 25 15Z" fill="none" stroke="#568e92" stroke-width="1.7"/><circle cx="5" cy="18" r="4.5" fill="#01685f"/><circle cx="15" cy="5" r="4.5" fill="#16364c"/><circle cx="25" cy="15" r="4.5" fill="#95671d"/></svg>Direct citation networks</div>
<a href="https://github.com/j-rojasvallejos/inotuzumab-all-bibliometrics/releases/tag/v1.1.0" target="_blank" rel="noopener">Study dataset ↗</a>
</header>
<h1>Inotuzumab ozogamicin and related research</h1>
<p class="sub">Acute lymphoblastic leukemia · 2010–2024 · 311 publications · 735 citing–cited pairs</p>
<nav id="tabs" aria-label="Choose a citation network"></nav>
<div class="grid">
<figure>
<div class="bar">
<div class="network" id="stats" aria-live="polite"></div>
<div class="actions">
<button type="button" id="minus" aria-label="Zoom out" title="Zoom out">−</button>
<button type="button" id="fit" aria-label="Fit network to window">Fit</button>
<button type="button" id="plus" aria-label="Zoom in" title="Zoom in">+</button>
</div>
</div>
<div id="viewport">
<svg id="plot" viewBox="0 0 1200 725" role="group" aria-label="Citation map"></svg>
</div>
<figcaption>
<div class="caption">
<span><svg viewBox="0 0 35 18" aria-hidden="true"><circle cx="5" cy="9" r="3" fill="#476679"/><circle cx="15" cy="9" r="5" fill="#476679"/><circle cx="28" cy="9" r="7" fill="#476679"/></svg>Total link strength</span>
<span><svg viewBox="0 0 35 18" aria-hidden="true"><path d="M1 5h33" stroke="#476679" stroke-width="1.3"/><path d="M1 13h33" stroke="#476679" stroke-width="4.2"/></svg>Link weight</span>
<span><i id="palette"></i>Network group</span>
</div>
<p id="hint">Select a circle or a name to inspect its links. Use + to zoom and scroll to explore. Press Esc to reset.</p>
</figcaption>
</figure>
<aside>
<div class="titlebar"><div id="mode" class="small">Network overview</div><button type="button" id="back" hidden>All nodes</button></div>
<div id="focus" aria-live="polite"></div>
<div class="searchbox">
<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10" cy="10" r="7.5" stroke="#607b88" stroke-width="2" fill="none"/><path d="m16 16 6 6" stroke="#607b88" stroke-width="2"/></svg>
<input type="search" id="search" autocomplete="off" aria-label="Filter ranking">
</div>
<div class="row head"><span id="listTitle"></span><span id="metric"></span></div>
<div id="ranking"><div id="list"></div></div>
</aside>
</div>
<noscript>Enable JavaScript in your local browser to explore the networks.</noscript>
<footer>
<details>
<summary>How to read these maps</summary>
<div class="method">
<div><h3>From publications to links</h3><p>Each map includes entities with at least five papers. For every citing–cited paper pair, we counted each combination of different entities on the two papers. We combined both directions and excluded self-links. A single citation can contribute to several links or more than once to the same link.</p></div>
<div><h3>Reading the weights</h3><p>A circle grows with the sum of the weights of its links. A thicker line indicates a stronger connection. These counts measure direct citation links within the corpus. They differ from collaboration measures and from the number of citations received in Web of Science.</p></div>
<div><h3>Network groups</h3><p id="groups"></p></div>
<div><h3>Data sources</h3><p>Release v1.1.0 includes all four networks derived from the same 311 records in the Web of Science export of 8 January 2025. Cited references from 14 January supplied the links among those records. These reconstructions use new layouts.</p></div>
</div>
</details>
<p>Marcela Espinoza, Florencia Flen-Rossi and Jorge Rojas-Vallejos · <a href="https://github.com/j-rojasvallejos/inotuzumab-all-bibliometrics/releases/tag/v1.1.0" target="_blank" rel="noopener">GitHub v1.1.0</a> · <span id="origin"></span></p>
</footer></main>
<div id="tip" role="tooltip" hidden></div>
<script id="source" type="application/json">__DATA__</script>
<script>
'use strict';
const files = JSON.parse(document.getElementById('source').textContent);
const $ = id => document.getElementById(id), fmt = n => n.toLocaleString('en-US');
const make = (tag, txt='', cls='') => {const el=document.createElement(tag);el.textContent=txt;el.className=cls;return el};
const svg = (tag, attrs={}) => {const el=document.createElementNS('http://www.w3.org/2000/svg',tag);for(const [k,v] of Object.entries(attrs))el.setAttribute(k,v);return el};
const normalize = s => s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[^a-z0-9]+/g,'');
const plot=$('plot'), tip=$('tip'), pane=$('viewport');
let graph,active=-1,ranks=[],adj=[],edges=[],points=[],zoom=1;
const tabs = files.map((f,i)=>{
 const b=make('button');b.append(make('b','FIG. '+f.n),make('span',f.kind));b.type='button';b.onclick=()=>openMap(i);$('tabs').append(b);return b;
});
function showTip(i,x,y){
 const d=graph.nodes[i], w=active>=0?adj[active].get(i):null;
 tip.replaceChildren(make('strong',d.title),make('div',fmt(d.tls)+' total strength · '+adj[i].size+' links'));
 if(active>=0 && active!==i)tip.append(make('div','Weight with '+graph.nodes[active].title+' · '+fmt(w||0)));
 tip.hidden=false;
 tip.style.left=Math.max(5,Math.min(x+14,window.innerWidth-tip.offsetWidth-6))+'px';
 tip.style.top=(y+18+tip.offsetHeight>window.innerHeight?Math.max(5,y-tip.offsetHeight-12):y+16)+'px';
}
function hideTip(){tip.hidden=true}
function openMap(index) {
 graph=files[index];active=-1;hideTip();
 tabs.forEach((b,i)=>b.setAttribute('aria-pressed',i===index));
 plot.replaceChildren();plot.setAttribute('aria-label',graph.kind+' direct citation network');
 $('stats').replaceChildren();
 for(const [v,k] of [[graph.nodes.length,'nodes'],[graph.edges.length,'links'],[graph.weight,'total weight']]){
  const s=make('span');s.append(make('strong',fmt(v)),document.createTextNode(' '+k));$('stats').append(s);
 }
 $('origin').textContent='This network uses the archived aggregate links.';
 $('groups').textContent='Colors show groups within each network found by greedy maximization of weighted modularity. The groups are descriptive. Colors are specific to each map. Modularity for '+graph.kind.toLowerCase()+' is '+graph.q+'.'+(graph.n===6?' The country groups show very weak separation.':'');
 const colors = new Map(graph.nodes.map(n=>[n.group,n.color]));
 $('palette').replaceChildren();
 for(const [n,c] of [...colors].sort((a,b)=>a[0]-b[0])){const s=make('i','','dot');s.style.setProperty('--tint',c);s.title='Group '+n;$('palette').append(s)}
 adj=graph.nodes.map(()=>new Map());
 const max=graph.edges[graph.edges.length-1][2], dense=graph.nodes.length>25;
 edges=graph.edges.map(([a,b,w])=>{
  const u=graph.nodes[a],v=graph.nodes[b];
  adj[a].set(b,w);adj[b].set(a,w);
  const ratio=w/max, rel=Math.sqrt(ratio), same=u.group===v.group;
  const strength=(dense? .127+.50*ratio**.71 : .18+.55*ratio**.76)*(same?1:.68);
  const thickness=dense? .53+5.6*ratio**.8 : 1.1+7.9*ratio**.75;
  const c=same?u.color:'#66859B';
  const dx=v.x-u.x, dy=v.y-u.y, bend=((u.raw>v.raw)===(u.x>v.x))? .041 : -.041;
  const mx=(u.x+v.x)/2+bend*dy, my=(u.y+v.y)/2-bend*dx;
  const line=svg('path',{d:'M'+u.x+' '+u.y+' Q'+mx+' '+my+' '+v.x+' '+v.y,fill:'none','pointer-events':'none'});
  plot.append(line);return {a,b,line,strength,thickness,rel,c};
 });
 points=graph.nodes.map((n,i)=>{
  const el=svg('g',{role:'button',tabindex:i===0?'0':'-1','aria-label':n.title+', total link strength '+fmt(n.tls),class:'item'});
  const circle=svg('circle',{cx:n.x,cy:n.y,r:n.r,fill:n.color,stroke:'#fff','stroke-width':2});
  el.append(svg('circle',{cx:n.x,cy:n.y,r:n.r+3.8,class:'halo'}),circle);
  if(n.show){
   const t=svg('text',{'font-size':n.font,'text-anchor':'middle',class:n.bold?'heavy':''});
   const lines=n.label.split('\n');
   lines.forEach((s,j)=>{
    const span=svg('tspan',{x:n.lx,y:n.ly+(j-(lines.length-1)/2)*n.font*1.09+n.font*.33});span.textContent=s;t.append(span);
   });el.append(t);
  }
  el.addEventListener('click',e=>{e.stopPropagation();select(i===active?-1:i)});
  el.addEventListener('pointermove',e=>{if(e.pointerType!=='touch')showTip(i,e.clientX,e.clientY)});
  el.addEventListener('pointerleave',hideTip);
  el.addEventListener('blur',hideTip);
  el.addEventListener('focus',()=>{
   points.forEach((q,k)=>q.setAttribute('tabindex',i===k?'0':'-1'));
   const r=circle.getBoundingClientRect();showTip(i,r.right,r.top);
  });
  el.addEventListener('keydown',e=>{
   if(e.key==='Enter'||e.key===' '){e.preventDefault();select(i===active?-1:i);return}
   const next={ArrowLeft:-1,ArrowUp:-1,ArrowRight:1,ArrowDown:1}[e.key];
   if(next){e.preventDefault();points[(i+next+points.length)%points.length].focus()}
  });plot.append(el);return el;
 });
 select(-1);setZoom(1);
}
function select(id) {
 active=id;hideTip();$('search').value='';
 const overview=id===-1, d=graph.nodes[id];
 $('back').hidden=overview;
 $('mode').textContent=overview?'Network overview':'Selected node';
 const title=overview?graph.kind:d.title;
 const line=overview?'Ranked by total link strength. Select an entry to view its neighbors.':fmt(d.tls)+' total strength · '+adj[id].size+' links · Group '+d.group;
 $('focus').replaceChildren(make('h2',title),make('p',line));
 $('search').placeholder=overview?'Find '+graph.kind.toLowerCase():'Filter linked nodes';
 $('listTitle').textContent=overview?graph.kind:'Linked nodes';
 $('metric').textContent=overview?'Total strength':'Link weight';
 for(const edge of edges){
  const {a,b,line,thickness,strength,rel,c}=edge, selected=a===id||b===id;
  line.setAttribute('stroke',overview?c:selected?'#145b72':'#8297a1');
  line.setAttribute('opacity',overview?strength:selected? .38+.56*rel : .026);
  line.setAttribute('stroke-width',thickness*(overview?1:selected?1.15:.48));
 }
 points.forEach((g,i)=>{
  const sel=id===i;g.setAttribute('aria-pressed',sel);g.setAttribute('opacity',sel||overview||adj[id].has(i)?1:.18);
 });
 ranks=(overview?graph.nodes.map((n,i)=>[i,n.tls]):[...adj[id]])
  .sort((a,b)=>b[1]-a[1]||graph.nodes[a[0]].title.localeCompare(graph.nodes[b[0]].title,'en'));
 renderList();
}
function renderList(){
 const q=normalize($('search').value),list=$('list');list.replaceChildren();
 let count=0;
 for(const [i,value] of ranks){
  const n=graph.nodes[i],alias=n.raw==='USA'?'United States of America':'';
  if(q&&![n.title,n.raw,alias].some(s=>normalize(s).includes(q)))continue;
  const b=make('button','','row');b.type='button';b.style.setProperty('--tint',n.color);
  const rail=make('span','','rail');rail.style.width=100*(value/(ranks[0][1]||1))+'%';
  b.append(make('span','','dot'),make('span',n.title,'name'),make('span',fmt(value),'amount'),rail);
  b.title=n.title+(n.raw!==n.title?' · '+n.raw:'');
  b.onclick=()=>{select(i);if(zoom>1)setZoom(zoom);$('back').focus({preventScroll:true})};
  list.append(b);count++;
 }
 if(!count)list.append(make('p',ranks.length?'No matching names. Clear the filter to see this list.':'This node has no links within the network.','empty'));
 list.scrollTop=0;
}
function setZoom(v){
 const focal=active===-1?[.5,.5]:[graph.nodes[active].x/1200,graph.nodes[active].y/725];
 zoom=Math.max(1,Math.min(4,v));plot.style.width=100*zoom+'%';
 $('minus').disabled=$('fit').disabled=zoom===1;$('plus').disabled=zoom===4;
 pane.scrollLeft=Math.max(0,pane.scrollWidth*focal[0]-pane.clientWidth/2);
 pane.scrollTop=Math.max(0,pane.scrollHeight*focal[1]-pane.clientHeight/2);
}
$('plus').onclick=()=>setZoom(zoom+.5);$('minus').onclick=()=>setZoom(zoom-.5);$('fit').onclick=()=>setZoom(1);
$('search').oninput=renderList;$('back').onclick=()=>{select(-1);$('search').focus({preventScroll:true})};
plot.addEventListener('click',()=>select(-1));
document.addEventListener('keydown',e=>{if(e.key==='Escape'){select(-1);setZoom(1)}});
window.addEventListener('scroll',hideTip,true);window.addEventListener('resize',hideTip);
openMap(0);
</script>
</body></html>
"""

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--maps', type=Path, default=Path('networks'))
    parser.add_argument('--public', type=Path, default=Path('networks'))
    parser.add_argument('--extra', type=Path, default=Path('networks'))
    parser.add_argument('--out', type=Path, default=Path('Citation_networks.html'))
    p = parser.parse_args()
    data = [build(n,kind,p.maps,p.public if n in (4,6) else p.extra)
            for n,kind in enumerate(('authors','journals','organizations','countries'),3)]
    payload = json.dumps(data, ensure_ascii=False, separators=(',',':'), allow_nan=False)
    p.out.write_text(HTML.replace('__DATA__',payload.replace('<',r'\u003c')), encoding='utf-8')

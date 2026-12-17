// The story page of AI Money Wire, page/site/index.html: who pays for the AI boom, in six chapters and Explore.
//
// The page holds its data in one block of JSON (page/story_data.py says what each key means). This script draws
// them on one canvas and writes the words around it. The rankings, the sums and the numbers inside the sentences
// come with the data; here they only get their place, their colour and their words. It sends nothing and keeps
// nothing in the browser.
//
// The code is that of the prototype which Q approved on 2026-12-16 (spec 018): first what draws (its city.js),
// then what the visitor does (its ui.js). page/story.py writes the page around it.

"use strict";

const D=JSON.parse(document.getElementById('story-data').textContent);

// ---------- the drawing
const MATERIAL=true; // false: plain blocks. true: each layer has its own surface, drawn only where it is large enough to be read
const TEXT={'#ff5a36':'#ca4a31','#2b66ff':'#2755d2','#00b489':'#078469','#ffbf1f':'#926e1f','#7b3ff2':'#6736c8','#e0489b':'#b83d82','#8d93a3':'#717483'}; // the colour of a layer as text: at least 4.5:1 on white
const ring=(r,n=14)=>Array.from({length:n},(_,i)=>[Math.cos(i*2*Math.PI/n)*r,Math.sin(i*2*Math.PI/n)*r]);
const SKIN={ // side: what stands on one row of a wall (which tone, from-to along the wall, from-to in height); roof: shapes on the top, [tone, points], "flat" ones follow the edges of the roof
  'data-centres':{side:(put,i,k)=>{put(2,.12,.62,.36,.64);if(rnd(i,k)>.2)put(0,.72,.78,.36,.64);if(rnd(i+9,k)>.35)put(0,.84,.9,.36,.64)}, // server racks: a slot and two small lights
    flat:[[-.42,-.42],[.42,-.42],[-.42,.42],[.42,.42]].flatMap(([a,b])=>[[2,ring(.3).map(p=>[p[0]+a,p[1]+b])],[1,ring(.1,8).map(p=>[p[0]+a,p[1]+b])]])}, // four fans
  chips:{side:put=>{for(let t=.12;t<.85;t+=.17)put(1,t,t+.08,.14,.58)}, // the legs of a chip
    flat:[[2,[[-.48,-.48],[.48,-.48],[.48,.48],[-.48,.48]]],[1,[[-.26,-.26],[.26,-.26],[.26,.26],[-.26,.26]]],...[-.36,-.12,.12,.36].flatMap(a=>[[[a-.05,.62],[a+.05,.86]],[[a-.05,-.86],[a+.05,-.62]],[[.62,a-.05],[.86,a+.05]],[[-.86,a-.05],[-.62,a+.05]]].map(([p,q])=>[0,[p,[q[0],p[1]],q,[p[0],q[1]]]]))]}, // die and contacts
  cloud:{side:(put,i,k)=>{for(let j=0;j<3;j++)put(rnd(i*3+j,k+5)>.72?0:1,.1+j*.28,.34+j*.28,.24,.78)}, // a glass front, some windows lit
    roof:[[0,[[-.5,.24],[-.6,.1],[-.52,-.06],[-.34,-.1],[-.26,-.3],[-.04,-.4],[.18,-.3],[.28,-.1],[.48,-.06],[.58,.1],[.48,.24]]]]},
  models:{side:(put,i,k)=>{const a=.14+.2*rnd(i,k+2),n=.25+.3*rnd(i+4,k);put(0,.12,a+.08,.38,.62);put(1,a+.15,Math.min(.88,a+.15+n),.38,.62)}, // lines of text
    roof:[[0,[[0,-.66],[.1,-.12],[.62,0],[.1,.12],[0,.66],[-.1,.12],[-.62,0],[-.1,-.12]]]]}, // a spark
  money:{side:put=>{for(let t=.07;t<.94;t+=.11)put(1,t,t+.04,.12,.88)}, // the edge of a coin
    roof:[[2,ring(.56)],[0,ring(.44)],[2,[[-.07,-.26],[.07,-.26],[.07,.26],[-.07,.26]]]]},
  power:{side:put=>{put(2,.1,.46,.2,.8);put(2,.54,.9,.2,.8)}, // panels
    roof:[[0,[[.12,-.66],[-.3,.1],[-.03,.1],[-.12,.66],[.3,-.1],[.03,-.1]]]]}}; // a flash
const TONE=['rgba(255,255,255,.7)','rgba(255,255,255,.28)','rgba(20,16,31,.26)'];
const DIST={models:[2,0,'#ff5a36'],cloud:[1,0,'#2b66ff'],'data-centres':[1,1,'#00b489'],money:[2,1,'#ffbf1f'],chips:[0,0,'#7b3ff2'],power:[0,1,'#e0489b']};
const CELL=6.4,SLAB=5.6,SIDE=.62,NINE=[[0,0],[1,0],[0,1],[2,0],[0,2],[1,1],[2,1],[1,2],[2,2]],FOUR=[[0,0],[1,0],[0,1],[1,1]],STOREY=20,TALL=1e5,INK='#17131f'; // TALL: no tower is taller, in pixels, so a loop over its storeys always ends
const CX=CELL*1.5-.4,CY=CELL-.4,DEG=1/15,FLAT=1.25,LON0=8,LAT0=24;
const mapX=lon=>CX+(lon-LON0)*DEG,mapY=lat=>CY-(lat-LAT0)*DEG*FLAT;
const rgb=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16)),memo={};
const mix=(a,b,t)=>{const k=a+b+t.toFixed(3);if(memo[k])return memo[k];const p=rgb(a),q=rgb(b);return memo[k]='#'+p.map((v,i)=>Math.round(v+(q[i]-v)*t).toString(16).padStart(2,'0')).join('')};
const rnd=(a,b)=>{const s=Math.sin(a*127.1+b*311.7)*43758.5453;return s-Math.floor(s)};
const money=v=>'$'+(v>=1000?(v/1000).toFixed(2)+' tn':v>=100?v.toFixed(0)+' bn':v>=1?v.toFixed(1).replace(/\.0$/,'')+' bn':v>=.001?(v*1000).toFixed(0)+' m':'0');
// The data round the sum of a company or of a pair to $1 m, that of a layer or a country to $10 m, and what comes from abroad to $100 m. So a sum can be 0 although a partner paid it. The page then says that it is less than that step, never "$0" or "none"
const LESS={company:'less than $1 m',group:'less than $10 m',abroad:'less than $100 m'};
const amount=(x,side)=>x[side]?money(x[side]):x[side==='rec'?'tp':'tr']?x.less:'none'; // what a company, a layer or a country receives ('rec') or pays ('pay')
function spread(list,b,gap){ // keeps neighbours apart, close to where they belong
  const p=list.map(c=>({c,x:mapX(c.lon),y:mapY(c.lat)}));p.forEach((q,i)=>{q.hx=q.x;q.hy=q.y;q.x+=(rnd(i,1)-.5)*.02;q.y+=(rnd(i,2)-.5)*.02});
  for(let n=0;n<260;n++){for(let i=0;i<p.length;i++)for(let j=i+1;j<p.length;j++){const a=p[i],c=p[j],dx=c.x-a.x,dy=c.y-a.y,d=Math.hypot(dx,dy)||.001;
      if(d<gap){const k=(gap-d)/d*.5;a.x-=dx*k;a.y-=dy*k;c.x+=dx*k;c.y+=dy*k}}
    p.forEach(q=>{q.x+=(q.hx-q.x)*.04;q.y+=(q.hy-q.y)*.04})}
  return p.map(q=>({c:q.c,x:q.x,y:q.y,b}))}
const gone=(q,cut)=>cut.reduce((m,n)=>m+(q.lost?.[n]||0),0),left=(q,cut)=>{const v=q.usd-gone(q,cut);return v<1e-6?0:v}; // orders lost and left when some payers are switched off
function build(D){
  const per={},sum={};D.companies.forEach(c=>{if(c.city)sum[c.floor]=(sum[c.floor]||0)+1});
  D.companies.forEach(c=>{const d=DIST[c.floor];c.color=d?d[2]:'#8d93a3';c.vol=c.rec+c.pay;c.pos={};c.tw=[];
    if(c.city){const k=(per[c.floor]=(per[c.floor]??-1)+1),few=sum[c.floor]<5,s=few?FOUR[k]:NINE[({chips:[1,0,2],'data-centres':[2,1,0]}[c.floor]||[])[k]??k],at=n=>few?1.6+n*2.4:.98+n*1.82;c.seat=k;c.pos.city={x:d[0]*CELL+at(s[0]),y:d[1]*CELL+at(s[1]),b:SIDE}}});
  const seated=D.companies.filter(c=>c.lon!==null);
  spread(seated,.12,.29).forEach(q=>q.c.pos.world=q);spread(seated,.07,.165).forEach(q=>q.c.pos.near=q);
  D.companies.forEach(c=>{const p=c.pos.city||c.pos.world||{x:CX,y:CY};Object.assign(c,{x:p.x,y:p.y,b:c.city?p.b:.001,show:c.city?1:0,lift:0,vl:0,hop:0,open:0,lab:0,a:c.rec,p:0})});
  D.links.forEach(l=>{l.from=D.companies[l.p];l.to=D.companies[l.r]});
  D.list.forEach(l=>{l.c=l.r<0?null:D.companies[l.r]});
  const partners=(x,less,got,paid)=>{const one=(of,who)=>new Set(D.list.filter(of).map(l=>l[who])).size===1;Object.assign(x,{less,onePayer:one(got,'by'),oneReceiver:one(paid,'to')})}; // counted in the deals: the links leave out a partner without a head office
  D.companies.forEach((c,i)=>partners(c,LESS.company,l=>l.r===i,l=>l.p===i));D.floors.forEach(f=>partners(f,LESS.group,l=>l.f===f.id,l=>l.pf===f.id));
  D.countries.forEach(n=>{const here=i=>i>=0&&D.companies[i].lon!==null&&D.companies[i].country===n.id;partners(n,LESS.group,l=>here(l.r),l=>here(l.p))});
  D.rank.new=D.new.in;D.cut=[]; // the rankings come with the data; D.cut: the payers that are switched off in chapter 6
  D.most={rec:Math.max(0,...D.companies.map(c=>c.rec))||1,vol:Math.max(0,...D.companies.map(c=>c.vol))||1}; // the scale of the city, never 0
  D.cell={};Object.entries(D.land).forEach(([n,runs])=>runs.forEach(([r,c,k])=>{for(let i=0;i<k;i++)D.cell[r*180+c+i]=n}));
  D.paths=Object.entries(D.land).map(([name,runs])=>{const p=new Path2D();runs.forEach(([r,c,n])=>{for(let i=0;i<n;i++)p.rect(mapX(-180+(c+i)*2)+.006,mapY(75-r*2)+.008,2*DEG-.012,2*DEG*FLAT-.016)});return {name,p}});
}
const the=n=>/^United|^Nether|Islands$/.test(n)?'the '+n:n;
function groundAt(D,v,px,py){ // the country or layer under the pointer
  const U=v.u*v.cam.z,X=(px-v.ox)/U,Y=(py-v.oy+(v.m<.5?v.u*.16:0))/(U*v.tilt),c=Math.cos(v.ang),s=Math.sin(v.ang),x=X*c+Y*s+v.cam.x,y=-X*s+Y*c+v.cam.y;
  if(v.m<.5){for(const f in DIST){const a=DIST[f][0]*CELL,b=DIST[f][1]*CELL;if(x>=a&&x<=a+SLAB&&y>=b&&y<=b+SLAB)return {floor:f}}return null}
  const n=D.cell[Math.floor((75-LAT0+(y-CY)/(DEG*FLAT))/2)*180+Math.floor((LON0+(x-CX)/DEG+180)/2)];return n&&n!=='_'?{country:n}:null}
const inGroup=(c,q)=>q.floor?c.floor===q.floor:c.country===q.country;
function pen(g,v){
  const {ang,cam,tilt,u,ox,oy}=v,cos=Math.cos(ang),sin=Math.sin(ang),U=u*cam.z;
  const P=(x,y,z=0)=>{const X=x-cam.x,Y=y-cam.y;return [ox+(X*cos-Y*sin)*U,oy+(X*sin+Y*cos)*U*tilt-z]};
  const depth=(x,y)=>x*sin+y*cos;
  const poly=(p,f,s,w)=>{g.beginPath();p.forEach((q,i)=>i?g.lineTo(q[0],q[1]):g.moveTo(q[0],q[1]));g.closePath();if(f){g.fillStyle=f;g.fill()}if(s){g.strokeStyle=s;g.lineWidth=w||1;g.stroke()}};
  const box=(x0,y0,x1,y1,z0,z1,top,side,grid)=>{
    const faces=[];
    [[1,0,[[x1,y0],[x1,y1]]],[-1,0,[[x0,y1],[x0,y0]]],[0,1,[[x1,y1],[x0,y1]]],[0,-1,[[x0,y0],[x1,y0]]]].forEach(([nx,ny,e])=>{
      if(nx*sin+ny*cos<=.001)return;
      const right=nx*cos-ny*sin,f=mix(side,'#14101f',.2+.17*Math.round(right*20)/20),q=[P(...e[0],z0),P(...e[1],z0),P(...e[1],z1),P(...e[0],z1)];
      poly(q,f,f,.6);faces.push(q);
      if(grid>0&&z1-z0<TALL){g.strokeStyle='rgba(255,255,255,.3)';g.lineWidth=1;g.beginPath();for(let z=z0+grid;z<z1-1;z+=grid){const a=P(...e[0],z),b=P(...e[1],z);g.moveTo(...a);g.lineTo(...b)}g.stroke()}});
    const q=[P(x0,y0,z1),P(x1,y0,z1),P(x1,y1,z1),P(x0,y1,z1)];poly(q,top,top,.6);faces.push(q);return faces};
  const brick=(x0,y0,x1,y1,z0,z1,top,side,grid,floor,s)=>{ // a box with the surface of its layer; s is the height of a storey
    const faces=box(x0,y0,x1,y1,z0,z1,top,side,grid),skin=MATERIAL&&SKIN[floor],w=(x1-x0)*U*.7;if(!skin||w<13||!(z1-z0<TALL))return faces;
    const lay=[[],[],[]],n=s>26?Math.round(s/14):1,r=s/n,h=(x1-x0)/2,cx=x0+h,cy=y0+h;
    if(r>=9)[[1,0,[x1,y0],[x1,y1]],[-1,0,[x0,y0],[x0,y1]],[0,1,[x0,y1],[x1,y1]],[0,-1,[x0,y0],[x1,y0]]].forEach(([nx,ny,e,f],k)=>{if(nx*sin+ny*cos<=.12)return;let a=P(...e),b=P(...f);if(a[0]>b[0])[a,b]=[b,a];
      const dx=b[0]-a[0],dy=b[1]-a[1];if(dx<11)return;for(let i=0;(i+1)*r<=z1-z0+1;i++){const z=z0+i*r;skin.side((c,t0,t1,v0,v1)=>lay[c].push([[a[0]+dx*t0,a[1]+dy*t0-z-v0*r],[a[0]+dx*t1,a[1]+dy*t1-z-v0*r],[a[0]+dx*t1,a[1]+dy*t1-z-v1*r],[a[0]+dx*t0,a[1]+dy*t0-z-v1*r]]),i,k)}});
    (skin.flat||[]).forEach(([c,p])=>lay[c].push(p.map(([i,j])=>P(cx+i*h,cy+j*h,z1))));(skin.roof||[]).forEach(([c,p])=>lay[c].push(p.map(([i,j])=>P(cx+(i+j)*h*.9,cy+(j-i)*h*.9,z1))));
    [2,0,1].forEach(c=>{if(!lay[c].length)return;g.beginPath();lay[c].forEach(p=>{p.forEach((q,i)=>i?g.lineTo(q[0],q[1]):g.moveTo(q[0],q[1]));g.closePath()});g.fillStyle=TONE[c];g.fill()});return faces};
  return {P,depth,poly,box,brick,cos,sin,U}}
function ground(g,D,v){
  const {m,u,tilt,grp}=v,{P,depth,poly,box,cos,sin,U}=pen(g,v);
  if(m<.99&&v.f>.01){g.globalAlpha=(1-m)*v.f;
    for(let i=-2;i<CELL*3+1.6;i++)for(let j=-2;j<CELL*2+1.6;j++){const r=rnd(i,j);if(r<.3)continue;const a=.06;poly([P(i+a,j+a),P(i+1-a,j+a),P(i+1-a,j+1-a),P(i+a,j+1-a)],r>.86?'#e6e8ee':'#f3f4f7')}
    const parts=Object.entries(DIST).map(([id,d])=>({id,d,z:depth(d[0]*CELL,d[1]*CELL)})).sort((a,b)=>a.z-b.z);
    parts.forEach(({id,d})=>{
      const x=d[0]*CELL,y=d[1]*CELL,c=grp&&grp.floor&&grp.floor!==id?'#c3c7d1':d[2];
      box(x,y,x+SLAB,y+SLAB,0,u*.16,mix(c,'#ffffff',.8),mix(c,'#ffffff',.25));
      const n=7,s=SLAB/n;for(let i=0;i<n;i++)for(let j=0;j<n;j++){const r=rnd(i+x*3,j+y*7);if(r<.62)continue;
        poly([P(x+i*s+.03,y+j*s+.03,u*.16),P(x+(i+1)*s-.03,y+j*s+.03,u*.16),P(x+(i+1)*s-.03,y+(j+1)*s-.03,u*.16),P(x+i*s+.03,y+(j+1)*s-.03,u*.16)],mix(c,'#ffffff',r>.88?.56:.69))}
    });
    parts.forEach(({id,d})=>{ // the names after all slabs, so that no slab covers one
      const x=d[0]*CELL,y=d[1]*CELL,name=D.floors.find(f=>f.id===id).name,k=cos>=0?1:-1,o=P(k>0?x+.05:x+SLAB-.05,k>0?y+SLAB+.46:y-.46);
      g.save();g.transform(k*cos*U/100,k*sin*U*tilt/100,-k*sin*U/100,k*cos*U*tilt/100,o[0],o[1]);g.fillStyle=INK;g.font='600 46px Inter,system-ui,sans-serif';g.textAlign='left';g.textBaseline='middle';g.fillText(name,0,0);g.restore()});
    g.globalAlpha=1}
  if(m>.01){g.globalAlpha=m;const o=P(0,0);
    const layer=(dy,f)=>D.paths.forEach(({name,p})=>{g.save();g.transform(cos*U,sin*U*tilt,-sin*U,cos*U*tilt,o[0],o[1]+dy);g.fillStyle=f(name);g.fill(p);g.restore()});
    const pick=n=>grp&&grp.country===n,hot=n=>n!=='_';
    for(const dy of [6,3])layer(dy,n=>pick(n)?'#8fa5d6':hot(n)?'#b3bbd0':'#d3d7e0');
    layer(0,n=>pick(n)?'#bccffb':hot(n)?'#dde3f1':'#eceef3');g.globalAlpha=1}
}
function shade(g,v,c,h,z0){ // the shadow on the ground, wider and paler the higher a tower floats
  const {P,poly}=pen(g,v),U=v.u*v.cam.z,s=Math.min(1.5*c.b*1.4,h/U*.45)*(v.ch===2?v.f:1),up=(c.lift+c.hop)/U,k=.1*c.show*(up>.1?1.7:1),q=c.b*(1+Math.min(.35,up*.12));g.globalAlpha=Math.max(.25,1-up*.18);
  poly([P(c.x-q,c.y-q,z0),P(c.x+q+s*.5+up*.4,c.y-q,z0),P(c.x+q+s+up*.4,c.y+q,z0),P(c.x+q+s+up*.4,c.y+q+s*.35,z0),P(c.x-q,c.y+q+s*.2,z0)],`rgba(23,19,31,${k.toFixed(3)})`);g.globalAlpha=1}
function scene(g,D,v){
  const {W,sel,hov,t,m,cam,grp,tilt,u,zk,near}=v,U=u*cam.z;
  const {P,depth,poly,box,brick}=pen(g,v);
  const C=D.companies,touch=l=>sel!==null?(l.p===sel||l.r===sel):grp?inGroup(l.from,grp)||inGroup(l.to,grp):true;
  const lit=new Set();if(sel!==null||grp){if(sel!==null)lit.add(sel);else C.forEach((c,i)=>inGroup(c,grp)&&lit.add(i));D.links.forEach(l=>{if(touch(l)){lit.add(l.p);lit.add(l.r)}})}
  const on=i=>!(sel!==null||grp)||lit.has(i);
  const z0=u*.16*(1-m),hits=[],roof={},tags=[],list=C.map((c,i)=>({c,i,z:depth(c.x,c.y)})).filter(q=>q.c.show>.02).sort((a,b)=>a.z-b.z);
  const tall=c=>Math.max(3,(c.a+c.p)*zk)*c.show;
  list.forEach(({c})=>shade(g,v,c,tall(c),z0));
  list.forEach(({c,i})=>{
    const col=on(i)?c.color:'#c9ccd4',h=tall(c),a=c.a+c.p?h*c.a/(c.a+c.p):0,b=h-a,f=[],q=[c.x-c.b,c.y-c.b,c.x+c.b,c.y+c.b],gr=(c.a+c.p)*zk>7?STOREY*zk:0;let z=z0+c.lift+c.hop;
    const tag=(w,n,y)=>{if(n&&i===sel&&c.lift>u*.45)tags.push([w+' '+money(n),Math.max(...[[0,1],[2,1],[2,3],[0,3]].map(([j,k])=>P(q[j],q[k])[0]))+9,P(c.x,c.y,y)[1]])};
    if(a>.4){f.push(...brick(...q,z,z+a,mix(col,'#ffffff',.18),col,gr,c.floor,STOREY*zk));tag('receives',c.rec,z+a/2);z+=a+(b>.4?c.lift*.42:0)}
    if(b>.4){f.push(...brick(...q,z,z+b,mix(col,'#ffffff',.72),mix(col,'#ffffff',.5),gr,c.floor,STOREY*zk));tag('pays',c.pay,z+b/2);z+=b}
    roof[i]=z;hits.push({i,f});
    if(i===sel||i===hov)poly([P(q[0],q[1],z),P(q[2],q[1],z),P(q[2],q[3],z),P(q[0],q[3],z)],null,INK,2.5)});
  const big=D.links[0]?.usd||1,ready=l=>l.from.show>.9&&l.to.show>.9&&l.from.hop+l.to.hop<u*.5;
  let flows=D.links.filter(l=>ready(l)&&touch(l));
  if(sel===null&&!grp)flows=near?flows.filter(l=>l.from.country===l.to.country).slice(0,14):m>.5?flows.filter((l,i)=>l.from.country!==l.to.country||i<5):flows.slice(0,12);
  flows.slice(0,40).forEach((l,li)=>{
    const A=l.from,B=l.to,d=Math.hypot(A.x-B.x,A.y-B.y)*cam.z,za=roof[l.p],zb=roof[l.r],lift=u*(.35+d*.15+.2*(1-m)),strong=sel!==null||grp;
    const at=k=>P(A.x+(B.x-A.x)*k,A.y+(B.y-A.y)*k,za+(zb-za)*k+4*lift*k*(1-k));
    g.beginPath();for(let k=0;k<=40;k++){const p=at(k/40);k?g.lineTo(...p):g.moveTo(...p)}
    g.strokeStyle=A.color;g.globalAlpha=strong?.8:.5;g.lineWidth=1.2+5*Math.sqrt(l.usd/big)*(1-.35*m);g.stroke();g.globalAlpha=1;
    const n=Math.max(1,Math.min(9,Math.round(l.usd/45))),s=(.13+.1*Math.sqrt(l.usd/big))/cam.z*(1-.3*m);
    for(let i=0;i<n;i++){const k=((t*.00011*(7/Math.max(4,d))+i/n+li*.137)%1),x=A.x+(B.x-A.x)*k,y=A.y+(B.y-A.y)*k,z=za+(zb-za)*k+4*lift*k*(1-k);box(x-s,y-s,x+s,y+s,z-s*U*.6,z+s*U*.6,mix(A.color,'#ffffff',.35),A.color)}});
  const used=[];tags.forEach(([s,x,y])=>used.push([x-2,y-v.fs,s.length*v.fs*.6,v.fs*2]));g.textAlign='center';g.textBaseline='alphabetic';g.lineJoin='round';
  list.slice().sort((a,b)=>(b.i===sel)-(a.i===sel)||(b.i===hov)-(a.i===hov)||b.c.vol-a.c.vol).forEach(({c,i})=>{
    const strong=i===sel||i===hov,any=sel!==null||grp;
    if(c.show<.6||!(strong||(any?on(i)&&(sel!==null||c.vol>.5):(c.vol>=v.minName||(m>.5&&!near&&c.country!=='United States'&&c.vol>=10)))))return;
    const p=P(c.x,c.y,roof[i]),fs=v.fs;if(p[0]<0||p[0]>W)return;g.font=`${strong?700:600} ${fs}px Inter,system-ui,sans-serif`;
    const w=g.measureText(c.name).width,y=p[1]-U*c.b*tilt*1.4-7,r=[p[0]-w/2-4,y-fs,w+8,fs+6];
    if(!strong&&used.some(q=>r[0]<q[0]+q[2]&&q[0]<r[0]+r[2]&&r[1]<q[1]+q[3]&&q[1]<r[1]+r[3]))return;used.push(r);
    g.strokeStyle='#ffffff';g.lineWidth=4;g.strokeText(c.name,p[0],y);g.fillStyle=INK;g.fillText(c.name,p[0],y)});
  g.textAlign='left';g.textBaseline='middle';tags.forEach(([s,x,y])=>{g.font=`700 ${v.fs+1}px Inter,system-ui,sans-serif`;g.strokeStyle='#ffffff';g.lineWidth=5;g.strokeText(s,x,y);g.fillStyle=INK;g.fillText(s,x,y)});
  return hits}
const part=(q,w)=>q>.999?w[0]:q>.9?w[1]:q>.5?w[2]:w[3];
const plural=n=>/ and /.test(n),pays=n=>plural(n)?'pay':'pays';
const share=(of,all,only)=>all?of/all:only?1:0; // of the largest partner. A sum that was rounded to 0 has no share: there it is all if nobody else is in it
const gets=x=>!x.tp?'':`${x.tp[0]} ${pays(x.tp[0])} ${part(share(x.tp[1],x.rec,x.onePayer),['for all of it','almost all of it','most of it','the largest part'])}.`;
const gives=x=>!x.tr?'':`${part(share(x.tr[1],x.pay,x.oneReceiver),['All','Almost all','Most','The largest part'])} of it goes to ${x.tr[0]}.`;
const about=x=>!x.tp&&!x.tr?[`${x.name}: no final deal in dollars yet.`,'']:x.tp&&x.rec>=x.pay||(!x.n&&x.rec)?[`${x.name} receives ${amount(x,'rec')}.`,gets(x)]:[`${x.name} pays ${amount(x,'pay')}.`,gives(x)];
const payer=(D,s)=>{const l=D.links.find(l=>l.p===s&&plural(l.who));return l?l.who:D.companies[s].name}; // a round stands at its first name, so the sentence names the others too
const country=(D,n)=>D.countries.find(c=>c.id===n)||{id:n,name:n,rec:0,pay:0,tp:null,tr:null,n:0};
const layerName=(D,f)=>D.floors.find(q=>q.id===f)?.name||(f==='outside'?'outside the AI stack':'not on a layer yet'); // a ranking can hold a company without one of the six layers
function sentence(D,s,grp,world){
  if(s!==null){const c=D.companies[s];return c.rec||c.tp&&!c.pay||!c.tr?[`${c.name} receives ${amount(c,'rec')}.`,gets(c)]:[`${payer(D,s)} ${pays(payer(D,s))} ${amount(c,'pay')}.`,gives(c)]}
  if(grp&&grp.floor)return about(D.floors.find(f=>f.id===grp.floor));
  if(grp){const c=country(D,grp.country),w='Companies in '+the(c.name)+(c.pay>c.rec&&D.links.some(l=>l.from.country===c.id&&plural(l.who))?' and others':'');return !c.tp&&!c.tr?[`No company in ${the(c.name)} is on the map.`,'']:c.tp&&c.rec>=c.pay?[`${w} receive ${amount(c,'rec')}.`,gets(c)]:[`${w} pay ${amount(c,'pay')}.`,gives(c)]}
  if(world){const c=country(D,D.said.world.country);if(!c.rec)return ['No head office is known yet.',''];return [`${D.said.world.share}% goes to companies in ${the(c.name)}.`,`${part(c.pay/D.total,['All','Almost all','Most','The largest part'])} of it also comes from there.`]}
  if(!D.companies.length)return ['No final deal in dollars yet.',''];const x=D.companies.reduce((a,b)=>b.rec>a.rec?b:a);return [x.name+' receives the most.',gets(x)]}
// where each tower wants to be, and one step towards it
function target(c,st){const w=st.world,p=w?(st.near?c.pos.near:c.pos.world):c.pos.city;return p?{...p,show:1}:{x:c.x,y:c.y,b:c.b,show:0}}
const spring=(c,want,dt)=>{c.vl+=((want-c.lift)*170-c.vl*15)*dt;c.lift=Math.max(0,c.lift+c.vl*dt);if(Math.abs(c.lift-want)<.3&&Math.abs(c.vl)<3){c.lift=want;c.vl=0}return c.lift!==want};
function step(D,st,dt,u){
  const k=1-Math.exp(-dt*st.pace);let moving=false;
  D.companies.forEach((c,i)=>{const p=target(c,st);
    if(p.show&&c.show<.02){c.x=p.x;c.y=p.y;c.b=p.b}
    const far=Math.hypot(p.x-c.x,p.y-c.y);c.x+=(p.x-c.x)*k;c.y+=(p.y-c.y)*k;c.b+=(p.b-c.b)*k;c.show+=(p.show-c.show)*k;c.a+=(c.rec-c.a)*k;c.p+=(c.pay-c.p)*k;
    const hop=st.near||st.calm?0:Math.min(u*2.2,far*u*.42);c.hop+=(hop-c.hop)*Math.min(1,dt*9);
    const want=(i===st.sel?.95:st.sel!==null&&i===st.hov?.22:i===st.hov?.3:st.grp&&inGroup(c,st.grp)?.3:0)*u;
    if(st.calm){c.lift=want;c.vl=0}else spring(c,want,dt)
    if(far>.002||Math.abs(c.lift-want)>.3||Math.abs(c.vl)>1)moving=true});
  return moving}

// ---------- the camera: where it wants to be for a chapter or a view
const ROOT=Math.SQRT2,TILT=.3;
const firms=(D,g,n)=>g==='new'?D.rank.new.slice().sort((a,b)=>b.usd-a.usd).slice(0,n).sort((a,b)=>a.day<b.day?-1:a.day>b.day?1:b.usd-a.usd):g==='dep'?D.rank.dep.slice(0,n).sort((a,b)=>b.usd-a.usd):g==='fund'?D.rank.fund:D.rank[g].slice(0,n); // the towers of a row
function dealsOf(D,g,i){ // what an opened tower comes apart into, the top block first
  if(g==='fund'){const q=D.rank.fund.find(q=>q.i===i);if(q&&q.lab!==undefined)return D.list.filter(l=>l.g==='ord'&&l.p===q.lab&&l.r===i);
    return D.list.filter(l=>l.g==='inv'&&l.r===i).sort((a,b)=>a.day<b.day?1:-1).map(l=>({...l,...(c=>c?{tone:c.color,skin:c.floor}:{})(D.companies[l.ks.find(k=>D.rank.fund.some(p=>p.lab===i&&p.i===k))])}))} // a round in the colour of the one who also gets orders
  const l=D.list.filter(l=>g==='pay'?l.g==='ord'&&l.p===i:g==='dep'?l.g==='ord'&&l.r===i&&!D.cut.includes(l.by):g==='new'?(l.g==='inv'||l.g==='ord')&&l.r===i:l.g===g&&l.r===i);
  if(g!=='pay')return l;const q={};l.forEach(l=>(q[l.to]??={to:l.to,usd:0}).usd+=l.usd);return Object.values(q).sort((a,b)=>b.usd-a.usd)}
const worth=(D,g,q)=>g==='dep'?left(q,D.cut):q.usd;
const wrap=(t,n)=>t.split(' ').reduce((o,w)=>{const l=o[o.length-1];if(l&&(l+' '+w).length>n)o.push(w);else o[o.length-1]=l?l+' '+w:w;return o},['']);
const roundGap=(a,b,m,n,fs)=>Math.max(8,(m+n)/2*(fs+3)+5-(a+b)/2); // the same for rounds with several lines of names
const gapOf=(a,b,fs)=>Math.max(8,fs+6-(a+b)/2); // between two deals of an opened tower, so that their amounts stay readable
function rowOf(D,W,H,top,g='inv',sel=null){ // the towers on one line: their places, the line itself and the scale
  const phone=W<700,most=phone?5:W<1000?7:9,list=firms(D,g,most),n=g==='new'||g==='fund'?list.length:most,edge=phone?8:Math.max(28,W*.03),room=W-2*edge,num=phone?15:26,months=[];let at=[],slots=n;
  let text=0;if(g==='new'){slots=0;for(let m=D.new.since;m<=D.new.now&&months.length<24;m=m.slice(5)==='12'?+m.slice(0,4)+1+'-01':m.slice(0,5)+String(+m.slice(5)+1).padStart(2,'0')){const k=list.filter(q=>q.day.slice(0,7)===m).length,w=k||(phone?.52:.75);for(let j=0;j<k;j++)at.push(slots+j+.5);months.push({m,a:slots,b:slots+w,k:D.rank.new.some(q=>q.day.slice(0,7)===m)});slots+=w}}
  else at=Array.from({length:n},(_,i)=>i+.5);
  if(g==='fund'&&list.length){const labs=list.filter(q=>q.lab===undefined).length,by=list.length-labs,one=phone?1:Math.min(room/9,172)/room*9,lab=phone?1.45:(9-by*one*1.12)/labs;slots=phone?Math.max(1,labs*lab+by):9; // the rounds need room for their names
    at=list.map((q,i)=>i<labs?i*lab+(phone?.5:one/2):labs*lab+(i-labs)*(phone?1:one*1.12)+(phone?.5:one/2));text=phone?0:lab;
    const end=i=>i<labs?(i+1)*lab:slots;months.push({t:'Money from investors',a:0,b:labs*lab-(phone?.1:.3),k:1});list.slice(labs).forEach((q,i,o)=>{const last=months[months.length-1],a=at[labs+i]-(phone?.5:one/2);if(last.lab===q.lab)last.b=a+(phone?1:one);else months.push({t:'Orders from '+D.companies[q.lab].name,lab:q.lab,a,b:a+(phone?1:one),k:1})})}
  const pitch=Math.min(room/slots,172),axis=phone?58:pitch*.15+48,base=H-(g==='new'||g==='fund'?phone?212:100+axis:phone?196:158),wide=Math.min(pitch*.64,108),cap=wide*TILT,high=base-cap-num-16-(phone?top:96),px=v=>(v-slots/2)*pitch,fs=Math.max(12,Math.min(16,pitch/9)),big=k=>Math.max(0,...D.rank[k].map(q=>q.usd))||1,small=Math.max(11,fs-2),beside=text?(at.length>1?at[1]-at[0]:text)*pitch-wide/2-pitch/2-18:0,say=beside-small*7<90?0:beside; // say: the room beside a lab for its rounds, amount and names. With less than 90 pixels for the names they would stand one word per line and reach the next tower, so only the amounts stand there, as on a phone
  let zk=high/Math.max(big('inv'),big('ord'));if(g==='pay')zk=high/big('pay');if(g==='new')zk=Math.min(zk*4,(phone?high:base-cap-num-16-H*.43)/big('new'));
  const rounds={};if(g==='fund'){const free=phone?high:base-cap-num-16-H*.4,h={};list.forEach(q=>{const l=dealsOf(D,'fund',q.i);h[q.i]=l.map(x=>x.usd);rounds[q.i]=l.map(x=>q.lab!==undefined||!say?1:wrap(x.who,Math.floor((say-small*7)/(small*.53))).length)});
    const tall=(q,z)=>{const a=h[q.i],n=rounds[q.i];return a.reduce((m,x,i)=>m+x*z+(i?roundGap(a[i-1]*z,x*z,n[i-1],n[i],small):0),0)};zk=free/big('fund');for(let k=0;k<90&&list.some(q=>tall(q,zk)>free);k++)zk*=.96}
  if(sel!==null&&g!=='fund'){const h=dealsOf(D,g,sel).map(l=>l.usd),tall=z=>h.reduce((m,x,i)=>m+x*z+(i?gapOf(h[i-1]*z,x*z,fs):0),0);for(let k=0;k<60&&tall(zk)>high+(h.length>1?24:99);k++)zk*=.96} // an opened tower that gets too tall: the camera moves back, for all towers alike
  zk=Math.max(zk,.001); // in a window that is too low for the towers they get flat, never negative
  return {ghost:g==='dep'?Object.fromEntries(list.map(q=>[q.i,q.usd])):null,n,pitch,wide,base,axis,say,small,rounds,num,zk,fs,at:at.map(px),months:months.map(q=>({...q,a:px(q.a),b:px(q.b)})),list}}
function aim(D,S,W,H,side){
  const small=W<700,u=small?W/20:Math.min(W/27,H/16.2),L=side?344:0,F=W-L-(side?24:0),low=side?76:14,zk=u*5/D.most.vol;
  if(S.ch===1)return {u,m:0,f:1,ang:Math.PI/4+S.turn,tilt:.5,ox:W*(side?.6:.5),oy:H*(small?.65:.665),zk:u*(small?6.4:5.4)/D.most.rec,cx:CX,cy:CY,z:small?.84:1};
  if(S.ch===2){const r=rowOf(D,W,H,S.top,S.g,S.sel);return {u,m:0,f:0,ang:Math.PI/4,tilt:TILT,ox:W/2,oy:r.base-r.wide/2*TILT,zk:r.zk,cx:CX,cy:CY,z:1}}
  if(S.view==='city')return {u,m:0,f:1,ang:Math.PI/4+S.turn,tilt:.5,ox:W*(side?.6:.5),oy:H*(small?.63:.61),zk,cx:CX,cy:CY,z:1};
  if(S.view==='world'){const U=Math.min(F/23.8,(H-(side?220:90))/10);return {u,m:1,f:1,ang:.14+S.turn,tilt:.72,ox:L+F*.5,oy:side?Math.min(H-low-5.8*U,H*.68):H*.5,zk:zk*.55,cx:CX,cy:CY,z:U/u}}
  return {u,m:1,f:1,ang:.14+S.turn,tilt:.66,ox:L+F*.54,oy:H*(side?.64:.6),zk:zk*.72,cx:mapX(-97),cy:mapY(37),z:F*.88/4.1/u}}
// ---------- chapters 1 and 2: every tower gets a timetable, so the picture comes to a real stop
const EASE={io:p=>p<.5?4*p*p*p:1-(-2*p+2)**3/2,out:p=>1-(1-p)**3,back:p=>1+2*(p-1)**3+(p-1)**2};
const CITY=['power','money','chips','models','cloud','data-centres'],FALL=420,BEAT=46;
function rain(D,t){ // chapter 1: every company gets its dollars as blocks of 20 bn that fall onto its place
  D.rain={t,end:t};D.companies.forEach(c=>{if(!c.city){c.show=0;return}c.x=c.pos.city.x;c.y=c.pos.city.y;c.b=c.pos.city.b;c.p=0;c.lab=0;c.show=1;c.at=t+250+CITY.indexOf(c.floor)*430+c.seat*70;
    D.rain.end=Math.max(D.rain.end,c.at+Math.ceil(c.rec/STOREY)*BEAT+FALL)})}
const landed=(c,t)=>Math.min(c.rec,Math.max(0,Math.floor((t-c.at-FALL)/BEAT)+1)*STOREY);
function plan(D,S,t,e){ // e: the row, the unit, the chapter before, and whether to jump to the end
  const C=D.companies,row=S.ch===2?e.list.map(q=>q.i):[],slow=e.was!==2||S.ch===1,month=r=>S.g==='new'?500+e.months.findIndex(m=>m.m===e.list[r].day.slice(0,7))*380+r*70:0;
  D.fly=null;C.forEach(c=>c.open=0);if(S.ch===2&&S.g==='fund')e.list.forEach(q=>C[q.i].deals=dealsOf(D,'fund',q.i));
  if(S.ch===2&&S.g==='pay'&&!e.jump)return fly(D,S,t,e);if(S.ch===2&&S.g==='fund'&&!e.jump)return pour(D,t,e);
  C.forEach((c,i)=>{
    const r=row.indexOf(i),to=S.ch===1?(c.city?{...c.pos.city,a:c.rec}:null):r<0?null:{...spot2(r,e),a:worth(D,S.g,e.list[r])};
    c.tw=[];c.hop=0;const add=(w,wait,d,ease,hop)=>c.tw.push({w,t0:t+wait,d,ease,hop});
    add({lab:0},0,120,EASE.out);
    if(!to){add({show:0},0,slow?520:420,EASE.io);return}
    const k=r<0?c.seat+CITY.indexOf(c.floor):r,at={x:to.x,y:to.y,b:to.b};let up;
    if(c.show<.02){Object.assign(c,at,{a:0,p:0});up=month(r)||(slow?900:1000+k*55);add({show:1},up-60,60,EASE.out);add({a:to.a},up,850,EASE.back)}
    else{const go=300+k*(S.ch===1?30:slow?75:30),d=slow?950:620;add({p:0},0,400,EASE.io);add(at,go,d,EASE.io,e.u*(slow?2:.55));up=slow?go+d:1000+k*55;add({a:to.a},up,slow?520:850,EASE.back)}
    add({lab:1},up+(slow&&c.show>.02?520:850),260,EASE.out)});
  if(e.jump){C.forEach(c=>{c.tw.forEach(w=>Object.assign(c,w.w));c.tw=[]})}}
const spot2=(r,e)=>{const k=e.at[r]/e.u/ROOT;return {x:CX+k,y:CY-k,b:e.wide/e.u/ROOT/2}};
// chapter 4: the towers of the orders stand at the back, come apart into blocks of 20 bn, and every block flies to the company that pays it
const SOAR=640;
function fly(D,S,t,e){
  const C=D.companies,back=firms(D,'ord',e.n),place=e.back,D4=e.H*.22/(ROOT*TILT*e.u);D.fly={t,src:[],blocks:[],end:t};
  back.forEach((q,k)=>{const c=C[q.i],w=place.at[k]/e.u/ROOT,to={x:CX+w-D4,y:CY-w-D4},on=c.show>.5;D.fly.src.push({name:q.name,f:q.f,color:c.color,to,from:on?{x:c.x,y:c.y}:to,b:c.b>.1?c.b:SIDE,b1:e.wide/e.u/ROOT/2,a0:on?c.a:0,usd:q.usd,c:[]});if(on){c.show=0;c.lift=0;c.lab=0}});
  const side2={x:CX+W2(e)-D4,y:CY-W2(e)-D4},sum={};
  back.concat(null).forEach((q,k)=>{let j=0;D.list.filter(l=>l.g==='ord'&&(q?l.to===q.name:!back.some(b=>b.name===l.to))&&l.usd>=1).forEach(l=>{for(let v=l.usd;v>.01;v-=STOREY)D.fly.blocks.push({usd:Math.min(v,STOREY),p:e.list.findIndex(x=>x.name===l.by),src:q?k:-1,from:q?D.fly.src[k].to:side2,color:DIST[l.f]?.[2]||'#8d93a3',f:l.f,t0:t+950+k*35+j++*54})})});
  D.fly.blocks.sort((a,b)=>a.t0-b.t0).forEach(b=>{b.z=sum[b.p]||0;sum[b.p]=b.z+b.usd;if(b.p>=0)b.to=spot2(b.p,e);else b.to={x:CX+W2(e),y:CY-W2(e)};D.fly.end=Math.max(D.fly.end,b.t0+SOAR)});
  C.forEach((c,i)=>{const r=e.list.findIndex(q=>q.i===i);c.tw=[];c.hop=0;if(r<0){if(c.show>.02)c.tw.push({w:{show:0,lab:0},t0:t,d:420,ease:EASE.io});return}
    const at=spot2(r,e),gone=c.show>.02?420:0;if(gone)c.tw.push({w:{show:0,lab:0},t0:t,d:gone,ease:EASE.io});c.tw.push({w:{...at,a:0,p:0,lab:0},t0:t+gone,d:1,ease:EASE.out},{w:{show:1},t0:t+700,d:200,ease:EASE.out})})}
function pour(D,t,e){ // chapter 5: the rounds fly in, one block each, then the orders fly out to those who also put money in
  const C=D.companies,side2={x:CX+W2(e)-2,y:CY-W2(e)-2},place=i=>{const r=e.list.findIndex(q=>q.i===i);return r<0?side2:spot2(r,e)};let k=0;D.fly={t,src:[],blocks:[],end:t};
  e.list.forEach((q,r)=>{let z=0;if(q.lab===undefined)dealsOf(D,'fund',q.i).reverse().forEach(l=>{const who=l.ks.find(i=>e.list.some(p=>p.lab===q.i&&p.i===i));D.fly.blocks.push({usd:l.usd,p:r,z,from:who===undefined?side2:place(who),to:place(q.i),color:l.tone||DIST[l.pf]?.[2]||'#8d93a3',f:who===undefined?l.pf:C[who].floor,t0:t+1150+k++*150});z+=l.usd});
    else for(let v=q.usd,j=0;v>.01;v-=STOREY,j++){const usd=Math.min(v,STOREY);D.fly.blocks.push({usd,p:r,z,from:place(q.lab),to:place(q.i),color:C[q.lab].color,f:C[q.lab].floor,t0:t+2150+r*60+j*70});z+=usd}});
  D.fly.end=Math.max(t,...D.fly.blocks.map(b=>b.t0+SOAR));
  C.forEach((c,i)=>{const r=e.list.findIndex(q=>q.i===i);c.tw=[];c.hop=0;if(r<0){if(c.show>.02)c.tw.push({w:{show:0,lab:0},t0:t,d:420,ease:EASE.io});return}
    if(c.show>.02)c.tw.push({w:{lab:0},t0:t,d:120,ease:EASE.out},{w:{a:0,p:0},t0:t,d:850,ease:EASE.io},{w:spot2(r,e),t0:t+120,d:900,ease:EASE.io,hop:e.u*.6});else{Object.assign(c,spot2(r,e),{a:0,p:0,lab:0});c.tw.push({w:{show:1},t0:t+700,d:200,ease:EASE.out})}})}
const W2=e=>(e.n/2+1.2)*e.pitch/e.u/ROOT;
function soar(D,S,t,e){ // one moment of that flight; true while it lasts
  const F=D.fly;if(t>=F.end){D.fly=null;e.list.forEach(q=>{const c=D.companies[q.i];Object.assign(c,spot2(e.list.indexOf(q),e),{show:1,a:q.usd,p:0});c.tw=[{w:{lab:1},t0:t,d:260,ease:EASE.out}]});return true}
  const a=e.list.map(()=>0);F.blocks.forEach(b=>{if(b.p>=0&&t>=b.t0+SOAR)a[b.p]+=b.usd});e.list.forEach((q,r)=>{if(t>F.t+1000)D.companies[q.i].a=a[r]});return true}
function run(D,t){let busy=false;D.companies.forEach(c=>{c.tw=c.tw.filter(w=>{
    if(t<w.t0)return busy=true;
    w.from??=Object.fromEntries(Object.keys(w.w).map(k=>[k,c[k]]));const p=Math.min(1,(t-w.t0)/w.d),q=w.ease(p);
    for(const k in w.w)c[k]=p<1?w.from[k]+(w.w[k]-w.from[k])*q:w.w[k];if(w.hop)c.hop=p<1?Math.sin(Math.PI*q)*w.hop:0;if(p<1)busy=true;return p<1})});return busy}
const exact=v=>v<1e-6?'$0':'$'+(v>=1000?Math.round(v).toLocaleString('en-US'):v>=100?v.toFixed(v%1>.04&&v%1<.96?1:0):v>=1?v.toFixed(1).replace(/\.0$/,''):v>=.001?(v*1000).toFixed(v<.01?1:0).replace(/\.0$/,''):(v*1e6).toFixed(0))+(v>=1?' bn':v>=.001?' m':' k');
function lines(g,name,max){const w=name.replace(/,? (Inc\.|Ltd\.?|LLC|Corp\.?|Holdings?)$/,'').split(' '),o=[''];w.forEach(x=>{const n=o.length-1,s=o[n]?o[n]+' '+x:x;if(g.measureText(s).width<=max||!o[n])o[n]=s;else o.push(x)});return o.slice(0,2)}
const MONTH='Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' '),S2=v=>!v.row.months.length; // below the newcomers stand the months
function tale(g,D,v){
  const {W,sel,hov,f,u,zk,ch,t,fs,tilt,row,list:other}=v,U=u*v.cam.z,{P,depth,poly,box,brick}=pen(g,v),C=D.companies,z0=u*.16*f,hits=[],roof={},tags=[],font=(w,s)=>g.font=`${w} ${s}px Inter,system-ui,sans-serif`;
  const all=C.map((c,i)=>({c,i,z:depth(c.x,c.y)})).filter(q=>q.c.show>.02).sort((a,b)=>Math.abs(a.z-b.z)>.01?a.z-b.z:a.c.x-b.c.x),off=i=>(sel!==null&&i!==sel)||other;
  const tone=(c,i)=>off(i)?'#cfd2d9':c.color,tall=c=>Math.max(ch===2?1.2:2.5,c.a*zk)*c.show;
  if(D.fly){const F=D.fly,q=EASE.io(Math.min(1,(t-F.t)/850)),left=F.src.map(s=>s.a0+(s.usd-s.a0)*q);F.blocks.forEach(b=>{if(b.src>=0&&t>=b.t0)left[b.src]-=b.usd});
    F.src.forEach((s,k)=>{const x=s.from.x+(s.to.x-s.from.x)*q,y=s.from.y+(s.to.y-s.from.y)*q,b=s.b+(s.b1-s.b)*q,h=Math.max(0,left[k])*zk;if(h>.6)brick(x-b,y-b,x+b,y+b,z0*(1-q),z0*(1-q)+h,mix(s.color,'#ffffff',.18),s.color,h>7?STOREY*zk:0,s.f,STOREY*zk)})}
  if(ch===2&&row.months.length){const y=row.base+row.axis;g.globalAlpha=1-f;g.textAlign='center';g.textBaseline='alphabetic';row.months.forEach(m=>{g.fillStyle=m.k?INK:'#b9bcc8';g.beginPath();[[m.a+3,y],[m.b-3,y],[m.b-3,y+2],[m.a+3,y+2]].forEach(([x,y],i)=>i?g.lineTo(W/2+x,y):g.moveTo(W/2+x,y));g.closePath();g.fill();font(m.k?700:400,W<700?11:14);g.fillStyle=m.k?INK:'#85828e';g.fillText(m.t||MONTH[m.m.slice(5)-1],W/2+(m.a+m.b)/2,y+18)});g.globalAlpha=1}
  if(f<.99&&ch===2){const s=row.pitch/u/ROOT/2*.97;all.forEach(({c,i})=>{const k=tone(c,i);g.globalAlpha=(1-f)*c.show;box(c.x-s,c.y-s,c.x+s,c.y+s,-7,0,mix(k,'#ffffff',.8),mix(k,'#ffffff',.3))});g.globalAlpha=1}
  all.forEach(({c})=>shade(g,v,c,tall(c),z0));
  all.forEach(({c,i})=>{
    const k=tone(c,i),q=[c.x-c.b,c.y-c.b,c.x+c.b,c.y+c.b],top=mix(k,'#ffffff',.18),out=[];let z=z0+c.lift+c.hop;const h=tall(c);
    if(D.rain){const a=landed(c,t),n=Math.ceil(c.rec/STOREY);z=z0;if(t<c.at)return;
      const z1=z+Math.max(2.5,a*zk);out.push(...brick(...q,z,z1,top,k,a*zk>7?STOREY*zk:0,c.floor,STOREY*zk));roof[i]=z1;
      for(let b=Math.round(Math.ceil(a/STOREY));b<n;b++){const p=(t-c.at-b*BEAT)/FALL;if(p<=0)break;const lo=z+b*STOREY*zk+(1-p*p)*u*6;g.globalAlpha=Math.min(1,p*5);box(...q,lo,lo+(Math.min(c.rec,(b+1)*STOREY)-b*STOREY)*zk,top,k,0,c.floor,STOREY*zk);g.globalAlpha=1}}
    else if(ch===2&&c.deals&&c.deals.length&&(row.rounds[i]||c.open>.01&&c.deals.length>1)){let was=null,rest=c.a;const fund=row.rounds[i],m=c.deals.length; // block by block, the last deal at the bottom
      for(let d=m-1;d>=0;d--){const l=c.deals[d],usd=Math.min(l.usd,rest);rest-=usd;if(usd<=0&&was!==null)break;const hb=Math.max(2,usd*zk),kk=off(i)?k:l.tone||k;if(was!==null)z+=c.open*(fund?roundGap(was,hb,fund[d+1],fund[d],row.small):gapOf(was,hb,fs));
        out.push(...brick(...q,z,z+hb,mix(kk,'#ffffff',.18),kk,hb>STOREY*zk*1.2?STOREY*zk:0,l.skin||c.floor,STOREY*zk));if(c.open>.5&&(m>1||fund&&row.say&&l.g==='inv'))tags.push([fund&&row.say?{usd:m>1?(l.q?l.q+' ':'')+exact(l.usd):'',who:l.who}:(l.to&&!l.day?l.to+'  ':'')+exact(l.usd),c,z+hb/2]);z+=hb;was=hb}roof[i]=z}
    else{out.push(...brick(...q,z,z+h,top,k,h>7?STOREY*zk:0,c.floor,STOREY*zk));roof[i]=z+h}
    if(row?.ghost&&c.open<.01&&c.lab>.9){const full=row.ghost[i],z2=z0+full*zk;if(full-c.a>.05){const L=[P(q[0],q[3],roof[i]),P(q[2],q[3],roof[i]),P(q[2],q[1],roof[i])],T=[P(q[0],q[3],z2),P(q[2],q[3],z2),P(q[2],q[1],z2),P(q[0],q[1],z2)];poly([L[0],L[1],L[2],T[2],T[3],T[0]],mix(k,'#ffffff',.93),mix(k,'#ffffff',.45),1.2);poly([T[0],T[1],T[2],T[3]],null,mix(k,'#ffffff',.45),1.2);poly([L[1],T[1]],null,mix(k,'#ffffff',.45),1.2)}}
    const r=roof[i];if(ch===1&&(i===sel||i===hov)||ch===2&&i===hov&&sel===null&&!other)poly([P(q[0],q[1],r),P(q[2],q[1],r),P(q[2],q[3],r),P(q[0],q[3],r)],null,INK,2.5);
    hits.push({i,f:out})});
  if(D.fly)D.fly.blocks.forEach(b=>{const p=(t-b.t0)/SOAR;if(p<=0||p>=1)return;const q=EASE.io(p)*.6+p*.4,x=b.from.x+(b.to.x-b.from.x)*q,y=b.from.y+(b.to.y-b.from.y)*q,s=row.wide/u/ROOT/2,z=b.z*zk*q+u*2.6*4*q*(1-q);brick(x-s,y-s,x+s,y+s,z,z+b.usd*zk,mix(b.color,'#ffffff',.18),b.color,0,b.f,STOREY*zk)});
  g.textBaseline='alphabetic';g.lineJoin='round';g.textAlign='center';v.marks=[];
  const write=(s,x,y,c,halo)=>{g.strokeStyle='#ffffff';g.lineWidth=halo||4;g.strokeText(s,x,y);g.fillStyle=c;g.fillText(s,x,y)};
  if(ch===2){ // number on top, name below, all in one size
    font(700,row.num);const amt=c=>exact(c.a),wide=Math.max(1,...all.map(q=>g.measureText(amt(q.c)).width)),nf=Math.min(row.num,row.num*(row.pitch-8)/wide);
    let ns=fs;font(600,ns);const longest=Math.max(1,...all.map(q=>Math.max(...lines(g,q.c.name,row.pitch-10).map(s=>g.measureText(s).width))));if(longest>row.pitch-6)ns*=(row.pitch-6)/longest;
    font(700,fs+1);const put=tags.filter(q=>typeof q[0]==='string').map(([s,c,z])=>{const [x,y]=P(c.x,c.y,z),w=g.measureText(s).width,r=c.b*ROOT*U+8,left=x+r+w>W-6;return {s,x:left?x-r-w:x+r,y,w}}); // amounts beside an open tower
    all.forEach(({c,i})=>{if(c.lab<.02)return;g.globalAlpha=c.lab;const x=P(c.x,c.y)[0],y=P(c.x,c.y,roof[i])[1]-c.b*ROOT*U*tilt-9,yb=P(c.x,c.y)[1]+row.pitch/2*tilt+12+ns,ink=off(i)?'#8b8e99':INK;
      const under=(x,y,w,h)=>off(i)&&v.cover&&x+w/2>v.cover[0]&&x-w/2<v.cover[2]&&y>v.cover[1]&&y-h<v.cover[3]; // no half words at the edge of the card
      font(700,nf);const aw=g.measureText(amt(c)).width;if(!under(x,y,aw,nf)&&!put.some(p=>off(i)&&p.x<x+aw/2+4&&p.x+p.w>x-aw/2-4&&p.y>y-nf-10&&p.y<y+10)){write(amt(c),x,y,ink);v.marks.push({i,s:amt(c),x,y,w:aw,h:nf})}
      font(600,ns);const l=lines(g,c.name,row.pitch-10);l.forEach((s,k)=>{if(under(x,yb+k*(ns+3),g.measureText(s).width,ns))return;write(s,x,yb+k*(ns+3),ink);v.marks.push({i,s,x,y:yb+k*(ns+3),w:g.measureText(s).width,h:ns})});
      if(S2(v)&&(i===sel||i===hov&&sel===null)){font(600,ns-1);const s=layerName(D,c.floor),hw=g.measureText(s).width/2+4;write(s,Math.max(hw,Math.min(W-hw,x)),yb+l.length*(ns+3)+1,TEXT[c.color])}});
    g.globalAlpha=1;g.textBaseline='middle';g.textAlign='left';g.globalAlpha=Math.max(0,Math.min(1,v.said??1));tags.filter(q=>typeof q[0]!=='string').forEach(([l,c,z])=>{const f=row.small,[x,y]=P(c.x,c.y,z),x0=x+row.wide/2+14,pad=l.usd?f*7:0,n=wrap(l.who,Math.floor((row.say-f*7)/(f*.53))),ink=off(C.indexOf(c))?'#8b8e99':INK;
      font(700,f);if(l.usd)write(l.usd,x0,y,ink);font(400,f);n.forEach((s,k)=>{const yy=y+(k-(n.length-1)/2)*(f+3);write(s,x0+pad,yy,ink);v.marks.push({i:C.indexOf(c),s,x:x0+pad+g.measureText(s).width/2,y:yy+f/2,w:g.measureText(s).width,h:f,round:1})})});g.globalAlpha=1;put.forEach(p=>{font(700,fs+1);write(p.s,p.x,p.y,INK,5)})}
  else{const used=[];all.slice().sort((a,b)=>(b.i===sel)-(a.i===sel)||(b.i===hov)-(a.i===hov)||b.c.a-a.c.a).forEach(({c,i})=>{
      const strong=i===sel||i===hov;if(c.lab<.02||!(strong||c.a>=v.minName))return;font(strong?700:600,fs);const s=strong?c.name+'  '+exact(c.a):c.name,p=P(c.x,c.y,roof[i]),w=g.measureText(s).width,x=Math.max(w/2+6,Math.min(W-w/2-6,p[0])),y=p[1]-U*c.b*tilt*ROOT-7,r=[x-w/2-4,y-fs,w+8,fs+6];
      if(!strong&&used.some(q=>r[0]<q[0]+q[2]&&q[0]<r[0]+r[2]&&r[1]<q[1]+q[3]&&q[1]<r[1]+r[3]))return;used.push(r);g.globalAlpha=c.lab;write(s,x,y,INK)});g.globalAlpha=1}
  g.textAlign='left';return hits}
// ---------- the words of the chapters, all from the data
const and=q=>q.length<2?q.join(''):q.slice(0,-1).join(', ')+' and '+q[q.length-1]; // "A", "A and B", "A, B and C"
function words(D,g){ // [first sentence, second sentence, small line]; a sentence is [text, names, text]. The names and the numbers come with the data (D.said)
  const said=D.said[g],one=said?.names?.length===1,nothing=t=>[[t],null,''];
  if(g==='inv')return !said.names.length?nothing('No investment is counted here yet.'):[said.share>50?['Investors put most of their money into ',said.names,'.']:['The most investment goes to ',said.names,'.'],null,''];
  if(g==='ord')return !said.names.length?nothing('No order is counted here yet.'):[['',said.names,` ${one?'gets':'get'} the most orders.`],null,''];
  if(g==='pay')return !said.names.length?nothing('No order is counted here yet.'):[['',said.names,` ${one?'is':'are'} behind ${said.share}% of all orders.`],null,'What their own customers pay them is not in this data.'];
  if(g==='fund'){if(!D.labs.length)return nothing('No order is counted here yet, so there is no largest payer.');if(!said)return [['These are the rounds behind ',D.labs,'.'],null,'Agreed in the deals counted here.'];const others=said.more?[...said.others,'others']:said.others; // "more": a round names more payers than the sentence
    return [['',said.names,' put money into ',[said.lab],`, and ${said.lab} orders ${exact(Math.round(said.orders))} from them.`],null,`Their rounds bring ${said.upto?'up to ':''}${exact(said.rounds)}${said.together&&others.length?`, ${exact(said.together)} of it together with ${and(others)}`:''}.`]}
  if(g==='dep'){const cut=D.cut,none=D.rank.dep.filter(q=>left(q,cut)<.05);if(!D.labs.length)return nothing('No order is counted here yet.');if(!cut.length)return [['Switch ',D.labs,' off and see which orders go.'],null,'This subtracts agreed orders. It is no forecast.'];
    const who=cut.length>1?['Without both, ',[],'']:['Without ',cut,', '],co=D.list.filter(l=>l.g==='ord'&&l.n>1&&cut.includes(l.by)&&l.usd>=1)[0],also=co?` ${co.who.split(/, /).filter(x=>x!==co.by).join(' and ')} is co-buyer at ${co.to}.`:'';
    return [[...who.slice(0,2),who[2],none.length?[none[0].name]:[],none.length>1?` and ${none.length-1} more have no orders left here.`:none.length?' has no orders left here.':'every company keeps some orders.'],null,'This subtracts agreed orders. It is no forecast.'+also]}
  const {payer:who,most:k,count:n}=said,m='January February March April May June July August September October November December'.split(' ')[D.new.since.slice(5)-1],small=`First seen here since ${m}: cloud and data centre companies with $1 bn or more.`;
  if(!n)return [[`No new name got its first money here since ${m}.`],null,small];
  if(n===1)return [k?['The one new name gets most of its money from ',[who],'.']:[`1 new name got its first money here since ${m}.`],null,small];
  return [k*2>n?[`${k} of the ${n} new names get most of their money from `,[who],'.']:[`${n} new names got their first money here since ${m}.`],null,small]}
const trillion=v=>'$'+(v/1000).toFixed(2)+' trillion';

// ---------- the page: what the visitor sees and does
build(D);
const $=i=>document.getElementById(i),cv=$('city'),g=cv.getContext('2d'),calm=matchMedia('(prefers-reduced-motion:reduce)').matches;
const S={ch:1,g:'inv',view:'city',turn:0,sel:null,hov:null,grp:null,list:null,top:272};
let W=0,H=0,R=1,hits=[],last=0,raf=0,now_=null,cam=null,key='',side=true,fresh=true;
const bg=document.createElement('canvas'),bx=bg.getContext('2d'),story=()=>S.ch!=='x';
const wake=()=>{if(!raf)raf=requestAnimationFrame(frame)}; // the loop runs only while something moves
// one element: its tag, its attributes (css: what the script sets on its style) and what it holds, texts and elements. A text from the data is always a text, never markup
const kids=q=>q.flat(9).filter(k=>k||k===0),fill=(e,...q)=>e.replaceChildren(...kids(q));
const el=(tag,att,...q)=>{const e=document.createElement(tag);for(const [k,v] of Object.entries(att||{})){if(k==='css')Object.assign(e.style,v);else if(v!==undefined)e.setAttribute(k,v)}e.append(...kids(q));return e};
const away=(url,text)=>el('a',{href:url,target:'_blank',rel:'noopener'},text); // a link to a source
const here=c=>S.view==='city'?c.city:c.lon!==null;
const day=d=>+d.slice(8)+' '+'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ')[d.slice(5,7)-1]+' '+d.slice(0,4);
{const r=D.run,d=x=>day(x).slice(0,-5),at=d(r.at.slice(0,10)),word=()=>el('span',{class:'word'},'Checked '),news=r.new?`${r.new} new`:r.last?'nothing new since '+d(r.last):'nothing new'; // one run with something new, or one without
 fill($('asof'),el('span',{class:'far'},word(),`${at}, ${r.at.slice(11)} UTC: ${r.read?r.read+' filings read, ':''}${news}`),el('span',{class:'near2'},word(),`${at}, ${r.new?news:'nothing new'}`));
 fill($('newest'),D.news.map(l=>el('li',null,el('small',null,day(l.day)),away(l.src,l.title),el('b',null,l.amount.charAt(0).toLowerCase()+l.amount.slice(1)))))}
fill($('legend'),D.floors.map(f=>el('span',null,el('i',{class:'sw',css:{background:DIST[f.id][2]}}),f.name)));
const picker=()=>el('select',{id:'pick','aria-label':'Choose a company'},el('option',{value:''},'Choose a company'),D.companies.map((c,i)=>({c,i})).filter(q=>here(q.c)).sort((a,b)=>b.c.vol-a.c.vol).map(({c,i})=>el('option',{value:i,selected:i===S.sel?'':undefined},c.name)));
const two=x=>{const big=t=>el('p',{class:t===x.less?'big less':'big'},t);return el('div',{class:'row'},el('div',null,big(amount(x,'rec')),el('small',null,'receives')),el('div',null,big(amount(x,'pay')),el('small',null,'pays')))};
const note=(...q)=>el('small',null,...q),lastNote=(...q)=>el('small',{css:{marginBottom:'12px'}},...q); // a line of the card, and the last one before the list of companies
const land=n=>el('button',{'data-land':n},n),head=(...q)=>el('thead',null,el('tr',null,q.map(t=>el('th',null,t))));
function table(){return el('table',null,head('Head office in','receives','pays'),el('tbody',null,D.countries.slice(0,5).map(c=>el('tr',null,el('td',null,land(c.id)),el('td',null,amount(c,'rec')),el('td',null,amount(c,'pay'))))))}
function card(){
  const s=S.sel,world=S.view!=='city',grp=S.grp||(S.view==='usa'?{country:'United States'}:null),[a,b]=sentence(D,s,grp,world);$('say').className=a.includes('less than')?'less':'';fill($('say'),a,b?el('i',null,b):'');let h,back='';
  if(s!==null){const c=D.companies[s],l=D.links.filter(l=>l.p===s||l.r===s);back=S.view==='city'?'Back to the whole city':'Back to the map';
    h=[two(c),world&&c.place?note(`Head office in ${c.place}, ${c.country}`):'',
    c.open?note(`Another ${money(c.open)} is agreed but not final, so it is not in the tower.`):'',
    D.links.some(l=>l.p===s&&plural(l.who))?note('A deal of several payers stands here in full, because its source names this company first and gives no shares.'):'',
    l.length?el('ul',null,l.slice(0,6).map(l=>{const o=l.p===s?l.to:l.from;return el('li',null,el('button',{'data-go':o.id},el('i',{class:'sw',css:{background:o.color}}),el('span',null,l.p===s?'to '+o.name:'from '+l.who),l.usd?el('em',null,money(l.usd)):el('em',{class:'less'},LESS.company)))})):lastNote('Its partners have no tower: their head office is not known.')]}
  else if(S.grp){const x=S.grp.floor?D.floors.find(f=>f.id===S.grp.floor):country(D,S.grp.country);back=S.view==='city'?'Back to the whole city':'Back to the map';
    h=[two(x),lastNote(`${x.n===1?'One company has':x.n+' companies have'} final deals in dollars here.`)]}
  else if(S.view==='usa'){const x=country(D,'United States');
    h=[two(x),note(`by ${x.n} companies, most of it among themselves. A tower stands at the head office, not where the money gets spent. A round of several investors stands at the first one.`),el('table',null,head('From abroad, by head office','pays in'),el('tbody',null,D.abroad.slice(0,4).map(([n,v])=>el('tr',null,el('td',null,land(n)),el('td',null,v?money(v):LESS.abroad)))))]}
  else if(world){h=[el('p',{class:'big'},money(D.total)),note(`in ${D.deals} final deals. A tower stands at the head office, not where the money gets spent. A round of several investors stands at the first one. ${D.said.world.seats} companies are on the map.`),table()]}
  else{const sw=b=>el('i',{class:'sw',css:{background:b}});
    h=[el('p',{class:'big'},money(D.total)),note(`in ${D.deals} final deals. Agreed, not necessarily paid. The city shows ${D.said.city.companies} companies and ${D.said.city.share}% of the dollars between them.`),
    el('div',{class:'key'},sw('#2b66ff'),'Full colour: dollars received',sw('#95b3ff'),'Light colour: dollars paid',sw('repeating-linear-gradient(#2b66ff 0 3px,#95b3ff 3px 4px)'),`One storey: $${STOREY} bn`,sw('#ff5a36'),'Cubes: money on its way, in the colour of who pays')]}
  fill($('card'),h,picker(),back?el('button',{class:'back',id:'back'},back):'',el('p',{class:'all'},el('a',{href:'report.html'},'All deals')));
  $('stage').classList.toggle('map',world);$('stage').classList.toggle('near',S.view==='usa');
  document.querySelectorAll('[data-view]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.view===S.view));wake()}
function view(v){S.view=v;S.turn=0;S.grp=null;S.hov=null;if(S.sel!==null&&!here(D.companies[S.sel]))S.sel=null;card()}
function select(i){const c=D.companies[i];S.grp=null;S.sel=i===S.sel?null:i;
  if(S.sel!==null){if(!here(c)){S.view=c.lon!==null?'world':'city';S.turn=0}else if(S.view==='usa'&&c.country!=='United States'){S.view='world';S.turn=0}}card()}
function group(q){const same=S.grp&&q&&S.grp.floor===q.floor&&S.grp.country===q.country;if(q&&q.country==='United States'&&S.view==='world'&&S.sel===null)return view('usa');
  if(q&&S.view==='usa'&&q.country)q=null;S.sel=null;S.grp=same?null:q;card()}
$('views').addEventListener('click',e=>{const b=e.target.closest('[data-view]');if(b)view(b.dataset.view)});
$('card').addEventListener('click',e=>{const b=e.target.closest('[data-go]'),l=e.target.closest('[data-land]');if(b)select(+b.dataset.go);else if(l){S.sel=null;const c=l.dataset.land;if(c==='United States')view('usa');else{if(S.view==='usa')S.view='world';S.grp={country:c};card()}}else if(e.target.id==='back'){S.sel=S.grp=null;card()}});
$('card').addEventListener('change',e=>{if(e.target.id==='pick'){const v=e.target.value;if(v==='')S.sel=null;else{S.sel=null;select(+v)}card();$('pick').focus()}});
const inside=(p,x,y)=>{let r=false;for(let i=0,j=p.length-1;i<p.length;j=i++)if((p[i][1]>y)!==(p[j][1]>y)&&x<(p[j][0]-p[i][0])*(y-p[i][1])/(p[j][1]-p[i][1])+p[i][0])r=!r;return r};
const spot=e=>{const b=cv.getBoundingClientRect();return [e.clientX-b.left,e.clientY-b.top]};
const at=(x,y)=>{for(let i=hits.length-1;i>=0;i--)if(hits[i].f.some(f=>inside(f,x,y)))return hits[i].i;return null};
let down=null;
const turns=()=>S.ch===1||S.ch==='x';
cv.addEventListener('pointerdown',e=>{down={x:e.clientX,a:S.turn,moved:false};try{cv.setPointerCapture(e.pointerId)}catch{}});
cv.addEventListener('pointermove',e=>{if(down){const d=e.clientX-down.x;if(Math.abs(d)>5)down.moved=true;if(down.moved&&turns()&&!D.rain){S.turn=limit(down.a-d*.006);cv.classList.add('drag');wake()}return}
  const [x,y]=spot(e),h=at(x,y);cv.classList.toggle('hot',h!==null||!story()&&!!(now_&&groundAt(D,now_,x,y)));if(h!==S.hov){S.hov=h;wake()}});
const limit=a=>S.ch===1||S.view==='city'?a:Math.max(-.7,Math.min(.7,a));
cv.addEventListener('pointerup',e=>{if(down&&!(down.moved&&turns())){const [x,y]=spot(e),h=at(x,y);if(story())pick(h);else if(h!==null)select(h);else group(now_&&groundAt(D,now_,x,y))}down=null;cv.classList.remove('drag')});
cv.addEventListener('pointercancel',()=>{down=null;cv.classList.remove('drag')});
cv.addEventListener('pointerleave',()=>{S.hov=null;wake()});
cv.addEventListener('keydown',e=>{const k={ArrowLeft:.12,ArrowRight:-.12}[e.key];if(k&&!story()){S.turn=limit(S.turn+k);wake();e.preventDefault()}});
// ---------- chapters
const PATH=[[1,'inv'],[2,'inv'],[2,'ord'],[2,'new'],[2,'pay'],[2,'fund'],[2,'dep'],['x','dep']],NEXT=['Who gets it?','Where do the orders go?','Who is new?','Who pays?','Who funds them?','Who depends on them?','Explore'];
const place=()=>S.ch===1?0:S.ch==='x'?7:{inv:1,ord:2,new:3,pay:4,fund:5,dep:6}[S.g],layer=f=>layerName(D,f);
const tint=n=>{const c=D.companies.find(c=>c.name===n);return c?TEXT[c.color]:INK},bold=n=>el('b',{css:{color:tint(n)}},n);
const row=()=>rowOf(D,W,H,S.top,S.g,S.sel),env=(was,jump)=>({...row(),back:rowOf(D,W,H,S.top,'ord'),H,u:aim(D,S,W,H,side).u,was,jump});
function go(p){
  const [ch,g]=PATH[p],was=S.ch;if(p===place()&&S.sel===null&&!S.list)return;
  D.fly=null;if(D.rain){const t=performance.now();D.companies.forEach(c=>{if(c.city)c.a=landed(c,t)});D.rain=null}
  Object.assign(S,{ch,g,sel:null,hov:null,grp:null,list:null,turn:0});D.cut=[];if(ch==='x')S.view='city';
  paint();if(ch===2&&(was!==2||g==='new'||g==='pay'))$('stage').classList.add({pay:'late',fund:'late',new:'fresh',dep:'fresh'}[g]||'arrive');const t=performance.now();cam=!calm&&now_&&ch!=='x'?{from:{...now_},t,d:was===2&&ch===2?1:1350,e:EASE.io}:null;
  if(ch==='x')D.companies.forEach(c=>{c.tw=[];c.hop=0;c.open=0});else plan(D,S,t,env(was,calm));
  wake()}
function cut(name){ // chapter 6: one of the two is switched off or on again, and the towers sink or rise
  if(S.g!=='dep'||S.ch!==2)return;S.sel=S.list=null;D.cut=D.cut.includes(name)?D.cut.filter(n=>n!==name):[...D.cut,name].sort((a,b)=>D.labs.indexOf(a)-D.labs.indexOf(b));
  const t=performance.now();row().list.forEach((q,r)=>{const c=D.companies[q.i],a=left(q,D.cut);c.tw.forEach(w=>{delete w.w.a});c.tw.push({w:{a},t0:t+r*35,d:800,ease:EASE.io});if(calm){c.a=a;c.tw=[]}});paint();wake()}
function pick(i){ // a click in chapter 1 or 2
  if(D.rain||D.fly)return;const move=()=>{if(S.ch===2&&!calm&&now_)cam={from:{...now_},t:performance.now(),d:450,e:EASE.io}};if(S.ch===2&&i!==null&&D.companies[i].tw.length)return;
  S.sel=i===S.sel?null:i;S.list=null;S.hov=null;move();if(S.ch===2)paint();wake()}
const source=l=>away(l.src,l.via),upto=l=>(l.q?l.q+' ':'')+exact(l.usd);
// the deals that are not ranked: what each is, and why it does not count. "unstated": the kind of the deal was not confirmed in its filing
const WHY={guarantee:'A guarantee by',takeover:'A takeover by',lease:'Equipment on lease from',unstated:'A deal with'},NOT={guarantee:'It brings no cash.',takeover:'It pays the old owners.',lease:'It is neither cash nor an order.',unstated:'Its kind was not confirmed in the filing.'};
const stop=t=>t.endsWith('.')?t:t+'.'; // "Inc." ends a sentence by itself
const deal=(l,lost)=>el('li',{class:WHY[l.g]?'off':lost?'lost':undefined},el('b',null,upto(l)),el('span',null,`${WHY[l.g]?WHY[l.g]+' ':''}${WHY[l.g]?stop(l.who)+' '+NOT[l.g]+' Not counted.':l.who}`),el('small',null,day(l.day)+' · ',source(l)));
const order=l=>el('li',null,el('b',null,upto(l)),el('span',null,`${l.to}${l.n>1?`, ordered by ${l.who.replace(/, ([^,]*)$/,' and $1')} together`:''}`),el('small',null,day(l.day)+' · ',source(l)));
const rest=()=>{const in_=row().list,q=D.rank[S.g].filter(x=>!in_.includes(x));return {q,usd:q.reduce((m,x)=>m+x.usd,0)}};
const KIND={guarantee:['a guarantee','guarantees'],takeover:['a takeover','takeovers'],lease:['a lease','leases'],unstated:['a deal of unconfirmed kind','deals of unconfirmed kind']};
const off=D.list.filter(l=>WHY[l.g]),kinds=and(Object.keys(KIND).map(k=>{const n=off.filter(l=>l.g===k).length;return n?KIND[k][n>1?1:0]:''}).filter(Boolean)),open_=off.filter(l=>l.g==='unstated').length; // open_: how many of them have no confirmed kind
const reason=!open_?'The companies get no cash and no order.':open_<off.length?'The companies get no cash and no order, or the kind of the deal was not confirmed.':'The kind of the deal was not confirmed in the filing.';
const NAME={inv:'Investments',ord:'Orders'};
function paint(){ // everything that is text
  const st=$('stage'),ch=S.ch,open=S.sel!==null||S.list;st.className=(ch==='x'?'x':'story c'+ch+' g-'+S.g)+(open&&ch===2?' open':'')+(S.list&&ch===2?' long':'');
  document.querySelectorAll('[data-go-to]').forEach(b=>{const on=b.dataset.goTo==(place()===2?1:place());b.setAttribute('aria-current',on?'step':'false')});
  $('next').hidden=ch==='x';if(ch!=='x')$('next').textContent='Next: '+NEXT[place()];
  const say=$('say'),under=$('under');fill(under);$('shut').hidden=!(open&&ch===2);fit();
  if(ch==='x')return card();
  if(ch===1){say.className='one';fill(say,el('span',null,`${D.deals} final deals add up to`),el('strong',{id:'num','aria-hidden':'true'},trillion(D.total)),el('span',{class:'vh'},trillion(D.total)+'.'));fill(under,el('p',null,'What was agreed, not what was paid.'));return}
  document.querySelectorAll('[data-g]').forEach(b=>{b.setAttribute('aria-pressed',b.dataset.g===S.g);fill(b,NAME[b.dataset.g]+' ',el('span',null,exact(Math.round(D.sum[b.dataset.g]))))});
  const co=S.sel!==null?D.companies[S.sel].name:S.list&&S.list.name;
  if(co){const pay=S.g==='pay',dep=S.g==='dep',fund=S.g==='fund',one=fund&&D.rank.fund.find(q=>q.name===co),l=D.list.filter(l=>pay?l.g==='ord'&&l.by===co:dep?l.g==='ord'&&l.to===co:fund?l.to===co&&(one.lab===undefined?l.g==='inv':l.g==='ord'&&l.p===one.lab):l.to===co&&(S.g==='new'?!WHY[l.g]:l.g===S.g)),o=pay||dep||one?.lab!==undefined?[]:D.list.filter(l=>l.to===co&&WHY[l.g]),v=l.reduce((m,x)=>m+x.usd,0);say.className='mid';
    if(S.sel!==null)D.companies[S.sel].deals=dealsOf(D,S.g,S.sel);
    fill(say,bold(co),` ${pay?`is behind orders of ${exact(v)}`:`gets ${exact(v)} ${{inv:'from investors',ord:'in orders',new:'so far',fund:one?.lab===undefined?'from investors':'in orders from '+D.companies[one.lab].name,dep:'in orders'}[S.g]}`}.`);if(dep&&D.cut.length)fill(say,bold(co),` keeps ${exact(left(D.rank.dep.find(q=>q.name===co),D.cut))} of ${exact(v)}.`);fill(under,el('ul',null,l.map(x=>pay?order(x):deal(x,dep&&D.cut.includes(x.by))),o.map(x=>deal(x))))}
  else if(S.list==='rest'){const r=rest();say.className='mid';say.textContent=r.q.length===1?`1 more company ${S.g==='pay'?'is behind':'has'} ${exact(r.usd)}.`:`${r.q.length} more companies ${S.g==='pay'?'are behind':'share'} ${exact(r.usd)}.`;fill(under,el('ul',{class:'cols'},r.q.map(q=>el('li',null,el('button',{'data-co':q.name},el('span',null,q.name),el('b',null,exact(q.usd)))))))}
  else if(S.list==='off'&&S.g==='new'){say.className='mid';say.textContent=`${D.new.out.length} more got ${D.new.out.length===1?'its':'their'} first money here in this time.`;fill(under,el('ul',null,D.new.out.map(q=>el('li',null,el('b',null,exact(q.usd)),el('span',null,`${q.name}: ${q.seen?'not new, in this data since '+day(q.seen):q.f==='unplaced'?'new here, not placed on a layer yet':'not a cloud or data centre company ('+layer(q.f)+')'}`),el('small',null,day(q.day))))))}
  else if(S.list==='off'){say.className='mid';fill(say,`${exact(Math.round(D.sum.off))} are not ranked.`,el('i',null,reason));fill(under,el('ul',null,off.map(l=>el('li',null,el('b',null,upto(l)),el('span',null,`${l.to}: ${WHY[l.g].toLowerCase()} ${l.g==='unstated'?stop(l.who)+' '+NOT[l.g]:l.who}`),el('small',null,day(l.day)+' · ',source(l))))))}
  else{const [a,b,c]=words(D,S.g),put=q=>q.map(x=>Array.isArray(x)?x.map((n,i)=>[i?i<x.length-1?', ':' and ':'',bold(n)]):x);say.className='';fill(say,put(a),b?el('i',null,put(b)):'');fill(under,c?el('p',null,c):'')}
  fill($('cut'),D.labs.map(n=>el('button',{'data-cut':n,'aria-pressed':D.cut.includes(n)},'Without '+n)));
  const r=rest();$('rest').hidden=!r.q.length||D.cut.length>0;$('rest').textContent=`${r.q.length} more, ${exact(r.usd)}`;$('off').hidden=['pay','fund','dep'].includes(S.g)||!(S.g==='new'?D.new.out:off).length;
  $('off').textContent=S.g==='new'?'Not shown: '+and(D.new.out.map(q=>q.name)):`${exact(Math.round(D.sum.off))} not ranked: ${kinds}`;
  fill($('rank'),row().list.map((q,k)=>{const r=row(),up=q.usd*r.zk+r.wide*TILT+r.num+18;return el('li',null,el('button',{'data-pick':q.i,'aria-pressed':q.i===S.sel,css:{left:W/2+r.at[k]-r.pitch/2+'px',top:r.base-up+'px',width:r.pitch+'px',height:up+52+'px'}},el('span',{class:'vh'},`${q.name}, ${exact(worth(D,S.g,q))}, ${S.g==='fund'?dealsOf(D,'fund',q.i).map(l=>(l.q?l.q+' ':'')+exact(l.usd)+(q.lab===undefined?' from ':' in orders from ')+l.who).join('; '):layer(q.f)}`)))})); // a real button over each tower
  fit();if(open){const a=cv.getBoundingClientRect(),b=$('tale').getBoundingClientRect();S.cover=[b.left-a.left,b.top-a.top,b.right-a.left,b.bottom-a.top]}else S.cover=null}
function fit(){ // the sentence stands right of the tall towers; an opened tower has its card beside it, over the grey ones
  const t=$('tale'),s=$('switch'),cb=$('cut');t.style.cssText=s.style.cssText=cb.style.cssText='';if(S.ch!==2)return;const r=row(),phone=W<700,x0=r.at.length?W/2+r.at[0]-r.pitch/2:r.months.length?W/2+r.months[0].a:Math.max(28,W*.03),top=n=>n*r.zk+r.wide*TILT+r.num+30;
  const k=S.sel===null?-1:r.list.findIndex(q=>q.i===S.sel);if(phone){if(k>=0)t.style.maxHeight=Math.max(190,r.base-top(r.list[k].usd)-u_()*.3-40-104)+'px';return}
  const high=i=>S.g==='pay'||S.g==='dep'?r.list[i]?.usd||0:S.g==='new'||S.g==='fund'?0:Math.max(...['inv','ord'].map(g=>D.rank[g][i]?.usd||0));let i=0;while(i<3&&r.base-top(high(i))<H*.46)i++;
  const edge=Math.max(28,W*.03),left=x0+(i?i+.75:0)*r.pitch;t.style.left=s.style.left=cb.style.left=left+'px';t.style.right=edge+'px';
  if(k>=0&&r.at[k]<r.pitch/4)t.style.left=Math.max(S.g==='new'||S.g==='fund'?0:left,W/2+r.at[k]+r.pitch/2+r.num*(S.g==='pay'?6:3))+'px';else if(k>=0){t.style.left=edge+'px';t.style.right=W/2-r.at[k]+r.pitch/2+6+'px'}
  if(k>=0||S.list)t.style.maxHeight=H-124-96+'px'}
const u_=()=>aim(D,S,W,H,side).u;
document.addEventListener('click',e=>{const q=s=>e.target.closest(s);let b;
  if(b=q('[data-cut]')){const n=b.dataset.cut;cut(n);[...$('cut').children].find(b=>b.dataset.cut===n)?.focus({preventScroll:true})}else if(b=q('[data-go-to]'))go(b.dataset.goTo==='1'&&place()===2?2:+b.dataset.goTo);else if(b=q('[data-g]'))go(b.dataset.g==='inv'?1:2);else if(q('#next'))go(place()+1);
  else if(q('#shut')){if(S.sel!==null)pick(S.sel);else{S.list=null;paint();wake()}}else if(q('#rest')||q('#off')){S.sel=null;S.list=q('#rest')?'rest':'off';paint();wake()}
  else if(b=q('[data-co]')){S.list={name:b.dataset.co};paint();wake()}else if(b=q('[data-pick]')){const i=b.dataset.pick;pick(+i);document.querySelector(`[data-pick="${i}"]`).focus({preventScroll:true})}
  else if(q('#src'))$('sources').showModal();else if(q('#law'))$('legal').showModal();else if(q('#asof'))$('news').showModal();else if(b=['sources','news','legal'].find(i=>e.target===$(i)||$(i).open&&q('.done')))$(b).close()});
for(const [t,on] of [['focusin',1],['focusout',0],['pointerover',1],['pointerout',0]])$('rank').addEventListener(t,e=>{const b=e.target.closest('[data-pick]');S.hov=on&&b?+b.dataset.pick:null;wake()});
document.addEventListener('keydown',e=>{if(e.defaultPrevented||$('sources').open||$('news').open||$('legal').open||e.target.matches('select,input')||e.altKey||e.ctrlKey||e.metaKey)return;
  if(e.key==='Escape'&&story()&&(S.sel!==null||S.list)){if(S.sel!==null)pick(S.sel);else{S.list=null;paint();wake()}}
  const p=place()+({ArrowRight:1,ArrowLeft:-1}[e.key]||0);if(p!==place()&&PATH[p]){e.preventDefault();go(p)}});
{const by=D.said.from,pc=v=>D.total?Math.round(v/D.total*100):0;
 fill($('from'),el('p',null,`${pc(D.total-by.filing)}% of the dollars come from two public lists, ${pc(by.filing)}% from filings to the U.S. SEC.`),el('ul',null,D.sources.map(s=>el('li',null,away(s.url,s.name),el('span',null,s.by+', ',away(D.licence.url,D.licence.name),`, ${exact(Math.round(by[s.id]))}`)))),el('p',null,'The lists were grouped and added up here. Investors can pay for orders with money they put in, so a dollar can count twice.'))}
const ro=new ResizeObserver(()=>{R=Math.min(2,devicePixelRatio||1);W=cv.clientWidth;H=cv.clientHeight;side=innerWidth>980;[cv,bg].forEach(c=>{c.width=W*R;c.height=H*R});key='';now_=cam=null;
  if(S.ch===2){paint();D.fly=null;plan(D,S,0,env(2,true))}wake()});ro.observe(cv);
const PARTS=['m','f','ang','tilt','ox','oy','zk','cx','cy','z'];
function frame(now){
  raf=0;const dt=last&&now-last<200?Math.min(.034,(now-last)/1000):.016;last=now;if(!W)return;
  const small=W<700,T=aim(D,S,W,H,side),n={u:T.u};let busy=false;
  if(fresh){fresh=false;if(!calm){rain(D,now);cam={from:{...T,ang:T.ang-.62,tilt:.62,z:.82},t:now,d:Math.max(1,D.rain.end-now),e:EASE.out}}else D.companies.forEach(c=>{c.lab=1;c.show=c.city})}
  if(story()){
    const q=cam?Math.max(0,Math.min(1,(now-cam.t)/cam.d)):1,e=cam?cam.e(q):1;for(const p of PARTS)n[p]=q<1?cam.from[p]+(T[p]-cam.from[p])*e:T[p];if(q>=1)cam=null;else busy=true}
  else{const k=calm||!now_?1:1-Math.exp(-dt*4.2),fast=calm||!now_?1:1-Math.exp(-dt*16),A=now_||T;busy=!calm;
    for(const p of PARTS){const d=T[p]-A[p],f=p==='ang'&&down?fast:k;n[p]=Math.abs(d)<1e-4*(p==='ox'||p==='oy'?1e3:p==='zk'?.1:1)?T[p]:A[p]+d*f}}
  n.cam={x:n.cx,y:n.cy,z:n.z};now_=n;const near=S.view==='usa'&&!story();
  if(D.rain){busy=true;if(now>=D.rain.end){D.rain=null;D.companies.forEach(c=>{if(c.city){c.a=c.rec;c.tw=[{w:{lab:1},t0:now,d:300,ease:EASE.out}]}})}}
  if(story()){busy=run(D,now)||busy;if(D.fly)busy=soar(D,S,now,env(2))||busy;
    D.companies.forEach((c,i)=>{const on=i===S.sel,want=on?n.u*(S.ch===2?.3:.8):0,o=on||S.g==='fund'&&S.ch===2&&!D.fly&&c.show>.5&&c.deals&&!c.tw.some(w=>'x' in w.w)?1:0;if(calm){c.lift=want;c.open=o}else{for(let j=0;j<2;j++)if(spring(c,want,dt/2))busy=true;if(c.open!==o){c.open+=(o-c.open)*(1-Math.exp(-dt*9));if(Math.abs(c.open-o)<.004)c.open=o;busy=true}}});
    if(S.ch===1){const all=D.companies.reduce((m,c)=>m+(c.city?c.rec:0),0),is=D.rain?D.companies.reduce((m,c)=>m+(c.city&&now>=c.at?landed(c,now):0),0):all;$('num').textContent=trillion(all?D.total*is/all:D.total)}}
  else for(let i=0,j=calm?1:2;i<j;i++)step(D,{world:S.view!=='city',near,sel:S.sel,hov:S.hov,grp:S.grp,calm,pace:calm?1e6:4.2},calm?1:dt/j,n.u);
  const fs=small?12:14,v={...n,W,H,sel:S.sel,hov:S.hov,grp:S.grp,near,t:calm&&!story()?4000:now,ch:S.ch,row:S.ch===2?row():null,list:S.ch===2&&S.list,cover:S.cover,minName:S.ch===1?(small?100:36):S.view==='city'?(small?150:55):small?near?100:400:near?40:110,fs:S.ch===2?Math.max(12,Math.min(16,row().pitch/9)):fs};
  const kk=[n.m,n.f,n.ang,n.tilt,n.ox,n.oy,n.cx,n.cy,n.z,S.grp&&(S.grp.floor||S.grp.country)].join();
  if(kk!==key){key=kk;bx.setTransform(R,0,0,R,0,0);bx.clearRect(0,0,W,H);ground(bx,D,v)}
  g.setTransform(1,0,0,1,0,0);g.clearRect(0,0,cv.width,cv.height);g.drawImage(bg,0,0);g.setTransform(R,0,0,R,0,0);
  hits=story()?tale(g,D,v):scene(g,D,v);if(busy)wake()}
paint();document.fonts?.ready.then(()=>{key='';wake()});wake(); // the font can come after the first picture. Without a key the ground is drawn again too: its names stand in a picture of their own

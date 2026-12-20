// Trainingschronik: Zustand, Hilfsfunktionen, Anzeige und Formular
// Stapel-Tabellen am Handy: jede Zelle bekommt die Spaltenüberschrift als Beschriftung
new MutationObserver(()=>{for(const c of document.querySelectorAll('.stack td:not([data-l])')){let i=0,p=c;while(p=p.previousElementSibling)i+=p.colSpan;c.dataset.l=c.closest('table').rows[0].cells[i]?.textContent||''}}).observe(document,{childList:true,subtree:true})

const $=i=>document.getElementById(i);
const SP={Laufen:'var(--run)',Trail:'var(--trail)',Skitour:'var(--ski)',Kraft:'var(--kraft)',Rad:'var(--rad)'};
const foot=it=>it.sport!=='Rad';
const SPORTS=Object.keys(SP);
let S={hk:GOAL1.date,nw:'',hfmax:HFMAX_DEFAULT,kraft:KRAFT_DEFAULT};
document.querySelectorAll('.g1n').forEach(e=>e.textContent=GOAL1.name);document.querySelectorAll('.g2n').forEach(e=>e.textContent=GOAL2.name);
let items=[];let metric='hm';let editId=null;let lastDel=null;
let db=null,uid=null,store='local';

const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const pd=s=>{const[y,m,d]=s.split('-').map(Number);return new Date(y,m-1,d)};
const ds=d=>`${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`;
const today=()=>{const d=new Date();d.setHours(0,0,0,0);return d};
const num=v=>{if(v===''||v==null)return null;const n=parseFloat(String(v).replace(',','.'));return isFinite(n)?n:null};
const fmt=(n,d=0)=>n==null?'–':n.toLocaleString('de-DE',{minimumFractionDigits:d,maximumFractionDigits:d});
const parseDur=s=>{if(!s)return null;const p=String(s).trim().split(':').map(Number);if(p.some(isNaN))return null;let t=0;for(const x of p)t=t*60+x;if(p.length===2)t*=60;return t};
const fmtDur=t=>{if(t==null)return'–';t=Math.round(t);const h=Math.floor(t/3600),m=Math.floor(t%3600/60),s=t%60;return`${h}:${String(m).padStart(2,'0')}:${String(s).padStart(2,'0')}`};
const pace=it=>it.sport==='Rad'&&it.km>0&&it.dur?fmt(it.km/(it.dur/3600),1)+' km/h':it.km>0&&it.dur&&(it.sport==='Laufen'||it.sport==='Trail')?(()=>{const p=it.dur/it.km;return`${Math.floor(p/60)}:${String(Math.round(p%60)).padStart(2,'0')}`})():'';
const monday=d=>{const x=new Date(d);x.setHours(0,0,0,0);x.setDate(x.getDate()-((x.getDay()+6)%7));return x};
const daysTo=s=>s?Math.round((pd(s)-today())/864e5):null;
const zoneOf=hr=>{const p=hr/S.hfmax;return p<.6?0:p<.7?1:p<.8?2:p<.9?3:4};
const ZF=[1,1.5,2.5,3.5,5];
const trimp=it=>(it.dur||0)/60*(it.hr?ZF[zoneOf(it.hr)]:(it.sport==='Kraft'?1.5:2));

function msg(t){$('f-msg').textContent=t}
function toast(t){$('toastTxt').textContent=t;$('toast').style.display='flex';clearTimeout(toast.t);toast.t=setTimeout(()=>$('toast').style.display='none',6000)}

/* ---------- render ---------- */
function weeks(n){
 const m0=monday(today());const out=[];
 for(let i=n-1;i>=0;i--){const s=new Date(m0);s.setDate(s.getDate()-7*i);const e=new Date(s);e.setDate(e.getDate()+7);
  const w={start:s,by:{}};for(const sp of SPORTS)w.by[sp]={hm:0,km:0,h:0};
  for(const it of items){const d=pd(it.date);if(d>=s&&d<e){const b=w.by[it.sport]||w.by.Laufen;if(foot(it)){b.hm+=it.hm||0;b.km+=it.km||0}b.h+=(it.dur||0)/3600}}
  out.push(w)}
 return out;
}
const tot=(w,m)=>SPORTS.reduce((a,sp)=>a+w.by[sp][m],0);
function within(days){const t=today();const s=new Date(t);s.setDate(s.getDate()-days+1);return items.filter(it=>{const d=pd(it.date);return d>=s&&d<=t})}

function render(){
 const W=weeks(16);const cur=W[W.length-1];
 const l28=within(28);const sum=(a,k)=>a.reduce((x,i)=>x+(i[k]||0),0);
 // goals
 const g=[[GOAL1.name,S.hk],[GOAL2.name,S.nw]];
 $('goals').innerHTML=g.map(([n,d])=>{const t=daysTo(d);return`<div class="goal">${d?`<b>${t>=0?fmt(t):'✓'}</b>${t>=0?'Tage bis ':''}${esc(n)}`:`${esc(n)}: <span class="mute">Datum in den Einstellungen eintragen</span>`}</div>`}).join('');
 // finding
 if(!items.length){$('finding').textContent='Noch keine Einheiten. Trag unten die erste ein oder lade eine GPX-Datei hoch.'}
 else{
  const avgHm=W.slice(-5,-1).reduce((a,w)=>a+tot(w,'hm'),0)/4;
  const ch=tot(cur,'hm');
  $('finding').textContent=`Diese Woche bisher ${fmt(ch)} Hm und ${fmt(tot(cur,'km'),1)} km. Schnitt der 4 Wochen davor: ${fmt(avgHm)} Hm pro Woche.`;
 }
 // kpis
 const f28=l28.filter(foot);
 const k=[
  ['Kilometer, 28 Tage',fmt(sum(f28,'km'),0),`${fmt(sum(f28,'km')/4,1)} pro Woche`],
  ['Höhenmeter, 28 Tage',fmt(sum(f28,'hm')),`${fmt(sum(f28,'hm')/4)} pro Woche`],
  ['Stunden, 28 Tage',fmt(sum(l28,'dur')/3600,1),`${l28.length} Einheiten`],
  ['Einheiten gesamt',fmt(items.length),items.length?`seit ${pd(items.map(i=>i.date).sort()[0]).toLocaleDateString('de-DE')}`:'']
 ];
 $('kpis').innerHTML=k.map(([a,b,c])=>`<div class="kpi"><span>${a}</span><b>${b}</b><br><small>${c}</small></div>`).join('');
 $('legend').innerHTML=SPORTS.map(s=>`<span><i style="background:${SP[s]}"></i>${s}${s==='Rad'?' (nur Stunden)':''}</span>`).join('')+'<span><i style="background:#eef3f5;height:2px;width:16px;vertical-align:middle"></i>Ø 4 Wochen</span><span><i style="background:none;border:1.5px dashed #eef3f5;width:14px;height:12px;vertical-align:middle"></i>Plan-Soll</span>';
 drawChart();
 // readiness
 const run=items.filter(i=>i.sport==='Laufen'||i.sport==='Trail');
 const c6=today();c6.setDate(c6.getDate()-41);const r6=run.filter(i=>pd(i.date)>=c6);
 const best=(a,k)=>a.reduce((b,i)=>(i[k]||0)>(b?.[k]||0)?i:b,null);
 const k6=best(r6,'km'),d6=best(r6,'dur'),kA=best(run,'km'),dA=best(run,'dur');
 const dt=i=>i?pd(i.date).toLocaleDateString('de-DE',{day:'numeric',month:'numeric',year:'2-digit'}):'';
 const R=[[GOAL1.name,GOAL1.km,GOAL1.hm,GOAL1.h],[GOAL2.name,GOAL2.km,GOAL2.hm,GOAL2.h]];
 const vol=(from,to)=>{const r={km:0,hm:0,h:0};for(const it of items){const d=pd(it.date);if(d>=from&&d<to){if(foot(it)){r.km+=it.km||0;r.hm+=it.hm||0}r.h+=(it.dur||0)/3600}}return r};
 const t1=today();t1.setDate(t1.getDate()+1);const t0=new Date(t1);t0.setDate(t0.getDate()-28);const tm=new Date(t0);tm.setDate(tm.getDate()-28);
 const V=vol(t0,t1),Vp=vol(tm,t0);const PK=PLAN.slice(16,20),pkHm=PK.reduce((a,p)=>a+p[2],0),pkH=PK.reduce((a,p)=>a+p[1],0);
 const chg=(a,b)=>{if(!b)return'';const c=Math.round((a/b-1)*100);return`<span style="color:${c>15?'var(--warn)':c<-15?'var(--mute)':'var(--ok)'}">${c>0?'▲ +':c<0?'▼ ':'± '}${c} %</span>`};
 const volHtml=`<h3 style="margin-top:8px">Umfang letzte 4 Wochen</h3>
  <div class="vols">${[['km',V.km,Vp.km,0,'km'],['Höhenmeter',V.hm,Vp.hm,0,'Hm'],['Stunden',V.h,Vp.h,1,'h']].map(([l,v,pv,d,u])=>`<div><span class="mute">${l}</span><b>${fmt(v,d)}</b><small>${chg(v,pv)} <span class="mute">zu den 4 Wochen davor (${fmt(pv,d)})</span></small></div>`).join('')}</div>
  ${bar('Höhenmeter im Vergleich zum Spitzenblock des Plans',V.hm,pkHm,' Hm',0,`Spitzenblock Woche 17–20 (April/Mai): ${fmt(pkHm)} Hm in 4 Wochen`)}
  ${bar('Stunden im Vergleich zum Spitzenblock des Plans',V.h,pkH,' h',1,`Spitzenblock: ${fmt(pkH)} h in 4 Wochen`)}`;
 $('ready').innerHTML=volHtml+R.map(([n,km,hm,hh])=>`<h3 style="margin-top:8px">${n} <span class="mute" style="font:14px Inter">${km} km · ${fmt(hm)} Hm · geschätzt ca. ${hh} h</span></h3>
  ${bar('Längster Lauf, letzte 6 Wochen',k6?.km||0,km,' km',1,kA?`Bestwert: ${fmt(kA.km,1)} km am ${dt(kA)}`:'')}
  ${bar('Längste Zeit am Stück, letzte 6 Wochen',(d6?.dur||0)/3600,hh,' h',1,dA?`Bestwert: ${fmtDur(dA.dur)} am ${dt(dA)}`:'')}`).join('');
 // load
 const a7=within(7).reduce((a,i)=>a+trimp(i),0),c28=within(28).reduce((a,i)=>a+trimp(i),0)/4;
 $('load7').textContent=fmt(a7);
 const first=items.length?pd(items.map(i=>i.date).sort()[0]):today();const hist=(today()-first)/864e5;
 if(c28>0&&hist<21){$('acwr').textContent='–';$('acwr').style.color='';$('acwrTxt').textContent='Aussagekräftig ab 3 Wochen Daten. Bis dahin zählt nur die Last der letzten 7 Tage.'}
 else if(c28>0){const r=a7/c28;$('acwr').textContent=fmt(r,2);$('acwr').style.color=r>1.5?'var(--warn)':r<.8?'var(--mute)':'var(--ok)';
  $('acwrTxt').textContent=r>1.5?'Deutlich mehr als gewohnt: Verletzungsrisiko steigt, plane Erholung ein.':r>1.3?'Spürbare Steigerung, noch im Rahmen. Nicht weiter erhöhen.':r<.8?'Weniger als gewohnt: Erholungswoche oder Formverlust.':'Im grünen Bereich: Belastung passt zu dem, was du gewohnt bist.'}
 else{$('acwr').textContent='–';$('acwrTxt').textContent='Braucht Einheiten aus den letzten 4 Wochen.'}
 const zt=[0,0,0,0,0];for(const i of l28)if(i.hr&&i.dur)zt[zoneOf(i.hr)]+=i.dur;const zs=zt.reduce((a,b)=>a+b,0);
 const ZN=['Z1 <60 %','Z2 60–70 %','Z3 70–80 %','Z4 80–90 %','Z5 >90 %'],ZC=['#8fd0e6','#3d8bd4','#3aa76d','#f07c2a','#e5484d'];
 $('zones').innerHTML=zs?ZN.map((n,i)=>`<div class="zone"><span>${n}</span><div class="track"><div class="fill" style="width:${zt[i]/zs*100}%;background:${ZC[i]}"></div></div><span>${fmt(zt[i]/3600,1)} h</span></div>`).join(''):'<p class="mute">Noch keine Einheiten mit Ø-HF in den letzten 28 Tagen.</p>';
 $('hfmaxTxt').textContent=S.hfmax;
 renderList();renderPlan();renderMix(zt,zs);renderVam();renderYear();applyFold();renderForm();
 $('g-auto').checked=S.autoG!==false;$('s-hk').value=S.hk||'';$('s-nw').value=S.nw||'';$('s-hfmax').value=S.hfmax;$('s-kraft').value=S.kraft??2;
}
function bar(l,v,goal,u,d,note){const p=Math.min(100,goal?v/goal*100:0);return`<div class="bar"><div class="lab"><span>${l}</span><span><b>${fmt(v,d)}</b>${u} · ${fmt(p)} %</span></div><div class="track"><div class="fill" style="width:${p}%"></div></div>${note?`<div class="mute" style="font-size:13px;margin-top:3px">${note}</div>`:''}</div>`}

let range=16,selW=null;
function niceStep(mx){const raw=mx/4,p=10**Math.floor(Math.log10(raw)),f=raw/p;return(f<=1?1:f<=2?2:f<=2.5?2.5:f<=5?5:10)*p}
function drawChart(){
 const svg=$('chart');const w=svg.clientWidth,h=svg.clientHeight;if(!w)return;
 const m=metric,dec=m==='hm'?0:1,U=m==='hm'?' Hm':m==='km'?' km':' h';
 const W=weeks(range),PW=planWeeks(),pIdx=new Map(PW.map(p=>[ds(p.s),p])),cur=monday(today());
 const fut=m==='km'?[]:PW.filter(p=>p.s>cur).slice(0,range>26?8:4);
 const A=[...W.map(x=>({w:x,s:x.start,v:tot(x,m),plan:pIdx.get(ds(x.start))})),...fut.map(p=>({f:1,s:p.s,v:0,plan:p}))];
 const sv=a=>a.plan&&m!=='km'?(m==='hm'?a.plan.hm:a.plan.h):null;
 const st=niceStep(Math.max(1,...A.map(a=>Math.max(a.v,sv(a)||0)))),max=Math.ceil(Math.max(1,...A.map(a=>Math.max(a.v,sv(a)||0)))/st)*st;
 const top=14,bot=24,left=2,right=40,n=A.length,gw=(w-left-right)/n,bw=Math.max(3,gw*(n>30?.78:.66)),ch=h-top-bot,Y=v=>top+ch*(1-v/max);
 const nowI=W.length-1,sel=selW??nowI;
 let o='',lab='',hit='';
 for(let v=0;v<=max+1e-9;v+=st){const y=Y(v);o+=`<line x1="0" x2="${w-right+4}" y1="${y}" y2="${y}" stroke="#2c3d47" ${v?'stroke-dasharray="3 4"':''}/>`;if(v)lab+=`<text x="${w-2}" y="${y+4}" text-anchor="end" fill="#97a9b2" font-size="12">${fmt(v,st%1?1:0)}</text>`}
 const pts=[];
 A.forEach((a,i)=>{const x=left+i*gw+(gw-bw)/2,cx=x+bw/2,dim=selW!=null&&i!==sel?' opacity=".55"':'';
  const s0=sv(a);
  if(s0!=null){const sy=Y(s0);o+=`<rect x="${x}" y="${sy}" width="${bw}" height="${top+ch-sy}" fill="none" stroke="#eef3f5" stroke-opacity="${a.f?.55:.85}" stroke-width="1.5" stroke-dasharray="4 3" rx="2"/>`}
  if(!a.f){const iw=s0!=null?Math.max(2,bw*.7):bw,ix=x+(bw-iw)/2;let y=top+ch;for(const sp of SPORTS){const v=a.w.by[sp][m];if(!v)continue;const bh=v/max*ch;y-=bh;o+=`<rect x="${ix}" y="${y}" width="${iw}" height="${bh}" fill="${SP[sp]}"${dim}/>`}
   if(i>=3){const av=A.slice(i-3,i+1).reduce((s,b)=>s+b.v,0)/4;pts.push(`${cx},${Y(av)}`)}}
  if(i===sel&&!a.f&&a.v)o+=`<text x="${cx}" y="${Math.max(12,Y(a.v)-6)}" text-anchor="middle" fill="#f07c2a" font-size="13" font-weight="600" paint-order="stroke" stroke="#16232b" stroke-width="4">${fmt(a.v,dec)}</text>`;
  let L='';
  if(n>30){const pm=i?A[i-1].s.getMonth():-1;if(a.s.getMonth()!==pm&&i>0)L=a.s.toLocaleDateString('de-DE',{month:'short'})}
  else{const step=w<520?4:2;if((nowI-i)%step===0&&!a.f)L=i===nowI?'jetzt':a.s.toLocaleDateString('de-DE',{day:'numeric',month:'numeric'});if(a.f&&i===n-1)L='Plan'}
  if(L)lab+=`<text x="${cx}" y="${h-6}" text-anchor="${i===n-1?'end':'middle'}" fill="${i===nowI?'#f07c2a':'#97a9b2'}" font-size="12">${L}</text>`;
  hit+=`<rect data-i="${i}" x="${left+i*gw}" y="0" width="${gw}" height="${h}" fill="transparent"/>`;
 });
 if(pts.length>1)o+=`<polyline points="${pts.join(' ')}" fill="none" stroke="#eef3f5" stroke-width="2" stroke-linejoin="round" opacity=".85"/>`;
 svg.innerHTML=o+lab+hit;
 // info
 const a=A[Math.min(sel,n-1)];const e=new Date(a.s);e.setDate(e.getDate()+7);
 const span=`${a.s.toLocaleDateString('de-DE',{day:'numeric',month:'short'})} – ${new Date(e-864e5).toLocaleDateString('de-DE',{day:'numeric',month:'short',year:'numeric'})}`;
 const pl=a.plan?`Plan Woche ${a.plan.i+1} · ${a.plan.ph} · Schlüsseleinheit: ${a.plan.key}`:'';
 const so=(v,sv_,d)=>a.plan?`<span class="u">/ ${fmt(sv_,d)} Soll</span>`:'';
 if(a.f){$('wkInfo').innerHTML=`<span class="wt">${span} · kommende Woche</span><span><b>0</b><span class="u">Hm</span>${so(0,a.plan.hm,0)}</span><span><b>0,0</b><span class="u">h</span>${so(0,a.plan.h,1)}</span><span class="pl">${pl}</span>`;return}
 const its=items.filter(it=>{const d=pd(it.date);return d>=a.s&&d<e});const T=k=>tot(a.w,k);
 const bys=SPORTS.map(sp=>[sp,its.filter(i=>i.sport===sp).length]).filter(x=>x[1]);
 $('wkInfo').innerHTML=`<span class="wt">${i18w(a,nowI,sel)}${span}</span><span><b>${fmt(T('hm'))}</b><span class="u">Hm</span>${a.plan?so(0,a.plan.hm,0):''}</span><span><b>${fmt(T('km'),1)}</b><span class="u">km</span></span><span><b>${fmt(T('h'),1)}</b><span class="u">h</span>${a.plan?so(0,a.plan.h,1):''}</span><span><b>${its.length}</b><span class="u">Einheiten</span></span><span class="sp">${bys.map(([sp,c])=>`<i style="background:${SP[sp]}"></i>${sp} ${c}`).join('')}</span>${pl?`<span class="pl">${pl}</span>`:''}`;
}
const i18w=(a,nowI,sel)=>sel===nowI?'Diese Woche · ':'';

function filtered(){const f=$('flt').value,q=$('q').value.trim().toLowerCase();return items.filter(i=>(!f||i.sport===f)&&(!q||(i.note||'').toLowerCase().includes(q))).sort((a,b)=>b.date.localeCompare(a.date))}
function renderList(){
 const L=filtered();
 if(!items.length){$('listWrap').innerHTML='<div class="empty"><h3>Deine Chronik ist noch leer</h3><p class="mute">Die erste Einheit erscheint hier, sobald du sie oben speicherst.</p></div>';return}
 $('listWrap').innerHTML=`<div class="scroll"><table class="stack" id="list"><thead><tr><th>Datum</th><th>Sport</th><th>km</th><th>Hm</th><th>Dauer</th><th>Ø-HF</th><th>Pace</th><th>Bewertung</th><th></th></tr></thead><tbody>${L.map(i=>`<tr><td class="n">${pd(i.date).toLocaleDateString('de-DE',{weekday:'short',day:'2-digit',month:'2-digit',year:'2-digit'})}</td><td><span class="tag" style="background:${SP[i.sport]}"></span>${esc(i.sport)}</td><td class="n">${i.km!=null?fmt(i.km,1):''}</td><td class="n">${i.hm!=null?fmt(i.hm):''}</td><td class="n">${fmtDur(i.dur)}</td><td class="n">${i.hr?`${fmt(i.hr)} <span class="mute">(${Math.round(i.hr/S.hfmax*100)} %)</span>`:''}</td><td class="n">${pace(i)?(i.sport==='Rad'?pace(i):pace(i)+' /km'):''}</td><td>${esc(i.note)}</td><td><button data-c="${esc(i.id)}">Chronik-Update</button><button data-e="${esc(i.id)}">Bearbeiten</button><button data-d="${esc(i.id)}">Löschen</button></td></tr>`).join('')}</tbody></table></div>${L.length?'':'<p class="mute">Keine Treffer für diesen Filter.</p>'}`;
}
const rowsOut=()=>filtered().map(i=>({Datum:i.date,Sport:i.sport,km:i.km??'',Hm:i.hm??'',Dauer:fmtDur(i.dur),'Ø-HF':i.hr??'',Pace:pace(i),Bewertung:i.note||''}));
addEventListener('claude:export',e=>e.detail.setRows('#list',items.slice().sort((a,b)=>b.date.localeCompare(a.date)).map(i=>({Datum:i.date,Sport:i.sport,km:i.km??'',Hm:i.hm??'',Dauer:fmtDur(i.dur),'Ø-HF':i.hr??'',Pace:pace(i),Bewertung:i.note||''}))));

const KZ=()=>S.kraft??2;
const vamOf=it=>it.hm&&it.dur?it.hm/(it.dur/3600):null;
const ZL=['Z1 sehr locker','Z2 locker','Z3 moderat','Z4 Schwelle','Z5 hart'];
function chronikText(i){
 const d=pd(i.date).toLocaleDateString('de-DE',{weekday:'short',day:'2-digit',month:'2-digit',year:'numeric'});
 const p=[i.sport];
 if(i.km!=null)p.push(`${fmt(i.km,1)} km`);
 if(i.hm!=null)p.push(`${fmt(i.hm)} Hm`);
 p.push(fmtDur(i.dur));
 if(i.hr)p.push(`ØHF ${fmt(i.hr)} (${Math.round(i.hr/S.hfmax*100)} % HFmax, ${ZL[zoneOf(i.hr)]})`);
 const pc=pace(i);if(pc)p.push(i.sport==='Rad'?pc:`Pace ${pc} /km`);
 const v=vamOf(i);if(v&&i.hm>=300&&foot(i)&&i.sport!=='Kraft')p.push(`Bergtempo ${fmt(v)} Hm/h`);
 const dd=pd(i.date),pw=planWeeks().find(w=>dd>=w.s&&dd<w.e);
 let t=`Chronik-Update ${d}\n${p.join(' · ')}`;
 if(pw)t+=`\nPlan Woche ${pw.i+1} (${pw.ph}): ${fmt(pw.ihm)} / ${fmt(pw.hm)} Hm, ${fmt(pw.ih,1)} / ${fmt(pw.h,1)} h, Kraft ${pw.kr} / ${KZ()}`;
 t+=`\nBewertung: ${i.note||'–'}`;
 return t}
async function copyUpdate(b){const i=items.find(x=>x.id===b.dataset.c);if(!i)return;
 try{await navigator.clipboard.writeText(chronikText(i));b.textContent='Kopiert ✓'}catch(e){b.textContent='Kopieren nicht erlaubt'}setTimeout(()=>b.textContent='Chronik-Update',2000)}
function renderMix(zt,zs){
 if(!zs){$('mix').innerHTML='';return}
 const lo=(zt[0]+zt[1])/zs,mi=zt[2]/zs,hi=(zt[3]+zt[4])/zs,P=x=>fmt(x*100)+' %';
 const txt=hi>.2?'Mehr als 20 % intensiv (ab 80 % HFmax): Halte die nächsten Einheiten bewusst locker.':mi>.4?'Viel Zeit im mittleren Bereich (Z3): Lockere Einheiten ruhiger laufen, harte bewusst hart.':'Passt zur 80/20-Regel: Mindestens 80 % deiner Zeit liegen unter 80 % HFmax.';
 $('mix').innerHTML=`<h3 style="margin:16px 0 0">Locker und intensiv</h3><div class="mix" role="img" aria-label="Locker ${P(lo)}, moderat ${P(mi)}, intensiv ${P(hi)}"><span style="width:${lo*100}%;background:#3d8bd4"></span><span style="width:${mi*100}%;background:#3aa76d"></span><span style="width:${hi*100}%;background:#e5484d"></span></div><div class="row" style="gap:16px;font-size:13px"><span><i class="tag" style="background:#3d8bd4"></i>Locker Z1–Z2: <b>${P(lo)}</b></span><span><i class="tag" style="background:#3aa76d"></i>Moderat Z3: <b>${P(mi)}</b></span><span><i class="tag" style="background:#e5484d"></i>Intensiv Z4–Z5: <b>${P(hi)}</b></span></div><p style="margin:8px 0 0">${txt}</p>`}
function renderVam(){
 const t=today(),c1=new Date(t);c1.setDate(c1.getDate()-41);const c2=new Date(c1);c2.setDate(c2.getDate()-42);
 const ok=i=>(i.hm||0)>=300&&(i.dur||0)>=1800&&(i.sport==='Laufen'||i.sport==='Trail'||i.sport==='Skitour');
 const isRun=i=>i.sport==='Laufen'||i.sport==='Trail';
 const G=[['Laufen und Trail',isRun],['Skitour',i=>i.sport==='Skitour']];
 const avg=a=>{const s=a.reduce((x,i)=>x+i.dur,0);return s?a.reduce((x,i)=>x+i.hm,0)/(s/3600):null};
 const cards=G.map(([n,f])=>{const A=items.filter(i=>ok(i)&&f(i)),a=A.filter(i=>pd(i.date)>=c1),b=A.filter(i=>{const d=pd(i.date);return d>=c2&&d<c1});
  const va=avg(a),vb=avg(b),best=a.reduce((m,i)=>Math.max(m,vamOf(i)),0),ch=va&&vb?Math.round((va/vb-1)*100):null;
  return`<div><span class="mute">${n}</span><b>${va?fmt(va):'–'}<span class="mute" style="font:14px Inter,sans-serif"> Hm/h</span></b><small>${ch==null?'<span class="mute">noch kein Vergleich</span>':`<span style="color:${ch>=0?'var(--ok)':'var(--warn)'}">${ch>0?'▲ +':ch<0?'▼ ':'± '}${ch} %</span> <span class="mute">zu den 6 Wochen davor</span>`}</small><small class="mute">${a.length} Einheit${a.length===1?'':'en'}${best?` · beste ${fmt(best)} Hm/h`:''}</small></div>`}).join('');
 const R=items.filter(ok).sort((x,y)=>y.date.localeCompare(x.date)).slice(0,6);
 const run=avg(items.filter(i=>ok(i)&&isRun(i)&&pd(i.date)>=c1));
 $('vam').innerHTML=`<p class="mute" style="margin:0">Letzte 6 Wochen, Einheiten ab 300 Hm und 30 min</p><div class="vam2">${cards}</div>${bar('Laufen und Trail zum Vergleich mit '+esc(GOAL1.name),run||0,Math.round(GOAL1.hm/GOAL1.h),' Hm/h',0,`Orientierung: ${fmt(GOAL1.hm)} Hm in geschätzt ${fmt(GOAL1.h,1)} h sind rund ${fmt(GOAL1.hm/GOAL1.h)} Hm/h über die ganze Strecke, Flachstücke und Abstiege eingerechnet.`)}${R.length?`<div class="scroll"><table class="stack"><thead><tr><th>Datum</th><th>Sport</th><th>Hm</th><th>Dauer</th><th>Hm/h</th></tr></thead><tbody>${R.map(i=>`<tr><td class="n">${pd(i.date).toLocaleDateString('de-DE',{day:'2-digit',month:'2-digit',year:'2-digit'})}</td><td><span class="tag" style="background:${SP[i.sport]}"></span>${esc(i.sport)}</td><td class="n">${fmt(i.hm)}</td><td class="n">${fmtDur(i.dur)}</td><td class="n">${fmt(vamOf(i))}</td></tr>`).join('')}</tbody></table></div>`:'<p class="mute">Noch keine Einheiten ab 300 Hm.</p>'}`}
function renderYear(){
 const y=today().getFullYear();$('yrT').textContent=y;
 const Y=items.filter(i=>String(i.date).startsWith(y+'-'));
 if(!Y.length){$('year').innerHTML=`<p class="mute">Noch keine Einheiten in ${y}.</p>`;return}
 const agg=a=>({n:a.length,km:a.reduce((s,i)=>s+(i.km||0),0),hm:a.reduce((s,i)=>s+(i.hm||0),0),h:a.reduce((s,i)=>s+(i.dur||0),0)/3600});
 const rows=SPORTS.map(sp=>({sp,...agg(Y.filter(i=>i.sport===sp))})).filter(r=>r.n);
 const F_=Y.filter(foot),T={...agg(F_),n:Y.length,h:agg(Y).h};
 const P=agg(items.filter(i=>String(i.date).startsWith((y-1)+'-')&&foot(i)));
 const ch=(a,b)=>b&&P.n>=20?` <span style="color:${a>=b?'var(--ok)':'var(--mute)'}">${a>=b?'▲ +':'▼ '}${Math.round((a/b-1)*100)} %</span> <span class="mute">zu ${y-1}</span>`:'';
 const lg=Y.reduce((b,i)=>(i.dur||0)>(b?.dur||0)?i:b,null),mh=F_.reduce((b,i)=>(i.hm||0)>(b?.hm||0)?i:b,null);
 const dt=i=>pd(i.date).toLocaleDateString('de-DE',{day:'numeric',month:'numeric'});
 $('year').innerHTML=`<div class="vols"><div><span class="mute">Kilometer</span><b>${fmt(T.km)}</b><small>${ch(T.km,P.km)}</small></div><div><span class="mute">Höhenmeter</span><b>${fmt(T.hm)}</b><small>${ch(T.hm,P.hm)}</small></div><div><span class="mute">Stunden</span><b>${fmt(T.h)}</b><small class="mute">${T.n} Einheiten</small></div></div>
 <p style="margin:0 0 12px">${T.hm>=8849?`Das sind ${fmt(T.hm/8849,1)}× die Höhe des Mount Everest. `:''}${lg?`Längste Einheit: ${esc(lg.sport)} am ${dt(lg)}, ${fmtDur(lg.dur)}. `:''}${mh&&mh.hm?`Meiste Höhenmeter: ${fmt(mh.hm)} Hm am ${dt(mh)}`:''}</p>
 <div class="scroll"><table class="stack"><thead><tr><th>Sport</th><th>Einheiten</th><th>km</th><th>Hm</th><th>Stunden</th></tr></thead><tbody>${rows.map(r=>`<tr><td><span class="tag" style="background:${SP[r.sp]}"></span>${r.sp}</td><td class="n">${r.n}</td><td class="n">${r.km?fmt(r.km):''}</td><td class="n">${r.hm?fmt(r.hm):''}</td><td class="n">${fmt(r.h,1)}</td></tr>`).join('')}</tbody><tfoot><tr><td>Gesamt</td><td class="n">${T.n}</td><td class="n">${fmt(T.km)}</td><td class="n">${fmt(T.hm)}</td><td class="n">${fmt(T.h,1)}</td></tr></tfoot></table></div>
 <p class="mute">Gesamt-km und -Hm ohne Rad, Stunden mit allen Sportarten.</p>`}

const PLAN0=pd(PLAN_START);
function planWeeks(){return PLAN.map(([ph,h,hm,key],i)=>{const s=new Date(PLAN0);s.setDate(s.getDate()+7*i);const e=new Date(s);e.setDate(e.getDate()+7);
 let ih=0,ihm=0,n=0,lng=0,kr=0;for(const it of items){const d=pd(it.date);if(d>=s&&d<e){ih+=(it.dur||0)/3600;if(foot(it))ihm+=it.hm||0;n++;if(it.sport==='Kraft')kr++;lng=Math.max(lng,(it.dur||0)/3600)}}
 return{i,s,e,ph,h,hm,key,ih,ihm,n,lng,kr}})}
const pcol=r=>r>1.15?'var(--warn)':r>=.85?'var(--ok)':'var(--acc)';
function pbar(ist,soll,d,u){const r=soll?ist/soll:0;return`<div class="pw"><span><b>${fmt(ist,d)}</b> / ${fmt(soll,d)}${u}</span><span>${fmt(r*100)} %</span><div class="track"><div class="fill" style="width:${Math.min(100,r*100)}%;background:${pcol(r)}"></div></div></div>`}
function renderPlan(){
 const W=planWeeks();const t=today();const cur=W.find(w=>t>=w.s&&t<w.e);
 $('planBody').innerHTML=W.map(w=>{const past=w.e<=t,now=w===cur,fut=w.s>t;
  return`<tr class="${now?'now':past?'past':''}"><td class="n">${w.i+1}</td><td class="n">${w.s.toLocaleDateString('de-DE',{day:'2-digit',month:'2-digit'})}</td><td>${w.ph}</td><td style="min-width:150px">${pbar(w.ihm,w.hm,0,' Hm')}</td><td style="min-width:130px">${pbar(w.ih,w.h,1,' h')}</td><td class="n">${fut?`– / ${KZ()}`:`<span style="color:${w.kr>=KZ()?'var(--ok)':'var(--acc)'}">${w.kr} / ${KZ()}</span>`}</td><td>${w.key}</td></tr>`}).join('');
 const card=(w,title)=>w?`<div class="card"><h3>${title}: Woche ${w.i+1} · ${w.ph}</h3><p class="mute" style="margin:0 0 10px">${w.s.toLocaleDateString('de-DE',{day:'numeric',month:'long'})} bis ${new Date(w.e-864e5).toLocaleDateString('de-DE',{day:'numeric',month:'long'})}</p><p style="margin:0 0 12px"><b>Schlüsseleinheit:</b> ${w.key}</p>${pbar(w.ihm,w.hm,0,' Hm')}<div style="height:10px"></div>${pbar(w.ih,w.h,1,' h')}<p class="mute" style="margin:10px 0 0">${w.n} Einheiten · längste ${fmt(w.lng,1)} h · Kraft ${w.kr} / ${KZ()}${w.kr>=KZ()?' ✓':''}</p></div>`:'';
 if(!cur){const first=W[0];$('planNow').innerHTML=t<first.s?`<div class="card"><h3>Planstart am ${first.s.toLocaleDateString('de-DE',{day:'numeric',month:'long'})}</h3><p>Bis dahin locker bleiben.</p></div>`:'<div class="card"><h3>Plan abgeschlossen</h3><p>Glückwunsch zum Wettkampf!</p></div>';$('planNext').innerHTML=t<first.s?card(first,'Als Nächstes'):'';return}
 $('planNow').innerHTML=card(cur,'Diese Woche');
 const prev=W[cur.i-1];$('planNext').innerHTML=prev?card(prev,'Letzte Woche'):card(W[cur.i+1],'Nächste Woche');
}
function applyFold(){const H=new Set((S.hide||[]).filter(k=>k!=='chart'));
 document.querySelectorAll('[data-f]').forEach(e=>e.hidden=H.has(e.dataset.f));
 document.querySelectorAll('.tog').forEach(b=>{const off=H.has(b.dataset.t);b.textContent=off?'Einblenden':'Ausblenden';b.setAttribute('aria-expanded',String(!off))})}
document.addEventListener('click',e=>{const b=e.target.closest('.tog');if(!b)return;const H=new Set(S.hide||[]);const k=b.dataset.t;H.has(k)?H.delete(k):H.add(k);S={...S,hide:[...H]};applyFold();saveSettings()});
/* ---------- form ---------- */
function resetForm(){$('f').reset();$('f-date').value=ds(today());editId=null;$('f-cancel').hidden=true;$('formTitle').textContent='Einheit eintragen';$('f-save').textContent='Speichern'}
$('f').addEventListener('submit',e=>{e.preventDefault();
 const dur=parseDur($('f-dur').value);if(!dur){msg('Bitte Dauer als h:mm:ss oder mm:ss angeben.');return}
 const it={id:editId||('s'+Date.now().toString(36)+Math.random().toString(36).slice(2,6)),date:$('f-date').value,sport:$('f-sport').value,
  km:num($('f-km').value),hm:num($('f-hm').value),dur,hr:num($('f-hr').value),note:$('f-note').value.trim(),
  saved:editId?(items.find(x=>x.id===editId)?.saved||new Date().toISOString()):new Date().toISOString()};
 put(it);msg(editId?'Änderung gespeichert.':'Gespeichert.');resetForm();
});
$('f-cancel').onclick=()=>{resetForm();msg('')};
$('listWrap').addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;
 if(b.dataset.d)del(b.dataset.d);
 if(b.dataset.c)copyUpdate(b);
 if(b.dataset.e){const i=items.find(x=>x.id===b.dataset.e);if(!i)return;editId=i.id;
  $('f-date').value=i.date;$('f-sport').value=i.sport;$('f-km').value=i.km??'';$('f-hm').value=i.hm??'';$('f-dur').value=fmtDur(i.dur);$('f-hr').value=i.hr??'';$('f-note').value=i.note||'';
  $('f-cancel').hidden=false;$('formTitle').textContent='Einheit bearbeiten';$('f-save').textContent='Änderung speichern';$('f').scrollIntoView({behavior:'smooth',block:'center'})}
});
$('undo').onclick=()=>{if(lastDel){put(lastDel);lastDel=null}$('toast').style.display='none'};
$('g-auto').onchange=()=>{S.autoG=$('g-auto').checked;saveSettings()};
$('flt').onchange=renderList;$('q').oninput=renderList;
$('copy').onclick=async()=>{const r=rowsOut();if(!r.length)return;const h=Object.keys(r[0]);const csv=[h.join(';'),...r.map(o=>h.map(k=>`"${String(o[k]).replace(/"/g,'""')}"`).join(';'))].join('\n');
 try{await navigator.clipboard.writeText(csv);$('copy').textContent='Kopiert'}catch(e){$('copy').textContent='Kopieren nicht erlaubt'}setTimeout(()=>$('copy').textContent='Als CSV kopieren',2000)};
for(const[id,r]of[['r-16',16],['r-26',26],['r-52',52]])$(id).onclick=()=>{range=r;selW=null;for(const x of['r-16','r-26','r-52'])$(x).setAttribute('aria-pressed',x===id);drawChart()};
{const pick=e=>{const t=e.target.closest('[data-i]');if(!t)return;const i=+t.dataset.i;if(i!==selW){selW=i;drawChart()}};$('chart').addEventListener('pointermove',e=>{if(e.pointerType==='mouse')pick(e)});$('chart').addEventListener('click',pick);
 $('chart').addEventListener('pointerleave',e=>{if(e.pointerType==='mouse'&&selW!=null){selW=null;drawChart()}})}
for(const[id,m]of[['m-hm','hm'],['m-km','km'],['m-h','h']])$(id).onclick=()=>{metric=m;for(const x of['m-hm','m-km','m-h'])$(x).setAttribute('aria-pressed',x===id);drawChart()};
$('s').addEventListener('submit',e=>{e.preventDefault();S={...S,hk:$('s-hk').value,nw:$('s-nw').value,hfmax:num($('s-hfmax').value)||HFMAX_DEFAULT,kraft:num($('s-kraft').value)??KRAFT_DEFAULT};saveSettings()});

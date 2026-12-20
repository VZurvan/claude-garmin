// Trainingschronik: Abgleich mit der Garmin-Erweiterung (nur in Claude Desktop)
const GSRV=['host:Garmin_Connect','host:garmin'];let gSrv=null;
const SKIP=c=>c==='server_not_connected'||c==='not_in_manifest'||c==='unknown_server';
async function gCall(m,tool,args){let last=null;for(const srv of gSrv?[gSrv,...GSRV.filter(x=>x!==gSrv)]:GSRV){try{const r=await m.callTool(srv,tool,args);gSrv=srv;return r}catch(e){last=e;if(!SKIP(e?.code))throw e}}throw last}
let F={};const FDOC=()=>`data/users/${uid}/lists/meta/form`;
function renderForm(){
 const ds_=Object.keys(F).filter(d=>F[d].hill!=null).sort(),last=ds_[ds_.length-1],L=last?F[last]:null;
 const ed=Object.keys(F).filter(d=>F[d].end!=null).sort().pop(),E=ed?F[ed]:null;
 if(!L&&!E){$('gform').innerHTML=`<h3 style="margin-top:8px">Garmin-Form</h3><p class="mute" style="margin:4px 0 8px">Noch keine Werte. Hill Score und Endurance Score kommen beim Garmin-Abgleich in Claude Desktop (Claude Desktop nach dem Update der Garmin-Erweiterung einmal neu starten).</p><button class="b" type="button" id="gfGo">Form-Werte holen</button> <span class="mute" id="gfMsg"></span>`;$('gfGo').onclick=()=>syncForm(false);return}
 const hr=S.hsr||182;
 const ago=(d,k)=>{const x=pd(d);x.setDate(x.getDate()-28);const z=ds_.filter(q=>q<=ds(x)).pop();return z?F[z][k]:null};
 const ch=(a,b,t)=>b==null||a==null?'':`<span style="color:${a>b?'var(--ok)':a<b?'var(--warn)':'var(--mute)'}">${a>b?'▲ +':a<b?'▼ ':'± '}${a-b}</span>${t?' <span class="mute">in 4 Wochen</span>':''}`;
 const TR={INCREASING:'steigend',STEADY:'stabil',DECREASING:'fallend'};
 const c0=today();c0.setDate(c0.getDate()-hr+1);const P=ds_.filter(d=>pd(d)>=c0);
 const pk=P.reduce((b,d)=>b==null||F[d].hill>F[b].hill?d:b,null);
 const sub=[['Gesamt','hill','var(--acc)'],['Kraft','hs','var(--run)'],['Ausdauer','he','var(--ok)']];
 $('gform').innerHTML=`<h3 style="margin-top:8px">Garmin-Form</h3><div class="gf">
  <div><span class="mute">Hill Score</span><b>${L?esc(L.hill):'–'}</b><small>${L?ch(L.hill,ago(last,'hill'),1):''}</small><small>${L&&TR[L.tr]?'Trend laut Garmin: '+TR[L.tr]:''}</small></div>
  <div><span class="mute">Endurance Score</span><b>${E?fmt(E.end):'–'}</b><small>${E&&E.eq?esc(E.eq):''}</small><small>${E?'Stand '+pd(ed).toLocaleDateString('de-DE'):''}</small></div></div>
  ${L?`<div class="hs3">${sub.map(([n,k,c])=>`<div><span class="mute"><i style="background:${c}"></i>${n}</span><b>${esc(L[k]??'–')}</b><small>${ch(L[k],ago(last,k))}</small></div>`).join('')}</div>`:''}
  <div class="row" style="justify-content:space-between"><div class="seg" role="group" aria-label="Zeitraum Hill Score" style="margin:0">${[[91,'3 Mon.'],[182,'6 Mon.'],[365,'1 Jahr']].map(([d,l])=>`<button type="button" data-hsr="${d}" aria-pressed="${d===hr}" style="color:var(--ink)">${l}</button>`).join('')}</div>
  <span class="mute" style="font-size:13px">${pk?`Bestwert im Zeitraum: <b>${F[pk].hill}</b> am ${pd(pk).toLocaleDateString('de-DE')}`:''}</span></div>
  <svg id="gfSpark" role="img" aria-label="Verlauf Hill Score mit Kraft und Ausdauer"></svg>
  <div class="row" style="justify-content:space-between"><span class="mute" style="font-size:13px">Kraft: kurze, steile Anstiege. Ausdauer: lange Anstiege am Stück.${L?' Stand '+pd(last).toLocaleDateString('de-DE'):''}</span><span><button class="b" type="button" id="gfGo">Aktualisieren</button> <span class="mute" id="gfMsg"></span></span></div>`;
 $('gfGo').onclick=()=>syncForm(false);
 $('gform').querySelectorAll('[data-hsr]').forEach(b=>b.onclick=()=>{S={...S,hsr:+b.dataset.hsr};renderForm();saveSettings()});
 const svg=$('gfSpark'),w=svg.clientWidth,h=110;
 if(!w||P.length<2){svg.innerHTML='';return}
 const all=P.flatMap(d=>sub.map(([,k])=>F[d][k]).filter(v=>typeof v==='number'));
 const lo=Math.max(0,Math.min(...all)-4),hi=Math.min(100,Math.max(...all)+4),X=d=>(pd(d)-c0)/(today()-c0)*(w-34)+2,Y=v=>6+(h-14)*(1-(v-lo)/(hi-lo||1));
 let o='';const lb=[];for(const[,k,c]of sub){const Q=P.filter(d=>typeof F[d][k]==='number');if(Q.length<2)continue;const lv=F[Q[Q.length-1]][k];
  o+=`<polyline points="${Q.map(d=>`${X(d).toFixed(1)},${Y(F[d][k]).toFixed(1)}`).join(' ')}" fill="none" stroke="${c}" stroke-width="${k==='hill'?2.5:1.6}" stroke-linejoin="round" ${k==='hill'?'':'opacity=".85"'}/><circle cx="${X(Q[Q.length-1])}" cy="${Y(lv)}" r="${k==='hill'?4:3}" fill="${c}"/>`;lb.push({y:Y(lv),v:lv,c})}
 lb.sort((a,b)=>a.y-b.y);for(let i=1;i<lb.length;i++)lb[i].y=Math.max(lb[i].y,lb[i-1].y+13);
 for(const l of lb)o+=`<text x="${w-2}" y="${Math.min(h-2,l.y+4)}" text-anchor="end" fill="${l.c}" font-size="12" font-weight="600">${l.v}</text>`;
 if(pk)o+=`<circle cx="${X(pk)}" cy="${Y(F[pk].hill)}" r="5" fill="none" stroke="var(--acc)" stroke-width="1.5"/>`;
 svg.innerHTML=o;
}
async function syncForm(auto){
 const msg=t=>{const e=$('gfMsg');if(e)e.textContent=t};
 const m=await window.claude?.use?.('mcp');if(!m){if(!auto)msg('Nur in Claude Desktop möglich.');return}
 if(!auto)msg('Frage Garmin ab …');
 const pay=r=>{let p=r?.payload;if(!p||typeof p!=='object'){for(const b of r?.content||[])if(b.type==='text'){try{p=JSON.parse(b.text);break}catch(e){}}}return p};
 const N={...F};let got=0,err='';
 try{const r=pay(await gCall(m,'get_hill_score',{days:Object.keys(F).length?45:365}));
  for(const d of r?.days||[]){if(!/^\d{4}-\d{2}-\d{2}$/.test(d.date)||typeof d.score!=='number')continue;N[d.date]={...N[d.date],hill:Math.round(d.score),hs:typeof d.strength==='number'?Math.round(d.strength):null,he:typeof d.endurance==='number'?Math.round(d.endurance):null,tr:typeof d.trend==='string'?d.trend.slice(0,20):null};got++}
  if(r?.error&&!got)err='Hill Score: von Garmin nicht verfügbar (Uhr unterstützt ihn evtl. nicht).'}
 catch(e){err=e?.code==='not_in_manifest'?'Diese Seite ist für Hill Score noch nicht freigeschaltet.':'Hill Score nicht abrufbar. Wurde Claude Desktop nach dem Update der Garmin-Erweiterung neu gestartet? (Details: '+(e?.code||e?.message||'Fehler')+')'}
 try{const r=pay(await gCall(m,'get_endurance_score',{}));const d=String(r?.date||ds(today())).slice(0,10);
  if(typeof r?.score==='number'&&/^\d{4}-\d{2}-\d{2}$/.test(d)){N[d]={...N[d],end:Math.round(r.score),eq:String(r.qualifier||'').slice(0,40)};got++}}catch(e){}
 const changed=JSON.stringify(N)!==JSON.stringify(F);F=N;renderForm();
 if(!auto)msg(err||(got?'Aktualisiert.':'Keine neuen Werte.'));
 if(changed){if(store==='db'){try{await db.doc(FDOC()).set({days:F})}catch(e){}}else{try{localStorage.setItem('tc-form',JSON.stringify(F))}catch(e){}}}
}
function gSport(a){const t=(a.type_key||'').toLowerCase(),n=(a.name||'').toLowerCase();
 if(/backcountry|ski_tour|skitour|touring/.test(t)||/skitour|ski tour/.test(n))return'Skitour';
 if(/trail|hiking|mountaineering/.test(t))return'Trail';
 if(a.sport==='skitour')return'Skitour';
 if(a.sport==='run'){return(a.distance_km>0&&(a.elevation_gain_m||0)/a.distance_km>25)?'Trail':'Laufen'}
 if(a.sport==='strength'||a.sport==='hiit')return'Kraft';
 if(a.sport==='bike')return'Rad';
 return null}
let gBusy=false;
async function syncGarmin(since,auto){
 if(gBusy)return;if(!since){$('gMsg').textContent='Bitte ein Startdatum wählen.';return}
 gBusy=true;
 const days=Math.max(1,Math.ceil((today()-pd(since))/864e5)+1);
 $('gGo').disabled=true;$('gMsg').textContent='Frage Garmin ab … das kann eine Minute dauern.';
 try{
  const m=await window.claude?.use?.('mcp');
  if(!m){if(auto){$('gMsg').textContent='Automatischer Abgleich nur in der Claude-Desktop-App möglich.';return}$('gMsg').textContent='Garmin ist hier nicht erreichbar. Öffne die Seite in der Claude-Desktop-App auf dem PC, auf dem die Garmin-Erweiterung installiert ist.';return}
  let res=null,last=null;
  try{res=await gCall(m,'get_activities',{days})}catch(e){last=e}
  if(!res){const c=last?.code;$('gMsg').textContent=SKIP(c)?'Die Garmin-Erweiterung ist auf diesem Gerät nicht verbunden. Prüfe in Claude Desktop unter Einstellungen → Erweiterungen, ob „Garmin Connect“ aktiv ist.':'Garmin-Abfrage fehlgeschlagen: '+(last?.message||c||'unbekannter Fehler')+'. Falls die Anmeldung abgelaufen ist, schreib in einem Chat: „Melde mich bei Garmin neu an“.';return}
  let pl=res.payload;
  if(!pl||!pl.activities){for(const b of res.content||[]){if(b.type==='text'){try{const j=JSON.parse(b.text);if(j.activities){pl=j;break}}catch(e){}}}}
  if(!pl?.activities){$('gMsg').textContent='Antwort von Garmin nicht lesbar.';return}
  const have=new Set(items.map(i=>i.id));const key=i=>`${i.date}|${i.sport}|${Math.round((i.km||0)*10)}`;const hk=new Set(items.map(key));
  let skip=0,other=0;const neu=[];
  for(const a of pl.activities){const sp=gSport(a);if(!sp){other++;continue}
   const date=String(a.date||'').slice(0,10);if(!/^\d{4}-\d{2}-\d{2}$/.test(date)||date<since)continue;
   const it={id:'g'+String(a.activity_id??(date+Math.random())).replace(/[^\w-]/g,''),date,sport:sp,km:typeof a.distance_km==='number'?Math.round(a.distance_km*100)/100:null,
    hm:typeof a.elevation_gain_m==='number'?Math.round(a.elevation_gain_m):null,dur:typeof a.duration_min==='number'?Math.round(a.duration_min*60):null,
    hr:typeof a.hr_avg==='number'?a.hr_avg:null,note:String(a.name||'').slice(0,200),src:'garmin',saved:new Date().toISOString()};
   if(!it.dur||have.has(it.id)||hk.has(key(it))){skip++;continue}neu.push(it)}
  items.push(...neu);render();
  let t=neu.length?`${neu.length} neue Einheit${neu.length>1?'en':''} übernommen.`:'Keine neuen Aktivitäten.';if(other)t+=` ${other} andere (Schwimmen, Yoga …) ausgelassen.`;
  if((pl.count||pl.activities.length)>=200)t+=' Hinweis: Die Erweiterung liefert höchstens die letzten 200 Aktivitäten. Ältere fehlen eventuell, die kannst du per CSV ergänzen.';
  if(auto)t=neu.length?`Automatisch abgeglichen: ${neu.length} neue Einheit${neu.length>1?'en':''} von Garmin übernommen.`:'Automatisch abgeglichen: keine neuen Einheiten.';
  const now=new Date();t+=` (${now.toLocaleTimeString('de-DE',{hour:'2-digit',minute:'2-digit'})} Uhr)`;
  try{localStorage.setItem('tc-gsync',String(Date.now()))}catch(e){}
  $('gMsg').textContent=t;
  if(store==='db'){let f=0;for(const it of neu){try{await db.doc(`data/users/${uid}/${it.id}`).set(it)}catch(e){f++}}if(f)$('gMsg').textContent+=` ${f} konnten nicht gespeichert werden.`}else saveLocal();
 }catch(e){$('gMsg').textContent='Fehler: '+(e?.message||e)}
 finally{$('gGo').disabled=false;gBusy=false}
}
$('gGo').onclick=()=>syncGarmin($('g-since').value,false);
let autoDone=false;
function sinceAuto(){
 if(!items.length)return'2025-01-01';
 const g=items.filter(i=>i.src==='garmin'||/^g\d/.test(i.id)).map(i=>i.date).sort().pop();
 const d=today();d.setDate(d.getDate()-30);let since=ds(d);
 if(g){const x=pd(g);x.setDate(x.getDate()-3);if(x>d)since=ds(x)}
 return since}
async function update(auto){
 const b=$('hUpd');b.disabled=true;b.textContent='Aktualisiere …';$('updMsg').textContent='';
 try{await syncGarmin(sinceAuto(),auto);await syncForm(true)}finally{b.disabled=false;b.textContent='Aktualisieren';$('updMsg').textContent=$('gMsg').textContent}
}
$('hUpd').onclick=()=>update(false);
function autoGarmin(){
 if(autoDone||S.autoG===false)return;autoDone=true;
 try{if(Date.now()-Number(localStorage.getItem('tc-gsync')||0)<30*60e3)return}catch(e){}
 update(true);
}

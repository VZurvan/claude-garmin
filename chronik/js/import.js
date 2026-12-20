// Trainingschronik: GPX- und TCX-Dateien einlesen
/* ---------- GPX / TCX ---------- */
function hav(a,b){const R=6371e3,r=Math.PI/180,dl=(b.lat-a.lat)*r,dn=(b.lon-a.lon)*r;const x=Math.sin(dl/2)**2+Math.cos(a.lat*r)*Math.cos(b.lat*r)*Math.sin(dn/2)**2;return 2*R*Math.asin(Math.sqrt(x))}
function gain(eles){let g=0,ref=null;for(const e of eles){if(e==null)continue;if(ref==null){ref=e;continue}if(e-ref>=3){g+=e-ref;ref=e}else if(ref-e>=3)ref=e}return g}
function parseTrack(txt,name){
 const x=new DOMParser().parseFromString(txt,'application/xml');const T=(el,t)=>el.getElementsByTagNameNS('*',t)[0];
 let pts=[...x.getElementsByTagNameNS('*','trkpt')].map(p=>({lat:+p.getAttribute('lat'),lon:+p.getAttribute('lon'),ele:T(p,'ele')?+T(p,'ele').textContent:null,t:T(p,'time')?Date.parse(T(p,'time').textContent):null,hr:T(p,'hr')?+T(p,'hr').textContent:null}));
 let distTcx=null,sport=null;
 if(!pts.length){const tp=[...x.getElementsByTagNameNS('*','Trackpoint')];
  pts=tp.map(p=>{const hrb=T(p,'HeartRateBpm');const pos=T(p,'Position');return{lat:pos?+T(pos,'LatitudeDegrees').textContent:null,lon:pos?+T(pos,'LongitudeDegrees').textContent:null,ele:T(p,'AltitudeMeters')?+T(p,'AltitudeMeters').textContent:null,t:T(p,'Time')?Date.parse(T(p,'Time').textContent):null,hr:hrb&&T(hrb,'Value')?+T(hrb,'Value').textContent:null,d:T(p,'DistanceMeters')?+T(p,'DistanceMeters').textContent:null}});
  const ds_=pts.map(p=>p.d).filter(v=>v!=null);if(ds_.length)distTcx=Math.max(...ds_);
  sport=x.getElementsByTagNameNS('*','Activity')[0]?.getAttribute('Sport')}
 if(!pts.length)throw new Error('keine Trackpunkte');
 let d=0;if(distTcx!=null)d=distTcx;else for(let i=1;i<pts.length;i++)if(pts[i].lat!=null&&pts[i-1].lat!=null)d+=hav(pts[i-1],pts[i]);
 const ts=pts.map(p=>p.t).filter(Boolean);const hrs=pts.map(p=>p.hr).filter(v=>v>0);
 const km=d/1000,hm=gain(pts.map(p=>p.ele));
 const t0=ts.length?new Date(ts[0]):today();
 const nm=(x.getElementsByTagNameNS('*','name')[0]?.textContent||name).toLowerCase();
 let sp=/rad|bike|ride|cycl/.test(nm)?'Rad':/ski|tour/.test(nm)?'Skitour':(km>0&&hm/km>25)||/trail/.test(nm)?'Trail':'Laufen';
 if(sport&&/other/i.test(sport)&&/ski/.test(nm))sp='Skitour';
 return{date:ds(t0),sport:sp,km:Math.round(km*100)/100,hm:Math.round(hm),dur:ts.length>1?Math.round((ts[ts.length-1]-ts[0])/1000):null,hr:hrs.length?Math.round(hrs.reduce((a,b)=>a+b,0)/hrs.length):null};
}
async function handleFiles(fs){
 const out=[];for(const f of fs){try{const r=parseTrack(await f.text(),f.name);out.push(r)}catch(e){$('fileMsg').textContent=`${f.name}: konnte nicht gelesen werden (${e.message}).`}}
 if(!out.length)return;
 if(out.length===1){const r=out[0];resetForm();$('f-date').value=r.date;$('f-sport').value=r.sport;$('f-km').value=r.km!=null?String(r.km).replace('.',','):'';$('f-hm').value=r.hm??'';$('f-dur').value=r.dur?fmtDur(r.dur):'';$('f-hr').value=r.hr??'';
  $('fileMsg').textContent='Werte übernommen: prüfen, Bewertung ergänzen und speichern.';$('f-note').focus()}
 else{for(const r of out){if(!r.dur)continue;put({...r,id:'s'+Date.now().toString(36)+Math.random().toString(36).slice(2,6),note:'',saved:new Date().toISOString()})}$('fileMsg').textContent=`${out.length} Einheiten importiert.`}
}

$('file').onchange=e=>{handleFiles([...e.target.files]);e.target.value=''};
const dz=$('drop');dz.addEventListener('dragover',e=>{e.preventDefault();dz.classList.add('on')});dz.addEventListener('dragleave',()=>dz.classList.remove('on'));
dz.addEventListener('drop',e=>{e.preventDefault();dz.classList.remove('on');handleFiles([...e.dataTransfer.files])});

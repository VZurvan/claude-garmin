// Trainingschronik: Start, wird als letzte Datei geladen
/* ---------- boot ---------- */
const chartRO=new ResizeObserver(drawChart);chartRO.observe($('chart'));
try{F=JSON.parse(localStorage.getItem('tc-form')||'{}')}catch(e){F={}}
resetForm();loadLocal();render();
$('status').textContent='Gespeichert nur in diesem Browser, bis die Verbindung steht.';
(async()=>{
 try{
  const d=await window.claude?.use?.('db');const u=await window.claude?.use?.('user');
  if(!d||!u){$('status').textContent='Gespeichert nur in diesem Browser.';return}
  const id=await u.id();if(!id){$('status').textContent='Gespeichert nur in diesem Browser.';return}
  db=d;uid=id;
  const tm=setTimeout(()=>$('status').textContent='Verbindung langsam …',10000);
  db.collection(`data/users/${uid}`).onSnapshot(snap=>{clearTimeout(tm);
   if(snap.metadata?.fromCache&&!snap.docs.length)return;
   store='db';items=snap.docs.map(x=>({...x.data(),id:x.id}));render();if(!snap.metadata?.fromCache)setTimeout(autoGarmin,1500);
   $('status').textContent=`${items.length} Einheiten · privat gespeichert, auf allen deinen Geräten`;
  },err=>{clearTimeout(tm);$('status').textContent='Datenbank nicht erreichbar, Speicherung nur in diesem Browser.'});
  db.doc(FDOC()).onSnapshot(s=>{if(s.exists){F={...(s.data().days||{})};renderForm()}},()=>{});
  db.doc(`data/users/${uid}/lists/meta/settings`).onSnapshot(s=>{if(s.exists){S={...S,...s.data()};render()}},()=>{});
 }catch(e){$('status').textContent='Gespeichert nur in diesem Browser.'}
})();

// Trainingschronik: Einheiten und Einstellungen speichern (Claude-Speicher oder localStorage im Browser)
/* ---------- storage ---------- */
const LKEY='trainingschronik-v1';
function loadLocal(){try{const j=JSON.parse(localStorage.getItem(LKEY)||'{}');items=j.items||[];if(j.S)S={...S,...j.S}}catch(e){}}
function saveLocal(){try{localStorage.setItem(LKEY,JSON.stringify({items,S}))}catch(e){}}
async function put(it){
 const i=items.findIndex(x=>x.id===it.id);if(i>=0)items[i]=it;else items.push(it);render();
 if(store==='db'){try{await db.doc(`data/users/${uid}/${it.id}`).set(it)}catch(e){msg('Speichern fehlgeschlagen: '+e.message)}}else saveLocal();
}
async function del(id){
 const it=items.find(x=>x.id===id);if(!it)return;items=items.filter(x=>x.id!==id);render();lastDel=it;toast(`Einheit vom ${pd(it.date).toLocaleDateString('de-DE')} gelöscht`);
 if(store==='db'){try{await db.doc(`data/users/${uid}/${id}`).delete()}catch(e){msg('Löschen fehlgeschlagen')}}else saveLocal();
}
async function saveSettings(){
 render();if(store==='db'){try{await db.doc(`data/users/${uid}/lists/meta/settings`).set(S)}catch(e){}}else saveLocal();
}

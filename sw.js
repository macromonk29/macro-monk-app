const C='mm-v143';
const API='https://macro-monk-api.macromonk.workers.dev';
const NAMES={trade:'Trade Opportunities',note:'Notes',breakdown:'Trade Breakdowns',agentlog:'Agent Log'};
self.addEventListener('install',e=>{e.waitUntil(caches.open(C).then(c=>c.addAll(['./','index.html','manifest.webmanifest','icon-192.png','monk-desk.jpg','accounts-bg.jpg','entry-bg.svg','news-bg.svg'])).then(()=>self.skipWaiting()));});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==C).map(x=>caches.delete(x)))).then(()=>self.clients.claim()));});
self.addEventListener('fetch',e=>{if(e.request.method!=='GET')return;e.respondWith(fetch(e.request).then(r=>{const cp=r.clone();caches.open(C).then(c=>c.put(e.request,cp)).catch(()=>{});return r;}).catch(()=>caches.match(e.request).then(m=>m||caches.match('index.html'))));});
self.addEventListener('push',e=>{e.waitUntil((async()=>{let title='Macro Monk',body='New update in the app';try{if(API){const j=await (await fetch(API+'/latest')).json();if(j&&j.type){title=NAMES[j.type]||title;body=j.text?j.text.slice(0,140):'\uD83D\uDCF7 Photo';}}}catch(err){}return self.registration.showNotification(title,{body,icon:'icon-192.png',badge:'icon-192.png',tag:'mm-post'});})());});
self.addEventListener('notificationclick',e=>{e.notification.close();e.waitUntil(clients.matchAll({type:'window',includeUncontrolled:true}).then(l=>{for(const c of l){if('focus' in c)return c.focus();}return clients.openWindow('./');}));});

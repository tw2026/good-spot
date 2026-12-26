const V='park-12',FILES=['./','manifest.webmanifest','vendor/maplibre-gl.js','vendor/maplibre-gl.css','vendor/manrope.woff2','icons/192.png','icons/180.png',...['blocks.csv','reports.csv','meta.json','hoods.json','streets.json','faces.csv','meters.csv','places.json','garages.json','events.json','venues.json'].map(f=>'data/'+f)];
addEventListener('install',e=>e.waitUntil(caches.open(V).then(c=>c.addAll(FILES)).then(()=>skipWaiting())));
addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!=V).map(x=>caches.delete(x)))).then(()=>clients.claim())));
const big=/vendor|icons|streets\.json|hoods\.json/;
addEventListener('fetch',e=>{const u=new URL(e.request.url);if(e.request.method!='GET'||u.origin!=location.origin)return;
 const save=async r=>{if(r.ok)(await caches.open(V)).put(e.request,r.clone());return r};
 e.respondWith((async()=>{const hit=await caches.match(e.request,{ignoreSearch:true});if(hit&&big.test(u.pathname))return hit;
  const net=fetch(e.request).then(save);if(!hit)return net;
  return Promise.race([net.catch(()=>hit),new Promise(r=>setTimeout(()=>r(hit),4000))])})())});

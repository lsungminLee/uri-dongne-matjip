// 골목가게 서비스워커
// - 화면(HTML)·manifest·가게 자료(data/*.json): 네트워크 먼저(항상 새 것), 인터넷이 끊겼을 때만 저장본 사용
// - 아이콘·포스터 그림: 저장본 먼저(빠르게)
// - 영상: 손대지 않음(브라우저가 알아서 부분 재생)
// 배포할 때마다 버전 숫자를 올릴 필요 없음: 화면과 자료는 매번 서버에서 새로 받음.
const C='golmok-rt';
self.addEventListener('install',()=>self.skipWaiting());
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==C).map(k=>caches.delete(k)))).then(()=>self.clients.claim()))});
function netFirst(req){return fetch(req,{cache:'no-cache'}).then(res=>{if(res&&res.ok){const cp=res.clone();caches.open(C).then(c=>c.put(req,cp))}return res}).catch(()=>caches.match(req,{ignoreSearch:req.mode==='navigate'}).then(r=>r||caches.match('./',{ignoreSearch:true})))}
function cacheFirst(req){return caches.match(req).then(r=>r||fetch(req).then(res=>{if(res&&res.ok){const cp=res.clone();caches.open(C).then(c=>c.put(req,cp))}return res}))}
self.addEventListener('fetch',e=>{const r=e.request;if(r.method!=='GET')return;const u=new URL(r.url);if(u.origin!==location.origin)return;
  if(/\.(mp4|webm)$/.test(u.pathname)||r.headers.has('range'))return;
  if(r.mode==='navigate'||/\.(html|json|webmanifest)$/.test(u.pathname)||u.pathname.endsWith('/'))return e.respondWith(netFirst(r));
  if(/\.(png|jpg|jpeg|svg|ico)$/.test(u.pathname))return e.respondWith(cacheFirst(r));
});

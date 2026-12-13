// 영업시간 계산 자동 시험: node scripts/test_hours.js  (index.html 안의 계산 코드를 그대로 꺼내 시험)
const fs=require('fs'),path=require('path');
const src=fs.readFileSync(path.join(__dirname,'..','index.html'),'utf8');
const a=src.indexOf('const m=s=>'),b=src.indexOf('const reps=()=>');
if(a<0||b<0){console.error('계산 코드를 못 찾았어요');process.exit(1)}
const code=src.slice(a,b).replace(/^\/\*.*\*\/$/mg,'');
let NOW=0;const realNow=Date.now;Date.now=()=>NOW;
const st={tm:null};
const f=new Function('st',code+';return {status,kst,inRange}');const {status,kst}=f(st);
// 한국 시간 y-m-d h:mi → 시각
const at=(ymd,hm)=>{const[y,mo,d]=ymd.split('-').map(Number),[h,mi]=hm.split(':').map(Number);return Date.UTC(y,mo-1,d,h,mi)-9*3600e3};
let fail=0,n=0;
function ok(name,shop,ymd,hm,k,txHas){NOW=at(ymd,hm);n++;const r=status(Object.assign({off:[]},shop));
  if(r.k!==k||(txHas&&!r.tx.includes(txHas))){fail++;console.log('✗',name,'→',r.k,r.tx,'(기대:',k,txHas||'',')')}else console.log('✓',name,'→',r.tx)}
// 2026-12-14 = 월요일, 12-13 = 일요일
if(kst(at('2026-12-14','00:30')).day!==1){console.log('✗ 요일 계산');fail++}
if(kst(at('2026-12-14','00:30')).date!=='2026-12-14'){console.log('✗ 날짜 계산(한국 시간)');fail++}
const pub={h:'17:00-02:00'};
ok('저녁 영업 중',pub,'2026-12-14','20:00','open','영업시간상');
ok('자정 넘어 영업 중',pub,'2026-12-14','01:00','open','2시');
ok('자정 넘어 곧 마감',pub,'2026-12-14','01:45','soon');
ok('새벽 영업 끝 후 → 영업 전',pub,'2026-12-14','03:00','before');
ok('어제(일) 정기휴무면 월 새벽은 영업 아님',{h:'17:00-02:00',off:[0]},'2026-12-14','01:00','before');
ok('오늘(월) 정기휴무여도 일요일 밤 영업이 새벽까지 이어짐',{h:'17:00-02:00',off:[1]},'2026-12-14','01:00','open');
ok('오늘(월) 정기휴무',{h:'17:00-02:00',off:[1]},'2026-12-14','20:00','off','정기 휴무');
ok('임시 휴무일',{h:'11:00-21:00',offd:['2026-12-14']},'2026-12-14','12:00','off','임시 휴무');
ok('어제 임시 휴무면 새벽 영업 아님',{h:'17:00-02:00',offd:['2026-12-13']},'2026-12-14','01:00','before');
ok('브레이크타임',{h:'11:00-21:00',b:'15:00-17:00'},'2026-12-14','15:30','break','브레이크타임');
ok('브레이크 끝나고 영업',{h:'11:00-21:00',b:'15:00-17:00'},'2026-12-14','17:00','open');
ok('영업 전',{h:'11:00-21:00'},'2026-12-14','09:00','before');
ok('영업 종료',{h:'11:00-21:00'},'2026-12-14','21:00','closed','영업 종료');
ok('24시간',{h:'00:00-24:00'},'2026-12-14','03:00','open','24시간');
ok('24시간인데 쉬는 날',{h:'00:00-24:00',off:[1]},'2026-12-14','03:00','off');
ok('영업시간 없음',{h:null},'2026-12-14','12:00','unknown','확인 불가');
// 휴대폰 시간대가 한국이 아니어도 한국 시간으로: UTC 15:30 = 한국 다음날 00:30
NOW=Date.UTC(2026,11,13,15,30);n++;if(kst().min!==30||kst().date!=='2026-12-14'){fail++;console.log('✗ 한국 시간 변환')}else console.log('✓ 한국 시간 변환');
Date.now=realNow;
console.log(fail?`실패 ${fail}/${n}`:`모두 통과 ${n}건`);process.exit(fail?1:0);

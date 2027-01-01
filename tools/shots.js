// Uso: node shots.js lista.json  ->  [{html, png, w, h, transparente}]
const {chromium}=require('playwright'),fs=require('fs');
(async()=>{const jobs=JSON.parse(fs.readFileSync(process.argv[2]));const b=await chromium.launch();const p=await b.newPage();
for(const j of jobs){await p.setViewportSize({width:j.w,height:j.h});await p.goto('file://'+j.html);await p.evaluate(()=>document.fonts.ready);
 const r=await p.evaluate(()=>{const o=[];for(const t of document.querySelectorAll('.fit')){let s=+t.dataset.max;const box=t.closest('.box');const cabe=()=>{const c=box.children;return c[c.length-1].getBoundingClientRect().bottom-c[0].getBoundingClientRect().top<=box.clientHeight+1&&t.scrollWidth<=t.clientWidth+1};t.style.fontSize=s+'px';
  while(!cabe()&&s>34){s-=2;t.style.fontSize=s+'px'}
  o.push({px:s,ok:cabe()})}return o});
 console.log(j.png.split('/').pop(),JSON.stringify(r));
 await p.screenshot({path:j.png,omitBackground:!!j.transparente})}
await b.close()})().catch(e=>{console.error(e);process.exit(1)});

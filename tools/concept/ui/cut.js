const {chromium}=require('playwright');const fs=require('fs');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1000,height:1000}});
for(const id of 'tuftle blibbo wadlo blumsy lillop hummbo glubbin noctulip pearlo solmellow razkorn'.split(' ')){
 let s=fs.readFileSync('/home/user/roblox-slop/docs/konzept-art/'+id+'.svg','utf8');
 await p.setContent('<body style="margin:0;background:transparent"></body>');
 const r=await p.evaluate(s=>{const d=new DOMParser().parseFromString(s,'image/svg+xml');const svg=document.importNode(d.documentElement,true);document.body.append(svg);
  const h=svg.querySelector('#hero');if(!h)return null;const g=h.parentNode;for(const c of [...svg.children])if(c!==g&&c.tagName!=='defs')c.remove();
  const bb=g.getBoundingClientRect?svg.getBBox():0;const pad=12;const m=Math.max(bb.width,bb.height)+pad*2;
  svg.setAttribute('viewBox',`${bb.x-pad} ${bb.y-pad} ${bb.width+2*pad} ${bb.height+2*pad}`);const k=900/m;svg.setAttribute('width',(bb.width+2*pad)*k);svg.setAttribute('height',(bb.height+2*pad)*k);svg.style.display='block';return [bb.width,bb.height]},s);
 console.log(id,r);if(r)await (await p.$('svg')).screenshot({path:'img/'+id+'.png',omitBackground:true});}
await b.close()})()

(()=>{const $=(q,r=document)=>r.querySelector(q),$$=(q,r=document)=>[...r.querySelectorAll(q)],body=document.body;
const el=(t,c,s)=>{const e=document.createElement(t);if(c)e.className=c;if(s!=null)e.textContent=s;return e};
const dlg=$('#info');document.addEventListener('click',e=>{if(e.target.closest('[data-info]'))dlg.showModal();if(e.target.closest('[data-close]')||e.target===dlg)dlg.close()});
/* 首頁 */
if(body.classList.contains('home')){const D=JSON.parse($('#d').textContent),pn=$('#pn');
 const show=k=>{const d=D.c[k];$$('.lot').forEach(a=>a.classList.toggle('on',a.dataset.c===k));pn.replaceChildren();
  const h=el('h2','',d.n);h.append(el('b','',d.k),'家');pn.append(h);const s=el('p','sp');s.append(el('i','ci'),`另有 ${d.s} 家補登記`);pn.append(s);
  if(d.i.length){const u=el('ul','pi'),m=d.i[0][1];d.i.forEach(([n,v])=>{const l=el('li'),b=el('i');b.style.width=v/m*100+'%';l.append(el('span','',n),b,el('b','',v));u.append(l)});pn.append(u)}
  const r=el('ul','pr');d.r.forEach(([t,n,w])=>{const l=el('li');l.append(el('time','',t),el('b','',n),el('span','',w));r.append(l)});pn.append(r);if(innerWidth<900&&innerHeight>innerWidth)while(r.children.length>2)r.lastChild.remove();
  const g=el('a','go');g.href=k+'.html';g.append(el('span','',d.k?`看 ${d.k} 家名單`:'看最近的名單'),el('span','','→'));pn.append(g);while(r.children.length>1&&r.scrollHeight>r.clientHeight+1)r.lastChild.remove()};
 $('.mp').addEventListener('click',e=>{const a=e.target.closest('.lot');if(!a||e.ctrlKey||e.metaKey)return;e.preventDefault();show(a.dataset.c)});let cur=D.best;$('.mp').addEventListener('click',e=>{const a=e.target.closest('.lot');if(a)cur=a.dataset.c});show(cur);let rz;addEventListener('resize',()=>{clearTimeout(rz);rz=setTimeout(()=>show(cur),80)});document.fonts&&document.fonts.ready.then(()=>show(cur));
 const n=$('.num'),N=+n.dataset.n;if(!matchMedia('(prefers-reduced-motion:reduce)').matches){const t0=performance.now(),f=t=>{const p=Math.min(1,(t-t0)/800);n.textContent=Math.round(N*(1-(1-p)**3));p<1&&requestAnimationFrame(f)};requestAnimationFrame(f)}
 return}
/* 內容頁 */
const rows=$$('.rows>li'),S={s:'0',f:'',p:0,q:0,cur:null},cnt=(s,f)=>rows.filter(r=>r.dataset.s===s&&(!f||r.dataset.k.split(' ').includes(f))).length;
if(!cnt('0',''))S.s='1';body.dataset.v='4';
const tab=t=>{body.dataset.v=t;$$('.tabs button').forEach(b=>b.classList.toggle('on',b.dataset.t===t));draw()};
const hit=()=>rows.filter(r=>r.dataset.s===S.s&&(!S.f||r.dataset.k.split(' ').includes(S.f)));
const pager=(box,p,n,go)=>{box.replaceChildren();if(n<2)return;const a=el('button','','‹'),b=el('button','','›');a.type=b.type='button';a.ariaLabel='前一頁';b.ariaLabel='後一頁';a.disabled=!p;b.disabled=p>=n-1;a.onclick=()=>go(p-1);b.onclick=()=>go(p+1);box.append(a,`${p+1} / ${n}`,b)};
const fit=(ul,items,h,cols=1)=>Math.max(1,Math.floor(ul.clientHeight/h))*cols;
function draw(){$$('.ty button').forEach(b=>{b.classList.toggle('on',b.dataset.s===S.s);b.setAttribute('aria-pressed',b.dataset.s===S.s);$('b',b).textContent=cnt(b.dataset.s,S.f)});
 const H=hit(),ol=$('.rows'),pg=$('.bar .pg');rows.forEach(r=>r.hidden=true);if(H.length)H[0].hidden=false;const rh=H.length?H[0].offsetHeight:52;const per=fit(ol,H,rh),n=Math.ceil(H.length/per);S.p=Math.max(0,Math.min(S.p,n-1));H.forEach((r,i)=>r.hidden=Math.floor(i/per)!==S.p);pager(pg,S.p,n,p=>{S.p=p;S.cur=null;draw()});$('.no').hidden=!!H.length;
 if(!H.includes(S.cur)||S.cur.hidden)S.cur=H[S.p*per]||null;rows.forEach(r=>r.classList.toggle('on',r===S.cur));detail();
 const fl=$('.fl'),L=$$('.fl>li');const mx=Math.max(1,...L.slice(1).map(l=>cnt(S.s,$('button',l).dataset.f)));L.forEach(l=>{const b=$('button',l),v=cnt(S.s,b.dataset.f);$('b',b).textContent=v;$('i',b).style.width=b.dataset.f?v/mx*100+'%':'100%';b.classList.toggle('on',b.dataset.f===S.f);b.setAttribute('aria-pressed',b.dataset.f===S.f);l.dataset.v=v});
 const V=L.filter(l=>!$('button',l).dataset.f||+l.dataset.v).sort((a,b)=>$('button',a).dataset.f?($('button',b).dataset.f?b.dataset.v-a.dataset.v:1):-1);V.forEach(l=>fl.append(l));L.forEach(l=>l.hidden=true);const cols=getComputedStyle(fl).columnCount==='2'?2:1;let k=fit(fl,V,38,cols),m=Math.ceil(V.length/k);if(m>1&&cols===1){pager($('.z3 .pg'),0,2,()=>{});k=fit(fl,V,38);m=Math.ceil(V.length/k)}S.q=Math.min(S.q,m-1);V.forEach((l,i)=>l.hidden=Math.floor(i/k)!==S.q);pager($('.z3 .pg'),S.q,m,q=>{S.q=q;draw()})}
function detail(){const d=$('.dt'),r=S.cur;d.replaceChildren();if(!r)return;const n=$('b',r).textContent,w=(r.dataset.c+' '+$('span',r).textContent.split(' ').pop()).trim(),k=el('p','k');k.append(el('i',r.dataset.s==='1'?'ci':'sq'),r.dataset.s==='1'?'補登記（原本就在運作）':'新登記');d.append(k,el('h2','',n));
 const dl=el('dl');[['地區',w],['行業',r.dataset.i],['產品',$('em',r).textContent],['核准',$('time',r).dateTime]].forEach(([a,b])=>{if(b)dl.append(el('dt','',a),el('dd','',b))});d.append(dl);
 const a=el('a','','在地圖上找');a.href='https://www.google.com/maps/search/?api=1&query='+encodeURIComponent(w+' '+n);a.target='_blank';a.rel='noopener';d.append(a);const z=$('.z5');z.classList.remove('nt');if(d.clientHeight&&d.scrollHeight>d.clientHeight+1)z.classList.add('nt')}
const T=$('.tr'),t=JSON.parse(T.dataset.t),mm=JSON.parse(T.dataset.m),mx=Math.max(1,...t.map(x=>x[0]+x[1]));t.forEach((x,i)=>{const c=el('div'),p=el('p'),u=el('u'),s=el('s');u.style.height=x[1]/mx*100+'%';s.style.height=x[0]/mx*100+'%';p.append(u,s);c.append(el('b','',x[0]+x[1]),p,el('span','',+mm[i].slice(5)));c.title=`${mm[i]}：新登記 ${x[0]}、補登記 ${x[1]}`;$('.bs').append(c)});
/* 按鈕款式：010 或 011，整頁同一款 */
const no=Math.random()<.5?'010':'011',P={PV:'M20 12H4M10 6l-6 6 6 6',NX:'M4 12h16M14 6l6 6-6 6',CP:'M8 5H5v16h14V5h-3M8 3h8v4H8z',FS:'M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5',SH:'M9 4v5H4M20 9h-5V4M15 20v-5h5M4 15h5v5'},T2={PV:'上一頁',NX:'下一頁',CP:'複製名單',FS:'放大'};
const ico=k=>{const s=document.createElementNS('http://www.w3.org/2000/svg','svg');s.setAttribute('viewBox','0 0 24 24');s.setAttribute('aria-hidden','true');const p=document.createElementNS('http://www.w3.org/2000/svg','path');p.setAttribute('d',P[k]);s.append(p);return s};
$$('[data-b]').forEach(o=>{const k=o.dataset.b,w=el('span','bt b'+no+(k==='CP'?' main':'')),b=o.tagName==='A'?el('a'):el('button');if(o.tagName==='A'){b.href=o.getAttribute('href');b.rel=k==='PV'?'prev':'next'}else b.type='button';b.dataset.k=k;b.ariaLabel=T2[k];b.append(ico(k),el('span','',T2[k]));const c=el('a','no0',no);c.href='https://button-code.github.io/';c.target='_blank';c.rel='noopener';c.ariaLabel='按鈕款式 '+no;c.onclick=e=>e.stopPropagation();w.append(b,c);o.replaceWith(w)});
let tt;const toast=s=>{const x=$('.toast');x.textContent=s;x.classList.add('on');clearTimeout(tt);tt=setTimeout(()=>x.classList.remove('on'),2600)};
const full=v=>{const b=$('#box'),f=$('[data-k=FS]');b.classList.toggle('full',v);f.replaceChildren(ico(v?'SH':'FS'),el('span','',v?'縮小':'放大'));f.ariaLabel=v?'縮小':'放大';draw()};
document.addEventListener('click',async e=>{const b=e.target.closest('button');if(!b)return;
 if(b.dataset.t)tab(b.dataset.t);else if(b.dataset.s){S.s=b.dataset.s;S.p=0;S.q=0;S.cur=null;draw()}else if('f'in b.dataset){S.f=b.dataset.f;S.p=0;S.cur=null;tab('4')}
 else if(b.closest('.rows')){S.cur=b.closest('li');if($('#box').classList.contains('full')&&innerWidth<900)full(false);tab('5')}
 else if(b.dataset.k==='FS')full(!$('#box').classList.contains('full'));
 else if(b.dataset.k==='CP'){const H=hit(),x=[['核准日期','工廠名稱','縣市','區','行業','產品','類別'],...H.map(r=>[$('time',r).dateTime,$('b',r).textContent,r.dataset.c,$('span',r).textContent.split(' ').pop(),r.dataset.i,$('em',r).textContent,r.dataset.s==='1'?'補登記':'新登記'])].map(l=>l.join('\t')).join('\n');try{await navigator.clipboard.writeText(x);toast(`已複製 ${H.length} 家，貼到 Excel 就是表格`)}catch{const a=el('textarea');a.value=x;body.append(a);a.select();const ok=document.execCommand('copy');a.remove();toast(ok?`已複製 ${H.length} 家，貼到 Excel 就是表格`:'這個瀏覽器不能複製')}}});
document.addEventListener('keydown',e=>{if(dlg.open)return;if(e.key==='Escape')full(false);if(e.target.matches('input,textarea'))return;if(e.key==='ArrowLeft')$('[data-k=PV]').click();if(e.key==='ArrowRight')$('[data-k=NX]').click()});
const hook=()=>{const c=$('.z2 [aria-current]'),h=$('.hook'),z=$('.z2').getBoundingClientRect(),r=c.getBoundingClientRect();h.style.transform=`translateX(${r.left-z.left+r.width/2-h.getBoundingClientRect().width/2}px)`};
let rz;addEventListener('resize',()=>{clearTimeout(rz);rz=setTimeout(()=>{hook();draw()},80)});hook();draw();document.fonts&&document.fonts.ready.then(()=>{hook();draw()})})();

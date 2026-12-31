function norm(s){return (s||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase()}

const diretorio=document.getElementById('buscar-rede');
if(diretorio){
 const grupos=document.querySelectorAll('[data-regiao]');
 const siglas=new Set([...document.querySelectorAll('.diretorio [data-uf]')].map(item=>norm(item.dataset.uf)));
 function filtrarRedes(){
  const termo=norm(diretorio.elements.termo.value.trim()).replace(/\s+/g,' ');
  const regiao=diretorio.elements.regiao.value;
  const sigla=siglas.has(termo);
  let total=0;
  for(const grupo of grupos){
   let visiveis=0;
   for(const item of grupo.querySelectorAll('[data-uf]')){
    const nome=norm(item.querySelector('strong').textContent);
    const corresponde=sigla ? termo===norm(item.dataset.uf) : nome.includes(termo);
    item.hidden=!corresponde||Boolean(regiao&&grupo.dataset.regiao!==regiao);
    if(!item.hidden)visiveis++;
   }
   grupo.hidden=!visiveis;
   total+=visiveis;
  }
  document.getElementById('total-redes').textContent=total
   ? total+(total===1?' rede encontrada':' redes encontradas')
   : 'Nenhuma rede encontrada. Revise o nome ou limpe os filtros.';
 }
 diretorio.addEventListener('input',filtrarRedes);
 diretorio.addEventListener('submit',e=>e.preventDefault());
 diretorio.addEventListener('reset',()=>setTimeout(filtrarRedes,0));
 filtrarRedes();
}

const ufInicial=new URLSearchParams(location.search).get('uf')?.toUpperCase();
if(ufInicial && /^[A-Z]{2}$/.test(ufInicial)){
 for(const secao of document.querySelectorAll('[data-filtravel], #formas')){
  const ficha=secao.querySelector('article[data-uf="'+ufInicial+'"]');
  if(ficha)secao.querySelector('select[name="estado"]').value=ficha.dataset.estado||ufInicial;
 }
 const redeInicial=document.getElementById('rede');
 if(redeInicial && redeInicial.querySelector('option[value="'+ufInicial+'"]'))redeInicial.value=ufInicial;
}

for(const pane of document.querySelectorAll('[data-filtravel]')){
 const form=pane.querySelector('form.filtros-js'), reset=pane.querySelector('[type=reset]'), sort=pane.querySelector('.sort');
 if(!form)continue;
 const items=[...pane.querySelectorAll('.timeline article, .grid article')];
 const filters=[...form.querySelectorAll('select')];
 const texts=items.map(a=>norm(a.textContent));
 function update(){
  const q=norm(form.querySelector('input').value.trim()).split(/\s+/).filter(Boolean);
  const states=new Set(); let n=0;
  items.forEach((a,i)=>{
   a.hidden=filters.some(f=>f.value && a.dataset[f.name]!==f.value)||q.some(word=>!texts[i].includes(word));
   if(!a.hidden){states.add(a.dataset.estado);n++}
  });
  reset.hidden=!q.length&&!filters.some(f=>f.value);
  pane.querySelector('[aria-live]').textContent=n ? n+' '+(sort?(n===1?'edital':'editais'):(n===1?'plano':'planos'))+' em '+states.size+' estado'+(states.size===1?'':'s') : 'Nenhum resultado. Ajuste os filtros.';
 }
 form.addEventListener('input',update);
 form.addEventListener('submit',e=>e.preventDefault());
 form.addEventListener('reset',()=>setTimeout(update,0));
 reset.addEventListener('click',()=>{form.reset();update()});
 let asc=false;
 if(sort) sort.onclick=()=>{
  asc=!asc;
  sort.textContent=asc?'Mais antigos ↑':'Mais recentes ↓';
  const ordered=[...items].sort((a,b)=>{
   const year=Number(a.dataset.ano)-Number(b.dataset.ano);
   if(year)return asc?year:-year;
   const oa=Number(a.dataset.order),ob=Number(b.dataset.order);
   return asc?oa-ob:ob-oa
  });
  pane.querySelector('.timeline').append(...ordered);
 };
 update();
}

const formas=document.querySelector('#formas');
if(formas){
 const filtro=formas.querySelector('form');
 const limparFormas=formas.querySelector('[type=reset]');
 const fichas=[...formas.querySelectorAll('article')];
 function filtrarFormas(){
  const busca=norm(filtro.querySelector('input').value.trim());
  const uf=filtro.elements.estado.value;
  const tipo=filtro.elements.modalidade.value;
  let total=0;
  for(const f of fichas){
   f.hidden=Boolean((uf&&uf!==f.dataset.uf)||(tipo&&tipo!==f.dataset.forma)||
    !busca.split(/\s+/).filter(Boolean).every(t=>norm(f.textContent).includes(t)));
   if(!f.hidden)total++;
  }
  formas.querySelector('[aria-live]').textContent=total?total+(total===1?' UF':' UFs'):'Nenhuma rede encontrada. Ajuste os filtros.';
  limparFormas.hidden=!(busca||uf||tipo);
 }
 filtro.addEventListener('input',filtrarFormas);
 filtro.addEventListener('submit',e=>e.preventDefault());
 filtro.addEventListener('reset',()=>setTimeout(filtrarFormas,0));
 limparFormas.addEventListener('click',()=>{filtro.reset();filtrarFormas()});
 filtrarFormas();
}

const tabela=document.querySelector('.comparar table');
if(tabela){
 for(const b of tabela.querySelectorAll('tbody th button')){
  b.addEventListener('click',()=>{
   const tr=document.getElementById(b.getAttribute('aria-controls'));
   tr.hidden=!tr.hidden;
   b.setAttribute('aria-expanded',String(!tr.hidden));
  });
 }
 for(const b of tabela.querySelectorAll('thead button')){
  b.addEventListener('click',()=>{
   const th=b.parentElement, idx=th.cellIndex;
   const asc=th.hasAttribute('aria-sort')?th.getAttribute('aria-sort')==='descending':idx===0;
   for(const other of tabela.querySelectorAll('thead th')){
    other.removeAttribute('aria-sort');
    other.querySelector('span').textContent='↕';
   }
   th.setAttribute('aria-sort',asc?'ascending':'descending');
   b.querySelector('span').textContent=asc?'↑':'↓';
   const valor=body=>body.rows[0].cells[idx].dataset.valor;
   const rows=[...tabela.tBodies].sort((a,b)=>{
    const x=valor(a),y=valor(b);
    if(!x||!y)return Number(!x)-Number(!y);
    return (asc?1:-1)*(idx===0?x.localeCompare(y,'pt-BR'):Number(x)-Number(y));
   });
   for(const r of rows)tabela.append(r);
  });
 }
}

for(const btn of document.querySelectorAll('.copiar-abnt')){
 btn.addEventListener('click',async()=>{
  const alvo=document.getElementById(btn.dataset.alvo);
  const status=btn.parentElement.querySelector('.status-copia');
  const texto=alvo.textContent.trim();
  let ok=false;
  if(navigator.clipboard && window.isSecureContext){
   try{await navigator.clipboard.writeText(texto);ok=true}catch(e){}
  }
  if(!ok){
   const ta=document.createElement('textarea');
   ta.value=texto;ta.style.position='fixed';ta.style.opacity='0';
   document.body.append(ta);ta.select();
   try{ok=document.execCommand('copy')}catch(e){}
   ta.remove();
  }
  if(status)status.textContent=ok?(btn.dataset.alvo==='numero-processo'?'Número do processo copiado.':'Referência ABNT copiada.'):'Não foi possível copiar automaticamente. Selecione o texto acima.';
 });
}

if('IntersectionObserver' in window){
 const links=[...document.querySelectorAll('.tabs a[href^="#"]')];
 const alvos=links.map(a=>document.getElementById(a.hash.slice(1))).filter(Boolean);
 const obs=new IntersectionObserver(entradas=>{
  const vis=entradas.filter(e=>e.isIntersecting).sort((a,b)=>b.intersectionRatio-a.intersectionRatio)[0];
  if(vis)links.forEach(a=>a.classList.toggle('active',a.hash==='#'+vis.target.id));
 },{rootMargin:'-15% 0px -70% 0px',threshold:0});
 alvos.forEach(s=>obs.observe(s));
}

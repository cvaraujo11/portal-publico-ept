(()=>{
 const secao=document.getElementById('explorar');
 if(!secao)return;
 const el=id=>document.getElementById(id);
 const criar=(tag,texto)=>{const x=document.createElement(tag);x.textContent=texto;return x};
 const meses='Jan Fev Mar Abr Mai Jun Jul Ago Set Out Nov Dez'.split(' ');
 const bimestres=Array.from({length:6},(_,n)=>(n+1)+'º bimestre');
 const botoes=document.querySelectorAll('.modos button');
 const campos=['rede','termo','grupo','recorte'].map(el);
 const [rede,termo,grupo,recorte]=campos;
 const reais=n=>n===null?'—':(n/100).toLocaleString('pt-BR',{style:'currency',currency:'BRL'});
 const qtd=n=>n.toLocaleString('pt-BR');
 const previewLocal=document.documentElement.dataset.local==='1';
 let modo=0,pagina=0,carregado=false,promessa=null,porUF=new Map(),linhas=[[],[]];

 function montar(planos){
  porUF=new Map(planos.map(p=>[p.uf,p]));
  linhas=[[],[]];
  for(const {uf,estado,detalhes:d} of planos){
   if(!d)continue;
   for(const o of d.ofertas){
    const eixo=o.eixo_declarado ? {eixo:o.eixo_declarado,uf,pagina:o.pagina,inferido:false} : d.eixos[o.curso];
    const tipo=o.curso&&o.escola?'Vínculo explícito':o.curso?'Curso sem escola':o.escola?'Escola sem curso':'Diagnóstico';
    const g=eixo?.eixo || (o.curso?'Eixo não identificado':'Sem curso associado');
    const busca=norm([uf,estado,o.municipio,o.escola,o.curso,o.oferta,g].join(' '));
    linhas[0].push({...o,uf,eixo,tipo,g,busca});
   }
   for(const a of d.investimentos){
    const busca=norm([uf,estado,a.acao,a.categoria,a.periodo].join(' '));
    linhas[1].push({...a,uf,g:a.categoria,busca});
   }
  }
 }

 function carregar(){
  if(carregado){
   el('painel-explorar').hidden=false;
   return Promise.resolve();
  }
  if(promessa)return promessa;
  el('inicio-explorar').hidden=true;
  el('erro-explorar').hidden=true;
  el('carga-status').hidden=false;
  promessa=fetch(secao.dataset.urlDados,{headers:{Accept:'application/json'}})
   .then(r=>{if(!r.ok)throw new Error('código '+r.status);return r.json()})
   .then(dados=>{
    if(!Array.isArray(dados.planos)||!dados.planos.length)throw new Error('estrutura inesperada do JSON');
    montar(dados.planos);
    carregado=true;
    el('painel-explorar').hidden=false;
    iniciar(modo);
   })
   .catch(err=>{
    promessa=null;
    const caixa=el('erro-explorar');
    caixa.querySelector('p').textContent='Não foi possível carregar os dados detalhados ('+err.message+'). Verifique a conexão ou abra o JSON diretamente.';
    caixa.hidden=false;
   })
   .finally(()=>{el('carga-status').hidden=true});
  return promessa;
 }

 function opcoes(campo,rotulo,itens){
  campo.replaceChildren(new Option(rotulo,''),...itens.map(x=>new Option(x,x)));
 }
 function iniciar(i){
  modo=i;pagina=0;termo.value='';
  botoes.forEach((b,j)=>b.setAttribute('aria-pressed',String(i===j)));
  el('instrucoes').textContent=modo?
   'Os valores são previstos. Selecione um estado para ver os subtotais por categoria. Os meses indicam execução ou pagamento previsto. Os filtros bimestrais consultam o cronograma do RS.':
   'O traço indica informação ausente nessa linha. Escolas e cursos só aparecem juntos quando o plano declara o vínculo. Cada registro pode representar mais de uma turma.';
  termo.placeholder=modo?'Buscar ação ou categoria':'Buscar município, escola ou curso';
  opcoes(grupo,modo?'Todas as categorias':'Todos os eixos',[...new Set(linhas[i].map(x=>x.g))].sort((a,b)=>a.localeCompare(b,'pt-BR')));
  opcoes(recorte,modo?'Todos os períodos':'Todos os registros',modo?[...meses,...bimestres,'Sem mês específico']:['Vínculo explícito','Curso sem escola','Escola sem curso','Diagnóstico']);
  const head=criar('tr','');
  for(const s of modo?['UF','Ação','Categoria','Valor previsto','Execução em 2027','Fonte']:['UF','Município','Escola ou unidade','Curso','Eixo tecnológico','Oferta','Fonte']){
   const h=criar('th',s);h.scope='col';head.append(h);
  }
  el('linhas').tHead.replaceChildren(head);
  atualizar();
 }
 function atualizar(){
  if(!carregado)return;
  const palavras=norm(termo.value.trim()).split(/\s+/).filter(Boolean);
  const m=meses.indexOf(recorte.value)+1, bi=bimestres.indexOf(recorte.value)+1;
  const dados=linhas[modo].filter(x=>(!rede.value||x.uf===rede.value)&&(!grupo.value||x.g===grupo.value)
   &&(!recorte.value||(!modo?x.tipo===recorte.value:m?x.meses?.includes(m):bi?x.bimestres?.includes(bi):!x.meses))
   &&palavras.every(p=>x.busca.includes(p)));
  const n=dados.length;
  el('quantos').textContent=n?qtd(n)+(n===1?' registro':' registros'):'Nenhum registro para este recorte.';
  const rodape=el('resumo');rodape.replaceChildren();
  if(!modo&&n){
   for(const [k,t] of [['curso','Cursos'],['municipio','Municípios'],['escola','Escolas e unidades'],['eixo','Eixos']]){
    const unicos=new Set(dados.filter(x=>x[k]).map(x=>k==='curso'?norm(x.curso):k==='eixo'?x.g:norm([x.uf,x.municipio,x[k]].join('|'))));
    rodape.append(criar('div',t+' · '+(unicos.size?qtd(unicos.size):'—')));
   }
  }else if(modo&&rede.value&&n){
   const somas=new Map();
   for(const x of dados)if(x.centavos!==null)somas.set(x.g,(somas.get(x.g)||0)+x.centavos);
   for(const [k,v] of somas)rodape.append(criar('div',k+' · '+reais(v)));
   rodape.append(criar('p','Soma anual das ações filtradas com valor legível. Selecionar um período mantém o valor anual de cada ação.'));
  }
  const notas=el('notas');notas.replaceChildren();
  if(rede.value)notas.append(criar('p',porUF.get(rede.value).detalhes.nota));
  else{
   const d=criar('details','');d.append(criar('summary','Cobertura e ressalvas por estado'));
   for(const [uf,p] of porUF)d.append(criar('p',uf+' · '+p.detalhes.nota));
   notas.append(d);
  }
  const body=el('linhas').tBodies[0];body.replaceChildren();
  for(const x of dados.slice(pagina*tamanho,(pagina+1)*tamanho)){
   const row=criar('tr','');
   const valores=modo?[x.uf,x.acao,x.g,reais(x.centavos),x.meses?.map(i=>meses[i-1]).join(' · ')||x.periodo]:
     [x.uf,x.municipio,x.escola,x.curso,x.eixo?.eixo,x.oferta];
   valores.forEach((v,i)=>{
    const c=criar('td',v||'—');
    if(!modo && i===5 && x.vagas_ou_matriculas!=null)c.append(criar("small",qtd(x.vagas_ou_matriculas)+" vagas ou matrículas"));
    if(i===4){
     if(!modo&&x.eixo)c.append(criar('small',(x.eixo.inferido?'Inferência · ':'')+x.eixo.uf+' p. '+x.eixo.pagina));
     if(modo&&x.periodo&&x.meses)c.append(criar('small',x.periodo));
    }
    c.dataset.label=el('linhas').tHead.rows[0].cells[i].textContent;row.append(c);
   });
   const ref=criar('td','p. '+x.pagina);
   if(previewLocal){
    const link=criar('a',ref.textContent+' ↗');link.href='planos/'+porUF.get(x.uf).arquivo+'#page='+x.pagina;link.target='_blank';link.rel='noopener';ref.replaceChildren(link);
   }
   ref.dataset.label='Fonte';row.append(ref);body.append(row);
  }
  el('linhas').hidden=!n;
  el('posicao').textContent=n?'Página '+(pagina+1)+' de '+Math.ceil(n/tamanho):'';
  el('anterior').disabled=!pagina;el('proxima').disabled=(pagina+1)*tamanho>=n;
 }
 const tamanho=20;
 botoes.forEach((b,i)=>b.addEventListener('click',()=>iniciar(i)));
 el('pesquisa').addEventListener('submit',e=>e.preventDefault());
 el('pesquisa').addEventListener('input',()=>{pagina=0;atualizar()});
 el('limpar').addEventListener('click',()=>{rede.value='';iniciar(modo)});
 for(const [id,passo] of [['anterior',-1],['proxima',1]])el(id).addEventListener('click',()=>{
  pagina+=passo;atualizar();el('linhas').parentElement.scrollIntoView({block:'nearest'});
 });
 el('botao-carregar').addEventListener('click',carregar);
 el('tentar-explorar').addEventListener('click',carregar);
 document.querySelectorAll('a[href="#explorar"]').forEach(a=>a.addEventListener('click',carregar));
 window.addEventListener('hashchange',()=>{if(location.hash==='#explorar')carregar()});
 if(location.hash==='#explorar')carregar();
})();

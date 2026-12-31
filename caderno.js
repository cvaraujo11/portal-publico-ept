(() => {
  'use strict';
  const norma = 'resolucao-cne-cp-2-2026';
  const chave = 'ept.caderno.' + norma;
  const vazio = () => ({ versao: 1, norma, artigos: {} });

  function validar(dados) {
    const objeto = x => x !== null && typeof x === 'object' && !Array.isArray(x);
    if (!objeto(dados) || dados.versao !== 1 || dados.norma !== norma ||
        Object.keys(dados).length !== 3 || !objeto(dados.artigos)) {
      throw new Error('Formato ou norma incompatível');
    }
    for (const [id, item] of Object.entries(dados.artigos)) {
      if (!/^[1-9]\d?$/.test(id) || Number(id) > 75 || !objeto(item) ||
          Object.keys(item).length !== 2 || typeof item.favorito !== 'boolean' ||
          typeof item.nota !== 'string' || item.nota.length > 1000) {
        throw new Error('Artigo ou nota inválida');
      }
    }
    return dados;
  }

  function mesclar(local, entrada) {
    validar(entrada);
    const conflitos = [];
    for (const [id, novo] of Object.entries(entrada.artigos)) {
      const atual = local.artigos[id];
      if (atual?.nota && novo.nota && atual.nota !== novo.nota) conflitos.push(id);
      const favorito = atual?.favorito || novo.favorito;
      const nota = atual?.nota || novo.nota;
      if (favorito || nota) local.artigos[id] = { favorito, nota };
    }
    return conflitos;
  }

  if (typeof module !== 'undefined' && module.exports) module.exports = { vazio, validar, mesclar };
  if (typeof document === 'undefined') return;

  const porId = id => document.getElementById(id);
  const painel = porId('caderno');
  const lista = porId('marcadores');
  const aviso = porId('aviso-caderno');
  const status = porId('status-caderno');
  const arquivo = porId('arquivo-caderno');
  const artigos = [...document.querySelectorAll('.artigo-norma')];
  let dados = vazio();
  let ultimaGravacao = null;
  let bloqueado = false;

  function alertar(motivo) {
    aviso.hidden = false;
    aviso.textContent = motivo + ' Alterações só nesta aba. Exporte o caderno antes de sair.';
  }

  try {
    ultimaGravacao = localStorage.getItem(chave);
    if (ultimaGravacao !== null) dados = validar(JSON.parse(ultimaGravacao));
  } catch {
    bloqueado = true;
    alertar('Não foi possível ler o caderno local.');
  }

  function gravar(limpar = false) {
    if (bloqueado && !limpar) return;
    try {
      if (localStorage.getItem(chave) !== ultimaGravacao) {
        alertar('O caderno mudou em outra aba.');
        return;
      }
      const texto = limpar ? null : JSON.stringify(dados);
      if (limpar) localStorage.removeItem(chave);
      else localStorage.setItem(chave, texto);
      ultimaGravacao = texto;
      bloqueado = false;
      aviso.hidden = true;
    } catch {
      alertar('Armazenamento cheio ou indisponível.');
    }
  }

  function atualizarLista() {
    lista.replaceChildren();
    const entradas = Object.entries(dados.artigos);
    porId('total-marcadores').textContent = entradas.length;
    if (!entradas.length) lista.textContent = 'Marque um favorito ou escreva uma nota para começar.';
    for (const [id, item] of entradas) {
      const li = document.createElement('li');
      const link = document.createElement('a');
      link.href = '#art-' + id;
      link.textContent = (item.favorito ? '★ ' : '') + 'Art. ' + id + (item.nota ? ' · Com nota' : '');
      link.onclick = () => {
        const art = porId('art-' + id);
        if (art.hidden) {
          const form = porId('controles-leitor');
          form.reset();
          form.dispatchEvent(new Event('change'));
        }
        if (item.nota) abrirNota(art, true);
      };
      li.append(link);
      lista.append(li);
    }
  }

  function abrirNota(art, aberta) {
    art.querySelector('.nota-pessoal').hidden = !aberta;
    art.querySelector('.anotar').setAttribute('aria-expanded', aberta);
  }

  function exibir(art) {
    const item = dados.artigos[art.dataset.artigo];
    const estrela = art.querySelector('.favorito');
    estrela.setAttribute('aria-pressed', !!item?.favorito);
    estrela.textContent = item?.favorito ? '★ Favorito' : '☆ Favorito';
    art.querySelector('.anotar').textContent = item?.nota ? 'Minha nota' : 'Anotar';
    const campo = art.querySelector('textarea');
    if (campo.value !== (item?.nota || '')) campo.value = item?.nota || '';
  }

  for (const art of artigos) {
    const id = art.dataset.artigo;
    const campo = art.querySelector('textarea');
    function alterar(favorito) {
      const nota = campo.value;
      const mudaLista = !!dados.artigos[id]?.nota !== !!nota || !!dados.artigos[id]?.favorito !== favorito;
      if (favorito || nota) dados.artigos[id] = { favorito, nota };
      else delete dados.artigos[id];
      status.textContent = '';
      gravar();
      exibir(art);
      if (mudaLista) atualizarLista();
    }
    art.querySelector('.favorito').onclick = () => alterar(!dados.artigos[id]?.favorito);
    art.querySelector('.anotar').onclick = () => {
      abrirNota(art, art.querySelector('.nota-pessoal').hidden);
      if (!art.querySelector('.nota-pessoal').hidden) campo.focus();
    };
    art.querySelector('.nota-pessoal a').onclick = () => { painel.open = true; };
    campo.oninput = () => alterar(!!dados.artigos[id]?.favorito);
    exibir(art);
  }
  atualizarLista();

  porId('exportar-caderno').onclick = () => {
    const link = document.createElement('a');
    link.href = URL.createObjectURL(new Blob([JSON.stringify(dados, null, 2)], { type: 'application/json' }));
    link.download = 'caderno-' + norma + '.json';
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  };

  porId('importar-caderno').onclick = () => arquivo.click();
  arquivo.onchange = async () => {
    const selecionado = arquivo.files[0];
    if (!selecionado) return;
    arquivo.value = '';
    try {
      if (selecionado.size > 1024 * 1024) throw new Error('Arquivo muito grande');
      const conflitos = mesclar(dados, JSON.parse(await selecionado.text()));
      gravar();
      artigos.forEach(exibir);
      atualizarLista();
      status.textContent = conflitos.length
        ? 'Importado. Notas locais mantidas nos artigos ' + conflitos.join(', ') + '.'
        : 'Caderno importado.';
    } catch {
      status.textContent = 'Arquivo inválido. Escolha um JSON deste caderno (versão 1, até 1 MB).';
    }
  };

  porId('limpar-caderno').onclick = () => {
    if (!confirm('Apagar todos os favoritos e notas desta resolução neste navegador?')) return;
    dados = vazio();
    gravar(true);
    artigos.forEach(exibir);
    atualizarLista();
    status.textContent = aviso.hidden ? 'Caderno apagado.' : 'Não foi possível apagar os dados do navegador.';
  };
})();

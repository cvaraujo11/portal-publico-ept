(() => {
  const percursos = [...document.querySelectorAll('.percurso')];
  const escolas = document.querySelectorAll('[data-escola]');
  const modo = document.getElementById('modo-lista');
  const expandir = document.getElementById('expandir-atos');
  let atual = percursos[0];

  function atualizarBotao() {
    expandir.textContent = atual.querySelector('details:not([open])')
      ? 'Abrir todas as etapas' : 'Recolher etapas';
  }

  function selecionar(id) {
    atual = document.getElementById(id);
    for (const percurso of percursos) percurso.hidden = percurso !== atual;
    for (const link of escolas) {
      if (link.dataset.escola === id) link.setAttribute('aria-current', 'true');
      else link.removeAttribute('aria-current');
    }
    atualizarBotao();
  }

  function seguirAncora() {
    const alvo = document.getElementById(location.hash.slice(1));
    const percurso = alvo?.closest('.percurso');
    if (!percurso) return;
    selecionar(percurso.id);
    const etapa = alvo.closest('li');
    if (etapa) etapa.querySelector('details').open = true;
    alvo.scrollIntoView({block: 'start'});
    (etapa || percurso).querySelector(etapa ? 'summary' : 'h2').focus({preventScroll: true});
  }

  for (const link of document.querySelectorAll('[data-escola], [data-voltar]')) {
    link.addEventListener('click', e => {
      if (e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
      selecionar(link.dataset.escola || link.dataset.voltar);
      if (link.hash === location.hash) seguirAncora();
    });
  }
  modo.addEventListener('click', () => {
    const lista = document.querySelector('.estudo').classList.toggle('compacta');
    modo.setAttribute('aria-pressed', String(lista));
  });
  expandir.addEventListener('click', () => {
    const abrir = Boolean(atual.querySelector('details:not([open])'));
    for (const etapa of atual.querySelectorAll('details')) etapa.open = abrir;
    atualizarBotao();
  });
  document.addEventListener('toggle', evento => {
    if (evento.target.closest('.percurso')) atualizarBotao();
  }, true);
  window.addEventListener('hashchange', seguirAncora);
  selecionar(atual.id);
  seguirAncora();
})();

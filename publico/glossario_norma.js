(function () {
  if (typeof document === 'undefined') return;
  const lista = document.getElementById('lista-verbetes');
  if (!lista) return;

  const L = window.LeitorNorma || {
    normalizarTexto: (s) => (s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase(),
    tokenizarConsulta: (q) =>
      (q || '')
        .normalize('NFD')
        .replace(/[\u0300-\u036f]/g, '')
        .toLowerCase()
        .trim()
        .split(/\s+/)
        .filter(Boolean),
    localizarIntervalos: () => ({ intervalos: [], ocorrencias: 0 }),
  };

  const form = document.getElementById('controles-glossario');
  const campoBusca = document.getElementById('busca-glossario');
  const selOrigem = document.getElementById('filtro-origem-glossario');
  const btnLimpar = document.getElementById('limpar-glossario');
  const statusEl = document.getElementById('status-glossario');
  const botoesLetra = [...document.querySelectorAll('.botao-letra')];
  let letraAtiva = '';

  const cards = [...lista.querySelectorAll('.card-verbete')].map((el) => {
    const tituloEl = el.querySelector('.ancora-verbete');
    const defEl = el.querySelector('.texto-definicao-literal');
    return {
      el,
      id: el.id,
      origem: el.dataset.origem || '',
      letra: el.dataset.letra || '',
      tituloEl,
      tituloOrig: tituloEl ? tituloEl.textContent : '',
      defEl,
      defOrig: defEl ? defEl.textContent : '',
      textoNorm: L.normalizarTexto(
        (el.querySelector('.selo-origem') ? el.querySelector('.selo-origem').textContent : '') +
          ' ' +
          (tituloEl ? tituloEl.textContent : '') +
          ' ' +
          (defEl ? defEl.textContent : '')
      ),
    };
  });

  function destacarTextoSimples(nodo, original, termos) {
    if (!nodo) return;
    if (!termos.length) {
      if (nodo.querySelector && nodo.querySelector('mark')) nodo.textContent = original;
      return;
    }
    const { intervalos, ocorrencias } = L.localizarIntervalos(original, termos);
    if (!ocorrencias) {
      if (nodo.querySelector && nodo.querySelector('mark')) nodo.textContent = original;
      return;
    }
    const frag = document.createDocumentFragment();
    let cursor = 0;
    for (const [ini, fim] of intervalos) {
      if (ini > cursor) frag.appendChild(document.createTextNode(original.slice(cursor, ini)));
      const m = document.createElement('mark');
      m.className = 'destaque-busca';
      m.textContent = original.slice(ini, fim);
      frag.appendChild(m);
      cursor = fim;
    }
    if (cursor < original.length) frag.appendChild(document.createTextNode(original.slice(cursor)));
    nodo.textContent = '';
    nodo.appendChild(frag);
  }

  function atualizar() {
    const termos = L.tokenizarConsulta(campoBusca ? campoBusca.value : '');
    const origem = selOrigem ? selOrigem.value : '';
    let visiveis = 0;
    let vis2 = 0;
    let vis48 = 0;

    for (const c of cards) {
      const passaOrigem = !origem || c.origem === origem;
      const passaLetra = !letraAtiva || c.letra === letraAtiva;
      const passaBusca = !termos.length || termos.every((t) => c.textoNorm.includes(t));
      const ok = passaOrigem && passaLetra && passaBusca;
      c.el.hidden = !ok;
      if (ok) {
        visiveis++;
        if (c.origem === '2') vis2++;
        if (c.origem === '48') vis48++;
        destacarTextoSimples(c.tituloEl, c.tituloOrig, termos);
        destacarTextoSimples(c.defEl, c.defOrig, termos);
      } else {
        destacarTextoSimples(c.tituloEl, c.tituloOrig, []);
        destacarTextoSimples(c.defEl, c.defOrig, []);
      }
    }

    const temFiltro = Boolean(termos.length || origem || letraAtiva);
    if (btnLimpar) btnLimpar.hidden = !temFiltro;
    if (statusEl) {
      if (!temFiltro) {
        statusEl.textContent =
          'Exibindo ' + visiveis + ' verbetes (' + vis2 + ' do art. 2º e ' + vis48 + ' do art. 48).';
      } else if (visiveis === 0) {
        statusEl.textContent = 'Nenhum verbete encontrado. Limpe ou ajuste os filtros.';
      } else {
        statusEl.textContent =
          visiveis +
          (visiveis === 1 ? ' verbete encontrado' : ' verbetes encontrados') +
          ' (' +
          vis2 +
          ' do art. 2º · ' +
          vis48 +
          ' do art. 48).';
      }
    }
  }

  for (const btn of botoesLetra) {
    btn.addEventListener('click', () => {
      letraAtiva = btn.dataset.letra || '';
      for (const b of botoesLetra) {
        b.setAttribute('aria-pressed', String(b === btn));
      }
      atualizar();
    });
  }

  if (form) {
    form.addEventListener('input', atualizar);
    form.addEventListener('change', atualizar);
    form.addEventListener('submit', (e) => e.preventDefault());
    form.addEventListener('reset', () => {
      letraAtiva = '';
      for (const b of botoesLetra) {
        b.setAttribute('aria-pressed', String((b.dataset.letra || '') === ''));
      }
      setTimeout(atualizar, 0);
    });
  }

  function focarVerbeteHash() {
    const hash = decodeURIComponent(window.location.hash || '').replace(/^#/, '');
    for (const c of cards) c.el.classList.remove('verbete-focado');
    if (!hash) return;
    const alvo = document.getElementById(hash);
    if (!alvo || !alvo.classList.contains('card-verbete')) return;
    if (alvo.hidden && form) {
      form.reset();
      letraAtiva = '';
      for (const b of botoesLetra) {
        b.setAttribute('aria-pressed', String((b.dataset.letra || '') === ''));
      }
      atualizar();
      alvo.scrollIntoView({ block: 'start' });
    }
    alvo.classList.add('verbete-focado');
  }

  window.addEventListener('hashchange', focarVerbeteHash);
  atualizar();
  focarVerbeteHash();
})();

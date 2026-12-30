(function (raiz) {
  function normalizarTexto(s) {
    return (s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  }

  function mapearNormalizado(texto) {
    let limpo = '';
    const mapa = [];
    for (let i = 0; i < texto.length; i++) {
      const base = texto[i].normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
      for (let k = 0; k < base.length; k++) {
        limpo += base[k];
        mapa.push(i);
      }
    }
    return { limpo, mapa };
  }

  function tokenizarConsulta(consulta) {
    const vistos = new Set();
    const saida = [];
    for (const bruto of normalizarTexto(consulta).trim().split(/\s+/)) {
      if (bruto && !vistos.has(bruto)) {
        vistos.add(bruto);
        saida.push(bruto);
      }
    }
    return saida;
  }

  function localizarIntervalos(texto, termos) {
    if (!texto || !termos || !termos.length) return { intervalos: [], ocorrencias: 0 };
    const { limpo, mapa } = mapearNormalizado(texto);
    if (!limpo) return { intervalos: [], ocorrencias: 0 };

    const brutos = [];
    let ocorrencias = 0;
    const ordenados = [...termos].sort((a, b) => b.length - a.length);
    for (const termo of ordenados) {
      if (!termo) continue;
      let pos = 0;
      while (pos <= limpo.length - termo.length) {
        const achado = limpo.indexOf(termo, pos);
        if (achado === -1) break;
        const iniOrig = mapa[achado];
        const fimOrig = mapa[achado + termo.length - 1] + 1;
        brutos.push([iniOrig, fimOrig]);
        ocorrencias++;
        pos = achado + termo.length;
      }
    }
    if (!brutos.length) return { intervalos: [], ocorrencias: 0 };
    brutos.sort((a, b) => a[0] - b[0] || b[1] - a[1]);
    const fundidos = [brutos[0].slice()];
    for (let i = 1; i < brutos.length; i++) {
      const atual = brutos[i];
      const ultimo = fundidos[fundidos.length - 1];
      if (atual[0] < ultimo[1]) {
        if (atual[1] > ultimo[1]) ultimo[1] = atual[1];
      } else {
        fundidos.push(atual.slice());
      }
    }
    return { intervalos: fundidos, ocorrencias };
  }

  function avaliarArtigo(dadosArtigo, filtros) {
    const capFiltro = (filtros && filtros.capitulo) || '';
    const temaFiltro = (filtros && filtros.tema) || '';
    const termos = tokenizarConsulta((filtros && filtros.consulta) || '');
    if (capFiltro && dadosArtigo.capitulo !== capFiltro) return false;
    if (temaFiltro && !(dadosArtigo.temas || []).includes(temaFiltro)) return false;
    if (!termos.length) return true;
    const texto = dadosArtigo.textoNormalizado || normalizarTexto(dadosArtigo.texto || '');
    return termos.every((t) => texto.includes(t));
  }

  const api = {
    normalizarTexto,
    mapearNormalizado,
    tokenizarConsulta,
    localizarIntervalos,
    avaliarArtigo,
  };

  if (typeof module !== 'undefined' && module.exports) {
    module.exports = api;
  }
  raiz.LeitorNorma = api;

  if (typeof document === 'undefined') return;
  const lista = document.getElementById('lista-artigos-norma');
  if (!lista) return;

  const form = document.getElementById('controles-leitor');
  const campoBusca = document.getElementById('busca-norma');
  const selTema = document.getElementById('filtro-tema-norma');
  const selCap = document.getElementById('filtro-capitulo-norma');
  const btnLimpar = document.getElementById('limpar-leitor');
  const statusEl = document.getElementById('status-leitor');
  const chkDidatico = document.getElementById('mostrar-didatico');
  const gaveta = document.getElementById('gaveta-capitulos');
  const paginaLeitor = document.querySelector('.pagina-leitor-norma');

  if (gaveta && window.matchMedia && window.matchMedia('(max-width: 900px)').matches) {
    gaveta.open = false;
  }

  const secoesCap = [...lista.querySelectorAll('.secao-capitulo-leitor')];
  const artigos = [...lista.querySelectorAll('.artigo-norma')].map((el) => {
    const alvosTexto = [...el.querySelectorAll('.disp-bloco, .campo-didatico dd')].map((nodo) => ({
      nodo,
      original: nodo.textContent,
      htmlOriginal: nodo.innerHTML,
      ehDidatico: Boolean(nodo.closest('.camada-didatica')),
      alterado: false,
    }));
    const cabecalho = el.querySelector('.identificacao-artigo');
    const textoOficial = alvosTexto
      .filter((a) => !a.ehDidatico)
      .map((a) => a.original)
      .join(' ');
    const textoDidatico = alvosTexto
      .filter((a) => a.ehDidatico)
      .map((a) => a.original)
      .join(' ');
    const prefixoCab = cabecalho ? cabecalho.textContent : '';
    return {
      el,
      id: el.id,
      capitulo: el.dataset.capitulo || '',
      temas: (el.dataset.temas || '').split('|').filter(Boolean),
      contagemEl: el.querySelector('.contagem-ocorrencias'),
      alvosTexto,
      normCompleto: normalizarTexto(prefixoCab + ' ' + textoOficial + ' ' + textoDidatico),
      normSoOficial: normalizarTexto(prefixoCab + ' ' + textoOficial),
    };
  });

  function restaurarTextoArtigo(item) {
    for (const alvo of item.alvosTexto) {
      if (alvo.alterado) {
        alvo.nodo.innerHTML = alvo.htmlOriginal;
        alvo.alterado = false;
      }
    }
    if (item.contagemEl) {
      item.contagemEl.hidden = true;
      item.contagemEl.textContent = '';
    }
  }

  function destacarArvore(raizNodo, termos) {
    const walker = document.createTreeWalker(raizNodo, NodeFilter.SHOW_TEXT);
    const nodosTexto = [];
    let atualNodo;
    while ((atualNodo = walker.nextNode())) {
      if (atualNodo.nodeValue) nodosTexto.push(atualNodo);
    }
    let total = 0;
    for (const tn of nodosTexto) {
      const texto = tn.nodeValue;
      const { intervalos, ocorrencias } = localizarIntervalos(texto, termos);
      if (!ocorrencias) continue;
      total += ocorrencias;
      const frag = document.createDocumentFragment();
      let cursor = 0;
      for (const [ini, fim] of intervalos) {
        if (ini > cursor) {
          frag.appendChild(document.createTextNode(texto.slice(cursor, ini)));
        }
        const mark = document.createElement('mark');
        mark.className = 'destaque-busca';
        mark.textContent = texto.slice(ini, fim);
        frag.appendChild(mark);
        cursor = fim;
      }
      if (cursor < texto.length) {
        frag.appendChild(document.createTextNode(texto.slice(cursor)));
      }
      tn.replaceWith(frag);
    }
    return total;
  }

  function atualizar() {
    const consulta = campoBusca ? campoBusca.value.trim() : '';
    const tema = selTema ? selTema.value : '';
    const capitulo = selCap ? selCap.value : '';
    const incluirDidatico = !chkDidatico || chkDidatico.checked;
    const termos = tokenizarConsulta(consulta);

    if (paginaLeitor) {
      paginaLeitor.classList.toggle('ocultar-didatico', !incluirDidatico);
    }

    let visiveis = 0;
    let totalOcorrencias = 0;
    const capsComArtigo = new Set();

    for (const item of artigos) {
      restaurarTextoArtigo(item);
      const passa = avaliarArtigo(
        {
          capitulo: item.capitulo,
          temas: item.temas,
          textoNormalizado: incluirDidatico ? item.normCompleto : item.normSoOficial,
        },
        { consulta, tema, capitulo }
      );
      item.el.hidden = !passa;
      if (!passa) continue;

      visiveis++;
      capsComArtigo.add(item.capitulo);

      if (termos.length) {
        let ocorrenciasArtigo = 0;
        for (const alvo of item.alvosTexto) {
          if (!incluirDidatico && alvo.ehDidatico) continue;
          const ocorrencias = destacarArvore(alvo.nodo, termos);
          if (ocorrencias > 0) {
            alvo.alterado = true;
            ocorrenciasArtigo += ocorrencias;
          }
        }
        totalOcorrencias += ocorrenciasArtigo;
        if (item.contagemEl && ocorrenciasArtigo > 0) {
          item.contagemEl.textContent =
            ocorrenciasArtigo + (ocorrenciasArtigo === 1 ? ' ocorrência' : ' ocorrências');
          item.contagemEl.hidden = false;
        }
      }
    }

    for (const sec of secoesCap) {
      sec.hidden = !capsComArtigo.has(sec.dataset.secaoCap || '');
    }

    const temFiltro = Boolean(termos.length || tema || capitulo);
    if (btnLimpar) btnLimpar.hidden = !temFiltro;

    if (statusEl) {
      if (!temFiltro) {
        statusEl.textContent = 'Exibindo todos os 75 artigos em 14 capítulos.';
      } else if (visiveis === 0) {
        statusEl.textContent = 'Nenhum artigo encontrado. Limpe ou ajuste os filtros.';
      } else if (termos.length) {
        statusEl.textContent =
          visiveis +
          (visiveis === 1 ? ' artigo encontrado (' : ' artigos encontrados (') +
          totalOcorrencias +
          (totalOcorrencias === 1 ? ' ocorrência destacada).' : ' ocorrências destacadas).');
      } else {
        statusEl.textContent =
          visiveis +
          (visiveis === 1 ? ' artigo filtrado em ' : ' artigos filtrados em ') +
          capsComArtigo.size +
          (capsComArtigo.size === 1 ? ' capítulo.' : ' capítulos.');
      }
    }
  }

  function focarHash(rolarSeOculto) {
    const hash = decodeURIComponent(window.location.hash || '').replace(/^#/, '');
    for (const a of document.querySelectorAll('.artigo-norma.artigo-focado')) {
      a.classList.remove('artigo-focado');
    }
    for (const l of document.querySelectorAll('[data-nav-art].ativo')) {
      l.classList.remove('ativo');
    }
    if (!hash) return;
    const alvo = document.getElementById(hash);
    if (!alvo) return;
    const artigoEl = alvo.classList.contains('artigo-norma') ? alvo : alvo.closest('.artigo-norma');
    if (!artigoEl) return;

    if (artigoEl.hidden && form) {
      form.reset();
      atualizar();
      if (rolarSeOculto) alvo.scrollIntoView({ block: 'start' });
    }
    artigoEl.classList.add('artigo-focado');

    const linkNav = document.querySelector('[data-nav-art="' + artigoEl.id + '"]');
    if (linkNav) {
      linkNav.classList.add('ativo');
      const grupoCap = linkNav.closest('details.grupo-capitulo');
      if (grupoCap) grupoCap.open = true;
    }
  }

  if (form) {
    form.addEventListener('input', atualizar);
    form.addEventListener('change', atualizar);
    form.addEventListener('submit', (e) => e.preventDefault());
    form.addEventListener('reset', () => setTimeout(atualizar, 0));
  }
  if (chkDidatico) {
    chkDidatico.addEventListener('change', atualizar);
  }

  if (gaveta) {
    gaveta.addEventListener('click', (e) => {
      const link = e.target.closest('a[data-nav-art]');
      if (!link) return;
      if (window.matchMedia && window.matchMedia('(max-width: 900px)').matches) {
        gaveta.open = false;
      }
    });
  }

  lista.addEventListener('click', async (e) => {
    const btn = e.target.closest('.copiar-link-artigo');
    if (!btn) return;
    const ancora = btn.dataset.ancora;
    const baseUrl =
      window.location.origin && window.location.origin !== 'null' && window.location.protocol.startsWith('http')
        ? window.location.origin + window.location.pathname
        : 'https://portalept.terrasolta.eco.br/normas/resolucao-cne-cp-2-2026/';
    const urlCompleta = baseUrl + '#' + ancora;
    if (window.history && window.history.replaceState) {
      window.history.replaceState(null, '', '#' + ancora);
    }
    focarHash(false);

    let copiou = false;
    if (navigator.clipboard && window.isSecureContext) {
      try {
        await navigator.clipboard.writeText(urlCompleta);
        copiou = true;
      } catch (err) {}
    }
    if (!copiou) {
      const ta = document.createElement('textarea');
      ta.value = urlCompleta;
      ta.style.position = 'fixed';
      ta.style.opacity = '0';
      document.body.appendChild(ta);
      ta.select();
      try {
        copiou = document.execCommand('copy');
      } catch (err) {}
      ta.remove();
    }
    const statusBtn = btn.parentElement.querySelector('.status-link-artigo');
    if (statusBtn) {
      statusBtn.textContent = copiou ? 'Link copiado!' : urlCompleta;
      setTimeout(() => {
        if (statusBtn.textContent === 'Link copiado!') statusBtn.textContent = '';
      }, 2800);
    }
  });

  window.addEventListener('hashchange', () => focarHash(true));
  atualizar();
  focarHash(true);
})(typeof globalThis !== 'undefined' ? globalThis : window);

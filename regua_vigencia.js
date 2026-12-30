(function (raiz) {
  const MS_POR_DIA = 86400000;

  function parseIsoLocalMeioDia(iso) {
    const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso || '');
    if (!m) return null;
    return Date.UTC(Number(m[1]), Number(m[2]) - 1, Number(m[3]), 12, 0, 0);
  }

  function hojeIsoLocal() {
    const agora = new Date();
    const a = agora.getFullYear();
    const m = String(agora.getMonth() + 1).padStart(2, '0');
    const d = String(agora.getDate()).padStart(2, '0');
    return a + '-' + m + '-' + d;
  }

  function calcularEstadoMarco(opcoes) {
    const tipo = (opcoes && opcoes.tipo) || 'prazo';
    const inicioTs = parseIsoLocalMeioDia(opcoes && opcoes.inicioIso);
    const alvoTs = parseIsoLocalMeioDia(opcoes && opcoes.alvoIso);
    const hojeTs = parseIsoLocalMeioDia((opcoes && opcoes.hojeIso) || hojeIsoLocal());
    if (!hojeTs) return null;

    if (tipo === 'vigencia' && alvoTs) {
      const diff = Math.round((hojeTs - alvoTs) / MS_POR_DIA);
      if (diff > 0) {
        return {
          estado: 'em-vigor',
          selo: 'Em vigor',
          texto: 'Em vigor há ' + diff + (diff === 1 ? ' dia' : ' dias'),
          percentualDecorrido: 100,
        };
      }
      if (diff === 0) {
        return {
          estado: 'em-vigor',
          selo: 'Entra em vigor hoje',
          texto: 'Publicada hoje',
          percentualDecorrido: 100,
        };
      }
      const faltam = Math.abs(diff);
      return {
        estado: 'futuro',
        selo: 'Aguardando vigência',
        texto: 'Faltam ' + faltam + (faltam === 1 ? ' dia' : ' dias') + ' para a vigência',
        percentualDecorrido: 0,
      };
    }

    if (tipo === 'janela' || !alvoTs) {
      return {
        estado: 'janela',
        selo: 'Condicional ao processo',
        texto: 'Aplicável enquanto o processo não entrar na fase de avaliação',
        percentualDecorrido: null,
      };
    }

    const restantes = Math.round((alvoTs - hojeTs) / MS_POR_DIA);
    const total = inicioTs && alvoTs > inicioTs ? Math.round((alvoTs - inicioTs) / MS_POR_DIA) : null;
    let perc = null;
    if (total && total > 0) {
      const decorridos = total - restantes;
      perc = Math.max(0, Math.min(100, Math.round((decorridos / total) * 100)));
    }

    if (restantes > 0) {
      return {
        estado: restantes <= 60 ? 'atencao' : 'aberto',
        selo: restantes <= 60 ? 'Reta final' : 'Prazo em curso',
        texto:
          'Faltam ' +
          restantes +
          (restantes === 1 ? ' dia corrido' : ' dias corridos') +
          (perc !== null ? ' (' + perc + '% do prazo decorrido)' : ''),
        diasRestantes: restantes,
        percentualDecorrido: perc,
      };
    }
    if (restantes === 0) {
      return {
        estado: 'atencao',
        selo: 'Vence hoje',
        texto: 'Prazo legal encerra hoje',
        diasRestantes: 0,
        percentualDecorrido: 100,
      };
    }
    const passados = Math.abs(restantes);
    return {
      estado: 'encerrado',
      selo: 'Prazo encerrado',
      texto: 'Prazo encerrado há ' + passados + (passados === 1 ? ' dia' : ' dias'),
      diasRestantes: restantes,
      percentualDecorrido: 100,
    };
  }

  const api = { parseIsoLocalMeioDia, hojeIsoLocal, calcularEstadoMarco };
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = api;
  }
  raiz.ReguaVigencia = api;

  if (typeof document === 'undefined') return;
  const marcos = document.querySelectorAll('[data-marco-regua]');
  if (!marcos.length) return;

  const hoje = hojeIsoLocal();
  for (const el of marcos) {
    const info = calcularEstadoMarco({
      tipo: el.dataset.tipoMarco || 'prazo',
      inicioIso: el.dataset.inicioIso || '',
      alvoIso: el.dataset.alvoIso || '',
      hojeIso: hoje,
    });
    if (!info) continue;
    el.dataset.estadoMarco = info.estado;
    const seloEl = el.querySelector('.selo-contagem-marco');
    const textoEl = el.querySelector('.contagem-marco-js');
    const barraEl = el.querySelector('.progresso-marco-preenchimento');
    if (seloEl) {
      seloEl.textContent = info.selo;
      seloEl.hidden = false;
    }
    if (textoEl) {
      textoEl.textContent = info.texto;
      textoEl.hidden = false;
    }
    if (barraEl && info.percentualDecorrido !== null) {
      barraEl.style.width = info.percentualDecorrido + '%';
      barraEl.parentElement.hidden = false;
    }
  }
})(typeof globalThis !== 'undefined' ? globalThis : window);

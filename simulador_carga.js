(function (raiz) {
  const EPS = 1e-7;
  const ge = (a, b) => a + EPS >= b;
  const gt = (a, b) => a - EPS > b;
  const lt = (a, b) => a + EPS < b;
  const eq = (a, b) => Math.abs(a - b) <= EPS;

  function fmtNum(v) {
    if (!Number.isFinite(v)) return '0';
    const arred = Math.round(v * 100) / 100;
    return Number.isInteger(arred) ? String(arred) : arred.toFixed(1).replace('.', ',');
  }

  function fmtPct(v) {
    if (!Number.isFinite(v)) return '0%';
    const arred = Math.round(v * 10) / 10;
    return (Number.isInteger(arred) ? String(arred) : arred.toFixed(1).replace('.', ',')) + '%';
  }

  function simularCargaHoraria(entrada) {
    const T = Number(entrada && entrada.cargaTotal);
    const formato = (entrada && entrada.formato) || 'presencial';
    const forma = (entrada && entrada.formaArticulacao) || 'subsequente_concomitante';
    const curso = (entrada && entrada.cursoEspecial) || 'padrao';
    const P = Number(entrada && entrada.horasPresenciais);
    const S = Number(entrada && entrada.horasSincronasMediadas);
    const A = Number(entrada && entrada.horasDemais);
    const Av = Number((entrada && entrada.horasAvaliacaoPresencial) || 0);
    const estMed =
      entrada && entrada.estudantesPorMediador !== undefined && entrada.estudantesPorMediador !== ''
        ? Number(entrada.estudantesPorMediador)
        : 40;
    const cotaI =
      entrada && entrada.horasAlocadasIncisoI !== undefined && entrada.horasAlocadasIncisoI !== null
        ? Number(entrada.horasAlocadasIncisoI)
        : null;
    const cotaII =
      entrada && entrada.horasAlocadasIncisoII !== undefined && entrada.horasAlocadasIncisoII !== null
        ? Number(entrada.horasAlocadasIncisoII)
        : null;

    const criterios = [];
    function reg(codigo, ok, artigo, ancora, mensagem) {
      criterios.push({ codigo, ok: Boolean(ok), artigo, ancora, mensagem });
    }

    if (!Number.isFinite(T) || T <= 0 || [P, S, A, Av].some((n) => !Number.isFinite(n) || n < 0)) {
      reg(
        'valores_invalidos',
        false,
        'Art. 28, VIII',
        'art-28-inc-viii',
        'Informe uma carga horária total maior que zero e parcelas não negativas.'
      );
      return {
        valido: false,
        formato,
        percentuais: { presencial: 0, sincronaMediada: 0, demais: 0 },
        criterios,
        alertas: [],
      };
    }

    const soma = P + S + A;
    const pctP = (P / T) * 100;
    const pctS = (S / T) * 100;
    const pctA = (A / T) * 100;
    const alertas = [];

    reg(
      'fechamento_soma',
      eq(soma, T),
      'Art. 28, VIII e § 1º, I',
      'art-28-inc-viii',
      eq(soma, T)
        ? 'Soma das atividades fecha exatamente em ' + fmtNum(T) + ' h.'
        : 'A soma das atividades (' +
            fmtNum(soma) +
            ' h) difere da carga horária total declarada (' +
            fmtNum(T) +
            ' h).'
    );

    // Regras transversais de vedação por curso, área e forma de articulação (art. 49)
    if (curso === 'magisterio') {
      reg(
        'magisterio_ead',
        formato !== 'ead',
        'Art. 49, § 1º',
        'art-49-par-1',
        formato !== 'ead'
          ? 'Curso técnico em magistério fora do formato EaD.'
          : 'Vedada a oferta de cursos técnicos em magistério no formato a distância (art. 49, § 1º).'
      );
    }

    if (curso === 'gestao_saude') {
      reg(
        'saude_so_presencial',
        formato === 'presencial',
        'Art. 49, § 8º',
        'art-49-par-8',
        formato === 'presencial'
          ? 'Área Gestão e Promoção da Saúde e Bem-Estar mantida no formato presencial.'
          : 'Cursos da área Gestão e Promoção da Saúde e Bem-Estar só podem ser ofertados no formato presencial (art. 49, § 8º).'
      );
    }

    if (forma === 'eja') {
      reg(
        'eja_formatos',
        formato === 'presencial' || formato === 'semipresencial',
        'Art. 49, § 7º',
        'art-49-par-7',
        formato !== 'ead'
          ? 'EPTNM articulada à EJA em formato admitido (presencial ou semipresencial).'
          : 'A EPTNM articulada à EJA admite apenas os formatos presencial e semipresencial, vedado o formato EaD (art. 49, § 7º).'
      );
    }

    if (forma === 'integrada_intercomplementar') {
      const okInt = formato === 'presencial' && eq(P, T) && eq(S + A, 0);
      reg(
        'integrada_exclusivamente_presencial',
        okInt,
        'Art. 49, § 5º e Art. 50, § 2º',
        'art-49-par-5',
        okInt
          ? 'Oferta integrada/concomitante intercomplementar com 100% de atividades presenciais.'
          : 'As formas integrada e concomitante intercomplementar são exclusivamente presenciais (100% da CH), não se aplicando a parcela de até 30% a distância (art. 49, § 5º e art. 50, § 2º).'
      );
    } else if (forma === 'integrada_noturna') {
      const okNot = formato === 'presencial' && eq(S + A, 0);
      reg(
        'integrada_noturna_mediacao',
        okNot,
        'Art. 49, § 6º e Art. 48, parágrafo único',
        'art-49-par-6',
        okNot
          ? 'Oferta integrada/intercomplementar noturna no formato presencial (admitida excepcionalmente educação mediada por tecnologia ao vivo com docentes nas duas pontas, que não é EaD).'
          : 'No integrado/intercomplementar noturno o formato é presencial sem EaD; a exceção legal permite educação mediada por tecnologia ao vivo (que não é EaD), e não carga a distância síncrona/assíncrona (art. 49, § 6º).'
      );
    }

    // Regra transversal: avaliações presenciais até 5% da CH total (art. 49, § 4º)
    const tetoAv = 0.05 * T;
    const okAv = !gt(Av, tetoAv) && !gt(Av, P);
    reg(
      'limite_avaliacoes_5_porcento',
      okAv,
      'Art. 49, § 4º',
      'art-49-par-4',
      gt(Av, P)
        ? 'As horas de avaliação presencial (' +
            fmtNum(Av) +
            ' h) não podem superar o total de horas presenciais (' +
            fmtNum(P) +
            ' h).'
        : okAv
          ? 'Avaliações presenciais computadas (' +
              fmtNum(Av) +
              ' h) dentro do teto de 5% da CH total (máx. ' +
              fmtNum(tetoAv) +
              ' h).'
          : 'Avaliações presenciais (' +
              fmtNum(Av) +
              ' h = ' +
              fmtPct((Av / T) * 100) +
              ') ultrapassam o teto de 5% da CH total (' +
              fmtNum(tetoAv) +
              ' h) que pode integrar a CH presencial (art. 49, § 4º).'
    );

    // Regra transversal: até 70 estudantes por professor/mediador (art. 48, IV e art. 52, § 3º)
    if (gt(S, 0) || formato === 'ead') {
      const ok70 = Number.isFinite(estMed) && estMed >= 1 && estMed <= 70;
      const ancora70 = formato === 'ead' ? 'art-52-par-3' : 'art-48-inc-iv';
      const art70 = formato === 'ead' ? 'Art. 52, § 3º e Art. 48, IV' : 'Art. 48, IV';
      reg(
        'teto_70_estudantes',
        ok70,
        art70,
        ancora70,
        ok70
          ? 'Proporção de ' +
              fmtNum(estMed) +
              ' estudantes por professor/mediador respeita o teto de 70 estudantes.'
          : 'Proporção de ' +
              fmtNum(estMed) +
              ' estudantes excede o limite máximo de 70 estudantes por professor ou mediador pedagógico (' +
              art70 +
              ').'
      );
    }

    // Regras específicas de cada formato
    if (formato === 'presencial') {
      const minP = 0.7 * T;
      const okMin70 = ge(P, minP);
      reg(
        'presencial_minimo_70',
        okMin70,
        'Art. 50, caput',
        'art-50',
        okMin70
          ? 'Atividades presenciais (' +
              fmtPct(pctP) +
              ' = ' +
              fmtNum(P) +
              ' h) atendem ao mínimo de 70% (' +
              fmtNum(minP) +
              ' h).'
          : 'Atividades presenciais (' +
              fmtPct(pctP) +
              ' = ' +
              fmtNum(P) +
              ' h) abaixo do mínimo de 70% (' +
              fmtNum(minP) +
              ' h) exigido no formato presencial (art. 50).'
      );
      if (forma === 'subsequente_concomitante' || forma === 'eja') {
        const naoPres = S + A;
        const max30 = 0.3 * T;
        const okAte30 = !gt(naoPres, max30);
        reg(
          'presencial_teto_30_remoto',
          okAte30,
          'Art. 28, § 2º e Art. 50, § 1º',
          'art-28-par-2',
          okAte30
            ? 'Parcela não presencial (' +
                fmtPct((naoPres / T) * 100) +
                ' = ' +
                fmtNum(naoPres) +
                ' h) dentro do limite de até 30% (' +
                fmtNum(max30) +
                ' h), exigindo previsão no PPC, mediação docente e comunicação explícita aos estudantes.'
            : 'Parcela não presencial (' +
                fmtNum(naoPres) +
                ' h) excede o limite de 30% (' +
                fmtNum(max30) +
                ' h) permitido em cursos presenciais concomitantes/subsequentes (art. 28, § 2º).'
        );
      }
    } else if (formato === 'semipresencial') {
      const minI = 0.3 * T;
      const minII = 0.2 * T;
      const minCumulativo = 0.5 * T;
      const tetoPresencial = 0.7 * T;

      if (cotaI !== null && cotaII !== null) {
        const semSobreposicaoExplicita = !gt(cotaI, P) && !gt(cotaI + cotaII, P + S);
        reg(
          'semipresencial_alocacao_explicita',
          semSobreposicaoExplicita,
          'Art. 51, § 1º',
          'art-51-par-1',
          semSobreposicaoExplicita
            ? 'Cotas declaradas nos incisos I e II não reutilizam a mesma carga horária.'
            : 'Sobreposição indevida: as cotas declaradas para os incisos I (' +
                fmtNum(cotaI) +
                ' h) e II (' +
                fmtNum(cotaII) +
                ' h) reutilizam horas presenciais/síncronas disponíveis (' +
                fmtNum(P + S) +
                ' h), o que é vedado pelo art. 51, § 1º.'
        );
      }

      const okIncI = ge(P, minI);
      reg(
        'semipresencial_inciso_i_30',
        okIncI,
        'Art. 51, I',
        'art-51-inc-i',
        okIncI
          ? 'Inciso I atendido: ' +
              fmtPct(pctP) +
              ' (' +
              fmtNum(P) +
              ' h) em atividades presenciais (mínimo de 30% = ' +
              fmtNum(minI) +
              ' h).'
          : 'Inciso I não atendido: ' +
              fmtPct(pctP) +
              ' (' +
              fmtNum(P) +
              ' h) é inferior ao mínimo de 30% presencial (' +
              fmtNum(minI) +
              ' h — art. 51, I).'
      );

      const excedenteP = Math.max(0, P - minI);
      const disponivelIncII = excedenteP + S;
      const okCumulativo = ge(P + S, minCumulativo) && okIncI;
      const tentouSobrepor = okIncI && ge(P + S, minII) && !okCumulativo;
      reg(
        'semipresencial_inciso_ii_cumulativo',
        okCumulativo,
        'Art. 51, II e § 1º',
        'art-51-par-1',
        okCumulativo
          ? 'Inciso II cumulativo sem sobreposição atendido: ' +
              fmtNum(excedenteP) +
              ' h presenciais excedentes + ' +
              fmtNum(S) +
              ' h síncronas mediadas = ' +
              fmtNum(disponivelIncII) +
              ' h (' +
              fmtPct((disponivelIncII / T) * 100) +
              ', mínimo de 20% = ' +
              fmtNum(minII) +
              ' h além dos 30% do inciso I).'
          : tentouSobrepor
            ? 'Sobreposição vedada (art. 51, § 1º): os 30% do inciso I (' +
                fmtNum(minI) +
                ' h) não podem ser recontados no inciso II. Após reservar ' +
                fmtNum(minI) +
                ' h presenciais, restam apenas ' +
                fmtNum(disponivelIncII) +
                ' h para o inciso II (faltam ' +
                fmtNum(minII - disponivelIncII) +
                ' h presenciais ou síncronas mediadas para somar 50%).'
            : 'Inciso II cumulativo não atendido: presencial + síncrona mediada precisa somar ao menos 50% (' +
                fmtNum(minCumulativo) +
                ' h) sem sobreposição; soma atual = ' +
                fmtNum(P + S) +
                ' h.'
      );

      const okAbaixo70 = lt(P, tetoPresencial);
      reg(
        'semipresencial_abaixo_70',
        okAbaixo70,
        'Art. 51, § 3º c/c Art. 50',
        'art-51-par-3',
        okAbaixo70
          ? 'Carga estritamente presencial (' +
              fmtPct(pctP) +
              ') permanece abaixo do limite de 70% (' +
              fmtNum(tetoPresencial) +
              ' h) do formato presencial.'
          : 'Composição inválida no semipresencial: a carga presencial (' +
              fmtPct(pctP) +
              ' = ' +
              fmtNum(P) +
              ' h) atingiu ou superou o piso de 70% (' +
              fmtNum(tetoPresencial) +
              ' h) dos cursos presenciais, o que é vedado pelo art. 51, § 3º.'
      );
    } else if (formato === 'ead') {
      const minI = 0.1 * T;
      const minII = 0.1 * T;
      const minCumulativo = 0.2 * T;
      const pisoSemiP = 0.3 * T;
      const pisoSemiSoma = 0.5 * T;

      if (cotaI !== null && cotaII !== null) {
        const semSobreposicaoExplicita = !gt(cotaI, P) && !gt(cotaI + cotaII, P + S);
        reg(
          'ead_alocacao_explicita',
          semSobreposicaoExplicita,
          'Art. 52, § 1º',
          'art-52-par-1',
          semSobreposicaoExplicita
            ? 'Cotas declaradas nos incisos I e II não reutilizam a mesma carga horária.'
            : 'Sobreposição indevida: as cotas declaradas para os incisos I e II reutilizam a mesma carga horária, o que é vedado pelo art. 52, § 1º.'
        );
      }

      const okIncI = ge(P, minI);
      reg(
        'ead_inciso_i_10',
        okIncI,
        'Art. 52, I',
        'art-52-inc-i',
        okIncI
          ? 'Inciso I atendido: ' +
              fmtPct(pctP) +
              ' (' +
              fmtNum(P) +
              ' h) em atividades presenciais (mínimo de 10% = ' +
              fmtNum(minI) +
              ' h).'
          : 'Inciso I não atendido: ' +
              fmtPct(pctP) +
              ' (' +
              fmtNum(P) +
              ' h) é inferior ao mínimo de 10% presencial (' +
              fmtNum(minI) +
              ' h — art. 52, I).'
      );

      const excedenteP = Math.max(0, P - minI);
      const disponivelIncII = excedenteP + S;
      const okCumulativo = ge(P + S, minCumulativo) && okIncI;
      const tentouSobrepor = okIncI && ge(P + S, minII) && !okCumulativo;
      reg(
        'ead_inciso_ii_cumulativo',
        okCumulativo,
        'Art. 52, II e § 1º',
        'art-52-par-1',
        okCumulativo
          ? 'Inciso II cumulativo sem sobreposição atendido: ' +
              fmtNum(excedenteP) +
              ' h presenciais excedentes + ' +
              fmtNum(S) +
              ' h síncronas mediadas = ' +
              fmtNum(disponivelIncII) +
              ' h (' +
              fmtPct((disponivelIncII / T) * 100) +
              ', mínimo de 10% = ' +
              fmtNum(minII) +
              ' h além dos 10% do inciso I).'
          : tentouSobrepor
            ? 'Sobreposição vedada (art. 52, § 1º): os 10% presenciais do inciso I (' +
                fmtNum(minI) +
                ' h) não podem ser contados novamente no inciso II. Faltam ' +
                fmtNum(minII - disponivelIncII) +
                ' h presenciais ou síncronas mediadas para somar 20%.'
            : 'Inciso II cumulativo não atendido: presencial + síncrona mediada deve somar ao menos 20% (' +
                fmtNum(minCumulativo) +
                ' h) sem sobreposição; soma atual = ' +
                fmtNum(P + S) +
                ' h.'
      );

      const atingiuSemi = ge(P, pisoSemiP) && ge(P + S, pisoSemiSoma);
      reg(
        'ead_abaixo_semipresencial',
        !atingiuSemi,
        'Art. 52, § 4º c/c Art. 51',
        'art-52-par-4',
        !atingiuSemi
          ? 'Composição permanece abaixo dos limites mínimos cumulativos do formato semipresencial (30% presencial + 20% presencial/síncrona mediada).'
          : 'Composição inválida no EaD: atingiu ou superou os mínimos do formato semipresencial (≥ 30% presencial e ≥ 50% somados com síncrona mediada), o que é vedado pelo art. 52, § 4º.'
      );

      alertas.push({
        artigo: 'Art. 53, §§ 4º, 7º e 9º',
        ancora: 'art-53-par-9',
        texto:
          'Exigências obrigatórias na oferta EaD: avaliações presenciais em todas as unidades curriculares EaD, Polos EaD credenciados e exclusivos (vedado compartilhamento) e acordos prévios de estágio presencial quando obrigatório.',
      });
    }

    if (gt(S + A, 0) && formato !== 'ead') {
      alertas.push({
        artigo: 'Art. 38, § 8º',
        ancora: 'art-38-par-8',
        texto:
          'Qualquer unidade curricular ofertada parcial ou integralmente a distância exige avaliação de aprendizagem presencial (art. 38, § 8º).',
      });
    }

    const valido = criterios.every((c) => c.ok);
    return {
      valido,
      formato,
      cargaTotal: T,
      horas: { presencial: P, sincronaMediada: S, demais: A, soma },
      percentuais: { presencial: pctP, sincronaMediada: pctS, demais: pctA },
      criterios,
      alertas,
    };
  }

  const api = { simularCargaHoraria, fmtNum, fmtPct };
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = api;
  }
  raiz.SimuladorCarga = api;

  if (typeof document === 'undefined') return;
  const form = document.getElementById('form-simulador-carga');
  if (!form) return;

  const urlLeitor = form.dataset.urlLeitor || '../index.html';
  const elTotal = document.getElementById('sim-total');
  const elFormato = document.getElementById('sim-formato');
  const elForma = document.getElementById('sim-forma');
  const elCurso = document.getElementById('sim-curso');
  const elPres = document.getElementById('sim-presencial');
  const elSinc = document.getElementById('sim-sincrona');
  const elDemais = document.getElementById('sim-demais');
  const elAv = document.getElementById('sim-avaliacao');
  const elEst = document.getElementById('sim-estudantes');
  const btnFechar = document.getElementById('sim-ajustar-demais');
  const vereditoEl = document.getElementById('sim-veredito');
  const listaCritEl = document.getElementById('sim-lista-criterios');
  const listaAlertasEl = document.getElementById('sim-lista-alertas');
  const segPres = document.getElementById('sim-barra-pres');
  const segSinc = document.getElementById('sim-barra-sinc');
  const segDemais = document.getElementById('sim-barra-demais');
  const rotPres = document.getElementById('sim-rotulo-pres');
  const rotSinc = document.getElementById('sim-rotulo-sinc');
  const rotDemais = document.getElementById('sim-rotulo-demais');

  function sugerirDistribuicaoPadrao(total, formato, forma) {
    if (forma === 'integrada_intercomplementar' || forma === 'integrada_noturna') {
      return { p: total, s: 0, a: 0 };
    }
    if (formato === 'presencial') {
      const p = Math.round(total * 0.8);
      const s = Math.round(total * 0.1);
      return { p, s, a: Math.max(0, total - p - s) };
    }
    if (formato === 'semipresencial') {
      const p = Math.round(total * 0.35);
      const s = Math.round(total * 0.2);
      return { p, s, a: Math.max(0, total - p - s) };
    }
    const p = Math.round(total * 0.15);
    const s = Math.round(total * 0.1);
    return { p, s, a: Math.max(0, total - p - s) };
  }

  function renderizar() {
    const res = simularCargaHoraria({
      cargaTotal: elTotal.value,
      formato: elFormato.value,
      formaArticulacao: elForma.value,
      cursoEspecial: elCurso.value,
      horasPresenciais: elPres.value,
      horasSincronasMediadas: elSinc.value,
      horasDemais: elDemais.value,
      horasAvaliacaoPresencial: elAv.value,
      estudantesPorMediador: elEst.value,
    });

    const baseSoma = res.horas && res.horas.soma > 0 ? Math.max(res.cargaTotal, res.horas.soma) : 1;
    const wP = res.horas ? Math.min(100, (res.horas.presencial / baseSoma) * 100) : 0;
    const wS = res.horas ? Math.min(100 - wP, (res.horas.sincronaMediada / baseSoma) * 100) : 0;
    const wA = res.horas ? Math.max(0, Math.min(100 - wP - wS, (res.horas.demais / baseSoma) * 100)) : 0;

    segPres.style.width = wP + '%';
    segSinc.style.width = wS + '%';
    segDemais.style.width = wA + '%';

    rotPres.textContent =
      'Presencial: ' + fmtNum(Number(elPres.value) || 0) + ' h (' + fmtPct(res.percentuais.presencial) + ')';
    rotSinc.textContent =
      'Síncrona mediada: ' +
      fmtNum(Number(elSinc.value) || 0) +
      ' h (' +
      fmtPct(res.percentuais.sincronaMediada) +
      ')';
    rotDemais.textContent =
      'Demais (assíncronas/não presenciais): ' +
      fmtNum(Number(elDemais.value) || 0) +
      ' h (' +
      fmtPct(res.percentuais.demais) +
      ')';

    vereditoEl.className = 'sim-veredito ' + (res.valido ? 'sim-ok' : 'sim-erro');
    const reprovados = res.criterios.filter((c) => !c.ok).length;
    vereditoEl.textContent = res.valido
      ? 'Composição compatível com os limites da Resolução CNE/CP nº 2/2026 (' +
        res.criterios.length +
        ' regras verificadas).'
      : 'Composição inválida: ' +
        reprovados +
        (reprovados === 1 ? ' regra violada.' : ' regras violadas.') +
        ' Confira os dispositivos abaixo.';

    listaCritEl.textContent = '';
    for (const c of res.criterios) {
      const li = document.createElement('li');
      li.className = c.ok ? 'crit-ok' : 'crit-erro';
      const icone = document.createElement('span');
      icone.className = 'crit-selo';
      icone.textContent = c.ok ? 'Atende' : 'Viola';
      const txt = document.createElement('span');
      txt.textContent = ' ' + c.mensagem + ' ';
      const link = document.createElement('a');
      link.href = urlLeitor + '#' + c.ancora;
      link.textContent = '(' + c.artigo + ') →';
      li.append(icone, txt, link);
      listaCritEl.appendChild(li);
    }

    listaAlertasEl.textContent = '';
    for (const al of res.alertas) {
      const p = document.createElement('p');
      p.className = 'sim-alerta-item';
      p.textContent = al.texto + ' ';
      const link = document.createElement('a');
      link.href = urlLeitor + '#' + al.ancora;
      link.textContent = '(' + al.artigo + ') →';
      p.appendChild(link);
      listaAlertasEl.appendChild(p);
    }
  }

  for (const chip of document.querySelectorAll('[data-preset-ch]')) {
    chip.addEventListener('click', () => {
      const novoTotal = Number(chip.dataset.presetCh);
      elTotal.value = String(novoTotal);
      const sug = sugerirDistribuicaoPadrao(novoTotal, elFormato.value, elForma.value);
      elPres.value = String(sug.p);
      elSinc.value = String(sug.s);
      elDemais.value = String(sug.a);
      if (Number(elAv.value) > novoTotal * 0.05) elAv.value = '0';
      renderizar();
    });
  }

  for (const cenario of document.querySelectorAll('[data-cenario-formato]')) {
    cenario.addEventListener('click', () => {
      const fmt = cenario.dataset.cenarioFormato;
      elFormato.value = fmt;
      if (fmt !== 'presencial' && elForma.value.startsWith('integrada')) {
        elForma.value = 'subsequente_concomitante';
      }
      const total = Number(elTotal.value) || 1000;
      const sug = sugerirDistribuicaoPadrao(total, fmt, elForma.value);
      elPres.value = String(sug.p);
      elSinc.value = String(sug.s);
      elDemais.value = String(sug.a);
      renderizar();
    });
  }

  if (btnFechar) {
    btnFechar.addEventListener('click', () => {
      const t = Number(elTotal.value) || 0;
      const p = Number(elPres.value) || 0;
      const s = Number(elSinc.value) || 0;
      elDemais.value = String(Math.max(0, Math.round((t - p - s) * 100) / 100));
      renderizar();
    });
  }

  form.addEventListener('input', renderizar);
  form.addEventListener('change', renderizar);
  form.addEventListener('submit', (e) => e.preventDefault());
  renderizar();
})(typeof globalThis !== 'undefined' ? globalThis : window);

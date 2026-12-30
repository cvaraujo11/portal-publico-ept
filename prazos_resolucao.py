"""Fonte única de cálculo dos marcos de vigência, transição, revogações e direito adquirido da Resolução 2/2026."""

from datetime import date, timedelta

DIAS_NORMAS_COMPLEMENTARES = 180
ANOS_TRANSICAO_CURSOS = 2


def _fmt_br(dt: date) -> str:
    return dt.strftime("%d/%m/%Y")


def _pagina_texto(ini: int, fim: int) -> str:
    return f"p. {ini}" if ini == fim else f"pp. {ini}–{fim}"


def calcular_regua_resolucao(norma_leitor: dict) -> dict:
    meta = norma_leitor["metadados"]
    dt_pub = date.fromisoformat(meta["data_publicacao_iso"])
    if _fmt_br(dt_pub) != meta["data_publicacao"]:
        raise ValueError("Data ISO e data BR de publicação divergem nos metadados da norma")

    dt_normas_estaduais = dt_pub + timedelta(days=DIAS_NORMAS_COMPLEMENTARES)
    dt_adequacao_cursos = dt_pub.replace(year=dt_pub.year + ANOS_TRANSICAO_CURSOS)
    dt_transicao_docente = date(2030, 12, 31)

    por_num = {art["numero"]: art for art in norma_leitor["artigos"]}
    ancoras_validas = set()
    blocos_por_ancora = {}
    for art in norma_leitor["artigos"]:
        ancoras_validas.add(art["ancora"])
        for b in art["blocos"]:
            if b.get("ancora"):
                ancoras_validas.add(b["ancora"])
                blocos_por_ancora[b["ancora"]] = b

    if "cento e oitenta dias" not in por_num[73]["texto"]:
        raise ValueError("Art. 73 não contém a referência esperada de cento e oitenta dias")
    if "dois anos" not in por_num[71]["texto"]:
        raise ValueError("Art. 71 não contém a referência esperada de dois anos")
    if "31 de dezembro de 2030" not in por_num[72]["texto"]:
        raise ValueError("Art. 72 não contém a data literal de 31 de dezembro de 2030")

    def ref_artigo(num: int, ancora: str | None = None, rotulo_extra: str | None = None) -> dict:
        art = por_num[num]
        alvo = ancora or art["ancora"]
        if alvo not in ancoras_validas:
            raise ValueError(f"Âncora inválida na régua normativa: {alvo}")
        if alvo in blocos_por_ancora:
            b = blocos_por_ancora[alvo]
            p_ini, p_fim = b["pagina_inicial"], b["pagina_final"]
        else:
            p_ini, p_fim = art["pagina_inicial"], art["pagina_final"]
        return {
            "artigo_numero": num,
            "base_legal": rotulo_extra or art["rotulo"].rstrip("."),
            "ancora": alvo,
            "pagina_inicial": p_ini,
            "pagina_final": p_fim,
            "pagina_rotulo": _pagina_texto(p_ini, p_fim),
        }

    marcos_calendario = [
        {
            "id": "vigencia-imediata",
            "tipo": "vigencia",
            "titulo": "Publicação no DOU e vigência imediata",
            "data_iso": dt_pub.isoformat(),
            "data_br": _fmt_br(dt_pub),
            "inicio_iso": dt_pub.isoformat(),
            "regra_calculo": "Data de publicação no DOU (Seção 1, pág. 141)",
            "resumo": "Entrada em vigor imediata da Resolução e marco de corte para o direito adquirido das turmas já matriculadas.",
            "acao_gestao": "Aplicar a nova Resolução a todos os novos pedidos de autorização protocolados a partir desta data.",
            **ref_artigo(75, "art-75", "Art. 75"),
        },
        {
            "id": "processos-em-tramitacao",
            "tipo": "janela",
            "titulo": "Processos de autorização já em tramitação",
            "data_iso": None,
            "data_br": "Antes da fase de avaliação",
            "inicio_iso": dt_pub.isoformat(),
            "regra_calculo": f"A partir de {_fmt_br(dt_pub)}, enquanto o processo não entrar em avaliação",
            "resumo": "Processos de cursos técnicos e CSTs em tramitação podem ser adequados à nova norma sem prejuízo da continuidade.",
            "acao_gestao": "Levantar processos protocolados antes de 11/11/2026 ainda não avaliados e decidir sobre o aditamento do PPC.",
            **ref_artigo(70, "art-70", "Art. 70"),
        },
        {
            "id": "normas-complementares-estaduais",
            "tipo": "prazo",
            "titulo": "Normas complementares dos sistemas de ensino",
            "data_iso": dt_normas_estaduais.isoformat(),
            "data_br": _fmt_br(dt_normas_estaduais),
            "inicio_iso": dt_pub.isoformat(),
            "dias_totais": DIAS_NORMAS_COMPLEMENTARES,
            "regra_calculo": f"Até {DIAS_NORMAS_COMPLEMENTARES} dias corridos contados de {_fmt_br(dt_pub)}",
            "resumo": "Prazo para Conselhos Estaduais/Distrital e órgãos normativos editarem normas complementares de implementação.",
            "acao_gestao": "Acompanhar consultas públicas e resoluções do conselho estadual (PPC, atualização docente, notório saber).",
            **ref_artigo(73, "art-73", "Art. 73"),
        },
        {
            "id": "adequacao-cursos-em-oferta",
            "tipo": "prazo",
            "titulo": "Adequação dos cursos técnicos e CSTs autorizados e em oferta",
            "data_iso": dt_adequacao_cursos.isoformat(),
            "data_br": _fmt_br(dt_adequacao_cursos),
            "inicio_iso": dt_pub.isoformat(),
            "dias_totais": (dt_adequacao_cursos - dt_pub).days,
            "regra_calculo": f"Até {ANOS_TRANSICAO_CURSOS} anos a partir da vigência ({_fmt_br(dt_pub)})",
            "resumo": "Limite para revisar PPCs, matrizes e formatos dos cursos já autorizados e em funcionamento, preservado o direito das turmas antigas.",
            "acao_gestao": "Escalonar a revisão dos PPCs ativos da rede entre 2027 e novembro de 2028.",
            **ref_artigo(71, "art-71", "Art. 71, caput e parágrafo único"),
        },
        {
            "id": "transicao-docente-cap-xiii",
            "tipo": "prazo",
            "titulo": "Implantação definitiva das regras de formação docente (Cap. XIII)",
            "data_iso": dt_transicao_docente.isoformat(),
            "data_br": _fmt_br(dt_transicao_docente),
            "inicio_iso": dt_pub.isoformat(),
            "dias_totais": (dt_transicao_docente - dt_pub).days,
            "regra_calculo": f"Intervalo entre {_fmt_br(dt_pub)} e {_fmt_br(dt_transicao_docente)}",
            "resumo": "Teto para consolidar as exigências de formação docente (art. 57) e regularização de graduados não licenciados em exercício (art. 61).",
            "acao_gestao": "Planejar oferta de licenciatura, formação pedagógica, pós lato sensu (180h práticas) e certificação docente até 2030.",
            **ref_artigo(72, "art-72", "Art. 72"),
        },
    ]

    prazos_experimentais = [
        {
            "id": "reconhecimento-experimental",
            "prazo_rotulo": "Até 1 ano após a conclusão da 1ª turma",
            "titulo": "Pedido de reconhecimento de curso experimental",
            "resumo": "Independe da duração do curso; após reconhecido, a instituição encaminha documentação ao MEC para análise de inclusão no CNCT/CNCST.",
            **ref_artigo(47, "art-47-inc-iv", "Art. 47, inc. IV"),
        },
        {
            "id": "sistec-reconhecimento-experimental",
            "prazo_rotulo": "Até 60 dias após a publicação do ato",
            "titulo": "Inserção do ato de reconhecimento no Sistec",
            "resumo": "Obrigatório para cursos técnicos experimentais reconhecidos pelo respectivo sistema de ensino.",
            **ref_artigo(47, "art-47-par-5", "Art. 47, § 5º"),
        },
    ]

    notas_revogacoes = {
        "I": "Diretrizes anteriores vinculadas à educação profissional técnica/CEB de 2014.",
        "II": "Antigas DCNs gerais da EPT — atenção: continua aplicável à conclusão dos estudantes matriculados até 11/11/2026 (art. 71, parágrafo único).",
        "III": "Antigas diretrizes de formação de professores da EPT — resguardado quem já estava matriculado até 11/11/2026 (art. 57, § 7º).",
        "IV": "Alteração normativa de 2022 sobre prazos/dispositivos anteriores da EPT.",
        "V": "Revogação pontual apenas do inciso III do art. 6º da Resolução CNE/CEB nº 3/2025 (o restante daquela norma permanece vigente).",
    }
    revogacoes = []
    for bloco in por_num[74]["blocos"]:
        if bloco["tipo"] != "inciso":
            continue
        inc = bloco["rotulo"]
        texto_limpo = bloco["texto"].removeprefix(f"{inc} - ").rstrip(" ;.").removesuffix("; e").strip()
        revogacoes.append(
            {
                "inciso": inc,
                "norma_revogada": texto_limpo,
                "ancora": bloco["ancora"],
                "pagina_rotulo": _pagina_texto(bloco["pagina_inicial"], bloco["pagina_final"]),
                "observacao": notas_revogacoes[inc],
            }
        )

    direito_adquirido = {
        "data_corte_br": _fmt_br(dt_pub),
        "data_corte_iso": dt_pub.isoformat(),
        "quem_ja_estava": [
            {
                "publico": "Estudantes matriculados em cursos técnicos ou CSTs ofertados até 11/11/2026",
                "regra": "Têm direito assegurado de concluir seus cursos pelas regras da Resolução CNE/CP nº 1, de 5 de janeiro de 2021, sem sofrer alteração forçada de matriz ou formato no meio do percurso.",
                **ref_artigo(71, "art-71-par-unico", "Art. 71, parágrafo único"),
            },
            {
                "publico": "Matriculados até 11/11/2026 em cursos de formação docente da EPT (art. 3º da Res. 1/2022)",
                "regra": "Mantêm direito integral de conclusão do curso e de obtenção/validade do respectivo título para docência.",
                **ref_artigo(57, "art-57-par-7", "Art. 57, § 7º"),
            },
            {
                "publico": "Estudantes matriculados em curso experimental que venha a não ser incluído no CNCT/CNCST",
                "regra": "Conservam o direito adquirido de concluir o curso iniciado e a validade nacional do diploma; apenas novas matrículas ficam vedadas após o resultado da análise.",
                **ref_artigo(47, "art-47-par-8", "Art. 47, § 8º"),
            },
        ],
        "cursos_novos_e_em_oferta": [
            {
                "publico": "Cursos novos propostos a partir de 11/11/2026",
                "regra": "Devem atender integralmente à Resolução CNE/CP nº 2/2026 desde a aprovação do PPC (18 incisos do art. 28 e limites de formatos dos arts. 49 a 53).",
                **ref_artigo(28, "art-28", "Arts. 28, 49–53 e 75"),
            },
            {
                "publico": "Processos de autorização em tramitação antes da fase de avaliação",
                "regra": "Podem ser adequados voluntariamente à nova Resolução por solicitação da instituição ou do regulador, sem reiniciar nem travar o processo.",
                **ref_artigo(70, "art-70", "Art. 70"),
            },
            {
                "publico": "Cursos já autorizados e em oferta em 11/11/2026",
                "regra": f"Dispõem de transição de até 2 anos (até {_fmt_br(dt_adequacao_cursos)}) para adequar o PPC às novas turmas, convivendo com a regra antiga das turmas ingressantes até {_fmt_br(dt_pub)}.",
                **ref_artigo(71, "art-71", "Art. 71, caput"),
            },
        ],
    }

    return {
        "datas": {
            "publicacao_iso": dt_pub.isoformat(),
            "publicacao_br": _fmt_br(dt_pub),
            "normas_estaduais_iso": dt_normas_estaduais.isoformat(),
            "normas_estaduais_br": _fmt_br(dt_normas_estaduais),
            "adequacao_cursos_iso": dt_adequacao_cursos.isoformat(),
            "adequacao_cursos_br": _fmt_br(dt_adequacao_cursos),
            "transicao_docente_iso": dt_transicao_docente.isoformat(),
            "transicao_docente_br": _fmt_br(dt_transicao_docente),
        },
        "marcos_calendario": marcos_calendario,
        "prazos_experimentais": prazos_experimentais,
        "revogacoes": revogacoes,
        "artigo_revogacoes": ref_artigo(74, "art-74", "Art. 74"),
        "direito_adquirido": direito_adquirido,
    }

"""Constrói o glossário estruturado (arts. 2º e 48), ocorrências por artigo e destaque discreto no leitor."""

import json
import re
import unicodedata
from pathlib import Path
from typing import Literal

from markupsafe import Markup, escape
from pydantic import BaseModel, Field, model_validator

BASE = Path(__file__).resolve().parent
CAMINHO_COMPARACOES_PADRAO = BASE / "conteudo" / "normas" / "resolucao-cne-cp-2-2026-comparacoes-glossario.json"

EXPRESSOES_PROXIMAS: dict[tuple[int, str], list[str]] = {
    (2, "I"): [r"\bambientes?\s+forma(?:l|is)\b"],
    (2, "II"): [
        r"\bambientes?\s+informa(?:l|is)\b",
        r"\bn[ãa]o\s+forma(?:l|is)\s+(?:e|ou)\s+informa(?:l|is)\b",
    ],
    (2, "III"): [
        r"\bambientes?\s+n[ãa]o\s+forma(?:l|is)\b",
        r"\bambientes\s+formais,\s+n[ãa]o\s+formais\b",
    ],
    (2, "IV"): [r"\baperfeiçoamento\b"],
    (2, "V"): [r"\bprogramas?\s+de\s+aprendizagem\b"],
    (2, "VI"): [
        r"\baproveitamento\s+de\s+(?:estudos|conhecimentos|certificações|experiências)\b",
        r"\baproveitamento\s+das\s+(?:competências|experiências)\b",
    ],
    (2, "VII"): [r"\báreas\s+tecnológicas\b"],
    (2, "VIII"): [r"\barranjo\s+produtivo\s+local\b"],
    (2, "IX"): [
        r"\bCNCT\b",
        r"\bCNCST\b",
        r"\bcatálogo\s+nacional\s+de\s+cursos\s+(?:técnicos|superiores\s+de\s+tecnologia)\b",
    ],
    (2, "X"): [r"\bcertificações\s+específicas\b"],
    (2, "XI"): [r"\bcertificações\s+intermediárias\b"],
    (2, "XII"): [r"\bcertificações\s+profissionais\b", r"\bcertificação\s+de\s+competências?\b"],
    (2, "XIII"): [r"\bcompetências\s+profissionais\b"],
    (2, "XIV"): [r"\bcursos\s+experimentais\b", r"\bcaráter\s+experimental\b", r"\bexperimentais\b"],
    (2, "XV"): [r"\bEPTNM\b", r"\beducação\s+profissional\s+técnica\s+de\s+nível\s+médio\b"],
    (2, "XVI"): [
        r"\beducação\s+profissional\s+e\s+tecnológica\s+de\s+graduação\s+e\s+de\s+pós-graduação\b"
    ],
    (2, "XVII"): [r"\beixos\s+tecnológicos\b", r"\beixos\s+e\s+áreas\s+tecnológicas\b"],
    (2, "XVIII"): [
        r"\bestágios?\s+supervisionados?\b",
        r"\bestágio\s+obrigatório\b",
        r"\bestágio,\s+obrigatório\b",
    ],
    (2, "XIX"): [r"\bestratégia\s+formativa\s+dual\b"],
    (2, "XX"): [
        r"\bhabilitações\s+profissionais\s+técnicas\b",
        r"\bhabilitação\s+técnica\b",
        r"\bhabilitação\s+profissional\b",
    ],
    (2, "XXI"): [r"\bitinerários\s+formativos\s+profissionais\b", r"\bitinerários?\s+formativos?\b"],
    (2, "XXII"): [r"\bperfis\s+profissionais\s+de\s+conclusão\b"],
    (2, "XXIII"): [
        r"\bpráticas\s+profissionais\s+supervisionadas\b",
        r"\bpráticas?\s+profissiona(?:l|is)\b",
    ],
    (2, "XXIV"): [r"\bPPCP\b"],
    (2, "XXV"): [r"\bprojetos?\s+pedagógicos?\s+de\s+cursos?\b"],
    (2, "XXVI"): [r"\bPPP\b", r"\bprojeto\s+político-pedagógico\b"],
    (2, "XXVII"): [
        r"\breconhecimento\s+de\s+saberes\b",
        r"\breconhecimento\s+total\s+ou\s+parcial\s+dos\s+saberes\s+profissionais\b",
    ],
    (2, "XXVIII"): [r"\btecnologias\b"],
    (2, "XXIX"): [r"\bverticalmente\b"],
    (48, "I"): [
        r"\bEaD\b",
        r"\bensino\s+a\s+distância\b",
        r"\bformato\s+a\s+distância\b",
        r"\boferta\s+a\s+distância\b",
    ],
    (48, "II"): [r"\batividades\s+presenciais\b"],
    (48, "III"): [r"\batividades\s+síncronas\b", r"\bsíncrona\s+e\s+assíncrona\b"],
    (48, "IV"): [r"\bsíncronas?\s+mediadas?\b"],
    (48, "V"): [r"\bassíncronas?\b"],
    (48, "VI"): [
        r"\bPolos?\s+EaD\b",
        r"\bpolo\s+presencial\b",
        r"\bpolos\s+de\s+apoio\s+presencial\b",
    ],
    (48, "VII"): [r"\bmediadores\s+pedagógicos\b"],
    (48, "VIII"): [r"\bmediados?\s+por\s+tecnologia\b"],
}

# Padrões específicos (multi-palavra e siglas oficiais) para destaque discreto dentro dos artigos do leitor.
PADROES_DESTAQUE_INLINE: list[tuple[tuple[int, str], list[str]]] = [
    ((2, "I"), [r"ambientes formais de aprendizagem"]),
    ((2, "II"), [r"ambientes informais de aprendizagem"]),
    ((2, "III"), [r"ambientes não formais de aprendizagem"]),
    ((2, "IV"), [r"aperfeiçoamento profissional"]),
    ((2, "V"), [r"aprendizagem profissional"]),
    ((2, "VI"), [r"aproveitamento de estudos e (?:de )?experiências"]),
    ((2, "VII"), [r"áreas? tecnológicas?"]),
    ((2, "VIII"), [r"arranjos? produtivos? loca(?:l|is)"]),
    (
        (2, "IX"),
        [
            r"Catálogo Nacional de Cursos Técnicos",
            r"Catálogo Nacional de Cursos Superiores de Tecnologia",
            r"CNCT",
            r"CNCST",
        ],
    ),
    ((2, "X"), [r"certificações específicas", r"certificação específica"]),
    ((2, "XI"), [r"certificações intermediárias", r"certificação intermediária"]),
    ((2, "XII"), [r"certificações profissionais", r"certificação profissional"]),
    ((2, "XIII"), [r"competências? profissiona(?:l|is)"]),
    ((2, "XIV"), [r"cursos? experimenta(?:l|is)"]),
    ((2, "XV"), [r"Educação Profissional Técnica de Nível Médio", r"EPTNM"]),
    ((2, "XVI"), [r"Educação Profissional e Tecnológica de Graduação e (?:de )?Pós-graduação"]),
    ((2, "XVII"), [r"eixos? tecnológicos?"]),
    ((2, "XVIII"), [r"estágios? profissiona(?:l|is) supervisionados?"]),
    ((2, "XIX"), [r"estratégia (?:formativa )?dual"]),
    ((2, "XX"), [r"habilitações profissionais técnicas", r"habilitação profissional técnica"]),
    ((2, "XXI"), [r"itinerários? formativos? profissiona(?:l|is)"]),
    ((2, "XXII"), [r"perfis profissionais de conclusão", r"perfil profissional de conclusão"]),
    ((2, "XXIII"), [r"práticas? profissiona(?:l|is) supervisionadas?"]),
    ((2, "XXIV"), [r"Projeto Pedagógico de Certificação Profissional", r"PPCP"]),
    ((2, "XXV"), [r"Projetos? Pedagógicos? de Cursos?", r"PPC"]),
    ((2, "XXVI"), [r"Projeto Político-Pedagógico", r"PPP"]),
    ((2, "XXVII"), [r"reconhecimento de saberes(?: profissionais)?"]),
    ((2, "XXIX"), [r"verticalização"]),
    ((48, "I"), [r"educação a distância"]),
    ((48, "II"), [r"atividades? presencia(?:l|is)"]),
    ((48, "III"), [r"atividades? síncronas?"]),
    ((48, "IV"), [r"(?:atividades? )?síncronas? mediadas?"]),
    ((48, "V"), [r"atividades? assíncronas?"]),
    ((48, "VI"), [r"Polo de Educação a Distância", r"Polos? EaD"]),
    ((48, "VII"), [r"mediador(?:es)? pedagógicos?"]),
    ((48, "VIII"), [r"educação mediada por tecnologia"]),
]


class ItemComparacao(BaseModel):
    termo: str = Field(min_length=3)
    base: str = Field(min_length=5)
    ancora_leitor: str = Field(pattern=r"^art-\d+(?:-[a-z0-9-]+)?$")
    escopo: str = Field(min_length=10)
    para_que_serve: str = Field(min_length=20)


class ComparacaoDidatica(BaseModel):
    id: str = Field(pattern=r"^[a-z0-9-]+$")
    titulo: str = Field(min_length=5)
    subtitulo: str = Field(min_length=10)
    fundamento: str = Field(min_length=10)
    sintese: str = Field(min_length=25)
    itens: list[ItemComparacao] = Field(min_length=2, max_length=4)


class ComparacoesGlossario(BaseModel):
    norma_id: Literal["resolucao-cne-cp-2-2026"]
    aviso: str = Field(min_length=20)
    comparacoes: list[ComparacaoDidatica] = Field(min_length=4)

    @model_validator(mode="after")
    def validar_ids(self):
        ids = [c.id for c in self.comparacoes]
        if len(ids) != len(set(ids)):
            raise ValueError(f"IDs de comparações duplicados: {ids}")
        return self


def _letra_inicial(termo: str) -> str:
    limpo = unicodedata.normalize("NFKD", termo.strip()).encode("ascii", "ignore").decode()
    for ch in limpo:
        if ch.isalpha():
            return ch.upper()
    return "#"


def _resumo_tooltip(definicao: str, limite: int = 165) -> str:
    texto = definicao.rstrip(" ;.").strip()
    if len(texto) <= limite:
        return texto + "."
    corte = texto[:limite].rsplit(" ", 1)[0]
    return corte + "…"


def montar_glossario(
    norma_leitor: dict,
    caminho_comparacoes: Path = CAMINHO_COMPARACOES_PADRAO,
) -> dict:
    bruto_comp = json.loads(caminho_comparacoes.read_text(encoding="utf-8"))
    comp_validado = ComparacoesGlossario.model_validate(bruto_comp, strict=True).model_dump()

    ancoras_validas: set[str] = set()
    for art in norma_leitor["artigos"]:
        ancoras_validas.add(art["ancora"])
        for bloco in art["blocos"]:
            if bloco.get("ancora"):
                ancoras_validas.add(bloco["ancora"])

    for comp in comp_validado["comparacoes"]:
        for item in comp["itens"]:
            if item["ancora_leitor"] not in ancoras_validas:
                raise ValueError(f"Âncora inexistente na comparação {comp['id']}: {item['ancora_leitor']}")

    verbetes = []
    por_chave: dict[tuple[int, str], dict] = {}
    for brutos in (norma_leitor["verbetes_art_2"], norma_leitor["verbetes_art_48"]):
        for v in brutos:
            origem = v["origem_artigo"]
            inciso = v["inciso"]
            vid = f"verbete-art{origem}-{inciso.lower()}"
            ancora_origem = f"art-{origem}-inc-{inciso.lower()}"
            if ancora_origem not in ancoras_validas:
                raise ValueError(f"Âncora de origem inexistente no leitor: {ancora_origem}")

            origem_rotulo = (
                f"Art. 2º, inc. {inciso}" if origem == 2 else f"Art. 48, inc. {inciso}"
            )
            re_exato = re.compile(rf"(?<!\w){re.escape(v['termo'])}(?!\w)", re.IGNORECASE)
            re_prox = [
                re.compile(padrao, re.IGNORECASE)
                for padrao in EXPRESSOES_PROXIMAS.get((origem, inciso), [])
            ]

            ocorrencias_exatas = []
            ocorrencias_proximas = []
            for art in norma_leitor["artigos"]:
                blocos_busca = [
                    b["texto"]
                    for b in art["blocos"]
                    if not (
                        art["numero"] == origem
                        and b["tipo"] == "inciso"
                        and b["rotulo"] == inciso
                    )
                ]
                corpo = "\n".join(blocos_busca)
                ref = {
                    "numero": art["numero"],
                    "rotulo": art["rotulo"].rstrip("."),
                    "ancora": art["ancora"],
                }
                if re_exato.search(corpo):
                    ocorrencias_exatas.append(ref)
                elif any(rp.search(corpo) for rp in re_prox):
                    ocorrencias_proximas.append(ref)

            item_v = {
                "id": vid,
                "origem_artigo": origem,
                "origem_rotulo": origem_rotulo,
                "ancora_origem": ancora_origem,
                "inciso": inciso,
                "termo": v["termo"],
                "letra": _letra_inicial(v["termo"]),
                "definicao": v["definicao"],
                "texto_integral": v["texto_integral"],
                "pagina_inicial": v["pagina_inicial"],
                "pagina_final": v["pagina_final"],
                "tooltip": f"{origem_rotulo} — {_resumo_tooltip(v['definicao'])}",
                "ocorrencias_exatas": ocorrencias_exatas,
                "ocorrencias_proximas": ocorrencias_proximas,
                "total_ocorrencias": len(ocorrencias_exatas) + len(ocorrencias_proximas),
            }
            verbetes.append(item_v)
            por_chave[(origem, inciso)] = item_v

    letras = sorted({v["letra"] for v in verbetes})
    return {
        "verbetes": verbetes,
        "verbetes_art_2": [v for v in verbetes if v["origem_artigo"] == 2],
        "verbetes_art_48": [v for v in verbetes if v["origem_artigo"] == 48],
        "por_chave": por_chave,
        "letras": letras,
        "comparacoes": comp_validado["comparacoes"],
        "aviso_comparacoes": comp_validado["aviso"],
    }


def preparar_destacador_inline(glossario: dict, url_glossario: str = "glossario/index.html"):
    por_chave = glossario["por_chave"]
    candidatos: list[tuple[int, str, re.Pattern, dict]] = []
    for chave, expressoes in PADROES_DESTAQUE_INLINE:
        verbete = por_chave[chave]
        for expr in expressoes:
            sensivel_caixa = expr.isupper()
            flags = 0 if sensivel_caixa else re.IGNORECASE
            padrao = re.compile(rf"(?<!\w)({expr})(?!\w)", flags)
            candidatos.append((len(expr), expr, padrao, verbete))
    # Prioriza expressões mais longas para não fragmentar termos compostos (ex.: Polo EaD vs EaD).
    candidatos.sort(key=lambda item: item[0], reverse=True)

    def anotar_bloco(texto: str, numero_artigo: int, tipo_bloco: str, rotulo_bloco: str) -> Markup:
        inicio_util = 0
        proprio_verbete = None
        if numero_artigo in (2, 48) and tipo_bloco == "inciso" and ": " in texto:
            inicio_util = texto.index(": ") + 2
            proprio_verbete = (numero_artigo, rotulo_bloco)

        intervalos: list[tuple[int, int, dict]] = []
        verbetes_usados: set[str] = set()
        for _, _, padrao, verbete in candidatos:
            if (verbete["origem_artigo"], verbete["inciso"]) == proprio_verbete:
                continue
            if verbete["id"] in verbetes_usados:
                continue
            for m in padrao.finditer(texto, pos=inicio_util):
                ini, fim = m.span(1)
                if any(not (fim <= a or ini >= b) for a, b, _ in intervalos):
                    continue
                intervalos.append((ini, fim, verbete))
                verbetes_usados.add(verbete["id"])
                break

        if not intervalos:
            return escape(texto)

        intervalos.sort(key=lambda item: item[0])
        partes: list[str] = []
        cursor = 0
        for ini, fim, verbete in intervalos:
            if ini > cursor:
                partes.append(str(escape(texto[cursor:ini])))
            trecho = escape(texto[ini:fim])
            href = escape(f"{url_glossario}#{verbete['id']}")
            titulo = escape(verbete["tooltip"])
            vid = escape(verbete["id"])
            partes.append(
                f'<a class="termo-definido" href="{href}" title="{titulo}" data-verbete="{vid}">{trecho}</a>'
            )
            cursor = fim
        if cursor < len(texto):
            partes.append(str(escape(texto[cursor:])))
        return Markup("".join(partes))

    return anotar_bloco

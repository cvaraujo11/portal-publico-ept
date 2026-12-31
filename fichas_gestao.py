"""Valida e enriquece as 10 fichas didáticas de gestão escolar com páginas físicas conferidas na Resolução 2/2026."""

import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, PositiveInt, model_validator

TemaGestao = Literal[
    "PPC/PPP",
    "formatos de oferta",
    "carga horária",
    "estágio/prática",
    "avaliação",
    "certificação",
    "docência",
    "dados/LGPD",
    "transição",
    "itinerários e inclusão",
]

BASE = Path(__file__).resolve().parent
CAMINHO_FICHAS_PADRAO = BASE / "conteudo" / "normas" / "resolucao-cne-cp-2-2026-fichas.json"


class ReferenciaFicha(BaseModel):
    artigo: PositiveInt = Field(le=75)
    ancora: str = Field(pattern=r"^art-\d+(?:-[a-z0-9-]+)?$")
    rotulo: str = Field(min_length=5)


class FichaDidaticaGestao(BaseModel):
    ordem: PositiveInt = Field(le=12)
    id: str = Field(pattern=r"^[a-z0-9-]+$")
    titulo: str = Field(min_length=10)
    tema: TemaGestao
    resumo: str = Field(min_length=30)
    referencias: list[ReferenciaFicha] = Field(min_length=1)
    regras_chave: list[str] = Field(min_length=3, max_length=5)
    atencao_gestao: list[str] = Field(min_length=1, max_length=4)


class ConjuntoFichasGestao(BaseModel):
    norma_id: Literal["resolucao-cne-cp-2-2026"]
    nota_curadoria: str = Field(min_length=25)
    fichas: list[FichaDidaticaGestao] = Field(min_length=8, max_length=10)

    @model_validator(mode="after")
    def validar_sequencia(self):
        ordens = [f.ordem for f in self.fichas]
        if ordens != list(range(1, len(self.fichas) + 1)):
            raise ValueError(f"Ordens das fichas devem ser sequenciais 1..N: {ordens}")
        ids = [f.id for f in self.fichas]
        if len(ids) != len(set(ids)):
            raise ValueError(f"IDs de fichas duplicados: {ids}")
        return self


def _rotulo_paginas(ini: int, fim: int) -> str:
    return f"p. {ini}" if ini == fim else f"pp. {ini}–{fim}"


def carregar_fichas_gestao(
    norma_leitor: dict,
    caminho_fichas: Path = CAMINHO_FICHAS_PADRAO,
) -> dict:
    bruto = json.loads(caminho_fichas.read_text(encoding="utf-8"))
    validado = ConjuntoFichasGestao.model_validate(bruto, strict=True).model_dump()

    por_artigo = {art["numero"]: art for art in norma_leitor["artigos"]}
    ancoras_blocos: dict[str, tuple[int, int, int]] = {}
    for art in norma_leitor["artigos"]:
        ancoras_blocos[art["ancora"]] = (art["numero"], art["pagina_inicial"], art["pagina_final"])
        for b in art["blocos"]:
            if b.get("ancora"):
                ancoras_blocos[b["ancora"]] = (art["numero"], b["pagina_inicial"], b["pagina_final"])

    fichas_enriquecidas = []
    for ficha in validado["fichas"]:
        refs = []
        pags_ficha = []
        for ref in ficha["referencias"]:
            anc = ref["ancora"]
            if anc not in ancoras_blocos:
                raise ValueError(f"Âncora {anc!r} inexistente no leitor (ficha {ficha['id']})")
            art_num, p_ini, p_fim = ancoras_blocos[anc]
            if art_num != ref["artigo"]:
                raise ValueError(
                    f"Âncora {anc!r} pertence ao art. {art_num}, não ao art. {ref['artigo']} (ficha {ficha['id']})"
                )
            # Se o rótulo cita intervalo de artigos (ex.: Arts. 55–63), amplia a faixa física até o último artigo citado.
            art_base = por_artigo[art_num]
            p_ini_real = min(p_ini, art_base["pagina_inicial"])
            p_fim_real = max(p_fim, art_base["pagina_final"])
            pags_ficha.extend([p_ini_real, p_fim_real])
            refs.append(
                {
                    **ref,
                    "pagina_inicial": p_ini_real,
                    "pagina_final": p_fim_real,
                    "pagina_rotulo": _rotulo_paginas(p_ini_real, p_fim_real),
                }
            )
        fichas_enriquecidas.append(
            {
                **ficha,
                "referencias": refs,
                "paginas_resumo": _rotulo_paginas(min(pags_ficha), max(pags_ficha)),
            }
        )

    return {
        "nota_curadoria": validado["nota_curadoria"],
        "fichas": fichas_enriquecidas,
    }

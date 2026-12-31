"""Oferta prevista por executor em um único quadro estadual de 2027."""

import json
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, NonNegativeInt, PositiveInt, TypeAdapter, model_validator


class Registro(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True, str_min_length=1)


class Medida(Registro):
    valor: NonNegativeInt | None
    motivo: str | None = None
    calculo: str | None = None
    inferido: bool = False

    @model_validator(mode="after")
    def conferir(self):
        if (self.valor is None) != bool(self.motivo):
            raise ValueError("Informe motivo somente para valor ausente")
        if self.inferido and not self.calculo:
            raise ValueError("Explique a inferência em calculo")
        return self


class Turmas(Medida):
    unidade: Literal["turmas"]


class Matriculas(Medida):
    unidade: Literal["novas matrículas"]


class Oferta(Registro):
    turmas: Turmas
    matriculas: Matriculas


class Parcela(Oferta):
    original: str
    executor: str | None
    vinculo: Literal["direta", "indireta", "parcerias agregadas"]
    condicao: str | None = None

    @model_validator(mode="after")
    def conferir(self):
        if (self.executor is None) != (self.vinculo == "parcerias agregadas"):
            raise ValueError("Somente parcerias agregadas admitem executor sem identificação")
        return self


class Quadro(Registro):
    uf: str = Field(pattern="^[A-Z]{2}$")
    exercicio: Literal[2027]
    quadro: str
    pagina: PositiveInt
    territorio: str
    situacao: Literal["prevista"]
    condicao: str | None = None
    cobertura: Literal["completa", "parcial"]
    totais: Oferta
    parcelas: list[Parcela] = Field(min_length=1)

    @model_validator(mode="after")
    def conferir(self):
        for campo in ("original", "executor"):
            nomes = [(getattr(p, campo) or "").casefold() for p in self.parcelas]
            if len(nomes) != len(set(nomes)):
                raise ValueError("Parcela duplicada")
        vinculos = {p.vinculo for p in self.parcelas}
        if {"indireta", "parcerias agregadas"} <= vinculos:
            raise ValueError("Não somar o agregado aos seus parceiros")
        for campo in ("turmas", "matriculas"):
            total = getattr(self.totais, campo).valor
            valores = [getattr(p, campo).valor for p in self.parcelas]
            soma = sum(v for v in valores if v is not None)
            if total is not None and (
                soma > total or (self.cobertura == "completa" and None not in valores and soma != total)
            ):
                raise ValueError(f"Soma divergente de {campo}")
        return self


class QuadroPublico(Quadro):
    documento: str
    sha256: str = Field(pattern="^[a-f0-9]{64}$")
    recorte: str


def conferir_rn(quadro, plano):
    indicadores = plano["indicadores"]
    if quadro.pagina != 14 or quadro.cobertura != "completa":
        raise ValueError("Revisar a referência do RN")
    for medida, campo in ((quadro.totais.turmas, "turmas"), (quadro.totais.matriculas, "expansao")):
        if medida.valor != indicadores[campo]["valor"] or quadro.pagina not in indicadores[campo]["paginas"]:
            raise ValueError(f"Divergência com indicadores do RN em {campo}")
    por_tipo = {p.vinculo: p for p in quadro.parcelas}
    if (
        len(quadro.parcelas) != 2
        or por_tipo.keys() != {"direta", "indireta"}
        or not por_tipo["indireta"].condicao
    ):
        raise ValueError("Revisar os executores e a condição da parceria no RN")
    # A tabela de escolas já inclui o IMD. A lista de cursos é independente.
    escolas = [r for r in plano["detalhes"]["ofertas"] if r["escola"]]
    diretas = []
    indiretas = []
    for linha in escolas:
        if linha["escola"].startswith("IMD/UFRN —"):
            indiretas.append(linha)
        else:
            diretas.append(linha)
    plano["alcance_direto"] = {
        "escolas": len({(r["municipio"], r["escola"]) for r in diretas}),
        "municipios": len({r["municipio"] for r in diretas}),
    }
    for tipo, campo, linhas in (("direta", "direta", diretas), ("indireta", "parcerias", indiretas)):
        valor = por_tipo[tipo].matriculas.valor
        subtotal = sum(r["vagas_ou_matriculas"] for r in linhas)
        if valor != indicadores[campo]["valor"] or valor != subtotal:
            raise ValueError(f"Divergência entre executores, indicadores e escolas do RN em {campo}")


def incluir_executores(planos, caminho):
    quadros = TypeAdapter(list[Quadro]).validate_json(caminho.read_bytes())
    por_uf = {plano["uf"]: plano for plano in planos}
    for quadro in quadros:
        plano = por_uf.pop(quadro.uf, None)
        if not plano or str(quadro.exercicio) != plano["periodo"] or quadro.territorio != plano["estado"]:
            raise ValueError("Quadro estadual sem plano correspondente ou duplicado")
        fontes = {f["pagina"]: f["imagem"] for f in plano["fontes_indicadores"]}
        if quadro.pagina not in fontes:
            raise ValueError("Falta recorte revisado para o quadro")
        if quadro.uf == "RN":
            conferir_rn(quadro, plano)
        plano["executores"] = QuadroPublico(
            **quadro.model_dump(),
            documento=plano["arquivo"],
            sha256=plano["sha256"],
            recorte=fontes[quadro.pagina],
        ).model_dump()


def esquema_executores(planos):
    esquema = QuadroPublico.model_json_schema()
    esquema["description"] = (
        "Objeto opcional planos[].executores. Um quadro por UF, sem somar quadros distintos."
    )
    esquema["examples"] = [p["executores"] for p in planos if p["uf"] == "RN"]
    esquema["$defs"]["Parcela"]["examples"] = [
        {
            "original": "Parceiros (exemplo fictício)",
            "executor": None,
            "vinculo": "parcerias agregadas",
            "turmas": {"unidade": "turmas", "valor": None, "motivo": "Sem discriminação de turmas"},
            "matriculas": {"unidade": "novas matrículas", "valor": 100},
        }
    ]
    return json.dumps(esquema, ensure_ascii=False, indent=2)


def series_executores(quadro):
    for campo in ("turmas", "matriculas"):
        total = quadro["totais"][campo]
        linhas = quadro["parcelas"]
        mostrar = (
            quadro["cobertura"] == "completa"
            and bool(total["valor"])
            and all(p["executor"] and p[campo]["valor"] is not None for p in linhas)
        )
        itens = []
        for p in linhas:
            medida = p[campo]
            percentual = 100 * medida["valor"] / total["valor"] if mostrar else None
            itens.append(
                dict(
                    executor=p["executor"] or "Parcerias agregadas",
                    vinculo=p["vinculo"],
                    medida=medida,
                    percentual=percentual,
                    participacao=f"{percentual:.1f}%".replace(".", ",") if mostrar else None,
                )
            )
        yield dict(campo=campo, total=total, itens=itens, mostrar=mostrar)

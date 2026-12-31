"""Estudos de caso estáticos com percursos documentais por escola."""

import re
from datetime import date, datetime
from typing import Literal
from urllib.parse import urlsplit

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from checar_pii import verificar_texto

PESQUISA_RN = (
    "https://sei.rn.gov.br/sei/modulos/pesquisa/md_pesq_processo_pesquisar.php"
    "?acao_externa=protocolo_pesquisar&acao_origem_externa=protocolo_pesquisar&id_orgao_acesso_externo=0"
)
SLUG = r"^[a-z0-9]+(-[a-z0-9]+)*$"


def data_completa(texto):
    if not re.fullmatch(r"\d{2}/\d{2}/\d{4}", texto):
        raise ValueError("Use dd/mm/aaaa")
    return datetime.strptime(texto, "%d/%m/%Y").date()


def periodo(texto):
    if re.fullmatch(r"\d{4}", texto):
        return date(int(texto), 1, 1), date(int(texto), 12, 31)
    dia = data_completa(texto)
    return dia, dia


def intervalos(datas):
    """Datas parciais limitam a ordem possível, sem aproximar durações."""
    anteriores = date.min
    dias = []
    for texto in datas:
        inicio, fim = periodo(texto)
        if fim < anteriores:
            raise ValueError("Datas fora de ordem no percurso")
        anteriores = max(anteriores, inicio)
        dias.append(inicio if inicio == fim else None)

    def diferenca(a, b):
        return (a - b).days if a and b else None

    return [(diferenca(d, dias[0]), diferenca(d, dias[i - 1]) if i else None) for i, d in enumerate(dias)]


class Registro(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True, str_min_length=1)


class Consulta(Registro):
    sistema: str
    orgao: str
    processo: str
    verificada: str
    modo: Literal["pesquisa", "permanente", "indisponível"]
    url: str | None = None
    instrucoes: str
    limite: str

    @model_validator(mode="after")
    def validar(self):
        data_completa(self.verificada)
        if self.modo == "indisponível":
            if self.url is not None:
                raise ValueError("Retire o link indisponível")
            return self
        if not self.url:
            raise ValueError("Informe a referência oficial")
        if self.url == PESQUISA_RN and self.modo == "pesquisa":
            return self
        u = urlsplit(self.url)
        if (
            u.scheme != "https"
            or not u.netloc.endswith(".gov.br")
            or u.netloc != u.hostname
            or u.query
            or u.fragment
            or not re.fullmatch(r"/[a-zA-Z0-9./_-]*", u.path)
        ):
            raise ValueError("Use endereço oficial estável, sem credenciais ou parâmetros de sessão")
        return self


class Ato(Registro):
    id: str = Field(pattern=SLUG)
    data: str
    ator: str
    acao: str
    detalhe: str
    referencia: str
    documento: str | None = Field(default=None, pattern=r"^[0-9]+$")
    destinos: list[str] = Field(default_factory=list)
    marco: Literal["habilitacao"] | None = None

    @model_validator(mode="after")
    def evidencia(self):
        if not self.documento and not (
            self.referencia.startswith("Andamento") and self.data in self.referencia
        ):
            raise ValueError("Identifique o documento ou o andamento datado")
        return self


class Escola(Registro):
    id: str = Field(pattern=SLUG)
    nome: str
    municipio: str
    curso: str
    percurso: list[str] = Field(min_length=1)
    leitura: str
    lacuna: str


class Caso(Registro):
    uf: str = Field(pattern=r"^[A-Z]{2}$")
    titulo: str
    pergunta: str
    revisao: str
    consulta: Consulta
    atores: dict[str, str]
    escolas: list[Escola] = Field(min_length=1)
    atos: list[Ato] = Field(min_length=1)

    @field_validator("atos", "escolas")
    @classmethod
    def unicos(cls, itens):
        if len({i.id for i in itens}) != len(itens):
            raise ValueError("ID duplicado")
        return itens

    @model_validator(mode="after")
    def validar(self):
        revisao = data_completa(self.revisao)
        if data_completa(self.consulta.verificada) > revisao:
            raise ValueError("Consulta posterior à revisão")
        atos = {a.id: a for a in self.atos}
        usados = set()
        for ato in self.atos:
            if periodo(ato.data)[0] > revisao or not {ato.ator, *ato.destinos} <= self.atores.keys():
                raise ValueError(f"Data ou ator inválido em {ato.id}")
        for escola in self.escolas:
            ids = set(escola.percurso)
            if len(ids) != len(escola.percurso) or not ids <= atos.keys():
                raise ValueError("Ato repetido ou relação inexistente")
            intervalos([atos[i].data for i in escola.percurso])
            if sum(atos[i].marco == "habilitacao" for i in ids) > 1:
                raise ValueError("Habilitação ambígua")
            usados.update(ids)
        if usados != atos.keys():
            raise ValueError("Ato sem vínculo com uma escola")
        return self

    def percursos(self):
        atos = {a.id: a for a in self.atos}
        for escola in self.escolas:
            caminho = [atos[i] for i in escola.percurso]
            tempos = intervalos([a.data for a in caminho])
            etapas = [dict(ato=a, dia=d, intervalo=i) for a, (d, i) in zip(caminho, tempos, strict=True)]
            marco = next((e for e in etapas if e["ato"].marco), None)
            yield dict(escola=escola, etapas=etapas, marco=marco)


def gerar_casos(origem, destino, ambiente, estados, site, autor):
    modelo = ambiente.get_template("caso.html.j2")
    links = {}
    for arq in sorted(origem.glob("*/*.yaml")):
        texto = arq.read_text(encoding="utf-8")
        if verificar_texto(texto, arq.name):
            raise ValueError(f"Revisar dados pessoais em {arq.name}")
        caso = Caso.model_validate(yaml.safe_load(texto))
        if caso.uf not in estados or arq.parent.name != caso.uf.lower() or not re.fullmatch(SLUG, arq.stem):
            raise ValueError(f"Caminho de caso inválido: {arq.name}")
        secao = f"estados/{arq.parent.name}/casos"
        pasta = destino / secao / arq.stem
        pasta.mkdir(parents=True)
        url = f"{site}/{secao}/{arq.stem}/"
        abnt = (
            f"{autor}. {caso.titulo}. Observatório EPT, {caso.revisao}. "
            f"Disponível em: {url}. Acesso em: {date.today():%d/%m/%Y}."
        )
        percursos = list(caso.percursos())
        html = modelo.render(
            caso=caso,
            percursos=percursos,
            estado=estados[caso.uf],
            abnt=abnt,
            local=False,
            base="../../../../",
            secao="estados",
            titulo_pagina=f"{caso.titulo} · {caso.uf}",
            descricao_pagina=caso.pergunta,
            url_canonica=url,
            og_tipo="article",
        )
        (pasta / "index.html").write_text(html, encoding="utf-8")
        links.setdefault(caso.uf, []).append(
            dict(
                secao=secao,
                slug=arq.stem,
                titulo=caso.titulo,
                data_br=caso.revisao,
                percursos=percursos,
                consulta=caso.consulta,
            )
        )
    return links

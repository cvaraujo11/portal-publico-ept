"""Gera a edição pública com recortes e uma prévia local com links para os originais."""

import csv
import json
import os
import re
from datetime import datetime
from hashlib import sha256
from pathlib import Path
from typing import Literal

import pypdfium2 as pdf
import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined
from pydantic import BaseModel, Field, NonNegativeInt, PositiveInt, model_validator

BASE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("EPT_DIR", BASE.parent / "ept"))
ESTADOS = dict(
    AC="Acre",
    AL="Alagoas",
    AM="Amazonas",
    AP="Amapá",
    BA="Bahia",
    CE="Ceará",
    ES="Espírito Santo",
    GO="Goiás",
    MG="Minas Gerais",
    PB="Paraíba",
    PE="Pernambuco",
    RJ="Rio de Janeiro",
    RN="Rio Grande do Norte",
    RO="Rondônia",
    RR="Roraima",
    RS="Rio Grande do Sul",
    SE="Sergipe",
    SP="São Paulo",
    TO="Tocantins",
)


def ler(nome):
    with (BASE / nome).open(encoding="utf-8", newline="") as arquivo:
        return list(csv.DictReader(arquivo))


def eventos():
    fontes = {}
    for caminho in (ROOT / "src/panorama/estados").glob("*/fontes.yaml"):
        for fonte in yaml.safe_load(caminho.read_text())["fontes"]:
            fontes[caminho.parent.name.upper(), fonte["id"]] = fonte
    itens = ler("eventos.csv")
    for item in itens:
        if item["etapa"] != "Edital":
            raise ValueError("A linha do tempo aceita somente editais de abertura.")
        fonte = fontes[item["uf"], item["fonte"]]
        item.update(url=fonte["url"], titulo=fonte["titulo"], estado=ESTADOS[item["uf"]])
        item["ano"] = item["data"][-4:]
        if not item["url"].startswith(("http://", "https://")):
            raise ValueError(item["url"])

    def ordem(item):
        data = item["data"]
        return (
            int(item["ano"]),
            datetime.strptime(data, "%d/%m/%Y").timetuple().tm_yday if len(data) != 4 else 0,
        )

    return sorted(itens, key=ordem, reverse=True)


CORTES = {
    ("AP", 19): (0, 0, 46, 0),
    ("AP", 30): (0, 0, 46, 0),
    ("AC", 16): (0, 85, 0, 0),
    ("AC", 39): (0, 85, 0, 0),
    ("RO", 3): (0, 55, 0, 0),
    ("RO", 4): (0, 55, 0, 0),
    ("MG", 3): (0, 0, 0, 240),
    ("AM", 3): (0, 90, 0, 0),
    ("PB", 7): (125, 445, 128, 185),
    ("PB", 9): (125, 185, 128, 290),
    ("SP", 7): (0, 24, 0, 0),
    ("SP", 9): (0, 24, 0, 0),
    ("SP", 10): (0, 24, 0, 0),
    ("SP", 14): (0, 24, 0, 0),
    ("SP", 23): (0, 24, 0, 0),
}


class Medida(BaseModel):
    valor: NonNegativeInt | None
    unidade: Literal["matrículas ou vagas", "turmas", "centavos de real"]
    paginas: list[PositiveInt] = Field(min_length=1)
    motivo: str | None
    calculo: str | None
    inferido: bool = False

    @model_validator(mode="after")
    def validar(self):
        if (self.valor is None) != bool(self.motivo):
            raise ValueError("Uma medida ausente exige motivo")
        return self


class Comparacao(BaseModel):
    expansao: Medida
    direta: Medida
    parcerias: Medida
    turmas: Medida
    recursos_ept: Medida
    natureza: Literal["Piso", "Orçamento", "Programação", "Destinação", "Aplicação prevista"]
    nota: str = Field(min_length=1)

    @model_validator(mode="after")
    def conferir(self):
        partes = [self.direta.valor, self.parcerias.valor]
        if (
            any(v is not None for v in partes)
            and sum(v for v in partes if v is not None) != self.expansao.valor
        ):
            raise ValueError("A composição da oferta não fecha com a expansão")
        return self


def indicadores():
    registros = {}
    with (BASE / "indicadores.csv").open(encoding="utf-8", newline="") as arquivo:
        for linha in csv.DictReader(arquivo, delimiter=";"):
            uf = linha["uf"]
            if uf in registros:
                raise ValueError(f"UF duplicada: {uf}")
            medidas = {}
            for chave in ("expansao", "direta", "parcerias", "turmas", "centavos"):
                financeiro = chave == "centavos"
                paginas = linha["paginas_financas" if financeiro else "paginas_oferta"]
                motivo = linha["motivo_turmas" if chave == "turmas" else "motivo_rede"]
                expressao = linha[chave]
                parcelas = [int(n) for n in expressao.split("+")] if expressao else []
                unidade = "turmas" if chave == "turmas" else "matrículas ou vagas"
                medidas["recursos_ept" if financeiro else chave] = Medida(
                    valor=sum(parcelas) if parcelas else None,
                    unidade="centavos de real" if financeiro else unidade,
                    paginas=[int(n) for n in paginas.split(",")],
                    motivo=None if parcelas else motivo,
                    calculo=expressao if len(parcelas) > 1 else None,
                )
            registros[uf] = Comparacao(**medidas, natureza=linha["natureza"], nota=linha["nota"]).model_dump()
    return registros


def recortes(doc, uf, dados, destino):
    paginas = sorted({n for m in dados.values() if isinstance(m, dict) for n in m["paginas"]})
    fontes = []
    for n in paginas:
        nome = f"fonte-{uf.lower()}-2027-p{n}.webp"
        imagem = doc[n - 1].render(scale=2, crop=CORTES.get((uf, n), (0, 0, 0, 0))).to_pil()
        if uf == "PE" and n == 43:
            imagem = imagem.rotate(-90, expand=True)
        imagem.save(destino / nome, quality=91)
        fontes.append({"pagina": n, "imagem": nome})
    return fontes


def numero(valor):
    return f"{valor:,}".replace(",", ".") if valor is not None else "—"


def reais(centavos):
    if centavos is None:
        return "—"
    return f"R$ {numero(centavos // 100)},{centavos % 100:02d}"


def planos(destino):
    metricas = indicadores()
    originais = json.loads((BASE / "originais.json").read_text())

    itens = ler("planos.csv")
    for item in itens:
        uf = item["uf"]
        if item["periodo"] != "2027":
            raise ValueError("O catálogo aceita apenas planos de aplicação de 2027.")
        nome = f"plano-de-aplicacao-{uf.lower()}-2027.pdf"
        caminho = BASE / "planos" / nome
        numero = int(item["pagina"])
        imagem = f"{caminho.stem}-p{numero}.webp"
        if sha256(caminho.read_bytes()).hexdigest() != originais[uf]:
            raise ValueError(f"PDF alterado em {uf}. Revise os números e recortes antes de publicar.")
        comparacao = metricas.pop(uf)
        with pdf.PdfDocument(caminho) as doc:
            item["indicadores"] = comparacao
            item["fontes_indicadores"] = recortes(doc, uf, comparacao, destino)
            pagina = doc[numero - 1]
            # Exclui a margem de autenticação do processo administrativo.
            recorte = (0, 105, 100, 0) if uf == "PB" else CORTES.get((uf, numero), (0, 0, 0, 0))
            largura, altura = pagina.get_size()
            texto = pagina.get_textpage().get_text_bounded(
                recorte[0], recorte[1], largura - recorte[2], altura - recorte[3]
            )
            if re.search(r"(?i)\bcpf\b|\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b", texto):
                raise ValueError(f"Revisar dados pessoais em {nome}")
            pagina.render(scale=2.4, crop=recorte).to_pil().save(destino / imagem, quality=89)
            item.update(
                arquivo=nome,
                imagem=imagem,
                paginas=len(doc),
                estado=ESTADOS[uf],
                tipo="Plano de aplicação",
                sha256=originais[uf],
            )
    if metricas:
        raise ValueError("Indicadores sem plano")
    return itens


class Oferta(BaseModel):
    municipio: str | None
    curso: str | None
    escola: str | None
    pagina: PositiveInt
    oferta: str | None
    motivo_eixo: str | None = None
    eixo_declarado: str | None = None
    vagas_ou_matriculas: NonNegativeInt | None = None


class Eixo(BaseModel):
    eixo: str
    uf: str
    pagina: PositiveInt
    inferido: bool


class Investimento(BaseModel):
    pagina: PositiveInt
    categoria: str
    acao: str
    centavos: NonNegativeInt | None
    meses: list[int] | None
    periodo: str | None
    motivo: str | None = None
    bimestres: list[int] | None = None
    motivo_meses: str | None = None

    @model_validator(mode="after")
    def validar(self):
        if self.bimestres is not None and (
            self.meses is not None or not set(self.bimestres) <= set(range(1, 7))
        ):
            raise ValueError("Periodicidade inválida")
        if self.meses is None:
            if not self.motivo_meses:
                raise ValueError("Explique a ausência de meses")
        elif (
            not self.meses
            or sorted(set(self.meses)) != self.meses
            or not set(self.meses) <= set(range(1, 13))
        ):
            raise ValueError("Meses inválidos")
        if self.centavos is None and not self.motivo:
            raise ValueError("Valor ausente sem motivo")
        return self


class Detalhes(BaseModel):
    nota: str
    ofertas: list[Oferta]
    eixos: dict[str, Eixo]
    investimentos: list[Investimento] = Field(min_length=1)


def detalhar(lista):
    dados = json.loads((BASE / "detalhamento.json").read_text())
    limites = {p["uf"]: p["paginas"] for p in lista}
    if set(dados) != set(limites):
        raise ValueError("Cobertura estadual divergente")
    for plano in lista:
        uf = plano["uf"]
        ficha = Detalhes.model_validate(dados[uf], strict=True)
        for linha in [*ficha.ofertas, *ficha.investimentos]:
            if linha.pagina > limites[uf]:
                raise ValueError(f"Página inexistente em {uf}")
        for oferta in ficha.ofertas:
            if oferta.curso and (oferta.curso in ficha.eixos) == bool(oferta.motivo_eixo):
                raise ValueError(f"Revisar eixo em {uf}: {oferta.curso}")
        for eixo in ficha.eixos.values():
            if eixo.pagina > limites[eixo.uf] or eixo.inferido != (eixo.uf != uf):
                raise ValueError(f"Referência inconsistente em {uf}")
        plano["detalhes"] = ficha.model_dump(exclude_unset=True)


def formas(destino):
    fichas = ler("formas.csv")
    if len(fichas) != 27 or len({f["uf"] for f in fichas}) != 27:
        raise ValueError("Informe uma ficha por UF")
    for ficha in fichas:
        if not all(ficha.values()):
            raise ValueError(f"Ficha incompleta em {ficha['uf']}")
        if ficha["uf"] == "RR":
            # Apenas o quadro de estratégias, sem as outras seções da página.
            with pdf.PdfDocument(BASE / "planos/plano-de-aplicacao-rr-2027.pdf") as doc:
                imagem = doc[53].render(scale=2, crop=(35, 92, 35, 466)).to_pil()
                imagem.save(destino / "fonte-rr-2027-p54.webp", quality=91)
        elif not ficha["url"].startswith("https://"):
            raise ValueError(f"Fonte inválida em {ficha['uf']}")
    return sorted(fichas, key=lambda f: f["estado"])


def gerar():
    destino = BASE / "publico"
    destino.mkdir(exist_ok=True)
    ambiente = Environment(loader=FileSystemLoader(BASE), autoescape=True, undefined=StrictUndefined)
    ambiente.filters.update(numero=numero, reais=reais)
    modelo = ambiente.get_template("index.html.j2")
    dados = {"eventos": eventos(), "planos": planos(destino)}
    detalhar(dados["planos"])
    dados["formas"] = formas(destino)
    for local in (False, True):
        pasta = BASE if local else destino
        (pasta / "index.html").write_text(modelo.render(**dados, local=local), encoding="utf-8")
    (destino / "detalhes.schema.json").write_text(
        json.dumps(Detalhes.model_json_schema(), ensure_ascii=False, indent=2), encoding="utf-8"
    )
    esquema = Comparacao.model_json_schema()
    esquema["$schema"] = "https://json-schema.org/draft/2020-12/schema"
    esquema["description"] = "Objeto planos[].indicadores do Observatório EPT, exercício 2027."
    (destino / "indicadores.schema.json").write_text(
        json.dumps(esquema, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (destino / "dados.json").write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    gerar()

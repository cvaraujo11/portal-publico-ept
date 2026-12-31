"""Gera a edição pública com recortes e uma prévia local com links para os originais."""

import csv
import json
import os
import re
import shutil
import tempfile
import unicodedata
from datetime import date, datetime, timedelta, timezone
from email.utils import format_datetime
from hashlib import sha256
from pathlib import Path
from typing import Literal
from urllib.parse import urlparse
from xml.etree import ElementTree as ET

import pypdfium2 as pdf
import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined
from markdown_it import MarkdownIt
from pydantic import BaseModel, Field, NonNegativeInt, PositiveInt, model_validator

from casos import gerar_casos
from executores import esquema_executores, incluir_executores, series_executores

BASE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("EPT_DIR", BASE.parent / "ept"))
SITE = "https://portalept.terrasolta.eco.br"
AUTOR = "Cláudio Vinícius Araújo de Souza"
ABNT_AUTOR = "SOUZA, Cláudio Vinícius Araújo de"
FUSO_BR = timezone(timedelta(hours=-3))
SECOES = {
    "noticias": (
        "Notícias",
        "Notícia",
        "notícia",
        "Atualizações do portal, do acervo e da política educacional.",
    ),
    "materias": (
        "Matérias",
        "Matéria",
        "matéria",
        "Análises e explicações em profundidade sobre EPT, normas e dados estaduais.",
    ),
}
CHAVES_FRONTMATTER = ("titulo", "data", "tipo", "resumo", "fontes", "tags")
REGIOES = {
    "Norte": "AC AP AM PA RO RR TO".split(),
    "Nordeste": "AL BA CE MA PB PE PI RN SE".split(),
    "Centro-Oeste": "DF GO MT MS".split(),
    "Sudeste": "ES MG RJ SP".split(),
    "Sul": "PR RS SC".split(),
}


def ler(nome):
    with (BASE / nome).open(encoding="utf-8", newline="") as arquivo:
        return list(csv.DictReader(arquivo))


def cadastro_estados(linhas):
    regioes = {uf: regiao for regiao, ufs in REGIOES.items() for uf in ufs}
    cadastro = {}
    for item in linhas:
        uf = item["uf"]
        if uf not in regioes or uf in cadastro or not item["estado"].strip():
            raise ValueError(f"UF inválida ou duplicada no cadastro: {uf}")
        datetime.strptime(item["revisao"], "%d/%m/%Y")
        cadastro[uf] = dict(item, regiao=regioes[uf])
    if cadastro.keys() != regioes.keys():
        raise ValueError("O cadastro deve conter as 27 UFs")
    return cadastro


CADASTRO = cadastro_estados(ler("estados.csv"))
ESTADOS = {uf: item["estado"] for uf, item in CADASTRO.items()}


def eventos():
    fontes = {}
    locais = yaml.safe_load((BASE / "fontes_eventos.yaml").read_text(encoding="utf-8"))["fontes"]
    for fonte in locais:
        fontes[fonte["uf"], fonte["id"]] = fonte
    externas = ROOT / "src/panorama/estados"
    if externas.is_dir():
        for caminho in externas.glob("*/fontes.yaml"):
            for fonte in yaml.safe_load(caminho.read_text(encoding="utf-8"))["fontes"]:
                fontes[caminho.parent.name.upper(), fonte["id"]] = fonte
    itens = ler("eventos.csv")
    for item in itens:
        if item["etapa"] != "Edital":
            raise ValueError("A linha do tempo aceita somente editais de abertura.")
        chave = (item["uf"], item["fonte"])
        if chave not in fontes:
            raise ValueError(f"Fonte não cadastrada em fontes_eventos.yaml: {chave}")
        fonte = fontes[chave]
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


def reais_compacto(centavos):
    if centavos is None:
        return "—"
    valor = centavos / 100
    for divisor, sufixo in ((1_000_000_000, "bi"), (1_000_000, "mi")):
        if abs(valor) >= divisor:
            texto = f"{valor / divisor:.1f}".replace(".", ",").removesuffix(",0")
            return f"R$ {texto} {sufixo}"
    return reais(centavos)


# Recortes adicionais revisados para a leitura institucional e territorial.
PAGINAS_CONTEXTO = {
    "RN": {
        3: "Quadro 1 · Organização da rede",
        19: "Tabela 6 · Unidades de Nova Cruz",
        25: "Tabela 6 · Total estadual",
        35: "Quadro 5 · Cursos por município",
        111: "Laboratórios e oficinas · Valor em aberto",
    }
}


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
            if uf in PAGINAS_CONTEXTO:
                item["fontes_contexto"] = []
                for n, titulo in PAGINAS_CONTEXTO[uf].items():
                    arquivo = f"fonte-{uf.lower()}-2027-p{n}.webp"
                    doc[n - 1].render(scale=2).to_pil().save(destino / arquivo, quality=91)
                    item["fontes_contexto"].append(dict(pagina=n, titulo=titulo, imagem=arquivo))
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


def validar_url(url):
    if not isinstance(url, str):
        raise ValueError(f"URL inválida: {url!r}")
    partes = urlparse(url)
    if partes.scheme not in ("http", "https") or not partes.netloc:
        raise ValueError(f"URL deve ser http(s) válida: {url}")
    return url


def slug_texto(texto):
    base = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()
    base = re.sub(r"[^a-z0-9]+", "-", base).strip("-")
    return base or "secao"


def normalizar_data(valor, origem):
    if isinstance(valor, datetime):
        valor = valor.date()
    if isinstance(valor, date):
        br = valor.strftime("%d/%m/%Y")
    elif isinstance(valor, str):
        br = valor.strip()
        try:
            if re.fullmatch(r"\d{2}/\d{2}/\d{4}", br):
                dt = datetime.strptime(br, "%d/%m/%Y").date()
            elif re.fullmatch(r"\d{4}", br):
                dt = date(int(br), 1, 1)
            else:
                raise ValueError
        except ValueError as exc:
            raise ValueError(f"Data inválida em {origem}: use dd/mm/aaaa ou aaaa ({valor!r})") from exc
        br = dt.strftime("%d/%m/%Y") if len(valor.strip()) == 10 else str(dt.year)
    else:
        raise ValueError(f"Data inválida em {origem}: {valor!r}")
    completa = len(br) == 10
    dt = datetime.strptime(br, "%d/%m/%Y").date() if completa else date(int(br), 1, 1)
    return {
        "data_br": br,
        "data_iso": dt.isoformat() if completa else str(dt.year),
        "ordem": (dt.year, dt.timetuple().tm_yday if completa else 0),
        "pub_dt": datetime(dt.year, dt.month, dt.day, 12, 0, tzinfo=FUSO_BR),
    }


def render_markdown(md, corpo):
    tokens = md.parse(corpo, {})
    sumario = []
    usados = {}
    for i, tok in enumerate(tokens):
        if tok.type == "heading_open" and tok.tag in ("h2", "h3") and i + 1 < len(tokens):
            texto = tokens[i + 1].content
            raiz = slug_texto(texto)
            usados[raiz] = usados.get(raiz, 0) + 1
            hid = raiz if usados[raiz] == 1 else f"{raiz}-{usados[raiz]}"
            tok.attrSet("id", hid)
            sumario.append({"nivel": int(tok.tag[1]), "id": hid, "texto": texto})
    sumario.extend(
        [
            {"nivel": 2, "id": "citacao", "texto": "Como citar este texto"},
            {"nivel": 2, "id": "fontes", "texto": "Referências e fontes"},
        ]
    )
    return md.renderer.render(tokens, md.options, {}), sumario


def ler_markdown(caminho, secao, md, acesso_br):
    bruto = caminho.read_text(encoding="utf-8").replace("\r\n", "\n")
    linhas = bruto.split("\n")
    if not linhas or linhas[0].strip() != "---" or "---" not in linhas[1:]:
        raise ValueError(f"Frontmatter ausente em {caminho}")
    fim = linhas[1:].index("---") + 1
    fm = yaml.safe_load("\n".join(linhas[1:fim]))
    corpo = "\n".join(linhas[fim + 1 :])
    if not isinstance(fm, dict):
        raise ValueError(f"Frontmatter deve ser um mapa YAML em {caminho}")
    for chave in CHAVES_FRONTMATTER:
        if chave not in fm:
            raise ValueError(f"Campo {chave} ausente no frontmatter de {caminho}")
    for chave in ("titulo", "tipo", "resumo"):
        if not isinstance(fm[chave], str) or not fm[chave].strip():
            raise ValueError(f"Campo {chave} vazio em {caminho}")
    slug = fm.get("slug") or caminho.stem
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", str(slug)) or slug in ("index", "feed"):
        raise ValueError(f"Slug inválido em {caminho}: {slug}")
    datas = normalizar_data(fm["data"], caminho)
    fontes = []
    if not isinstance(fm["fontes"], list) or not fm["fontes"]:
        raise ValueError(f"Informe ao menos uma fonte em {caminho}")
    for fonte in fm["fontes"]:
        if isinstance(fonte, str) and fonte.strip():
            fontes.append({"titulo": fonte.strip(), "url": None})
        elif isinstance(fonte, dict) and fonte.get("titulo") and fonte.get("url"):
            fontes.append({"titulo": str(fonte["titulo"]), "url": validar_url(fonte["url"])})
        else:
            raise ValueError(f"Fonte inválida em {caminho}: {fonte!r}")
    if not isinstance(fm["tags"], list) or not all(isinstance(t, str) and t.strip() for t in fm["tags"]):
        raise ValueError(f"Tags inválidas em {caminho}")
    relacionados = fm.get("relacionados") or []
    if not isinstance(relacionados, list):
        raise ValueError(f"Relacionados deve ser lista em {caminho}")
    for rel in relacionados:
        if not isinstance(rel, dict) or not rel.get("rotulo") or not rel.get("url"):
            raise ValueError(f"Item relacionado inválido em {caminho}")
        if not (rel["url"].startswith("/") or rel["url"].startswith(("http://", "https://"))):
            raise ValueError(f"URL relacionada deve ser /... ou http(s) em {caminho}: {rel['url']}")
    secao_label, _, _, _ = SECOES[secao]
    html_corpo, sumario = render_markdown(md, corpo)
    url_canonica = f"{SITE}/{secao}/{slug}/"
    abnt = (
        f"{ABNT_AUTOR}. {fm['titulo'].strip()}. Observatório EPT, {datas['data_br']}, [online]. "
        f"Disponível em: {url_canonica}. Acesso em: {acesso_br}."
    )
    return {
        "secao": secao,
        "secao_label": secao_label,
        "slug": slug,
        "titulo": fm["titulo"].strip(),
        "tipo": fm["tipo"].strip(),
        "resumo": fm["resumo"].strip(),
        "autor": str(fm.get("autor") or AUTOR),
        "tags": [t.strip() for t in fm["tags"]],
        "didatico": bool(fm.get("didatico", False)),
        "fontes": fontes,
        "relacionados": relacionados,
        "html": html_corpo,
        "sumario": sumario,
        "abnt": abnt,
        "url_canonica": url_canonica,
        **datas,
    }


def carregar_conteudo(ambiente, tmp):
    md = MarkdownIt("commonmark", {"html": False, "breaks": False}).enable("table")
    acesso_br = date.today().strftime("%d/%m/%Y")
    por_secao = {}
    for secao, (label, _, secao_singular, descricao) in SECOES.items():
        itens = []
        for caminho in sorted((BASE / "conteudo" / secao).glob("*.md")):
            itens.append(ler_markdown(caminho, secao, md, acesso_br))
        slugs = [it["slug"] for it in itens]
        if len(set(slugs)) != len(slugs):
            raise ValueError(f"Slugs duplicados na seção {secao}: {slugs}")
        itens.sort(key=lambda it: it["ordem"], reverse=True)
        por_secao[secao] = itens

        pasta_indice = tmp / secao
        pasta_indice.mkdir(parents=True, exist_ok=True)
        url_indice = f"{SITE}/{secao}/"
        (pasta_indice / "index.html").write_text(
            ambiente.get_template("lista_artigos.html.j2").render(
                base="../",
                local=False,
                secao=secao,
                itens=itens,
                secao_label=label,
                secao_singular=secao_singular,
                titulo_pagina=f"{label} · Observatório EPT",
                descricao_pagina=descricao,
                url_canonica=url_indice,
            ),
            encoding="utf-8",
        )
        for artigo in itens:
            destino = tmp / secao / artigo["slug"]
            destino.mkdir(parents=True, exist_ok=True)
            (destino / "index.html").write_text(
                ambiente.get_template("artigo.html.j2").render(
                    artigo=artigo,
                    base="../../",
                    local=False,
                    secao=secao,
                    titulo_pagina=f"{artigo['titulo']} · Observatório EPT",
                    descricao_pagina=artigo["resumo"],
                    url_canonica=artigo["url_canonica"],
                    og_tipo="article",
                    og_data=artigo["data_iso"],
                ),
                encoding="utf-8",
            )
    return por_secao


def montar_feed(por_secao, agora):
    rss = ET.Element("rss", {"version": "2.0"})
    canal = ET.SubElement(rss, "channel")
    for tag, texto in [
        ("title", "Observatório EPT — Notícias e Matérias"),
        ("link", SITE + "/"),
        ("description", "Notícias e matérias de estudo sobre Educação Profissional e Tecnológica."),
        ("language", "pt-BR"),
        ("lastBuildDate", format_datetime(agora)),
    ]:
        ET.SubElement(canal, tag).text = texto
    artigos = sorted(
        [it for lista in por_secao.values() for it in lista], key=lambda it: it["ordem"], reverse=True
    )
    for art in artigos:
        item = ET.SubElement(canal, "item")
        ET.SubElement(item, "title").text = art["titulo"]
        ET.SubElement(item, "link").text = art["url_canonica"]
        ET.SubElement(item, "guid", {"isPermaLink": "true"}).text = art["url_canonica"]
        ET.SubElement(item, "pubDate").text = format_datetime(art["pub_dt"])
        ET.SubElement(item, "description").text = art["resumo"]
        for tag in art["tags"]:
            ET.SubElement(item, "category").text = tag
    ET.indent(rss, space="  ")
    return ET.tostring(rss, encoding="utf-8", xml_declaration=True)


def fichas_estaduais(dados, por_secao, casos=None):
    fichas = {
        uf: dict(
            item,
            forma=None,
            plano=None,
            editais=[],
            noticias=[],
            materias=[],
            casos=(casos or {}).get(uf, []).copy(),
            contexto=[],
        )
        for uf, item in CADASTRO.items()
    }
    for grupo, campo in (("formas", "forma"), ("planos", "plano"), ("eventos", "editais")):
        for registro in dados[grupo]:
            uf = registro["uf"]
            if uf not in fichas or registro["estado"] != ESTADOS[uf]:
                raise ValueError(f"UF incompatível em {grupo}: {uf}")
            if grupo == "eventos":
                fichas[uf]["editais"].append(registro)
            else:
                if fichas[uf][campo] is not None:
                    raise ValueError(f"Registro duplicado em {grupo}: {uf}")
                fichas[uf][campo] = registro
    for secao, itens in por_secao.items():
        for artigo in itens:
            destino = "casos" if "estudo-de-caso" in artigo["tags"] else secao
            if "contexto-institucional" in artigo["tags"]:
                destino = "contexto"
            for uf in fichas.keys() & set(artigo["tags"]):
                fichas[uf][destino].append(artigo)
                if destino == "contexto":
                    fichas[uf][secao].append(artigo)
    for ficha in fichas.values():
        ficha["cobertura"] = [
            nome
            for campo, nome in (
                ("forma", "Docência"),
                ("plano", "Plano 2027"),
                ("editais", "Editais"),
                ("contexto", "Contexto institucional"),
                ("casos", "Estudos de caso"),
                ("noticias", "Notícias"),
                ("materias", "Matérias"),
            )
            if ficha[campo]
        ]
    return fichas


def gerar_estados(ambiente, tmp, dados, por_secao):
    casos = gerar_casos(BASE / "conteudo/casos", tmp, ambiente, ESTADOS, SITE, ABNT_AUTOR)
    fichas = fichas_estaduais(dados, por_secao, casos)
    pasta = tmp / "estados"
    pasta.mkdir(exist_ok=True)
    contexto = dict(local=False, secao="estados")
    diretorio = ambiente.get_template("estados.html.j2").render(
        **contexto,
        base="../",
        regioes={nome: [fichas[uf] for uf in ufs] for nome, ufs in REGIOES.items()},
        titulo_pagina="Estados e Distrito Federal · Observatório EPT",
        descricao_pagina="Consulte a oferta de EPT, os planos de 2027 e a docência por rede estadual ou distrital.",
        url_canonica=f"{SITE}/estados/",
    )
    (pasta / "index.html").write_text(diretorio, encoding="utf-8")
    modelo = ambiente.get_template("estado.html.j2")
    for uf, ficha in fichas.items():
        destino = pasta / uf.lower()
        destino.mkdir(exist_ok=True)
        nome = ficha["estado"]
        html = modelo.render(
            **contexto,
            series_executores=series_executores,
            base="../../",
            ficha=ficha,
            titulo_pagina=f"{nome} ({uf}) · Observatório EPT",
            descricao_pagina=f"{nome} · Fontes e limites da cobertura da Educação Profissional e Tecnológica em {uf}.",
            url_canonica=f"{SITE}/estados/{uf.lower()}/",
        )
        (destino / "index.html").write_text(html, encoding="utf-8")


def gerar():
    from checar_pii import verificar_diretorio, verificar_texto
    from extrair_resolucao import carregar_leitor_norma
    from fichas_gestao import carregar_fichas_gestao
    from glossario_resolucao import montar_glossario, preparar_destacador_inline
    from prazos_resolucao import calcular_regua_resolucao

    destino = BASE / "publico"
    tmp = Path(tempfile.mkdtemp(prefix=".build-publico-", dir=BASE))
    tmp.chmod(0o755)
    try:
        ambiente = Environment(loader=FileSystemLoader(BASE), autoescape=True, undefined=StrictUndefined)
        ambiente.filters.update(numero=numero, reais=reais, reais_compacto=reais_compacto)
        modelo = ambiente.get_template("index.html.j2")
        dados = {"eventos": eventos(), "planos": planos(tmp)}
        detalhar(dados["planos"])
        incluir_executores(dados["planos"], BASE / "executores.json")
        (tmp / "executores.schema.json").write_text(esquema_executores(dados["planos"]), encoding="utf-8")
        dados["formas"] = formas(tmp)
        for nome in (
            "estilo.css",
            "portal.js",
            "explorar.js",
            "leitor_norma.js",
            "caderno.js",
            "casos.js",
            "glossario_norma.js",
            "regua_vigencia.js",
            "simulador_carga.js",
        ):
            shutil.copyfile(BASE / nome, tmp / nome)
        contexto_index = {
            **dados,
            "secao": "dados",
            "titulo_pagina": "Observatório EPT · EPT nas redes estaduais",
            "descricao_pagina": (
                "Editais de abertura docente, formas de contratação, planos de aplicação de 2027 "
                "e leitura didática das normas da Educação Profissional e Tecnológica."
            ),
            "url_canonica": SITE + "/",
        }
        (tmp / "index.html").write_text(
            modelo.render(**contexto_index, local=False, base=""), encoding="utf-8"
        )
        html_local = modelo.render(**contexto_index, local=True, base="publico/")
        erros_local = verificar_texto(html_local, "index.html (prévia local)")
        if erros_local:
            raise ValueError("Prévia local reprovada na verificação: " + "; ".join(erros_local))
        (BASE / "index.html").write_text(html_local, encoding="utf-8")
        (tmp / "detalhes.schema.json").write_text(
            json.dumps(Detalhes.model_json_schema(), ensure_ascii=False, indent=2), encoding="utf-8"
        )
        esquema = Comparacao.model_json_schema()
        esquema["$schema"] = "https://json-schema.org/draft/2020-12/schema"
        esquema["description"] = "Objeto planos[].indicadores do Observatório EPT, exercício 2027."
        (tmp / "indicadores.schema.json").write_text(
            json.dumps(esquema, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        (tmp / "dados.json").write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")

        por_secao = carregar_conteudo(ambiente, tmp)
        gerar_estados(ambiente, tmp, dados, por_secao)
        materias = por_secao["materias"]
        norma_dcn = carregar_leitor_norma()
        glossario_dcn = montar_glossario(norma_dcn)
        regua_dcn = calcular_regua_resolucao(norma_dcn)
        fichas_dcn = carregar_fichas_gestao(norma_dcn)
        anotar_bloco_dcn = preparar_destacador_inline(glossario_dcn, url_glossario="glossario/index.html")
        pasta_normas = tmp / "normas"
        pasta_normas.mkdir(parents=True, exist_ok=True)
        (pasta_normas / "index.html").write_text(
            ambiente.get_template("normas.html.j2").render(
                base="../",
                local=False,
                secao="normas",
                materias=[m for m in materias if "DCN EPT" in m["tags"]],
                norma=norma_dcn,
                regua=regua_dcn,
                titulo_pagina="Normas em linguagem clara · Observatório EPT",
                descricao_pagina=(
                    "Leitura orientada da Resolução CNE/CP nº 2/2026: vigência, revogações, "
                    "prazos de transição e separação entre texto oficial e estudo."
                ),
                url_canonica=f"{SITE}/normas/",
            ),
            encoding="utf-8",
        )
        pasta_dcn = pasta_normas / "resolucao-cne-cp-2-2026"
        pasta_dcn.mkdir(parents=True, exist_ok=True)
        (pasta_dcn / "index.html").write_text(
            ambiente.get_template("leitor_norma.html.j2").render(
                base="../../",
                local=False,
                secao="normas",
                norma=norma_dcn,
                anotar_bloco=anotar_bloco_dcn,
                titulo_pagina="Resolução CNE/CP nº 2/2026 (DCNs da EPT) · Leitor oficial e didático",
                descricao_pagina=(
                    "Texto integral dos 75 artigos da Resolução CNE/CP nº 2/2026 (DCNs da EPT) "
                    "com navegação por capítulos, busca por tema de gestão e camada didática separada."
                ),
                url_canonica=f"{SITE}/normas/resolucao-cne-cp-2-2026/",
            ),
            encoding="utf-8",
        )
        pasta_glossario = pasta_dcn / "glossario"
        pasta_glossario.mkdir(parents=True, exist_ok=True)
        (pasta_glossario / "index.html").write_text(
            ambiente.get_template("glossario_norma.html.j2").render(
                base="../../../",
                local=False,
                secao="normas",
                norma=norma_dcn,
                glossario=glossario_dcn,
                titulo_pagina="Glossário da Resolução CNE/CP nº 2/2026 · 29 verbetes do art. 2º e art. 48",
                descricao_pagina=(
                    "Definições literais dos 29 verbetes do art. 2º e dos 8 termos do art. 48 da "
                    "Resolução CNE/CP nº 2/2026, com artigos relacionados e comparações didáticas."
                ),
                url_canonica=f"{SITE}/normas/resolucao-cne-cp-2-2026/glossario/",
            ),
            encoding="utf-8",
        )
        pasta_vigencia = pasta_dcn / "vigencia"
        pasta_vigencia.mkdir(parents=True, exist_ok=True)
        (pasta_vigencia / "index.html").write_text(
            ambiente.get_template("vigencia_norma.html.j2").render(
                base="../../../",
                local=False,
                secao="normas",
                norma=norma_dcn,
                regua=regua_dcn,
                titulo_pagina="Vigência, revogações e transição · Resolução CNE/CP nº 2/2026",
                descricao_pagina=(
                    "Régua de vigência, prazos legais de transição (10/05/2027, 11/11/2028 e 31/12/2030), "
                    "direito adquirido dos estudantes matriculados e revogações da Resolução CNE/CP nº 2/2026."
                ),
                url_canonica=f"{SITE}/normas/resolucao-cne-cp-2-2026/vigencia/",
            ),
            encoding="utf-8",
        )
        pasta_fichas = pasta_dcn / "fichas-e-simulador"
        pasta_fichas.mkdir(parents=True, exist_ok=True)
        (pasta_fichas / "index.html").write_text(
            ambiente.get_template("fichas_norma.html.j2").render(
                base="../../../",
                local=False,
                secao="normas",
                norma=norma_dcn,
                fichas_dados=fichas_dcn,
                titulo_pagina="Fichas didáticas de gestão e simulador de carga horária · Resolução 2/2026",
                descricao_pagina=(
                    "10 fichas didáticas de gestão escolar e simulador interativo de limites de carga "
                    "horária nos formatos presencial, semipresencial e EaD da Resolução CNE/CP nº 2/2026."
                ),
                url_canonica=f"{SITE}/normas/resolucao-cne-cp-2-2026/fichas-e-simulador/",
            ),
            encoding="utf-8",
        )
        pasta_sobre = tmp / "sobre"
        pasta_sobre.mkdir(parents=True, exist_ok=True)
        (pasta_sobre / "index.html").write_text(
            ambiente.get_template("sobre.html.j2").render(
                base="../",
                local=False,
                secao="sobre",
                titulo_pagina="Sobre e autoria · Observatório EPT",
                descricao_pagina=(
                    "Apresentação profissional do autor, método de conferência, quatro pilares "
                    "e aviso de independência editorial do Observatório EPT."
                ),
                url_canonica=f"{SITE}/sobre/",
            ),
            encoding="utf-8",
        )
        (tmp / "feed.xml").write_bytes(montar_feed(por_secao, datetime.now(FUSO_BR).replace(microsecond=0)))
        erros_pii = verificar_diretorio(tmp)
        if erros_pii:
            raise ValueError("Publicação bloqueada por dados pessoais: " + "; ".join(erros_pii))
        if destino.exists():
            shutil.rmtree(destino)
        tmp.rename(destino)
    finally:
        if tmp.exists():
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    gerar()

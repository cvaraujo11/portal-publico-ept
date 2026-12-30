"""Extrai e valida os 75 artigos da Resolução CNE/CP nº 2/2026 a partir do PDF oficial local."""

import json
import re
from hashlib import sha256
from pathlib import Path
from typing import Literal
from urllib.parse import urlparse

import pypdfium2 as pdf
from pydantic import BaseModel, Field, PositiveInt, model_validator

BASE = Path(__file__).resolve().parent
NORMA_ID = "resolucao-cne-cp-2-2026"
CAMINHO_ORIGINAIS_NORMAS = BASE / "originais_normas.json"
CAMINHO_PDF_PADRAO = BASE / "normas" / f"{NORMA_ID}.pdf"
CAMINHO_SAIDA_PADRAO = BASE / "conteudo" / "normas" / f"{NORMA_ID}.json"
CAMINHO_DIDATICO_PADRAO = BASE / "conteudo" / "normas" / f"{NORMA_ID}-didatico.json"

TEMAS_FILTRO_GESTAO: list[tuple[str, str]] = [
    ("PPC/PPP", "PPC, PPP e autorização"),
    ("formatos de oferta", "Formatos de oferta (presencial, semipresencial, EaD)"),
    ("carga horária", "Carga horária e limites"),
    ("estágio/prática", "Estágio, prática e aprendizagem"),
    ("avaliação", "Avaliação, Sinaept e supervisão"),
    ("certificação", "Certificação, diplomas e aproveitamento"),
    ("docência", "Docência, instrutores e mediação"),
    ("dados/LGPD", "Dados, Sistec e LGPD"),
    ("transição", "Vigência, revogações e transição"),
    ("itinerários e inclusão", "Princípios, itinerários e inclusão"),
]

CAPITULOS_ROMANOS = [
    "I",
    "II",
    "III",
    "IV",
    "V",
    "VI",
    "VII",
    "VIII",
    "IX",
    "X",
    "XI",
    "XII",
    "XIII",
    "XIV",
]
INCISOS_ART_2 = [
    "I",
    "II",
    "III",
    "IV",
    "V",
    "VI",
    "VII",
    "VIII",
    "IX",
    "X",
    "XI",
    "XII",
    "XIII",
    "XIV",
    "XV",
    "XVI",
    "XVII",
    "XVIII",
    "XIX",
    "XX",
    "XXI",
    "XXII",
    "XXIII",
    "XXIV",
    "XXV",
    "XXVI",
    "XXVII",
    "XXVIII",
    "XXIX",
]
INCISOS_ART_48 = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII"]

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

TEMAS_POR_ARTIGO: dict[int, list[TemaGestao]] = {
    1: ["itinerários e inclusão"],
    2: ["itinerários e inclusão", "PPC/PPP", "certificação", "estágio/prática"],
    3: ["itinerários e inclusão", "PPC/PPP"],
    4: ["itinerários e inclusão", "estágio/prática"],
    5: ["itinerários e inclusão"],
    6: ["itinerários e inclusão"],
    7: ["itinerários e inclusão", "certificação", "PPC/PPP"],
    8: ["estágio/prática", "PPC/PPP", "certificação"],
    9: ["itinerários e inclusão", "certificação"],
    10: ["itinerários e inclusão", "certificação"],
    11: ["itinerários e inclusão"],
    12: ["itinerários e inclusão"],
    13: ["PPC/PPP", "carga horária", "dados/LGPD"],
    14: ["PPC/PPP", "carga horária", "avaliação", "docência", "certificação"],
    15: ["itinerários e inclusão", "certificação"],
    16: ["formatos de oferta", "itinerários e inclusão"],
    17: ["itinerários e inclusão", "carga horária", "certificação", "PPC/PPP"],
    18: ["formatos de oferta", "PPC/PPP", "estágio/prática"],
    19: ["PPC/PPP"],
    20: ["PPC/PPP", "itinerários e inclusão"],
    21: ["certificação", "dados/LGPD"],
    22: ["PPC/PPP", "avaliação", "itinerários e inclusão"],
    23: ["PPC/PPP"],
    24: ["PPC/PPP", "certificação"],
    25: ["formatos de oferta", "itinerários e inclusão"],
    26: ["PPC/PPP", "estágio/prática", "carga horária", "avaliação", "formatos de oferta"],
    27: ["PPC/PPP", "itinerários e inclusão"],
    28: ["PPC/PPP", "formatos de oferta", "carga horária", "estágio/prática", "avaliação", "dados/LGPD"],
    29: ["carga horária", "formatos de oferta", "PPC/PPP"],
    30: ["carga horária", "formatos de oferta"],
    31: ["itinerários e inclusão"],
    32: ["itinerários e inclusão", "certificação"],
    33: ["PPC/PPP", "itinerários e inclusão"],
    34: ["itinerários e inclusão", "estágio/prática", "certificação"],
    35: ["PPC/PPP", "carga horária", "certificação"],
    36: ["estágio/prática", "carga horária", "PPC/PPP"],
    37: ["estágio/prática", "carga horária", "PPC/PPP"],
    38: ["avaliação", "PPC/PPP", "formatos de oferta", "itinerários e inclusão"],
    39: ["avaliação"],
    40: ["avaliação", "dados/LGPD"],
    41: ["avaliação"],
    42: ["certificação", "PPC/PPP", "avaliação"],
    43: ["certificação", "PPC/PPP", "avaliação", "dados/LGPD"],
    44: ["certificação", "itinerários e inclusão"],
    45: ["certificação", "dados/LGPD"],
    46: ["certificação"],
    47: ["PPC/PPP", "transição", "certificação", "dados/LGPD"],
    48: ["formatos de oferta", "docência"],
    49: ["formatos de oferta", "carga horária", "avaliação"],
    50: ["formatos de oferta", "carga horária", "PPC/PPP"],
    51: ["formatos de oferta", "carga horária"],
    52: ["formatos de oferta", "carga horária", "docência"],
    53: ["formatos de oferta", "PPC/PPP", "estágio/prática", "avaliação", "docência"],
    54: ["formatos de oferta"],
    55: ["docência"],
    56: ["docência"],
    57: ["docência", "carga horária", "transição"],
    58: ["docência"],
    59: ["docência"],
    60: ["docência"],
    61: ["docência", "certificação", "transição"],
    62: ["docência", "certificação"],
    63: ["docência", "PPC/PPP"],
    64: ["transição"],
    65: ["PPC/PPP", "avaliação", "docência"],
    66: ["certificação"],
    67: ["dados/LGPD", "avaliação"],
    68: ["certificação"],
    69: ["itinerários e inclusão"],
    70: ["transição", "PPC/PPP"],
    71: ["transição"],
    72: ["transição", "docência"],
    73: ["transição"],
    74: ["transição"],
    75: ["transição"],
}

ARTEFATOS_PROIBIDOS = ("=== PAGE", "<<<PAGE", "\ufffe", "\ufffd")
RE_CAPITULO = re.compile(r"^CAPÍTULO\s+([IVXLCDM]+)$")
RE_SECAO = re.compile(r"^Seção\s+([IVXLCDM]+)$")
RE_ARTIGO = re.compile(r"^Art\.\s+(\d+)(?:º|\.)\s+(.*)$")
RE_PARAGRAFO = re.compile(r"^(§\s*\d+º|Parágrafo único\.)\s+(.*)$")
RE_INCISO = re.compile(r"^([IVXLCDM]+)\s+-\s+(.*)$")
RE_ALINEA = re.compile(r"^([a-z])\)\s+(.*)$")


def _validar_https_oficial(url: str) -> str:
    partes = urlparse(url)
    if partes.scheme != "https" or not partes.netloc.endswith(".gov.br"):
        raise ValueError(f"URL oficial deve usar https em domínio .gov.br: {url}")
    return url


def _sem_artefatos(texto: str, contexto: str) -> None:
    for padrao in ARTEFATOS_PROIBIDOS:
        if padrao in texto:
            raise ValueError(f"Artefato de extração ({padrao!r}) detectado em {contexto}")
    if "CESAR CALLEGARI" in texto:
        raise ValueError(f"Assinatura final isolada não deve integrar o corpo de {contexto}")
    for linha in texto.split("\n"):
        if re.fullmatch(r"\d+", linha.strip()):
            raise ValueError(f"Número de página solto detectado em {contexto}: {linha!r}")
        if linha.rstrip().endswith("-") and not linha.rstrip().endswith(" -"):
            raise ValueError(f"Possível quebra artificial de hífen em {contexto}: {linha!r}")


class SecaoCapitulo(BaseModel):
    numero_romano: str = Field(min_length=1)
    titulo: str = Field(min_length=1)
    pagina_inicial: PositiveInt = Field(le=35)


class CapituloNorma(BaseModel):
    ordem: PositiveInt = Field(le=14)
    numero_romano: str = Field(min_length=1)
    titulo: str = Field(min_length=1)
    pagina_inicial: PositiveInt = Field(le=35)
    pagina_final: PositiveInt = Field(le=35)
    secoes: list[SecaoCapitulo] = Field(default_factory=list)

    @model_validator(mode="after")
    def validar_paginas(self):
        if self.pagina_inicial > self.pagina_final:
            raise ValueError(f"Páginas invertidas no Capítulo {self.numero_romano}")
        _sem_artefatos(self.titulo, f"Capítulo {self.numero_romano}")
        return self


class BlocoArtigo(BaseModel):
    tipo: Literal["caput", "paragrafo", "inciso", "alinea"]
    rotulo: str = Field(min_length=1)
    texto: str = Field(min_length=1)
    pagina_inicial: PositiveInt = Field(le=35)
    pagina_final: PositiveInt = Field(le=35)

    @model_validator(mode="after")
    def validar_bloco(self):
        if self.pagina_inicial > self.pagina_final:
            raise ValueError(f"Páginas invertidas no bloco {self.rotulo}")
        if "\n" in self.texto:
            raise ValueError(f"Bloco {self.rotulo} não deve conter quebras de linha internas")
        _sem_artefatos(self.texto, f"bloco {self.rotulo}")
        return self


class ArtigoNorma(BaseModel):
    numero: PositiveInt = Field(le=75)
    rotulo: str = Field(min_length=6)
    ancora: str = Field(pattern=r"^art-\d+$")
    capitulo: str = Field(min_length=1)
    capitulo_titulo: str = Field(min_length=1)
    secao: str | None = None
    secao_titulo: str | None = None
    pagina_inicial: PositiveInt = Field(le=35)
    pagina_final: PositiveInt = Field(le=35)
    temas: list[TemaGestao] = Field(min_length=1)
    texto: str = Field(min_length=10)
    blocos: list[BlocoArtigo] = Field(min_length=1)

    @model_validator(mode="after")
    def validar_artigo(self):
        rotulo_esperado = f"Art. {self.numero}º" if self.numero < 10 else f"Art. {self.numero}."
        if self.rotulo != rotulo_esperado:
            raise ValueError(f"Rótulo divergente no art. {self.numero}: {self.rotulo}")
        if self.ancora != f"art-{self.numero}":
            raise ValueError(f"Âncora divergente no art. {self.numero}: {self.ancora}")
        if self.pagina_inicial > self.pagina_final:
            raise ValueError(f"Páginas invertidas no art. {self.numero}")
        if (self.secao is None) != (self.secao_titulo is None):
            raise ValueError(f"Seção incompleta no art. {self.numero}")
        if len(set(self.temas)) != len(self.temas):
            raise ValueError(f"Temas duplicados no art. {self.numero}")
        if self.blocos[0].tipo != "caput":
            raise ValueError(f"Primeiro bloco do art. {self.numero} deve ser o caput")
        if self.pagina_inicial != min(b.pagina_inicial for b in self.blocos):
            raise ValueError(f"Página inicial inconsistente com os blocos no art. {self.numero}")
        if self.pagina_final != max(b.pagina_final for b in self.blocos):
            raise ValueError(f"Página final inconsistente com os blocos no art. {self.numero}")
        if self.texto != "\n".join(b.texto for b in self.blocos):
            raise ValueError(f"Texto consolidado diverge dos blocos no art. {self.numero}")
        _sem_artefatos(self.texto, self.rotulo)
        return self


class VerbeteNorma(BaseModel):
    origem_artigo: Literal[2, 48]
    inciso: str = Field(min_length=1)
    termo: str = Field(min_length=1)
    definicao: str = Field(min_length=5)
    texto_integral: str = Field(min_length=10)
    pagina_inicial: PositiveInt = Field(le=35)
    pagina_final: PositiveInt = Field(le=35)

    @model_validator(mode="after")
    def validar_verbete(self):
        esperado = f"{self.inciso} - {self.termo}: {self.definicao}"
        if self.texto_integral != esperado:
            raise ValueError(f"Verbete {self.inciso} (art. {self.origem_artigo}) não recompõe o inciso literal")
        _sem_artefatos(self.texto_integral, f"verbete {self.inciso} do art. {self.origem_artigo}")
        return self


class MetadadosNorma(BaseModel):
    id: Literal["resolucao-cne-cp-2-2026"]
    identificacao: str = Field(min_length=10)
    epigrafe: str = Field(min_length=10)
    orgao: str = Field(min_length=10)
    ementa: str = Field(min_length=10)
    preambulo: str = Field(min_length=40)
    parecer_fundamento: str = Field(min_length=10)
    dou: str = Field(min_length=10)
    data_publicacao: Literal["11/11/2026"]
    data_publicacao_iso: Literal["2026-11-11"]
    data_vigencia: Literal["11/11/2026"]
    data_vigencia_iso: Literal["2026-11-11"]
    url_oficial_dou: str
    url_oficial_mec: str
    url_parecer_mec: str
    assinatura: str = Field(min_length=3)
    arquivo_pdf_referencia: str = Field(min_length=5)
    sha256_pdf: str = Field(pattern=r"^[0-9a-f]{64}$")
    total_paginas: Literal[35]
    total_capitulos: Literal[14]
    total_artigos: Literal[75]
    aviso_integridade: str = Field(min_length=15)

    @model_validator(mode="after")
    def validar_urls(self):
        _validar_https_oficial(self.url_oficial_dou)
        _validar_https_oficial(self.url_oficial_mec)
        _validar_https_oficial(self.url_parecer_mec)
        _sem_artefatos(self.preambulo, "preâmbulo")
        return self


class DidaticoArtigo(BaseModel):
    em_linguagem_clara: str = Field(min_length=25)
    o_que_exige_na_gestao: str = Field(min_length=25)
    prazo_e_responsavel: str = Field(min_length=15)
    exemplo_pratico: str = Field(min_length=25)


class CamadaDidaticaNorma(BaseModel):
    norma_id: Literal["resolucao-cne-cp-2-2026"]
    nota_curadoria: str = Field(min_length=20)
    artigos: dict[str, DidaticoArtigo]

    @model_validator(mode="after")
    def validar_cobertura(self):
        esperadas = {str(n) for n in range(1, 76)}
        if set(self.artigos) != esperadas:
            faltando = sorted(esperadas - set(self.artigos), key=int)
            extras = sorted(set(self.artigos) - esperadas)
            raise ValueError(f"Cobertura didática inválida: faltando={faltando}, extras={extras}")
        return self


class NormaExtraida(BaseModel):
    metadados: MetadadosNorma
    capitulos: list[CapituloNorma] = Field(min_length=14, max_length=14)
    artigos: list[ArtigoNorma] = Field(min_length=75, max_length=75)
    verbetes_art_2: list[VerbeteNorma] = Field(min_length=29, max_length=29)
    verbetes_art_48: list[VerbeteNorma] = Field(min_length=8, max_length=8)

    @model_validator(mode="after")
    def validar_estrutura_completa(self):
        if [c.numero_romano for c in self.capitulos] != CAPITULOS_ROMANOS:
            raise ValueError("Os capítulos devem estar em ordem exata de I a XIV")
        if [c.ordem for c in self.capitulos] != list(range(1, 15)):
            raise ValueError("A ordem numérica dos capítulos deve ser 1..14")
        if [a.numero for a in self.artigos] != list(range(1, 76)):
            raise ValueError("Os artigos devem existir na ordem exata de 1 a 75")
        for ant, prox in zip(self.artigos, self.artigos[1:]):
            if ant.pagina_final > prox.pagina_inicial:
                raise ValueError(
                    f"Ordem de páginas regressiva entre {ant.rotulo} (p.{ant.pagina_final}) "
                    f"e {prox.rotulo} (p.{prox.pagina_inicial})"
                )
        caps_nos_artigos = []
        for art in self.artigos:
            if not caps_nos_artigos or caps_nos_artigos[-1] != art.capitulo:
                caps_nos_artigos.append(art.capitulo)
        if caps_nos_artigos != CAPITULOS_ROMANOS:
            raise ValueError(f"Cobertura de capítulos nos artigos diverge de I..XIV: {caps_nos_artigos}")

        incisos_2 = [b for b in self.artigos[1].blocos if b.tipo == "inciso"]
        if [b.rotulo for b in incisos_2] != INCISOS_ART_2:
            raise ValueError("O art. 2º deve conter exatamente os 29 incisos I a XXIX")
        if [v.inciso for v in self.verbetes_art_2] != INCISOS_ART_2:
            raise ValueError("verbetes_art_2 deve listar exatamente os incisos I a XXIX")
        for bloco, verbete in zip(incisos_2, self.verbetes_art_2):
            if verbete.texto_integral != bloco.texto:
                raise ValueError(f"Verbete {verbete.inciso} do art. 2º diverge do bloco extraído")

        incisos_48 = [b for b in self.artigos[47].blocos if b.tipo == "inciso"]
        if [b.rotulo for b in incisos_48] != INCISOS_ART_48:
            raise ValueError("O art. 48 deve conter exatamente os 8 incisos I a VIII")
        if [v.inciso for v in self.verbetes_art_48] != INCISOS_ART_48:
            raise ValueError("verbetes_art_48 deve listar exatamente os incisos I a VIII")
        for bloco, verbete in zip(incisos_48, self.verbetes_art_48):
            if verbete.texto_integral != bloco.texto:
                raise ValueError(f"Verbete {verbete.inciso} do art. 48 diverge do bloco extraído")
        return self


def registro_original_norma(caminho_originais: Path = CAMINHO_ORIGINAIS_NORMAS) -> dict:
    dados = json.loads(caminho_originais.read_text(encoding="utf-8"))
    if NORMA_ID not in dados:
        raise ValueError(f"Registro {NORMA_ID!r} ausente em {caminho_originais}")
    return dados[NORMA_ID]


def _juntar_linhas(partes: list[str]) -> str:
    texto = ""
    for parte in partes:
        if not texto:
            texto = parte
        elif texto.endswith("-") and not texto.endswith(" -") and not texto.endswith("–"):
            texto = texto + parte
        else:
            texto = texto + " " + parte
    return re.sub(r"\s+", " ", texto).strip()


def _extrair_verbetes(artigo: dict, origem: Literal[2, 48]) -> list[dict]:
    saida = []
    for bloco in artigo["blocos"]:
        if bloco["tipo"] != "inciso":
            continue
        prefixo = f"{bloco['rotulo']} - "
        if not bloco["texto"].startswith(prefixo) or ": " not in bloco["texto"]:
            raise ValueError(f"Inciso sem separador de definição no art. {origem}: {bloco['texto']}")
        corpo = bloco["texto"][len(prefixo) :]
        termo, definicao = corpo.split(": ", 1)
        saida.append(
            {
                "origem_artigo": origem,
                "inciso": bloco["rotulo"],
                "termo": termo.strip(),
                "definicao": definicao.strip(),
                "texto_integral": bloco["texto"],
                "pagina_inicial": bloco["pagina_inicial"],
                "pagina_final": bloco["pagina_final"],
            }
        )
    return saida


def extrair_do_pdf(
    caminho_pdf: Path = CAMINHO_PDF_PADRAO,
    caminho_originais: Path = CAMINHO_ORIGINAIS_NORMAS,
) -> dict:
    if set(TEMAS_POR_ARTIGO) != set(range(1, 76)):
        raise ValueError("TEMAS_POR_ARTIGO deve cobrir exatamente os artigos 1 a 75")
    original = registro_original_norma(caminho_originais)
    if not caminho_pdf.is_file():
        raise FileNotFoundError(f"PDF de referência não encontrado em {caminho_pdf}")
    hash_real = sha256(caminho_pdf.read_bytes()).hexdigest()
    if hash_real != original["sha256"]:
        raise ValueError(
            f"SHA-256 do PDF ({hash_real}) diverge de originais_normas.json ({original['sha256']}). "
            "Não substitua o PDF sem revisar o hash, as páginas físicas e os 75 artigos."
        )

    linhas_pag: list[tuple[int, str]] = []
    with pdf.PdfDocument(caminho_pdf) as doc:
        if len(doc) != original["paginas"]:
            raise ValueError(f"Total de páginas ({len(doc)}) diverge do esperado ({original['paginas']})")
        for idx in range(len(doc)):
            num_pag = idx + 1
            bruto = doc[idx].get_textpage().get_text_range().replace("\r\n", "\n").replace("\r", "\n")
            # O PDFium codifica hífens explícitos em fim de linha (ex.: pós-graduação) como U+FFFE.
            bruto = bruto.replace("\ufffe", "-")
            linhas = [ln.strip() for ln in bruto.split("\n") if ln.strip()]
            if not linhas or linhas[0] != str(num_pag):
                raise ValueError(f"Cabeçalho de página inesperado na página {num_pag}: {linhas[:1]!r}")
            for ln in linhas[1:]:
                linhas_pag.append((num_pag, ln))

    if not linhas_pag or linhas_pag[-1][1] != "CESAR CALLEGARI":
        raise ValueError("Assinatura final esperada ('CESAR CALLEGARI') não encontrada no fim da pág. 35")
    assinatura = linhas_pag.pop()[1]

    idx = 0
    cabecalho_preambulo: list[str] = []
    while idx < len(linhas_pag) and not RE_CAPITULO.match(linhas_pag[idx][1]):
        cabecalho_preambulo.append(linhas_pag[idx][1])
        idx += 1

    idx_epigrafe = next(
        (k for k, ln in enumerate(cabecalho_preambulo) if ln.startswith("RESOLUÇÃO CNE/CP")),
        None,
    )
    idx_presidente = next(
        (k for k, ln in enumerate(cabecalho_preambulo) if ln.startswith("O PRESIDENTE")),
        None,
    )
    if idx_epigrafe is None or idx_presidente is None or not (0 < idx_epigrafe < idx_presidente):
        raise ValueError("Estrutura inicial (órgão, epígrafe, ementa e preâmbulo) não reconhecida")

    orgao = (
        " · ".join(ln.title() for ln in cabecalho_preambulo[:idx_epigrafe])
        .replace("De ", "de ")
        .replace("Da ", "da ")
    )
    epigrafe = cabecalho_preambulo[idx_epigrafe]
    ementa = _juntar_linhas(cabecalho_preambulo[idx_epigrafe + 1 : idx_presidente])
    preambulo = _juntar_linhas(cabecalho_preambulo[idx_presidente:])

    capitulos: list[dict] = []
    cap_atual: dict | None = None
    sec_atual: dict | None = None
    artigos: list[dict] = []
    art_atual: dict | None = None

    def fechar_bloco(art: dict | None) -> None:
        if not art or not art["_bloco"]:
            return
        bloco = art["_bloco"]
        art["blocos"].append(
            {
                "tipo": bloco["tipo"],
                "rotulo": bloco["rotulo"],
                "texto": _juntar_linhas(bloco["partes"]),
                "pagina_inicial": bloco["pags"][0],
                "pagina_final": bloco["pags"][-1],
            }
        )
        art["_bloco"] = None

    while idx < len(linhas_pag):
        pag, ln = linhas_pag[idx]
        m_cap = RE_CAPITULO.match(ln)
        if m_cap:
            fechar_bloco(art_atual)
            romano = m_cap.group(1)
            idx += 1
            partes_titulo = []
            while idx < len(linhas_pag):
                _, ln2 = linhas_pag[idx]
                if RE_SECAO.match(ln2) or RE_ARTIGO.match(ln2) or RE_CAPITULO.match(ln2):
                    break
                partes_titulo.append(ln2)
                idx += 1
            cap_atual = {
                "ordem": len(capitulos) + 1,
                "numero_romano": romano,
                "titulo": _juntar_linhas(partes_titulo),
                "pagina_inicial": pag,
                "pagina_final": pag,
                "secoes": [],
            }
            capitulos.append(cap_atual)
            sec_atual = None
            continue

        m_sec = RE_SECAO.match(ln)
        if m_sec:
            fechar_bloco(art_atual)
            if cap_atual is None:
                raise ValueError(f"Seção sem capítulo na página {pag}: {ln}")
            romano_sec = m_sec.group(1)
            idx += 1
            partes_sec = []
            while idx < len(linhas_pag):
                _, ln2 = linhas_pag[idx]
                if RE_ARTIGO.match(ln2) or RE_CAPITULO.match(ln2) or RE_SECAO.match(ln2):
                    break
                partes_sec.append(ln2)
                idx += 1
            sec_atual = {
                "numero_romano": romano_sec,
                "titulo": _juntar_linhas(partes_sec),
                "pagina_inicial": pag,
            }
            cap_atual["secoes"].append(sec_atual)
            continue

        m_art = RE_ARTIGO.match(ln)
        if m_art:
            fechar_bloco(art_atual)
            if cap_atual is None:
                raise ValueError(f"Artigo sem capítulo na página {pag}: {ln}")
            numero = int(m_art.group(1))
            rotulo = f"Art. {numero}º" if numero < 10 else f"Art. {numero}."
            art_atual = {
                "numero": numero,
                "rotulo": rotulo,
                "ancora": f"art-{numero}",
                "capitulo": cap_atual["numero_romano"],
                "capitulo_titulo": cap_atual["titulo"],
                "secao": sec_atual["numero_romano"] if sec_atual else None,
                "secao_titulo": sec_atual["titulo"] if sec_atual else None,
                "temas": list(TEMAS_POR_ARTIGO[numero]),
                "blocos": [],
                "_pags": [pag],
                "_cap_ref": cap_atual,
                "_bloco": {
                    "tipo": "caput",
                    "rotulo": rotulo,
                    "partes": [f"{rotulo} {m_art.group(2)}"],
                    "pags": [pag],
                },
            }
            artigos.append(art_atual)
            idx += 1
            continue

        if art_atual is None or art_atual["_bloco"] is None:
            raise ValueError(f"Linha fora de artigo na página {pag}: {ln!r}")

        art_atual["_pags"].append(pag)
        m_par = RE_PARAGRAFO.match(ln)
        m_inc = RE_INCISO.match(ln)
        m_ali = RE_ALINEA.match(ln)
        if m_par:
            fechar_bloco(art_atual)
            rot = re.sub(r"\s+", " ", m_par.group(1))
            art_atual["_bloco"] = {
                "tipo": "paragrafo",
                "rotulo": rot,
                "partes": [f"{rot} {m_par.group(2)}"],
                "pags": [pag],
            }
        elif m_inc:
            fechar_bloco(art_atual)
            rot = m_inc.group(1)
            art_atual["_bloco"] = {
                "tipo": "inciso",
                "rotulo": rot,
                "partes": [f"{rot} - {m_inc.group(2)}"],
                "pags": [pag],
            }
        elif m_ali:
            fechar_bloco(art_atual)
            rot = m_ali.group(1)
            art_atual["_bloco"] = {
                "tipo": "alinea",
                "rotulo": f"{rot})",
                "partes": [f"{rot}) {m_ali.group(2)}"],
                "pags": [pag],
            }
        else:
            art_atual["_bloco"]["partes"].append(ln)
            art_atual["_bloco"]["pags"].append(pag)
        idx += 1

    fechar_bloco(art_atual)

    artigos_finais = []
    for art in artigos:
        pag_ini = min(art["_pags"])
        pag_fim = max(art["_pags"])
        art["_cap_ref"]["pagina_final"] = max(art["_cap_ref"]["pagina_final"], pag_fim)
        artigos_finais.append(
            {
                "numero": art["numero"],
                "rotulo": art["rotulo"],
                "ancora": art["ancora"],
                "capitulo": art["capitulo"],
                "capitulo_titulo": art["capitulo_titulo"],
                "secao": art["secao"],
                "secao_titulo": art["secao_titulo"],
                "pagina_inicial": pag_ini,
                "pagina_final": pag_fim,
                "temas": art["temas"],
                "texto": "\n".join(b["texto"] for b in art["blocos"]),
                "blocos": art["blocos"],
            }
        )

    estrutura = {
        "metadados": {
            "id": NORMA_ID,
            "identificacao": original["identificacao"],
            "epigrafe": epigrafe,
            "orgao": orgao,
            "ementa": ementa,
            "preambulo": preambulo,
            "parecer_fundamento": "Parecer CNE/CP nº 21, de 6 de outubro de 2026",
            "dou": original["dou"],
            "data_publicacao": "11/11/2026",
            "data_publicacao_iso": "2026-11-11",
            "data_vigencia": "11/11/2026",
            "data_vigencia_iso": "2026-11-11",
            "url_oficial_dou": original["url_oficial_dou"],
            "url_oficial_mec": original["url_oficial_mec"],
            "url_parecer_mec": "https://www.gov.br/mec/pt-br/cne/2026/outubro-2026/pcp021_26.pdf",
            "assinatura": assinatura,
            "arquivo_pdf_referencia": original["arquivo"],
            "sha256_pdf": hash_real,
            "total_paginas": len(capitulos) and original["paginas"],
            "total_capitulos": len(capitulos),
            "total_artigos": len(artigos_finais),
            "aviso_integridade": original["aviso"],
        },
        "capitulos": capitulos,
        "artigos": artigos_finais,
        "verbetes_art_2": _extrair_verbetes(artigos_finais[1], 2),
        "verbetes_art_48": _extrair_verbetes(artigos_finais[47], 48),
    }
    return NormaExtraida.model_validate(estrutura, strict=True).model_dump()


def carregar_norma_validada(
    caminho_json: Path = CAMINHO_SAIDA_PADRAO,
    caminho_originais: Path = CAMINHO_ORIGINAIS_NORMAS,
) -> dict:
    original = registro_original_norma(caminho_originais)
    bruto = json.loads(caminho_json.read_text(encoding="utf-8"))
    validado = NormaExtraida.model_validate(bruto, strict=True).model_dump()
    if validado["metadados"]["sha256_pdf"] != original["sha256"]:
        raise ValueError("SHA-256 registrado no JSON da norma diverge de originais_normas.json")
    if validado["metadados"]["url_oficial_dou"] != original["url_oficial_dou"]:
        raise ValueError("URL oficial do DOU diverge de originais_normas.json")
    return validado


def _ancoras_blocos(numero_artigo: int, blocos: list[dict]) -> list[dict]:
    saida = []
    ctx_par = None
    ctx_inc = None
    usados: set[str] = set()
    for bloco in blocos:
        copia = dict(bloco)
        ancora = None
        if bloco["tipo"] == "paragrafo":
            if bloco["rotulo"].startswith("Parágrafo"):
                ctx_par = "par-unico"
            else:
                num_p = re.sub(r"\D+", "", bloco["rotulo"])
                ctx_par = f"par-{num_p}"
            ctx_inc = None
            ancora = f"art-{numero_artigo}-{ctx_par}"
        elif bloco["tipo"] == "inciso":
            inc_slug = f"inc-{bloco['rotulo'].lower()}"
            ctx_inc = f"{ctx_par}-{inc_slug}" if ctx_par else inc_slug
            ancora = f"art-{numero_artigo}-{ctx_inc}"
        elif bloco["tipo"] == "alinea":
            ali_slug = f"ali-{bloco['rotulo'].rstrip(')').lower()}"
            prefixo = ctx_inc or ctx_par
            ancora = f"art-{numero_artigo}-{prefixo}-{ali_slug}" if prefixo else f"art-{numero_artigo}-{ali_slug}"
        if ancora:
            if ancora in usados:
                sufixo = 2
                while f"{ancora}-{sufixo}" in usados:
                    sufixo += 1
                ancora = f"{ancora}-{sufixo}"
            usados.add(ancora)
        copia["ancora"] = ancora
        saida.append(copia)
    return saida


def carregar_leitor_norma(
    caminho_json: Path = CAMINHO_SAIDA_PADRAO,
    caminho_didatico: Path = CAMINHO_DIDATICO_PADRAO,
    caminho_originais: Path = CAMINHO_ORIGINAIS_NORMAS,
) -> dict:
    norma = carregar_norma_validada(caminho_json=caminho_json, caminho_originais=caminho_originais)
    bruto_did = json.loads(caminho_didatico.read_text(encoding="utf-8"))
    didatico = CamadaDidaticaNorma.model_validate(bruto_did, strict=True).model_dump()

    contagem_temas: dict[str, int] = {chave: 0 for chave, _ in TEMAS_FILTRO_GESTAO}
    artigos_por_cap: dict[str, list[dict]] = {c["numero_romano"]: [] for c in norma["capitulos"]}

    artigos_enriquecidos = []
    for art in norma["artigos"]:
        item = dict(art)
        item["blocos"] = _ancoras_blocos(art["numero"], art["blocos"])
        item["didatico"] = didatico["artigos"][str(art["numero"])]
        for tema in art["temas"]:
            contagem_temas[tema] = contagem_temas.get(tema, 0) + 1
        artigos_enriquecidos.append(item)
        artigos_por_cap[art["capitulo"]].append(item)

    capitulos_enriquecidos = []
    for cap in norma["capitulos"]:
        c_item = dict(cap)
        lista_arts = artigos_por_cap[cap["numero_romano"]]
        c_item["artigos"] = lista_arts
        if len(lista_arts) == 1:
            c_item["faixa_artigos"] = lista_arts[0]["rotulo"].rstrip(".")
        else:
            ini = lista_arts[0]["numero"]
            fim = lista_arts[-1]["numero"]
            c_item["faixa_artigos"] = f"Arts. {ini}{'º' if ini < 10 else ''}–{fim}"
        grupos = []
        for art in lista_arts:
            chave_sec = (art["secao"], art["secao_titulo"])
            if not grupos or grupos[-1]["chave"] != chave_sec:
                grupos.append(
                    {
                        "chave": chave_sec,
                        "secao": art["secao"],
                        "secao_titulo": art["secao_titulo"],
                        "artigos": [],
                    }
                )
            grupos[-1]["artigos"].append(art)
        for g in grupos:
            g.pop("chave", None)
        c_item["grupos_secao"] = grupos
        capitulos_enriquecidos.append(c_item)

    temas_filtro = [
        {"id": chave, "rotulo": rotulo, "total": contagem_temas[chave]}
        for chave, rotulo in TEMAS_FILTRO_GESTAO
    ]
    abnt_resolucao = (
        "BRASIL. Ministério da Educação. Conselho Nacional de Educação. Conselho Pleno. "
        "Resolução CNE/CP nº 2, de 11 de novembro de 2026. Define as Diretrizes Curriculares "
        "Nacionais para a Educação Profissional e Tecnológica. Diário Oficial da União: seção 1, "
        "Brasília, DF, p. 141, 11 nov. 2026."
    )
    return {
        **norma,
        "artigos": artigos_enriquecidos,
        "capitulos": capitulos_enriquecidos,
        "temas_filtro": temas_filtro,
        "nota_curadoria_didatica": didatico["nota_curadoria"],
        "abnt_resolucao": abnt_resolucao,
    }


def salvar_extracao(
    caminho_pdf: Path = CAMINHO_PDF_PADRAO,
    caminho_saida: Path = CAMINHO_SAIDA_PADRAO,
    caminho_originais: Path = CAMINHO_ORIGINAIS_NORMAS,
) -> dict:
    dados = extrair_do_pdf(caminho_pdf=caminho_pdf, caminho_originais=caminho_originais)
    caminho_saida.parent.mkdir(parents=True, exist_ok=True)
    caminho_saida.write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return dados


if __name__ == "__main__":
    resultado = salvar_extracao()
    print(
        f"Extraídos {resultado['metadados']['total_artigos']} artigos em "
        f"{resultado['metadados']['total_capitulos']} capítulos "
        f"({len(resultado['verbetes_art_2'])} verbetes no art. 2º) -> {CAMINHO_SAIDA_PADRAO}"
    )

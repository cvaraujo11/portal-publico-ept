import csv
import json
import re
import runpy
from datetime import date, timedelta
from html import unescape
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest
import yaml

BASE = Path(__file__).resolve().parents[1]
PUBLICO = BASE / "publico"
UFS = "AC AL AM AP BA CE DF ES GO MA MG MS MT PA PB PE PI PR RJ RN RO RR RS SC SE SP TO".split()


def mod_gerar():
    return runpy.run_path(str(BASE / "gerar.py"))


def slugs_origem(secao):
    saida = []
    for p in sorted((BASE / "conteudo" / secao).glob("*.md")):
        linhas = p.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
        fim = linhas[1:].index("---") + 1
        fm = yaml.safe_load("\n".join(linhas[1:fim]))
        saida.append(fm.get("slug") or p.stem)
    return sorted(saida)


def test_eventos_publicados():
    gerar = runpy.run_path(str(BASE / "gerar.py"))
    dados = json.loads((PUBLICO / "dados.json").read_text())
    assert dados["eventos"] == gerar["eventos"]()
    assert len({(i["uf"], i["data"], i["processo"], i["etapa"]) for i in dados["eventos"]}) == len(
        dados["eventos"]
    )


def test_publicacao_limitada_ao_catalogo():
    dados = json.loads((PUBLICO / "dados.json").read_text())
    html = (PUBLICO / "index.html").read_text()
    html_local = (BASE / "index.html").read_text()
    for texto in (html, html_local):
        assert "../planos/" not in texto
        assert "curriculo-claudio" not in texto
    permitidos = {
        "estados/index.html",
        "estados/rn/casos/expansao-ept/index.html",
        *(f"estados/{uf.lower()}/index.html" for uf in UFS),
        "index.html",
        "dados.json",
        "indicadores.schema.json",
        "executores.schema.json",
        "detalhes.schema.json",
        "feed.xml",
        "estilo.css",
        "portal.js",
        "explorar.js",
        "leitor_norma.js",
        "caderno.js",
        "casos.js",
        "glossario_norma.js",
        "regua_vigencia.js",
        "simulador_carga.js",
        "fonte-rr-2027-p54.webp",
        *(f"fonte-rn-2027-p{n}.webp" for n in (3, 19, 25, 35, 111)),
        "sobre/index.html",
        "normas/index.html",
        "normas/resolucao-cne-cp-2-2026/index.html",
        "normas/resolucao-cne-cp-2-2026/glossario/index.html",
        "normas/resolucao-cne-cp-2-2026/vigencia/index.html",
        "normas/resolucao-cne-cp-2-2026/fichas-e-simulador/index.html",
        "noticias/index.html",
        "materias/index.html",
    }
    for secao in ("noticias", "materias"):
        for slug in slugs_origem(secao):
            permitidos.add(f"{secao}/{slug}/index.html")
    for item in dados["planos"]:
        assert 1 <= int(item["pagina"]) <= item["paginas"]
        assert item["imagem"].endswith(".webp")
        assert item["imagem"] in html
        permitidos.add(item["imagem"])
        for fonte in item["fontes_indicadores"]:
            assert 1 <= fonte["pagina"] <= item["paginas"]
            assert fonte["imagem"].endswith(".webp")
            assert fonte["imagem"] in html
            permitidos.add(fonte["imagem"])
    reais_arquivos = {p.relative_to(PUBLICO).as_posix() for p in PUBLICO.rglob("*") if p.is_file()}
    assert reais_arquivos == permitidos
    assert not list(BASE.glob(".build-publico-*"))


def test_escopo_editorial():
    dados = json.loads((PUBLICO / "dados.json").read_text())
    assert {item["etapa"] for item in dados["eventos"]} == {"Edital"}
    assert {item["periodo"] for item in dados["planos"]} == {"2027"}
    with (BASE / "eventos.csv").open(encoding="utf-8") as f:
        assert {r["etapa"] for r in csv.DictReader(f)} == {"Edital"}
    proibidos = (
        "convocaç",
        "convocado",
        "homologaç",
        "resultado final",
        "aprovados",
        "folha de pagamento",
    )
    campos_evento = ("processo", "resumo", "etapa", "titulo", "fonte", "forma")
    for item in dados["eventos"]:
        texto = " ".join(str(item[k]) for k in campos_evento).casefold()
        for termo in proibidos:
            assert termo not in texto
    for ficha in dados["formas"]:
        texto = " ".join(str(v) for v in ficha.values()).casefold()
        for termo in proibidos:
            assert termo not in texto


def test_verificacao_pii_cobre_toda_pasta_publica():
    import runpy

    verificador = runpy.run_path(str(BASE / "checar_pii.py"))
    assert verificador["verificar_diretorio"](PUBLICO) == []
    assert verificador["verificar_texto"]((BASE / "index.html").read_text(), "local") == []
    assert "curriculo*.pdf" in (BASE / ".gitignore").read_text()
    assert not [p for p in PUBLICO.rglob("*") if "curriculo" in p.name.lower()]
    sintetico = verificador["verificar_texto"]("CPF 123.456.789-09, a@b.com, (75) 99999-1234", "teste")
    assert len(sintetico) >= 3


def test_comparativo_reproduzivel():
    gerar = runpy.run_path(str(BASE / "gerar.py"))
    dados = json.loads((PUBLICO / "dados.json").read_text())
    por_uf = {plano["uf"]: plano["indicadores"] for plano in dados["planos"]}
    assert len(por_uf) == len(dados["planos"]) == 19
    assert por_uf == gerar["indicadores"]()
    assert por_uf["GO"]["turmas"]["valor"] is None
    assert por_uf["PE"]["expansao"]["valor"] is None
    assert por_uf["AL"]["expansao"]["valor"] == 18420
    assert por_uf["SE"]["turmas"]["valor"] == 158
    assert por_uf["RN"]["recursos_ept"]["valor"] == 14997973374
    for plano in dados["planos"]:
        paginas = {i["pagina"] for i in plano["fontes_indicadores"]}
        for campo in ("expansao", "direta", "parcerias", "turmas", "recursos_ept"):
            medida = plano["indicadores"][campo]
            assert set(medida["paginas"]) <= paginas
            assert (medida["valor"] is None) == bool(medida["motivo"])


def test_detalhamento():
    dados = json.loads((PUBLICO / "dados.json").read_text())
    fichas = {p["uf"]: p["detalhes"] for p in dados["planos"]}
    assert fichas == json.loads((BASE / "detalhamento.json").read_text())
    assert not fichas["MG"]["ofertas"]
    for uf in ("GO", "BA", "RN", "RS", "PE"):
        assert not any(r["curso"] and r["escola"] for r in fichas[uf]["ofertas"])
    for uf, total in {"AM": 12600, "BA": 43260, "GO": 27269, "RN": 12841, "RS": 18650}.items():
        escola = [r for r in fichas[uf]["ofertas"] if r["escola"]]
        assert sum(r["vagas_ou_matriculas"] for r in escola) == total
    for uf, ficha in fichas.items():
        for eixo in ficha["eixos"].values():
            assert eixo["inferido"] == (eixo["uf"] != uf)
    assert any(r["municipio"] == "Aquidabã" and r["curso"] == "Agricultura" for r in fichas["SE"]["ofertas"])


def test_cronogramas_e_totais():
    dados = json.loads((PUBLICO / "dados.json").read_text())
    esperado = dict(
        AC=19245189733,
        AP=12682257951,
        CE=34718171823,
        ES=24965846569,
        RJ=133870935680,
        RO=17914129500,
        RR=16800000000,
        AL=9958964700,
        AM=13890571449,
        BA=37618827042,
        GO=27253963408,
        MG=128558853722,
        PB=24000000000,
        PE=29525929000,
        RS=46120544138,
        SE=14870599922,
        SP=199740548719,
        TO=13618589426,
    )
    for p in dados["planos"]:
        itens = p["detalhes"]["investimentos"]
        assert itens
        if p["uf"] == "RN":
            assert [a["pagina"] for a in itens if a["centavos"] is None] == [111]
        else:
            assert sum(a["centavos"] for a in itens if a["categoria"] != "Contrapartida") == esperado[p["uf"]]
        for a in itens:
            if a["meses"] is None:
                assert a["motivo_meses"]
            else:
                assert set(a["meses"]) <= set(range(1, 13))
            if p["uf"] == "RS":
                assert a["bimestres"] and not a["meses"]


def test_matrizes_de_2027():
    planos = {p["uf"]: p for p in json.loads((PUBLICO / "dados.json").read_text())["planos"]}
    for uf, linhas, vagas, meta in [
        ("AC", 237, 8600, 8520),
        ("AP", 104, 5160, 5170),
        ("CE", 419, 24660, 22635),
        ("RJ", 509, 24908, 24908),
        ("RO", 104, 5390, 5390),
        ("SP", 4303, 368815, 368815),
        ("TO", 52, 3510, 3510),
    ]:
        ficha = planos[uf]["detalhes"]
        assert len(ficha["ofertas"]) == linhas
        assert sum(o["vagas_ou_matriculas"] for o in ficha["ofertas"]) == vagas
        assert planos[uf]["indicadores"]["expansao"]["valor"] == meta
        if vagas != meta:
            assert f"{vagas:,}".replace(",", ".") in ficha["nota"]
    assert planos["AP"]["indicadores"]["recursos_ept"]["valor"] == 12682257951
    assert planos["RR"]["indicadores"]["recursos_ept"]["valor"] == 16398270678
    assert planos["ES"]["indicadores"]["expansao"]["valor"] == 2640
    assert min(o["pagina"] for o in planos["AC"]["detalhes"]["ofertas"]) == 27
    assert any(o.get("eixo_declarado") for o in planos["CE"]["detalhes"]["ofertas"])


def test_formas_por_uf():
    dados = json.loads((PUBLICO / "dados.json").read_text())
    fichas = dados["formas"]
    assert sorted(f["uf"] for f in fichas) == UFS
    assert all(all(f.values()) for f in fichas)
    for pasta in [BASE, PUBLICO]:
        html = (pasta / "index.html").read_text()
        assert 'href="#formas"' in html
        for f in fichas:
            url = f["url"]
            if f["uf"] == "RR":
                assert f["forma"] == "Planejamento de pessoal"
                assert (PUBLICO / url).is_file()
                if pasta == BASE:
                    url = "publico/" + url
            else:
                assert url.startswith("https://")
            assert f'href="{url}"' in html


def test_peso_e_ancoras_sem_javascript():
    publico_html = (PUBLICO / "index.html").read_text()
    local_html = (BASE / "index.html").read_text()
    assert len(publico_html.encode("utf-8")) < 300_000
    assert "const planos=" not in publico_html
    for html in (publico_html, local_html):
        for ancora in ("#formas", "#planos", "#explorar", "#inicio"):
            assert f'href="{ancora}"' in html
        assert '<a class="pular" href="#conteudo">Pular para o conteúdo</a>' in html
        assert 'id="conteudo"' in html
        assert 'href="sobre/index.html"' in html or 'href="publico/sobre/index.html"' in html
        for secao_id in ("inicio", "formas", "planos", "explorar"):
            m = re.search(rf'<section[^>]*id="{secao_id}"[^>]*>', html)
            assert m and "hidden" not in m.group(0)
    assert "noindex" not in publico_html
    assert '<meta name="robots" content="noindex">' in local_html
    assert 'data-url-dados="dados.json"' in publico_html
    assert 'data-url-dados="publico/dados.json"' in local_html
    assert "<em>Edital</em>" not in publico_html
    assert "motivo-celula" in publico_html
    assert "R$ 192,5 mi" in publico_html
    assert "R$ 192.451.897,33" in publico_html


def test_contas_de_reais_compactos():
    g = mod_gerar()
    assert g["reais_compacto"](19245189733) == "R$ 192,5 mi"
    assert g["reais_compacto"](199740548719) == "R$ 2 bi"
    assert g["reais_compacto"](19250000000000) == "R$ 192,5 bi"
    assert g["reais_compacto"](None) == "—"


def test_markdown_frontmatter_seguranca_e_validacao(tmp_path):
    g = mod_gerar()
    md = g["MarkdownIt"]("commonmark", {"html": False}).enable("table")
    base_ok = {
        "titulo": "Título de teste",
        "data": "29/12/2026",
        "tipo": "Matéria",
        "resumo": "Resumo de teste.",
        "fontes": ["Fonte bibliográfica sem link"],
        "tags": ["ept"],
    }
    corpo = "## Seção A\n\nTexto.\n\n## Seção A\n\n<script>alert(1)</script>\n"

    def escrever(nome, dados, corpo_texto=corpo):
        p = tmp_path / nome
        p.write_text(
            "---\n" + yaml.safe_dump(dados, allow_unicode=True) + "---\n" + corpo_texto, encoding="utf-8"
        )
        return p

    art = g["ler_markdown"](escrever("valido.md", base_ok), "materias", md, "29/12/2026")
    assert art["data_br"] == "29/12/2026"
    assert [s["id"] for s in art["sumario"][:2]] == ["secao-a", "secao-a-2"]
    assert "<script>" not in art["html"]
    assert "&lt;script&gt;" in art["html"]
    assert "SOUZA, Cláudio Vinícius Araújo de." in art["abnt"]
    assert art["url_canonica"] in art["abnt"]

    faltando = {k: v for k, v in base_ok.items() if k != "resumo"}
    with pytest.raises(ValueError, match="resumo"):
        g["ler_markdown"](escrever("sem-resumo.md", faltando), "materias", md, "29/12/2026")
    with pytest.raises(ValueError, match="Slug"):
        g["ler_markdown"](
            escrever("slug-ruim.md", {**base_ok, "slug": "Slug Com Espaço"}), "materias", md, "29/12/2026"
        )
    with pytest.raises(ValueError, match="URL"):
        g["ler_markdown"](
            escrever("url-ruim.md", {**base_ok, "fontes": [{"titulo": "x", "url": "javascript:alert(1)"}]}),
            "materias",
            md,
            "29/12/2026",
        )
    with pytest.raises(ValueError, match="Data"):
        g["ler_markdown"](
            escrever("data-ruim.md", {**base_ok, "data": "31/02/2026"}), "materias", md, "29/12/2026"
        )
    ano = g["ler_markdown"](escrever("ano.md", {**base_ok, "data": "2026"}), "materias", md, "29/12/2026")
    assert ano["data_br"] == "2026"


def test_paginas_editoriais_og_canonical_abnt_e_indice():
    dados = json.loads((PUBLICO / "dados.json").read_text())
    esperado = {
        "noticias": slugs_origem("noticias"),
        "materias": slugs_origem("materias"),
    }
    assert esperado["noticias"] and esperado["materias"]
    for secao, slugs in esperado.items():
        indice = (PUBLICO / secao / "index.html").read_text()
        for slug in slugs:
            arq = PUBLICO / secao / slug / "index.html"
            assert arq.is_file()
            assert f"{secao}/{slug}/index.html" in indice
            html = arq.read_text()
            canonica = f"https://portalept.terrasolta.eco.br/{secao}/{slug}/"
            assert f'<link rel="canonical" href="{canonica}">' in html
            assert '<meta property="og:title"' in html
            assert f'<meta property="og:url" content="{canonica}">' in html
            assert '<meta property="og:type" content="article">' in html
            assert "noindex" not in html
            assert "Copiar referência ABNT" in html
            pre = re.search(r'<pre id="abnt-texto"[^>]*>(.*?)</pre>', html, re.S).group(1)
            assert canonica in pre and "Disponível em:" in pre
            assert 'id="fontes"' in html
            assert 'class="sumario"' in html
            assert 'href="../sobre/index.html"' not in html  # usa ../../sobre
            assert 'href="../../sobre/index.html"' in html
            assert 'href="../../normas/index.html"' in html
    assert "11/11/2026" in (PUBLICO / "normas/index.html").read_text()
    assert dados["planos"]


def test_normas_sobre_independencia_e_prazos():
    normas = (PUBLICO / "normas/index.html").read_text()
    for data in ("11/11/2026", "10/05/2027", "11/11/2028", "31/12/2030"):
        assert data in normas
    assert "75 artigos" in normas
    assert "Diário Oficial da União" in normas
    assert "prevalece sempre o texto oficial" in normas
    assert date(2026, 11, 11) + timedelta(days=180) == date(2027, 5, 10)

    sobre = (PUBLICO / "sobre/index.html").read_text()
    for trecho in (
        "Cláudio Vinícius Araújo de Souza",
        "Gestão na Educação Profissional e Tecnológica",
        "Instituto Federal Baiano",
        "Independência editorial",
        "Ministério da Educação (MEC)",
        "Conselho Nacional de Educação (CNE)",
        "prevalece sempre o texto oficial",
        "github.com/cvaraujo11",
        "linkedin.com/in/claudio-vinicius-araujo-de-souza",
        'href="../index.html#metodo"',
    ):
        assert trecho in sobre
    publico_index = (PUBLICO / "index.html").read_text()
    assert 'href="sobre/index.html"' in publico_index


def test_feed_rss_consistente_com_paginas():
    arvore = ET.parse(PUBLICO / "feed.xml")
    raiz = arvore.getroot()
    assert raiz.tag == "rss"
    canal = raiz.find("channel")
    assert canal.findtext("language") == "pt-BR"
    itens = canal.findall("item")
    links = [it.findtext("link") for it in itens]
    assert len(links) == len(set(links))
    assert any("/noticias/" in link for link in links)
    assert any("/materias/" in link for link in links)
    for it in itens:
        link = it.findtext("link")
        assert link.startswith("https://portalept.terrasolta.eco.br/")
        rel = link.removeprefix("https://portalept.terrasolta.eco.br/")
        secao, slug, vazio = rel.split("/")
        assert secao in ("noticias", "materias") and vazio == ""
        assert it.findtext("guid") == link
        html = (PUBLICO / secao / slug / "index.html").read_text()
        titulo = it.findtext("title")
        assert titulo in html
        indice = (PUBLICO / secao / "index.html").read_text()
        assert f"{secao}/{slug}/index.html" in indice


def test_sintaxe_javascript_classica_se_node_disponivel():
    import shutil
    import subprocess

    node = shutil.which("node")
    if not node:
        pytest.skip("node não instalado")
    codigo = (
        "const vm=require('vm'),fs=require('fs');"
        "for (const f of process.argv.slice(1)) new vm.Script(fs.readFileSync(f,'utf8'),{filename:f});"
    )
    r = subprocess.run(
        [
            node,
            "-e",
            codigo,
            "portal.js",
            "explorar.js",
            "leitor_norma.js",
            "caderno.js",
            "casos.js",
            "glossario_norma.js",
            "regua_vigencia.js",
            "simulador_carga.js",
        ],
        cwd=BASE,
        capture_output=True,
        text=True,
        check=False,
    )
    assert r.returncode == 0, r.stderr


def test_resolucao_2_2026_extracao_e_integridade(tmp_path):
    ext = runpy.run_path(str(BASE / "extrair_resolucao.py"))
    originais = json.loads((BASE / "originais_normas.json").read_text(encoding="utf-8"))
    reg = originais["resolucao-cne-cp-2-2026"]

    assert "/normas/*.pdf" in (BASE / ".gitignore").read_text(encoding="utf-8")
    assert not list(PUBLICO.rglob("*.pdf"))

    dados = ext["carregar_norma_validada"]()
    meta = dados["metadados"]
    assert meta["sha256_pdf"] == reg["sha256"]
    assert len(meta["sha256_pdf"]) == 64
    assert meta["url_oficial_dou"].startswith("https://www.in.gov.br/")
    assert meta["url_oficial_mec"].startswith("https://www.gov.br/mec/")
    assert meta["total_paginas"] == 35
    assert meta["total_capitulos"] == 14
    assert meta["total_artigos"] == 75
    assert meta["data_publicacao"] == "11/11/2026"
    assert meta["assinatura"] == "CESAR CALLEGARI"

    assert [c["numero_romano"] for c in dados["capitulos"]] == ext["CAPITULOS_ROMANOS"]
    assert [a["numero"] for a in dados["artigos"]] == list(range(1, 76))
    assert len(dados["verbetes_art_2"]) == 29
    assert [v["inciso"] for v in dados["verbetes_art_2"]] == ext["INCISOS_ART_2"]
    assert len(dados["verbetes_art_48"]) == 8

    for art in dados["artigos"]:
        assert 1 <= art["pagina_inicial"] <= art["pagina_final"] <= 35
        assert art["temas"]
        assert "=== PAGE" not in art["texto"]
        assert "\ufffe" not in art["texto"] and "\ufffd" not in art["texto"]
        assert "CESAR CALLEGARI" not in art["texto"]
    assert "pós-graduação" in dados["artigos"][1]["texto"]
    assert dados["artigos"][27]["pagina_inicial"] == 14 and dados["artigos"][27]["pagina_final"] == 15
    assert dados["artigos"][74]["pagina_inicial"] == 35

    normas_html = unescape((PUBLICO / "normas/index.html").read_text(encoding="utf-8"))
    assert meta["url_oficial_dou"] in normas_html
    assert meta["url_oficial_mec"] in normas_html

    caminho_pdf = BASE / reg["arquivo"]
    if caminho_pdf.is_file():
        reextraido = ext["extrair_do_pdf"](caminho_pdf)
        assert dados == reextraido

    adulterado = json.loads(json.dumps(dados))
    adulterado["metadados"]["sha256_pdf"] = "0" * 64
    arq_ruim = tmp_path / "adulterado.json"
    arq_ruim.write_text(json.dumps(adulterado), encoding="utf-8")
    with pytest.raises(ValueError, match="SHA-256"):
        ext["carregar_norma_validada"](caminho_json=arq_ruim)

    com_artefato = json.loads(json.dumps(dados))
    com_artefato["artigos"][74]["blocos"][0]["texto"] += " CESAR CALLEGARI"
    com_artefato["artigos"][74]["texto"] = com_artefato["artigos"][74]["blocos"][0]["texto"]
    arq_artefato = tmp_path / "artefato.json"
    arq_artefato.write_text(json.dumps(com_artefato), encoding="utf-8")
    with pytest.raises(ValueError, match="Assinatura|Artefato"):
        ext["carregar_norma_validada"](caminho_json=arq_artefato)


def test_leitor_resolucao_dupla_camada_e_busca():
    import shutil
    import subprocess

    arq = PUBLICO / "normas/resolucao-cne-cp-2-2026/index.html"
    assert arq.is_file()
    texto = arq.read_text(encoding="utf-8")

    canonica = "https://portalept.terrasolta.eco.br/normas/resolucao-cne-cp-2-2026/"
    assert f'<link rel="canonical" href="{canonica}">' in texto
    assert f'<meta property="og:url" content="{canonica}">' in texto
    assert "prevalece sempre o texto oficial" in texto
    assert 'id="abnt-resolucao"' in texto
    assert "Copiar referência ABNT" in texto

    ids = re.findall(r'\bid="([^"]+)"', texto)
    assert len(ids) == len(set(ids)), "IDs duplicados no leitor da norma"
    for n in range(1, 76):
        m = re.search(rf'<article[^>]*\bid="art-{n}"[^>]*>', texto)
        assert m and "hidden" not in m.group(0)
    for ancora_util in ("art-50", "art-28-par-2", "art-71-par-unico", "art-2-inc-xxv"):
        assert f'id="{ancora_util}"' in texto

    blocos_oficiais = re.findall(r'<div class="camada-oficial"[^>]*>(.*?)</div>\s*<aside class="camada-didatica"', texto, re.S)
    blocos_didaticos = re.findall(r'<aside class="camada-didatica"[^>]*>(.*?)</aside>', texto, re.S)
    assert len(blocos_oficiais) == 75
    assert len(blocos_didaticos) == 75
    campos_didaticos = (
        "Em linguagem clara",
        "O que exige na gestão",
        "Prazo e responsável",
        "Exemplo prático",
    )
    for bo in blocos_oficiais:
        for campo in campos_didaticos:
            assert f"<dt>{campo}</dt>" not in bo
        assert "PDF p." in bo or "PDF pp." in bo
    for bd in blocos_didaticos:
        for campo in campos_didaticos:
            assert f"<dt>{campo}</dt>" in bd

    for tema in (
        "PPC/PPP",
        "formatos de oferta",
        "carga horária",
        "estágio/prática",
        "avaliação",
        "certificação",
        "docência",
        "dados/LGPD",
        "transição",
    ):
        assert f'<option value="{tema}">' in texto
    assert len(re.findall(r'class="copiar-link-artigo\b', texto)) == 75
    assert ":target" in (PUBLICO / "estilo.css").read_text(encoding="utf-8")

    node = shutil.which("node")
    if node:
        script = (
            "const assert=require('assert'),L=require('./leitor_norma.js');"
            "const frase='O estágio profissional supervisionado e a prática profissional.';"
            "const r=L.localizarIntervalos(frase,L.tokenizarConsulta('estagio pratica'));"
            "assert.strictEqual(r.ocorrencias,2);"
            "assert.deepStrictEqual(r.intervalos.map(([i,f])=>frase.slice(i,f)),['estágio','prática']);"
            "assert.strictEqual(L.avaliarArtigo({capitulo:'XII',temas:['formatos de oferta','carga horária'],"
            "texto:'Art. 50. mínimo 70% presencial'},{consulta:'70% presencial',tema:'carga horária',capitulo:'XII'}),true);"
            "assert.strictEqual(L.avaliarArtigo({capitulo:'XII',temas:['formatos de oferta'],"
            "texto:'Art. 50.'},{consulta:'',tema:'docência',capitulo:''}),false);"
        )
        proc = subprocess.run([node, "-e", script], cwd=BASE, capture_output=True, text=True, check=False)
        assert proc.returncode == 0, proc.stderr


def test_glossario_29_verbetes_ocorrencias_e_fidelidade_inline():
    ext = runpy.run_path(str(BASE / "extrair_resolucao.py"))
    gl_mod = runpy.run_path(str(BASE / "glossario_resolucao.py"))
    norma = ext["carregar_leitor_norma"]()
    glossario = gl_mod["montar_glossario"](norma)

    assert len(glossario["verbetes_art_2"]) == 29
    assert [v["inciso"] for v in glossario["verbetes_art_2"]] == ext["INCISOS_ART_2"]
    assert len(glossario["verbetes_art_48"]) == 8
    assert [v["inciso"] for v in glossario["verbetes_art_48"]] == ext["INCISOS_ART_48"]

    # Exemplo nominal da issue #7: "itinerário formativo profissional" nos arts. 1º, 6º, 7º, 9º, 17º etc.
    itinerario = glossario["por_chave"][(2, "XXI")]
    exatas_it = {o["numero"] for o in itinerario["ocorrencias_exatas"]}
    proximas_it = {o["numero"] for o in itinerario["ocorrencias_proximas"]}
    assert {7, 9} <= exatas_it
    assert {1, 6, 17} <= proximas_it
    assert not (exatas_it & proximas_it)

    arq_glossario = PUBLICO / "normas/resolucao-cne-cp-2-2026/glossario/index.html"
    arq_leitor = PUBLICO / "normas/resolucao-cne-cp-2-2026/index.html"
    assert arq_glossario.is_file()
    html_glossario = arq_glossario.read_text(encoding="utf-8")
    html_leitor = arq_leitor.read_text(encoding="utf-8")

    canonica = "https://portalept.terrasolta.eco.br/normas/resolucao-cne-cp-2-2026/glossario/"
    assert f'<link rel="canonical" href="{canonica}">' in html_glossario
    ids_glossario = re.findall(r'\bid="([^"]+)"', html_glossario)
    assert len(ids_glossario) == len(set(ids_glossario))
    ids_leitor = set(re.findall(r'\bid="([^"]+)"', html_leitor))

    # Definições literais idênticas à extração validada do PDF
    defs_renderizadas = [
        unescape(t)
        for t in re.findall(r'<p class="texto-definicao-literal">(.*?)</p>', html_glossario, re.S)
    ]
    defs_esperadas = [v["definicao"] for v in norma["verbetes_art_2"] + norma["verbetes_art_48"]]
    assert len(defs_renderizadas) == 37
    assert defs_renderizadas == defs_esperadas

    # Todos os links de ocorrência e de origem apontam para âncoras válidas do leitor
    ancoras_referenciadas = re.findall(r'href="\.\./index\.html#([^"]+)"', html_glossario)
    assert len(ancoras_referenciadas) >= 80
    for anc in ancoras_referenciadas:
        assert anc in ids_leitor, f"Âncora inválida referenciada pelo glossário: {anc}"

    # Comparações didáticas presentes em bloco separado das definições oficiais
    for titulo_par in (
        "PPC × PPP × PPCP",
        "Eixo tecnológico × Área tecnológica",
        "Estágio profissional supervisionado × Prática profissional supervisionada",
        "Educação a distância (EaD) × Educação mediada por tecnologia",
    ):
        assert titulo_par in html_glossario
    for bloco_def in re.findall(r'<div class="definicao-oficial-verbete">(.*?)</div>', html_glossario, re.S):
        assert "PPC × PPP × PPCP" not in bloco_def

    # Destaque discreto nos artigos do leitor sem alterar um único caractere do texto oficial
    links_termos = re.findall(
        r'<a class="termo-definido" href="glossario/index\.html#([^"]+)" title="([^"]+)"[^>]*>',
        html_leitor,
    )
    assert len(links_termos) >= 100
    set_ids_glossario = set(ids_glossario)
    for vid, tip in links_termos:
        assert vid in set_ids_glossario, f"Termo destacado aponta para verbete inexistente: {vid}"
        assert unescape(tip).startswith(("Art. 2º, inc. ", "Art. 48, inc. "))

    paragrafos_leitor = [
        unescape(re.sub(r"<[^>]+>", "", p))
        for p in re.findall(r'<p class="disp-bloco[^"]*"[^>]*>(.*?)</p>', html_leitor, re.S)
    ]
    blocos_literais_pdf = [b["texto"] for art in norma["artigos"] for b in art["blocos"]]
    assert paragrafos_leitor == blocos_literais_pdf


def test_regua_vigencia_prazos_revogacoes_e_direito_adquirido():
    import shutil
    import subprocess

    ext = runpy.run_path(str(BASE / "extrair_resolucao.py"))
    pr_mod = runpy.run_path(str(BASE / "prazos_resolucao.py"))
    norma = ext["carregar_leitor_norma"]()
    regua = pr_mod["calcular_regua_resolucao"](norma)

    assert regua["datas"] == {
        "publicacao_iso": "2026-11-11",
        "publicacao_br": "11/11/2026",
        "normas_estaduais_iso": "2027-05-10",
        "normas_estaduais_br": "10/05/2027",
        "adequacao_cursos_iso": "2028-11-11",
        "adequacao_cursos_br": "11/11/2028",
        "transicao_docente_iso": "2030-12-31",
        "transicao_docente_br": "31/12/2030",
    }
    assert date(2026, 11, 11) + timedelta(days=180) == date(2027, 5, 10)
    assert [r["inciso"] for r in regua["revogacoes"]] == ["I", "II", "III", "IV", "V"]
    assert len(regua["prazos_experimentais"]) == 2

    # Fonte única: templates Jinja não trazem datas de transição digitadas manualmente
    for tpl in ("normas.html.j2", "vigencia_norma.html.j2", "_regua_vigencia.html.j2"):
        conteudo_tpl = (BASE / tpl).read_text(encoding="utf-8")
        for data_fixa in ("10/05/2027", "11/11/2028", "31/12/2030"):
            assert data_fixa not in conteudo_tpl, f"Data {data_fixa} digitada à mão em {tpl}"

    html_leitor = (PUBLICO / "normas/resolucao-cne-cp-2-2026/index.html").read_text(encoding="utf-8")
    ids_leitor = set(re.findall(r'(?<![-\w])id="([^"]+)"', html_leitor))

    arq_vigencia = PUBLICO / "normas/resolucao-cne-cp-2-2026/vigencia/index.html"
    assert arq_vigencia.is_file()
    html_vigencia = arq_vigencia.read_text(encoding="utf-8")
    html_normas = (PUBLICO / "normas/index.html").read_text(encoding="utf-8")

    canonica = "https://portalept.terrasolta.eco.br/normas/resolucao-cne-cp-2-2026/vigencia/"
    assert f'<link rel="canonical" href="{canonica}">' in html_vigencia

    ancoras_esperadas = (
        "art-75",
        "art-70",
        "art-73",
        "art-71",
        "art-71-par-unico",
        "art-72",
        "art-74",
        "art-47-inc-iv",
        "art-47-par-5",
        "art-47-par-8",
        "art-57-par-7",
    )
    for anc in ancoras_esperadas:
        assert anc in ids_leitor
        assert f"#{anc}" in html_vigencia
        assert f"#{anc}" in html_normas

    for doc in (html_vigencia, html_normas):
        for data_br in ("11/11/2026", "10/05/2027", "11/11/2028", "31/12/2030"):
            assert data_br in doc
        assert "Direito adquirido dos estudantes matriculados" in doc
        assert "Resolução CNE/CP nº 1, de 5 de janeiro de 2021" in doc
        assert "PDF p. 35" in doc

    ancoras_ref_vigencia = re.findall(r'href="\.\./index\.html#([^"]+)"', html_vigencia)
    assert len(ancoras_ref_vigencia) >= 15
    for anc in ancoras_ref_vigencia:
        assert anc in ids_leitor

    node = shutil.which("node")
    if node:
        script = (
            "const assert=require('assert'),R=require('./regua_vigencia.js');"
            "const vig=R.calcularEstadoMarco({tipo:'vigencia',inicioIso:'2026-11-11',alvoIso:'2026-11-11',hojeIso:'2026-12-30'});"
            "assert.strictEqual(vig.estado,'em-vigor');"
            "assert.ok(vig.texto.includes('49 dias'));"
            "const p180=R.calcularEstadoMarco({tipo:'prazo',inicioIso:'2026-11-11',alvoIso:'2027-05-10',hojeIso:'2026-12-30'});"
            "assert.strictEqual(p180.diasRestantes,131);"
            "assert.strictEqual(p180.percentualDecorrido,27);"
            "const hoje=R.calcularEstadoMarco({tipo:'prazo',inicioIso:'2026-11-11',alvoIso:'2027-05-10',hojeIso:'2027-05-10'});"
            "assert.strictEqual(hoje.selo,'Vence hoje');"
            "const enc=R.calcularEstadoMarco({tipo:'prazo',inicioIso:'2026-11-11',alvoIso:'2027-05-10',hojeIso:'2027-05-15'});"
            "assert.strictEqual(enc.estado,'encerrado');"
            "assert.ok(enc.texto.includes('5 dias'));"
        )
        proc = subprocess.run([node, "-e", script], cwd=BASE, capture_output=True, text=True, check=False)
        assert proc.returncode == 0, proc.stderr


def test_fichas_didaticas_e_simulador_carga_horaria():
    import shutil
    import subprocess

    ext = runpy.run_path(str(BASE / "extrair_resolucao.py"))
    fg_mod = runpy.run_path(str(BASE / "fichas_gestao.py"))
    norma = ext["carregar_leitor_norma"]()
    fichas_dados = fg_mod["carregar_fichas_gestao"](norma)

    assert len(fichas_dados["fichas"]) == 10
    assert [f["ordem"] for f in fichas_dados["fichas"]] == list(range(1, 11))

    arq_fichas = PUBLICO / "normas/resolucao-cne-cp-2-2026/fichas-e-simulador/index.html"
    assert arq_fichas.is_file()
    html_fichas = arq_fichas.read_text(encoding="utf-8")
    html_leitor = (PUBLICO / "normas/resolucao-cne-cp-2-2026/index.html").read_text(encoding="utf-8")
    ids_leitor = set(re.findall(r'(?<![-\w])id="([^"]+)"', html_leitor))

    canonica = "https://portalept.terrasolta.eco.br/normas/resolucao-cne-cp-2-2026/fichas-e-simulador/"
    assert f'<link rel="canonical" href="{canonica}">' in html_fichas
    assert "finalidade exclusivamente didática" in html_fichas
    assert "prevalece sempre o texto oficial" in html_fichas

    ids_fichas = re.findall(r'(?<![-\w])id="([^"]+)"', html_fichas)
    assert len(ids_fichas) == len(set(ids_fichas))
    for ordem in range(1, 11):
        assert f'id="ficha-{ordem}"' in html_fichas
    ancoras_ref = re.findall(r'href="\.\./index\.html#([^"]+)"', html_fichas)
    assert len(ancoras_ref) >= 35
    for anc in ancoras_ref:
        assert anc in ids_leitor, f"Âncora inválida nas fichas/simulador: {anc}"

    node = shutil.which("node")
    if node:
        script = r"""
const assert = require('assert');
const { simularCargaHoraria } = require('./simulador_carga.js');

// 1. Presencial: caso-limite de exatamente 70% válido; 69,9% inválido; integrado exige 100%
let r = simularCargaHoraria({
  cargaTotal: 1000, formato: 'presencial', formaArticulacao: 'subsequente_concomitante',
  horasPresenciais: 700, horasSincronasMediadas: 100, horasDemais: 200,
});
assert.strictEqual(r.valido, true, 'Exatamente 70% presencial deve ser válido no presencial');

r = simularCargaHoraria({
  cargaTotal: 1000, formato: 'presencial', formaArticulacao: 'subsequente_concomitante',
  horasPresenciais: 699, horasSincronasMediadas: 101, horasDemais: 200,
});
assert.strictEqual(r.valido, false, '69,9% deve reprovar no formato presencial');

r = simularCargaHoraria({
  cargaTotal: 1200, formato: 'presencial', formaArticulacao: 'integrada_intercomplementar',
  horasPresenciais: 960, horasSincronasMediadas: 120, horasDemais: 120,
});
assert.strictEqual(r.valido, false, 'Integrado diurno não admite parcela EaD');

r = simularCargaHoraria({
  cargaTotal: 1200, formato: 'presencial', formaArticulacao: 'integrada_intercomplementar',
  horasPresenciais: 1200, horasSincronasMediadas: 0, horasDemais: 0,
});
assert.strictEqual(r.valido, true);

// 2. Semipresencial: caso-limite de exatamente 30% + 20% sem sobreposição (válido)
r = simularCargaHoraria({
  cargaTotal: 1000, formato: 'semipresencial',
  horasPresenciais: 300, horasSincronasMediadas: 200, horasDemais: 500,
});
assert.strictEqual(r.valido, true, 'Exatamente 30% presencial + 20% síncrona mediada sem sobreposição deve passar');

// 3. Semipresencial: sobreposição indevida (tentar usar os mesmos 30% presenciais para cobrir os 20% do inc. II)
r = simularCargaHoraria({
  cargaTotal: 1000, formato: 'semipresencial',
  horasPresenciais: 300, horasSincronasMediadas: 0, horasDemais: 700,
});
assert.strictEqual(r.valido, false, '30% presencial + 0% síncrona mediada deve reprovar por sobreposição');
assert.ok(r.criterios.some(c => !c.ok && c.ancora === 'art-51-par-1' && c.mensagem.includes('Sobreposição')));

r = simularCargaHoraria({
  cargaTotal: 1000, formato: 'semipresencial',
  horasPresenciais: 300, horasSincronasMediadas: 200, horasDemais: 500,
  horasAlocadasIncisoI: 300, horasAlocadasIncisoII: 250,
});
assert.strictEqual(r.valido, false, 'Alocação explícita com dupla contagem deve reprovar');

// 4. Semipresencial: caso-limite de exatamente 70% presencial (inválido pelo art. 51, § 3º)
r = simularCargaHoraria({
  cargaTotal: 1000, formato: 'semipresencial',
  horasPresenciais: 700, horasSincronasMediadas: 100, horasDemais: 200,
});
assert.strictEqual(r.valido, false, 'Exatamente 70% presencial deve reprovar no semipresencial (art. 51, § 3º)');
assert.ok(r.criterios.some(c => !c.ok && c.ancora === 'art-51-par-3'));

r = simularCargaHoraria({
  cargaTotal: 1000, formato: 'semipresencial',
  horasPresenciais: 699, horasSincronasMediadas: 101, horasDemais: 200,
});
assert.strictEqual(r.valido, true, '69,9% presencial com >= 50% somados deve passar no semipresencial');

// 5. EaD: exatamente 10% + 10% válido; sobreposição inválida; atingir mínimos do semipresencial (30%+20%) inválido
r = simularCargaHoraria({
  cargaTotal: 800, formato: 'ead',
  horasPresenciais: 80, horasSincronasMediadas: 80, horasDemais: 640,
});
assert.strictEqual(r.valido, true, 'Exatamente 10% + 10% sem sobreposição deve passar no EaD');

r = simularCargaHoraria({
  cargaTotal: 800, formato: 'ead',
  horasPresenciais: 80, horasSincronasMediadas: 40, horasDemais: 680,
});
assert.strictEqual(r.valido, false, 'Sobreposição 10% + 5% deve reprovar no EaD');
assert.ok(r.criterios.some(c => !c.ok && c.ancora === 'art-52-par-1'));

r = simularCargaHoraria({
  cargaTotal: 1000, formato: 'ead',
  horasPresenciais: 300, horasSincronasMediadas: 200, horasDemais: 500,
});
assert.strictEqual(r.valido, false, 'Atingir 30% + 20% deve reprovar no EaD (art. 52, § 4º)');
assert.ok(r.criterios.some(c => !c.ok && c.ancora === 'art-52-par-4'));

// 6. Regras transversais: avaliações até 5%, teto de 70 estudantes, magistério, saúde e valor livre
r = simularCargaHoraria({
  cargaTotal: 960, formato: 'semipresencial',
  horasPresenciais: 384, horasSincronasMediadas: 192, horasDemais: 384,
  horasAvaliacaoPresencial: 48, estudantesPorMediador: 70,
});
assert.strictEqual(r.valido, true, 'Valor livre 960h com exatamente 5% avaliação (48h) e 70 alunos deve passar');

r = simularCargaHoraria({
  cargaTotal: 1000, formato: 'semipresencial',
  horasPresenciais: 350, horasSincronasMediadas: 200, horasDemais: 450,
  horasAvaliacaoPresencial: 51,
});
assert.strictEqual(r.valido, false, 'Avaliação acima de 5% deve reprovar');
assert.ok(r.criterios.some(c => !c.ok && c.ancora === 'art-49-par-4'));

r = simularCargaHoraria({
  cargaTotal: 1000, formato: 'ead',
  horasPresenciais: 120, horasSincronasMediadas: 100, horasDemais: 780,
  estudantesPorMediador: 71,
});
assert.strictEqual(r.valido, false, '71 estudantes por mediador deve reprovar');

r = simularCargaHoraria({
  cargaTotal: 1000, formato: 'ead', cursoEspecial: 'magisterio',
  horasPresenciais: 120, horasSincronasMediadas: 100, horasDemais: 780,
});
assert.strictEqual(r.valido, false, 'Magistério em EaD deve reprovar');

r = simularCargaHoraria({
  cargaTotal: 1000, formato: 'semipresencial', cursoEspecial: 'gestao_saude',
  horasPresenciais: 400, horasSincronasMediadas: 200, horasDemais: 400,
});
assert.strictEqual(r.valido, false, 'Gestão e Promoção da Saúde fora do presencial deve reprovar');
"""
        proc = subprocess.run([node, "-e", script], cwd=BASE, capture_output=True, text=True, check=False)
        assert proc.returncode == 0, proc.stderr


def test_caderno_local():
    import shutil
    import subprocess

    html = (PUBLICO / "normas/resolucao-cne-cp-2-2026/index.html").read_text()
    assert html.count('class="favorito js-only"') == 75
    assert html.count('maxlength="1000"') == 75
    assert "Meus marcadores" in html and 'src="../../caderno.js"' in html
    node = shutil.which("node")
    if not node:
        pytest.skip("node não instalado")
    subprocess.run([node, "--test", "tests/caderno.test.js"], cwd=BASE, check=True)


def test_diretorio_e_fichas_estaduais():
    from urllib.parse import urlsplit

    dados = json.loads((PUBLICO / "dados.json").read_text())
    pasta = PUBLICO / "estados"
    diretorio = (pasta / "index.html").read_text()
    inicio = (PUBLICO / "index.html").read_text()
    assert sorted(re.findall(r'<li data-uf="([A-Z]+)">', diretorio)) == UFS
    assert diretorio.count("<section data-regiao=") == 5
    assert 'href="estados/index.html"' in inicio
    for uf in UFS:
        slug = uf.lower()
        assert diretorio.count(f'href="{slug}/index.html"') == 1
        assert f'href="estados/{slug}/index.html"' in inicio
        caminho = pasta / slug / "index.html"
        html = caminho.read_text()
        url = f"https://portalept.terrasolta.eco.br/estados/{slug}/"
        assert f'<link rel="canonical" href="{url}">' in html
        assert f'<meta property="og:url" content="{url}">' in html
        assert f'index.html?uf={uf}#formas' in html
        assert 'href="../index.html"' in html
        for e in dados["eventos"]:
            assert (e["url"] in unescape(html)) == (e["uf"] == uf)
        for plano in dados["planos"]:
            assert (plano["imagem"] in html) == (plano["uf"] == uf)
        for href in re.findall(r'(?:href|src)="([^"]+)"', html):
            link = urlsplit(href)
            if link.scheme:
                continue
            alvo = caminho.parent / link.path if link.path else caminho
            assert alvo.resolve().is_relative_to(PUBLICO) and alvo.is_file()
            if link.fragment:
                assert f'id="{link.fragment}"' in alvo.read_text()
    rn = (pasta / "rn/index.html").read_text()
    assert "Rio Grande do Norte" in rn and "338" in rn and "formalização" in rn
    df = (pasta / "df/index.html").read_text()
    assert "Rede distrital" in df and "ainda não inclui um plano" in df


def test_cadastro_e_cobertura_parcial():
    g = mod_gerar()
    linhas = g["ler"]("estados.csv")
    for invalido in (linhas[:-1], linhas + linhas[:1], [dict(linhas[0], uf="XX"), *linhas[1:]]):
        with pytest.raises(ValueError, match="UF"):
            g["cadastro_estados"](invalido)
    dados = dict(planos=[], formas=[], eventos=[])
    itens = {"materias": [{"tags": ["RN", "contexto-institucional"]}, {"tags": ["RN", "estudo-de-caso"]}]}
    fichas = g["fichas_estaduais"](dados, itens)
    assert not fichas["DF"]["cobertura"]
    assert fichas["RN"]["contexto"] == itens["materias"][:1]
    assert fichas["RN"]["casos"] == itens["materias"][1:]
    with pytest.raises(ValueError, match="UF"):
        g["fichas_estaduais"](dict(dados, formas=[{"uf": "../"}]), {})


def test_piloto_rn_fontes_e_percursos():
    from hashlib import sha256

    dados = json.loads((PUBLICO / "dados.json").read_text())
    plano = next(p for p in dados["planos"] if p["uf"] == "RN")
    pagina = (PUBLICO / "estados/rn/index.html").read_text()
    caso = (PUBLICO / "estados/rn/casos/expansao-ept/index.html").read_text()
    materia = "materias/como-se-organiza-ept-rio-grande-do-norte/index.html"
    contexto = (PUBLICO / materia).read_text()
    assert materia in pagina and 'id="contexto"' in pagina
    assert materia not in (PUBLICO / "normas/index.html").read_text()
    assert "suepept.educacao.rn.gov.br" in contexto and "suepept.educacao.rn.gov.br" in pagina
    assert "estados/rn/casos/expansao-ept/index.html" in contexto
    assert "estados/rn/index.html#executores" in contexto
    assert "../../index.html#governanca" in caso and 'id="governanca"' in pagina
    assert "prevalece sempre o texto oficial" in contexto
    assert plano["sha256"] == sha256((BASE / "planos" / plano["arquivo"]).read_bytes()).hexdigest()
    assert plano["alcance_direto"] == {"escolas": 145, "municipios": 80}
    assert "145 unidades escolares em 80 municípios" in pagina
    assert {f["pagina"] for f in plano["fontes_contexto"]} == {3, 19, 25, 35, 111}
    for f in plano["fontes_contexto"]:
        assert f["imagem"] in pagina and (PUBLICO / f["imagem"]).is_file()
    ofertas = plano["detalhes"]["ofertas"]
    assert all(not (o["escola"] and o["curso"]) for o in ofertas)
    rosa = next(o for o in ofertas if o["escola"] == "EE ROSA PIGNATARO")
    assert rosa["pagina"] == 19 and rosa["curso"] is None and rosa["vagas_ou_matriculas"] == 80
    item = next(i for i in plano["detalhes"]["investimentos"] if i["centavos"] is None)
    assert item["pagina"] == 111 and item["motivo"] and "laboratórios" in item["acao"]
    for evento in dados["eventos"]:
        if evento["uf"] == "RN":
            assert "cadastro de reserva" in evento["resumo"].lower()
            assert evento["resumo"] in pagina
    for escola, dias in (("felismino", 10), ("joaquim", 9), ("rosa", 6)):
        assert f'casos/expansao-ept/index.html#{escola}"' in pagina
        assert f'id="{escola}"' in caso and f"{dias} dias →" in pagina

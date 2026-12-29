import json
import runpy
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
PUBLICO = BASE / "publico"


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
    assert "../planos/" not in html
    assert "curriculo-claudio" not in html
    permitidos = {"index.html", "dados.json", "indicadores.schema.json", "detalhes.schema.json"}
    permitidos.add("fonte-rr-2027-p54.webp")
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
    assert {p.name for p in PUBLICO.iterdir()} == permitidos


def test_escopo_editorial():
    dados = json.loads((PUBLICO / "dados.json").read_text())
    assert {item["etapa"] for item in dados["eventos"]} == {"Edital"}
    assert {item["periodo"] for item in dados["planos"]} == {"2027"}
    for nome in ("dados.json", "index.html"):
        texto = (PUBLICO / nome).read_text().casefold()
        for termo in (
            "convocaç",
            "convocado",
            "homologaç",
            "resultado final",
            "aprovados",
            "folha de pagamento",
        ):
            assert termo not in texto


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
    ufs = "AC AL AM AP BA CE DF ES GO MA MG MS MT PA PB PE PI PR RJ RN RO RR RS SC SE SP TO"
    assert sorted(f["uf"] for f in fichas) == ufs.split()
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

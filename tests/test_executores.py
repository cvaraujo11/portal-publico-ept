import json
import re
from pathlib import Path

import pytest
from pydantic import ValidationError

from executores import Parcela, Quadro, QuadroPublico, incluir_executores, series_executores

BASE = Path(__file__).resolve().parents[1]
PUBLICO = BASE / "publico"


@pytest.fixture
def rn():
    return json.loads((BASE / "executores.json").read_text())[0]


def test_graficos_e_tabelas_rn():
    planos = json.loads((PUBLICO / "dados.json").read_text())["planos"]
    plano = next(p for p in planos if p["uf"] == "RN")
    quadro = plano["executores"]
    assert QuadroPublico.model_validate(quadro).model_dump() == quadro
    assert quadro["sha256"] == plano["sha256"]
    assert quadro["documento"] == plano["arquivo"]
    assert quadro["recorte"] == "fonte-rn-2027-p14.webp"
    esquema = json.loads((PUBLICO / "executores.schema.json").read_text())
    assert quadro in esquema["examples"]
    Parcela.model_validate(esquema["$defs"]["Parcela"]["examples"][0])
    html = (PUBLICO / "estados/rn/index.html").read_text()
    secao = html.split('<section id="executores"')[1].split("</section>")[0]
    assert quadro["parcelas"][1]["condicao"] in secao and "formalização" in secao
    assert quadro["recorte"] in secao and quadro["quadro"] in secao
    for campo, valores, total in (
        ("turmas", [322, 16], 338),
        ("matriculas", [12201, 640], 12841),
    ):
        serie = secao.split(f'id="oferta-{campo}"')[1].split("</details>")[0]
        grafico, tabela = serie.split("<details")
        assert f"<b>{total:,}</b>".replace(",", ".") in grafico
        barras = re.findall(r'width:([\d.]+)%', grafico)
        assert len(barras) == 2
        for parcela, valor, barra in zip(quadro["parcelas"], valores, barras, strict=True):
            assert parcela[campo]["valor"] == valor
            assert float(barra) == pytest.approx(100 * valor / total)
            percentual = f"{100 * valor / total:.1f}%".replace(".", ",")
            numero = f"{valor:,}".replace(",", ".")
            nome = parcela["executor"]
            assert f"{nome}</span><b>{numero} · {percentual}" in grafico
            assert f"{nome}</th><td>{numero}</td><td>{percentual}</td>" in tabela
    for p in planos:
        if "executores" not in p:
            pagina = PUBLICO / "estados" / p["uf"].lower() / "index.html"
            assert 'id="executores"' not in pagina.read_text()


def test_rejeitar_dados_incompativeis(rn):
    with pytest.raises(ValidationError):
        Quadro.model_validate(dict(rn, exercicio=2026))
    with pytest.raises(ValidationError, match="duplicada"):
        Quadro.model_validate(dict(rn, parcelas=rn["parcelas"] * 2))
    turma = rn["parcelas"][0]["turmas"]
    turma["valor"] += 1
    with pytest.raises(ValidationError, match="Soma divergente"):
        Quadro.model_validate(rn)
    turma["valor"] -= 1
    turma["unidade"] = "novas matrículas"
    with pytest.raises(ValidationError, match="unidade"):
        Quadro.model_validate(rn)


def test_reconciliar_fontes_sem_somar_quadros(rn, tmp_path):
    fonte = tmp_path / "executores.json"
    planos = json.loads((PUBLICO / "dados.json").read_text())["planos"]
    fonte.write_text(json.dumps([rn, rn]))
    with pytest.raises(ValueError, match="duplicado"):
        incluir_executores(planos, fonte)
    fonte.write_text(json.dumps([rn]))
    plano = next(p for p in planos if p["uf"] == "RN")
    plano["detalhes"]["ofertas"][0]["vagas_ou_matriculas"] += 1
    with pytest.raises(ValueError, match="escolas"):
        incluir_executores(planos, fonte)


def test_percentuais_parciais_ausentes_e_agregados(rn):
    def series():
        return list(series_executores(Quadro.model_validate(rn).model_dump()))

    rn["cobertura"] = "parcial"
    assert all(not s["mostrar"] for s in series())
    rn["cobertura"] = "completa"
    parceiro = rn["parcelas"][1]
    parceiro.update(executor=None, vinculo="parcerias agregadas")
    assert all(not s["mostrar"] for s in series())
    parceiro.update(executor="IMD/UFRN", vinculo="indireta")
    parceiro["turmas"]["valor"] = None
    with pytest.raises(ValidationError, match="motivo"):
        series()
    parceiro["turmas"]["motivo"] = "Sem informação"
    turmas, matriculas = series()
    assert not turmas["mostrar"] and matriculas["mostrar"]
    assert turmas["itens"][1]["percentual"] is None
    parceiro["turmas"].update(valor=0, motivo=None)
    rn["totais"]["turmas"]["valor"] = 322
    assert series()[0]["itens"][1]["participacao"] == "0,0%"
    rn["totais"]["turmas"]["valor"] = rn["parcelas"][0]["turmas"]["valor"] = 0
    assert not series()[0]["mostrar"]

import re
from html import unescape
from pathlib import Path
from urllib.parse import urlsplit

import pytest
import yaml
from pydantic import ValidationError

from casos import PESQUISA_RN, Caso, Consulta, intervalos

BASE = Path(__file__).resolve().parents[1]
PUBLICO = BASE / "publico"
ARQUIVO = BASE / "conteudo/casos/rn/expansao-ept.yaml"


@pytest.fixture
def piloto():
    return yaml.safe_load(ARQUIVO.read_text())


def test_intervalos():
    assert intervalos(["31/12/2023", "01/01/2024", "01/01/2024"]) == [(0, None), (1, 1), (1, 0)]
    assert intervalos(["28/02/2024", "01/03/2024"])[1] == (2, 2)
    assert intervalos(["2025", "10/01/2026", "11/01/2026"]) == [(None, None), (None, None), (None, 1)]
    assert intervalos(["01/01/2026", "2026", "04/01/2026"])[2] == (3, None)
    for datas in (["2025", "2024"], ["05/11/2026", "2026", "01/11/2026"], ["29/02/2025"], ["1/1/2026"]):
        with pytest.raises(ValueError):
            intervalos(datas)


def test_caso_parcial(piloto):
    piloto["atos"] = piloto["atos"][:1]
    piloto["escolas"] = piloto["escolas"][:1]
    escola = piloto["escolas"][0]
    escola.update(percurso=["conselho-f"], lacuna="Sem confirmação posterior à reunião")
    assert next(Caso.model_validate(piloto).percursos())["marco"] is None
    del escola["lacuna"]
    with pytest.raises(ValidationError):
        Caso.model_validate(piloto)


@pytest.mark.parametrize("falha", ["duplicado", "sem documento", "sem referência", "ator", "relação", "data"])
def test_inconsistencias(piloto, falha):
    primeiro = piloto["atos"][0]
    if falha == "duplicado":
        piloto["atos"].append(primeiro)
    elif falha == "sem documento":
        del primeiro["documento"]
    elif falha == "sem referência":
        del primeiro["referencia"]
    elif falha == "ator":
        primeiro["ator"] = "Unidade ausente"
    elif falha == "relação":
        piloto["escolas"][0]["percurso"].append("inexistente")
    else:
        primeiro["data"] = "22/11/2026"
    with pytest.raises(ValidationError):
        Caso.model_validate(piloto)


def test_consulta_publica(piloto):
    dados = piloto["consulta"]
    assert Consulta.model_validate(dados).url == PESQUISA_RN
    dados.update(modo="indisponível", url=None)
    assert Consulta.model_validate(dados).url is None
    dados.update(modo="permanente", url="https://www.rn.gov.br/documentos/ato.pdf")
    Consulta.model_validate(dados)
    for url in (
        "http://www.rn.gov.br",
        "https://usuario:senha@sei.rn.gov.br/",
        "https://www.rn.gov.br.evil.org/",
        "https://sei.rn.gov.br/?token=x",
        "https://sei.rn.gov.br/?abcd",
        PESQUISA_RN + "&sid=exemplo",
    ):
        with pytest.raises(ValidationError):
            Consulta.model_validate(dict(dados, url=url))


def test_piloto_rn(piloto):
    caso = Caso.model_validate(piloto)
    percursos = list(caso.percursos())
    assert [p["marco"]["dia"] for p in percursos] == [10, 9, 6]
    assert [p["etapas"][-1]["dia"] for p in percursos] == [31, 30, 17]
    assert len({a.documento for a in caso.atos if a.documento}) == 12
    rn = PUBLICO / "estados/rn"
    caminho = rn / "casos/expansao-ept/index.html"
    assert "casos/expansao-ept/index.html" in (rn / "index.html").read_text()
    html = caminho.read_text()
    assert "md_pesq_processo_exibir" not in html and "piloto rn" not in html
    assert PESQUISA_RN in unescape(html)
    assert "prevalece sempre o texto oficial" in html
    assert html.count('class="percurso"') == 3
    ids = re.findall(r'\bid="([^"]+)"', html)
    assert len(ids) == len(set(ids))
    for ato in caso.atos:
        assert f'href="#ref-{ato.id}"' in html and ato.referencia in html
        assert not ato.documento or ato.documento in html
    for href in re.findall(r'(?:href|src)="([^"]+)"', html):
        u = urlsplit(unescape(href))
        if u.scheme:
            continue
        alvo = caminho.parent / u.path if u.path else caminho
        assert alvo.resolve().is_relative_to(PUBLICO) and alvo.is_file()
        if u.fragment:
            assert f'id="{u.fragment}"' in alvo.read_text()
    assert caso.consulta.processo not in (PUBLICO / "dados.json").read_text()

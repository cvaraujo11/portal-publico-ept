"""Confere os valores revisados contra as respostas privadas de parseFile, sem rede."""

import json
import re

from gerar import ROOT, indicadores, numero, reais


def conferir():
    verificados = 0
    for uf, dados in indicadores().items():
        pasta = ROOT / "dados" / uf.lower() / "bruto" / "planos-2027"
        arquivos = [pasta / "mcp.json"]
        if uf in {"AC", "AP", "CE", "ES", "RJ", "RO", "RR"}:
            pasta = pasta.parent / "detalhes-2027"
            arquivos = [pasta / "mcp.json"]
            if uf == "CE":
                arquivos.append(pasta / "mcpextra.json")
        if uf in {"AL", "PE"}:
            arquivos.append(pasta / ("mcp17.json" if uf == "AL" else "mcpextra.json"))
        textos = []
        for arquivo in arquivos:
            resposta = json.loads(arquivo.read_text())
            if resposta.get("isError"):
                raise ValueError(f"Falha no MCP em {uf}")
            textos.extend(c["text"] for c in resposta["content"] if c["type"] == "text")
        texto = " ".join(textos)
        for campo, m in dados.items():
            if not isinstance(m, dict) or m["valor"] is None:
                continue
            if campo == "recursos_ept":
                termos = [reais(m["valor"])[3:]]
            else:
                termos = [numero(int(n)) for n in (m["calculo"] or str(m["valor"])).split("+")]
            for termo in termos:
                if uf == "AC" and termo == "1.015":
                    termo = "1015"
                if not re.search(r"(?<![\d.,])" + re.escape(termo) + r"(?!\d|[.,]\d)", texto):
                    raise ValueError(f"Revisar {uf}, {campo}, {termo}")
            verificados += 1
    print(f"{verificados} medidas conferidas por ocorrência numérica. Revise o contexto no PDF.")


def conferir_investimentos():
    fichas = json.loads((ROOT / "portal-publico/detalhamento.json").read_text())
    abreviacoes = {
        200000000: "2 MILHÕES",
        300000000: "3 MILHÕES",
        1250000000: "12.5 MILHÕES",
        100000000: "1 MILHÃO",
    }
    conferidos = 0
    for uf, dados in fichas.items():
        pasta = ROOT / "dados" / uf.lower() / "bruto" / "detalhes-2027"
        resposta = json.loads((pasta / "mcp.json").read_text())
        texto = " ".join(c["text"] for c in resposta["content"] if c["type"] == "text")
        for item in dados["investimentos"]:
            valor = item["centavos"]
            if valor is None:
                continue
            termo = reais(valor)[3:]
            if uf == "SE":
                termo = abreviacoes.get(valor, termo)
            if termo not in texto:
                raise ValueError(f"Revisar {uf}, {item['acao']}, {termo}")
            conferidos += 1
    print(f"{conferidos} valores de investimento localizados nas respostas do MCP.")


if __name__ == "__main__":
    conferir()
    conferir_investimentos()

"""Verifica dados pessoais e arquivos proibidos em toda a pasta publicada."""

import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent

PADRAO_CPF_FORMATADO = re.compile(r"(?<!\d)\d{3}\.\d{3}\.\d{3}-\d{2}(?!\d)")
PADRAO_CPF_ROTULADO = re.compile(r"(?i)\bcpf\b[^\d]{0,20}\d{11}(?!\d)")
PADRAO_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]{2,}")
PADRAO_TELEFONE = re.compile(
    r"\(\d{2}\)\s*9?\d{4}[-\s]?\d{4}|\+\d{2}\s*\(\d{2}\)\s*\d{4,5}[-\s]?\d{4}|\b\d{2}\s9\d{4}-\d{4}\b"
)
EXTENSOES_TEXTUAIS = {".html", ".json", ".xml", ".css", ".js", ".txt", ".svg"}


def verificar_texto(texto: str, origem: str) -> list[str]:
    achados = []
    verificacoes = [
        (PADRAO_CPF_FORMATADO, "CPF formatado"),
        (PADRAO_CPF_ROTULADO, "CPF rotulado"),
        (PADRAO_EMAIL, "endereço de e-mail"),
        (PADRAO_TELEFONE, "número de telefone"),
    ]
    for padrao, rotulo in verificacoes:
        if padrao.search(texto):
            achados.append(f"{origem}: possível {rotulo}")
    if "curriculo-claudio" in texto.casefold():
        achados.append(f"{origem}: referência a currículo pessoal")
    if "../planos/" in texto:
        achados.append(f"{origem}: caminho local ../planos/ na edição pública")
    return achados


def verificar_diretorio(pasta: Path) -> list[str]:
    erros = []
    for caminho in sorted(pasta.rglob("*")):
        if not caminho.is_file():
            continue
        origem = caminho.relative_to(pasta).as_posix()
        if caminho.suffix.lower() in EXTENSOES_TEXTUAIS:
            erros.extend(verificar_texto(caminho.read_text(encoding="utf-8"), origem))
        elif caminho.suffix.lower() != ".webp":
            erros.append(f"{origem}: extensão não prevista em publico/")
        elif b"curriculo" in caminho.read_bytes().lower():
            erros.append(f"{origem}: metadado suspeito em imagem")
    return erros


def main() -> int:
    pasta = BASE / "publico"
    erros = verificar_diretorio(pasta)
    if erros:
        for erro in erros:
            print(erro, file=sys.stderr)
        return 1
    total = sum(1 for p in pasta.rglob("*") if p.is_file())
    print(f"Verificação de dados pessoais OK em {total} arquivos de publico/.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

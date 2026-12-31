# Extração dos planos de aplicação de 2027

Na segunda rodada, o MCP do LlamaParse recebeu dez arquivos preparados localmente, um por UF. A ferramenta `parseFile` processou 55 páginas selecionadas em modo `cost_effective`. Foram usados recortes rasterizados após revisão visual. Excluímos margens de autenticação, assinaturas e rodapés quando necessário. Os originais, recibos e respostas não integram a distribuição.

Os quadros financeiros lidos pelo MCP foram confrontados com os planos. Para as matrizes extensas, a leitura local usou a posição do texto e as linhas das tabelas no PyMuPDF. Em PE, a leitura usou também OCR em português com Tesseract. Mantivemos os registros de cursos e os de escolas separados quando o documento só permite vincular cada lista ao município. O arquivo `dados/<uf>/bruto/detalhes-2027/mcp.json` guarda o retorno privado. A verificação de ocorrência numérica do MCP não substitui a revisão da categoria ou da página.

| UF | Páginas enviadas ao MCP | Oferta e referências locais | Escopo financeiro |
|---|---|---|---|
| AL | 41, 76–78 | 24–27, 41–52 | Investimentos complementares. Uma ação começa em novembro de 2026. |
| AM | 47, 205–209 | 47–63 | Investimentos complementares. Oferta de entrada em 2027. |
| BA | 581–592 | 40–155, 161–195 | 41 ações para EPT. Excluídas quatro ações dos outros 40% do PROPAG. |
| GO | 35, 94 | 23–30, 35–41 | Programação de pagamentos. Municípios em células mescladas seguem o grupo de linhas da tabela. |
| MG | 85 | 43 | Cronograma da seção 5.3. O total do quadro diverge do orçamento apresentado na página 3. |
| PB | 13, 25–31 | 12–13 | Cronograma anual. A contrapartida estadual aparece em categoria separada. |
| PE | 47–50 | 10, 15, 17–18, 23–24 | Conferência adicional da página 51. Municípios citados no diagnóstico e cursos de parceiros têm referências independentes. |
| RN | 106–112 | 17–25, 34–39 | Expansão e investimentos complementares. O item da página 111 com valor ambíguo permanece sem valor numérico. |
| RS | 63, 116–118 | 12–45, 62–82, 92–107 | Quadro bimestral de execução. Os nomes interrompidos por mudança de página foram reunidos. |
| SE | 52, 69–74 | 28–30, 51–58 | Ações das tabelas 8.4 e 8.5 com calendário da seção 8.6. Quatro valores expressos em milhões foram convertidos em centavos. |

## Limites de comparação

A planilha de Minas Gerais encontrada em Downloads tem a coluna de carga horária de 2026 e 194.097 vagas de entrada. O plano de 2027 informa 186.007. Não usamos a planilha para substituir o Anexo I.

No RS, o número de vagas da oferta própria aparece em duas matrizes. O teste de reconciliação usa somente o quadro de escolas. Em GO, a mesma medida inclui continuidade. Em SE, alguns subtotais de escolas e vagas não coincidem com as linhas visíveis. Em PE, a projeção remete a 2026 em parte do texto.

Os eixos vêm de SE (p. 28–30) e RS (p. 92–107). A comparação nominal desconsiderou caixa, acentos e pontuação. A consulta ao [Catálogo Nacional de Cursos Técnicos do MEC](https://www.gov.br/mec/pt-br/acesso-a-informacao/institucional/estrutura-organizacional/orgaos-especificos-singulares/secretaria-de-educacao-profissional/catalogos-nacionais-de-cursos/CNCT_catalogogerado2022_2023.pdf) em 28/12/2026 retornou HTML de verificação no lugar do PDF. A coleta nessa fonte foi interrompida. Não atribuímos eixos sem referência nos planos.

## Ampliação de dez para 17 planos

O MCP do LlamaParse processou 32 páginas rasterizadas em oito chamadas no modo `cost_effective`. Para estas sete UFs, os indicadores e as despesas compartilham a resposta privada de `detalhes-2027`. A figura 2 do Ceará foi extraída em uma chamada adicional incluída nessa contagem. A margem de autenticação do Amapá foi removida. A numeração abaixo conta a capa e as folhas preliminares.

| UF | Páginas enviadas ao MCP | Oferta conferida localmente | Escopo e limites |
|---|---|---|---|
| AC | 16, 18, 28, 39 | 27–37, a partir da seção 7.2.4 | A matriz soma 8.600 vagas e o quadro de ingresso informa 8.520. Na quebra de página, omitimos escolas sem vínculo legível. As despesas por instituição incluem continuidade. |
| AP | 19, 20, 30, 71 | 69–76, códigos EPT27-001 a EPT27-104 | As 104 linhas somam 5.160. Na linha 080, as modalidades somam 210 e o total impresso é 200. Mantivemos o total impresso e a meta estadual de 5.170. A página 30 exclui do valor anual os compromissos de 2028. |
| CE | 20, 22, 60, 64, 65, 74, 98, 112, 113 | 23–59, 60–63, 65–71 | Versão preliminar. As três figuras somam 22.635 vagas e as linhas somam 24.660. A classificação explícita da linha prevalece quando há divergência de eixo. A destinação dos juros está na página 101. |
| ES | 3, 15 | 3 | Os 270 lugares de cada CEET não foram repartidos pelos três cursos. Fundão é continuidade. A programação inclui recursos de 2026. |
| RJ | 15, 37, 44, 224, 225 | 43–100 e 110–158 | A matriz de justificativas da FAETEC soma 11.813 e a oferta da SEEDUC soma 13.095. O cronograma da página 243 é geral. A soma da matriz financeira difere do valor global. |
| RO | 3, 4, 7, 12, 13 | 8–10 | A memória de cálculo fecha em 5.390 matrículas. O cronograma da página 12 especifica meses e custo zero para a plataforma. |
| RR | 30, 56, 57 | 32–37 | A síntese estadual e as tabelas por instituição divergem. O IFRR aparece separadamente. Os valores por despesa somam R$ 168 milhões e a página 30 prevê R$ 163.982.706,78. |
| SP | — (leitura local) | 6–15, 22–23, 25–165 | Os Anexos I (SEDUC-SP, 286.964 matrículas) e II (Centro Paula Souza, 81.851 matrículas) fecham em 368.815 sem nomear escolas individuais. O Quadro 25 teve o 5º e o 6º bimestres truncados na margem direita do PDF. |
| TO | — (leitura local) | 14–26, 30–31 | As 52 linhas da seção 3.7 somam 3.510 vagas sem nomear as 51 escolas. A página 20 repete Palmeiras do TO onde a página 24 traz Tocantinópolis, e a página 22 inverte os cabeçalhos de vagas e valor hora-aluno. |

Quando uma tabela informa só a instituição, a coluna de unidade conserva esse nível de detalhe. Para os novos planos sem eixo declarado, a correspondência nominal usa apenas referências explícitas de SE e RS. Os meses ficam ausentes quando o plano informa só o exercício ou um calendário geral.

A grafia de Vassouras foi uniformizada entre os dois quadros do RJ. Os nomes distintos encontrados nas matrizes não substituem a cobertura territorial declarada pela rede.

## Piloto do Rio Grande do Norte em 31/12/2026

As issues #14 e #15 entregaram o diretório e a ficha. As #16 e #17 separaram turmas e matrículas por executor. As #18 a #20 documentaram o processo das três escolas. A #21 integrou essas entregas à [leitura institucional](conteudo/materias/como-se-organiza-ept-rio-grande-do-norte.md), revisou as fontes e abriu um caminho direto da ficha para cada escola.

- **Rede e docência.** O Caderno de Orientações da SUEP (julho de 2026, pp. 14–16) descreve as formas de oferta e as equipes. Os editais de abertura 02/2024 e 03/2026 constituem cadastro de reserva. A expansão prevista não permite estimar vagas docentes.
- **Plano de 2027.** O SHA-256 do original confere com o de originais.json. A soma das 178 linhas da Tabela 6 (páginas físicas 17–25) reproduz a Tabela 3 (p. 14). A SEEC/RN prevê 322 turmas e 12.201 matrículas. O IMD/UFRN prevê 16 e 640, condicionadas à formalização da parceria. Total de 338 turmas e 12.841 matrículas. Na oferta direta, os pares distintos de município e escola somam 145 unidades em 80 municípios, em acordo com a p. 3. O valor de laboratórios e oficinas da p. 111 continua sem confirmação, com centavos nulos e motivo registrado.
- **Processo 00410031.002019/2026-11.** Os percursos até a habilitação no SIGEduc levam 10, 9 e 6 dias corridos para Felismino, Joaquim Torres e Rosa Pignataro, respectivamente. O recebimento regional em 28/12/2026 não comprova início das aulas. Na Rosa Pignataro, as 80 matrículas da p. 19 não podem ser atribuídas a Edificações. A p. 35 lista cursos por município. O despacho 46194828 comprova a habilitação.
- **Próximas UFs.** Conferir uma rede por vez. Identificar como o plano distingue executores antes de contar escolas. O prefixo IMD/UFRN vale para este quadro do RN. Conferir o nível de detalhe de cada tabela e buscar atos que liguem curso e escola. Registrar as datas inicial e final do intervalo observado, sem transformar a duração do caso em prazo geral.

Na validação local de 31/12/2026, a geração do zero passou nos 39 testes, incluindo a lista permitida. Ruff passou e a verificação de dados pessoais aprovou os 119 arquivos da saída. Foram revisadas as imagens e as referências do piloto. Em 1280 e 390 px, foram conferidos o diretório, a ficha, a matéria, a cópia ABNT, os gráficos, os três percursos e os retornos, além das abas, filtros, carga sob demanda e notícias. O teste em 390 px revelou que uma URL longa na referência ABNT alargava a página. A quebra de linha foi corrigida e o percurso passou nas duas larguras.

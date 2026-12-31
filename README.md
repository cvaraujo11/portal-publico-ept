# Observatório EPT

O portal reúne os editais de abertura para professores da Educação Profissional e Tecnológica nas redes estaduais e os planos de aplicação do programa Juros por Educação (PROPAG) de 2027.

[Portal publicado](https://portalept.terrasolta.eco.br) · [Consultar o HTML](publico/index.html) · [Baixar os dados em JSON](publico/dados.json) · [Feed RSS](publico/feed.xml) · [Sobre e método](publico/sobre/index.html) · [Orientações para colaborar](AGENTS.md)

## O que está disponível

| Seção | Cobertura inicial | Como consultar |
|---|---|---|
| [Estados](publico/estados/index.html) | 26 estados e Distrito Federal | Busque por sigla, nome ou região. Consulte as fontes e lacunas de cada rede. |
| Linha do tempo | 6 editais de AP, CE, RN, RO e SE | Busque por órgão, número ou termo. Filtre por estado, forma de contratação e ano. |
| Formas de Contratação | 26 redes com referências de seleção ou contratação e uma ficha de planejamento (RR) | Filtre por UF, órgão ou forma de contratação e consulte a fonte de cada ficha. |
| Planos de 2027 | 19 planos de AC, AL, AM, AP, BA, CE, ES, GO, MG, PB, PE, RJ, RN, RO, RR, RS, SE, SP e TO | Busque por tema ou estado e abra a página que fundamenta cada síntese. |
| Explorar dados | Ofertas (município, escola, curso, eixo) e investimentos de 2027 | A tabela carrega o JSON sob demanda ao abrir a seção, sem pesar a página inicial. |
| [Notícias](publico/noticias/index.html) e [Matérias](publico/materias/index.html) | Publicações editoriais próprias com URL limpa, Open Graph, citação ABNT e feed RSS | Leitura direta em `/noticias/<slug>/` e `/materias/<slug>/`. |
| [Normas](publico/normas/index.html) | Leitor dos 75 artigos da Resolução CNE/CP nº 2/2026, glossário (37 verbetes), régua de vigência e 10 fichas de gestão com simulador de carga horária | `/normas/resolucao-cne-cp-2-2026/`, `/glossario/`, `/vigencia/` e `/fichas-e-simulador/`. |
| [Sobre](publico/sobre/index.html) | Autoria, quatro pilares, método e independência editorial | Sem currículo em PDF, CPF, telefone ou e-mail pessoal. |

A linha do tempo documenta como as redes abrem seleções. Uma chamada pública pode ser a modalidade de abertura de um edital. Convocações de candidatos, resultados, classificações, dados de folha e outras etapas individuais ficam fora do portal, inclusive dos downloads.

O catálogo apresenta uma ficha por plano e um comparativo com links para as tabelas e os trechos consultados. As metas de expansão descrevem o planejamento das redes. Para saber quantas vagas docentes foram oferecidas, consulte o edital correspondente. A cobertura é parcial.

## Diretório e fichas estaduais

O gerador publica o diretório em `/estados/` e uma página por rede em `/estados/<uf>/`, com sigla minúscula. O [exemplo do RN](publico/estados/rn/index.html) reúne os documentos já catalogados. A lista e as fichas funcionam sem JavaScript. Com JavaScript, os links de retorno como `/?uf=RN#planos` selecionam a rede nas fichas e mantêm todas as linhas do comparativo.

Para atualizar uma rede, trabalhe com uma UF por vez.

1. Confira nome e sigla em [estados.csv](estados.csv). A região vem de `REGIOES` em [gerar.py](gerar.py). O gerador confere o cadastro e reúne por sigla os registros de formas de contratação, editais de abertura e planos de 2027. Não repita indicadores no texto editorial.
2. Para incluir uma notícia ou matéria estadual, siga o formato de [publicações editoriais](#publicações-editoriais-notícias-matérias-e-normas) e acrescente a sigla em maiúsculas a `tags`. Use `tags: ["RN", "contexto-institucional"]` para destacar o resumo e o link no contexto da rede, ou `tags: ["RN", "estudo-de-caso"]` para um caso documentado. Use apenas uma categoria especial por texto. Publique somente referências públicas conferidas, sem dados pessoais.
3. Atualize `revisao` em `dd/mm/aaaa` ao revisar a composição da ficha. Essa data não indica nova verificação de todos os documentos originais. Os temas do diretório são calculados a partir das fontes presentes. Uma lacuna não representa oferta zero.
4. Gere e valide o portal. Confira as referências e os links de ida e volta no computador e em 390 px.

A [matéria do RN](conteudo/materias/como-se-organiza-ept-rio-grande-do-norte.md) aparece no contexto e na lista de matérias da ficha. A seção Normas seleciona matérias pela tag `DCN EPT`. Em `dados.json`, o campo opcional `planos[].fontes_contexto` reúne páginas físicas revisadas em `PAGINAS_CONTEXTO`. O campo opcional `planos[].alcance_direto` conta municípios e pares distintos de município e nome da escola na oferta direta do RN. Essa contagem não usa códigos do Inep.

### Estudos de caso administrativos

O [piloto das três escolas do RN](publico/estados/rn/casos/expansao-ept/index.html) parte do [arquivo editorial](conteudo/casos/rn/expansao-ept.yaml). O gerador lê `conteudo/casos/<uf>/<slug>.yaml` e cria `/estados/<uf>/casos/<slug>/`. O nome do arquivo usa letras minúsculas, números e hífens. Ao incluir uma nova rota, adicione seu caminho exato à lista permitida em `tests/test_portal_publico.py`. O fluxo usa apenas o arquivo editorial e dispensa acesso ao SEI durante a geração.

1. Escolha uma UF e formule a pergunta. Registre processo, órgão, sistema, modo de acesso, limitações e data de conferência. Compare os documentos com o extrato. A data da ata pode anteceder a inclusão. Distinga uma decisão da escola, o pedido de encaminhamento, a remessa, o recebimento e a execução de um ato.
2. Confira o teor original de cada peça, inclusive as páginas digitalizadas. Examine assinaturas, carimbos, listas, fotos, códigos QR, margens e rodapés. Guarde o acervo bruto fora da edição pública. Não inclua nomes de participantes, imagens dos autos, códigos de autenticação ou URLs de sessão. Só registre um número de protocolo público após conferir se é seguro divulgá-lo.
3. Registre em `atores` o papel observado de cada setor. Em `atos`, indique ID único, ator, ação, síntese e referência de página ou andamento datado. Use o número de documento como texto. Inclua `destinos` apenas para remessas simultâneas comprovadas. Marque `marco: habilitacao` somente com confirmação explícita no sistema. Não deduza abertura de turma ou início das aulas.
4. Liste em `percurso` os IDs em ordem cronológica para cada escola. Reutilize o mesmo ID quando o ato abranger mais de uma unidade. Registre a decisão do conselho como primeiro ato. A lista ordena os registros sem presumir causalidade. Datas usam `dd/mm/aaaa` ou o ano entre aspas. O gerador calcula os dias corridos e omite intervalos indeterminados. Em `leitura`, identifique inferências e diferencie síntese de citação literal. Em `lacuna`, registre o que falta comprovar.
5. Refaça a consulta sem login antes da publicação e a cada revisão. No RN, abra a [Pesquisa Pública](https://sei.rn.gov.br/sei/modulos/pesquisa/md_pesq_processo_pesquisar.php?acao_externa=protocolo_pesquisar&acao_origem_externa=protocolo_pesquisar&id_orgao_acesso_externo=0), pesquise o número no campo Nº SEI, resolva a verificação e confira protocolos e andamentos. Use `permanente` para uma URL oficial estável ou `pesquisa` com instruções para localizar a peça. Se o endereço falhar, busque um substituto institucional. Sem alternativa, use `indisponível`, remova a URL e explique a restrição em `limite`. Atualize `verificada` e `revisao`. Diferencie acesso ao andamento e à íntegra.
6. Gere e valide a edição. Confira as referências de ida e volta, a cronologia com e sem JavaScript, os controles por teclado e toque e a cópia da referência ABNT. Não insira atos administrativos em `eventos.csv`.

Exemplo fictício de uma escola e seu ato inicial, exclusivo para testes em memória e fora de `conteudo/` e `publico/`. Os demais campos do caso seguem o modelo em [casos.py](casos.py).

```yaml
atores:
  Conselho escolar: Deliberação sobre a proposta.
escolas:
  - id: exemplo
    nome: Escola fictícia
    municipio: Município de exemplo
    curso: Curso de exemplo
    percurso: [reuniao]
    leitura: O conselho discutiu a proposta.
    lacuna: Não há confirmação da habilitação.
atos:
  - id: reuniao
    data: "2026"
    ator: Conselho escolar
    acao: Discussão da proposta
    detalhe: O conselho solicitou análise da rede.
    documento: "123"
    referencia: Ata fictícia, p. 1
```

### Oferta prevista por executor

A [ficha do Rio Grande do Norte](publico/estados/rn/index.html#executores) mostra turmas e novas matrículas em gráficos e tabelas separados. O plano de 2027, [Tabela 3, página física 14](publico/fonte-rn-2027-p14.webp), informa 322 turmas e 12.201 matrículas na SEEC/RN e 16 turmas e 640 matrículas no IMD/UFRN. As duas ofertas dependem da demanda e das condições de funcionamento. A oferta do IMD/UFRN também depende da formalização da parceria.

[executores.json](executores.json) registra um quadro estadual por UF revisada. Em [dados.json](publico/dados.json), o campo opcional `planos[].executores` segue o [esquema de executores](publico/executores.schema.json). A ausência do campo indica que a distribuição ainda não foi incorporada. O gerador associa o nome do documento, o SHA-256 conferido e o recorte da página. Não publique o PDF nem as extrações.

1. Confira o exercício, a UF, a página física e as notas do quadro. Transcreva os totais e uma parcela por executor. Preserve o rótulo original e o nome normalizado, o vínculo e as condições. Em medidas calculadas registre `calculo`. Marque e explique inferências em `inferido` e `calculo`.
2. Quando a fonte informar apenas o conjunto dos parceiros, use `"executor": null` e `"vinculo": "parcerias agregadas"`. Não estime a divisão. Se faltar o número de turmas, use por exemplo `{"unidade": "turmas", "valor": null, "motivo": "Sem discriminação de turmas"}`. Reserve o valor zero para um zero documentado.
3. Confira a compatibilidade com os indicadores e o detalhamento antes de cadastrar outra UF. No RN, o gerador confronta os subtotais de matrículas com os registros de escolas, incluindo as linhas identificadas como IMD/UFRN, e mantém a lista de cursos separada. Não some quadros independentes.
4. A cobertura se refere ao quadro. Somente com cobertura completa, executores identificados, parcelas conhecidas e total positivo o gerador calcula a participação de cada executor. A largura usa a razão entre parcela e total da mesma medida. O rótulo exibe uma casa decimal. Em caso de cobertura parcial, a tabela mantém os valores disponíveis sem percentuais.

## Comparar os planos de 2027

Na aba **Planos de aplicação**, clique em um cabeçalho para ordenar a tabela. Abra o nome do estado para consultar as ressalvas e as páginas de origem. No celular, deslize a tabela na horizontal. A busca e os filtros das fichas não escondem linhas da tabela comparativa. Clique em um traço (`—`) para abrir o motivo da ausência na própria célula; valores monetários aparecem de forma compacta (por exemplo, `R$ 192,5 mi`), com o valor exato logo abaixo.

O [esquema JSON](publico/indicadores.schema.json) descreve o objeto `planos[].indicadores` em [dados.json](publico/dados.json). Cada medida guarda valor, unidade, páginas físicas e, quando couber, motivo de ausência ou cálculo. Os arquivos de imagem ficam em `fontes_indicadores` na ficha da UF.

| Campo | Critério de leitura |
|---|---|
| `expansao` | Novas vagas ou matrículas estudantis declaradas no plano. Goiás informa incremento de oferta. O RS inclui movimento de 2026. |
| `direta` e `parcerias` | Parcelas da expansão por execução própria e parceira, quando o plano separa essas formas. |
| `turmas` | Turmas novas. Totais que misturam novas turmas e continuidade ficam fora. |
| `recursos_ept` e `natureza` | Montante destinado à EPT em centavos de real. A natureza distingue piso, orçamento, programação, destinação e aplicação prevista. |

Os valores não devem ser somados como total nacional. As bases diferem entre redes. Em PE, os trechos de oferta misturam exercícios. Em AL, o dimensionamento e a memória de custos divergem. Os detalhes estão em `nota`. Uma soma explícita de parcelas guarda a operação em `calculo`. Um valor ausente é `null` com `motivo`.

### Extração e revisão

Na primeira rodada, o MCP do LlamaParse processou 20 páginas selecionadas dos dez planos em 12 chamadas a `parseFile` no modo `cost_effective`. Usamos PDFs de recortes rasterizados e revisados, sem a camada de texto ou os metadados dos originais. Para MG, AM e PB, o gerador aplica as margens de corte registradas em `CORTES`. A página 43 de PE foi girada para leitura.

Na ampliação para 17 planos, o MCP processou mais 32 páginas em oito chamadas para AC, AP, CE, ES, RJ, RO e RR. Os recortes e respostas dessas UFs ficam em `dados/<uf>/bruto/detalhes-2027/`, com `mcpextra.json` para a figura 2 do Ceará. As matrizes extensas foram lidas localmente por posição de células e texto. Consulte as diferenças entre linhas e metas nas [notas de extração](NOTAS.md).

A transcrição foi conferida nos quadros originais e normalizada em [indicadores.csv](indicadores.csv). O gerador valida o modelo, a soma das parcelas e as impressões SHA-256 em [originais.json](originais.json). Ao substituir um PDF, revise todas as páginas e valores antes de atualizar a impressão.

Com as respostas privadas presentes (defina `EPT_DIR` apontando para a pasta do acervo externo), execute `uv run python conferir_mcp.py` para conferir a ocorrência dos números ou das parcelas na saída de cada UF. A verificação textual complementa a revisão visual. As respostas ficam em `dados/<uf>/bruto/planos-2027/mcp.json`, com arquivos adicionais `mcp17.json` em AL e `mcpextra.json` em PE. A geração normal independe dessas respostas.

## Gerar e validar

Use Python 3.12 ou superior e uv. Execute na raiz deste repositório, com os PDFs locais em [planos/](planos/).

```bash
uv sync
uv run python gerar.py
uv run pytest
uv run ruff check .
uv run python checar_pii.py
uv run python -m http.server 8765 --bind 127.0.0.1
```

Abra [http://localhost:8765/publico/](http://localhost:8765/publico/) (edição pública, também acessível em URLs limpas como `/publico/noticias/<slug>/` e `/publico/sobre/`). Para a prévia local com links para os PDFs originais, abra [http://localhost:8765/index.html](http://localhost:8765/index.html) ou o arquivo `index.html` da raiz. A prévia local leva `noindex` e não deve ser publicada. Somente [publico/](publico/) é destinada à hospedagem.

O gerador monta tudo numa pasta temporária, valida dados pessoais (`checar_pii.py`) e só então substitui `publico/`. Assim, arquivos obsoletos não sobrevivem à regeneração e nenhum HTML, JSON ou XML gerado precisa ser editado à mão.

O gerador usa arquivos locais. Ele dispensa o LlamaParse e não envia documentos para serviços externos. A extração estruturada com o MCP é uma etapa separada, sujeita à revisão dos documentos e dos dados extraídos.

## Atualizar o acervo

1. **Editais.** Em [eventos.csv](eventos.csv), registre uma linha por abertura. Use `Edital` em `etapa` e o identificador da fonte oficial da UF em `fonte`. Cadastre `titulo` e `url` oficiais dessa fonte em [fontes_eventos.yaml](fontes_eventos.yaml). Se o acervo externo estiver presente (em `../ept` ou na variável `EPT_DIR`), o gerador também lê `src/panorama/estados/<uf>/fontes.yaml`. Se souber apenas o ano, registre quatro dígitos.
2. **Planos.** Confira o exercício no PDF e compare o SHA-256 com os registros existentes. Use o nome `planos/plano-de-aplicacao-uf-2027.pdf` com a sigla minúscula. Em [planos.csv](planos.csv), informe UF, período, página física a partir de 1, tema e síntese. Confira a sigla e o nome em [estados.csv](estados.csv).
3. **Revisão.** Execute os comandos acima. Confira os recortes e a relação de arquivos públicos. Alguns PDFs contêm CPFs. A verificação automática não identifica todos os dados pessoais em imagens. Os recortes públicos são refeitos a cada geração dentro da pasta temporária, sem acumular versões antigas.

## Proveniência dos planos

A pasta original continha AL, BA, GO, PB, PE, RN, RS e SE de 2027. O PDF da Bahia tem a tabela de referências truncada. O PDFium recuperou 602 páginas, mas outros leitores podem falhar. A ficha da Paraíba usa a página 7 com as margens de autenticação recortadas.

De Downloads vieram Amazonas (Plano_de_Aplicacao_Amazonas_2027.pdf), Minas Gerais (VF_PA_propag_2027.pdf), Pernambuco (planopernambuco.pdf) e o plano trienal do RN (plano-de-expansao-da-oferta-de-ept-da-rede-estadual.pdf). As cópias de AL, GO, PB, RN e RS de 2027 coincidiram por SHA-256. O plano de aplicação do RN de 2026 veio de `dados/rn/`. A origem local não comprova a versão mais recente de cada publicação.

Os documentos de Maranhão, Mato Grosso do Sul, Pernambuco e Rio Grande do Norte de 2026 e o plano trienal do RN de 2024 a 2026 ficam apenas no arquivo histórico local. Da pesquisa pública do SEI-MEC vieram os planos de 2027 de AC, AP, CE, ES, RJ, RO, RR, SP e TO, além do plano 2026/2027 do FEF do Piauí.

## Explorar cursos, escolas e investimentos

A aba **Explorar dados** permite pesquisar por município, escola, curso, eixo ou ação. Escolha uma UF para ver a ressalva específica e os subtotais financeiros por categoria. O filtro de período seleciona ações e mantém o valor anual de cada uma. Os bimestres são os declarados pelo RS. A tela não calcula gastos mensais a partir de valores anuais.

O [detalhamento revisado](detalhamento.json) alimenta `planos[].detalhes` no [JSON público](publico/dados.json). Consulte o [esquema](publico/detalhes.schema.json) e as [notas de extração](NOTAS.md) para interpretar os campos.

- `ofertas` preserva a granularidade das tabelas. A mesma combinação de escola e modalidade pode aparecer em várias linhas. A contagem na tela usa nomes distintos por UF e município. Não some matrículas de quadros independentes.
- `eixos` relaciona cursos aos quadros de SE, RS, CE e RJ, com UF e página. Uma correspondência nominal de outro estado é marcada como inferida. Quando um curso aparece em mais de um eixo, `ofertas[].eixo_declarado` prevalece sobre o eixo do curso. A falta de correspondência fica em `motivo_eixo`.
- `investimentos` contém ação, categoria editorial, valor anual em centavos, página e período. Uma previsão pode se referir a compras, execução física ou pagamento. O campo `nota` descreve o alcance da tabela estadual.
- `null` em curso, escola ou município significa que a linha não estabelece aquele vínculo. MG tem lista vazia por falta de anexo confirmado. Uma lista vazia não indica inexistência de oferta.

Ao atualizar um plano, confira a impressão do original, revise os registros estaduais e execute a geração e os testes na raiz. O gerador usa a base revisada sem reenviar documentos. O comando `EPT_DIR=/caminho/do/acervo uv run python conferir_mcp.py` requer as respostas locais individuais das rodadas de extração.

## Formas de Contratação

A aba `#formas` lê [formas.csv](formas.csv) e publica as fichas em `formas[]` no JSON. Cada ficha traz UF, estado, categoria de consulta, órgão ou programa, descrição, referência e URL. A categoria destaca o vínculo ou mecanismo documentado. Uma rede pode usar outros mecanismos. O ano de 2027 restringe os planos e não limita os exemplos de seleção.

Use fontes institucionais de abertura, regulamentos ou comunicados de seleção. Não inclua etapas individuais. A ficha de RR descreve o planejamento do estado e remete a um recorte da página 54 do plano de 2027. A URL relativa é resolvida a partir da pasta pública. O DF tem como referência a Portaria nº 315/2026. Essas fichas não geram eventos na linha do tempo.

## Publicações editoriais (Notícias, Matérias e Normas)

Textos editoriais ficam em `conteudo/noticias/` e `conteudo/materias/`, fora de `publico/`, e só entram na publicação depois de convertidos e validados por `gerar.py`. Cada arquivo tem nome em `kebab-case` (minúsculas, números e hífens; vira o `<slug>` da URL) e começa com frontmatter YAML delimitado por `---`:

```yaml
---
titulo: "Título completo da matéria"
data: "29/12/2026"
tipo: "Análise normativa"
resumo: "Uma frase clara que resume o texto e aparece nos cartões e no Open Graph."
fontes:
  - titulo: "Resolução CNE/CP nº 2, de 11 de novembro de 2026"
    url: "https://www.in.gov.br/"
  - "Referência bibliográfica que não tenha URL oficial estável."
tags: ["CNE", "diretrizes"]
didatico: true
relacionados:
  - titulo: "Leitor da Resolução (em construção)"
    url: "/normas/index.html"
---
```

Regras do formato:

- Campos obrigatórios: `titulo`, `data` (`dd/mm/aaaa` ou `aaaa`), `tipo`, `resumo`, `fontes` (lista não vazia; URLs precisam ser `http(s)`) e `tags` (lista). Campos opcionais: `slug`, `didatico` (exibe o aviso de síntese de estudo com prevalência do DOU) e `relacionados` (`url` iniciando com `/` é interna; `https://` é externa).
- O corpo é Markdown comum, incluindo tabelas, listas e citações. HTML bruto e `<script>` são escapados por segurança.
- Cada página recebe `<link rel="canonical">` e metatags Open Graph apontando para a URL limpa `https://portalept.terrasolta.eco.br/<secao>/<slug>/`, referência ABNT pronta com botão **Copiar referência ABNT** (além do texto estático em `<pre>`), sumário lateral, fontes ao final e lista de conteúdos relacionados.
- `publico/feed.xml` é o RSS 2.0 estático de notícias e matérias. Novos textos entram automaticamente no feed e nas páginas `/noticias/` e `/materias/`.
- Nunca inclua nos arquivos de `conteudo/` telefone, e-mail, CPF, endereço, links para o currículo em PDF ou dados de terceiros. `checar_pii.py` verifica todos os HTML, JSON, XML, CSS e JS de `publico/` antes de a pasta ser publicada e impede qualquer publicação se encontrar padrão de dados pessoais.

### Caderno de estudo

No [leitor da resolução](https://portalept.terrasolta.eco.br/normas/resolucao-cne-cp-2-2026/), use **Favorito** ou **Anotar** em qualquer artigo. **Meus marcadores** reúne favoritos e artigos com nota (até 1.000 caracteres por artigo). Apague o texto para remover uma nota.

O caderno fica no `localStorage` deste navegador e aparelho. Se o armazenamento falhar, exporte antes de fechar a aba. **Exportar caderno** baixa um JSON com as notas em texto aberto. Guarde-o em local privado. **Importar caderno** aceita arquivos da mesma resolução (versão 1, até 1 MB), reúne favoritos e mantém a nota local em caso de conflito. **Limpar caderno** pede confirmação e afeta só esta resolução.

### Extração local das normas (Resolução CNE/CP nº 2/2026)

O PDF oficial de referência fica fora de `publico/` e fora do controle de versão, em `normas/resolucao-cne-cp-2-2026.pdf` (`/normas/*.pdf` está no `.gitignore`). A publicação e o repositório guardam somente o texto normativo validado (ato público) e os metadados em [conteudo/normas/resolucao-cne-cp-2-2026.json](conteudo/normas/resolucao-cne-cp-2-2026.json), enquanto a impressão SHA-256 e as URLs oficiais (DOU e CNE/MEC) ficam registradas em [originais_normas.json](originais_normas.json).

Para reextrair localmente a partir do PDF (35 páginas físicas, 14 capítulos, 75 artigos e 29 verbetes no art. 2º), execute `uv run python extrair_resolucao.py`. Não substitua o PDF em `normas/` sem revisar o SHA-256, as páginas físicas (`1..35`) e a transcrição completa. A camada de leitura didática (campos *Em linguagem clara*, *O que exige na gestão*, *Prazo e responsável* e *Exemplo prático* dos 75 artigos) fica separada em [conteudo/normas/resolucao-cne-cp-2-2026-didatico.json](conteudo/normas/resolucao-cne-cp-2-2026-didatico.json) e é validada pelo modelo Pydantic antes de gerar `/normas/resolucao-cne-cp-2-2026/`.

## Implantação no Cloudflare Workers

O [workflow Portal EPT](.github/workflows/portal.yml) gera o portal, executa os testes, o Ruff e a verificação de dados pessoais e simula o deploy com o Wrangler. Pull requests para `main` passam por essas verificações. Um push para `main`, inclusive um merge, autoriza a publicação automática após a validação. Revise os recortes visualmente antes do merge.

O [wrangler.jsonc](wrangler.jsonc) publica somente `./publico` no Worker `portal-publico-ept` em [portalept.terrasolta.eco.br](https://portalept.terrasolta.eco.br). O build usa os arquivos versionados e dispensa o acervo externo.

Configure em **Settings → Secrets and variables → Actions** os dois segredos de repositório usados na etapa de publicação.

- `CLOUDFLARE_ACCOUNT_ID` identifica a conta que hospeda o Worker.
- `CLOUDFLARE_API_TOKEN` deve ser um token dedicado ao CI. Siga o [guia do Cloudflare](https://developers.cloudflare.com/workers/ci-cd/external-cicd/github-actions/) e restrinja o modelo **Edit Cloudflare Workers** à conta do portal e à zona `terrasolta.eco.br`.

Para publicar novamente após corrigir um segredo, abra **Actions → Portal EPT → Run workflow** e selecione `main`. O fluxo ignora a publicação de commits superados. Para um deploy manual local autorizado, execute `npm ci` e `npm run deploy` após gerar e validar o portal.

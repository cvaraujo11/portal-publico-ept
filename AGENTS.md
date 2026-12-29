# Instruções para o Observatório EPT

Leia o [README do portal](README.md), o [README da raiz](../README.md) e as [instruções gerais](../AGENTS.md) antes de editar. Estas orientações se aplicam a `portal-publico/`. Mantenha os panoramas internos separados da edição pública.

## Escopo editorial

- Na linha do tempo, publique somente **editais de abertura** para docência na EPT estadual. Informe a rede, a forma de contratação, a identificação do edital, a data documentada e a fonte oficial. O recorte de 2027 vale apenas para os planos.
- Exclua convocações, chamadas de candidatos, listas de inscritos ou aprovados, provas como eventos, resultados, classificações, homologações, admissões, folha de pagamento e cruzamentos individuais. A restrição inclui contagens, resumos, links específicos para essas etapas, imagens, metadados e arquivos para download.
- Uma chamada pública que abre um processo de seleção pode entrar como edital. Uma chamada para que pessoas selecionadas se apresentem fica fora. Verifique a finalidade no texto oficial.
- Use somente **planos de aplicação do exercício de 2027**. Preserve os documentos de outros anos no acervo local. Não os envie para extração nem os inclua no catálogo.
- Diferencie metas de matrículas, turmas previstas e vagas docentes expressas em edital. Não estime contratações a partir da expansão da rede.

## Coleta e conferência

1. Trabalhe com uma UF por vez. Respeite os limites de acesso da raiz. Registre a fonte e as limitações. Não extrapole a cobertura para estados sem documentação.
2. Para um edital, confira a fonte em `../src/panorama/estados/<uf>/fontes.yaml`. Prefira o documento de abertura. Revise também o título e a URL que o gerador incorpora ao JSON. Mantenha uma linha por edital em [eventos.csv](eventos.csv), com `etapa` igual a `Edital`.
3. Para um plano, confirme UF e exercício no conteúdo. Compare o SHA-256 e investigue versões divergentes. Registre em [planos.csv](planos.csv) a página física do PDF, contando a capa como 1. Confira tabelas, notas e margens diretamente no original.
4. Se usar LlamaParse, restrinja o envio ao material autorizado e livre de dados pessoais. Não envie originais que contenham identificadores pessoais. Guarde extrações brutas fora da publicação, em `../dados/<uf>/bruto/`. Confira os valores no PDF e registre página, unidade e contexto. Use `null` e motivo para ausências em dados estruturados. Identifique inferências.
5. Revise o texto em português claro. Use datas completas em `dd/mm/aaaa` ou somente o ano quando faltar precisão. Preserve as seções finais de método, limitações e fontes.

## Antes de entregar

- Edite os CSVs, o gerador e o modelo. Regenere a saída conforme o [README](README.md#gerar-e-validar). Não corrija o HTML ou JSON gerado à mão.
- Confira as duas abas, filtros, links e contagens no computador e no celular. Inspecione cada imagem pública visualmente, inclusive assinaturas, QR codes e rodapés. A busca textual não cobre todo o conteúdo visual.
- Execute os testes, o Ruff e a verificação de dados pessoais. Confira se `publico/` contém apenas HTML, JSON e recortes referenciados. Retire arquivos obsoletos da distribuição sem destruir os originais.
- Publique somente `publico/` quando houver autorização de hospedagem. Nunca exponha a raiz do repositório, a prévia local, credenciais ou dados brutos.

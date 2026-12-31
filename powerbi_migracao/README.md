# powerbi_migracao · do Power BI para AI/BI, React ou HTML

Aponte o link ou o arquivo de um relatório do Power BI que lê o Databricks. Saem a linhagem, o modelo semântico, o
relatório refeito em três formas, a situação de cada visual e uma matriz de prós e contras com recomendação.

**O relatório vai continuar no Power BI?** Para criar ou mudar um indicador por código, veja [MUDAR.md](MUDAR.md).

**Vai testar em outra máquina?** Siga o [guia de teste](TESTE_NO_TRABALHO.md).

```mermaid
flowchart LR
    L["Pasta com vários relatórios<br/>e versões do mesmo"] --> A
    A["Link, .pbix, .pbit<br/>ou projeto .pbip"] --> B["Leitura<br/>páginas, visuais, filtros,<br/>medidas, relações, origem"]
    B --> AS["Assessment e baseline<br/>big numbers e assinatura"]
    B --> C["Tradução<br/>DAX para SQL do Databricks"]
    C -- "não traduz com certeza" --> P["Pendência<br/>o agente propõe, você confere"]
    P --> C
    B --> ES["escopo.yml<br/>o que migrar, o modelo de página<br/>e o que entra de novo"]
    ES --> C
    ES --> FI["Dados fictícios<br/>sem acesso à origem"]
    C --> D["HTML"]
    C --> E["React (AppKit)"]
    C --> F["AI/BI"]
    B --> G["Linhagem, modelo<br/>e matriz"]
    G --> U["Unity Catalog<br/>existe? de onde vem?"]
    U --> AS
    D --> H["Homologação<br/>valores, indicadores, descrições"]
    AS --> H
    H -- "não bate: causa e refazer" --> C
    H --> O["Observabilidade<br/>etapa e parecer de cada um"]
```

## Três portas de entrada

| Porta | Como |
|---|---|
| Agente (Copilot, Codex, Claude Code) | skill `/migrar-powerbi <link ou arquivo>`: conduz tudo e resolve as pendências com você |
| Tela | `python3 paineis_html/estudio.py servir` e a caixa "Trazer um relatório do Power BI": link, arquivo ou pasta, com abas para a escolha do que migrar, o assessment, a origem, a conferência, o tempo e os dados fictícios ([manual](../paineis_html/MANUAL.md)) |
| Comando | `python3 powerbi_migracao/migrar.py tudo <link ou arquivo> --nome <apelido>` |
| Pasta | `python3 powerbi_migracao/migrar.py lote <pasta> --nome <lote>`: vários relatórios de uma vez |

Para ver o resultado sem Power BI nem Databricks, abra o [exemplo](exemplo/html/relatorio.html), com dados fictícios, e a
[matriz](exemplo/MATRIZ.md) dele.

## O que cada entrada traz

| Entrada | Relatório | Modelo | Precisa de |
|---|---|---|---|
| `.pbit` | sim | sim | nada; é o mais simples e não leva dado |
| `.pbip` (pasta) | sim | sim | nada |
| `.pbix`, de qualquer tamanho | sim | sim | biblioteca `pbixray` (MIT), que lê o modelo compactado |
| `.pbix` ou `.pbip` ligado a um modelo publicado | sim | não | `--modelo` com o arquivo do modelo, ou o link; o `O_QUE_PEDIR.md` diz qual modelo e o que ele precisa ter |
| link `app.powerbi.com/groups/…/reports/…` | sim | sim | o seu login na página da Microsoft (nada a instalar) e permissão de Colaborador no workspace do Power BI |

**Login do link, sem instalar nada.** A página da Microsoft abre no navegador, você entra, e a ferramenta segue. O acesso fica só na
memória e some quando ela fecha. Se o Azure CLI já existe e tem login, vale o dele.

| Se a empresa bloqueia… | Use |
|---|---|
| o Azure CLI | o login pelo navegador, que já é o normal |
| o aplicativo de login (a mensagem traz um código `AADSTS…`) | um aplicativo da empresa, com o id em `PBI_CLIENT_ID` e, se preciso, `PBI_TENANT_ID` |
| o certificado da rede | o arquivo `.pem` da TI, na variável `SSL_CERT_FILE` |
| a API do Power BI, ou qualquer login daqui | Arquivo > Baixar este arquivo, no Power BI do navegador, e aponte o `.pbix` |
| a biblioteca `pbixray` | o `.pbit`, que não precisa dela |

O aplicativo da empresa precisa ser público, com a volta `http://localhost`, e ter a leitura e escrita de relatórios e modelos do Power BI.

**Arquivo grande.** Acima de 300 MB de modelo, a leitura usa o disco em vez da memória: reserve espaço livre de 4 vezes o tamanho do
arquivo. A cópia temporária é apagada no fim. Se o modelo não abrir (falta de espaço, formato que a biblioteca não lê), as páginas e
os visuais são lidos mesmo assim, e o aviso pede o `.pbit` só para o resto.

Link público ("Publicar na Web") e link de aplicativo não servem: eles não dão acesso à definição.

## Escolher o que migrar e acrescentar indicadores

O `tudo` deixa na pasta do relatório o `escopo.yml`, com a lista de páginas, visuais e indicadores. Edite e rode o `tudo` de
novo, ou `migrar.py escopo <apelido>`, que não relê o arquivo.

Na tela, é a aba **O que migrar** do estúdio, que grava o mesmo arquivo.

| Chave | O que faz |
|---|---|
| `modo` | `as-is` traz tudo; `parcial` deixa de fora o que estiver com `nao` |
| `modelo` | o modelo de página pronto: `original`, `organizado`, `executivo` (um resumo na frente) ou `detalhado`. Para trocar só isto: `migrar.py escopo <apelido> --pagina executivo` |
| `novos` → `indicadores` | um indicador que o Power BI não tem, em DAX, com formato e descrição |
| `novos` → `visuais` | um gráfico novo, numa página que existe ou numa nova: `cartao`, `linha`, `area`, `barra`, `barra_h`, `pizza`, `tabela` ou uma das formas abaixo |

```yaml
modo: parcial
modelo: executivo
paginas:
  "Recuperação": nao
novos:
  indicadores:
    "Saldo médio": {dax: "DIVIDE([Saldo em aberto], [Pendências em aberto])", formato: "R$ #,0.00", descricao: "Saldo por pendência"}
  visuais:
    - {pagina: "Análises novas", titulo: "Saldo médio por produto", tipo: barra_h, eixo: "Produto[Produto]", valores: ["Saldo médio"]}
```

Cinco formas mostram mais do que linha e barra:

| `tipo` | O que mostra | O que pede |
|---|---|---|
| `tendencia` | o último valor, a diferença para o ponto anterior, a meta e um minigráfico | 1 valor; o segundo, opcional, é a meta |
| `cascata` | o que aumentou, o que reduziu e o total | 1 valor. Use só com indicador que se soma: saldo não serve |
| `calor` | onde está concentrado, no cruzamento de dois campos | 1 valor e `serie` |
| `meta` | a barra do valor e o traço da meta, na mesma escala | 2 valores: o segundo é a meta |
| `multiplos` | um gráfico pequeno para cada item, todos na mesma escala | 1 valor e `serie` (mostra até 12 e avisa se houver mais) |

As cinco saem iguais no HTML e no React. No AI/BI, a cascata e o mapa de calor têm gráfico próprio; as outras três viram
linha ou colunas, e a saída avisa. Do Power BI, a cascata passa a sair como cascata, e o KPI com tendência, como cartão.

O que sai aparece na `FIDELIDADE.md` como **fora por escolha**, e o que entra, como **novo**. A homologação compara só a
parte migrada: o indicador novo não tem par no Power BI, e quem confere o número dele é você. Nome errado para com erro.

## Sem acesso aos dados de origem

Isto é opcional. Com acesso à origem no Databricks, use o `consultar`, que traz os dados reais.

Com o arquivo (`.pbit`, `.pbip` ou `.pbix`) e sem a origem, a leitura recupera páginas, visuais, medidas, relações e nomes
de tabela. Falta o dado. O comando abaixo cria um dado fictício que segue o modelo, na sua máquina:

```bash
python3 powerbi_migracao/migrar.py ficticio <apelido> --volumes 10000,100000,1000000
```

Na tela, é a aba **Dados fictícios**. Pede a biblioteca `duckdb`. O dado respeita as chaves, as relações, o calendário, os valores citados nas medidas e nos
filtros, e a parte nunca passa do todo num percentual. Sai em `ficticio/`, separado da entrega:

| Arquivo | O que é |
|---|---|
| `html/relatorio.html` | o relatório funcionando, com o aviso DADOS FICTÍCIOS |
| `FICTICIO.md` | o que foi criado, o que só funciona ali e o que pedir a quem tem o dado |
| `SIMULACAO.md` | o tempo de cada consulta em cada volume, o que pesa e o que melhora com uma tabela já somada, com o resultado conferido |
| `dados.sql` | as tabelas em SQL do Databricks; com `--destino catalogo.schema`, saem também o AI/BI e o React lendo de lá |
| `csv/` e `CONFERENCIA.csv` | para carregar o mesmo dado no Power BI Desktop e comparar as fórmulas: `migrar.py conferir <apelido> --ficticio` |
| `volume_databricks.py` | notebook para gerar volume grande com o [dbldatagen](https://github.com/databrickslabs/dbldatagen) |

Três limites. Os números são inventados: não homologam nada, e o `homologar` recusa. O tempo é uma simulação no DuckDB da sua
máquina, e não o do Databricks. E a entrega de verdade continua precisando das tabelas no Databricks: quando chegarem,
aponte cada uma em `decisoes.yml` → `fontes`, e rode `consultar` e `homologar`.

## Uma pasta com vários relatórios

`migrar.py lote <pasta> --nome <lote>` procura em toda a pasta `.pbix`, `.pbit`, `.pbip` e pastas de projeto (`.Report`,
`.SemanticModel`). Junta as versões do mesmo relatório pelo nome ("Vendas.pbit", "Vendas (1).pbix", "vendas_v2" e "Vendas -
cópia" são um só) e lê cada versão. Se forem iguais, usa a fonte mais completa: projeto, depois `.pbit`, depois `.pbix`.
O `.pbix` só do relatório, sem modelo, pega o modelo de outra versão do grupo. Se as versões diferem, usa a mais
recente, diz o que difere e sai com 1 para o dono confirmar. `.pbids` (conexão), `.rdl` (paginado) e `.pbiviz` ficam
fora, com o motivo. Saem o `LOTE.md` e a observabilidade do lote em `specs/.local/powerbi/lote_<lote>/`, e uma pasta
por relatório, como no `tudo`.

**Relações e carga:** a relação muitos para muitos é traduzida sem somar o fato duas vezes. A junção do Power Query que só filtra (`Table.NestedJoin`
interno, com a coluna removida depois) vira um `EXISTS`; a que traz coluna fica pendente. O seletor que troca o campo do gráfico (parâmetro de campo) não é migrado:
o visual fica com o campo que estava escolhido, e o `FIDELIDADE.md` lista as opções. Quer ver outra opção? Peça um visual novo em `escopo.yml`.

**Filtro nos dois sentidos:** é traduzido, também quando a relação é muitos para muitos: o filtro do fato chega ao cadastro e, por ele, a outro fato. Ele
também atravessa duas relações assim em sequência. Fica pendente quando há mais de um caminho para o filtro e na relação de um para um. O filtro de
uma tabela sem relação com o fato não muda o número, como no Power BI.

**Fórmulas que trocam a relação ou calculam valor a valor:** o tradutor lê `USERELATIONSHIP`, `TREATAS` de uma coluna, `ALLCROSSFILTERED` e a medida calculada em
cada valor (`ADDCOLUMNS`, `FILTER`, `SUMX` e as outras sobre `VALUES`), com a linha em branco do fato sem cadastro, como no Power BI. Data vazia vem antes de
qualquer data: `T[data] <= x` inclui as linhas sem data. Tabela escrita à mão (`DATATABLE`) vira SQL com as mesmas linhas. O filtro Top N é lido quando corta a única categoria do
visual, do maior para o menor, pela única medida dele; nas outras formas, use `limite` em `decisoes.yml`.

**Calendário até hoje:** `Date.From(DateTime.LocalNow())` vira `current_date()`, o dia em que a consulta roda, no fuso do warehouse. A coluna que só tira ano, mês, dia,
trimestre, início ou fim do mês de uma data (`Table.AddColumn`) é lida; com outra conta, a tabela fica pendente.

**Busca interrompida:** no `consultar` e no `refazer`, cada consulta pronta é guardada na hora em `consultas_prontas.jsonl`, na pasta da migração. Se a conexão
cair ou o programa fechar, rode de novo: a busca segue daí, por até 12 horas, e a data dos números é a da consulta mais antiga. Consulta que passa de dez minutos é
cancelada no Databricks, fica de fora com o motivo, e as outras seguem.

**Que arquivo foi lido:** o `ASSESSMENT.md` e o `origem.json` guardam o nome, a data e o sha256 do relatório e do modelo. Compare antes de juntar resultados de duas leituras.

**Grupos e bookmarks:** a posição do visual soma a dos grupos em que ele está, e o que abre escondido não cobre o resto. O que só aparece quando a pessoa
aperta um botão (bookmark) ganha uma página própria no plano, como "Vendas · Por produto", e só as necessárias para nenhum visual com dado se perder. Não quer
uma delas? Marque `nao` em `escopo.yml`. No HTML e no React, essas páginas voltam para dentro da de origem (veja "Botões"). O rótulo de referência do cartão
vai para o HTML e o React, com o título dele; no AI/BI, fica de fora, com nota. Cor por regra e limite de eixo não são migrados: o visual sai como
"trocado", com o nome do que falta.

**Relatório sem o modelo:** quando nenhuma versão traz o modelo, o lote marca "falta o modelo" e grava o `O_QUE_PEDIR.md`: o nome do modelo e do
workspace, os indicadores e as colunas que o relatório usa, e o comando para quando ele chegar. Relatórios do mesmo modelo viram um pedido só. O
`tudo` faz o mesmo para um relatório. Quando o modelo chega sem algum campo que o relatório usa, sai um aviso: pode ser o modelo errado ou outra versão.

**Entrega em `.zip`:** deixe o arquivo na pasta, ou aponte o próprio `.zip` no lugar dela. Ele é aberto em `specs/.local/powerbi/_pacotes/`, fora do
Git, e o `LOTE.md` mostra o nome do zip na fonte; apague essa pasta quando terminar. Um zip dentro de outro também é lido. Com senha, corrompido ou sem
espaço no disco, ele fica de fora, com o motivo. `.7z` e `.rar` não são abertos.

## Quando a origem é o Databricks

A leitura reconhece o conector do Databricks em cada tabela do modelo e diz quantas leem de lá. Com isso:

```bash
python3 powerbi_migracao/migrar.py linhagem <apelido> --perfil <perfil>
```

liga cada tabela ao Unity Catalog, só pela API (metadados, sem warehouse e sem cota), e responde:

| Pergunta | Onde aparece |
|---|---|
| A tabela existe? É tabela, view ou metric view? | `LINHAGEM.md` e matriz de validação |
| De onde ela vem, nível a nível, até a base bruta? | `LINHAGEM.md`, "Caminho completo" |
| As colunas que o Power BI lê existem lá? | `LINHAGEM.md`; na homologação, coluna que falta dá ressalva |
| Tem chave, tags e contrato de dados no caminho? | `LINHAGEM.md` |
| Já há metric view com medida de mesmo nome que o indicador? | `LINHAGEM.md` e melhorias do assessment |
| Lê direto da camada bruta, falta descrição, há dado pessoal sem tag? | melhorias do `ASSESSMENT.md` |

A homologação refaz essa leitura. O comando sai com 0 só quando todo objeto foi achado, com as colunas e a linhagem lidas.

Três cuidados. A API não separa "não existe" de "sem permissão": tabela não achada fica **não conferida**. A linhagem é a
que o Unity Catalog observou nas execuções: caminho vazio não prova que não há origem. E medida de mesmo nome não prova a
mesma conta: compare as definições. Se o Power BI aponta para outro workspace que não o do perfil, o documento avisa.

### O mapa: tabelas, relações e quem está no Unity Catalog

```bash
python3 powerbi_migracao/migrar.py mapa <apelido>
```

Junta o que foi lido do Power BI com o que o `linhagem` leu do catálogo e grava `mapa.html` (abra no navegador; não usa internet) e
`MAPA.md` (com o desenho em Mermaid). Não usa rede nem cota. O que sai:

- **Desenho:** as tabelas e as relações, com clique para o detalhe, busca e filtro por situação.
- **Situação de cada tabela:** no Unity Catalog · não achada · não conferida · fora do Databricks · criada no Power BI · origem não reconhecida, com o motivo.
- **Relações conferidas:** quais têm chave e relação declaradas no catálogo. Chave declarada não é prova: o Databricks não impede repetição, e view não guarda chave.
- **Linhagem:** da base bruta aos visuais, tabela a tabela.
- **O que rever:** tabelas sem relação, sem uso e parâmetros de campo, cujo uso o arquivo não diz.

Sem o `linhagem`, o mapa sai do mesmo jeito, e as tabelas do Databricks ficam "não conferida". Precisa do modelo (`.pbit`, `.pbip` ou `.pbix` com
modelo). Rodar `tudo` de novo apaga o mapa antigo, para ele não valer pela leitura nova.

Para SQL escrito no Power BI, o `linhagem` acha as tabelas de três partes (`catálogo.schema.tabela`) do `FROM` e do `JOIN`, mas não
confere as colunas.

**Se a conexão cair no meio**, nada é gravado pela metade: `dados.json` e `catalogo_uc.json` continuam como estavam, e o
comando ou a tela diz se foi a rede, o login ou a cota. Na tela, a tentativa seguinte faz só as consultas que faltaram
([manual](../paineis_html/MANUAL.md)).

## Filtros e período no HTML

O HTML não consulta na hora: os números vão prontos dentro dele. O `consultar` leva a tela sem filtro, cada opção sozinha e, a mais, as
combinações de filtros e de período que couberem em 800 por consulta. Um grupo de filtros entra inteiro ou não entra, e os menores vêm antes.

- **Período:** abre no do original, e a lista traz os anos e os 24 últimos meses com dado.
- **Combinação que não coube:** o visual mostra um aviso, nunca o número de outro filtro.
- **Consulta que falhou ou passou de 50 mil linhas:** o visual volta a um filtro por vez.
- **Filtro por dado pessoal:** fica só em Todos, e os valores dele não entram no arquivo.
- **Gastar menos:** `consultar <apelido> --combinacoes 200` reduz o limite, e `0` desliga. A consulta maior usa mais warehouse.

## Matriz com subtotal no HTML e no React

A matriz abre no nível que o original mostra. A seta abre ou fecha um grupo, e o `±` do cabeçalho, todos.

- **Cada nível tem a sua consulta.** A tela não soma nada, porque percentual e média não se somam. São até 2 consultas a mais por matriz, ou 6 com campo em colunas.
- **Mais de 3 níveis:** o subtotal vai até o 2º; os de baixo aparecem juntos, na mesma linha.
- **Detalhe fora do arquivo** (dado pessoal ou linhas demais): o HTML mostra os níveis de cima e o motivo.
- **AI/BI:** sai sem subtotal por nível, com tudo aberto.
- **Ainda não faz:** subtotal entre níveis de coluna e grupo aberto um a um no original.

## Botões

No HTML e no React, três botões no alto escolhem o estilo: **Fiel ao original** (o padrão, e o que se homologa), **Moderno** e **Moderno escuro**. Os números
são os mesmos nos três. No moderno, a legenda liga e desliga cada série, e arrastar sobre um gráfico de linha ou de área aproxima o trecho. As apresentações e a
conferência de layout usam sempre o fiel.

Clicar num item de gráfico, tabela ou matriz filtra os outros visuais da página, como no Power BI; clicar de novo, ou no aviso "Clique: …", tira o filtro. Vale
quando o campo do item também é filtro da página, e respeita o visual que no original ignorava o clique. No HTML, usa só as combinações que o arquivo já traz.
No React, cada clique novo consulta o Databricks e gasta cota. Ainda não filtram: data, mapa de calor, cascata, barra com meta e gráficos lado a lado.

No HTML e no React, os botões do original (bookmarks) trocam o que a página mostra sem sair dela, no lugar deles: navegador de indicadores, forma ou
imagem com o clique ligado a um bookmark. Cada clique muda só o que o bookmark guarda, e os efeitos se somam. O que nenhum botão da página alcança ganha
um botão em cima dela, ao lado de "Como a página abre", que volta ao começo e limpa os filtros.

O filtro guardado vale quando é um valor só, ou "Todos". Com vários valores, período ou filtro fora da segmentação, ele não é aplicado: o botão leva
um `*` e a migração avisa. A segmentação que mora num painel escondido filtra a página toda, como no original; com o painel fechado e um valor
escolhido, a tela diz qual. No AI/BI, cada botão que mostra algo novo continua sendo uma página.

## Dica ao passar o mouse

No HTML e no React, a dica mostra os valores do gráfico e as medidas que o original põe em "Dicas de ferramenta", na mesma consulta. Ficam
de fora, com aviso: a medida que não traduz, a coluna solta, os extras de tabela, matriz e cartão, e a página usada como dica. O AI/BI não mostra os extras.

## Desempenho: o tempo de cada versão

O `consultar` mede cada consulta no Databricks, e a homologação pelo link mede cada pergunta DAX ao Power BI. Pelo
arquivo, exporte o Performance Analyzer do Power BI Desktop e passe com
`migrar.py desempenho <apelido> --analisador <arquivo.json>`. Sai o `DESEMPENHO.md`, com o tempo de cada indicador
(visual), a abertura de cada página (a consulta mais lenta dela, porque correm juntas), o total, o ganho em % (só do que
foi medido nos dois lados) e o
comparativo entre as rodadas do `refazer`. O tempo entra na matriz de validação só como informação: não barra a
homologação. Meça mais de uma vez: o tempo do Databricks muda com o warehouse frio e com o cache, e a consulta do HTML
já traz todos os valores de filtro.

## Assessment, baseline e observabilidade

Toda leitura grava o `ASSESSMENT.md`, com os big numbers do que existe no Power BI e o que a migração cobre:

| Grupo | O que conta |
|---|---|
| tabelas e fontes | total, por modo, de data, objetos do Databricks, origem com pendência |
| colunas | total, calculadas, ocultas, com descrição, hierarquias |
| joins | total, ativos, inativos, nos dois sentidos, muitos para muitos |
| indicadores | total, usados nos visuais, sem uso, com descrição e formato, complexidade (simples, média, complexa) e funções DAX por família |
| regras | filtros de relatório, de página e de visual, papéis de segurança por linha, parâmetros |
| relatório | páginas, visuais e tipos |
| migração | visuais por situação, indicadores migrados e cobertura, consultas conferíveis pelo link |

O assessment também propõe **melhorias** para aplicar na migração, cada uma com a prática do
[framework](../docs/04_FRAMEWORK.md) e a prioridade:

| Área | Exemplos do que aponta |
|---|---|
| desempenho | join nos dois sentidos ou muitos-para-muitos (P05, P08), indicador complexo que vai melhor na gold ou numa metric view (P18, P19), coluna ou tabela calculada em DAX, tabela com mais de 32 colunas (P47), página com muitos visuais, indicador sem uso |
| governança | tabela fora do Databricks, SQL escrito no Power BI que deve virar view da gold (P05, P16), falta de descrição (P13, P14), indicador sem formato (P52) |
| ontologia | ficha de KPI e metric view com sinônimos para cada indicador usado (P18, P52), saldo semiaditivo (P07, P19), a mesma fórmula com nomes diferentes, inteligência de tempo sem calendário |
| segurança | segurança por linha a recriar no Unity Catalog, coluna com cara de dado pessoal a marcar com tag (P15, P17), RLS com join nos dois sentidos |

Nada disso muda o workspace: cada melhoria pede o sim do dono, e o sim fica registrado.

### Melhorias aprovadas: da proposta à prova

Cada leitura grava o `MELHORIAS.md`, com a situação de cada item, os ajustes de quem fica no Power BI e quem faz cada um. As decisões entram pelo comando:

```bash
python3 powerbi_migracao/migrar.py melhorias <apelido>
python3 powerbi_migracao/migrar.py melhorias <apelido> aprovar <id> --por "<nome>"
python3 powerbi_migracao/migrar.py melhorias <apelido> recusar <id> --por "<nome>" --motivo "<por quê>"
python3 powerbi_migracao/migrar.py melhorias <apelido> pedido
python3 powerbi_migracao/migrar.py melhorias <apelido> feita <id> --por "<nome>" --evidencia "<commit, view ou tela>"
```

`--itens "a;b"` decide só alguns. O que foi resolvido apenas no relatório novo leva `--no-novo` na `feita`.

- **Aprova uma pessoa, e só o que ela viu.** Item que aparece depois volta a pedir decisão. O histórico fica em `melhorias.yml`, sem apagar linha antiga.
- **"Feita" é o que alguém disse; "resolvida" é o que a releitura mostra.** Rode `tudo` de novo (ou `linhagem`, para o que vem do catálogo): se o item não aparece mais,
  fecha sozinho. Se ainda aparece, o comando avisa e sai com código 1.
- **O que não foi lido não fecha nada:** relatório sem modelo ou catálogo sem permissão deixam o item em "não lida desta vez".
- **O que a origem não prova** (ficha de KPI, segurança por linha, dado pessoal apontado só pelo modelo) fica como "dita feita, sem prova automática".
- **`pedido` prepara o que se faz por código:** fórmula repetida, formato e descrição de medida viram um rascunho para o [`mudar.py`](MUDAR.md), que propõe, compara os números
  com a `regressao` e aplica num projeto `.pbip`. Descrição e formato saem vazios, porque são de quem conhece o indicador, e o `mudar.py` recusa vazio.

A seção **Se ficar no Power BI** traz os ajustes do
[guia da Microsoft](https://learn.microsoft.com/pt-br/azure/databricks/cheat-sheet/power-bi), cada um com o que muda na migração:

| O que confere | Quando aponta |
|---|---|
| modo de armazenamento | dimensão em DirectQuery junto de um fato em DirectQuery (o guia pede Dual) |
| atualização incremental | fato em Import com uma partição só |
| integridade referencial | join em DirectQuery sem a opção marcada; manda testar as órfãs antes. Já marcada, vira risco: o Power BI esconde as órfãs, e o total novo pode sair maior |
| agregações e paralelismo | há DirectQuery sem tabela de agregação, ou com os limites no padrão |
| botões de filtro | página com 2 ou mais filtros e sem "Aplicar todas as segmentações" |
| parâmetros | endereço do workspace fixo na consulta |

Se o arquivo não deixa ler os modos, a seção diz **Não avaliado**, e não "nada a apontar".

A primeira leitura vira a **baseline** (`baseline.json`, com a assinatura do modelo e do relatório), que não se reescreve
sozinha. As leituras seguintes, o `refazer` e a homologação comparam com ela. Se a origem mudou no meio da migração, a
homologação dá ressalva. `migrar.py assessment <apelido> --nova-baseline` troca a referência, com o sim do dono.

Cada etapa (leitura, catálogo, consulta, homologação e cada rodada) vai para `eventos.jsonl`. `migrar.py observar` monta o
`OBSERVABILIDADE.md`, `.json` e `.html` de todos os relatórios da saída. Cada um aparece com a etapa, o parecer, as
rodadas, os big numbers, os pendentes, a cobertura e se a origem mudou. No fim, uma tabela mostra as causas das
diferenças em todas as homologações.

## O que sai

Tudo em `specs/.local/powerbi/<apelido>/`, **fora do Git**:

| Arquivo | O que é |
|---|---|
| `mapa.html` e `MAPA.md` | o desenho das tabelas e relações, quem está no Unity Catalog e quem não está, com o motivo; saem do `mapa` |
| `LINHAGEM.md` e `catalogo_uc.json` | do visual à medida, à coluna e à tabela do Databricks; depois do `linhagem`, da tabela até a base bruta |
| `MODELO.md` | relações, medidas (usadas ou não), colunas calculadas e segurança por linha |
| `FIDELIDADE.md` | cada visual: igual, trocado, traduzido pelo agente ou pendente |
| `escopo.yml` | o que migrar, o modelo de página e o que entra de novo; você edita |
| `ficticio/` | o relatório com dados fictícios, a simulação de volume e o dado criado |
| `PENDENCIAS.md` e `decisoes.yml` | o que não foi convertido com certeza e a resposta |
| `MATRIZ.md` | prós e contras das 5 opções, com notas e recomendação |
| `html/relatorio.html` | um arquivo só, que abre sem rede |
| `react/` | camada para um app do AppKit; cada consulta roda como a pessoa que abriu |
| `aibi/painel.lvdash.json` | painel AI/BI pronto para criar |
| `sql/` | uma consulta por visual |
| `CONFERENCIA.csv` e `.md` | os números do Databricks ao lado dos do Power BI: o total de cada cartão, tabela e matriz, o maior ponto de cada valor de cada gráfico e tabela e, da medida que só aparece em gráfico ou como texto, 3 pontos. Linha em branco impede a homologação; se os dois lados estão sem número, escreva `vazio`. Número abreviado (`34,30 Mi`) é recusado. A coluna `filtros` diz com que período e filtros ler o Power BI |
| `ASSESSMENT.md`, `assessment.json` e `baseline.json` | big numbers da origem, riscos, cobertura da migração e a baseline |
| `eventos.jsonl` | o diário: cada leitura, consulta e homologação |
| `DESEMPENHO.md`, `desempenho.json` e `tempos.json` | tempo de cada indicador e de abertura de cada página, Power BI × Databricks, por rodada |
| `HOMOLOGACAO.md`, `.csv` e `.json` | a matriz de validação (valores, indicadores, descrições e estrutura), o diagnóstico do que não bate e o parecer |
| `LAYOUT.md`, `LAYOUT.html` e `layout/` | a conferência da aparência, com as fotos das páginas |
| `rodadas.json` | cada rodada do `refazer`: parecer, reprovados e causas |

## Layout: o painel com a aparência do original

O HTML e o React usam a fonte, o tamanho, as cores, a borda, a sombra e o fundo que estão no arquivo e no tema do Power BI, põem cada filtro no lugar em
que ele estava e desenham as imagens e as formas simples (retângulo, círculo e linha). O número segue a unidade e as casas do original. O painel AI/BI
não tem esses recursos: nele valem as cores das séries e a posição.

`migrar.py layout <apelido>` confere de dois jeitos independentes e grava o `LAYOUT.md`, sem usar o warehouse:

| Conferência | O que olha | Do que precisa |
|---|---|---|
| pelo arquivo | cada visual está no painel, no mesmo lugar e tamanho; o que o arquivo pede e o painel não desenha sai escrito | nada |
| pela imagem | a foto da página original contra a da nossa, visual por visual: cor do fundo, cor do desenho e onde há desenho | `--original` com o `.pptx` de Exportar > PowerPoint (como imagem), ou uma pasta com um `.png` por página |

Com a foto, sai também o `LAYOUT.html`, com as duas páginas lado a lado e uma por cima da outra. A nossa foto é tirada pelo Chrome ou pelo Edge da máquina,
sem janela; outro navegador entra por `PBI_NAVEGADOR`. Deixe os dois lados com o mesmo dado e os mesmos filtros, senão as barras mudam de tamanho.
O layout não muda o parecer dos números.

Não são desenhados: cor por regra, seta e outras formas, imagem acima de 400 KB, espaçamento fino e título de eixo. O relatório lido pelo link vem sem as imagens.
Página reorganizada por `escopo.yml` usa a nossa grade, sem as formas e letras do original.

## Homologação: o agente confere, explica e refaz

`migrar.py homologar <apelido>` compara o que foi criado com o Power BI de origem e monta a matriz de validação:

| Grupo | O que confere | Bloqueia? |
|---|---|---|
| recortes | os mesmos visuais com cada opção de cada filtro, um mês por vez e uma combinação de filtros (`migrar.py recortes`); o que ficou de fora aparece. Pelo arquivo, os valores do Power BI se anotam no passo Conferir da tela, em "Com outros filtros", ou no `RECORTES.csv` | sim, quando dá diferente |
| valores | cada valor de cada visual, chave a chave, pelo link (DAX no próprio Power BI) ou pelo `CONFERENCIA.csv` | sim |
| indicadores | cada medida usada no Power BI está no relatório novo, com valores conferidos; formato e nome ao lado | valor e presença, sim; formato, não |
| descrições | a descrição de cada medida e coluna do Power BI chegou ao HTML (ao passar o mouse) e ao AI/BI (descrição do visual); e bate com o comentário do Unity Catalog, lido só pela API | não |
| linhagem | cada objeto do Databricks existe no Unity Catalog, com as colunas que o Power BI lê | não |
| estrutura | páginas e visuais pendentes; trocas de desenho ficam como informação | sim |

O parecer é HOMOLOGADO, HOMOLOGADO COM RESSALVAS, NÃO CONCLUSIVO ou REPROVADO. Não conferido nunca conta como aprovado
(L41), e o comando só sai com 0 quando homologa. Cada valor que não bate recebe uma causa provável, com a evidência, de
quem é a vez e o que fazer: dados de dias diferentes (pela última data dos dois lados), arredondamento abaixo da casa
mostrada, linhas duplicadas na junção (todas as linhas no mesmo múltiplo), sinal invertido, escala de percentual,
membro em branco, linhas a mais ou a menos, total que não é a soma ou tradução da medida.

Com a causa, o agente corrige `decisoes.yml` e roda `migrar.py refazer <apelido>`: relê a origem, aplica as correções,
consulta (warehouse) e homologa de novo, até 3 rodadas; depois, só com o sim do dono (`--mais`). Divergência que fica é
aceita só pelo dono, em `decisoes.yml` → `aceites`, com `motivo` e `aprovado_por`; o agente não aceita, e o parecer
vira HOMOLOGADO COM RESSALVAS.

Toda diferença leva uma classe, na coluna `classe` da matriz e na seção "De quem é cada diferença". O código só sugere as que
bloqueiam: **defeito nosso**, **contrato ambíguo** (os dois lados leem dias diferentes, ou têm descrições diferentes) e **sem explicação**. As que
explicam são do dono, em `classe` no aceite: **defeito na origem**, **defeito no antigo** ou **mudança aprovada** (a que vale quando
ele não escreve nenhuma). As mesmas classes valem no `linhagem_base.py comparar` (`governanca/classes_diferenca.py`). As travas têm mutantes em `governanca/mutantes.py` (portão `homologacao`).

## Do relatório à apresentação

`migrar.py apresentar <apelido>` leva os números já consultados ao formato da [apresentação](../paineis_html/README.md#apresentações-os-mesmos-números-por-público),
sem consulta nova; `--ficticio` faz o mesmo com o dado inventado. Depois, `apresentacao.py gerar` e `conferir` na pasta que ele mostra.

- **Que número vale:** o do relatório sem filtro de tela. O período em andamento aparece no gráfico e fica fora das comparações. O rodapé diz o
  período usado e, se o Power BI foi salvo com um filtro, qual é: a tela dele abre em outro número.
- **O que é bom ou ruim:** só a pessoa diz, com `--subir` e `--descer` e o nome do indicador. Sem isso, não há conquista nem alerta.
- **Definição e conta:** as do Power BI. As fichas de indicador deste projeto não entram.
- **Homologação:** reprovada, não vira apresentação; sem ela, o rodapé de cada slide diz que os números ainda não foram homologados.
- **O que fica de fora** sai com o motivo: forma que os slides não desenham, dado pessoal, linha repetida. Cartão repetido em várias páginas sai uma vez.

## O que ele não faz

- **Não inventa.** Função que não conhece com certeza vira pendência, e não um número aproximado. `RANKX`, `CROSSFILTER`, tabela
  resumida por colunas de tabelas diferentes e `ALLSELECTED` dentro de um cálculo valor a valor caem aqui.
- Não migra segurança por linha, detalhamento, destaque cruzado, dicas personalizadas nem visuais
  de fabricantes. A segurança por linha precisa ser recriada no Unity Catalog **antes** de abrir o relatório novo.
- Não refaz passos complexos do Power Query nem traz para o Databricks o dado que vem de fora: ele aponta a tabela e o
  passo. Até lá, o `ficticio` mostra o relatório com dado inventado.
- O HTML só traz as combinações de filtro que couberam no limite, e o período nele é um mês ou um ano, não um dia qualquer (veja "Filtros e
  período no HTML"). No React e no AI/BI, a combinação e as datas são livres. Período relativo a hoje fica pendente até alguém escrever as datas em
  `decisoes.yml` (`filtros`, com `de` e `ate`). No HTML, coluna com nome de dado pessoal fica de fora (nome de cliente ou
  de corretor, documento, contato, endereço, CEP; a regra é de `governanca/padroes_pii.py`). A trava usa o nome da coluna e o da tabela: um nome que não avisa, como
  `campo_1`, passa. Confira antes de enviar o arquivo a alguém. Se no original cada pessoa via só a sua parte, o HTML avisa que quem abre vê tudo.
- Nada é publicado: `publicar` só mostra o comando.

## Outras formas de fazer

| Opção | Quando usar |
|---|---|
| [Genie Code `/importBI`](https://docs.databricks.com/aws/en/dashboards/manage/import-bi) (oficial) | você tem o `.pbit` e o recurso de IA de parceiros ligado; cria também as metric views, aceita só o modelo (`.tmdl`), de 2 a 100 arquivos de um volume e confere com o Power BI ao vivo (prévia). Não lê `.pbix` nem link. Um [relato da comunidade](https://community.databricks.com/t5/genie-hub/how-good-is-the-new-importbi-genie-skill/td-p/162083) aponta falha em grupos de cálculo, parâmetros de campo e medidas entre fatos: homologue também o que ele gerar |
| [Acelerador de migração do Power BI](https://github.com/databricks-solutions/powerbi-on-databricks-migration-accelerator) | quer manter o Power BI e só trocar a fonte para o Databricks SQL |
| [automated-uc-metric-views](https://github.com/databrickslabs/automated-uc-metric-views) | quer gerar metric views a partir do que já existe |
| [powerbi-analyzer](https://github.com/databricks-solutions/powerbi-analyzer) | quer auditar o modelo antes de decidir (já usado neste projeto) |
| [aibi-dashboards-external-embedding](https://github.com/databricks-solutions/aibi-dashboards-external-embedding) | quer mostrar o painel AI/BI dentro de outro site |
| Só um espaço Genie | as pessoas usam o relatório para achar um número, não para acompanhar |

Nenhum desses projetos refaz um relatório inteiro a partir do link ou do `.pbix`; por isso este módulo existe. O leitor do
`.pbix` é o [pbixray](https://github.com/Hugoberry/pbixray).

## Técnico

| Arquivo | Papel |
|---|---|
| `leitor.py` | link (APIs do Fabric e do Power BI), `.pbix`, `.pbit` e `.pbip` para um formato só |
| `dax.py` | lê o DAX e traduz para SQL do Databricks, ou recusa com o motivo |
| `desenho.py`, `motor.js`, `motor.css`, `react_modelo/` | o plano de cada página e as três saídas; HTML e React usam o mesmo motor |
| `migrar.py` | os comandos, os documentos, a matriz e a conferência |
| `homologar.py` | a matriz de validação, o diagnóstico e o parecer; `homologar.py testar` roda sem rede e sem DuckDB |
| `assessment.py` | big numbers, baseline, diário e observabilidade; `assessment.py testar` também roda os testes do lote |
| `melhorias.py` | quem aprovou cada melhoria, em que pé está e o que a releitura confirma; os casos ficam em `testes_melhorias.py` |
| `pacote.py` | abre a entrega em `.zip` com segurança |
| `lote.py` | a pasta com vários relatórios: descobre, agrupa as versões, escolhe a fonte e migra cada um |
| `escopo.py` | a escolha do que migrar, os modelos de página, os indicadores e visuais novos |
| `ficticio.py` | o motor de dados fictícios, a simulação de volume e o notebook do dbldatagen |
| `testes.py`, `prova.py` | `migrar.py testar`: sem rede; com o DuckDB, refaz as 51 medidas do projeto por outra conta e compara |

`exemplo/` é gerado por `python3 powerbi_migracao/migrar.py exemplo` (pede o DuckDB). Não edite.

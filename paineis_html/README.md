# paineis_html · painel HTML a partir de um pedido em texto livre

Fases H1 e H2 do desenho em [PAINEL_HTML.md](../referencias/fabrica_agentica/PAINEL_HTML.md). Aqui fica a parte que
não depende de modelo: o formato da especificação, o checador, a consulta só de leitura, o gerador HTML e a
conferência. Quem leva o pedido do usuário até a especificação é a skill `/painel-html`
([.agents/skills/painel-html/SKILL.md](../.agents/skills/painel-html/SKILL.md), com cópias geradas para o Copilot e
o Claude Code).

**Painel com dado real fica fora do Git**, em `specs/.local/paineis/<nome>/` (decisão do dono em 15/12). Só o exemplo
fictício fica no repositório.

## Como funciona

| Passo | Quem faz | Arquivo |
|---|---|---|
| Entender o pedido, escolher os KPIs das [fichas](../governanca/kpis/FICHAS.md), escrever o SQL sobre as metric views | o agente, pela skill `/painel-html` | `painel.yml` |
| Checar a especificação (regras H01 a H16) | `painel_html.py checar` | — |
| Rodar as consultas (só leitura, com o sim do dono) e guardar só agregados, com a hora e o hash | `painel_html.py consultar`; no exemplo, um gerador fictício | `dados.json` |
| Desenhar o HTML | `painel_html.py desenhar` | `painel.html` |
| Oferecer quatro modelos com os mesmos dados e adotar o escolhido | `painel_html.py variantes` e `escolher` | `variantes/index.html` |
| Conferir que o HTML carrega o `dados.json` e que cada KPI é a conta refeita do dado | `painel_html.py conferir` | — |

**O modelo nunca escreve um número no painel.** O texto livre da especificação não pode ter número (H07): todo número
vem do `dados.json`, e a conferência prova isso.

**Linha repetida é barrada (H16).** Se a mesma combinação, como mês e forma de pagamento, vem duas vezes, o total soma a parte em
dobro e pode trocar queda por alta. A chave são as colunas de texto, os eixos e o que a tabela mostra como texto. Quando o dado é mais
detalhado de propósito, declare a chave no dataset, por exemplo `chave: [mes, forma_pagamento, loja]`. O valor medido não entra na
chave. Painel e apresentação param antes de desenhar, e os dois `conferir` também acusam dado mudado depois da consulta.

## Modelos para escolher

`painel_html.py variantes <pasta>` desenha o mesmo pedido em quatro modelos e monta uma galeria para abrir no navegador.
Muda só o arranjo e a forma dos gráficos: o SQL e o `dados.json` são os mesmos, sem consulta nova.

| Modelo | Para quem | O que mostra |
|---|---|---|
| `original` | quem pediu | o painel como foi escrito, com abas |
| `executivo` | diretoria | uma tela: indicadores, a tendência principal e até dois gráficos de apoio |
| `graficos` | quem compara formas | as mesmas abas, com outra forma em cada gráfico |
| `relatorio` | quem lê, imprime ou manda em PDF | uma página, cada gráfico seguido da tabela |

`painel_html.py escolher <pasta> <modelo>` adota o escolhido. A galeria lembra também a opção do app React, com o comando
`appkit`. O exemplo está em [exemplos/carteira/variantes/](exemplos/carteira/variantes/index.html). Para a pessoa montar o painel
sozinha, o caminho é a tela do estúdio, mais abaixo: ela tem os próprios modelos e troca gráfico por gráfico.

| | HTML | App React |
|---|---|---|
| Dado | gravado na hora da consulta | consultado quando a pessoa abre |
| Acesso | quem tem o arquivo vê tudo | o Unity Catalog aplica a permissão de cada pessoa |
| Onde roda | em qualquer navegador, sem servidor | Databricks App (no Free Edition, até três) |
| Quando usar | mandar, imprimir, guardar como evidência | uso diário, público com acessos diferentes |

Dois campos da especificação valem nos dois: `eixo_zero: false` aproxima o eixo de uma linha que fica perto do teto, e
`ordenar: nao` mantém a ordem do SQL na barra deitada.

## Galeria de modelos animados

`galeria.py gerar <pasta>` escreve um arquivo só, `galeria.html`, que abre sem internet. A pessoa escreve o que quer ver, e o
modelo que mais combina vem primeiro, com a prévia feita com os dados dela. Trocar de modelo não faz consulta nova.

| Modelo | Prateleira | Do que precisa | O que mostra |
|---|---|---|---|
| Resumo executivo | Executiva | um cartão e uma linha com três períodos | indicadores, tendência e o que mudou no último mês |
| Inadimplência por atraso | Seguros | um valor por faixa de atraso, em dias, em dois meses ou mais | filme mês a mês, peso de cada faixa e mapa de calor |
| De onde veio a variação | Investigação | um valor que se soma, aberto por item, completo em dois meses ou mais | cascata de um mês ao outro, passo a passo, e a do período inteiro |
| Realizado e meta | Financeira | um visual do tipo `meta`, mês a mês (serve para previsto × recebido) | o desvio de cada mês e, se o indicador for aditivo na ficha, o desvio somado |
| Recuperação por safra | Seguros | uma taxa por safra, com três safras ou mais | clicar numa safra compara com as outras |
| Corrida do mês a mês | Financeira | um valor por item que não é faixa de atraso, completo em três meses ou mais | quem lidera em cada mês |
| Fila de prioridade | Operacional | uma tabela com um nome e um valor que se soma, em três linhas ou mais | a ordem por valor, com o acumulado, e o destaque ao clicar |

- Modelo sem o dado de que precisa aparece apagado e diz o que falta.
- O que se soma vem da ficha do indicador (`governanca/kpis/`): média, percentual e contagem distinta não viram total, parte nem ordem.
  Coluna sem ficha só entra com `somavel: true`, no widget ou na coluna da tabela, escrito por quem sabe que ela se soma.
- As frases e as contas saem do `galeria.py`, por regra, sem IA. A página só desenha. A sugestão também é por palavras do pedido.
- Se o cartão e a soma das faixas discordam no mesmo mês, a página avisa.
- A fila é por grupo (no exemplo, por produto), sem caso a caso e sem dado pessoal.
- Os gráficos são do [Apache ECharts](https://echarts.apache.org/) 6.1.0 (licença Apache 2.0), guardado em `galeria_web/` e
  conferido pelo sha256 a cada geração. Ele deixa cada arquivo com cerca de 1,2 MB.
- As cores vêm de `docs/marca/marca.json`: são do projeto, não a marca de uma empresa.

Há dois exemplos fictícios: [carteira](exemplos/carteira/galeria.html), com seis modelos, e
[recebimento](exemplos/recebimento/galeria.html), com o da meta. Para saber o que sugerir sem abrir a página:

```bash
python3 paineis_html/galeria.py sugerir paineis_html/exemplos/carteira "por onde a equipe deve começar?"
```

## Apresentações: os mesmos números por público

`apresentacao.py` usa a mesma pasta do painel (`painel.yml` e `dados.json`), então não consulta nada e não gasta cota:

```bash
python3 paineis_html/apresentacao.py sugerir paineis_html/exemplos/carteira
```

```bash
python3 paineis_html/apresentacao.py gerar paineis_html/exemplos/carteira
```

Relatório migrado do Power BI entra pelo mesmo caminho. Este comando prepara a pasta com os números já consultados e diz o que ficou de fora:

```bash
python3 powerbi_migracao/migrar.py apresentar <apelido> --subir "Receita" --descer "Cancelamento"
```

| Modelo | Para quê |
|---|---|
| `executiva` | diretoria: o que mudou, o destaque, o risco e o que decidir |
| `mista` | negócio e técnica juntos: resultado, gráficos e como cada número é calculado |
| `tecnica` | time de dados: definição, método, fonte, consulta e limites |
| `conquista` | defender um indicador que melhorou ou bateu a meta |
| `alerta` | mostrar um indicador que piorou, e aonde o ritmo leva |
| `acompanhamento` | reunião periódica: o que mudou em cada indicador |

- **Qual indicador:** o `sugerir` lista todos, marca os fora do padrão e indica um para defender e um para alertar. Para escolher
  outro: `gerar <pasta> alerta --indicador <id>`. Com erro no painel, como linha repetida, ele não sugere nada e diz o motivo (A06).
- **Dado incompleto:** se falta o valor de um item (nulo ou linha que não veio), o total daquele período não é calculado, e os slides dizem o que
  falta. Se a falta está no último período ou no anterior, `conquista` e `alerta` são recusados (A07). Se é zero de verdade, a consulta precisa trazer 0.
- **Fora do padrão:** a última variação a 3 ou mais desvios robustos da mediana das anteriores. Com menos de 5 variações
  anteriores, sai "pouco histórico", e não "normal".
- **Meta:** `--meta <valor> --fonte-meta "<de onde veio>"`. Sem a fonte, ela é recusada.
- **O dado manda:** a conquista de um indicador que piorou é recusada, e o alerta de um que melhorou também. As duas têm o slide "O outro
  lado". O dado mostra a mudança, não a causa: o argumento da pessoa entra com `--mensagem` e sai marcado como fala dela.
- **Formato:** HTML autocontido. As setas passam os slides, e imprimir gera o PDF. Não gera `.pptx`.

## O app React (AppKit, R1)

`painel_html.py appkit <pasta>` gera `<pasta>/appkit/`, o mesmo painel como app React do
[AppKit](https://github.com/databricks/appkit), o SDK de Node.js + React da Databricks:

- cada dataset vira `config/queries/<dataset>.obo.sql`, com o mesmo SQL e o mesmo checador; o `.obo` faz a consulta
  rodar **como a pessoa que abriu o app**, então o Unity Catalog aplica as permissões dela e a auditoria registra quem
  consultou;
- a página `client/src/pages/painel/PainelPage.tsx` tem abas, KPIs com a ficha, gráficos do AppKit (`LineChart` e
  `BarChart`), "ver tabela" e o rodapé com o SQL de cada número; o formato pt-BR e o pivô das séries ficam em
  `formato.ts`, e as páginas, os widgets e as cores, em `spec.ts`;
- nenhum número do dado vai para o código (teste no `testar`);
- o modelo da página fica em [appkit_modelo/](appkit_modelo/); os arquivos de `appkit/` são gerados;
- o `LEIA.md` gerado diz como pôr a camada sobre um projeto criado por `databricks apps init --features=analytics
  --auth-mode obo` e compilar. O deploy cria um app no workspace e ocupa uma vaga no Free Edition: só com o sim do dono
  (R2).

Conferido com o AppKit 0.84 em 15/12: a camada sobre o projeto do `apps init` passa no `tsc` (0 erros nos arquivos do
painel) e no `vite build`. Em 16/12, o mesmo com o que o estúdio baixa, em 21 variações de layout, gráfico e marca.

Em 19/12, o painel de qualidade saiu nos dois formatos, com os mesmos números. Lado a lado, o React mostrava como zero o dia sem
medição: o AppKit 0.84 troca o valor ausente por zero, muda o nome das séries e não empilha a barra em pé. `formato.ts` passou a
entregar as séries prontas (L159). O `painel-carteira` foi implantado de novo com o conserto no mesmo dia.

Implantado em 15/12 como `painel-carteira` (R2, a última vaga de app), com o pedido real. Os 4 KPIs saem iguais aos do
HTML. Em `system.query.history`, as consultas do painel rodam com o usuário da pessoa, e a mesma leitura feita pela
conta do app falha por falta de acesso ao catálogo. O `LEIA.md` gerado traz o que a implantação pede (L150).

## O estúdio: a tela para pedir e escolher (roda nesta máquina)

```bash
python3 paineis_html/estudio.py servir            # abre em dados fictícios; a origem se troca na tela
python3 paineis_html/estudio.py servir --genie    # já abre em Databricks, pela Genie (gasta cota)
```

**Para usar a tela, leia o [manual](MANUAL.md)**, que tem o desenho do fluxo. Aqui fica a parte técnica.

Abra o endereço que o comando mostra: `http://127.0.0.1:8787`, ou o próximo livre se ele já estiver em uso. Porta
escolhida (`servir 8800`) e ocupada não é trocada: o comando para e sugere uma. A pessoa escreve o que quer ver, escolhe um dos quatro
modelos (executivo, por assunto, mosaico, relatório), troca a forma, o tamanho e a ordem de cada gráfico e baixa o HTML,
a camada do app React ou o `painel.yml`.

**Em "Dados fictícios"**, os dados são os fictícios do exemplo, e o texto é entendido por palavras de
[estudio/biblioteca.yml](estudio/biblioteca.yml), em cinco assuntos.

**Em "Databricks, pela Genie"**, o pedido vira até quatro perguntas (uma por assunto), e cada uma segue este caminho:

1. a Genie (espaço do analista) escreve o SQL; o texto e os números que ela escreve não entram no painel;
2. o SQL só roda se for de leitura, sem dado pessoal e só com as fontes do espaço;
3. o warehouse roda o SQL com o acesso de quem entrou, e o formato do resultado define os gráficos possíveis;
4. o resultado fica na memória: trocar de modelo ou de gráfico não consulta de novo.

**Em "Databricks, por tabela"**, a Genie não participa. A lista e as colunas vêm da API do Unity Catalog, sem warehouse. A pessoa
escolhe a medida, a conta, até duas separações e a data; `estudio_fontes.montar` confere cada nome contra as colunas da
fonte e escreve o SQL. Metric view usa `MEASURE`. O que a API não descreve pode ser lido por `DESCRIBE`, com a cota.

**Em "Arquivo CSV"**, a mesma escolha vira SQL do sqlite, na memória desta máquina: sem login, sem CLI e sem rede.

**Queda e demora.** Toda chamada ao Databricks feita pela tela passa por `governanca/conexao.py`: prazo em cada chamada, até
três novas tentativas quando a rede cai, e nenhuma quando o login venceu ou a cota acabou. A pergunta à Genie não se repete, para
não gastar a cota duas vezes. Desistir ou cancelar também cancela a consulta no warehouse,
mesmo no instante do envio: o cancelar espera até 5 segundos pelo número da consulta, que é o que permite pará-la. A tela acompanha por
`/api/andamento` e cancela por `/api/cancelar`; falha de conexão chega como 503, com o tipo (`conexao`, `login`, `cota`, `demora`
ou `cancelado`).

O painel recusa saldo somado entre dias e avisa quando o período foi contado pelo relógio (os dados do projeto vão além
da data de hoje), quando há registro vazio fora da conta, quando a conta não usa as medidas oficiais e quando a
medida usa o último dia de cada corte (L153). Pergunta sem resposta volta com as sugestões da Genie.

O app React baixado roda o mesmo SQL, mas mostra os códigos como estão no dado (`CARTAO_CREDITO`): os rótulos legíveis e
a ordem das faixas são feitos no estúdio. O HTML e o `dados.json` baixados têm dado real: não envie ao Git.

| Arquivo | O que é |
|---|---|
| `estudio.py` | o servidor local, o entendimento do texto (`interpretar`), as formas que cabem em cada dado (`formas`) e os layouts (`LAYOUTS`) |
| `estudio_genie.py` | o modo Genie: separar as perguntas, checar o SQL (`checar_sql`), buscar e escolher os gráficos (`visoes`) |
| `estudio_fontes.py` | tabela, visão, metric view e CSV: listar e abrir (`listar`, `descrever`, `Arquivo`) e montar o SQL da escolha (`montar`) |
| `estudio_powerbi.py` | os 6 passos de um relatório do Power BI: ler, decidir as melhorias, buscar, conferir, aprovar (`aceitar`) e baixar |
| `estudio_guia.py` | mudar um indicador do Power BI (pedir, comparar, aprovar, desfazer) e montar a apresentação do painel aberto |
| `estudio_login.py` | entrar e sair pelo navegador, escolher o warehouse e dizer com que conta a pessoa está (`Login`) |
| `estudio_marca.py` | a marca da empresa na sessão: confere logo, cores e fontes (`ler`) e aplica só durante o desenho (`vestir`) |
| `estudio_teams.py` | o bot do Teams que devolve o cartão e o link do painel (`simular`, `bot`, `pacote`, `testar_sdk`); passo a passo em [teams/README.md](teams/README.md) |
| `estudio_entrega.py` | como entregar: lê o acesso pela API (`detectar`) e recomenda (`recomendar`); as regras ficam em `ORDEM`, `ORDEM_PERGUNTAR`, `OPCOES` e `PRECISA`, e os projetos de partida em `MODELOS` |
| `estudio/biblioteca.yml` | os assuntos, as palavras e o que cada gráfico mostra |
| `estudio/tela.html` | a tela; as cores e as fontes vêm de `docs/marca/marca.json` |

- O desenho, o checador e a camada React são os do `painel_html.py`.
- O navegador manda só o texto, a fonte e as colunas escolhidas, o layout, os ajustes, a marca e o arquivo CSV, nunca SQL. O servidor só atende esta máquina.
- O login (`estudio_login.py`) é o `databricks auth login`, num perfil só do estúdio (`estudio-paineis`) na configuração do
  CLI. Só aceita endereço do Databricks; nem senha nem token passam pelo estúdio. Os warehouses vêm da conta, mas o espaço
  da Genie é o deste projeto: noutro workspace, a tela avisa que a conta não o vê.
- A marca e o acesso lido ficam na memória: não vão para o disco. SVG com script ou endereço externo é recusado.
- "Verificar o meu acesso" faz cinco leituras na API pelo CLI, sem warehouse. Em workspace com outro limite de apps,
  abra com `--limite-apps N`.
- Teste sem rede: `python3 paineis_html/estudio.py testar`.

## O HTML

- Um arquivo só, sem rede nem fonte externa; abre direto no navegador e pode ir por e-mail.
- Abas por página, cartões de KPI com a variação e a ficha, linha, barra (agrupada ou empilhada), barra horizontal e
  tabela.
- Dica ao passar o mouse, botão "ver tabela" em cada gráfico, legenda quando há 2 séries ou mais, modo claro e escuro.
- Cores de [docs/marca/marca.json](../docs/marca/marca.json) (a paleta do projeto, que ainda não é a marca da empresa),
  na ordem fixa: a cor segue a entidade.
- No rodapé, de onde vem cada número: a fonte, o SQL, a hora da consulta, as linhas e o hash.
- Link direto: `painel.html#p1` abre a segunda aba e `#escuro` escolhe o tema (pode juntar: `#p1&escuro`).

## Comandos

```bash
python3 paineis_html/painel_html.py testar
```

```bash
python3 paineis_html/painel_html.py exemplo
```

```bash
python3 paineis_html/painel_html.py checar paineis_html/exemplos/carteira
```

```bash
python3 paineis_html/painel_html.py variantes paineis_html/exemplos/carteira
```

```bash
python3 paineis_html/painel_html.py appkit paineis_html/exemplos/carteira
```

```bash
python3 paineis_html/painel_html.py conferir paineis_html/exemplos/carteira
```

Com dado real (gasta cota do warehouse; peça o sim do dono):

```bash
python3 paineis_html/painel_html.py consultar specs/.local/paineis/<nome>
```

## Regras

| Código | Nível | Regra |
|---|---|---|
| H01 | erro | widget aponta para dataset que não existe |
| H02 | erro | dataset sem linhas |
| H03 | erro | widget usa coluna que o dataset não devolve |
| H04 | erro | KPI sem ficha e sem motivo em `fora_das_fichas` |
| H05 | erro | agregação proibida pela aditividade (saldo é semiaditivo; razão e contagem distinta não somam), também na barra empilhada |
| H06 | erro | identificador pessoal no dataset ou no SQL |
| H07 | erro | número escrito em texto livre da especificação |
| H08 | aviso | mais de 8 categorias na cor |
| H09 | erro | percentual fora de 0 a 1 |
| H10 | erro | tipo de widget, formato ou agregação desconhecido |
| H11 | erro | dataset sem fonte ou sem SQL |
| H12 | erro | dado embutido no HTML diferente do `dados.json` |
| H13 | erro | SQL que não é só leitura (só `SELECT` ou `WITH`, um comando) |
| H14 | erro | dataset com mais de 2000 linhas (não é agregado de painel) |
| H15 | erro | forma sem um campo que ela pede (`calor` e `multiplos`: `serie`; `meta`: `meta`), ou com mais de um valor |

**Cartão com dado faltando:** com valor nulo, o cartão mostra "Incompleto" e diz o que falta; numa soma por período e categoria, a linha que
não veio aparece no aviso, e o número fica, porque pode ser zero de verdade. Se for, a consulta precisa trazer 0. Vale também no
app React e no cartão do Teams, e o `conferir` reprova o HTML sem o aviso.

## Exemplo

[exemplos/carteira/](exemplos/carteira/) tem um pedido de carteira em aberto e recuperação. **Os números são
fictícios** (o HTML mostra o selo "DADOS FICTÍCIOS"). O SQL do `painel.yml` é o mesmo do pedido real da H2, que
rodou no warehouse em 15/12 (8, 33, 25, 9 e 10 linhas nos cinco datasets).

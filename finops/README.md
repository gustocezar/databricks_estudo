# FinOps · custo e uso do workspace no padrão FOCUS

Visões de custo e de uso do workspace no schema **`pos_venda.finops`**, todas geradas por
[`gerar_finops.py`](gerar_finops.py). A base segue a especificação
[FinOps FOCUS 1.5](https://focus.finops.org/what-is-focus/) ([especificação](https://github.com/FinOps-Open-Cost-and-Usage-Spec/FOCUS_Spec)), desde 09/12/2026; antes, a 1.4. O que a 1.5 mudou está em
[FOCUS_1_5.md](FOCUS_1_5.md). As outras visões respondem a perguntas diferentes:

- quanto custa cada funcionalidade do Databricks;
- de quem é cada custo;
- quem usa painéis, Genie e consultas;
- o que o time de plataforma e o time de squad precisam ver;
- quais boas práticas de custo estão atendidas.

```
system.billing.usage × list_prices ─► focus_custo_uso (FOCUS 1.5 + colunas x_: projeto, time, BRL)
         │
         ├─► custo_por_funcionalidade · custo_sql_por_consulta ─► custo_por_projeto_diario
         │        (lê a tabela rateio_sql_consulta, refeita nos últimos 3 dias pelo job diário; N106)
         ├─► plataforma_*  (custo diário e anomalias, cobertura de atribuição, top recursos, warehouses)
         ├─► squad_*       (custo mensal, custo unitário, uso)
         ├─► uso_*         (painéis, Genie UI × API, consultas, jobs) ◄── audit, query.history, lakeflow
         └─► boas_praticas_custo · mv_finops_custo e mv_finops_uso (metric views)
```

**Não altera o `finops.observability`.** O framework FinOps que já existe no workspace (28 visões `v_focus_*`) fica
como está, por decisão do dono. Deste schema só lemos o câmbio e o desconto de `v_focus_price_config`. Em 23/11, 19
das 28 visões falhavam: a base `v_focus_cost_usage` guardou o struct `usage_metadata` inteiro, e o struct ganhou campos
(50 na época, 58 hoje). A base nova escolhe os campos um a um, então não quebra quando a tabela de sistema muda (L76).

## As visões

| Visão | Para quem | Responde |
|---|---|---|
| `focus_custo_uso` | todos | dataset FOCUS 1.5 Cost and Usage: as 69 colunas mais as colunas `x_` (projeto, time, funcionalidade, BRL, canal da Genie) |
| `custo_por_funcionalidade` | todos | custo por mês e funcionalidade do Databricks (SQL warehouse, Jobs, Genie, Lakebase, Apps...), com a categoria FOCUS e a participação no mês |
| `custo_sql_por_consulta` | plataforma e squad | custo do warehouse rateado por consulta, pelo tempo de trabalho; horas sem consulta ficam como "Warehouse ocioso". Desde 12/12 lê a tabela `rateio_sql_consulta` (N106). Desde 18/12, separa o custo trabalhando (`custo_ativo_usd`) do tempo parado (`custo_parado_usd`) |
| `custo_sql_por_consulta_calc` | conferência | o mesmo rateio calculado na hora, sobre o `query.history` inteiro (minutos por leitura, L148): grava e confere a tabela |
| `custo_por_projeto_diario` | plataforma e squad | custo por dia, projeto, time e funcionalidade; o SQL entra rateado por consulta e o total bate com a base |
| `uso_paineis_diario` | squad | aberturas da versão publicada e do rascunho, consultas e usuários de cada painel |
| `uso_genie_diario` | squad | perguntas, leituras, aberturas e usuários por espaço, separando **UI (pessoas)** de **API (automação e avaliações)**, com os DBUs |
| `uso_consultas_diario` | plataforma e squad | consultas por origem (painel, Genie, alerta SQL, job, CLI, Power BI): execuções, falhas, duração, fila e custo |
| `uso_jobs_diario` | squad | execuções, falhas, duração, custo por execução e custo das execuções com falha |
| `plataforma_custo_diario` | plataforma | custo diário por funcionalidade com a média dos 7 dias anteriores e a marcação de anomalia |
| `plataforma_atribuicao_mensal` | plataforma | quanto do custo tem dono (tag ou regra), é compartilhado ou não tem regra |
| `plataforma_top_recursos` | plataforma | recursos que mais custaram nos últimos 30 dias |
| `plataforma_warehouses` | plataforma | configuração de cada warehouse com custo, ociosidade e fila dos últimos 30 dias |
| `squad_custo_mensal` | squad | custo mensal do projeto por funcionalidade e variação sobre o mês anterior |
| `squad_custo_unitario` | squad | custo por execução de job, consulta, visualização de painel, pergunta à Genie e dia de app |
| `squad_uso_diario` | squad | uso diário dos ativos do projeto (painéis, Genie por canal, consultas, jobs) |
| `boas_praticas_custo` | plataforma e squad | práticas de custo com métrica, meta e situação (detalhe abaixo) |
| `mv_finops_custo` | todos | metric view para Genie e painéis: custo de lista, efetivo e faturado por funcionalidade, projeto e time |
| `mv_finops_uso` | squad e plataforma | metric view do uso da Genie e dos painéis (desde 01/12, N12). Separa a pergunta de pessoa (canal UI) da automação e das avaliações (API), e a abertura do painel publicado da do rascunho. Não tem medida de usuários, porque usuários distintos não se somam entre dias |
| `config_custo`, `config_atribuicao`, `config_ativos` | quem mantém | parâmetros (câmbio, desconto, plano), regras de atribuição e nomes de painéis, espaços Genie e projetos Lakebase |
| `exec_custo_mensal` | diretor de dados | custo mensal por projeto e time, mais a linha Total, com a variação sobre o mês anterior e, no mês corrente, a previsão de fim de mês (realizado até ontem + forecast) com a faixa |
| `exec_area_usuaria` | diretor da área usuária | custo e uso de cada projeto por mês (por funcionalidade, Genie de pessoas e de automação, painel publicado e rascunho, consultas, jobs, apps) e o custo unitário por pergunta, abertura de painel, consulta e execução |
| `forecast_custo` | diretor de dados e plataforma | custo previsto dos próximos 30 dias, total e por funcionalidade, com intervalo (`ai_forecast` sobre 90 dias; plano B em SQL no mesmo gerador) |
| `anomalia_impacto` | plataforma e diretor de dados | em cada dia anômalo dos últimos 90 dias, o que puxou o aumento: o delta de cada funcionalidade, recurso, projeto e consumidor (pseudônimo) sobre a própria média de 7 dias; em cada dimensão, os deltas somam o delta do dia |
| `consumo_por_pessoa` | cientistas, analistas e plataforma | por dia e consumidor: consultas, falhas, duração, custo SQL rateado, Genie pela UI e pela API, aberturas de painel e custo direto. `consumidor` é e-mail, com a tag `dado_pessoal`; o painel usa só `consumidor_pseudonimo` (D1) |
| `consultas_regressao` | plataforma e squads | a mesma consulta (assinatura sha2 do texto sem comentários, literais e números, R11) com o p50 dos últimos 7 dias × a sua linha de base de 8 a 35 dias atrás; o texto não sai, só um `statement_id` de exemplo |
| `erros_tendencia` | plataforma e squads | falhas por semana, origem e classe de erro em qualquer computação, comparadas com a semana anterior; a mensagem não sai |
| `alerta_custo`, `alerta_regressao` | quem recebe os alertas | o que cada alerta SQL avisa; vazio é o dia bom |

Todas as colunas têm descrição no Unity Catalog. `custo_sql_por_consulta` ganhou em 12/12 a coluna `executado_por` (quem rodou a consulta), com a tag
`dado_pessoal = contato`, como o `PrincipalId` da base (C34).

## Visão executiva e operacional: painel "pos_venda · FinOps" (desde 12/12/2026)

Desenho, decisões do dono (D1 a D4) e custo de cota em [PLANO_EXECUTIVO.md](PLANO_EXECUTIVO.md). O painel é gerado por
[`gerar_painel.py`](gerar_painel.py) (`src/pos_venda_finops.lvdash.json` e `resources/finops.yml`, bundle
[`databricks.yml`](databricks.yml)), com as cores de `docs/marca/marca.json` (paleta do projeto; ainda não há marca da
empresa) e a credencial embutida (C32).

| Página | Para quem | O que mostra |
|---|---|---|
| Executivo | diretor de dados | custo do mês, previsão de fim de mês com mínimo e máximo, mês anterior, parte sem dono; custo mensal por projeto; 45 dias realizados e 30 previstos; tabela de projetos |
| Área usuária | diretor da área | cartões do pos_venda (custo, variação, custo por pergunta, abertura, consulta e execução); Genie pessoas × automação; painel publicado × rascunho; tabela por projeto com filtro |
| Consumo | cientistas e analistas | consumidores por pseudônimo: consultas, falhas, custo SQL e direto, Genie e painéis; custo por dia e tipo |
| Anomalias e Forecast | plataforma e diretor | custo diário com a média de 7 dias; o que puxou cada dia anômalo; forecast por série |
| Consultas | plataforma e squads | regressões (p50 antes e agora, GB lidos, fila, causa provável, `statement_id` de exemplo); latência, falhas e custo por origem, com o trabalhando e o parado |
| Erros | plataforma e squads | falhas por semana e origem; classes de erro da semana passada × anterior; a taxa de falha dos alertas SQL |

**Alertas SQL** (no mesmo bundle, nascem pausados, D4; ligar é decisão do dono com `--var="alerta_status=UNPAUSED"`):
`pos_venda · FinOps: custo anômalo ontem` (07:10, lê `alerta_custo`) e `pos_venda · FinOps: consulta mais lenta que a
própria linha de base` (07:15, lê `alerta_regressao`: consultas do pos_venda com o p50 dobrado ou mais).

**Limiares** (topo de `gerar_finops.py`, aprovados em 12/12; rever em 2 semanas, D2): dia anômalo acima de 1,5 vez a
média dos 7 dias anteriores e de US$ 1; regressão com o p50 recente acima de 1,5 vez o da base e mais de 1 s mais lento,
com 5 execuções na base e 3 no recente; forecast de 30 dias sobre 90 de histórico, séries de funcionalidade com custo
em 20 dias ou mais.

## Como a base FOCUS foi montada

A consulta de referência é [`focus/focus_query_1_4.sql`](https://github.com/databricks-solutions/cloud-infra-costs)
do repositório databricks-solutions/cloud-infra-costs (commit `70905cf`), que mapeia as tabelas de sistema para
FOCUS 1.4. A base deste projeto segue essa consulta, com cinco diferenças:

| Coluna | Aqui | Por quê |
|---|---|---|
| `BilledCost` | 0 | A FOCUS exige o valor faturado, não estimado, e o Free Edition não emite fatura. Em workspace pago, `config_custo.faturado = true` usa o custo efetivo até a fatura sair |
| `EffectiveCost` | `effective_cost` de `system.billing.cost` (Beta) | Traz as promoções da conta, como os 50% do Lakebase. Registro que ainda não chegou lá usa o `ContractedCost` (18/12) |
| `ContractedCost` | `ListCost × (1 − desconto global)` | O desconto vem de `finops.observability.v_focus_price_config`. Não há `account_prices`, um recurso em preview, nem descontos por compromisso |
| `ResourceId` da Genie | o espaço (`usage_metadata.genie.agent_id`) | A consulta de referência deixava `GENIE` |
| Colunas novas da FOCUS 1.5 `AllocatedServiceName` e `CredentialId` | NULL | Condicionais: não há alocação dividida, e as tabelas de sistema não trazem a credencial ([FOCUS_1_5.md](FOCUS_1_5.md)) |
| `PrincipalId` e `RequesterDetails` (FOCUS 1.5, atribuição por solicitante) | `identity_metadata.run_as` e o array JSON com a entrada `Principal` (`Type` User com `Email`, ou `Type` Service Principal) | Decisão do dono em 09/12 (C34): o custo vai para quem rodou. É e-mail, dado pessoal: as duas colunas e o `x_ExecutadoPor` têm a tag `dado_pessoal = contato` |
| Colunas `x_` | projeto, time, tipo de time, origem da atribuição, funcionalidade, serverless, canal da Genie, custos em BRL | A FOCUS exige o prefixo `x_` em colunas próprias |

**A medida de custo das visões é o `ListCost`**, o custo a preço de lista em USD: no Free Edition é o que o consumo
custaria num workspace pago. O SKU `GENIE_FREE_USAGE` não tem preço; ele aparece com `x_SemPreco = true` e custo 0, mas
os DBUs ficam registrados.

## Atribuição: de quem é cada custo

Cada linha de consumo ganha um projeto e um time, nesta ordem:

1. **Tag `project` no recurso.** Hoje só os jobs do framework de Observabilidade têm essa tag, com `team=engenharia-dados`.
2. **Regras pelo nome do recurso** (`REGRAS` em `gerar_finops.py`). Exemplos: jobs `pos_venda%`, os apps `dqx-studio` e
   `genie-ontology-readiness`, os espaços Genie "Pós-venda…", os painéis "pos_venda…" e o projeto Lakebase `dqx-studio-db`.
3. **Compartilhado:** SQL warehouse, armazenamento, rede, otimização preditiva e endpoints de modelos. O warehouse é
   depois **rateado por consulta**: cada consulta ganha o dono pela origem (espaço Genie, painel, alerta SQL, job) ou pelo catálogo
   que cita (`pos_venda.` ou `finops.`).
4. **Não atribuído:** o resto, inclusive os projetos Lakebase que já foram removidos.

| Tipo de time | Quem |
|---|---|
| `squad` | pós-venda, dr-silva, dbx-community-rj, central-dado-hub, dbx-agentic-psp |
| `plataforma` | engenharia-dados (framework de Observabilidade e FinOps) |
| `compartilhado` | recursos usados por todos, ainda não rateados (exceto o warehouse, rateado por consulta) |

Para mudar uma atribuição, edite `REGRAS` e rode `aplicar`. Para que os nomes de painéis, espaços Genie e projetos
Lakebase acompanhem o workspace, rode `ativos` antes.

## Boas práticas medidas

| Código | Prática | Fonte |
|---|---|---|
| CO-01-06 | Usar serviços serverless | Well-Architected da Databricks ([databricks-waf](https://github.com/databricks-solutions/databricks-waf)) |
| CO-01-02 | Usar job compute, não all-purpose | idem |
| CO-02-02 | Auto stop de até 10 minutos | idem |
| CO-03-01 | Tags para atribuir custo | idem |
| CO-03-01b | Todo custo com dono | FOCUS (alocação) e este projeto |
| CO-03-02 | Budget policies no consumo serverless | idem WAF |
| CO-03-03 | Monitorar custo contra o esperado (anomalias) | idem |
| CO-03-05 | Crescimento do armazenamento | idem |
| CO-03-06 | VACUUM e retenção (otimização preditiva) | idem |
| SS-005 | Fila do warehouse | [powerbi-analyzer](https://github.com/databricks-solutions/powerbi-analyzer) |
| WH-OCIOSO | Custo de warehouse sem consulta | [dbx-adoption-monitor](https://github.com/databricks-solutions/dbx-adoption-monitor) (custo por consulta) |
| JOB-FALHA | Custo de execuções com falha | este projeto |
| GENIE-CANAL | Separar uso humano da Genie de automação | dbx-adoption-monitor |
| PAINEL-PUBLICADO | Consumo pelo painel publicado, não pelo rascunho | dbx-adoption-monitor |
| FOCUS-PRECO | Todo consumo pago com preço de lista | FOCUS 1.5 |

## Rodar

```bash
cd pos_venda
python3 finops/gerar_finops.py ativos     # nomes de painéis, espaços Genie, projetos Lakebase e alertas SQL (ativos.json)
python3 finops/gerar_finops.py aplicar    # schema e visões; só recria a visão cuja definição mudou, com tags e Wiki
python3 finops/gerar_finops.py aplicar squad_custo_mensal   # só as visões nomeadas, sem recriar a metric view (L31)
python3 finops/gerar_finops.py conferir   # cada visão responde + os totais batem com o faturamento (conferencia.json)
python3 finops/gerar_painel.py            # painel e alertas (src/ e resources/); depois governanca/paineis.py checar --painel finops
cd finops && databricks bundle deploy -t dev --profile dbx-workshop   # painel publicado e alertas pausados (com o sim do dono)
```

`gerar` só escreve [`finops.sql`](finops.sql), para leitura.

## Conferência

`conferir` grava o resultado em [`conferencia.json`](conferencia.json). Resultado em 12/12/2026: as 28 visões e as 2
metric views responderam na rodada das 14:58 UTC. Os totais e as checagens novas passaram na rodada das 17:45 UTC
(`conferir --sem-contagem`, depois que a consulta das checagens executivas passou dos 10 min de espera, L148).

| Checagem | Resultado |
|---|---|
| Cada visão responde | 28/28 visões e as 2 metric views (as novas: `exec_custo_mensal` 39 linhas, `exec_area_usuaria` 32, `consumo_por_pessoa` 222, `anomalia_impacto` 789, `alerta_custo` 0, `consultas_regressao` 509, `alerta_regressao` 2, `erros_tendencia` 80) |
| Linhas da base FOCUS = linhas de `system.billing.usage` (até D-2) | 35.395 = 35.395 |
| Custo da base = uso × preço de lista, calculado à parte (até D-2) | US$ 1.605,85 = US$ 1.605,85 |
| Custo por funcionalidade e por projeto = base | US$ 1.656,98 nas duas (diferença abaixo de 1 milionésimo) |
| SQL rateado por consulta = SQL da base | US$ 1.235,76 = US$ 1.235,76 |
| `ServiceCategory` só com valores da FOCUS 1.5 (os mesmos 19 da 1.4) | 0 linhas fora |
| Colunas obrigatórias da FOCUS sem nulo | 0 linhas com nulo |
| `PrincipalId` = quem rodou e `RequesterDetails` presente quando há principal (C34) | 3.734 linhas com principal, 0 fora da regra |
| `mv_finops_uso` = visões de uso | 631 perguntas, 6.381 aberturas e US$ 0,0579 de Genie, iguais |
| `exec_custo_mensal` sem a linha Total = base; Total = soma dos projetos | US$ 1.656,98; diferença 0 |
| `consumo_por_pessoa` (custo SQL) = rateio das consultas | US$ 1.233,08 = US$ 1.233,08 |
| `anomalia_impacto`: em cada dimensão, os deltas somam o delta do dia | 17 dias; diferença máxima de US$ 0,000035 |
| `forecast_custo`: 30 dias por série, mínimo ≤ previsto ≤ máximo | 9 séries, 0 fora |
| `forecast_custo`: backtest de 14 dias (informativo) | previsto US$ 162,66 × real US$ 297,20; erro médio de US$ 11,49 por dia; 14 de 14 dias na faixa |
| `consultas_regressao` sem coluna de texto (R11) | 509 assinaturas, 2 regressões |
| `erros_tendencia` (semana passada) = `query.history` | 3.203 = 3.203 |

## O que a visão executiva mostra (12/12/2026, a preço de lista)

Números lidos das visões novas em 12/12; o forecast e o mês corrente mudam todo dia.

| Pergunta | Resposta | Visão |
|---|---|---|
| Quanto custou e quanto vai custar o mês? | dezembro até ontem (11/12): US$ 216,18; previsão de fim de mês **US$ 848,71**, de US$ 304,63 a US$ 1.434,15; novembro fechou em US$ 339,79 | `exec_custo_mensal`, `forecast_custo` |
| A previsão é confiável? | backtest de 14 dias: previu US$ 162,66 para um custo real de US$ 297,20, com erro médio de US$ 11,49 por dia. Os 14 dias caíram dentro da faixa, que é larga: leia a faixa, não o ponto | `conferencia.json` |
| Quanto custa o pós-venda e o que ele usa? | dezembro até 12/12: US$ 110,18; 4.112 consultas (US$ 0,0135 por consulta); 159 execuções de job; 205 perguntas à Genie, todas pela API (0 de pessoas); 123 aberturas do painel publicado | `exec_area_usuaria` |
| Quem consome (30 dias)? | 1 pessoa: 19.065 consultas, 762 falhas, US$ 348,24 de SQL rateado e US$ 43,86 direto. 6 service principals: 9.402 consultas e US$ 32,61 de SQL. No painel, só pelo pseudônimo | `consumo_por_pessoa` |
| Que dias fugiram do normal e por quê? | 17 dias anômalos em 90; em cada dia e dimensão, os deltas somam o aumento do dia (diferença máxima de US$ 0,000035) | `anomalia_impacto` |
| Alguma consulta ficou mais lenta que ela mesma? | 509 consultas com linha de base; 2 regressões, as 2 do pos_venda (e as 2 com o p50 dobrado, o que o alerta avisaria) | `consultas_regressao`, `alerta_regressao` |
| Os erros estão subindo? | semana de 30/11: 3.203 falhas (semana de 23/11: 3.813). Os mais comuns em 30 dias: `DELTA_METADATA_MISMATCH` e `DELTA_CONCURRENT_APPEND`, fora do warehouse | `erros_tendencia` |

**Achado para o dono:** as avaliações de alerta SQL falham em 65% das vezes (325 de 500 em 30 dias). Quase todas são
dos alertas do bundle `observabilidade-framework`, que este projeto só lê.

**Custo de ler:** até 12/12, as visões sobre o rateio do SQL (`exec_*`, `anomalia_impacto`) levavam de 2 a 3 min no
warehouse a cada leitura (L148). Desde o N106, o rateio fica gravado na tabela `rateio_sql_consulta`: ler o rateio
inteiro caiu para 2 s e o `custo_por_projeto_diario` para 22 s.

## Rateio gravado (N106)

- **Tabela:** `pos_venda.finops.rateio_sql_consulta`, com as colunas da `custo_sql_por_consulta` e `_atualizado_em`,
  clusterizada por `hora`. A primeira carga é o cálculo completo (1 min 38 s em 12/12).
- **Atualização:** `python3 finops/gerar_finops.py materializar [dias]` ou o job `pos_venda_finops_rateio_sql`
  (`resources/rateio.yml`, todo dia às 07:00; ligado em 18/12 no target `dev`, e para pausar, `--var="rateio_status=PAUSED"`). Os dois refazem os
  últimos 3 dias com `INSERT ... REPLACE WHERE`, numa operação só, porque o billing chega com atraso. O rateio é por
  hora e warehouse, então cada hora refeita sai igual ao cálculo completo (40 s em 12/12).
- **Conferência:** `conferir` compara a tabela com a `custo_sql_por_consulta_calc` até D-2 (custo e linhas).
- **Trabalhando e parado (18/12):** `custo_ativo_usd` vem de `system.billing.attributed_cost` (Beta) e `custo_parado_usd` é o resto
  do custo da consulta. Ficam vazios antes de 18/11, às 23h, e nas horas que o Databricks ainda não publicou.
- **Se a agenda for pausada,** a tabela só anda quando alguém roda o `materializar`: o painel mostra o SQL até a última
  atualização.
- **Comparação com o Databricks (18/12):** o total bate com `system.billing.cost`; o rateio difere do `attributed_cost`
  porque inclui o tempo parado. Os dois ajustes que saíram dela, o custo efetivo
  e o tempo parado, estão feitos. Números em [COMPARACAO_DATABRICKS.md](COMPARACAO_DATABRICKS.md).

## O que os números mostram (22/06 a 23/11/2026, a preço de lista)

| Quem | Custo de lista | Parte |
|---|---|---|
| Plataforma: framework de Observabilidade (jobs de monitoramento sobre tabelas de sistema) | US$ 938,80 | 77,1% |
| Não atribuído (US$ 92,07 de três projetos Lakebase já removidos) | US$ 125,74 | 10,3% |
| Squad pós-venda | US$ 64,85 | 5,3% |
| Outros squads (dr-silva, dbx-community-rj, dbx-agentic-psp, central-dado-hub) | US$ 73,34 | 6,0% |
| Compartilhado (armazenamento, rede, otimização preditiva, modelos) | US$ 14,38 | 1,2% |

- **Por funcionalidade**, o SQL warehouse leva 77%. Depois vêm:
  - Lakebase: US$ 93,62;
  - Jobs: US$ 87,70;
  - Apps: US$ 75,33.
  
  A Genie consumiu 309 DBUs, quase todos no SKU gratuito `GENIE_FREE_USAGE`.
- **Boas práticas (últimos 30 dias): 11 atendem e 4 pedem atenção.**
  - Tags cobrem 22,4% do custo (meta: 80%).
  - Nenhum consumo serverless tem budget policy.
  - O armazenamento cresceu 506% sobre os 30 dias anteriores.
  - 64,5% das aberturas de painel foram no rascunho, e não na versão publicada.
- **Genie:** as 249 perguntas de novembro aos espaços do pós-venda vieram todas pela API, isto é, das avaliações
  automáticas. O uso por pessoas (UI) foi zero.
- **Custo unitário do pós-venda em novembro:**
  - US$ 0,0063 por consulta SQL (5.758 consultas);
  - US$ 0,09 por execução de job (150 execuções);
  - US$ 2,98 por dia de app ativo.

**Achado da atribuição:** na primeira versão, 80% do custo ficou sem dono. A causa eram 2.122 consultas de cinco jobs que
já não existem em `system.lakeflow.jobs` e que não têm nome no billing. Todas liam só tabelas de sistema (consultas
lentas, falhas, custo sem tag). A regra passou a decidir pelo texto da consulta quando a origem não tem nome, e o não
atribuído caiu para 10,3% (L77).

**Correção (23/11/2026):** os cinco "jobs" eram os jobs ocultos dos 5 alertas SQL do bundle de observabilidade (L79).
Agora `ativos.json` traz os nomes dos alertas, a consulta com `query_source.alert_id` tem a origem **Alerta SQL** e a
regra 25 atribui os alertas `[Observabilidade]` ao projeto `observabilidade-framework` pelo nome, sem depender do texto
da consulta.

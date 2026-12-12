# Plano · visão executiva e operacional de custo e consumo (pos_venda.finops)

> **Situação (12/12/2026, fim do dia): aprovado e implementado; falta o deploy.** O dono aprovou D1 a D4 como
> recomendado ("Sim, os três"). As 7 visões, as 2 visões de alerta e a coluna `executado_por` estão aplicadas, e o
> `conferir` passou nas 19 checagens. O painel passou no `checar` e no `conferir`, 0 erros. O `bundle deploy` (painel
> publicado e alertas pausados) ficou com o dono: o permissionamento da sessão recusou o comando. O custo real de cota
> foi de 3 a 4 vezes a estimativa da seção 6 (L148). Os números estão no [README](README.md).
>
> Escrito em 12/12/2026, a partir do
> [README do finops](README.md), de [`gerar_finops.py`](gerar_finops.py), do padrão de painéis
> ([`paineis_financeiros/gerar_paineis.py`](../paineis_financeiros/gerar_paineis.py), [`sustentacao/`](../sustentacao/README.md)
> e [`governanca/paineis.py`](../governanca/paineis.py)) e de 10 consultas pequenas de sondagem (só agregados).

## 1. O que falta hoje

`pos_venda.finops` já tem a base FOCUS 1.5, o custo por funcionalidade e por projeto, o uso de consultas, jobs, Genie e
painéis, e uma anomalia por limiar fixo. Faltam cinco coisas:

1. Painel de custo: nenhum painel AI/BI lê o finops, nem o executivo (diretor de dados, diretor da área usuária) nem o
   operacional.
2. Previsão de custo (forecast) do mês.
3. A anomalia marca o dia, mas não diz o que puxou o aumento nem quanto.
4. Custo e uso por consumidor (consultas, falhas, Genie, painéis).
5. Regressão de consulta (a mesma consulta mais lenta que ela mesma) e a tendência dos erros.

## 2. O que a sondagem mostrou (12/12/2026, só agregados)

| Pergunta | Resposta | O que muda no plano |
|---|---|---|
| Período da base FOCUS | 22/06 a 12/12/2026, 153 dias com custo, US$ 1.651,02 a preço de lista | — |
| Custo por mês | set US$ 117,04; out US$ 0,03; nov US$ 339,79; dez (até o dia 12) US$ 225,13 | A série tem um buraco em outubro: o forecast usa só os últimos 90 dias |
| `ai_forecast` roda no Free Edition? | **Sim.** Sobre o custo diário de 60 dias, devolveu 7 dias com `y_forecast`, `y_upper` e `y_lower` | O forecast usa `ai_forecast`. O `y_lower` veio negativo (−0,25): o piso é 0 |
| Dias anômalos (regra atual, 60 dias) | 17 marcações em 11 dias | `anomalia_impacto` explica esses 11 dias |
| Quem roda (`PrincipalId`) | 7 principais distintos; 32.558 linhas do billing sem principal (armazenamento, rede, Lakebase) | Por pessoa, só o custo que tem principal; o resto fica "sem principal" |
| Quem consulta (`query.history`, 30 dias) | 1 pessoa (78.859 consultas) e 4 service principals (11.622) | Ver a decisão D1 abaixo: com uma pessoa só, "por pessoa" identifica o dono |
| Consultas com falha (30 dias) | 12.723 de 90.481 (14%); no warehouse, só 1.253 | `erros_tendencia` lê o `query.history` inteiro, não só o warehouse |
| Tipos de erro mais comuns | `DELTA_METADATA_MISMATCH` 5.519, `DELTA_CONCURRENT_APPEND` 4.857, `DELTA_CONSTRAINT_ALREADY_EXISTS` 720, `DATATYPE_MISMATCH` 619, `UNRESOLVED_COLUMN` 357 | O tipo é a classe entre colchetes da mensagem; a mensagem não sai (pode ter literal) |
| Falhas por origem no warehouse | Alerta SQL: 325 de 500 (65%); Outro 486 de 11.062; CLI/SDK 332 de 13.447; Genie 92 de 3.031 | Achado: os alertas SQL falham em 2 de cada 3 avaliações. Quase todos são do bundle `observabilidade-framework` (só leitura): fica como achado para o dono, não como correção |
| Consultas que se repetem (texto sem literais, 30 dias) | 7.677 assinaturas; 722 com 10 execuções ou mais | Há base para a linha de base por consulta |

## 3. As visões novas (fonte: `gerar_finops.py`; `finops.sql` é gerado)

Todas entram na lista `visoes()` de [`gerar_finops.py`](gerar_finops.py), com descrição em cada coluna (dicionário `D`),
recriação por `garantir_view` (preserva tags e Wiki, L31) e conferência em `cmd_conferir`. A medida de custo continua
sendo o `ListCost` em USD, com a coluna em BRL ao lado. Nenhuma visão nova lê ou muda `finops.observability`.

### 3.1 `exec_custo_mensal` · diretor de dados

Uma linha por mês e projeto (com o time e o tipo de time), mais uma linha `Total` por mês.

- **Colunas:** custo do mês (USD e BRL), custo do mês anterior, variação em %, participação no mês, dias com custo.
- **Mês corrente:** `previsao_fim_mes_usd` = realizado até ontem + a soma do forecast dos dias que faltam (de
  `forecast_custo`), com `previsao_min_usd` e `previsao_max_usd` do intervalo.
- **Fonte:** `custo_por_projeto_diario` (o SQL entra rateado por consulta). A soma por mês bate com a `focus_custo_uso`.

### 3.2 `exec_area_usuaria` · diretor da área (pós-venda e os outros squads)

Uma linha por mês e projeto, em formato largo, para o cartão executivo.

- **Custo:** custo total do projeto e por funcionalidade principal (SQL, Jobs, Apps, Genie, Lakebase).
- **Uso:** perguntas à Genie de pessoas (UI) e de automação (API), aberturas do painel publicado, consultas, execuções de
  job, dias de app.
- **Custo unitário:** por pergunta, por abertura de painel, por consulta e por execução de job.
- **Fonte:** reaproveita `squad_custo_unitario`, `squad_uso_diario` e `squad_custo_mensal`; não recalcula. O painel
  filtra o projeto (padrão `pos_venda`).

### 3.3 `consumo_por_pessoa` · cientistas e analistas

Uma linha por dia e consumidor.

- **Colunas:** consultas, falhas, taxa de falha, p50 e p95 da duração, GB lidos, custo SQL rateado, perguntas à Genie
  pela UI, aberturas de painel, custo direto com principal (jobs e apps que a pessoa rodou), tipo do consumidor (pessoa
  ou service principal).
- **Muda uma visão existente:** `custo_sql_por_consulta` ganha a coluna `executado_por` (`executed_by` do
  `query.history`), com a tag `dado_pessoal = contato`. Hoje essa visão não diz quem rodou.
- **O agregado por consumidor depende da decisão D1.**

### 3.4 `anomalia_impacto` · plataforma e diretor de dados

Para cada dia anômalo, o que puxou o aumento.

- **O dia anômalo:** a regra atual (mais de 1,5 vez a média dos 7 dias anteriores e mais de US$ 1), agora também no
  total do dia, não só por funcionalidade.
- **A decomposição:** o delta do dia (custo − média de 7 dias) é aberto em formato longo, por dimensão: `funcionalidade`,
  `recurso` (`x_` do recurso), `projeto` e `consumidor` (pela D1).
- **Colunas:** dia, dimensão, item, custo do dia, média de 7 dias, delta em US$, parte do delta em % e posição.
- **Conferência:** em cada dimensão, a soma dos deltas é igual ao delta do dia.
- **Para o alerta:** a visão `alerta_custo` devolve os itens do dia de ontem, se ontem foi anômalo.

### 3.5 `forecast_custo` · diretor de dados e plataforma

O custo dos próximos 30 dias, total e por funcionalidade.

- **Método:** `ai_forecast` sobre o custo diário dos últimos 90 dias (testado em 12/12), com `group_col` por
  funcionalidade e uma série `Total`.
- **Colunas:** dia, série, previsto, mínimo e máximo (o mínimo com piso 0) e `metodo = 'ai_forecast'`.
- **Plano B, no mesmo gerador:** se a visão não aceitar a função de tabela, ou se a cota ficar curta, o forecast vira
  média móvel de 28 dias mais tendência (`regr_slope` e `regr_intercept`), com intervalo de ±1,96 desvio dos resíduos, e
  `metodo = 'tendencia_sql'`.
- **Conferência (backtest):** o forecast feito com corte 14 dias antes é comparado com o custo real (erro médio
  absoluto, gravado em `conferencia.json`). Não há meta de erro: é para o dono ver quão confiável é.
- **Custo:** `ai_forecast` roda a cada vez que o painel abre a página. Se pesar na cota, o plano B vira o padrão do
  painel (decisão D3).

### 3.6 `consultas_regressao` · plataforma e squads

A mesma consulta que ficou mais lenta do que ela mesma.

- **A assinatura da consulta:** o texto passa pela mesma limpeza do `tuning.py uso` (lista `LIMPEZA`: comentários,
  literais e crases), mais a troca de números por `?` e de espaços seguidos por um só. A assinatura é o `sha2` desse
  texto, com 16 caracteres. **O texto não sai da visão (R11).** Para achar a consulta, a visão traz o `statement_id` de
  uma execução recente, que abre no Query History.
- **A linha de base:** o p50 das execuções `FINISHED` de 8 a 35 dias atrás, com pelo menos 5 execuções.
- **O recente:** o p50 dos últimos 7 dias, com pelo menos 3 execuções.
- **É regressão quando** o recente passa de 1,5 vez a linha de base e a diferença passa de 1 s. Os limiares ficam no
  topo do gerador, como `JANELA`.
- **Colunas:** assinatura, origem, projeto, tabelas lidas (só os nomes que casam com `catalogo.schema.tabela`),
  execuções na base e no recente, p50 e p95 nos dois períodos, razão, GB lidos por execução nos dois períodos (separa "o
  dado cresceu" de "o plano piorou"), fila média e o `statement_id` de exemplo.
- **Fora da conta:** comandos que não são consulta (o `NAO_CONSULTA` do tuning) e as consultas ao próprio
  `query.history`.

### 3.7 `erros_tendencia` · plataforma e squads

Falhas por semana, comparadas com a semana anterior.

- **Linhas:** semana, origem (warehouse e computação serverless de job e notebook) e tipo de erro.
- **Colunas:** falhas, execuções, taxa de falha, falhas na semana anterior, variação e um `statement_id` de exemplo.
- **Tipo de erro:** a classe entre colchetes de `error_message` (por exemplo `DELTA_CONCURRENT_APPEND`), ou
  `sem_codigo`. A mensagem não sai.
- **Fonte:** `system.query.history` inteiro, não só o warehouse. A origem segue a regra de `custo_sql_por_consulta`,
  mais `Notebook` e `Job (serverless)`.

### 3.8 O que a conferência passa a checar (`cmd_conferir`)

| Checagem | Igualdade |
|---|---|
| `exec_custo_mensal`, sem a linha Total | = `focus_custo_uso` |
| A linha Total do mês | = a soma dos projetos do mês |
| `consumo_por_pessoa` (custo SQL) | = `custo_sql_por_consulta` sem o warehouse ocioso |
| `anomalia_impacto`, por dimensão | Σ deltas = delta do dia |
| `forecast_custo` | 30 dias por série; mínimo ≥ 0; mínimo ≤ previsto ≤ máximo; backtest gravado |
| `consultas_regressao` | Nenhuma coluna de texto de consulta (checado no esquema da visão) |
| `erros_tendencia` (falhas da última semana) | = `count_if(FAILED)` do `query.history` no mesmo corte |

## 4. O painel AI/BI "pos_venda · FinOps"

### 4.1 Arquivos

- **Gerador novo:** `finops/gerar_painel.py`, que escreve `finops/src/pos_venda_finops.lvdash.json` e
  `finops/resources/finops.yml`. Segue o padrão de `paineis_financeiros/gerar_paineis.py`.
- **Bundle novo:** `finops/databricks.yml`, no padrão do da sustentação.
- **AGENTS.md:** os arquivos gerados entram na tabela "Fonte × gerado".

### 4.2 Como o painel é montado

- **Cores:** só de `docs/marca/marca.json`, por `docs/marca/marca.py`. Ainda não há marca da empresa; é a paleta do
  projeto.
- **Credencial embutida:** `embed_credentials: true` (C32).
- **Nomes simples:** as consultas usam `dataset_catalog: pos_venda` e `dataset_schema: finops`.
- **Validação:** o painel passa por `paineis.py checar` (sem rede) e depois por `paineis.py conferir` (warehouse).

### 4.3 Páginas

| Página | Para quem | O que mostra |
|---|---|---|
| Executivo | diretor de dados | KPIs no topo: custo do mês, variação sobre o mês anterior, previsão de fim de mês com a faixa e parte sem dono. Depois, o custo mensal por projeto em barras empilhadas, o mês corrente com o realizado e a previsão, e a tabela de projetos |
| Área usuária | diretor da área | Filtro de projeto (padrão `pos_venda`). KPIs de custo do mês, custo por pergunta, por abertura de painel e por consulta. Uso de pessoas × automação na Genie e painel publicado × rascunho |
| Consumo | cientistas, analistas e plataforma | Consultas, falhas e custo por consumidor (forma da D1), a Genie pela UI e as aberturas de painel por dia |
| Anomalias e Forecast | plataforma e diretor de dados | Custo diário com a média de 7 dias e os dias anômalos marcados, a tabela do impacto do dia escolhido (dimensão, item, delta em US$) e o forecast de 30 dias com a faixa |
| Consultas | plataforma e squads | Ranking de regressões (razão, p50 antes e agora, GB lidos antes e agora, origem e projeto) e p50/p95 por origem ao longo do tempo |
| Erros | plataforma e squads | Falhas por semana e origem, os 10 tipos de erro com a variação semana a semana, e o achado dos alertas SQL |

Primeira página: a do diretor de dados. Os detalhes ficam a um filtro de distância. Não há eixo duplo (A07) e a cor
de uma série nunca passa de 8 categorias (C08).

### 4.4 Alertas SQL (opcionais: decisão D4)

Os dois entram em `finops/resources/finops.yml`, nascem pausados (R7) e rodam uma vez por dia (PLT06: até 4 disparos).

| Alerta | Consulta | Quando |
|---|---|---|
| `pos_venda · FinOps: custo anômalo ontem` | `SELECT count(*) FROM alerta_custo` (mais de 0 dispara; a descrição aponta a página Anomalias) | 07:10, depois da carga e do billing da madrugada |
| `pos_venda · FinOps: consulta mais lenta que a própria linha de base` | regressões novas com razão ≥ 2 e projeto `pos_venda` | 07:15 |

## 5. Decisões do dono

| # | Decisão | Opções | Recomendação |
|---|---|---|---|
| D1 | Como agregar o consumo por consumidor | **A.** Por pessoa, com o e-mail e a tag `dado_pessoal`, como o C34 fez na FOCUS. **B.** A visão por pessoa, com a tag; o painel mostra um pseudônimo estável (`sha2` curto) e o tipo, sem e-mail. **C.** Só por grupo ou tipo (pessoa × service principal) | **B.** Com `embed_credentials`, todo leitor do painel lê pela credencial de quem publicou. O e-mail fica na visão, com tag, para quem tem acesso; o painel não mostra. Hoje há 1 pessoa, então qualquer forma por pessoa identifica o dono. |
| D2 | Limiares da regressão e da anomalia | 1,5× e 1 s, base de 8 a 35 dias (regressão); manter 1,5× e US$ 1 (anomalia) | Começar assim e rever depois de 2 semanas. |
| D3 | Forecast no painel | `ai_forecast` sempre, ou o plano B em SQL no painel com `ai_forecast` só na conferência | `ai_forecast` no painel. Se `paineis.py conferir` mostrar que a página pesa, troca para o plano B. |
| D4 | Alertas SQL | criar os 2 pausados, criar e ligar, ou não criar | Criar pausados; o dono liga. |
| D5 | Deploy do bundle novo `finops/`, commit e push | sim ou não, em cada passo | Pedir a cada passo, como manda o AGENTS. |

## 6. Custo de cota para aplicar e conferir

A medida é o tempo do warehouse único (2X-Small, serverless). A estimativa compara com o que já roda.

| Passo | O que roda | Estimativa |
|---|---|---|
| `gerar_finops.py aplicar` (7 visões novas e 1 alterada) | CREATE VIEW com descrições, tags e Wiki: só metadados | ~2 a 4 min |
| `gerar_finops.py conferir` | Hoje leva ~15 min (`count(*)` das 19 visões e totais). As novas leem `query.history` de 35 dias e `ai_forecast` | ~20 a 25 min |
| `gerar_painel.py` e `paineis.py checar` | sem rede | 0 |
| `paineis.py conferir` | ~15 datasets, cada um rodado uma vez | ~5 a 8 min |
| `bundle deploy` (com sim) | painel e 2 alertas pausados | segundos; os alertas pausados não gastam |
| **Total** | | **~30 a 40 min de warehouse**, numa rodada; perto de uma conferência atual do finops mais a do painel |

**No dia a dia:** cada abertura do painel roda os datasets da página aberta. A página do forecast é a mais pesada, por
causa do `ai_forecast`. Os alertas, se ligados, rodam 2 consultas pequenas por dia.

**Sondagem desta proposta:** 10 consultas agregadas, alguns minutos.

**Custo real (12/12, medido no `query.history`):** 130 min de warehouse em 219 comandos (contando a sondagem do passo 1), 3 a 4 vezes a estimativa.

- Cada leitura das visões sobre o rateio do SQL (`exec_*`, `anomalia_impacto`) levou de 2 a 3 min.
- As duas conferências rodaram ao mesmo tempo: a do FinOps e a do painel (18,5 min).
- Uma consulta de checagem levou 13 min no servidor, o cliente desistiu aos 10 e a consulta teve de rodar de novo, já
  separada em quatro (L148).

Leitura do painel: abrir a página Executivo custa alguns minutos de warehouse; as outras, menos.

## 7. Ordem do passo 2 (depois do sim)

1. Gerador:
   - `gerar_finops.py`: a coluna `executado_por`, as 7 visões, o dicionário `D` e as checagens novas;
   - `gerar` (`finops.sql`);
   - os testes sem rede de que o CI precisa.
2. `aplicar`, depois `conferir`, com a conferência em `conferencia.json`.
3. `gerar_painel.py`, `paineis.py checar` e `paineis.py conferir`.
4. Documentação:
   - o README do finops, com as visões novas e os números reais;
   - a entrada no CHANGELOG;
   - o quadro testado × pendente;
   - o inventário (`docs/gerar_inventario.py`);
   - o AGENTS ("Fonte × gerado" e "Onde está cada resposta");
   - `noturno.py checar`.
5. Com o sim do dono: `bundle deploy` do `finops/`, `paineis.py api` (publicado, com credencial embutida), commit e push.

**Pronto quando:**

- as visões respondem e batem com a `focus_custo_uso`;
- o painel passa no `checar` e está publicado (com o sim);
- o README mostra os números reais.

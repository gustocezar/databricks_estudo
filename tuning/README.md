# tuning · tabelas largas e a janela de estatística do Delta (P47)

O Delta guarda, por arquivo, mínimo, máximo e nulos só das **primeiras 32 colunas** da tabela
(`delta.dataSkippingNumIndexedCols`) ou só das colunas listadas em `delta.dataSkippingStatsColumns`. Com essa
estatística, a consulta pula os arquivos que não têm o valor do filtro (data skipping). Numa coluna fora dessa janela,
não há o que pular: filtro ou junção nela lê todos os arquivos.

Nas tabelas de origem largas isso pesa. As 3 origens do pos_venda têm 74, 91 e 97 colunas, e 166 colunas ficam fora
da janela. Este módulo acha essas colunas, mede quanto cada uma é usada nas consultas e escreve a recomendação para o
dono da tabela decidir. A origem é só leitura para o projeto (R1).

## O ciclo

```bash
python3 tuning/tuning.py inventario --ensaio            # só API do Unity Catalog, sem warehouse (N0)
python3 tuning/tuning.py uso --ensaio                   # escreve o SQL; --executar roda no warehouse (gasta cota)
python3 tuning/tuning.py recomendar --ensaio            # sem rede
#   ... o dono da tabela aplica o que aceitar ...
python3 tuning/tuning.py uso --ensaio --executar        # mede de novo
python3 tuning/tuning.py comparar antes/uso.json tuning/pos_venda/uso.json --ensaio
python3 tuning/tuning.py publicar --ensaio              # grava pos_venda.tuning (com o sim do dono)
python3 tuning/tuning.py descrever                      # só a descrição das colunas (DOC03)
python3 tuning/tuning.py painel                         # gera o painel e valida pelo P46
python3 tuning/tuning.py testar                         # sem rede, no CI
```

Numa base real, troque `--ensaio` por `--base <apelido>` (a base registrada em `specs/.local/origens.yml`). O relatório
sai com apelidos em `specs/<apelido>/TUNING.md`. O que tem nome real fica em `specs/.local/tuning/<apelido>/`, fora do
Git (R10): o JSON de trabalho, o SQL do uso e o `recomendacoes.sql`. O agente nunca escolhe a base (R9).

| Comando | Onde roda | O que faz |
|---|---|---|
| `inventario` | API (`databricks tables list/get`) | por tabela: regime da janela, colunas fora, chaves de clustering sem estatística, struct antes da janela; não guarda dono nem criador |
| `uso` | warehouse, com o sim do dono | SQL sobre `system.query.history` que limpa comentários e literais e devolve só agregados (R11): por coluna, em quantas consultas aparece em filtro, junção e agrupamento; por tabela, arquivos lidos e podados e p50/p95 do tempo, separando as consultas que filtram coluna fora da janela |
| `recomendar` | sem rede | regras T0 a T7 e o SQL para o dono |
| `comparar` | sem rede | poda e p95 antes e depois do ajuste |
| `publicar` | warehouse, com o sim do dono | `pos_venda.tuning.tabelas`, `colunas` e `recomendacoes`, por data de coleta (idempotente), com a descrição das tabelas e de cada coluna (DOC03) e as tags obrigatórias. Uma escrita por tabela, `INSERT ... REPLACE WHERE` a coleta: republicar e falhar no meio não esvazia a coleta (N43, L102). Por último grava `publicacoes` (as linhas de cada tabela na coleta): o painel só mostra a última coleta dali cujas contagens batem com as 3 tabelas, então uma coleta nova que para no meio deixa o painel inteiro na anterior (N68). Rode o `publicar` antes do deploy do painel: o painel lê `publicacoes`. A coleta inteira sai de contagens agregadas com `LEFT JOIN`, sem subconsulta correlacionada, que dá `INTERNAL_ERROR` no warehouse (L142) |
| `descrever` | warehouse, só metadados | grava só a descrição das 41 colunas das 4 tabelas (`DESCRICOES_UC`; `publicacoes` desde 07/12, N68), sem tocar nos dados; o `publicar` também grava (05/12, noturno) |
| `painel` | sem rede | `src/pos_venda_tuning.lvdash.json` e `resources/tuning.yml`, validados pelo P46 |

## Regime da janela

| Regime | Quando | Janela |
|---|---|---|
| `fixa` | tabela sem otimização preditiva, externa, ou com `dataSkippingNumIndexedCols` fixado | as primeiras N colunas (32 por padrão) |
| `po` | tabela gerenciada com otimização preditiva e sem propriedade fixada | as primeiras 32, e a otimização preditiva pode pôr estatística em coluna depois da 32ª que aparece em filtro (`DATA_SKIPPING_COLUMN_SELECTION`) |
| `lista` | `delta.dataSkippingStatsColumns` definido | só as colunas da lista (ela substitui as 32 primeiras) |
| `todas` | `dataSkippingNumIndexedCols = -1` | todas |
| `nao_se_aplica` | view, metric view, formato que não é Delta | — |

A posição vem da API do Unity Catalog, que conta de 0. O script conta a partir da menor posição da tabela, para não
errar se a fonte contar de 1 (L127).

## Regras

| Regra | Quando | Recomendação |
|---|---|---|
| T0 · medir | colunas fora da janela com cara de filtro (data, `_id`, `_sk`), sem uso medido | rodar o `uso` antes de mexer |
| T1 · estatística | regime fixa ou lista, coluna fora da janela em filtro ou junção | `delta.dataSkippingStatsColumns` com a lista **conservadora** (o que já tinha estatística + as usadas + as chaves de clustering) e `ANALYZE ... COMPUTE DELTA STATISTICS` |
| T2 · otimização preditiva | regime po, coluna fora da janela em filtro ou junção | conferir `DATA_SKIPPING_COLUMN_SELECTION` no histórico da otimização preditiva; se a coluna não foi escolhida, a lista manual |
| T3 · chave sem estatística | chave de liquid clustering fora da janela | pôr a chave na lista (a chave precisa de estatística) |
| T4 · liquid clustering | sem clustering e sem partição; coluna de tipo aceito filtrada em 5 consultas ou mais | `CLUSTER BY AUTO` (com otimização preditiva) ou `CLUSTER BY` até 4 chaves |
| T5 · reordenar | até 3 colunas usadas fora da janela, e as últimas da janela sem uso | alternativa: `ALTER COLUMN ... FIRST` e `ANALYZE` (muda a ordem do `SELECT *`) |
| T6 · pipeline | materialized view ou streaming table | a propriedade e o `cluster_by` vão no código do pipeline, não em `ALTER` |
| T7 · struct | struct antes da janela | confirmar a janela real: a documentação não diz se cada campo conta como coluna |

Prioridade: **alta** quando a coluna fora da janela aparece em filtro ou junção em 5 consultas ou mais (`LIMIAR_ALTA`);
**média** abaixo disso; **baixa** para a alternativa (T5); **a medir** sem uso medido.

**Por que a lista conservadora.** `delta.dataSkippingStatsColumns` substitui as 32 primeiras. Listar só as colunas de
fora tiraria a estatística das que hoje podam e das chaves de clustering (L127). Estatística em mais colunas deixa a
escrita um pouco mais cara: com o uso medido, o dono pode enxugar a lista para as colunas que aparecem em filtro.

## Limites

- O uso vem do texto das consultas em `system.query.history` (warehouses SQL e serverless). É heurística: coluna de
  nome comum a duas tabelas da mesma consulta conta para as duas, e só conta a tabela escrita com o schema
  (`schema.tabela` ou o nome completo).
- Arquivos lidos e podados são os da consulta inteira, não só da tabela.
- A mudança da propriedade só vale para os arquivos novos; o `ANALYZE` recalcula os antigos e gasta cota.

## Situação em 04/12/2026 (v1.1)

- `testar`: 37 de 37 sem rede; o painel passa no P46 sem erro nem aviso.
- `inventario --ensaio` (API): `fonte.apolices` (74 colunas), `landing.pagamentos_pendentes_one_table` (91) e
  `bronze.pagamentos_pendentes_eventos` (97), com 166 colunas fora da janela. As 3 são gerenciadas, com otimização
  preditiva e `CLUSTER BY AUTO`: regime `po`. Relatório em [`pos_venda/TUNING.md`](pos_venda/TUNING.md).
- `uso --ensaio --executar` (04/12, com o sim do dono): 9 s sobre 30 dias de `system.query.history`, só agregados; as
  3 tabelas têm consulta. O `recomendar` deu 3 recomendações (2 altas e 1 média), todas T2: conferir se a otimização
  preditiva já escolheu as colunas. A posição no `information_schema` começa em 0 neste workspace (L127).
- `publicar --ensaio` (04/12, com o sim do dono): `pos_venda.tuning` com 3 tabelas, 240 colunas e 3 recomendações,
  em 27 s. O painel "pos_venda · Tuning e performance" foi implantado pelo bundle no mesmo dia e passou no `paineis.py
  api` sem erro nem deriva.
- **Não verificado:**
  - o `comparar` antes e depois, que só roda se o dono aplicar uma recomendação;
  - o `publicar` com `INSERT ... REPLACE WHERE` (N43, 04/12) no warehouse. O teste sem rede cobre a falha em cada uma
    das 10 instruções; a primeira publicação depois da mudança, com o sim do dono, é a prova no Delta.

Origem da análise: o notebook e o painel de ranking de uso de colunas que o dono trouxe em 03/12, triados achado por
achado (L41). A ideia (ranking por uso em filtro, junção, agrupamento e seleção, com pesos) ficou; o ALTER que listava
só as colunas de fora, a posição contada de 1 e o casamento do nome da tabela sem limite de palavra foram corrigidos
(L127).

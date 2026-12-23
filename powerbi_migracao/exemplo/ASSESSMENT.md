# Assessment · Pós-venda · negócio (exemplo fictício)

O que existe no Power BI lido. A baseline é de 17/12/2026 20:45: a homologação compara com ela.

## Big numbers

| | Total | Detalhe |
|---|---:|---|
| tabelas | 8 | 8 objetos no Databricks |
| colunas | 47 | 0 calculadas |
| joins | 12 | 0 inativos, 0 nos dois sentidos |
| indicadores | 51 | 30 nos visuais, 17 complexos |
| regras | 3 | 3 filtros, 0 papéis de RLS |
| páginas | 4 | 36 visuais |

## Origem no Databricks

8 de 8 tabelas do modelo leem o Databricks, de 8 objeto(s) reconhecidos. Ainda não ligadas ao Unity Catalog: rode `migrar.py linhagem <apelido>` (só API, sem warehouse).

## O que a migração cobre

| | |
|---|---|
| visuais | 36 igual |
| indicadores usados que foram migrados | 30 (100%) |
| consultas | 25, 25 conferíveis pelo link |

## Mudou desde a baseline?

Não: a origem é a mesma da baseline.

## Riscos

- 17 indicador(es) complexo(s) (iterador, tabela virtual ou cadeia longa): é onde o agente mais trabalha e onde a homologação mais acha diferença
- 17 indicador(es) sem uso em visual: ficam fora da migração (confira se outro relatório usa o mesmo modelo)

## Melhorias propostas

Boas práticas do framework (docs/04_FRAMEWORK.md) para aplicar na migração. Nada aqui muda o workspace: cada uma pede o sim do dono, que se registra com `migrar.py melhorias <apelido>`.

| Id | Área | Prioridade | O que a leitura mostra | Recomendação | Prática |
|---|---|---|---|---|---|
| `indicador-complexo` | desempenho | alta | 5 indicador(es) complexo(s) nos visuais: % do saldo acima de 60 dias, Ticket médio da pendência, Fechamento do mês anterior e mais 2 | leve o cálculo para a gold ou para uma metric view, em vez de repetir o iterador a cada consulta | P18, P19 |
| `ficha-de-kpi` | ontologia | alta | 30 indicador(es) usados no relatório | registre cada um numa ficha de KPI (definição, dono, versão) e numa metric view com sinônimos, para a Genie, o painel e o Power BI darem o mesmo número | P18, P52 |
| `sem-descricao` | governança | média | sem descrição: 0 tabela(s), 47 coluna(s) e 16 indicador(es) | descreva no Unity Catalog (comentário e Wiki) e use a mesma descrição no relatório novo; a homologação confere as duas | P13, P14 |
| `indicador-sem-uso` | desempenho | baixa | 17 indicador(es) sem uso: % acima de 60 dias 30 dias antes, Crescimento da carteira no mês, Eventos duplicados e mais 14 | não migre; se outro relatório usa o modelo, confirme antes de apagar | P29 |

## Se ficar no Power BI

Ajustes do [guia da Microsoft para Power BI no Databricks](https://learn.microsoft.com/pt-br/azure/databricks/cheat-sheet/power-bi), com o que muda na migração.

| Prioridade | O que a leitura mostra | No Power BI | Na migração |
|---|---|---|---|
| média | 4 fato(s) em Import, com carga completa a cada atualização: Carteira diária, Qualidade, Recuperação e mais 1 | avalie o DirectQuery no fato; se ficar em Import, ligue a atualização incremental | não há cópia para atualizar: o painel lê a gold |

## Detalhe

### Tabelas

| | |
|---|---|
| total | 8 |
| por modo | {"import": 8} |
| de data | 1 |
| ocultas | 0 |
| com descrição | 8 |

### Fontes no databricks

| | |
|---|---|
| objetos | 8 |
| conectores | {"Databricks": 8} |
| com SQL próprio | 0 |
| com pendência | 0 |

### Colunas

| | |
|---|---|
| total | 47 |
| calculadas | 0 |
| ocultas | 34 |
| com descrição | 0 |
| hierarquias | 0 |

### Joins

| | |
|---|---|
| total | 12 |
| ativos | 12 |
| inativos | 0 |
| dois sentidos | 0 |
| muitos para muitos | 0 |
| integridade assumida | 0 |

### Indicadores

| | |
|---|---|
| total | 51 |
| usados nos visuais | 30 |
| usados com as que eles chamam | 34 |
| sem uso | 17 |
| ocultos | 6 |
| com descrição | 35 |
| com formato | 45 |
| complexidade | {"simples": 15, "média": 19, "complexa": 17} |
| funções DAX | {"contexto": 37, "tempo": 6, "iteradores": 0, "tabela virtual": 1} |

### Regras

| | |
|---|---|
| filtros | {"relatório": 3, "página": 0, "visual": 0} |
| segurança por linha (papéis) | 0 |
| parâmetros e expressões | 2 |

### Relatório

| | |
|---|---|
| páginas | 4 |
| páginas ocultas ou de dica | 0 |
| visuais | 36 |
| por tipo | {"card": 16, "clusteredColumnChart": 6, "tableEx": 5, "textbox": 4, "lineChart": 3, "columnChart": 2} |

Assinatura: modelo `30ab7dc7b521a742`, relatório `8a64c949bb48ea6c`.

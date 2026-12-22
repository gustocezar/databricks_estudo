# Base qualidade_central · modelo de entidade e relacionamento

> Gerado por `governanca/modelo_dados.py` a partir do Unity Catalog. Não edite: rode `python3 governanca/modelo_dados.py gerar`.
> Schemas: `pos_venda.qualidade_central` · papel: **apoio**.

Score, falhas e completude de qualidade de todos os domínios num lugar só, com apelidos (P51).

## Diagrama

Chave: `PK` (declarada no Unity Catalog ou lógica, ver a tabela abaixo) e `FK` (coluna que aponta para outra entidade).
Relacionamentos com outras bases aparecem com o nome completo da entidade (`schema__tabela`).

```mermaid
erDiagram
  qualidade_central__v_completude {
    string dominio
    string produto_dados
    string camada
    string tabela
    date dia
    string coluna
    string mais_4_colunas "veja a Wiki"
  }
  qualidade_central__v_custo {
    string dominio
    string job
    string fonte
    long execucoes
    decimal custo_usd
    decimal custo_por_execucao_usd
    string mais_4_colunas "veja a Wiki"
  }
  qualidade_central__v_falhas {
    string dominio
    string produto_dados
    string ambiente
    date dia
    string fonte
    string regra_id
    string mais_8_colunas "veja a Wiki"
  }
  qualidade_central__v_incidentes {
    string dominio
    string produto_dados
    string fonte
    string regra_id
    string severidade
    date semana
    string mais_6_colunas "veja a Wiki"
  }
  qualidade_central__v_nota_preenchimento {
    string dominio
    string produto_dados
    string camada
    date dia
    long colunas
    long colunas_medidas
    string mais_3_colunas "veja a Wiki"
  }
  qualidade_central__v_qualidade_negocio {
    string dominio
    string produto_dados
    date dia
    string atributo
    string valor
    long avaliados
    string mais_3_colunas "veja a Wiki"
  }
  qualidade_central__v_reconciliacao {
    string dominio
    string produto_dados
    string etapa
    date dia
    long linhas_origem
    long linhas_aceitas
    string mais_6_colunas "veja a Wiki"
  }
  qualidade_central__v_resumo {
    string dominio
    string produto_dados
    string fonte
    date ultimo_dia
    double score
    double cobertura
    string mais_4_colunas "veja a Wiki"
  }
  qualidade_central__v_score {
    string dominio
    string produto_dados
    string ambiente
    date dia
    string fonte
    double score
    string mais_6_colunas "veja a Wiki"
  }
```

## Entidades

| Entidade | Tipo | Chave | Colunas | Descrição |
|---|---|---|---|---|
| `qualidade_central.v_completude` | view | sem chave declarada | 10 | Completude por coluna crítica (N56): a taxa de preenchimento por tabela, coluna e dia, na bronze e na gold do pos_venda. Só contagens, sem valor de coluna. Gera |
| `qualidade_central.v_custo` | view | sem chave declarada | 10 | Custo da qualidade por domínio e job nos últimos 30 dias (lacunas 9 e 3 da diretoria de dados): execuções, custo a preço de lista e custo por mil linhas medidas |
| `qualidade_central.v_falhas` | view | sem chave declarada | 14 | Visão central das falhas de regra de todos os domínios (N50, lacuna 3 da diretoria de dados): a união das v_falhas_regras de cada domínio, com domínio, produto  |
| `qualidade_central.v_incidentes` | view | sem chave declarada | 12 | Ciclo de incidente de qualidade (N52, lacuna 6 da diretoria de dados): uma linha por semana em que a regra passou do limite, com o estado tirado da triagem (P41 |
| `qualidade_central.v_nota_preenchimento` | view | sem chave declarada | 9 | Nota de preenchimento por produto de dados e dia (N56): a média simples das taxas das colunas críticas da v_completude. Não substitui a nota das regras de compl |
| `qualidade_central.v_qualidade_negocio` | view | sem chave declarada | 9 | Qualidade por dimensão de negócio (N53, lacuna 8 da diretoria de dados): a taxa de barrados por produto, canal, regional e sistema de origem, por dia. Em cada a |
| `qualidade_central.v_reconciliacao` | view | sem chave declarada | 12 | Reconciliação recorrente por dia do dado (N51, lacuna 4 da diretoria de dados): origem = aceitas + barradas, em linhas e em valor. Atualiza a cada consulta, sob |
| `qualidade_central.v_resumo` | view | sem chave declarada | 10 | Uma linha por domínio, produto de dados e fonte: a foto do último dia e o histórico curto (N50). É a entrada para quem decide. |
| `qualidade_central.v_score` | view | sem chave declarada | 12 | Visão central do Data Quality Score de todos os domínios (N50): a união das v_score_qualidade, com domínio, produto de dados e ambiente. Gerado por governanca/q |

## Relacionamentos

Sem relacionamento entre entidades: cada objeto é uma visão independente sobre outras bases (veja a linhagem).

## Linhagem (Unity Catalog, últimos 90 dias)

| Entidade | Vem de | Alimenta |
|---|---|---|
| `qualidade_central.v_completude` | `bronze.pagamentos_pendentes_eventos`, `gold.dim_apolice`, `gold.dim_cliente`, `gold.dim_produto`, `gold.fact_baixa`, `gold.fact_pagamento_pendente_snapshot` | `qualidade_central.v_nota_preenchimento` |
| `qualidade_central.v_custo` | `finops.uso_jobs_diario`, `qualidade_central.v_falhas` | — |
| `qualidade_central.v_falhas` | `regras.catalogo_regras`, `regras.v_falhas_regras` | `qualidade_central.v_custo`, `qualidade_central.v_incidentes` |
| `qualidade_central.v_incidentes` | `qualidade_central.v_falhas`, `regras.triagem_regras` | — |
| `qualidade_central.v_nota_preenchimento` | `qualidade_central.v_completude` | `dq.v_painel_completude` |
| `qualidade_central.v_qualidade_negocio` | `bronze.pagamentos_pendentes_eventos`, `silver.pendencia_evento_quarentena` | — |
| `qualidade_central.v_reconciliacao` | `bronze.pagamentos_pendentes_eventos`, `silver.pendencia_evento`, `silver.pendencia_evento_quarentena` | — |
| `qualidade_central.v_resumo` | `qualidade_central.v_score` | — |
| `qualidade_central.v_score` | `regras.v_score_qualidade` | `qualidade_central.v_resumo` |

# Base dq · modelo de entidade e relacionamento

> Gerado por `governanca/modelo_dados.py` a partir do Unity Catalog. Não edite: rode `python3 governanca/modelo_dados.py --dominio piloto_credito gerar`.
> Schemas: `catalogo_piloto.dq` · papel: **principal**.

Quarentena da barreira e o DQX como código (trilha A): quarentena por base, métricas por regra e versão e reprovações por dia do dado (P11, P38).

## Diagrama

Chave: `PK` (declarada no Unity Catalog ou lógica, ver a tabela abaixo) e `FK` (coluna que aponta para outra entidade).
Relacionamentos com outras bases aparecem com o nome completo da entidade (`schema__tabela`).

```mermaid
erDiagram
  dq__dq_metricas_regras {
    string execucao_id PK
    string regra PK,FK
    string versao PK
    timestamp executado_em
    string base
    string criticidade
    string mais_4_colunas "veja a Wiki"
  }
  dq__dqx_falhas_dia {
    string execucao_id PK
    string base PK
    date dia PK
    string regra PK,FK
    timestamp executado_em
    long avaliadas
    string mais_1_colunas "veja a Wiki"
  }
  dq__dqx_quarentena_origem_a {
    string cliente_id
    string cpf
    string nome
    date data_nascimento
    string uf
    decimal renda_mensal
    string mais_4_colunas "veja a Wiki"
  }
  dq__dqx_quarentena_origem_b {
    string contrato_id
    string cliente_id
    string produto
    date data_contratacao
    decimal valor_contratado
    decimal taxa_mensal
    string mais_6_colunas "veja a Wiki"
  }
  dq__dqx_quarentena_origem_c {
    date data_base
    string contrato_id
    int numero_parcela
    date data_vencimento
    decimal valor_principal
    decimal valor_juros
    string mais_6_colunas "veja a Wiki"
  }
  dq__dqx_quarentena_origem_d {
    string pagamento_id
    string contrato_id
    int numero_parcela
    string data_pagamento
    double valor_pago
    string forma_pagamento
    string mais_2_colunas "veja a Wiki"
  }
  dq__quarentena {
    string origem PK
    string chave PK
    array regras
    date data_ref
    string registro
    timestamp processado_em
  }
  dq__dq_metricas_regras }o--|| regras__catalogo_regras : "regra"
  dq__dqx_falhas_dia }o--|| regras__catalogo_regras : "regra"
```

## Entidades

| Entidade | Tipo | Chave | Colunas | Descrição |
|---|---|---|---|---|
| `dq.dq_metricas_regras` | managed | `execucao_id`, `regra`, `versao` (lógica) | 10 | Piloto C08: histórico do DQX como código (trilha A), uma linha por execução, base e regra. Base do painel de qualidade por regra (T4A.4) e do plano de ação. |
| `dq.dqx_falhas_dia` | managed | `execucao_id`, `base`, `dia`, `regra` (lógica) | 7 | Piloto C08: falhas do DQX como código por execução, base, dia do dado e regra. Gravada pela tarefa dqx do job; lida pela regras.v_falhas_regras (T4.8) |
| `dq.dqx_quarentena_origem_a` | managed | sem chave declarada | 10 | Piloto C08: linhas de origem_a com ao menos um erro no DQX como código, com cada regra violada. Deve bater com dq.quarentena (barreira). |
| `dq.dqx_quarentena_origem_b` | managed | sem chave declarada | 12 | Piloto C08: linhas de origem_b com ao menos um erro no DQX como código, com cada regra violada. Deve bater com dq.quarentena (barreira). |
| `dq.dqx_quarentena_origem_c` | managed | sem chave declarada | 12 | Piloto C08: linhas de origem_c com ao menos um erro no DQX como código, com cada regra violada. Deve bater com dq.quarentena (barreira). |
| `dq.dqx_quarentena_origem_d` | managed | sem chave declarada | 8 | Piloto C08: linhas de origem_d com ao menos um erro no DQX como código, com cada regra violada. Deve bater com dq.quarentena (barreira). |
| `dq.quarentena` | managed | `origem`, `chave` (lógica; não única: uma linha por linha de origem barrada; o contrato nulo da origem_c (contrato_nulo) deixa a chave só com a data, e a origem_d repete um pagamento barrado) | 6 | Piloto C08: linhas barradas pelas regras de erro, uma por linha de origem, com todos os motivos |

## Relacionamentos

| De | Para | Colunas | Cardinalidade | Tipo | O que significa |
|---|---|---|---|---|---|
| `dq.dq_metricas_regras` | `regras.catalogo_regras` | regra → regra_id | N:1 | lógico | métrica de uma regra do catálogo |
| `dq.dqx_falhas_dia` | `regras.catalogo_regras` | regra → regra_id | N:1 | lógico | reprovações de uma regra do catálogo |

## Linhagem (Unity Catalog, últimos 90 dias)

| Entidade | Vem de | Alimenta |
|---|---|---|
| `dq.dq_metricas_regras` | — | — |
| `dq.dqx_falhas_dia` | `origem.origem_a`, `origem.origem_b`, `origem.origem_c`, `origem.origem_d` | `ontologia.qualidade_regra_dia`, `regras.v_falhas_regras` |
| `dq.dqx_quarentena_origem_a` | `origem.origem_a` | — |
| `dq.dqx_quarentena_origem_b` | `origem.origem_a`, `origem.origem_b` | — |
| `dq.dqx_quarentena_origem_c` | `origem.origem_b`, `origem.origem_c` | — |
| `dq.dqx_quarentena_origem_d` | `origem.origem_d` | — |
| `dq.quarentena` | `origem.origem_a`, `origem.origem_b`, `origem.origem_c`, `origem.origem_d` | `ontologia.linha_barrada`, `regras.v_falhas_regras` |

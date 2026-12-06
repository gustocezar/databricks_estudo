# Base gold · modelo de entidade e relacionamento

> Gerado por `governanca/modelo_dados.py` a partir do Unity Catalog. Não edite: rode `python3 governanca/modelo_dados.py --dominio piloto_credito gerar`.
> Schemas: `catalogo_piloto.gold` · papel: **principal**.

Star schema do crédito: a fato snapshot da posição das parcelas, a fato dos pagamentos e as dimensões cliente (SCD2), contrato e data, com PK e FK declaradas no Unity Catalog (P05, P07).

## Diagrama

Chave: `PK` (declarada no Unity Catalog ou lógica, ver a tabela abaixo) e `FK` (coluna que aponta para outra entidade).
Relacionamentos com outras bases aparecem com o nome completo da entidade (`schema__tabela`).

```mermaid
erDiagram
  gold__dim_cliente {
    long cliente_sk PK
    string cliente_id
    string cpf
    string nome
    date data_nascimento
    string uf
    string mais_7_colunas "veja a Wiki"
  }
  gold__dim_contrato {
    long contrato_sk PK
    string cliente_id FK
    string contrato_id
    boolean cliente_identificado
    string produto
    string canal
    string mais_5_colunas "veja a Wiki"
  }
  gold__dim_data {
    int data_sk PK
    date data
    int ano
    int mes
    int dia
    string ano_mes
    string mais_2_colunas "veja a Wiki"
  }
  gold__fact_pagamento {
    string pagamento_id PK
    int data_sk FK
    long contrato_sk FK
    long cliente_sk FK
    date data_pagamento
    string contrato_id
    string mais_4_colunas "veja a Wiki"
  }
  gold__fact_posicao_parcela {
    int data_sk FK
    date data_base PK
    long contrato_sk FK
    long cliente_sk FK
    string contrato_id PK
    int vencimento_sk FK
    string mais_8_colunas "veja a Wiki"
  }
  gold__fact_pagamento }o--|| gold__dim_cliente : "cliente_sk"
  gold__fact_pagamento }o--|| gold__dim_contrato : "contrato_sk"
  gold__fact_pagamento }o--|| gold__dim_data : "data_sk"
  gold__fact_posicao_parcela }o--|| gold__dim_cliente : "cliente_sk"
  gold__fact_posicao_parcela }o--|| gold__dim_contrato : "contrato_sk"
  gold__fact_posicao_parcela }o--|| gold__dim_data : "data_sk"
  gold__fact_posicao_parcela }o--|| gold__dim_data : "vencimento_sk"
  gold__dim_contrato }o--o| gold__dim_cliente : "cliente_id"
  ontologia__cliente ||--|| gold__dim_cliente : "cliente_sk"
  ontologia__contrato ||--|| gold__dim_contrato : "contrato_sk"
```

## Entidades

| Entidade | Tipo | Chave | Colunas | Descrição |
|---|---|---|---|---|
| `gold.dim_cliente` | managed | `cliente_sk` (PK no Unity Catalog) | 13 | Piloto C08: dimensão conformada de clientes, SCD2 (D-003); a primeira versão vale desde 1900-01-01 |
| `gold.dim_contrato` | managed | `contrato_sk` (PK no Unity Catalog) | 11 | Piloto C08: dimensão conformada de contratos, SCD1, com o produto como atributo |
| `gold.dim_data` | managed | `data_sk` (PK no Unity Catalog) | 8 | Piloto C08: dimensão de datas, do menor ao maior dia usado pelos fatos e pelos contratos |
| `gold.fact_pagamento` | managed | `pagamento_id` (PK no Unity Catalog) | 10 | Piloto C08: fato transacional dos pagamentos e estornos, uma linha por pagamento |
| `gold.fact_posicao_parcela` | managed | `data_base`, `contrato_id` (PK no Unity Catalog) | 14 | Piloto C08: fato snapshot diária da posição das parcelas em aberto, uma linha por (data_base, contrato) |

## Relacionamentos

| De | Para | Colunas | Cardinalidade | Tipo | O que significa |
|---|---|---|---|---|---|
| `gold.fact_pagamento` | `gold.dim_cliente` | cliente_sk → cliente_sk | N:1 | FK no Unity Catalog | cliente_sk aponta para a dimensão |
| `gold.fact_pagamento` | `gold.dim_contrato` | contrato_sk → contrato_sk | N:1 | FK no Unity Catalog | contrato_sk aponta para a dimensão |
| `gold.fact_pagamento` | `gold.dim_data` | data_sk → data_sk | N:1 | FK no Unity Catalog | data_sk aponta para a dimensão |
| `gold.fact_posicao_parcela` | `gold.dim_cliente` | cliente_sk → cliente_sk | N:1 | FK no Unity Catalog | cliente_sk aponta para a dimensão |
| `gold.fact_posicao_parcela` | `gold.dim_contrato` | contrato_sk → contrato_sk | N:1 | FK no Unity Catalog | contrato_sk aponta para a dimensão |
| `gold.fact_posicao_parcela` | `gold.dim_data` | data_sk → data_sk | N:1 | FK no Unity Catalog | data_sk aponta para a dimensão |
| `gold.fact_posicao_parcela` | `gold.dim_data` | vencimento_sk → data_sk | N:1 | FK no Unity Catalog | vencimento_sk aponta para a dimensão |
| `gold.dim_contrato` | `gold.dim_cliente` | cliente_id → cliente_id | N:0..1 | lógico | o contrato liga ao cliente pela chave natural; os fatos usam a versão do dia (cliente_sk) |
| `ontologia.cliente` | `gold.dim_cliente` | cliente_sk → cliente_sk | 1:1 | lógico | a entidade é a dimensão sem dado pessoal |
| `ontologia.contrato` | `gold.dim_contrato` | contrato_sk → contrato_sk | 1:1 | lógico | a entidade é a dimensão do contrato |

## Linhagem (Unity Catalog, últimos 90 dias)

| Entidade | Vem de | Alimenta |
|---|---|---|
| `gold.dim_cliente` | `silver.cliente` | `gold.dim_contrato`, `gold.fact_pagamento`, `gold.fact_posicao_parcela`, `ontologia.cliente`, `ontologia.contrato` |
| `gold.dim_contrato` | `gold.dim_cliente`, `silver.contrato` | `gold.fact_pagamento`, `gold.fact_posicao_parcela`, `ontologia.contrato`, `ontologia.pagamento`, `ontologia.posicao_parcela` |
| `gold.dim_data` | `silver.contrato`, `silver.pagamento`, `silver.posicao` | `ontologia.posicao_parcela` |
| `gold.fact_pagamento` | `gold.dim_cliente`, `gold.dim_contrato`, `silver.pagamento` | `ontologia.pagamento` |
| `gold.fact_posicao_parcela` | `gold.dim_cliente`, `gold.dim_contrato`, `silver.posicao` | `ontologia.posicao_parcela` |

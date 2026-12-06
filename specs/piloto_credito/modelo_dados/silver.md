# Base silver · modelo de entidade e relacionamento

> Gerado por `governanca/modelo_dados.py` a partir do Unity Catalog. Não edite: rode `python3 governanca/modelo_dados.py --dominio piloto_credito gerar`.
> Schemas: `catalogo_piloto.silver` · papel: **principal**.

As 4 bases de origem limpas pela barreira: uma linha por chave natural, sem as linhas reprovadas por regra de erro, que vão para a quarentena (P09).

## Diagrama

Chave: `PK` (declarada no Unity Catalog ou lógica, ver a tabela abaixo) e `FK` (coluna que aponta para outra entidade).
Relacionamentos com outras bases aparecem com o nome completo da entidade (`schema__tabela`).

```mermaid
erDiagram
  silver__cliente {
    string cliente_id PK
    string cpf
    string nome
    date data_nascimento
    string uf
    decimal renda_mensal
    string mais_2_colunas "veja a Wiki"
  }
  silver__contrato {
    string contrato_id PK
    string cliente_id FK
    string produto
    date data_contratacao
    decimal valor_contratado
    decimal taxa_mensal
    string mais_4_colunas "veja a Wiki"
  }
  silver__pagamento {
    string pagamento_id PK
    string contrato_id FK
    int numero_parcela
    date data_pagamento
    string tipo_movimento
    string forma_pagamento
    string mais_1_colunas "veja a Wiki"
  }
  silver__posicao {
    date data_base PK
    string contrato_id PK,FK
    int numero_parcela
    date data_vencimento
    decimal valor_principal
    decimal valor_juros
    string mais_4_colunas "veja a Wiki"
  }
  silver__contrato }o--o| silver__cliente : "cliente_id"
  silver__posicao }o--o| silver__contrato : "contrato_id"
  silver__pagamento }o--o| silver__contrato : "contrato_id"
```

## Entidades

| Entidade | Tipo | Chave | Colunas | Descrição |
|---|---|---|---|---|
| `silver.cliente` | managed | `cliente_id` (lógica) | 8 | Piloto C08: Clientes aptos (sem regra de erro), uma linha por cliente_id: a duplicata do cadastro sai pela ordem da data de cadastro mais recente |
| `silver.contrato` | managed | `contrato_id` (lógica) | 10 | Piloto C08: Contratos aptos (moeda BRL e valor contratado positivo), um por contrato_id |
| `silver.pagamento` | managed | `pagamento_id` (lógica) | 7 | Piloto C08: Pagamentos e estornos aptos, um por pagamento_id, com a data convertida e o tipo do movimento |
| `silver.posicao` | managed | `data_base`, `contrato_id` (lógica) | 10 | Piloto C08: Posição diária das parcelas em aberto, apta, uma linha por (data_base, contrato_id) |

## Relacionamentos

| De | Para | Colunas | Cardinalidade | Tipo | O que significa |
|---|---|---|---|---|---|
| `silver.contrato` | `silver.cliente` | cliente_id → cliente_id | N:0..1 | lógico | o contrato é de um cliente do cadastro; sem cliente é aviso (contrato_sem_cliente) |
| `silver.posicao` | `silver.contrato` | contrato_id → contrato_id | N:0..1 | lógico | a posição é de um contrato; contrato fora do cadastro é aviso (contrato_inexistente) |
| `silver.pagamento` | `silver.contrato` | contrato_id → contrato_id | N:0..1 | lógico | o pagamento é de um contrato |

## Linhagem (Unity Catalog, últimos 90 dias)

| Entidade | Vem de | Alimenta |
|---|---|---|
| `silver.cliente` | `origem.origem_a` | `gold.dim_cliente` |
| `silver.contrato` | `origem.origem_b` | `gold.dim_contrato`, `gold.dim_data` |
| `silver.pagamento` | `origem.origem_d` | `gold.dim_data`, `gold.fact_pagamento` |
| `silver.posicao` | `origem.origem_c` | `gold.dim_data`, `gold.fact_posicao_parcela` |

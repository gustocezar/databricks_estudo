# Análise física das origens · 06/12/2026

> Gerado por `governanca/analisar_origens.py analisar` (só leitura). Não edite: rode de novo. As regras de cada
> código estão no início do script. Nada foi aplicado: a base de origem é só leitura (R1 do spec), e as
> recomendações dela vão para o dono.

**Alvos:** `catalogo_piloto.silver`, `catalogo_piloto.gold`, `catalogo_piloto.dq` · **Tabelas:** 10 · **Recomendações:** BROADCAST 3

| Tabela | Tipo | Tamanho | Arquivos | Média por arquivo | Partição | Clustering | Leituras (30 dias) | Recomendações |
|---|---|---|---|---|---|---|---|---|
| `dq.quarentena` | managed | 0.1 MB | 1 | 0.1 MB | — | origem, data_ref | 0 | — |
| `gold.fact_posicao_parcela` | managed | 9.7 MB | 1 | 9.7 MB | — | data_base, contrato_sk | 0 | — |
| `gold.fact_pagamento` | managed | 3.5 MB | 1 | 3.5 MB | — | data_pagamento | 0 | — |
| `gold.dim_cliente` | managed | 1.6 MB | 2 | 0.8 MB | — | cliente_id | 0 | BROADCAST |
| `gold.dim_contrato` | managed | 1.1 MB | 1 | 1.1 MB | — | contrato_id | 0 | BROADCAST |
| `gold.dim_data` | managed | 0.0 MB | 1 | — | — | — | 0 | BROADCAST |
| `silver.posicao` | managed | 6.8 MB | 1 | 6.8 MB | — | data_base, contrato_id | 0 | — |
| `silver.pagamento` | managed | 2.2 MB | 1 | 2.2 MB | — | data_pagamento | 0 | — |
| `silver.contrato` | managed | 0.7 MB | 1 | 0.7 MB | — | contrato_id | 0 | — |
| `silver.cliente` | managed | 0.5 MB | 1 | 0.5 MB | — | cliente_id | 0 | — |

## Recomendações por tabela

- **`gold.dim_cliente`**
  - BROADCAST: 1.64 MB: cabe no broadcast automático no join com a fato (até 10 MB)
- **`gold.dim_contrato`**
  - BROADCAST: 1.06 MB: cabe no broadcast automático no join com a fato (até 10 MB)
- **`gold.dim_data`**
  - BROADCAST: 0.00 MB: cabe no broadcast automático no join com a fato (até 10 MB)

## Como ler

- **Tamanho e arquivos** vêm do `DESCRIBE DETAIL`; **leituras** de `system.access.table_lineage`; a otimização
  preditiva de `system.storage.predictive_optimization_operations_history`.
- **Otimização preditiva:** quando ela já faz `DATA_SKIPPING_COLUMN_SELECTION` numa tabela, a recomendação
  SKIPPING não aparece: a plataforma escolhe as colunas de estatística sozinha.
- **Leituras "não lida"** quer dizer que a consulta de linhagem falhou, não que ninguém leu (L53).
- **Candidatas a filtro** são as colunas de data e as que terminam em `_id` ou `_sk`. É uma heurística: a
  escolha final das chaves de clustering é do dono da tabela, ou do `CLUSTER BY AUTO`.

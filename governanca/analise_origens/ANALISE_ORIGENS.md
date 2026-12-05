# Análise física das origens · 05/12/2026

> Gerado por `governanca/analisar_origens.py analisar` (só leitura). Não edite: rode de novo. As regras de cada
> código estão no início do script. Nada foi aplicado: a base de origem é só leitura (R1 do spec), e as
> recomendações dela vão para o dono.

**Alvos:** `pos_venda.landing`, `pos_venda.fonte`, `pos_venda.bronze`, `pos_venda.silver`, `pos_venda.gold` · **Tabelas:** 27 · **Recomendações:** ARQUIVOS 2, BROADCAST 15, SKIPPING 4

| Tabela | Tipo | Tamanho | Arquivos | Média por arquivo | Partição | Clustering | Leituras (30 dias) | Recomendações |
|---|---|---|---|---|---|---|---|---|
| `bronze.pagamentos_pendentes_eventos` | managed | 140.6 MB | 3 | 46.9 MB | — | — | 630 | — |
| `fonte.apolices` | managed | 25.7 MB | 2 | 12.9 MB | — | — | 62 | — |
| `gold.fact_pagamento_pendente_snapshot` | managed | 1.20 GB | 31 | 39.6 MB | — | data_referencia_sk | 1684 | — |
| `gold.fact_baixa` | managed | 15.7 MB | 1 | 15.7 MB | — | data_baixa_sk | 171 | — |
| `gold.dim_cliente` | managed | 7.8 MB | 1 | 7.8 MB | — | — | 228 | BROADCAST |
| `gold.dim_apolice_versao` | managed | 4.8 MB | 2 | 2.4 MB | — | — | 334 | BROADCAST |
| `gold.bridge_apolice_cobertura` | managed | 3.4 MB | 6 | 0.6 MB | — | — | 126 | BROADCAST |
| `gold.dim_apolice` | managed | 3.3 MB | 1 | 3.3 MB | — | — | 1529 | BROADCAST |
| `gold.dim_cliente_versao` | managed | 2.1 MB | 1 | 2.1 MB | — | — | 27 | BROADCAST |
| `gold.dim_corretor` | managed | 0.1 MB | 2 | 0.0 MB | — | — | 218 | BROADCAST |
| `gold.dim_ponto_venda` | managed | 0.0 MB | 1 | 0.0 MB | — | — | 1632 | BROADCAST |
| `gold.dim_data` | managed | 0.0 MB | 1 | 0.0 MB | — | — | 1428 | BROADCAST |
| `gold.dq_barrados_por_motivo_dia` | managed | 0.0 MB | 1 | 0.0 MB | — | — | 78 | — |
| `gold.dq_qualidade_diaria` | managed | 0.0 MB | 1 | 0.0 MB | — | — | 211 | — |
| `gold.dim_cobertura` | managed | 0.0 MB | 1 | — | — | — | 97 | BROADCAST |
| `gold.dim_faixa_atraso` | managed | 0.0 MB | 1 | — | — | — | 1520 | BROADCAST |
| `gold.dim_forma_pagamento` | managed | 0.0 MB | 1 | — | — | — | 1559 | BROADCAST |
| `gold.dim_motivo_pendencia` | managed | 0.0 MB | 1 | — | — | — | 1518 | BROADCAST |
| `gold.dim_periodicidade` | managed | 0.0 MB | 1 | — | — | — | 1361 | BROADCAST |
| `gold.dim_produto` | managed | 0.0 MB | 1 | — | — | — | 1661 | BROADCAST |
| `gold.dim_status_cobranca` | managed | 0.0 MB | 1 | — | — | — | 1362 | BROADCAST |
| `gold.dq_fato_orfas_diarias` | managed | 0.0 MB | 1 | — | — | — | 58 | — |
| `landing.pagamentos_pendentes_one_table` | managed | 51.5 MB | 2 | 25.8 MB | — | — | 132 | — |
| `silver.pendencia_hist` | streaming_table | 143.1 MB | 8 | 17.9 MB | — | — | 152 | ARQUIVOS, SKIPPING |
| `silver.pendencia_evento` | streaming_table | 138.8 MB | 4 | 34.7 MB | — | — | 663 | SKIPPING |
| `silver.pendencia_atual` | streaming_table | 77.1 MB | 5 | 15.4 MB | — | — | 825 | ARQUIVOS, SKIPPING |
| `silver.pendencia_evento_quarentena` | streaming_table | 1.1 MB | 5 | 0.2 MB | — | — | 278 | SKIPPING |

## Recomendações por tabela

- **`silver.pendencia_atual`** (gerida pelo pipeline: o layout se declara no código (CLUSTER BY na definição da tabela))
  - ARQUIVOS: 5 arquivos de 15.4 MB em média: OPTIMIZE ou auto compaction
  - SKIPPING: data_ultimo_endosso, corretor_id, corretor_data_credenciamento, cliente_id depois da 32ª coluna, sem estatística: se forem filtro ou junção, liste-as em delta.dataSkippingStatsColumns
- **`silver.pendencia_evento`** (gerida pelo pipeline: o layout se declara no código (CLUSTER BY na definição da tabela))
  - SKIPPING: data_ultimo_endosso, corretor_id, corretor_data_credenciamento, cliente_id depois da 32ª coluna, sem estatística: se forem filtro ou junção, liste-as em delta.dataSkippingStatsColumns
- **`silver.pendencia_evento_quarentena`** (gerida pelo pipeline: o layout se declara no código (CLUSTER BY na definição da tabela))
  - SKIPPING: data_ultimo_endosso, corretor_id, corretor_data_credenciamento, cliente_id depois da 32ª coluna, sem estatística: se forem filtro ou junção, liste-as em delta.dataSkippingStatsColumns
- **`silver.pendencia_hist`** (gerida pelo pipeline: o layout se declara no código (CLUSTER BY na definição da tabela))
  - ARQUIVOS: 8 arquivos de 17.9 MB em média: OPTIMIZE ou auto compaction
  - SKIPPING: data_ultimo_endosso, corretor_id, corretor_data_credenciamento, cliente_id depois da 32ª coluna, sem estatística: se forem filtro ou junção, liste-as em delta.dataSkippingStatsColumns
- **`gold.bridge_apolice_cobertura`**
  - BROADCAST: 3.39 MB: cabe no broadcast automático no join com a fato (até 10 MB)
- **`gold.dim_apolice`**
  - BROADCAST: 3.29 MB: cabe no broadcast automático no join com a fato (até 10 MB)
- **`gold.dim_apolice_versao`**
  - BROADCAST: 4.81 MB: cabe no broadcast automático no join com a fato (até 10 MB)
- **`gold.dim_cliente`**
  - BROADCAST: 7.82 MB: cabe no broadcast automático no join com a fato (até 10 MB)
- **`gold.dim_cliente_versao`**
  - BROADCAST: 2.15 MB: cabe no broadcast automático no join com a fato (até 10 MB)
- **`gold.dim_cobertura`**
  - BROADCAST: 0.00 MB: cabe no broadcast automático no join com a fato (até 10 MB)
- **`gold.dim_corretor`**
  - BROADCAST: 0.07 MB: cabe no broadcast automático no join com a fato (até 10 MB)
- **`gold.dim_data`**
  - BROADCAST: 0.01 MB: cabe no broadcast automático no join com a fato (até 10 MB)
- **`gold.dim_faixa_atraso`**
  - BROADCAST: 0.00 MB: cabe no broadcast automático no join com a fato (até 10 MB)
- **`gold.dim_forma_pagamento`**
  - BROADCAST: 0.00 MB: cabe no broadcast automático no join com a fato (até 10 MB)
- **`gold.dim_motivo_pendencia`**
  - BROADCAST: 0.00 MB: cabe no broadcast automático no join com a fato (até 10 MB)
- **`gold.dim_periodicidade`**
  - BROADCAST: 0.00 MB: cabe no broadcast automático no join com a fato (até 10 MB)
- **`gold.dim_ponto_venda`**
  - BROADCAST: 0.02 MB: cabe no broadcast automático no join com a fato (até 10 MB)
- **`gold.dim_produto`**
  - BROADCAST: 0.00 MB: cabe no broadcast automático no join com a fato (até 10 MB)
- **`gold.dim_status_cobranca`**
  - BROADCAST: 0.00 MB: cabe no broadcast automático no join com a fato (até 10 MB)

## Como ler

- **Tamanho e arquivos** vêm do `DESCRIBE DETAIL`; **leituras** de `system.access.table_lineage`; a otimização
  preditiva de `system.storage.predictive_optimization_operations_history`.
- **Otimização preditiva:** quando ela já faz `DATA_SKIPPING_COLUMN_SELECTION` numa tabela, a recomendação
  SKIPPING não aparece: a plataforma escolhe as colunas de estatística sozinha.
- **Leituras "não lida"** quer dizer que a consulta de linhagem falhou, não que ninguém leu (L53).
- **Candidatas a filtro** são as colunas de data e as que terminam em `_id` ou `_sk`. É uma heurística: a
  escolha final das chaves de clustering é do dono da tabela, ou do `CLUSTER BY AUTO`.

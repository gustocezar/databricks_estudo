# Análise física das origens · 06/12/2026

> Gerado por `governanca/analisar_origens.py analisar` (só leitura). Não edite: rode de novo. As regras de cada
> código estão no início do script. Nada foi aplicado: a base de origem é só leitura (R1 do spec), e as
> recomendações dela vão para o dono.

**Alvos:** `origem_a`, `origem_b`, `origem_c`, `origem_d` · **Tabelas:** 4 · **Recomendações:** nenhuma

| Tabela | Tipo | Tamanho | Arquivos | Média por arquivo | Partição | Clustering | Leituras (30 dias) | Recomendações |
|---|---|---|---|---|---|---|---|---|
| `origem_d` | managed | 2.7 MB | 16 | 0.2 MB | — | — | 6 | — |
| `origem_c` | managed | 2.5 MB | 2 | 1.2 MB | — | — | 6 | — |
| `origem_b` | managed | 0.6 MB | 8 | 0.1 MB | — | — | 7 | — |
| `origem_a` | managed | 0.5 MB | 16 | 0.0 MB | — | — | 5 | — |

## Recomendações por tabela

Nenhuma tabela pede mudança de layout.

## Como ler

- **Tamanho e arquivos** vêm do `DESCRIBE DETAIL`; **leituras** de `system.access.table_lineage`; a otimização
  preditiva de `system.storage.predictive_optimization_operations_history`.
- **Otimização preditiva:** quando ela já faz `DATA_SKIPPING_COLUMN_SELECTION` numa tabela, a recomendação
  SKIPPING não aparece: a plataforma escolhe as colunas de estatística sozinha.
- **Leituras "não lida"** quer dizer que a consulta de linhagem falhou, não que ninguém leu (L53).
- **Candidatas a filtro** são as colunas de data e as que terminam em `_id` ou `_sk`. É uma heurística: a
  escolha final das chaves de clustering é do dono da tabela, ou do `CLUSTER BY AUTO`.

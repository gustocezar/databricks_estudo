# Modelo de dados do pos_venda

> Gerado por `governanca/modelo_dados.py` (Unity Catalog: colunas, PK, FK e linhagem entre as tabelas que existem, pela tabela de sistema ou pela API). Não edite.
> Cada base tem o seu modelo de entidade e relacionamento, a lista de entidades com chave e a linhagem.

## Bases

| Base | Schemas | Papel | Entidades | Com chave | Relacionamentos |
|---|---|---|---|---|---|
| [origem](origem.md) | landing, fonte | principal | 2 | 2 | 1 |
| [bronze](bronze.md) | bronze | principal | 1 | 1 | 1 |
| [silver](silver.md) | silver | principal | 4 | 4 | 4 |
| [gold](gold.md) | gold | principal | 25 | 25 | 77 |
| [ontologia](ontologia.md) | ontologia | principal | 22 | 13 | 8 |
| [regras](regras.md) | regras | principal | 8 | 8 | 6 |
| [dq](dq.md) | dq | principal | 18 | 13 | 7 |
| [bi](bi.md) | bi | principal | 8 | 5 | 12 |
| [dqx_codigo](dqx_codigo.md) | dqx_codigo | apoio | 4 | 3 | 1 |
| [conformidade](conformidade.md) | conformidade | apoio | 23 | 15 | 10 |
| [finops](finops.md) | finops | apoio | 32 | 11 | 6 |
| [sustentacao](sustentacao.md) | sustentacao | apoio | 14 | 13 | 9 |
| [qualidade_central](qualidade_central.md) | qualidade_central | apoio | 9 | 0 | 0 |
| [tuning](tuning.md) | tuning | apoio | 4 | 3 | 0 |
| [legado](legado.md) | bronze_sql, silver_sql, gold_sql, bronze_ldp, silver_ldp, gold_ldp | legado | 32 | 26 | 26 |

## Linhagem entre as bases

Número de ligações de tabela para tabela, de uma base para outra.

```mermaid
flowchart LR
  bronze -->|3| dq
  bronze -->|3| dqx_codigo
  bronze -->|1| gold
  bronze -->|3| qualidade_central
  bronze -->|1| regras
  bronze -->|2| silver
  bronze -->|2| sustentacao
  dqx_codigo -->|2| regras
  finops -->|2| conformidade
  finops -->|1| qualidade_central
  finops -->|2| sustentacao
  gold -->|4| bi
  gold -->|5| dq
  gold -->|25| ontologia
  gold -->|5| qualidade_central
  gold -->|2| sustentacao
  ontologia -->|4| bi
  origem -->|1| bronze
  origem -->|2| legado
  qualidade_central -->|1| dq
  regras -->|1| dq
  regras -->|4| qualidade_central
  silver -->|6| dq
  silver -->|16| gold
  silver -->|3| ontologia
  silver -->|3| qualidade_central
  silver -->|1| regras
```

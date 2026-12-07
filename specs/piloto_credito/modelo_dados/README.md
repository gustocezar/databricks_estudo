# Modelo de dados do piloto_credito

> Gerado por `governanca/modelo_dados.py` (Unity Catalog: colunas, PK, FK e linhagem entre as tabelas que existem, pela tabela de sistema ou pela API). Não edite.
> Cada base tem o seu modelo de entidade e relacionamento, a lista de entidades com chave e a linhagem.

## Bases

| Base | Schemas | Papel | Entidades | Com chave | Relacionamentos |
|---|---|---|---|---|---|
| [silver](silver.md) | silver | principal | 4 | 4 | 3 |
| [gold](gold.md) | gold | principal | 5 | 5 | 8 |
| [dq](dq.md) | dq | principal | 7 | 3 | 2 |
| [regras](regras.md) | regras | principal | 8 | 8 | 1 |
| [ontologia](ontologia.md) | ontologia | principal | 14 | 2 | 6 |

## Linhagem entre as bases

Número de ligações de tabela para tabela, de uma base para outra.

```mermaid
flowchart LR
  dq -->|2| ontologia
  dq -->|2| regras
  gold -->|8| ontologia
  regras -->|2| ontologia
  silver -->|7| gold
```

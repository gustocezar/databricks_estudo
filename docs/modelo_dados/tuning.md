# Base tuning · modelo de entidade e relacionamento

> Gerado por `governanca/modelo_dados.py` a partir do Unity Catalog. Não edite: rode `python3 governanca/modelo_dados.py gerar`.
> Schemas: `pos_venda.tuning` · papel: **apoio**.

Tuning das tabelas largas: colunas fora da janela de estatística, o uso medido e as recomendações ao dono (P47).

## Diagrama

Chave: `PK` (declarada no Unity Catalog ou lógica, ver a tabela abaixo) e `FK` (coluna que aponta para outra entidade).
Relacionamentos com outras bases aparecem com o nome completo da entidade (`schema__tabela`).

```mermaid
erDiagram
  tuning__colunas {
    date coleta PK
    string base PK
    string tabela PK
    string coluna PK
    int posicao
    boolean na_janela
    string mais_6_colunas "veja a Wiki"
  }
  tuning__publicacoes {
    date coleta
    string base
    int tabelas
    int colunas
    int recomendacoes
  }
  tuning__recomendacoes {
    date coleta PK
    string base PK
    string tabela PK
    string regra PK
    string prioridade
    string acao
    string mais_2_colunas "veja a Wiki"
  }
  tuning__tabelas {
    date coleta PK
    string base PK
    string tabela PK
    string tipo
    string regime
    int colunas
    string mais_10_colunas "veja a Wiki"
  }
```

## Entidades

| Entidade | Tipo | Chave | Colunas | Descrição |
|---|---|---|---|---|
| `tuning.colunas` | managed | `coleta`, `base`, `tabela`, `coluna` (lógica) | 12 | Colunas das tabelas largas: posição, se tem estatística e uso em filtro, junção e agrupamento, por coleta (P47). |
| `tuning.publicacoes` | managed | sem chave declarada | 5 | Coletas publicadas por inteiro, com as linhas gravadas em cada tabela. O painel só mostra a última coleta daqui cujas contagens batem com as 3 tabelas (N68, P47 |
| `tuning.recomendacoes` | managed | `coleta`, `base`, `tabela`, `regra` (lógica) | 8 | Recomendações de tuning por tabela, para o dono decidir (P47). O SQL sugerido fica no repositório ou na pasta local. |
| `tuning.tabelas` | managed | `coleta`, `base`, `tabela` (lógica) | 16 | Tabelas largas: janela de estatística do Delta, colunas fora dela e poda das consultas, por coleta (P47). |

## Relacionamentos

Sem relacionamento entre entidades: cada objeto é uma visão independente sobre outras bases (veja a linhagem).

## Linhagem (Unity Catalog, últimos 90 dias)

| Entidade | Vem de | Alimenta |
|---|---|---|
| `tuning.colunas` | — | — |
| `tuning.publicacoes` | — | — |
| `tuning.recomendacoes` | — | — |
| `tuning.tabelas` | — | — |

# Tuning e performance · pos_venda

> Gerado por `tuning/tuning.py` em 2026-12-03 (P47). Não edite à mão: rode o comando de novo.

O Delta só guarda estatística (mínimo, máximo e nulos por arquivo) das primeiras 32 colunas, ou das colunas listadas em `delta.dataSkippingStatsColumns`. Filtro ou junção numa coluna fora dessa janela não poda arquivo. A otimização preditiva, nas tabelas gerenciadas, pode pôr estatística em coluna depois da 32ª que aparece em filtro (`DATA_SKIPPING_COLUMN_SELECTION`).

## Resumo

- Alvos: `pos_venda.fonte`, `pos_venda.landing`, `pos_venda.bronze`
- Tabelas lidas: **3**; com coluna fora da janela: **3**; colunas fora: **166**
- Chaves de clustering sem estatística: **0**
- Uso medido: **não** (rode `uso --executar` com o sim do dono)
- Recomendações: a_medir **3**

## Tabelas com coluna fora da janela

| Tabela | Tipo | Regime | Colunas | Janela | Fora | Chaves sem estatística | Clustering |
|---|---|---|---:|---:|---:|---|---|
| `pos_venda.bronze.pagamentos_pendentes_eventos` | MANAGED | fixa + otimização preditiva | 97 | 32 | 65 | — | AUTO |
| `pos_venda.landing.pagamentos_pendentes_one_table` | MANAGED | fixa + otimização preditiva | 91 | 32 | 59 | — | AUTO |
| `pos_venda.fonte.apolices` | MANAGED | fixa + otimização preditiva | 74 | 32 | 42 | — | AUTO |

## Recomendações

Para o dono de cada tabela decidir: a origem é só leitura para este projeto (R1). O SQL com os nomes fica em `recomendacoes.sql`, na pasta de trabalho (`specs/.local/tuning/<apelido>/` numa base real).

| Prioridade | Tabela | Regra | Ação | Colunas |
|---|---|---|---|---|
| a_medir | `pos_venda.bronze.pagamentos_pendentes_eventos` | T0 medir antes de mexer | medir o uso (comando uso) antes de mexer | `data_ultimo_endosso`, `corretor_id`, `corretor_data_credenciamento`, `cliente_id`, `cliente_data_nascimento`, `cliente_rg_data_emissao` … |
| a_medir | `pos_venda.fonte.apolices` | T0 medir antes de mexer | medir o uso (comando uso) antes de mexer | `corretor_id`, `corretor_data_credenciamento`, `cliente_id`, `cliente_data_nascimento`, `cliente_rg_data_emissao`, `cliente_data_cadastro` … |
| a_medir | `pos_venda.landing.pagamentos_pendentes_one_table` | T0 medir antes de mexer | medir o uso (comando uso) antes de mexer | `data_ultimo_endosso`, `corretor_id`, `corretor_data_credenciamento`, `cliente_id`, `cliente_data_nascimento`, `cliente_rg_data_emissao` … |

## Limites

- O uso é lido do texto das consultas (`system.query.history`: warehouses SQL e serverless; notebooks em cluster clássico ficam de fora). É heurística: coluna de nome comum a duas tabelas da mesma consulta conta para as duas, e o nome da tabela precisa vir com o schema (`schema.tabela`); só o nome solto não conta.
- Arquivos lidos e podados são os da consulta inteira, não só da tabela.
- Struct antes da 32ª coluna: a documentação não diz se cada campo conta como coluna (a confirmar).
- Estatística em mais colunas deixa a escrita um pouco mais cara; a lista sugerida é a conservadora (mantém o que já tinha estatística e acrescenta as usadas).
- Mudar a propriedade não recalcula os arquivos antigos: o SQL sugerido traz o `ANALYZE ... COMPUTE DELTA STATISTICS`, que gasta cota.

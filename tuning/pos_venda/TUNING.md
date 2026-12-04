# Tuning e performance · pos_venda

> Gerado por `tuning/tuning.py` em 2026-12-03 (P47). Não edite à mão: rode o comando de novo.

O Delta só guarda estatística (mínimo, máximo e nulos por arquivo) das primeiras 32 colunas, ou das colunas listadas em `delta.dataSkippingStatsColumns`. Filtro ou junção numa coluna fora dessa janela não poda arquivo. A otimização preditiva, nas tabelas gerenciadas, pode pôr estatística em coluna depois da 32ª que aparece em filtro (`DATA_SKIPPING_COLUMN_SELECTION`).

## Resumo

- Alvos: `pos_venda.fonte`, `pos_venda.landing`, `pos_venda.bronze`
- Tabelas lidas: **3**; com coluna fora da janela: **3**; colunas fora: **166**
- Chaves de clustering sem estatística: **0**
- Uso medido: **sim, 30 dias até 2026-12-04**
- Recomendações: alta **2**, media **1**

## Tabelas com coluna fora da janela

| Tabela | Tipo | Regime | Colunas | Janela | Fora | Chaves sem estatística | Clustering |
|---|---|---|---:|---:|---:|---|---|
| `pos_venda.bronze.pagamentos_pendentes_eventos` | MANAGED | fixa + otimização preditiva | 97 | 32 | 65 | — | AUTO |
| `pos_venda.landing.pagamentos_pendentes_one_table` | MANAGED | fixa + otimização preditiva | 91 | 32 | 59 | — | AUTO |
| `pos_venda.fonte.apolices` | MANAGED | fixa + otimização preditiva | 74 | 32 | 42 | — | AUTO |

## Uso medido

| Tabela | Consultas que filtram fora da janela | Poda nelas | p95 nelas (s) | Demais consultas | Poda nas demais |
|---|---:|---:|---:|---:|---:|
| `pos_venda.bronze.pagamentos_pendentes_eventos` | 9 | 2.8 | 24.71 | 66 | 6.5 |
| `pos_venda.fonte.apolices` | 23 | 0.0 | 15.47 | 10 | 37.0 |
| `pos_venda.landing.pagamentos_pendentes_one_table` | 1 | 0.0 | 7.44 | 15 | 12.5 |

Colunas fora da janela mais usadas (pontuação: filtro e junção 4, agrupamento 2, menção 1):

| Tabela | Coluna | Posição | Filtro | Junção | Agrupamento | Menções | Pontuação |
|---|---|---:|---:|---:|---:|---:|---:|
| `pos_venda.fonte.apolices` | `p_inadimplencia` | 74ª | 23 | 0 | 0 | 25 | 117 |
| `pos_venda.fonte.apolices` | `cliente_id` | 46ª | 23 | 0 | 0 | 24 | 116 |
| `pos_venda.fonte.apolices` | `dia_vencimento` | 71ª | 23 | 0 | 0 | 24 | 116 |
| `pos_venda.fonte.apolices` | `data_primeira_parcela` | 72ª | 23 | 0 | 0 | 24 | 116 |
| `pos_venda.fonte.apolices` | `ponto_venda_tipo` | 33ª | 23 | 0 | 0 | 23 | 115 |
| `pos_venda.fonte.apolices` | `ponto_venda_cidade` | 34ª | 23 | 0 | 0 | 23 | 115 |
| `pos_venda.fonte.apolices` | `ponto_venda_uf` | 35ª | 23 | 0 | 0 | 23 | 115 |
| `pos_venda.fonte.apolices` | `ponto_venda_regional` | 36ª | 23 | 0 | 0 | 23 | 115 |
| `pos_venda.fonte.apolices` | `corretor_id` | 37ª | 23 | 0 | 0 | 23 | 115 |
| `pos_venda.fonte.apolices` | `corretor_nome` | 38ª | 23 | 0 | 0 | 23 | 115 |
| `pos_venda.fonte.apolices` | `corretor_tipo_pessoa` | 39ª | 23 | 0 | 0 | 23 | 115 |
| `pos_venda.fonte.apolices` | `corretor_documento` | 40ª | 23 | 0 | 0 | 23 | 115 |
| `pos_venda.fonte.apolices` | `corretor_registro_susep` | 41ª | 23 | 0 | 0 | 23 | 115 |
| `pos_venda.fonte.apolices` | `corretor_regional` | 42ª | 23 | 0 | 0 | 23 | 115 |
| `pos_venda.fonte.apolices` | `corretor_comissao_pct` | 43ª | 23 | 0 | 0 | 23 | 115 |

## Recomendações

Para o dono de cada tabela decidir: a origem é só leitura para este projeto (R1). O SQL com os nomes fica em `recomendacoes.sql`, na pasta de trabalho (`specs/.local/tuning/<apelido>/` numa base real).

| Prioridade | Tabela | Regra | Ação | Colunas |
|---|---|---|---|---|
| alta | `pos_venda.bronze.pagamentos_pendentes_eventos` | T2 conferir a otimização preditiva | conferir se a otimização preditiva já escolheu as colunas; se não, fixar a lista | `_ingestao_ts`, `tipo_evento`, `cliente_cpf` |
| alta | `pos_venda.fonte.apolices` | T2 conferir a otimização preditiva | conferir se a otimização preditiva já escolheu as colunas; se não, fixar a lista | `p_inadimplencia`, `cliente_id`, `dia_vencimento`, `data_primeira_parcela`, `ponto_venda_tipo`, `ponto_venda_cidade` … |
| media | `pos_venda.landing.pagamentos_pendentes_one_table` | T2 conferir a otimização preditiva | conferir se a otimização preditiva já escolheu as colunas; se não, fixar a lista | `qtd_endossos` |

## Limites

- O uso é lido do texto das consultas (`system.query.history`: warehouses SQL e serverless; notebooks em cluster clássico ficam de fora). É heurística: coluna de nome comum a duas tabelas da mesma consulta conta para as duas, e o nome da tabela precisa vir com o schema (`schema.tabela`); só o nome solto não conta.
- Arquivos lidos e podados são os da consulta inteira, não só da tabela.
- Struct antes da 32ª coluna: a documentação não diz se cada campo conta como coluna (a confirmar).
- Estatística em mais colunas deixa a escrita um pouco mais cara; a lista sugerida é a conservadora (mantém o que já tinha estatística e acrescenta as usadas).
- Mudar a propriedade não recalcula os arquivos antigos: o SQL sugerido traz o `ANALYZE ... COMPUTE DELTA STATISTICS`, que gasta cota.

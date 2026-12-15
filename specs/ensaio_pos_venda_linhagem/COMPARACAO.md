# Comparação: modelo existente x modelo novo do framework

> Gerado por `governanca/linhagem_base.py comparar` em 2026-12-14. Estrutura pela API; paridade por SQL só com agregados (linhas, chaves distintas e somas), que roda no warehouse com `--executar`. Fato com data no grão compara por dia, porque saldo não se soma entre datas (P07).

Novo: `pos_venda.gold_sql` · existente restrito a `pos_venda.gold`

## Pares

| Existente | Novo | Papel | Colunas em comum | Só no existente | Só no novo | Tipo diferente | PK (exist. → novo) | FKs |
|---|---|---|---|---|---|---|---|---|
| `pos_venda.gold.dim_cliente` | `pos_venda.gold_sql.dim_cliente` | dimensao | 97% | 1 | 0 | 0 | cliente_sk → — | 0 → 0 |
| `pos_venda.gold.dim_apolice` | `pos_venda.gold_sql.dim_apolice` | dimensao | 96% | 1 | 0 | 0 | apolice_sk → — | 0 → 0 |
| `pos_venda.gold.dim_corretor` | `pos_venda.gold_sql.dim_corretor` | dimensao | 91% | 1 | 0 | 0 | corretor_sk → — | 0 → 0 |
| `pos_venda.gold.dim_ponto_venda` | `pos_venda.gold_sql.dim_ponto_venda` | dimensao | 89% | 1 | 0 | 0 | ponto_venda_sk → — | 0 → 0 |
| `pos_venda.gold.dim_produto` | `pos_venda.gold_sql.dim_produto` | dimensao | 88% | 1 | 0 | 0 | produto_sk → — | 0 → 0 |
| `pos_venda.gold.dim_faixa_atraso` | `pos_venda.gold_sql.dim_faixa_atraso` | dimensao | 86% | 1 | 0 | 0 | faixa_atraso_sk → — | 0 → 0 |
| `pos_venda.gold.bridge_apolice_cobertura` | `pos_venda.gold_sql.bridge_apolice_cobertura` | ponte | 80% | 1 | 0 | 0 | apolice_sk, cobertura_sk, papel_cobertura → — | 0 → 0 |
| `pos_venda.gold.dim_cobertura` | `pos_venda.gold_sql.dim_cobertura` | dimensao | 80% | 1 | 0 | 0 | cobertura_sk → — | 0 → 0 |
| `pos_venda.gold.dim_periodicidade` | `pos_venda.gold_sql.dim_periodicidade` | dimensao | 80% | 1 | 0 | 0 | periodicidade_sk → — | 0 → 0 |
| `pos_venda.gold.dim_forma_pagamento` | `pos_venda.gold_sql.dim_forma_pagamento` | dimensao | 75% | 1 | 0 | 0 | forma_pagamento_sk → — | 0 → 0 |
| `pos_venda.gold.dim_motivo_pendencia` | `pos_venda.gold_sql.dim_motivo_pendencia` | dimensao | 75% | 1 | 0 | 0 | motivo_pendencia_sk → — | 0 → 0 |
| `pos_venda.gold.fact_pagamento_pendente_snapshot` | `pos_venda.gold_sql.fact_pagamento_pendente` | fato | 71% | 7 | 3 | 0 | data_referencia_sk, pendencia_id → — | 17 → 0 |
| `pos_venda.gold.dim_status_cobranca` | `pos_venda.gold_sql.dim_status_cobranca` | dimensao | 67% | 2 | 0 | 0 | status_cobranca_sk → — | 0 → 0 |
| `pos_venda.gold.dim_data` | `pos_venda.gold_sql.dim_data` | dimensao | 64% | 8 | 0 | 0 | data_sk → — | 0 → 0 |

## Paridade dos números

- `pos_venda.gold.dim_cliente` x `pos_venda.gold_sql.dim_cliente`: iguais nenhum; diferentes linhas.
- `pos_venda.gold.dim_apolice` x `pos_venda.gold_sql.dim_apolice`: iguais nenhum; diferentes linhas, soma_capital_segurado_total, soma_valor_premio_periodico.
- `pos_venda.gold.dim_corretor` x `pos_venda.gold_sql.dim_corretor`: iguais nenhum; diferentes linhas.
- `pos_venda.gold.dim_ponto_venda` x `pos_venda.gold_sql.dim_ponto_venda`: iguais nenhum; diferentes linhas.
- `pos_venda.gold.dim_produto` x `pos_venda.gold_sql.dim_produto`: iguais nenhum; diferentes linhas.
- `pos_venda.gold.dim_faixa_atraso` x `pos_venda.gold_sql.dim_faixa_atraso`: iguais linhas; diferentes nenhum.
- `pos_venda.gold.bridge_apolice_cobertura` x `pos_venda.gold_sql.bridge_apolice_cobertura`: iguais nenhum; diferentes linhas.
- `pos_venda.gold.dim_cobertura` x `pos_venda.gold_sql.dim_cobertura`: iguais linhas; diferentes nenhum.
- `pos_venda.gold.dim_periodicidade` x `pos_venda.gold_sql.dim_periodicidade`: iguais linhas; diferentes nenhum.
- `pos_venda.gold.dim_forma_pagamento` x `pos_venda.gold_sql.dim_forma_pagamento`: iguais linhas; diferentes nenhum.
- `pos_venda.gold.dim_motivo_pendencia` x `pos_venda.gold_sql.dim_motivo_pendencia`: iguais linhas; diferentes nenhum.
- `pos_venda.gold.fact_pagamento_pendente_snapshot` x `pos_venda.gold_sql.fact_pagamento_pendente`, por dia: 1 dias em comum, 1 divergentes (20261118), 241 só no existente e 0 só no novo; diferentes em algum dia: linhas, soma_valor_juros, soma_valor_multa, soma_valor_parcela, soma_valor_total_pendente; último dia em comum 20261118: existente {'linhas': '212877', 'soma_valor_juros': '660406.56', 'soma_valor_multa': '516645.50', 'soma_valor_parcela': '25831637.80', 'soma_valor_total_pendente': '27008689.86'}, novo {'linhas': '497500', 'soma_valor_juros': '1540938.58', 'soma_valor_multa': '1496603.81', 'soma_valor_parcela': '74828865.85', 'soma_valor_total_pendente': '77866408.24'}.
- `pos_venda.gold.dim_status_cobranca` x `pos_venda.gold_sql.dim_status_cobranca`: iguais nenhum; diferentes linhas.
- `pos_venda.gold.dim_data` x `pos_venda.gold_sql.dim_data`: iguais linhas; diferentes nenhum.

## Sem par

- existentes: `pos_venda.gold.dim_apolice_versao`, `pos_venda.gold.dim_cliente_versao`, `pos_venda.gold.fact_baixa`, `pos_venda.gold.fact_ciclo_pendencia`, `pos_venda.gold.fact_fechamento_mensal`, `pos_venda.gold.fact_movimento_financeiro`
- novos: nenhum

Fora da linhagem desta base, mas no schema existente (vêm de outra fonte): `pos_venda.gold.dim_cobertura`, `pos_venda.gold.dim_data`, `pos_venda.gold.dim_faixa_atraso`, `pos_venda.gold.dim_forma_pagamento`, `pos_venda.gold.dim_motivo_pendencia`, `pos_venda.gold.dim_periodicidade`, `pos_venda.gold.dim_status_cobranca`, `pos_venda.gold.fact_ciclo_pendencia`, `pos_venda.gold.fact_fechamento_mensal`, `pos_venda.gold.fact_movimento_financeiro`. Rode `verificar` com essas fontes também, para o assessment enxergá-las.

## Genie

- Pós-venda · Diretor financeiro (visão executiva): 16 pergunta(s) de avaliação.
- Pós-venda · Analista financeiro (cobrança e recuperação): 14 pergunta(s) de avaliação.
- DQX Studio — DQ Results: 38 pergunta(s) de avaliação.

Use as perguntas de avaliação do espaço existente como régua comum: rode as mesmas perguntas no espaço novo (`governanca/genie.py avaliar`, que compara linhas inteiras) e compare o acerto dos dois. Sem perguntas de avaliação no existente, escreva-as com o dono antes (P21, P24).

Diferença não é erro por si: decida com o dono, par a par, qual lado está certo e registre em D-007.

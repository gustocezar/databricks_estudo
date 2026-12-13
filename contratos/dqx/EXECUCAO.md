# Execução das checagens do contrato pelo DQX (N90)

> GERADO por `contratos/dqx_contrato.py executar` (uma execução avulsa no workspace, sem gravar tabela). Só contagens, sem dado de linha.

- Execução: run 804883815043787 em 2026-12-13, DQX 0.17.2, 143 checagens; validação das checagens: 0 erro(s).
- A fato snapshot foi avaliada na última foto (data_referencia_sk = 20270114).

## Por tabela

| Tabela | Linhas | Checagens | Reprovadas (soma) | Checagens com reprovação |
|---|---|---|---|---|
| `bridge_apolice_cobertura` | 427221 | 9 | 0 | nenhuma |
| `dim_apolice` | 161249 | 5 | 0 | nenhuma |
| `dim_apolice_versao` | 162232 | 5 | 0 | nenhuma |
| `dim_cliente` | 108055 | 8 | 0 | nenhuma |
| `dim_cliente_versao` | 113267 | 6 | 0 | nenhuma |
| `dim_cobertura` | 6 | 5 | 0 | nenhuma |
| `dim_corretor` | 2509 | 5 | 0 | nenhuma |
| `dim_data` | 5844 | 5 | 0 | nenhuma |
| `dim_faixa_atraso` | 7 | 5 | 0 | nenhuma |
| `dim_forma_pagamento` | 4 | 6 | 0 | nenhuma |
| `dim_motivo_pendencia` | 10 | 5 | 0 | nenhuma |
| `dim_periodicidade` | 4 | 6 | 0 | nenhuma |
| `dim_ponto_venda` | 1163 | 6 | 0 | nenhuma |
| `dim_produto` | 15 | 5 | 0 | nenhuma |
| `dim_status_cobranca` | 7 | 7 | 0 | nenhuma |
| `fact_baixa` | 393500 | 7 | 0 | nenhuma |
| `fact_ciclo_pendencia` | 665319 | 14 | 0 | nenhuma |
| `fact_fechamento_mensal` | 296 | 15 | 0 | nenhuma |
| `fact_movimento_financeiro` | 393533 | 10 | 0 | nenhuma |
| `fact_pagamento_pendente_snapshot` | 271791 | 9 | 0 | nenhuma |

## DQX × contagem direta nas promessas que vêm do catálogo

Checagem agregada (`is_aggr_*`, `sql_query`) marca todas as linhas da tabela quando reprova; a linha a linha marca só as ruins. A coluna "esperado no DQX" já leva isso em conta.

| Tabela | Coluna | Promessa | Função do DQX | DQX | Direta (linhas ruins) | Esperado no DQX | Bate |
|---|---|---|---|---|---|---|---|
| `dim_cliente` | `cliente_idade` | minimo | `is_aggr_not_less_than` | 0 | 0 | 0 | sim |
| `dim_cliente` | `cliente_email` | nulo_ate | `sql_query` | 0 | 3397 | 0 | sim |
| `dim_cliente` | `cliente_uf` | dominio | `is_in_list` | 0 | 0 | 0 | sim |
| `dim_cliente_versao` | `cliente_uf` | dominio | `is_in_list` | 0 | 0 | 0 | sim |
| `dim_forma_pagamento` | `forma_pagamento` | sem_nulo | `is_not_null` | 0 | 0 | 0 | sim |
| `dim_periodicidade` | `periodicidade_pagamento` | dominio | `is_in_list` | 0 | 0 | 0 | sim |
| `dim_ponto_venda` | `ponto_venda_codigo` | nulo_ate | `is_aggr_not_greater_than` | 0 | 1 | 0 | sim |
| `dim_status_cobranca` | `status_cobranca` | sem_nulo | `is_not_null` | 0 | 0 | 0 | sim |
| `dim_status_cobranca` | `status_cobranca` | dominio | `is_in_list` | 0 | 0 | 0 | sim |
| `fact_baixa` | `valor_parcela` | minimo | `sql_expression` | 0 | 0 | 0 | sim |
| `fact_baixa` | `valor_pago` | minimo | `sql_expression` | 0 | 0 | 0 | sim |
| `fact_baixa` | `valor_pago` | sem_nulo | `is_not_null` | 0 | 0 | 0 | sim |
| `fact_ciclo_pendencia` | `valor_parcela` | minimo | `sql_expression` | 0 | 0 | 0 | sim |
| `fact_ciclo_pendencia` | `valor_pago` | minimo | `sql_expression` | 0 | 0 | 0 | sim |
| `fact_pagamento_pendente_snapshot` | `valor_parcela` | minimo | `sql_expression` | 0 | 0 | 0 | sim |
| `fact_pagamento_pendente_snapshot` | `dias_atraso` | minimo | `is_aggr_not_less_than` | 0 | 0 | 0 | sim |

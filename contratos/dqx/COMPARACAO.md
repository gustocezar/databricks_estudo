# Contrato da gold × checagens do DQX × catálogo de regras (N90)

> GERADO por `contratos/dqx_contrato.py comparar`. Não edite: mude o contrato ou o catálogo e gere de novo.
> Checagens de `checks_contrato.yml`, geradas pelo DQX 0.17.2 (`generate_rules_from_contract`), sem rede. Nada foi aplicado no workspace.

## 1 · O que o contrato promete e o que o DQX gera

O contrato tem 20 tabelas e 196 promessas. O DQX gerou 143 checagens: 20 `has_valid_schema`, 1 `is_aggr_not_greater_than`, 2 `is_aggr_not_less_than`, 4 `is_in_list`, 71 `is_not_null`, 19 `is_unique`, 5 `sql_expression`, 21 `sql_query`.

| Promessa do contrato | Situação | Quantas |
|---|---|---|
| `duplicateValues` | gerada | 19 |
| `intervalo` | gerada | 7 |
| `invalidValues` | gerada | 4 |
| `nullValues` | gerada | 27 |
| `obrigatoria` | gerada | 46 |
| `rowCount` | gerada | 20 |
| `schema` | gerada | 20 |
| `sql` | fica na sonda | 52 |
| `text` | fica na sonda | 1 |

"Fica na sonda" é a promessa que o DQX desta versão não transforma em checagem (as regras `sql` e `text` do ODCS): ela continua conferida todo dia pela tarefa `contrato` da sonda (`conformidade/src/contrato_diario.py`). As relações (`relationships`) também ficam lá.

## 2 · O que o catálogo julga e se a coluna chega à gold

| Regra | Tipo | Dimensão | Colunas | Na gold | Situação | Promessa do contrato na coluna |
|---|---|---|---|---|---|---|
| `pendencia_id_nulo` v1 | erro | completude | `pendencia_id` | `pendencia_id` (4 tab.) | coluna na gold, com promessa no contrato | fact_baixa.pendencia_id (obrigatoria); fact_ciclo_pendencia.pendencia_id (nullValues); fact_ciclo_pendencia.pendencia_id (obrigatoria); fact_movimento_financeiro.pendencia_id (obrigatoria); fact_pagamento_pendente_snapshot.pendencia_id (nullValues); fact_pagamento_pendente_snapshot.pendencia_id (obrigatoria) |
| `tipo_evento_invalido` v2 | erro | validade | `tipo_evento` | — | só na entrada | — |
| `status_cobranca_invalido` v2 | erro | validade | `status_cobranca` | `status_cobranca` (1 tab.) | coluna na gold, com promessa no contrato | dim_status_cobranca.status_cobranca (invalidValues); dim_status_cobranca.status_cobranca (nullValues) |
| `valor_parcela_nao_positivo` v1 | erro | validade | `valor_parcela` | `valor_parcela` (4 tab.) | coluna na gold, com promessa no contrato | fact_baixa.valor_parcela (intervalo); fact_ciclo_pendencia.valor_parcela (intervalo); fact_pagamento_pendente_snapshot.valor_parcela (intervalo) |
| `valor_total_inconsistente` v1 | erro | consistencia | `valor_total_pendente`, `valor_parcela`, `valor_multa`, `valor_juros` | `valor_total_pendente` (2 tab.); `valor_parcela` (4 tab.); `valor_multa` (3 tab.); `valor_juros` (3 tab.) | coluna na gold, com promessa no contrato | fact_baixa.valor_parcela (intervalo); fact_ciclo_pendencia.valor_parcela (intervalo); fact_fechamento_mensal.valor_total_pendente (obrigatoria); fact_pagamento_pendente_snapshot.valor_parcela (intervalo) |
| `vencimento_nao_anterior_ao_evento` v1 | erro | consistencia | `data_vencimento`, `data_extracao` | — | só na entrada | — |
| `atraso_nao_confere_com_as_datas` v1 | erro | consistencia | `dias_atraso`, `data_extracao`, `data_vencimento` | `dias_atraso` (1 tab.) | coluna na gold, com promessa no contrato | fact_pagamento_pendente_snapshot.dias_atraso (intervalo) |
| `valores_fora_da_regra` v2 | erro | consistencia | `valor_multa`, `valor_multa_v2`, `valor_parcela`, `dias_atraso`, `valor_juros`, `valor_total_pendente`, `valor_total_pendente_v2` | `valor_multa` (3 tab.); `valor_parcela` (4 tab.); `dias_atraso` (1 tab.); `valor_juros` (3 tab.); `valor_total_pendente` (2 tab.) | coluna na gold, com promessa no contrato | fact_baixa.valor_parcela (intervalo); fact_ciclo_pendencia.valor_parcela (intervalo); fact_fechamento_mensal.valor_total_pendente (obrigatoria); fact_pagamento_pendente_snapshot.dias_atraso (intervalo); fact_pagamento_pendente_snapshot.valor_parcela (intervalo) |
| `baixa_sem_data_ou_valor_pago` v1 | erro | completude | `tipo_evento`, `data_baixa`, `valor_pago` | `valor_pago` (3 tab.) | coluna na gold, com promessa no contrato | fact_baixa.valor_pago (intervalo); fact_baixa.valor_pago (nullValues); fact_ciclo_pendencia.valor_pago (intervalo) |
| `uf_invalida` v1 | erro | validade | `cliente_uf` | `cliente_uf` (2 tab.) | coluna na gold, com promessa no contrato | dim_cliente.cliente_uf (invalidValues); dim_cliente_versao.cliente_uf (invalidValues) |
| `cliente_menor_de_idade` v1 | erro | validade | `cliente_idade` | `cliente_idade` (1 tab.) | coluna na gold, com promessa no contrato | dim_cliente.cliente_idade (intervalo) |
| `email_ausente` v2 | aviso | completude | `cliente_email` | `cliente_email` (1 tab.) | coluna na gold, com promessa no contrato | dim_cliente.cliente_email (nullValues) |
| `forma_pagamento_ausente` v1 | aviso | completude | `forma_pagamento` | `forma_pagamento` (1 tab.) | coluna na gold, com promessa no contrato | dim_forma_pagamento.forma_pagamento (nullValues) |
| `periodicidade_fora_do_dominio` v1 | aviso | validade | `periodicidade_pagamento` | `periodicidade_pagamento` (1 tab.) | coluna na gold, com promessa no contrato | dim_periodicidade.periodicidade_pagamento (invalidValues) |
| `evento_repetido` v1 | aviso | unicidade | `pendencia_id`, `tipo_evento`, `data_extracao` | `pendencia_id` (4 tab.) | coluna na gold, com promessa no contrato | fact_baixa.pendencia_id (obrigatoria); fact_ciclo_pendencia.pendencia_id (nullValues); fact_ciclo_pendencia.pendencia_id (obrigatoria); fact_movimento_financeiro.pendencia_id (obrigatoria); fact_pagamento_pendente_snapshot.pendencia_id (nullValues); fact_pagamento_pendente_snapshot.pendencia_id (obrigatoria) |
| `ponto_venda_sem_codigo` v1 | aviso | completude | `ponto_venda_codigo` | `ponto_venda_codigo` (1 tab.) | coluna na gold, com promessa no contrato | dim_ponto_venda.ponto_venda_codigo (nullValues) |
| `baixa_informada_no_prazo` v1 | aviso | tempestividade | `tipo_evento`, `data_extracao`, `data_baixa` | — | só na entrada | — |

Resumo: 14 coluna na gold, com promessa no contrato; 3 só na entrada.

## 3 · O que só o contrato promete

Promessas em colunas que nenhuma regra do catálogo julga, ou na tabela inteira: 19 `duplicateValues`, 20 `nullValues`, 41 `obrigatoria`, 20 `rowCount`, 20 `schema`, 52 `sql`, 1 `text`. São a forma da gold (schema, chave, obrigatória, relação, linhas e a coerência das versões), que o catálogo não cobre por desenho: ele julga o evento na entrada.

## 4 · Como ler

- **Coluna na gold, sem promessa no contrato:** a regra barra ou avisa na entrada, mas a gold não promete nada sobre a coluna. Candidata a uma promessa nova no contrato (por exemplo `logicalTypeOptions.minimum`, que o DQX transforma em checagem de intervalo), com o sim do dono.
- **Coluna na gold, com promessa no contrato:** os dois lados olham a mesma coluna, em camadas diferentes.
- **Só na entrada:** a coluna não chega à gold com esse nome (fica na bronze e na silver).
- O DQX 0.17.2 não lê `severity`: a promessa de aviso (`warning`) sai com a criticidade padrão (`error`) e a severidade fica em `user_metadata`. Ao aplicar, rebaixe essas para `warn`.
- As checagens `is_in_list` saem com os valores entre aspas simples. Na 0.17.2, o `is_in_list` já leu valor de texto como coluna (L88): confira numa execução antes de confiar nelas.
- Aplicar `checks_contrato.yml` pelo DQX, numa execução da trilha A, pede o sim do dono e gasta cota.

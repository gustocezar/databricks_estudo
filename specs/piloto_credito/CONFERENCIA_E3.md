# Conferência da E3 · piloto_credito

> GERADO por `dominios/piloto_credito/gerar_medalhao.py conferir`, com apelidos (R10). Critérios do SPEC § 6 (E3).

## balanço origem_a

Esperado: origem = silver + quarentena + duplicatas descartadas, e as descartadas = as esperadas.

| origem | quarentena | silver | duplicatas_esperadas | duplicatas_descartadas | soma |
|---|---|---|---|---|---|
| 30092 | 19 | 29981 | 92 | 92 | 30092 |

## balanço origem_b

Esperado: origem = silver + quarentena + duplicatas descartadas, e as descartadas = as esperadas.

| origem | quarentena | silver | duplicatas_esperadas | duplicatas_descartadas | soma |
|---|---|---|---|---|---|
| 50000 | 142 | 49858 | 0 | 0 | 50000 |

## balanço origem_c

Esperado: origem = silver + quarentena + duplicatas descartadas, e as descartadas = as esperadas.

| origem | quarentena | silver | duplicatas_esperadas | duplicatas_descartadas | soma |
|---|---|---|---|---|---|
| 601228 | 2702 | 597298 | 1228 | 1228 | 601228 |

## balanço origem_d

Esperado: origem = silver + quarentena + duplicatas descartadas, e as descartadas = as esperadas.

| origem | quarentena | silver | duplicatas_esperadas | duplicatas_descartadas | soma |
|---|---|---|---|---|---|
| 200196 | 100 | 199901 | 195 | 195 | 200196 |

## quarentena por regra

Esperado: cada regra de erro reprova o que a prova da T2.3 achou.

| origem | regra | linhas |
|---|---|---|
| origem_a | nascimento_no_futuro | 19 |
| origem_b | moeda_invalida | 94 |
| origem_b | valor_contratado_negativo | 48 |
| origem_c | atraso_negativo | 302 |
| origem_c | contrato_nulo | 642 |
| origem_c | saldo_inconsistente | 1758 |
| origem_d | pagamento_no_futuro | 100 |

## fato posição = silver na foto do dia

Esperado: nenhuma linha: cada foto da gold bate com a silver em linhas e saldo.

Nenhuma linha.

## fato pagamento = silver

Esperado: fato = silver em linhas e valor.

| fato | silver | valor_fato | valor_silver |
|---|---|---|---|
| 199901 | 199901 | 301488030.94 | 301488030.94 |

## chave única dim_cliente

Esperado: linhas = distintas e nulas = 0 (L100).

| linhas | distintas | nulas |
|---|---|---|
| 29982 | 29982 | 0 |

## chave única dim_contrato

Esperado: linhas = distintas e nulas = 0 (L100).

| linhas | distintas | nulas |
|---|---|---|
| 49859 | 49859 | 0 |

## chave única dim_data

Esperado: linhas = distintas e nulas = 0 (L100).

| linhas | distintas | nulas |
|---|---|---|
| 974 | 974 | 0 |

## chave única fact_posicao_parcela

Esperado: linhas = distintas e nulas = 0 (L100).

| linhas | distintas | nulas |
|---|---|---|
| 597298 | 597298 | 0 |

## chave única fact_pagamento

Esperado: linhas = distintas e nulas = 0 (L100).

| linhas | distintas | nulas |
|---|---|---|
| 199901 | 199901 | 0 |

## chaves declaradas na gold

Esperado: 5 PK com RELY (uma por tabela) e 7 FK sem RELY.

| tabela | tipo | chaves |
|---|---|---|
| dim_cliente | PRIMARY KEY | 1 |
| dim_contrato | PRIMARY KEY | 1 |
| dim_data | PRIMARY KEY | 1 |
| fact_pagamento | FOREIGN KEY | 3 |
| fact_pagamento | PRIMARY KEY | 1 |
| fact_posicao_parcela | FOREIGN KEY | 4 |
| fact_posicao_parcela | PRIMARY KEY | 1 |

## uma versão atual por cliente

Esperado: 0.

| clientes_com_mais_de_uma |
|---|
| 0 |

## membro não identificado nos fatos

Esperado: os -1 explicam os avisos de relação (contrato_inexistente, contrato_sem_cliente) e os cadastros barrados.

| fato | contrato_nao_identificado | cliente_nao_identificado | linhas |
|---|---|---|---|
| posicao | 3468 | 6121 | 597298 |
| pagamento | 569 | 1454 | 199901 |

## datas dos fatos na dim_data

Esperado: 0.

| sem_data |
|---|
| 0 |

## E4A · toda regra nas métricas da última execução

Esperado: 21 versões de 15 regras no total, inclusive as com zero.

| base | regras | com_zero | reprovadas |
|---|---|---|---|
| origem_a | 5 | 2 | 263 |
| origem_b | 4 | 1 | 347 |
| origem_c | 7 | 2 | 6928 |
| origem_d | 5 | 2 | 492 |

## E4A · erros do DQX = quarentena da barreira

Esperado: igual = true nas 4 bases.

| base | dqx | barreira | igual |
|---|---|---|---|
| origem_a | 19 | 19 | true |
| origem_b | 142 | 142 | true |
| origem_c | 2702 | 2702 | true |
| origem_d | 100 | 100 | true |

## E4A · reprovadas por regra de erro = barreira

Esperado: igual = true em toda regra de erro.

| base | regra | dqx | barreira | igual |
|---|---|---|---|---|
| origem_a | nascimento_no_futuro | 19 | 19 | true |
| origem_b | moeda_invalida | 94 | 94 | true |
| origem_b | valor_contratado_negativo | 48 | 48 | true |
| origem_c | atraso_negativo | 302 | 302 | true |
| origem_c | contrato_nulo | 642 | 642 | true |
| origem_c | saldo_inconsistente | 1758 | 1758 | true |
| origem_d | data_pagamento_invalida | 0 | 0 | true |
| origem_d | pagamento_negativo_sem_estorno | 0 | 0 | true |
| origem_d | pagamento_no_futuro | 100 | 100 | true |

## E4A · percentual que atende cada regra (base do painel, T4A.4)

Esperado: uma linha por regra; na unicidade, conta todas as linhas do grupo repetido.

| base | regra | criticidade | dimensao | linhas_avaliadas | reprovadas | pct_atende | pct_nao_atende |
|---|---|---|---|---|---|---|---|
| origem_a | cliente_duplicado | warn | unicidade | 30092 | 184 | 99.39 | 0.61 |
| origem_a | cliente_duplicado | warn | unicidade | 0 | 0 | None | None |
| origem_a | cpf_nulo | warn | completude | 30092 | 60 | 99.8 | 0.2 |
| origem_a | cpf_nulo | warn | completude | 0 | 0 | None | None |
| origem_a | nascimento_no_futuro | error | validade | 30092 | 19 | 99.94 | 0.06 |
| origem_b | contrato_sem_cliente | warn | consistencia | 50000 | 205 | 99.59 | 0.41 |
| origem_b | contrato_sem_cliente | warn | consistencia | 0 | 0 | None | None |
| origem_b | moeda_invalida | error | validade | 50000 | 94 | 99.81 | 0.19 |
| origem_b | valor_contratado_negativo | error | validade | 50000 | 48 | 99.9 | 0.1 |
| origem_c | atraso_negativo | error | validade | 601228 | 302 | 99.95 | 0.05 |
| origem_c | contrato_inexistente | warn | consistencia | 601228 | 1770 | 99.71 | 0.29 |
| origem_c | contrato_inexistente | warn | consistencia | 0 | 0 | None | None |
| origem_c | contrato_nulo | error | completude | 601228 | 642 | 99.89 | 0.11 |
| origem_c | posicao_duplicada | warn | unicidade | 601228 | 2456 | 99.59 | 0.41 |
| origem_c | posicao_duplicada | warn | unicidade | 0 | 0 | None | None |
| origem_c | saldo_inconsistente | error | consistencia | 601228 | 1758 | 99.71 | 0.29 |
| origem_d | data_pagamento_invalida | error | validade | 200196 | 0 | 100.0 | 0.0 |
| origem_d | pagamento_duplicado | warn | unicidade | 200096 | 390 | 99.81 | 0.19 |
| origem_d | pagamento_duplicado | warn | unicidade | 100 | 2 | 98.0 | 2.0 |
| origem_d | pagamento_negativo_sem_estorno | error | consistencia | 200196 | 0 | 100.0 | 0.0 |
| origem_d | pagamento_no_futuro | error | tempestividade | 200196 | 100 | 99.95 | 0.05 |

## T4.8 · catálogo no Unity Catalog = YAML

Esperado: 21 versões aprovadas (15 regras) nas 4 bases, como nos YAML de specs/piloto_credito/regras/.

| base | versoes | aprovadas | erros |
|---|---|---|---|
| origem_a | 5 | 5 | 1 |
| origem_b | 4 | 4 | 2 |
| origem_c | 7 | 7 | 3 |
| origem_d | 5 | 5 | 3 |

## T4.8 · uma versão aprovada por regra em cada dia da base

Esperado: dia_regra_fora = 0.

| dia_regra_fora |
|---|
| 0 |

## T4.8 · todo motivo da quarentena é regra de erro da mesma base

Esperado: motivos_fora = 0.

| motivos_fora |
|---|
| 0 |

## T4.8 · falhas da barreira na visão = quarentena (linha × regra), linhas avaliadas = origem

Esperado: igual = true nas 4 bases; linhas_visao = linhas da origem (balanço).

| base | visao | quarentena | linhas_visao | igual |
|---|---|---|---|---|
| origem_a | 19 | 19 | 30092 | true |
| origem_b | 142 | 142 | 50000 | true |
| origem_c | 2702 | 2702 | 601228 | true |
| origem_d | 100 | 100 | 200196 | true |

## T4.8 · fonte dqx na visão = métricas da última execução

Esperado: igual = true em toda regra, somando as versões (antes da tarefa dqx nova, visao = -1).

| base | regra | metricas | visao | igual |
|---|---|---|---|---|
| origem_a | cliente_duplicado | 184 | 184 | true |
| origem_a | cpf_nulo | 60 | 60 | true |
| origem_a | nascimento_no_futuro | 19 | 19 | true |
| origem_b | contrato_sem_cliente | 205 | 205 | true |
| origem_b | moeda_invalida | 94 | 94 | true |
| origem_b | valor_contratado_negativo | 48 | 48 | true |
| origem_c | atraso_negativo | 302 | 302 | true |
| origem_c | contrato_inexistente | 1770 | 1770 | true |
| origem_c | contrato_nulo | 642 | 642 | true |
| origem_c | posicao_duplicada | 2456 | 2456 | true |
| origem_c | saldo_inconsistente | 1758 | 1758 | true |
| origem_d | data_pagamento_invalida | 0 | 0 | true |
| origem_d | pagamento_duplicado | 392 | 392 | true |
| origem_d | pagamento_negativo_sem_estorno | 0 | 0 | true |
| origem_d | pagamento_no_futuro | 100 | 100 | true |

## T4.9 · triagem inicial e pauta do rito

Esperado: uma triagem por regra com falha até 06/12/2026; na pauta, só o que falha depois disso acima do limite.

| triagens_iniciais | pauta | regras_na_pauta |
|---|---|---|
| 12 | 3 | pagamento_no_futuro, pagamento_duplicado |

## T4.8 · versao_vigente e visões respondem

Esperado: cpf_nulo_hoje = 2 (limite de 1%, T4.9), em 01/01/2026 = 1; inexistente nulo; retroalimentação com as 15 regras.

| cpf_nulo_hoje | cpf_nulo_em_2026_01_01 | inexistente | semanas_a_triar | regras_na_retroalimentacao | mudancas | triagens |
|---|---|---|---|---|---|---|
| 2 | 1 | None | 3 | 15 | 6 | 12 |

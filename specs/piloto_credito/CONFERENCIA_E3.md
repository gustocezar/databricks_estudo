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

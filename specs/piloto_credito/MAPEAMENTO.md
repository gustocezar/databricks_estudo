# Mapeamento · piloto_credito

> Preenchido nas tarefas T2.1 a T2.3 (contrato: [SPEC](../aplicar-base-bruta/SPEC.md)). Cada conceito precisa de uma
> coluna, uma derivação ou "não se aplica".

## Conceitos

| Conceito | Coluna no pos_venda | Coluna nesta base | Derivação ou decisão | Prática |
|---|---|---|---|---|
| chave da pendência | `pendencia_id` | `contrato_id` + `numero_parcela` (`origem_c`) | chave da parcela; o grão da foto é (data_base, contrato_id), uma parcela em aberto por contrato por dia (G3) | P05 |
| data do evento ou da foto | `data_extracao` | `data_base` (`origem_c`); `data_pagamento` (`origem_d`) | `data_pagamento` é texto: converte dd/MM/yyyy e yyyy-MM-dd para DATE; o resto vai para a quarentena (G3) | P06 |
| tipo do evento | `tipo_evento` | não há na posição; `forma_pagamento` = `ESTORNO` em `origem_d` | `tipo_movimento` derivado: ESTORNO quando a forma é `ESTORNO`, senão PAGAMENTO (G3) | P06 |
| status | `status_cobranca` | `status` (`origem_c`) | EM_DIA, ATRASADO, RENEGOCIADO | P09 |
| número da apólice e da parcela | `numero_apolice`, `numero_parcela` | `contrato_id`, `numero_parcela` | o contrato faz o papel da apólice | P05 |
| vencimento | `data_vencimento` | `data_vencimento` (`origem_c`) | data futura é normal (parcela por vencer) | P09 |
| valor da parcela | `valor_parcela` | `valor_parcela` (`origem_b`); `valor_principal` + `valor_juros` (`origem_c`) | — | P20 |
| multa, juros e total | `valor_multa`, `valor_juros`, `valor_total_pendente` | `valor_multa`, `valor_juros`, `valor_saldo_devedor` (`origem_c`) | saldo = principal + juros + multa; fora disso, erro (G3) | P20 |
| atraso | `dias_atraso` | `dias_atraso` (`origem_c`) | negativo é erro (G3) | P20 |
| baixa | `data_baixa`, `valor_pago` | `data_pagamento`, `valor_pago` (`origem_d`) | `valor_pago` vira DECIMAL(18,2); negativo só com `tipo_movimento` = ESTORNO (G3) | P09 |
| forma de pagamento | `forma_pagamento` | `forma_pagamento` (`origem_d`) | sem o ESTORNO, que vira tipo do movimento | P05 |
| periodicidade | `periodicidade_pagamento` | — | não se aplica: parcela mensal | P05 |
| motivo da pendência | `motivo_pendencia` | — | não se aplica: a base não traz motivo | P05 |
| canal de venda | `canal_venda` | `canal` (`origem_b`) | — | P05 |
| produto | `produto_codigo`, `produto_nome` | `produto`, `taxa_mensal`, `prazo_meses` (`origem_b`) | produto como atributo do contrato | P05 |
| cliente | `cliente_id` | `cliente_id` (`origem_a`, `origem_b`) | a silver descarta a duplicata do cadastro; contrato sem cliente vai para o membro não identificado (L87) | P05, P17 |
| dado pessoal | `cliente_cpf`, `cliente_nome`, contatos, `cliente_uf`, nascimento | `cpf`, `nome`, `data_nascimento`, `uf` (`origem_a`) | tag `dado_pessoal`; a ontologia liga por chave substituta, nunca pelo CPF (perfil E) | P15, P17 |
| corretor e ponto de venda | `corretor_id`, `ponto_venda_codigo` | — | não se aplica | P05 |

## De-para de domínios

| Domínio | Valor na base | Variantes vistas no perfil | Valor canônico ou decisão |
|---|---|---|---|
| status | `status` | EM_DIA, ATRASADO, RENEGOCIADO | mantém os 3 |
| tipo do movimento | `forma_pagamento` = `ESTORNO` | 637 linhas, todas com valor negativo | `tipo_movimento` = ESTORNO; a forma fica nula |
| moeda | `moeda` | BRL 49.906, USD 94 | só BRL; USD é erro |
| formato de data | `data_pagamento` | dd/MM/yyyy 199.204, yyyy-MM-dd 992 | os dois viram DATE |

## Regras (erro e aviso)

Nome estável: ele vira o motivo na quarentena e a linha do painel. Ponto de partida:
`dqx_codigo/checks_pendencias.yml`.

| Nome | Criticidade | Coluna | Expressão (TRUE = dado bom) | Origem (barreira, candidata do DQX, negócio) | Aceita? |
|---|---|---|---|---|---|
| cliente_duplicado | aviso (a silver descarta) | `origem_a.cliente_id` | uma linha por `cliente_id` | negócio (G3) | sim (G3 e G4) |
| cpf_nulo | aviso | `origem_a.cpf` | `cpf IS NOT NULL` | negócio (G3) | sim (G3 e G4) |
| nascimento_no_futuro | erro | `origem_a.data_nascimento` | `data_nascimento <= current_date()` | descoberta | sim (G4) |
| moeda_invalida | erro | `origem_b.moeda` | `moeda = 'BRL'` | negócio (G3) | sim (G3 e G4) |
| valor_contratado_negativo | erro | `origem_b.valor_contratado` | `valor_contratado > 0` | negócio (G3) | sim (G3 e G4) |
| contrato_sem_cliente | aviso (membro não identificado) | `origem_b.cliente_id` | existe em `origem_a` | relação (G3, L87) | sim (G3 e G4) |
| posicao_duplicada | aviso (a silver descarta) | `origem_c` | uma linha por (`data_base`, `contrato_id`) | negócio (G3) | sim (G3 e G4) |
| contrato_nulo | erro | `origem_c.contrato_id` | `contrato_id IS NOT NULL` | negócio (G3) | sim (G3 e G4) |
| contrato_inexistente | aviso (membro não identificado) | `origem_c.contrato_id` | existe em `origem_b` | relação (G3, L87) | sim (G3 e G4) |
| saldo_inconsistente | erro | `origem_c.valor_saldo_devedor` | `abs(valor_saldo_devedor - (valor_principal + valor_juros + valor_multa)) <= 0.01` | negócio (G3) | sim (G3 e G4) |
| atraso_negativo | erro | `origem_c.dias_atraso` | `dias_atraso >= 0` | negócio (G3) | sim (G3 e G4) |
| pagamento_duplicado | aviso (a silver descarta) | `origem_d.pagamento_id` | uma linha por `pagamento_id` | negócio (G3) | sim (G3 e G4) |
| data_pagamento_invalida | erro | `origem_d.data_pagamento` | converte por dd/MM/yyyy ou yyyy-MM-dd | negócio (G3) | sim (G3 e G4) |
| pagamento_negativo_sem_estorno | erro | `origem_d.valor_pago` | `valor_pago >= 0 OR forma_pagamento = 'ESTORNO'` | negócio (G3) | sim (G3 e G4) |
| pagamento_no_futuro | erro | `origem_d.data_pagamento` | data convertida `<= current_date()` | candidata (não está no gabarito) | sim (G4) |

As regras de cálculo do pos_venda (faixa de atraso, multa e juros) não se aplicam: aqui a multa e o saldo vêm prontos
da origem, e a barreira só confere a soma. As 15 regras foram aprovadas pelo dono no G4, no chat, em 06/12/2026. O catálogo com versão e vigência (P41) é o passo seguinte da T2.3.

## Prova das regras (T2.3, 06/12/2026)

As 15 regras estão em [`regras/`](regras/), um catálogo por base no formato do framework (P41), e os 4 são válidos
por `validar_catalogo()` de `regras/catalogo/gerar_catalogo.py`. Cada expressão rodou nos dados, só com leitura:

| Base | Regra | Tipo | Reprova | Gabarito |
|---|---|---|---|---|
| `origem_a` | cliente_duplicado | aviso | 92 | A1 |
| `origem_a` | cpf_nulo | aviso | 60 | A2 |
| `origem_a` | nascimento_no_futuro | erro | 19 | A3 |
| `origem_b` | moeda_invalida | erro | 94 | B3 |
| `origem_b` | valor_contratado_negativo | erro | 48 | B2 |
| `origem_b` | contrato_sem_cliente | aviso | 205 | B1 |
| `origem_c` | posicao_duplicada | aviso | 1.870 (1.228 duplicatas + 642 nulos) | C1 |
| `origem_c` | contrato_nulo | erro | 642 | C2 |
| `origem_c` | contrato_inexistente | aviso | 1.770 | C3 |
| `origem_c` | saldo_inconsistente | erro | 1.758 | C4 |
| `origem_c` | atraso_negativo | erro | 302 | C5 |
| `origem_d` | pagamento_duplicado | aviso | 196 | D3 |
| `origem_d` | data_pagamento_invalida | erro | 0: os dois formatos convertem (G3) | D1, D2 |
| `origem_d` | pagamento_negativo_sem_estorno | erro | 0: todo negativo é ESTORNO (G3) | D4 |
| `origem_d` | pagamento_no_futuro | erro | 100 | D6, que faltava no gabarito |

**Dois ajustes que a prova mostrou:**
- `to_date` quebra a consulta no formato errado; ficou `try_to_date`;
- `contrato_inexistente` contava os contratos nulos (2.412). O nulo passou a ser só da `contrato_nulo`.

O D5 (valor em DOUBLE) não vira regra: a silver converte para DECIMAL(18,2), como o dono respondeu no G3.

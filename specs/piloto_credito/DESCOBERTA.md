# Descoberta da base · 06/12/2026

> Gerado por `governanca/descobrir_base.py descobrir` (só leitura e só agregados: nenhuma linha crua, e coluna de
> dado pessoal sem domínio nem faixa). Não edite: rode de novo. As perguntas do fim vão para o dono no G3
> (SPEC § 13).

**Selos de confiança:** **[SQL]** contado agora · **[UC]** declarado no Unity Catalog · **[linhagem]** registrado pelas
tabelas de sistema · **[hipótese]** inferido de nome ou descrição, só vale com o dono · **[Genie conferida]** resposta
da Genie cujo SQL foi rodado de novo e bateu. Número nunca sai de hipótese.

## Relações entre as bases

| Origem · colunas | Destino · colunas | Por quê | Valores | Órfãos | Linhas por valor (média · máx.) | Máx. no destino | Cardinalidade | Selo |
|---|---|---|---|---|---|---|---|---|
| `origem_b` · `cliente_id` | `origem_a` · `cliente_id` | mesmo nome da quase-chave da outra base (o destino tem duplicata) | 24.446 | 205 (0.84%) | 2.05 · 9 | 2 | N:N | [SQL] |
| `origem_c` · `contrato_id` | `origem_b` · `contrato_id` | mesmo nome da chave da outra base | 21.695 | 1.695 (7.81%) | 27.68 · 32 | 1 | N:1 | [SQL] |
| `origem_d` · `contrato_id` | `origem_b` · `contrato_id` | mesmo nome da chave da outra base | 49.087 | 0 (0.0%) | 4.08 · 15 | 1 | N:1 | [SQL] |

A cardinalidade sai da unicidade exata de cada lado (o máximo de linhas pelo mesmo valor), não da média. Uma FK composta é testada pela tupla inteira. Sem nenhum valor comparável, ela fica indeterminada.

**Perguntas sobre as relações (G3):**

- 0.84% dos valores de `cliente_id` em origem_b não existem em origem_a: é chave órfã (membro 'não identificado' na dimensão, L87) ou erro na origem?
- `cliente_id` não é única em origem_a (até 2 linhas pelo mesmo valor), então a relação é N:N: o destino tem duplicata, ou a ligação precisa de mais uma coluna (a data, por exemplo)?
- 7.81% dos valores de `contrato_id` em origem_c não existem em origem_b: é chave órfã (membro 'não identificado' na dimensão, L87) ou erro na origem?

## `origem_a`

**Linhas:** 30.092 · **Colunas:** 8

### Como a base foi criada (metadados e linhagem)

- **Descrição** [UC]: sem descrição
- **Tipo** [UC]: MANAGED · **tags**: —
- **Chave declarada** [UC]: nenhuma · **FKs declaradas**: nenhuma
- **Escrita por** [linhagem]: sem registro
- **Vem de** [linhagem]: sem registro em 90 dias
- **Quem lê** [linhagem]: sem registro em 90 dias
- **Colunas com origem registrada** [linhagem]: 0 de 8

### Grão e chave proposta

- **Grão** [SQL]: nenhuma combinação é única; a mais perto é (cliente_id), com 92 linhas repetidas: se a repetição for duplicata, esse é o grão (uma linha por cliente_id: cadastro ou fato sem data na chave).
- **Chave proposta** [SQL]: nenhuma única entre as testadas.

| Combinação testada | Distintos | Linhas repetidas |
|---|---|---|
| (cliente_id) | 30.000 | 92 |
| (cpf) | 29.940 | 152 |
| (cliente_id, data_cadastro) | 30.000 | 92 |
| (cliente_id, data_nascimento) | 30.000 | 92 |
| (cpf, data_nascimento) | 29.940 | 152 |
| (cpf, data_cadastro) | 29.940 | 152 |
| (data_nascimento, data_cadastro) | 29.990 | 102 |
| (cliente_id, cpf) | 29.940 | 152 |
| (cliente_id, cpf, data_nascimento) | 29.940 | 152 |
| (cliente_id, cpf, data_cadastro) | 29.940 | 152 |
| (cliente_id, data_nascimento, data_cadastro) | 30.000 | 92 |
| (cpf, data_nascimento, data_cadastro) | 29.940 | 152 |

### Ótica financeira

| Coluna | Tipo | Nulos [SQL] | Negativos [SQL] | Zeros [SQL] | Centavos quebrados [SQL] | Comportamento proposto [hipótese] |
|---|---|---|---|---|---|---|
| `renda_mensal` | DECIMAL | 0 | 0 | 0 | 0 | fluxo (aditivo) |

- não há coluna de moeda: a moeda é implícita
- data_nascimento no futuro (depois de hoje): 19 linhas

### Colunas

| Coluna | Tipo | Descrição [UC] | Vem de [linhagem] | Nulos [SQL] | Distintos (aprox.) [SQL] | Faixa [SQL] | Domínio [SQL] |
|---|---|---|---|---|---|---|---|
| `cliente_id` | STRING | — | — | 0.0% | 29543 | — | — |
| `cpf` | STRING | — | — | 0.2% | 28309 | — | dado pessoal: omitido |
| `nome` | STRING | — | — | 0.0% | 397 | — | dado pessoal: omitido |
| `data_nascimento` | DATE | — | — | 0.0% | 13362 | — | dado pessoal: omitido |
| `uf` | STRING | — | — | 0.0% | 10 | — | RS (3138), RJ (3075), PR (3027), PE (3000), MG (2999), SP (2996), GO (2981), CE (2980) |
| `renda_mensal` | DECIMAL | — | — | 0.0% | 29201 | 1500.00 a 26498.30 | — |
| `data_cadastro` | DATE | — | — | 0.0% | 2861 | 2018-09-14 a 2026-11-30 | — |
| `segmento` | STRING | — | — | 0.0% | 3 | — | VAREJO (14987), ALTA_RENDA (7597), SERVIDOR (7508) |

### Perguntas para o dono (G3)

1. Nenhuma combinação é única. (cliente_id) repete em 92 linhas: é duplicata (a silver descarta e vira regra de unicidade) ou são eventos legítimos (e falta uma coluna na chave)?
2. `cpf` (identificador) tem 0.2% de nulos: a linha sem ele é aceita, vai para a quarentena, ou é preenchida por outra fonte?
3. Não há coluna de moeda. Todos os valores estão em reais?

## `origem_b`

**Linhas:** 50.000 · **Colunas:** 10

### Como a base foi criada (metadados e linhagem)

- **Descrição** [UC]: sem descrição
- **Tipo** [UC]: MANAGED · **tags**: —
- **Chave declarada** [UC]: nenhuma · **FKs declaradas**: nenhuma
- **Escrita por** [linhagem]: sem registro
- **Vem de** [linhagem]: sem registro em 90 dias
- **Quem lê** [linhagem]: origem_d, origem_c
- **Colunas com origem registrada** [linhagem]: 0 de 10

### Grão e chave proposta

- **Grão** [SQL]: uma linha por contrato_id: cadastro ou fato sem data na chave.
- **Chave proposta** [SQL]: (contrato_id).

| Combinação testada | Distintos | Linhas repetidas |
|---|---|---|
| (contrato_id) | 50.000 | 0 |
| (contrato_id, data_contratacao) | 50.000 | 0 |
| (cliente_id, data_contratacao) | 49.942 | 58 |
| (contrato_id, cliente_id) | 50.000 | 0 |
| (contrato_id, cliente_id, data_contratacao) | 50.000 | 0 |

### Ótica financeira

| Coluna | Tipo | Nulos [SQL] | Negativos [SQL] | Zeros [SQL] | Centavos quebrados [SQL] | Comportamento proposto [hipótese] |
|---|---|---|---|---|---|---|
| `valor_contratado` | DECIMAL | 0 | 48 | 0 | 0 | fluxo (aditivo) |
| `valor_parcela` | DECIMAL | 0 | 0 | 0 | 0 | fluxo (aditivo) |

- nenhum alerta financeiro

### Colunas

| Coluna | Tipo | Descrição [UC] | Vem de [linhagem] | Nulos [SQL] | Distintos (aprox.) [SQL] | Faixa [SQL] | Domínio [SQL] |
|---|---|---|---|---|---|---|---|
| `contrato_id` | STRING | — | — | 0.0% | 47446 | — | — |
| `cliente_id` | STRING | — | — | 0.0% | 23626 | — | — |
| `produto` | STRING | — | — | 0.0% | 4 | — | CONSIGNADO (19898), VEICULO (10095), PESSOAL (10018), CARTAO (9989) |
| `data_contratacao` | DATE | — | — | 0.0% | 890 | 2024-05-15 a 2026-10-31 | — |
| `valor_contratado` | DECIMAL | — | — | 0.0% | 48169 | -74924.43 a 80999.04 | — |
| `taxa_mensal` | DECIMAL | — | — | 0.0% | 4 | 0.0179 a 0.0799 | 0.0179 (19898), 0.0189 (10095), 0.0459 (10018), 0.0799 (9989) |
| `prazo_meses` | INT | — | — | 0.0% | 4 | 12 a 84 | 84 (19898), 48 (10095), 24 (10018), 12 (9989) |
| `valor_parcela` | DECIMAL | — | — | 0.0% | 45557 | 23.11 a 10742.60 | — |
| `canal` | STRING | — | — | 0.0% | 4 | — | AGENCIA (12533), CORRESPONDENTE (12500), APP (12487), INTERNET (12480) |
| `moeda` | STRING | — | — | 0.0% | 2 | — | BRL (49906), USD (94) |

### Perguntas para o dono (G3)

1. A chave proposta é (contrato_id). Ela representa o negócio, ou é coincidência dos dados?
2. `moeda` tem 2 valores (BRL (49906), USD (94)): converte para uma moeda só na silver, separa por moeda, ou a outra moeda é erro?
3. `valor_contratado` tem 48 valores negativos: é estorno, ajuste ou erro? Qual a convenção de sinal?

## `origem_c`

**Linhas:** 601.228 · **Colunas:** 10

### Como a base foi criada (metadados e linhagem)

- **Descrição** [UC]: sem descrição
- **Tipo** [UC]: MANAGED · **tags**: —
- **Chave declarada** [UC]: nenhuma · **FKs declaradas**: nenhuma
- **Escrita por** [linhagem]: sem registro
- **Vem de** [linhagem]: origem_b
- **Quem lê** [linhagem]: sem registro em 90 dias
- **Colunas com origem registrada** [linhagem]: 9 de 10

### Grão e chave proposta

- **Grão** [SQL]: nenhuma combinação é única; a mais perto é (data_base, contrato_id), com 1870 linhas repetidas: se a repetição for duplicata, esse é o grão (uma linha por contrato_id em cada data_base: histórico (foto diária ou evento); os saldos se somam só dentro de um mesmo dia).
- **Chave proposta** [SQL]: nenhuma única entre as testadas.

| Combinação testada | Distintos | Linhas repetidas |
|---|---|---|
| (contrato_id, data_vencimento) | 37.748 | 563.480 |
| (data_base, contrato_id) | 599.358 | 1.870 |
| (contrato_id, numero_parcela) | 37.748 | 563.480 |
| (contrato_id, numero_parcela, data_vencimento) | 37.748 | 563.480 |
| (data_base, contrato_id, data_vencimento) | 599.358 | 1.870 |
| (contrato_id, data_vencimento, status) | 38.642 | 562.586 |
| (data_base, contrato_id, numero_parcela) | 599.358 | 1.870 |
| (data_base, contrato_id, status) | 599.358 | 1.870 |
| (data_base, numero_parcela, data_vencimento) | 48.814 | 552.414 |
| (contrato_id, numero_parcela, status) | 38.642 | 562.586 |

### Ótica financeira

| Coluna | Tipo | Nulos [SQL] | Negativos [SQL] | Zeros [SQL] | Centavos quebrados [SQL] | Comportamento proposto [hipótese] |
|---|---|---|---|---|---|---|
| `valor_principal` | DECIMAL | 0 | 0 | 0 | 0 | fluxo (aditivo) |
| `valor_juros` | DECIMAL | 0 | 0 | 0 | 0 | fluxo (aditivo) |
| `valor_multa` | DECIMAL | 0 | 0 | 454102 | 0 | fluxo (aditivo) |
| `valor_saldo_devedor` | DECIMAL | 0 | 0 | 0 | 0 | saldo (semiaditivo: não somar entre datas) |

- não há coluna de moeda: a moeda é implícita
- [SQL] identidade `valor_saldo_devedor` = valor_principal + valor_juros + valor_multa: vale em 99.71% das linhas (1758 fora)
- dias_atraso negativo (contagem ou prazo): 302 linhas

### Colunas

| Coluna | Tipo | Descrição [UC] | Vem de [linhagem] | Nulos [SQL] | Distintos (aprox.) [SQL] | Faixa [SQL] | Domínio [SQL] |
|---|---|---|---|---|---|---|---|
| `data_base` | DATE | — | — | 0.0% | 31 | 2026-11-01 a 2026-11-30 | — |
| `contrato_id` | STRING | — | origem_b.contrato_id | 0.11% | 22363 | — | — |
| `numero_parcela` | INT | — | origem_b.prazo_meses, origem_b.data_contratacao | 0.0% | 32 | 1 a 31 | — |
| `data_vencimento` | DATE | — | origem_b.prazo_meses, origem_b.data_contratacao | 0.0% | 612 | 2025-05-15 a 2027-01-13 | — |
| `valor_principal` | DECIMAL | — | origem_b.valor_parcela | 0.0% | 19025 | 18.03 a 8373.89 | — |
| `valor_juros` | DECIMAL | — | origem_b.valor_parcela | 0.0% | 15178 | 5.08 a 2361.87 | — |
| `valor_multa` | DECIMAL | — | origem_b.contrato_id, origem_b.valor_parcela | 0.0% | 28969 | 0.00 a 846.61 | — |
| `valor_saldo_devedor` | DECIMAL | — | origem_b.valor_parcela, origem_b.contrato_id | 0.0% | 119725 | 23.11 a 11553.68 | — |
| `dias_atraso` | INT | — | origem_b.contrato_id | 0.0% | 178 | -3 a 179 | — |
| `status` | STRING | — | origem_b.contrato_id | 0.0% | 3 | — | EM_DIA (454102), ATRASADO (104724), RENEGOCIADO (42402) |

### Perguntas para o dono (G3)

1. Nenhuma combinação é única. (data_base, contrato_id) repete em 1870 linhas: é duplicata (a silver descarta e vira regra de unicidade) ou são eventos legítimos (e falta uma coluna na chave)?
2. dias_atraso negativo (contagem ou prazo): 302 linhas. É erro da origem (quarentena) ou tem significado?
3. `contrato_id`, da chave, tem 642 linha(s) nula(s): a linha sem chave vai para a quarentena, ou a chave é outra?
4. Não há coluna de moeda. Todos os valores estão em reais?
5. `valor_saldo_devedor` = valor_principal + valor_juros + valor_multa vale em 99.71% das linhas. As outras 1758 são erro ou outra regra?
6. valor_saldo_devedor são saldo (posição): confirma que não se somam entre datas?

## `origem_d`

**Linhas:** 200.196 · **Colunas:** 6

### Como a base foi criada (metadados e linhagem)

- **Descrição** [UC]: sem descrição
- **Tipo** [UC]: MANAGED · **tags**: —
- **Chave declarada** [UC]: nenhuma · **FKs declaradas**: nenhuma
- **Escrita por** [linhagem]: sem registro
- **Vem de** [linhagem]: origem_b
- **Quem lê** [linhagem]: sem registro em 90 dias
- **Colunas com origem registrada** [linhagem]: 1 de 6

### Grão e chave proposta

- **Grão** [SQL]: nenhuma combinação é única; a mais perto é (pagamento_id), com 196 linhas repetidas: se a repetição for duplicata, esse é o grão (uma linha por pagamento_id: cadastro ou fato sem data na chave).
- **Chave proposta** [SQL]: nenhuma única entre as testadas.

| Combinação testada | Distintos | Linhas repetidas |
|---|---|---|
| (pagamento_id) | 200.000 | 196 |
| (pagamento_id, contrato_id) | 200.000 | 196 |
| (pagamento_id, numero_parcela) | 200.000 | 196 |
| (contrato_id, numero_parcela) | 170.075 | 30.121 |
| (pagamento_id, contrato_id, numero_parcela) | 200.000 | 196 |

### Ótica financeira

| Coluna | Tipo | Nulos [SQL] | Negativos [SQL] | Zeros [SQL] | Centavos quebrados [SQL] | Comportamento proposto [hipótese] |
|---|---|---|---|---|---|---|
| `valor_pago` | DOUBLE | 0 | 637 | 0 | 200196 | fluxo (aditivo) |

- `valor_pago` é DOUBLE: dinheiro pede DECIMAL
- não há coluna de moeda: a moeda é implícita
- data_pagamento é data guardada como texto (STRING): 992 no formato yyyy-MM-dd, 199204 no formato dd/MM/yyyy: 200196 linhas

### Colunas

| Coluna | Tipo | Descrição [UC] | Vem de [linhagem] | Nulos [SQL] | Distintos (aprox.) [SQL] | Faixa [SQL] | Domínio [SQL] |
|---|---|---|---|---|---|---|---|
| `pagamento_id` | STRING | — | — | 0.0% | 191650 | — | — |
| `contrato_id` | STRING | — | — | 0.0% | 46717 | — | — |
| `numero_parcela` | INT | — | — | 0.0% | 12 | 1 a 12 | 9 (16966), 7 (16780), 12 (16757), 10 (16756), 1 (16717), 5 (16710), 8 (16659), 2 (16633) |
| `data_pagamento` | STRING | — | — | 0.0% | 349 | — | — |
| `valor_pago` | DOUBLE | — | origem_b.valor_parcela | 0.0% | 182016 | -10438.516051055 a 10733.146941704 | — |
| `forma_pagamento` | STRING | — | — | 0.0% | 5 | — | PIX (50060), DEBITO_AUTOMATICO (49984), DESCONTO_FOLHA (49837), BOLETO (49678), ESTORNO (637) |

### Perguntas para o dono (G3)

1. Nenhuma combinação é única. (pagamento_id) repete em 196 linhas: é duplicata (a silver descarta e vira regra de unicidade) ou são eventos legítimos (e falta uma coluna na chave)?
2. data_pagamento é data guardada como texto (STRING): 992 no formato yyyy-MM-dd, 199204 no formato dd/MM/yyyy. Qual formato vale? A silver converte para DATE e manda o que não converte para a quarentena?
3. `valor_pago` tem 637 valores negativos: é estorno, ajuste ou erro? Qual a convenção de sinal?
4. `valor_pago` é DOUBLE: pode virar DECIMAL(18,2) na silver, para não perder centavos?
5. Não há coluna de moeda. Todos os valores estão em reais?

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
| `origem_f` · `sinistro_id` | `origem_e` · `sinistro_id` | mesmo nome da quase-chave da outra base (o destino tem duplicata) | 18.558 | 68 (0.37%) | 1.35 · 5 | 2 | N:N | [SQL] |

A cardinalidade sai da unicidade exata de cada lado (o máximo de linhas pelo mesmo valor), não da média. Uma FK composta é testada pela tupla inteira. Sem nenhum valor comparável, ela fica indeterminada.

**Perguntas sobre as relações (G3):**

- 0.37% dos valores de `sinistro_id` em origem_f não existem em origem_e: é chave órfã (membro 'não identificado' na dimensão, L87) ou erro na origem?
- `sinistro_id` não é única em origem_e (até 2 linhas pelo mesmo valor), então a relação é N:N: o destino tem duplicata, ou a ligação precisa de mais uma coluna (a data, por exemplo)?

## `origem_e`

**Linhas:** 40.076 · **Colunas:** 10

### Como a base foi criada (metadados e linhagem)

- **Descrição** [UC]: sem descrição
- **Tipo** [UC]: MANAGED · **tags**: —
- **Chave declarada** [UC]: nenhuma · **FKs declaradas**: nenhuma
- **Escrita por** [linhagem]: sem registro
- **Vem de** [linhagem]: sem registro em 90 dias
- **Quem lê** [linhagem]: sem registro em 90 dias
- **Colunas com origem registrada** [linhagem]: 0 de 10

### Grão e chave proposta

- **Grão** [SQL]: nenhuma combinação é única; a mais perto é (sinistro_id), com 76 linhas repetidas: se a repetição for duplicata, esse é o grão (uma linha por sinistro_id: cadastro ou fato sem data na chave).
- **Chave proposta** [SQL]: nenhuma única entre as testadas.

| Combinação testada | Distintos | Linhas repetidas |
|---|---|---|
| (sinistro_id) | 40.000 | 76 |
| (cpf_segurado) | 39.891 | 185 |
| (sinistro_id, data_aviso) | 40.000 | 76 |
| (sinistro_id, data_ocorrencia) | 40.000 | 76 |
| (apolice_id, data_aviso) | 39.984 | 92 |
| (apolice_id, data_ocorrencia) | 39.990 | 86 |
| (data_ocorrencia, data_aviso) | 19.714 | 20.362 |
| (sinistro_id, apolice_id) | 40.000 | 76 |
| (sinistro_id, status) | 40.000 | 76 |
| (apolice_id, status) | 37.629 | 2.447 |
| (cpf_segurado, data_aviso) | 39.891 | 185 |
| (cpf_segurado, data_ocorrencia) | 39.891 | 185 |
| (sinistro_id, cpf_segurado) | 39.891 | 185 |

### Ótica financeira

| Coluna | Tipo | Nulos [SQL] | Negativos [SQL] | Zeros [SQL] | Centavos quebrados [SQL] | Comportamento proposto [hipótese] |
|---|---|---|---|---|---|---|
| `valor_reclamado` | DECIMAL | 0 | 0 | 39 | 0 | fluxo (aditivo) |

- não há coluna de moeda: a moeda é implícita
- data_ocorrencia no futuro (depois de hoje): 25 linhas
- data_aviso no futuro (depois de hoje): 25 linhas

### Colunas

| Coluna | Tipo | Descrição [UC] | Vem de [linhagem] | Nulos [SQL] | Distintos (aprox.) [SQL] | Faixa [SQL] | Domínio [SQL] |
|---|---|---|---|---|---|---|---|
| `sinistro_id` | STRING | — | — | 0.0% | 37888 | — | — |
| `apolice_id` | STRING | — | — | 0.0% | 31559 | — | — |
| `cpf_segurado` | STRING | — | — | 0.27% | 38043 | — | dado pessoal: omitido |
| `nome_beneficiario` | STRING | — | — | 0.0% | 397 | — | dado pessoal: omitido |
| `data_ocorrencia` | DATE | — | — | 0.0% | 568 | 2025-02-09 a 2027-02-05 | — |
| `data_aviso` | DATE | — | — | 0.0% | 639 | 2025-01-31 a 2027-03-16 | — |
| `causa` | STRING | — | — | 0.0% | 5 | — | NATURAL (19911), INVALIDEZ (6727), DOENCA_GRAVE (6688), ACIDENTE (6671), NAO_INFORMADA (79) |
| `valor_reclamado` | DECIMAL | — | — | 0.0% | 41408 | 0.00 a 499965.70 | — |
| `status` | STRING | — | — | 0.0% | 4 | — | APROVADO (15880), ABERTO (8180), EM_ANALISE (8053), NEGADO (7963) |
| `uf` | STRING | — | — | 0.0% | 10 | — | RS (4111), PE (4068), PR (4039), MG (4027), RJ (4017), SC (3996), CE (3980), SP (3978) |

### Perguntas para o dono (G3)

1. Nenhuma combinação é única. (sinistro_id) repete em 76 linhas: é duplicata (a silver descarta e vira regra de unicidade) ou são eventos legítimos (e falta uma coluna na chave)?
2. `cpf_segurado` (identificador) tem 0.27% de nulos: a linha sem ele é aceita, vai para a quarentena, ou é preenchida por outra fonte?
3. Não há coluna de moeda. Todos os valores estão em reais?

## `origem_f`

**Linhas:** 25.005 · **Colunas:** 5

### Como a base foi criada (metadados e linhagem)

- **Descrição** [UC]: sem descrição
- **Tipo** [UC]: MANAGED · **tags**: —
- **Chave declarada** [UC]: nenhuma · **FKs declaradas**: nenhuma
- **Escrita por** [linhagem]: sem registro
- **Vem de** [linhagem]: sem registro em 90 dias
- **Quem lê** [linhagem]: sem registro em 90 dias
- **Colunas com origem registrada** [linhagem]: 0 de 5

### Grão e chave proposta

- **Grão** [SQL]: nenhuma combinação é única; a mais perto é (indenizacao_id), com 30 linhas repetidas: se a repetição for duplicata, esse é o grão (uma linha por indenizacao_id: cadastro ou fato sem data na chave).
- **Chave proposta** [SQL]: nenhuma única entre as testadas.

| Combinação testada | Distintos | Linhas repetidas |
|---|---|---|
| (indenizacao_id) | 24.975 | 30 |
| (indenizacao_id, data_pagamento) | 24.975 | 30 |
| (sinistro_id, data_pagamento) | 24.838 | 167 |
| (indenizacao_id, sinistro_id) | 24.975 | 30 |
| (indenizacao_id, sinistro_id, data_pagamento) | 24.975 | 30 |

### Ótica financeira

| Coluna | Tipo | Nulos [SQL] | Negativos [SQL] | Zeros [SQL] | Centavos quebrados [SQL] | Comportamento proposto [hipótese] |
|---|---|---|---|---|---|---|
| `valor_pago` | DECIMAL | 0 | 0 | 0 | 0 | fluxo (aditivo) |

- não há coluna de moeda: a moeda é implícita
- data_pagamento no futuro (depois de hoje): 9 linhas

### Colunas

| Coluna | Tipo | Descrição [UC] | Vem de [linhagem] | Nulos [SQL] | Distintos (aprox.) [SQL] | Faixa [SQL] | Domínio [SQL] |
|---|---|---|---|---|---|---|---|
| `indenizacao_id` | STRING | — | — | 0.0% | 24224 | — | — |
| `sinistro_id` | STRING | — | — | 0.0% | 18351 | — | — |
| `data_pagamento` | DATE | — | — | 0.0% | 653 | 2025-02-24 a 2027-05-06 | — |
| `valor_pago` | DECIMAL | — | — | 0.0% | 27246 | 5014.05 a 620157.39 | — |
| `forma_pagamento` | STRING | — | — | 0.0% | 3 | — | PIX (12530), CHEQUE (6327), TED (6148) |

### Perguntas para o dono (G3)

1. Nenhuma combinação é única. (indenizacao_id) repete em 30 linhas: é duplicata (a silver descarta e vira regra de unicidade) ou são eventos legítimos (e falta uma coluna na chave)?
2. Não há coluna de moeda. Todos os valores estão em reais?

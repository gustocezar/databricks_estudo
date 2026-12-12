# Descoberta da base · 12/12/2026

> Gerado por `governanca/descobrir_base.py descobrir` (só leitura e só agregados: nenhuma linha crua, e coluna de
> dado pessoal sem domínio nem faixa). Não edite: rode de novo. As perguntas do fim vão para o dono no G3
> (SPEC § 13).

**Selos de confiança:** **[SQL]** contado agora · **[UC]** declarado no Unity Catalog · **[linhagem]** registrado pelas
tabelas de sistema · **[hipótese]** inferido de nome ou descrição, só vale com o dono · **[Genie conferida]** resposta
da Genie cujo SQL foi rodado de novo e bateu. Número nunca sai de hipótese.

## Relações entre as bases

| Origem · colunas | Destino · colunas | Por quê | Valores | Órfãos | Linhas por valor (média · máx.) | Máx. no destino | Cardinalidade | Selo |
|---|---|---|---|---|---|---|---|---|
| `pos_venda.bronze.pagamentos_pendentes_eventos` · `numero_apolice` | `pos_venda.fonte.apolices` · `numero_apolice` | mesmo nome da chave da outra base | 161.191 | 45 (0.03%) | 10.87 · 28 | 1 | N:1 | [SQL] |

A cardinalidade sai da unicidade exata de cada lado (o máximo de linhas pelo mesmo valor), não da média. Uma FK composta é testada pela tupla inteira. Sem nenhum valor comparável, ela fica indeterminada.

**Perguntas sobre as relações (G3):**

- 0.03% dos valores de `numero_apolice` em pos_venda.bronze.pagamentos_pendentes_eventos não existem em pos_venda.fonte.apolices: é chave órfã (membro 'não identificado' na dimensão, L87) ou erro na origem?

## `pos_venda.bronze.pagamentos_pendentes_eventos`

**Linhas:** 1.752.105 · **Colunas:** 97

### Como a base foi criada (metadados e linhagem)

- **Descrição** [UC]: Bronze: eventos diarios de pendencias de pagamento (seguro de vida) recebidos do sistema de origem. Append-only.
- **Tipo** [UC]: MANAGED · **tags**: tipo_ativo=evento, Pós-venda/Cobrança e inadimplência=, atualizacao=diaria, entidade=evento_cobranca, data_owner=financeiro_pos_venda, contem_dado_pessoal=sim, contem_dado_sensivel=sim, domain=pos_venda, subject_area=cobranca
- **Chave declarada** [UC]: nenhuma · **FKs declaradas**: nenhuma
- **Escrita por** [linhagem]: JOB
- **Vem de** [linhagem]: pos_venda.fonte.apolices, pos_venda.bronze.pagamentos_pendentes_eventos
- **Quem lê** [linhagem]: JOB, main.dqx_studio_tmp.tmp_view_efb343070cf7, pos_venda.bronze.pagamentos_pendentes_eventos, pos_venda.dq.janela_avaliacao, pos_venda.dq.v_bronze_eventos_7d, pos_venda.dq.v_bronze_eventos_janela, pos_venda.gold.dq_qualidade_diaria, pos_venda.qualidade_central.v_completude, pos_venda.qualidade_central.v_reconciliacao, pos_venda.regras.v_falhas_regras, pos_venda.silver.pendencia_evento, pos_venda.silver.pendencia_evento_quarentena, pos_venda.sustentacao.volume_diario, pos_venda.sustentacao.volume_execucao
- **Colunas com origem registrada** [linhagem]: 94 de 97

### Grão e chave proposta

- **Grão** [SQL]: nenhuma combinação é única; a mais perto é (pendencia_id, data_extracao), com 10736 linhas repetidas: se a repetição for duplicata, esse é o grão (uma linha por pendencia_id em cada data_extracao: histórico (foto diária ou evento); os saldos se somam só dentro de um mesmo dia).
- **Chave proposta** [SQL]: nenhuma única entre as testadas.

| Combinação testada | Distintos | Linhas repetidas |
|---|---|---|
| (pendencia_id, cliente_data_cadastro) | 662.227 | 1.089.878 |
| (pendencia_id, data_emissao) | 662.224 | 1.089.881 |
| (pendencia_id, data_inicio_vigencia) | 662.225 | 1.089.880 |
| (numero_apolice, cliente_data_cadastro) | 161.191 | 1.590.914 |
| (numero_apolice, data_emissao) | 161.191 | 1.590.914 |
| (numero_apolice, data_inicio_vigencia) | 161.191 | 1.590.914 |
| (pendencia_id, data_fim_vigencia_atual) | 662.273 | 1.089.832 |
| (cliente_id, cliente_data_cadastro) | 108.065 | 1.644.040 |
| (data_emissao, cliente_id) | 161.167 | 1.590.938 |
| (data_inicio_vigencia, cliente_id) | 161.167 | 1.590.938 |
| (pendencia_id, data_extracao) | 1.741.369 | 10.736 |
| (pendencia_id, data_vencimento) | 662.969 | 1.089.136 |
| (pendencia_id, data_extracao, status_cobranca) | 1.741.369 | 10.736 |
| (pendencia_id, data_extracao, status_apolice) | 1.741.309 | 10.796 |
| (pendencia_id, data_extracao, ponto_venda_tipo) | 1.741.369 | 10.736 |
| (pendencia_id, data_extracao, tipo_evento) | 1.741.206 | 10.899 |
| (pendencia_id, data_extracao, data_vencimento) | 1.741.344 | 10.761 |
| (pendencia_id, data_extracao, data_geracao_cobranca) | 1.741.369 | 10.736 |
| (pendencia_id, data_extracao, data_ultima_tentativa) | 1.741.369 | 10.736 |
| (pendencia_id, data_extracao, data_emissao) | 1.741.335 | 10.770 |
| (pendencia_id, data_extracao, data_inicio_vigencia) | 1.741.348 | 10.757 |
| (pendencia_id, data_extracao, data_fim_vigencia_atual) | 1.741.320 | 10.785 |
| (pendencia_id, data_extracao, cliente_data_nascimento) | 1.741.320 | 10.785 |
| (pendencia_id, data_extracao, cliente_data_cadastro) | 1.741.369 | 10.736 |

### Ótica financeira

| Coluna | Tipo | Nulos [SQL] | Negativos [SQL] | Zeros [SQL] | Centavos quebrados [SQL] | Comportamento proposto [hipótese] |
|---|---|---|---|---|---|---|
| `valor_parcela` | DECIMAL | 0 | 527 | 506 | 0 | fluxo (aditivo) |
| `valor_multa` | DECIMAL | 0 | 0 | 0 | 0 | fluxo (aditivo) |
| `valor_juros` | DECIMAL | 0 | 0 | 25462 | 0 | fluxo (aditivo) |
| `valor_total_pendente` | DECIMAL | 0 | 526 | 0 | 0 | saldo (semiaditivo: não somar entre datas) |
| `valor_premio_periodico` | DECIMAL | 0 | 0 | 67 | 0 | fluxo (aditivo) |
| `capital_segurado_total` | DECIMAL | 0 | 0 | 0 | 0 | fluxo (aditivo) |
| `valor_pago` | DECIMAL | 1356072 | 0 | 0 | 0 | fluxo (aditivo) |

- não há coluna de moeda: a moeda é implícita
- [SQL] identidade `valor_total_pendente` = valor_parcela + valor_multa + valor_juros: vale em 99.95% das linhas (849 fora)
- [SQL] identidade `valor_total_pendente` = valor_multa + valor_juros + valor_premio_periodico: vale em 99.89% das linhas (1945 fora)
- data_emissao depois de data_vencimento: 0 linhas
- data_extracao no futuro (depois de hoje): 254149 linhas
- data_geracao_cobranca no futuro (depois de hoje): 108758 linhas
- data_ultima_tentativa no futuro (depois de hoje): 212914 linhas
- data_baixa no futuro (depois de hoje): 60069 linhas
- _ingestao_ts no futuro (depois de hoje): 8487 linhas

### Colunas

| Coluna | Tipo | Descrição [UC] | Vem de [linhagem] | Nulos [SQL] | Distintos (aprox.) [SQL] | Faixa [SQL] | Domínio [SQL] |
|---|---|---|---|---|---|---|---|
| `pendencia_id` | STRING | Identificador da pendência: PD + número da apólice sem prefixo + parcela com 3 dígitos. | pos_venda.fonte.apolices.meses_periodicidade, pos_venda.fonte.apolices.data_primeira_parcela | 0.02% | 698484 | — | — |
| `data_extracao` | DATE | Dia em que o evento foi extraído do sistema de origem (dia do evento). | pos_venda.fonte.apolices.numero_apolice, pos_venda.fonte.apolices.data_primeira_parcela | 0.0% | 250 | 2026-05-19 a 2027-01-13 | — |
| `sistema_origem` | STRING | Sistema que gerou a pendência (CORE_VIDA). | — | 0.0% | 1 | — | CORE_VIDA (1752105) |
| `numero_apolice` | STRING | Número da apólice de vida (ex.: VID000289125). | pos_venda.fonte.apolices.numero_apolice, pos_venda.fonte.apolices.meses_periodicidade | 0.01% | 145045 | — | — |
| `numero_parcela` | LONG | Número sequencial da parcela do prêmio dentro da apólice. | pos_venda.fonte.apolices.data_primeira_parcela, pos_venda.fonte.apolices.meses_periodicidade | 0.01% | 88 | 1 a 87 | — |
| `competencia` | STRING | Mês de competência da parcela (yyyy-MM, mês do vencimento). | pos_venda.fonte.apolices.data_primeira_parcela, pos_venda.fonte.apolices.meses_periodicidade | 0.0% | 8 | — | 2026-10 (241815), 2026-11 (238107), 2026-09 (235529), 2026-08 (230268), 2026-07 (222849), 2026-12 (219288), 2026-06 (216605), 2026-05 (83428) |
| `data_vencimento` | DATE | Data de vencimento da parcela. | pos_venda.fonte.apolices.data_primeira_parcela, pos_venda.fonte.apolices.meses_periodicidade | 0.0% | 250 | 2026-05-18 a 2027-02-05 | — |
| `data_geracao_cobranca` | DATE | Data em que a cobrança da parcela foi gerada (10 dias antes do vencimento). | pos_venda.fonte.apolices.meses_periodicidade, pos_venda.fonte.apolices.data_primeira_parcela | 0.0% | 225 | 2026-05-08 a 2027-01-02 | — |
| `dias_atraso` | INT | Dias de atraso no dia do evento: data_extracao - data_vencimento. | pos_venda.fonte.apolices.numero_apolice, pos_venda.fonte.apolices.data_primeira_parcela | 0.0% | 92 | 0 a 96 | — |
| `faixa_atraso` | STRING | Faixa de atraso (aging): 00_VENCE_HOJE, 01_1_A_15, 02_16_A_30, 03_31_A_60, 04_61_A_90, 05_ | pos_venda.fonte.apolices.data_primeira_parcela, pos_venda.fonte.apolices.numero_apolice | 0.0% | 7 | — | 01_1_A_15 (1469393), 02_16_A_30 (147619), 03_31_A_60 (103051), 04_61_A_90 (31694), 01-15 (130), 07_ACIMA_365 (109), SEM_FAIXA (109) |
| `valor_parcela` | DECIMAL | Valor da parcela do prêmio em R$ (prêmio periódico). | pos_venda.fonte.apolices.meses_periodicidade, pos_venda.fonte.apolices.numero_apolice | 0.0% | 23341 | -1750.84 a 14892.62 | — |
| `valor_multa` | DECIMAL | Multa por atraso em R$: 2% da parcela. | pos_venda.fonte.apolices.meses_periodicidade, pos_venda.fonte.apolices.numero_apolice | 0.0% | 3873 | 0.08 a 297.85 | — |
| `valor_juros` | DECIMAL | Juros por atraso em R$: 1% ao mês pro rata dia sobre a parcela. | pos_venda.fonte.apolices.data_primeira_parcela, pos_venda.fonte.apolices.numero_apolice | 0.0% | 2471 | 0.00 a 292.89 | — |
| `valor_total_pendente` | DECIMAL | Valor atualizado em R$: parcela + multa + juros. Na fato, recalculado no dia da foto. | pos_venda.fonte.apolices.valor_premio_periodico, pos_venda.fonte.apolices.data_primeira_parcela | 0.0% | 72302 | -1714.65 a 15483.36 | — |
| `status_cobranca` | STRING | Status da cobrança: PENDENTE, EM_COBRANCA, PROMESSA_PAGAMENTO, NEGOCIADO, COBRANCA_EXTERNA | pos_venda.fonte.apolices.meses_periodicidade, pos_venda.fonte.apolices.numero_apolice | 0.0% | 10 | — | PENDENTE (665569), EM_COBRANCA (531702), PAGA (396069), NEGOCIADO (63245), PROMESSA_PAGAMENTO (63117), COBRANCA_EXTERNA (31666), CANCELADO (199), EM COBRANCA (191) |
| `motivo_pendencia` | STRING | Motivo do não pagamento (depende da forma de pagamento). Ver dim_motivo_pendencia. | pos_venda.fonte.apolices.forma_pagamento, pos_venda.fonte.apolices.numero_apolice | 0.0% | 12 | — | SALDO_INSUFICIENTE (518160), BOLETO_NAO_PAGO (371368), CARTAO_RECUSADO (237696), CARTAO_EXPIRADO (141220), CONTA_ENCERRADA (105395), DADOS_BANCARIOS_INVALIDOS (105297), LIMITE_INSUFICIENTE (94378), AUTORIZACAO_DEBITO_CANCELADA (69589) |
| `tentativas_cobranca` | INT | Tentativas de cobrança feitas (1 a 10): 1 + 1 a cada 10 dias de atraso + 1 se saiu de PEND | pos_venda.fonte.apolices.numero_apolice, pos_venda.fonte.apolices.meses_periodicidade | 0.0% | 14 | 0 a 16 | 1 (665812), 2 (654360), 3 (208407), 4 (83621), 5 (42570), 6 (35059), 7 (30212), 10 (10895) |
| `data_ultima_tentativa` | DATE | Data da última tentativa de cobrança. | pos_venda.fonte.apolices.data_primeira_parcela, pos_venda.fonte.apolices.meses_periodicidade | 0.0% | 249 | 2026-05-18 a 2027-01-12 | — |
| `canal_ultimo_contato` | STRING | Canal do último contato de cobrança: SMS, EMAIL, WHATSAPP, TELEFONE, CARTA ou NENHUM. | pos_venda.fonte.apolices.data_primeira_parcela, pos_venda.fonte.apolices.meses_periodicidade | 0.0% | 9 | — | SMS (524812), EMAIL (438633), WHATSAPP (350803), TELEFONE (262383), CARTA (87726), NENHUM (87182), FAX (200), TELEGRAMA (189) |
| `parcela_afetada_por_endosso` | BOOLEAN | Verdadeiro se a parcela vence depois do último endosso da apólice. | pos_venda.fonte.apolices.data_ultimo_endosso, pos_venda.fonte.apolices.qtd_endossos | 0.0% | 2 | — | false (1418846), true (333259) |
| `ramo` | STRING | Ramo de seguro (vida). | pos_venda.fonte.apolices.ramo | 0.0% | 1 | — | VIDA_INDIVIDUAL (1752105) |
| `status_apolice` | STRING | Status da apólice: ATIVA, SUSPENSA, REDUZIDA ou CANCELADA_INADIMPLENCIA. | pos_venda.fonte.apolices.data_primeira_parcela, pos_venda.fonte.apolices.meses_periodicidade | 0.0% | 5 | — | ATIVA (1401524), SUSPENSA (174873), CANCELADA_INADIMPLENCIA (88693), REDUZIDA (86888), EM_ANALISE (67), None (60) |
| `produto_codigo` | STRING | Código do produto de vida (ex.: VID-ESS). | pos_venda.fonte.apolices.data_primeira_parcela, pos_venda.fonte.apolices.numero_apolice | 0.0% | 21 | — | VID-ESS (489361), VID-COM (388880), VID-FAM (242508), VID-INT (176280), VID-DGR (138687), VID-PRE (122629), VID-REN (104651), VID-RES (88858) |
| `produto_nome` | STRING | Nome do produto de vida (ex.: Vida Essencial). | pos_venda.fonte.apolices.produto_nome, pos_venda.fonte.apolices.meses_periodicidade | 0.0% | 9 | — | dado pessoal: omitido |
| `categoria_produto` | STRING | Categoria do produto: TEMPORARIO, VITALICIO, FAMILIAR, RENDA, DOENCAS_GRAVES, PREMIUM ou R | pos_venda.fonte.apolices.numero_apolice, pos_venda.fonte.apolices.categoria_produto | 0.0% | 7 | — | TEMPORARIO (878356), FAMILIAR (242530), VITALICIO (176301), DOENCAS_GRAVES (138704), PREMIUM (122637), RENDA (104670), RESGATAVEL (88867), None (40) |
| `canal_venda` | STRING | Canal de venda da apólice: CORRETOR, BANCASSURANCE, DIGITAL ou TELEVENDAS. | pos_venda.fonte.apolices.meses_periodicidade, pos_venda.fonte.apolices.canal_venda | 0.0% | 5 | — | CORRETOR (1017641), BANCASSURANCE (349056), DIGITAL (246741), TELEVENDAS (138630), PORTA_A_PORTA (37) |
| `data_emissao` | DATE | Data de emissão da apólice. | pos_venda.fonte.apolices.numero_apolice, pos_venda.fonte.apolices.data_emissao | 0.0% | 2452 | 2019-10-27 a 2026-10-29 | — |
| `data_inicio_vigencia` | DATE | Início da vigência da apólice. | pos_venda.fonte.apolices.data_inicio_vigencia, pos_venda.fonte.apolices.numero_apolice | 0.0% | 2452 | 2019-10-27 a 2026-10-29 | — |
| `data_fim_vigencia_atual` | DATE | Fim da vigência atual da apólice. | pos_venda.fonte.apolices.data_inicio_vigencia, pos_venda.fonte.apolices.numero_apolice | 0.0% | 449 | 2019-09-28 a 2027-11-18 | — |
| `dia_vencimento` | INT | Dia do mês em que as parcelas da apólice vencem. | pos_venda.fonte.apolices.dia_vencimento, pos_venda.fonte.apolices.data_primeira_parcela | 0.0% | 31 | 0 a 31 | — |
| `periodicidade_pagamento` | STRING | Periodicidade do prêmio: MENSAL, TRIMESTRAL, SEMESTRAL ou ANUAL. | pos_venda.fonte.apolices.periodicidade_pagamento, pos_venda.fonte.apolices.meses_periodicidade | 0.0% | 6 | — | MENSAL (1664482), TRIMESTRAL (55081), SEMESTRAL (20309), ANUAL (11976), QUINZENAL (136), BIMESTRAL (121) |
| `meses_periodicidade` | INT | Meses entre parcelas (1, 3, 6 ou 12). | pos_venda.fonte.apolices.meses_periodicidade | 0.0% | 4 | 1 a 12 | 1 (1664734), 3 (55084), 6 (20311), 12 (11976) |
| `forma_pagamento` | STRING | Forma de pagamento: DEBITO_CONTA, BOLETO, CARTAO_CREDITO ou PIX_AUTOMATICO (valores fora d | pos_venda.fonte.apolices.numero_apolice, pos_venda.fonte.apolices.data_primeira_parcela | 0.0% | 7 | — | — |
| `valor_premio_periodico` | DECIMAL | Valor do prêmio por parcela em R$. | pos_venda.fonte.apolices.numero_apolice, pos_venda.fonte.apolices.meses_periodicidade | 0.0% | 22372 | 0.00 a 14892.62 | — |
| `capital_segurado_principal` | DECIMAL | Capital segurado da cobertura principal em R$. | pos_venda.fonte.apolices.capital_segurado_principal | 0.0% | 7 | 50000.00 a 1000000.00 | — |
| `capital_segurado_total` | DECIMAL | Capital segurado somando todas as coberturas em R$. | pos_venda.fonte.apolices.capital_segurado_total, pos_venda.fonte.apolices.numero_apolice | 0.0% | 53 | 49000.00 a 2800000.00 | — |
| `cobertura_principal_codigo` | STRING | Código da cobertura principal do produto. | pos_venda.fonte.apolices.numero_apolice, pos_venda.fonte.apolices.meses_periodicidade | 0.0% | 5 | — | — |
| `cobertura_principal_nome` | STRING | Nome da cobertura principal do produto. | pos_venda.fonte.apolices.cobertura_principal_nome | 0.0% | 3 | — | dado pessoal: omitido |
| `possui_ipta` | BOOLEAN | Apólice tem a cobertura IPTA (invalidez permanente total ou parcial por acidente). | pos_venda.fonte.apolices.numero_apolice, pos_venda.fonte.apolices.data_primeira_parcela | 0.0% | 2 | — | — |
| `possui_ifpd` | BOOLEAN | Apólice tem a cobertura IFPD (invalidez funcional permanente por doença). | pos_venda.fonte.apolices.possui_ifpd | 0.0% | 2 | — | — |
| `possui_doencas_graves` | BOOLEAN | Apólice tem a cobertura de doenças graves. | pos_venda.fonte.apolices.possui_doencas_graves | 0.0% | 2 | — | — |
| `possui_dit` | BOOLEAN | Apólice tem a cobertura DIT (diária por incapacidade temporária). | pos_venda.fonte.apolices.possui_dit | 0.0% | 2 | — | — |
| `possui_assistencia_funeral` | BOOLEAN | Apólice tem assistência funeral. | pos_venda.fonte.apolices.possui_assistencia_funeral | 0.0% | 2 | — | — |
| `qtd_coberturas` | INT | Quantidade de coberturas da apólice. | pos_venda.fonte.apolices.data_primeira_parcela, pos_venda.fonte.apolices.meses_periodicidade | 0.0% | 7 | 0 a 6 | — |
| `qtd_endossos` | INT | Quantidade de endossos (alterações) da apólice. | pos_venda.fonte.apolices.qtd_endossos, pos_venda.fonte.apolices.data_primeira_parcela | 0.0% | 4 | 0 a 3 | — |
| `numero_ultimo_endosso` | STRING | Número do último endosso da apólice. | pos_venda.fonte.apolices.numero_ultimo_endosso, pos_venda.fonte.apolices.meses_periodicidade | 78.77% | 31885 | — | — |
| `tipo_ultimo_endosso` | STRING | Tipo do último endosso (ex.: ALTERACAO_CAPITAL, REAJUSTE_ANUAL). | pos_venda.fonte.apolices.tipo_ultimo_endosso | 78.77% | 7 | — | — |
| `data_ultimo_endosso` | DATE | Data do último endosso da apólice. | pos_venda.fonte.apolices.data_ultimo_endosso | 78.77% | 2233 | 2019-12-13 a 2026-11-12 | — |
| `qtd_beneficiarios` | INT | Quantidade de beneficiários da apólice. | pos_venda.fonte.apolices.data_primeira_parcela, pos_venda.fonte.apolices.qtd_beneficiarios | 0.0% | 6 | 0 a 6 | — |
| `parentesco_beneficiario_principal` | STRING | Parentesco do beneficiário principal com o segurado. | pos_venda.fonte.apolices.parentesco_beneficiario_principal | 0.0% | 5 | — | — |
| `ponto_venda_codigo` | STRING | Código do ponto de venda. | pos_venda.fonte.apolices.meses_periodicidade, pos_venda.fonte.apolices.data_primeira_parcela | 0.0% | 1223 | — | — |
| `ponto_venda_nome` | STRING | Nome do ponto de venda (escritório, agência, plataforma ou central). | pos_venda.fonte.apolices.meses_periodicidade, pos_venda.fonte.apolices.ponto_venda_nome | 0.0% | 521 | — | dado pessoal: omitido |
| `ponto_venda_tipo` | STRING | Tipo do ponto de venda: ESCRITORIO_CORRETOR, AGENCIA_BANCARIA, plataforma digital ou telev | pos_venda.fonte.apolices.numero_apolice, pos_venda.fonte.apolices.data_primeira_parcela | 0.0% | 5 | — | — |
| `ponto_venda_cidade` | STRING | Cidade do ponto de venda. | pos_venda.fonte.apolices.ponto_venda_cidade | 0.0% | 33 | — | — |
| `ponto_venda_uf` | STRING | UF do ponto de venda. | pos_venda.fonte.apolices.ponto_venda_uf | 0.0% | 24 | — | — |
| `ponto_venda_regional` | STRING | Regional comercial do ponto de venda. | pos_venda.fonte.apolices.ponto_venda_regional | 0.0% | 5 | — | — |
| `corretor_id` | STRING | Identificador do corretor (nulo em vendas DIGITAL e TELEVENDAS; NAO_INFORMADO na gold). | pos_venda.fonte.apolices.canal_venda, pos_venda.fonte.apolices.data_primeira_parcela | 22.07% | 2602 | — | — |
| `corretor_nome` | STRING | Nome do corretor. Dado classificado (class.name): não exponha em relatórios. | pos_venda.fonte.apolices.data_primeira_parcela, pos_venda.fonte.apolices.corretor_nome | 22.0% | 1026 | — | dado pessoal: omitido |
| `corretor_tipo_pessoa` | STRING | Tipo de pessoa do corretor: PF ou PJ. | pos_venda.fonte.apolices.corretor_tipo_pessoa | 22.0% | 2 | — | — |
| `corretor_documento` | STRING | CPF ou CNPJ do corretor. Dado classificado: não exponha. | pos_venda.fonte.apolices.corretor_documento | 22.0% | 2545 | — | dado pessoal: omitido |
| `corretor_registro_susep` | STRING | Registro do corretor na SUSEP. | pos_venda.fonte.apolices.corretor_registro_susep | 22.0% | 2518 | — | — |
| `corretor_regional` | STRING | Regional do corretor. | pos_venda.fonte.apolices.corretor_regional | 22.0% | 5 | — | — |
| `corretor_comissao_pct` | DECIMAL | Percentual de comissão do corretor. | pos_venda.fonte.apolices.meses_periodicidade, pos_venda.fonte.apolices.corretor_id | 22.0% | 9 | 0.05 a 45.00 | — |
| `corretor_status` | STRING | Situação do corretor no credenciamento. | pos_venda.fonte.apolices.corretor_status, pos_venda.fonte.apolices.meses_periodicidade | 22.0% | 4 | — | — |
| `corretor_data_credenciamento` | DATE | Data de credenciamento do corretor. | pos_venda.fonte.apolices.corretor_data_credenciamento | 22.0% | 1999 | 2006-11-24 a 2026-09-18 | — |
| `cliente_id` | STRING | Identificador técnico do cliente (use para ligar pendências ao mesmo cliente). | pos_venda.fonte.apolices.numero_apolice, pos_venda.fonte.apolices.cliente_id | 0.01% | 109672 | — | — |
| `cliente_nome` | STRING | Nome do cliente. Dado pessoal (class.name): não exponha em respostas. | pos_venda.fonte.apolices.data_primeira_parcela, pos_venda.fonte.apolices.cliente_nome | 0.01% | 83754 | — | dado pessoal: omitido |
| `cliente_cpf` | STRING | CPF do cliente. Dado pessoal (class.br_cpf): não exponha. | pos_venda.fonte.apolices.cliente_cpf, pos_venda.fonte.apolices.data_primeira_parcela | 0.0% | 109011 | — | dado pessoal: omitido |
| `cliente_data_nascimento` | DATE | Data de nascimento do cliente. Dado pessoal (class.date_of_birth). | pos_venda.fonte.apolices.numero_apolice, pos_venda.fonte.apolices.cliente_data_nascimento | 0.0% | 18159 | — | dado pessoal: omitido |
| `cliente_idade` | INT | Idade do cliente em anos no dia do evento (precisa ser 18 ou mais). Dado pessoal (class.ag | pos_venda.fonte.apolices.meses_periodicidade, pos_venda.fonte.apolices.data_primeira_parcela | 0.0% | 72 | — | dado pessoal: omitido |
| `cliente_sexo` | STRING | Sexo do cliente. Dado pessoal (class.gender): não use para decidir cobrança. | pos_venda.fonte.apolices.numero_apolice, pos_venda.fonte.apolices.data_primeira_parcela | 0.0% | 3 | — | dado pessoal: omitido |
| `cliente_estado_civil` | STRING | Estado civil do cliente. Dado pessoal (class.marital_status). | pos_venda.fonte.apolices.meses_periodicidade, pos_venda.fonte.apolices.numero_apolice | 0.0% | 6 | — | dado pessoal: omitido |
| `cliente_email` | STRING | E-mail do cliente. Dado pessoal (class.email_address): não exponha. | pos_venda.fonte.apolices.cliente_email, pos_venda.fonte.apolices.numero_apolice | 2.83% | 96277 | — | dado pessoal: omitido |
| `cliente_celular` | STRING | Celular do cliente. Dado pessoal (class.phone_number): não exponha. | pos_venda.fonte.apolices.data_primeira_parcela, pos_venda.fonte.apolices.meses_periodicidade | 4.05% | 107580 | — | dado pessoal: omitido |
| `cliente_telefone_fixo` | STRING | Telefone fixo do cliente. Dado pessoal (class.phone_number): não exponha. | pos_venda.fonte.apolices.meses_periodicidade, pos_venda.fonte.apolices.data_primeira_parcela | 44.98% | 58401 | — | dado pessoal: omitido |
| `cliente_rg` | STRING | RG do cliente. Dado pessoal (class.br_rg): não exponha. | pos_venda.fonte.apolices.cliente_rg, pos_venda.fonte.apolices.data_primeira_parcela | 4.97% | 105162 | — | dado pessoal: omitido |
| `cliente_rg_orgao_emissor` | STRING | Órgão emissor do RG. | pos_venda.fonte.apolices.cliente_rg_orgao_emissor | 4.96% | 4 | — | dado pessoal: omitido |
| `cliente_rg_uf_emissor` | STRING | UF emissora do RG. | pos_venda.fonte.apolices.cliente_rg_uf_emissor | 4.96% | 24 | — | dado pessoal: omitido |
| `cliente_rg_data_emissao` | DATE | Data de emissão do RG. | pos_venda.fonte.apolices.meses_periodicidade, pos_venda.fonte.apolices.cliente_rg_data_emissao | 4.96% | 15435 | — | dado pessoal: omitido |
| `cliente_logradouro` | STRING | Logradouro do endereço do cliente. Dado pessoal (class.street_address). | pos_venda.fonte.apolices.cliente_logradouro | 0.0% | 169 | — | dado pessoal: omitido |
| `cliente_numero` | STRING | Número do endereço do cliente. Dado pessoal (class.street_address). | pos_venda.fonte.apolices.cliente_numero | 0.0% | 2788 | — | dado pessoal: omitido |
| `cliente_complemento` | STRING | Complemento do endereço do cliente. Dado pessoal (class.street_address). | pos_venda.fonte.apolices.cliente_complemento | 45.03% | 1831 | — | dado pessoal: omitido |
| `cliente_bairro` | STRING | Bairro do cliente. Dado pessoal (class.location). | pos_venda.fonte.apolices.cliente_bairro | 0.0% | 30 | — | dado pessoal: omitido |
| `cliente_cep` | STRING | CEP do cliente (8 dígitos). Dado pessoal (class.location). | pos_venda.fonte.apolices.cliente_cep, pos_venda.fonte.apolices.numero_apolice | 0.0% | 105251 | — | dado pessoal: omitido |
| `cliente_cidade` | STRING | Cidade do cliente. Dado pessoal (class.location); use em agregados. | pos_venda.fonte.apolices.cliente_cidade | 0.0% | 33 | — | dado pessoal: omitido |
| `cliente_uf` | STRING | UF do cliente (uma das 27 siglas; outra é barrada). | pos_venda.fonte.apolices.numero_apolice, pos_venda.fonte.apolices.data_primeira_parcela | 0.0% | 45 | — | — |
| `cliente_endereco_completo` | STRING | Endereço completo do cliente. Dado pessoal (class.street_address): não exponha. | pos_venda.fonte.apolices.cliente_endereco_completo | 0.0% | 107520 | — | dado pessoal: omitido |
| `cliente_renda_faixa` | STRING | Faixa de renda em salários mínimos. Dado pessoal (class.compensation). | pos_venda.fonte.apolices.cliente_renda_faixa, pos_venda.fonte.apolices.meses_periodicidade | 0.0% | 6 | — | dado pessoal: omitido |
| `cliente_profissao` | STRING | Profissão do cliente. Dado pessoal (class.employment_status). | pos_venda.fonte.apolices.cliente_profissao | 0.0% | 25 | — | dado pessoal: omitido |
| `cliente_fumante` | BOOLEAN | Cliente declarou ser fumante. Dado de saúde (class.health_data): uso restrito. | pos_venda.fonte.apolices.cliente_fumante | 0.0% | 2 | — | dado pessoal: omitido |
| `cliente_data_cadastro` | DATE | Data de cadastro do cliente. | pos_venda.fonte.apolices.cliente_data_cadastro | 0.0% | 2473 | 2019-10-08 a 2026-10-29 | — |
| `tipo_evento` | STRING | Tipo do evento da pendência: NOVA (entrada), ATUALIZACAO (mudança de fase) ou BAIXA (pagam | pos_venda.fonte.apolices.meses_periodicidade, pos_venda.fonte.apolices.data_primeira_parcela | 0.01% | 4 | — | — |
| `data_baixa` | DATE | Data do pagamento da pendência (só em eventos BAIXA). | pos_venda.fonte.apolices.meses_periodicidade, pos_venda.fonte.apolices.numero_apolice | 77.42% | 249 | 2026-05-20 a 2027-01-13 | — |
| `valor_pago` | DECIMAL | Valor pago na baixa em R$ (valor total pendente no dia do pagamento; só em eventos BAIXA). | pos_venda.fonte.apolices.data_primeira_parcela, pos_venda.fonte.apolices.numero_apolice | 77.4% | 47913 | 3.90 a 15483.36 | — |
| `_ingestao_ts` | TIMESTAMP | Momento em que o evento foi gravado no bronze. | — | 0.0% | 14 | 2026-11-19 00:17:57.062652 a 2026-12-12 08:03:43.125194 | — |
| `_lote_id` | STRING | Lote de carga do evento (L + data de extração yyyyMMdd). | pos_venda.fonte.apolices.data_primeira_parcela, pos_venda.fonte.apolices.numero_apolice | 0.0% | 244 | — | — |
| `_origem` | STRING | Origem técnica do evento (CORE_VIDA_SIM = sistema de origem simulado). | — | 0.0% | 1 | — | — |

### Perguntas para o dono (G3)

1. Nenhuma combinação é única. (pendencia_id, data_extracao) repete em 10736 linhas: é duplicata (a silver descarta e vira regra de unicidade) ou são eventos legítimos (e falta uma coluna na chave)?
2. `numero_apolice` (identificador) tem 0.01% de nulos: a linha sem ele é aceita, vai para a quarentena, ou é preenchida por outra fonte?
3. `numero_parcela` (identificador) tem 0.01% de nulos: a linha sem ele é aceita, vai para a quarentena, ou é preenchida por outra fonte?
4. `numero_ultimo_endosso` (identificador) tem 78.77% de nulos: a linha sem ele é aceita, vai para a quarentena, ou é preenchida por outra fonte?
5. `corretor_id` (identificador) tem 22.07% de nulos: a linha sem ele é aceita, vai para a quarentena, ou é preenchida por outra fonte?
6. `cliente_id` (identificador) tem 0.01% de nulos: a linha sem ele é aceita, vai para a quarentena, ou é preenchida por outra fonte?
7. `pendencia_id`, da chave, tem 290 linha(s) nula(s): a linha sem chave vai para a quarentena, ou a chave é outra?
8. `valor_parcela` tem 527 valores negativos: é estorno, ajuste ou erro? Qual a convenção de sinal?
9. `valor_total_pendente` tem 526 valores negativos: é estorno, ajuste ou erro? Qual a convenção de sinal?
10. Não há coluna de moeda. Todos os valores estão em reais?
11. `valor_total_pendente` = valor_parcela + valor_multa + valor_juros vale em 99.95% das linhas. As outras 849 são erro ou outra regra?
12. `valor_total_pendente` = valor_multa + valor_juros + valor_premio_periodico vale em 99.89% das linhas. As outras 1945 são erro ou outra regra?
13. valor_total_pendente são saldo (posição): confirma que não se somam entre datas?

## `pos_venda.fonte.apolices`

**Linhas:** 260.482 · **Colunas:** 74

### Como a base foi criada (metadados e linhagem)

- **Descrição** [UC]: Cadastro de apolices do sistema de origem simulado (apolice, cliente, corretor, ponto de venda). Base do gerador diario de pendencias.
- **Tipo** [UC]: MANAGED · **tags**: tipo_ativo=cadastro_fonte, entidade=apolice, atualizacao=carga_unica, Pós-venda/Clientes e apólices=, contem_dado_pessoal=sim, contem_dado_sensivel=sim, domain=pos_venda, data_owner=financeiro_pos_venda, subject_area=carteira
- **Chave declarada** [UC]: nenhuma · **FKs declaradas**: nenhuma
- **Escrita por** [linhagem]: JOB
- **Vem de** [linhagem]: pos_venda.landing.pagamentos_pendentes_one_table
- **Quem lê** [linhagem]: JOB, pos_venda.bronze.pagamentos_pendentes_eventos
- **Colunas com origem registrada** [linhagem]: 74 de 74

### Grão e chave proposta

- **Grão** [SQL]: uma linha por numero_apolice: cadastro ou fato sem data na chave.
- **Chave proposta** [SQL]: (numero_apolice).

| Combinação testada | Distintos | Linhas repetidas |
|---|---|---|
| (numero_apolice) | 260.482 | 0 |
| (numero_apolice, cliente_data_cadastro) | 260.482 | 0 |
| (numero_apolice, data_emissao) | 260.482 | 0 |
| (numero_apolice, data_inicio_vigencia) | 260.482 | 0 |
| (numero_apolice, data_primeira_parcela) | 260.482 | 0 |
| (cliente_id, cliente_data_cadastro) | 140.474 | 120.008 |
| (data_emissao, cliente_id) | 260.406 | 76 |
| (data_inicio_vigencia, cliente_id) | 260.406 | 76 |
| (cliente_id, data_primeira_parcela) | 260.410 | 72 |
| (numero_apolice, data_fim_vigencia_atual) | 260.482 | 0 |
| (data_fim_vigencia_atual, cliente_id) | 259.967 | 515 |
| (cliente_numero, cliente_data_cadastro) | 134.548 | 125.934 |

### Ótica financeira

| Coluna | Tipo | Nulos [SQL] | Negativos [SQL] | Zeros [SQL] | Centavos quebrados [SQL] | Comportamento proposto [hipótese] |
|---|---|---|---|---|---|---|
| `valor_premio_periodico` | DECIMAL | 0 | 0 | 0 | 0 | fluxo (aditivo) |
| `capital_segurado_total` | DECIMAL | 0 | 0 | 0 | 0 | fluxo (aditivo) |

- não há coluna de moeda: a moeda é implícita

### Colunas

| Coluna | Tipo | Descrição [UC] | Vem de [linhagem] | Nulos [SQL] | Distintos (aprox.) [SQL] | Faixa [SQL] | Domínio [SQL] |
|---|---|---|---|---|---|---|---|
| `numero_apolice` | STRING | Número da apólice de vida (ex.: VID000289125). | pos_venda.landing.pagamentos_pendentes_one_table.numero_apolice | 0.0% | 245906 | — | — |
| `ramo` | STRING | Ramo de seguro (vida). | pos_venda.landing.pagamentos_pendentes_one_table.ramo | 0.0% | 1 | — | VIDA_INDIVIDUAL (260482) |
| `status_apolice` | STRING | Status da apólice: ATIVA, SUSPENSA, REDUZIDA ou CANCELADA_INADIMPLENCIA. | pos_venda.landing.pagamentos_pendentes_one_table.status_apolice | 0.0% | 4 | — | ATIVA (208565), SUSPENSA (25886), CANCELADA_INADIMPLENCIA (13126), REDUZIDA (12905) |
| `produto_codigo` | STRING | Código do produto de vida (ex.: VID-ESS). | pos_venda.landing.pagamentos_pendentes_one_table.produto_codigo | 0.0% | 8 | — | VID-ESS (72888), VID-COM (57701), VID-FAM (36286), VID-INT (25773), VID-DGR (20786), VID-PRE (18364), VID-REN (15620), VID-RES (13064) |
| `produto_nome` | STRING | Nome do produto de vida (ex.: Vida Essencial). | pos_venda.landing.pagamentos_pendentes_one_table.produto_nome | 0.0% | 8 | — | dado pessoal: omitido |
| `categoria_produto` | STRING | Categoria do produto: TEMPORARIO, VITALICIO, FAMILIAR, RENDA, DOENCAS_GRAVES, PREMIUM ou R | pos_venda.landing.pagamentos_pendentes_one_table.categoria_produto | 0.0% | 7 | — | TEMPORARIO (130589), FAMILIAR (36286), VITALICIO (25773), DOENCAS_GRAVES (20786), PREMIUM (18364), RENDA (15620), RESGATAVEL (13064) |
| `canal_venda` | STRING | Canal de venda da apólice: CORRETOR, BANCASSURANCE, DIGITAL ou TELEVENDAS. | pos_venda.landing.pagamentos_pendentes_one_table.canal_venda | 0.0% | 4 | — | CORRETOR (151250), BANCASSURANCE (51975), DIGITAL (36468), TELEVENDAS (20789) |
| `data_emissao` | DATE | Data de emissão da apólice. | pos_venda.landing.pagamentos_pendentes_one_table.data_emissao | 0.0% | 2452 | 2019-10-27 a 2026-10-29 | — |
| `data_inicio_vigencia` | DATE | Início da vigência da apólice. | pos_venda.landing.pagamentos_pendentes_one_table.data_inicio_vigencia | 0.0% | 2452 | 2019-10-27 a 2026-10-29 | — |
| `data_fim_vigencia_atual` | DATE | Fim da vigência atual da apólice. | pos_venda.landing.pagamentos_pendentes_one_table.data_fim_vigencia_atual | 0.0% | 390 | 2026-11-19 a 2027-11-18 | — |
| `periodicidade_pagamento` | STRING | Periodicidade do prêmio: MENSAL, TRIMESTRAL, SEMESTRAL ou ANUAL. | pos_venda.landing.pagamentos_pendentes_one_table.periodicidade_pagamento | 0.0% | 4 | — | MENSAL (213283), TRIMESTRAL (20858), SEMESTRAL (15153), ANUAL (11188) |
| `meses_periodicidade` | INT | Meses entre parcelas (1, 3, 6 ou 12). | pos_venda.landing.pagamentos_pendentes_one_table.meses_periodicidade | 0.0% | 4 | 1 a 12 | 1 (213283), 3 (20858), 6 (15153), 12 (11188) |
| `forma_pagamento` | STRING | Forma de pagamento: DEBITO_CONTA, BOLETO, CARTAO_CREDITO ou PIX_AUTOMATICO (valores fora d | pos_venda.landing.pagamentos_pendentes_one_table.forma_pagamento | 0.0% | 4 | — | DEBITO_CONTA (103829), CARTAO_CREDITO (70516), BOLETO (65327), PIX_AUTOMATICO (20810) |
| `valor_premio_periodico` | DECIMAL | Valor do prêmio por parcela em R$. | pos_venda.landing.pagamentos_pendentes_one_table.valor_premio_periodico | 0.0% | 28130 | 3.82 a 14892.62 | — |
| `capital_segurado_principal` | DECIMAL | Capital segurado da cobertura principal em R$. | pos_venda.landing.pagamentos_pendentes_one_table.capital_segurado_principal | 0.0% | 7 | 50000.00 a 1000000.00 | 100000.00 (65349), 150000.00 (52502), 200000.00 (46557), 300000.00 (38993), 50000.00 (26079), 500000.00 (23204), 1000000.00 (7798) |
| `capital_segurado_total` | DECIMAL | Capital segurado somando todas as coberturas em R$. | pos_venda.landing.pagamentos_pendentes_one_table.capital_segurado_total | 0.0% | 45 | 50000.00 a 2800000.00 | — |
| `cobertura_principal_codigo` | STRING | Código da cobertura principal do produto. | pos_venda.landing.pagamentos_pendentes_one_table.cobertura_principal_codigo | 0.0% | 3 | — | MORTE (224076), DGR (20786), DIT (15620) |
| `cobertura_principal_nome` | STRING | Nome da cobertura principal do produto. | pos_venda.landing.pagamentos_pendentes_one_table.cobertura_principal_nome | 0.0% | 3 | — | dado pessoal: omitido |
| `possui_ipta` | BOOLEAN | Apólice tem a cobertura IPTA (invalidez permanente total ou parcial por acidente). | pos_venda.landing.pagamentos_pendentes_one_table.possui_ipta | 0.0% | 2 | — | false (143438), true (117044) |
| `possui_ifpd` | BOOLEAN | Apólice tem a cobertura IFPD (invalidez funcional permanente por doença). | pos_venda.landing.pagamentos_pendentes_one_table.possui_ifpd | 0.0% | 2 | — | false (182522), true (77960) |
| `possui_doencas_graves` | BOOLEAN | Apólice tem a cobertura de doenças graves. | pos_venda.landing.pagamentos_pendentes_one_table.possui_doencas_graves | 0.0% | 2 | — | false (212631), true (47851) |
| `possui_dit` | BOOLEAN | Apólice tem a cobertura DIT (diária por incapacidade temporária). | pos_venda.landing.pagamentos_pendentes_one_table.possui_dit | 0.0% | 2 | — | false (216812), true (43670) |
| `possui_assistencia_funeral` | BOOLEAN | Apólice tem assistência funeral. | pos_venda.landing.pagamentos_pendentes_one_table.possui_assistencia_funeral | 0.0% | 2 | — | true (143543), false (116939) |
| `qtd_coberturas` | INT | Quantidade de coberturas da apólice. | pos_venda.landing.pagamentos_pendentes_one_table.qtd_coberturas | 0.0% | 6 | 1 a 6 | — |
| `qtd_endossos` | INT | Quantidade de endossos (alterações) da apólice. | pos_venda.landing.pagamentos_pendentes_one_table.qtd_endossos | 0.0% | 4 | 0 a 3 | — |
| `numero_ultimo_endosso` | STRING | Número do último endosso da apólice. | pos_venda.landing.pagamentos_pendentes_one_table.numero_ultimo_endosso | 79.28% | 54177 | — | — |
| `tipo_ultimo_endosso` | STRING | Tipo do último endosso (ex.: ALTERACAO_CAPITAL, REAJUSTE_ANUAL). | pos_venda.landing.pagamentos_pendentes_one_table.tipo_ultimo_endosso | 79.28% | 7 | — | — |
| `data_ultimo_endosso` | DATE | Data do último endosso da apólice. | pos_venda.landing.pagamentos_pendentes_one_table.data_ultimo_endosso | 79.28% | 2343 | 2019-12-09 a 2026-11-12 | — |
| `qtd_beneficiarios` | INT | Quantidade de beneficiários da apólice. | pos_venda.landing.pagamentos_pendentes_one_table.qtd_beneficiarios | 0.0% | 4 | 1 a 4 | — |
| `parentesco_beneficiario_principal` | STRING | Parentesco do beneficiário principal com o segurado. | pos_venda.landing.pagamentos_pendentes_one_table.parentesco_beneficiario_principal | 0.0% | 5 | — | — |
| `ponto_venda_codigo` | STRING | Código do ponto de venda. | pos_venda.landing.pagamentos_pendentes_one_table.ponto_venda_codigo | 0.0% | 1181 | — | — |
| `ponto_venda_nome` | STRING | Nome do ponto de venda (escritório, agência, plataforma ou central). | pos_venda.landing.pagamentos_pendentes_one_table.ponto_venda_nome | 0.0% | 521 | — | dado pessoal: omitido |
| `ponto_venda_tipo` | STRING | Tipo do ponto de venda: ESCRITORIO_CORRETOR, AGENCIA_BANCARIA, plataforma digital ou telev | pos_venda.landing.pagamentos_pendentes_one_table.ponto_venda_tipo | 0.0% | 4 | — | — |
| `ponto_venda_cidade` | STRING | Cidade do ponto de venda. | pos_venda.landing.pagamentos_pendentes_one_table.ponto_venda_cidade | 0.0% | 33 | — | — |
| `ponto_venda_uf` | STRING | UF do ponto de venda. | pos_venda.landing.pagamentos_pendentes_one_table.ponto_venda_uf | 0.0% | 24 | — | — |
| `ponto_venda_regional` | STRING | Regional comercial do ponto de venda. | pos_venda.landing.pagamentos_pendentes_one_table.ponto_venda_regional | 0.0% | 5 | — | — |
| `corretor_id` | STRING | Identificador do corretor (nulo em vendas DIGITAL e TELEVENDAS; NAO_INFORMADO na gold). | pos_venda.landing.pagamentos_pendentes_one_table.corretor_id | 21.98% | 2513 | — | — |
| `corretor_nome` | STRING | Nome do corretor. Dado classificado (class.name): não exponha em relatórios. | pos_venda.landing.pagamentos_pendentes_one_table.corretor_nome | 21.98% | 1026 | — | dado pessoal: omitido |
| `corretor_tipo_pessoa` | STRING | Tipo de pessoa do corretor: PF ou PJ. | pos_venda.landing.pagamentos_pendentes_one_table.corretor_tipo_pessoa | 21.98% | 2 | — | — |
| `corretor_documento` | STRING | CPF ou CNPJ do corretor. Dado classificado: não exponha. | pos_venda.landing.pagamentos_pendentes_one_table.corretor_documento | 21.98% | 2545 | — | dado pessoal: omitido |
| `corretor_registro_susep` | STRING | Registro do corretor na SUSEP. | pos_venda.landing.pagamentos_pendentes_one_table.corretor_registro_susep | 21.98% | 2518 | — | — |
| `corretor_regional` | STRING | Regional do corretor. | pos_venda.landing.pagamentos_pendentes_one_table.corretor_regional | 21.98% | 5 | — | — |
| `corretor_comissao_pct` | DECIMAL | Percentual de comissão do corretor. | pos_venda.landing.pagamentos_pendentes_one_table.corretor_comissao_pct | 21.98% | 8 | 0.05 a 0.30 | — |
| `corretor_status` | STRING | Situação do corretor no credenciamento. | pos_venda.landing.pagamentos_pendentes_one_table.corretor_status | 21.98% | 3 | — | — |
| `corretor_data_credenciamento` | DATE | Data de credenciamento do corretor. | pos_venda.landing.pagamentos_pendentes_one_table.corretor_data_credenciamento | 21.98% | 1999 | 2006-11-24 a 2026-09-18 | — |
| `cliente_id` | STRING | Identificador técnico do cliente (use para ligar pendências ao mesmo cliente). | pos_venda.landing.pagamentos_pendentes_one_table.cliente_id | 0.0% | 139038 | — | — |
| `cliente_nome` | STRING | Nome do cliente. Dado pessoal (class.name): não exponha em respostas. | pos_venda.landing.pagamentos_pendentes_one_table.cliente_nome | 0.0% | 99603 | — | dado pessoal: omitido |
| `cliente_cpf` | STRING | CPF do cliente. Dado pessoal (class.br_cpf): não exponha. | pos_venda.landing.pagamentos_pendentes_one_table.cliente_cpf | 0.0% | 137366 | — | dado pessoal: omitido |
| `cliente_data_nascimento` | DATE | Data de nascimento do cliente. Dado pessoal (class.date_of_birth). | pos_venda.landing.pagamentos_pendentes_one_table.cliente_data_nascimento | 0.0% | 18258 | — | dado pessoal: omitido |
| `cliente_sexo` | STRING | Sexo do cliente. Dado pessoal (class.gender): não use para decidir cobrança. | pos_venda.landing.pagamentos_pendentes_one_table.cliente_sexo | 0.0% | 2 | — | dado pessoal: omitido |
| `cliente_estado_civil` | STRING | Estado civil do cliente. Dado pessoal (class.marital_status). | pos_venda.landing.pagamentos_pendentes_one_table.cliente_estado_civil | 0.0% | 5 | — | dado pessoal: omitido |
| `cliente_email` | STRING | E-mail do cliente. Dado pessoal (class.email_address): não exponha. | pos_venda.landing.pagamentos_pendentes_one_table.cliente_email | 2.47% | 127602 | — | dado pessoal: omitido |
| `cliente_celular` | STRING | Celular do cliente. Dado pessoal (class.phone_number): não exponha. | pos_venda.landing.pagamentos_pendentes_one_table.cliente_celular | 4.02% | 143677 | — | dado pessoal: omitido |
| `cliente_telefone_fixo` | STRING | Telefone fixo do cliente. Dado pessoal (class.phone_number): não exponha. | pos_venda.landing.pagamentos_pendentes_one_table.cliente_telefone_fixo | 45.01% | 74503 | — | dado pessoal: omitido |
| `cliente_rg` | STRING | RG do cliente. Dado pessoal (class.br_rg): não exponha. | pos_venda.landing.pagamentos_pendentes_one_table.cliente_rg | 4.99% | 137464 | — | dado pessoal: omitido |
| `cliente_rg_orgao_emissor` | STRING | Órgão emissor do RG. | pos_venda.landing.pagamentos_pendentes_one_table.cliente_rg_orgao_emissor | 4.99% | 4 | — | dado pessoal: omitido |
| `cliente_rg_uf_emissor` | STRING | UF emissora do RG. | pos_venda.landing.pagamentos_pendentes_one_table.cliente_rg_uf_emissor | 4.99% | 24 | — | dado pessoal: omitido |
| `cliente_rg_data_emissao` | DATE | Data de emissão do RG. | pos_venda.landing.pagamentos_pendentes_one_table.cliente_rg_data_emissao | 4.99% | 15792 | — | dado pessoal: omitido |
| `cliente_logradouro` | STRING | Logradouro do endereço do cliente. Dado pessoal (class.street_address). | pos_venda.landing.pagamentos_pendentes_one_table.cliente_logradouro | 0.0% | 169 | — | dado pessoal: omitido |
| `cliente_numero` | STRING | Número do endereço do cliente. Dado pessoal (class.street_address). | pos_venda.landing.pagamentos_pendentes_one_table.cliente_numero | 0.0% | 2788 | — | dado pessoal: omitido |
| `cliente_complemento` | STRING | Complemento do endereço do cliente. Dado pessoal (class.street_address). | pos_venda.landing.pagamentos_pendentes_one_table.cliente_complemento | 45.0% | 1834 | — | dado pessoal: omitido |
| `cliente_bairro` | STRING | Bairro do cliente. Dado pessoal (class.location). | pos_venda.landing.pagamentos_pendentes_one_table.cliente_bairro | 0.0% | 30 | — | dado pessoal: omitido |
| `cliente_cep` | STRING | CEP do cliente (8 dígitos). Dado pessoal (class.location). | pos_venda.landing.pagamentos_pendentes_one_table.cliente_cep | 0.0% | 134067 | — | dado pessoal: omitido |
| `cliente_cidade` | STRING | Cidade do cliente. Dado pessoal (class.location); use em agregados. | pos_venda.landing.pagamentos_pendentes_one_table.cliente_cidade | 0.0% | 33 | — | dado pessoal: omitido |
| `cliente_uf` | STRING | UF do cliente (uma das 27 siglas; outra é barrada). | pos_venda.landing.pagamentos_pendentes_one_table.cliente_uf | 0.0% | 43 | — | — |
| `cliente_endereco_completo` | STRING | Endereço completo do cliente. Dado pessoal (class.street_address): não exponha. | pos_venda.landing.pagamentos_pendentes_one_table.cliente_endereco_completo | 0.0% | 137596 | — | dado pessoal: omitido |
| `cliente_renda_faixa` | STRING | Faixa de renda em salários mínimos. Dado pessoal (class.compensation). | pos_venda.landing.pagamentos_pendentes_one_table.cliente_renda_faixa | 0.0% | 5 | — | dado pessoal: omitido |
| `cliente_profissao` | STRING | Profissão do cliente. Dado pessoal (class.employment_status). | pos_venda.landing.pagamentos_pendentes_one_table.cliente_profissao | 0.0% | 25 | — | dado pessoal: omitido |
| `cliente_fumante` | BOOLEAN | Cliente declarou ser fumante. Dado de saúde (class.health_data): uso restrito. | pos_venda.landing.pagamentos_pendentes_one_table.cliente_fumante | 0.0% | 2 | — | dado pessoal: omitido |
| `cliente_data_cadastro` | DATE | Data de cadastro do cliente. | pos_venda.landing.pagamentos_pendentes_one_table.cliente_data_cadastro | 0.0% | 2473 | 2019-10-08 a 2026-10-29 | — |
| `dia_vencimento` | INT | Dia do mês em que as parcelas da apólice vencem. | pos_venda.landing.pagamentos_pendentes_one_table.numero_apolice, pos_venda.landing.pagamentos_pendentes_one_table.dia_vencimento | 0.0% | 29 | 1 a 28 | — |
| `data_primeira_parcela` | DATE | Data de vencimento da primeira parcela da apólice. | pos_venda.landing.pagamentos_pendentes_one_table.data_emissao, pos_venda.landing.pagamentos_pendentes_one_table.dia_vencimento | 0.0% | 2254 | 2019-11-06 a 2026-12-07 | — |
| `perfil_pagador` | STRING | Perfil de pagamento da apólice na origem: BOM, REGULAR ou CRONICO. | pos_venda.landing.pagamentos_pendentes_one_table.numero_apolice | 0.0% | 3 | — | — |
| `p_inadimplencia` | DECIMAL | Probabilidade de atraso usada pela simulação conforme o perfil pagador. | pos_venda.landing.pagamentos_pendentes_one_table.numero_apolice | 0.0% | 3 | 0.02 a 0.88 | — |

### Perguntas para o dono (G3)

1. A chave proposta é (numero_apolice). Ela representa o negócio, ou é coincidência dos dados?
2. `numero_ultimo_endosso` (identificador) tem 79.28% de nulos: a linha sem ele é aceita, vai para a quarentena, ou é preenchida por outra fonte?
3. `corretor_id` (identificador) tem 21.98% de nulos: a linha sem ele é aceita, vai para a quarentena, ou é preenchida por outra fonte?
4. Não há coluna de moeda. Todos os valores estão em reais?

## Conferência pela Genie (N28)

Espaço `01f1f63a7646124ba32bd03c152c6671` (C29, opção A: a bronze e o cadastro, fora do grupo da C01). Cada pergunta tem um SQL de referência só de agregado; o SQL que a Genie gerou rodou de novo e o resultado inteiro foi comparado com o de referência. Bateu: 5 · descartadas: 0. Das descartadas não se guarda o que a Genie devolveu.

| Pergunta | Agregado | Selo |
|---|---|---|
| Quantas linhas da tabela pagamentos_pendentes_eventos têm valor_parcela negativo (menor que zero)? | linhas=527 | **[Genie conferida]** |
| Quantas linhas da tabela pagamentos_pendentes_eventos têm valor_total_pendente negativo (menor que zero)? | linhas=526 | **[Genie conferida]** |
| Quantas linhas há na tabela pagamentos_pendentes_eventos por combinação de status_cobranca e status_apolice? Inclua os nulos como um grupo. | status_cobranca=PENDENTE, status_apolice=REDUZIDA, linhas=32952; status_cobranca=EM_COBRANCA, status_apolice=ATIVA, linhas=425135; status_cobranca=PENDENTE, status_apolice=SUSPENSA, linhas=66435; status_cobranca=PENDENTE, status_apolice=CANCELADA_INADIMPLENCIA, linhas=33688; status_cobranca=EM_COBRANCA, status_apolice=SUSPENSA, linhas=53065; status_cobranca=EM_COBRANCA, status_apolice=REDUZIDA, linhas=26449; status_cobranca=PENDENTE, status_apolice=ATIVA, linhas=532437; status_cobranca=EM_COBRANCA, status_apolice=CANCELADA_INADIMPLENCIA, linhas=27023; status_cobranca=PROMESSA_PAGAMENTO, status_apolice=CANCELADA_INADIMPLENCIA, linhas=3134; status_cobranca=COBRANCA_EXTERNA, status_apolice=REDUZIDA, linhas=1652; status_cobranca=pendente, status_apolice=REDUZIDA, linhas=11; status_cobranca=PROMESSA_PAGAMENTO, status_apolice=REDUZIDA, linhas=3111; … mais 39 grupo(s) | **[Genie conferida]** |
| Em quantas linhas da tabela pagamentos_pendentes_eventos o valor_total_pendente difere de valor_parcela + valor_multa + valor_juros em mais de 0.01 (em valor absoluto), tratando valor nulo como zero? | linhas=849 | **[Genie conferida]** |
| Em quantas linhas da tabela pagamentos_pendentes_eventos o valor_total_pendente difere de valor_multa + valor_juros + valor_premio_periodico em mais de 0.01 (em valor absoluto), tratando valor nulo como zero? | linhas=1945 | **[Genie conferida]** |

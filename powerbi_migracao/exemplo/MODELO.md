# Modelo semântico · Pós-venda · negócio (exemplo fictício)

8 tabelas, 51 medidas (42 usadas no relatório) e 12 relações.

## Relações

| De (muitos) | Para (um) | Ativa | Filtra nos dois sentidos |
|---|---|---|---|
| Carteira diária.Produto | Produto.Produto | sim | não |
| Carteira diária.Canal de venda | Canal de venda.Canal de venda | sim | não |
| Carteira diária.Forma de pagamento | Forma de pagamento.Forma de pagamento | sim | não |
| Recuperação.Produto | Produto.Produto | sim | não |
| Recuperação.Canal de venda | Canal de venda.Canal de venda | sim | não |
| Recuperação.Forma de pagamento | Forma de pagamento.Forma de pagamento | sim | não |
| Safras.Produto | Produto.Produto | sim | não |
| Safras.Canal de venda | Canal de venda.Canal de venda | sim | não |
| Safras.Forma de pagamento | Forma de pagamento.Forma de pagamento | sim | não |
| Carteira diária.Data | Calendário.Data | sim | não |
| Recuperação.Data da baixa | Calendário.Data | sim | não |
| Qualidade.Dia | Calendário.Data | sim | não |

## Medidas

| Medida | Tabela | Usada | Formato | DAX |
|---|---|---|---|---|
| Data da foto | Carteira diária | sim | dd/mm/yyyy | `CALCULATE ( MAX ( 'Carteira diária'[Data] ), ALL ( 'Carteira diária' ), VALUES ( 'Calendário'[Data] ) )` |
| Saldo em aberto | Carteira diária | sim | R$ #,0.00 | `VAR _d = [Data da foto] RETURN IF ( NOT ISBLANK ( _d ), CALCULATE ( SUM ( 'Carteira diária'[saldo_em_aberto] ), REMOVEFILTERS ( 'Calendário' ), 'Calendário'[Data] = _d ) )` |
| Pendências em aberto | Carteira diária | sim | #,0 | `VAR _d = [Data da foto] RETURN IF ( NOT ISBLANK ( _d ), CALCULATE ( SUM ( 'Carteira diária'[pendencias_em_aberto] ), REMOVEFILTERS ( 'Calendário' ), 'Calendário'[Data] = _d ) )` |
| Valor das parcelas em aberto | Carteira diária | não | R$ #,0.00 | `VAR _d = [Data da foto] RETURN IF ( NOT ISBLANK ( _d ), CALCULATE ( SUM ( 'Carteira diária'[valor_parcelas_em_aberto] ), REMOVEFILTERS ( 'Calendário' ), 'Calendário'[Data] = _d ) )` |
| Multa e juros em aberto | Carteira diária | sim | R$ #,0.00 | `VAR _d = [Data da foto] RETURN IF ( NOT ISBLANK ( _d ), CALCULATE ( SUM ( 'Carteira diária'[multa_juros_em_aberto] ), REMOVEFILTERS ( 'Calendário' ), 'Calendário'[Data] = _d ) )` |
| Saldo acima de 60 dias | Carteira diária | sim | R$ #,0.00 | `VAR _d = [Data da foto] RETURN IF ( NOT ISBLANK ( _d ), CALCULATE ( SUM ( 'Carteira diária'[saldo_acima_60_dias] ), REMOVEFILTERS ( 'Calendário' ), 'Calendário'[Data] = _d ) )` |
| Saldo em cobrança externa | Carteira diária | não | R$ #,0.00 | `VAR _d = [Data da foto] RETURN IF ( NOT ISBLANK ( _d ), CALCULATE ( SUM ( 'Carteira diária'[saldo_cobranca_externa] ), REMOVEFILTERS ( 'Calendário' ), 'Calendário'[Data] = _d ) )` |
| % do saldo acima de 60 dias | Carteira diária | sim | 0.0% | `DIVIDE ( [Saldo acima de 60 dias], [Saldo em aberto] )` |
| Ticket médio da pendência | Carteira diária | sim | R$ #,0.00 | `DIVIDE ( [Saldo em aberto], [Pendências em aberto] )` |
| Saldo 30 dias antes | Carteira diária | sim | R$ #,0.00 | `VAR _d = [Data da foto] RETURN IF ( NOT ISBLANK ( _d ), CALCULATE ( SUM ( 'Carteira diária'[saldo_em_aberto] ), REMOVEFILTERS ( 'Calendário' ), 'Calendário'[Data] = _d - 30 ) )` |
| Pendências 30 dias antes | Carteira diária | sim | #,0 | `VAR _d = [Data da foto] RETURN IF ( NOT ISBLANK ( _d ), CALCULATE ( SUM ( 'Carteira diária'[pendencias_em_aberto] ), REMOVEFILTERS ( 'Calendário' ), 'Calendário'[Data] = _d - 30 ) )` |
| Multa e juros 30 dias antes | Carteira diária | sim | R$ #,0.00 | `VAR _d = [Data da foto] RETURN IF ( NOT ISBLANK ( _d ), CALCULATE ( SUM ( 'Carteira diária'[multa_juros_em_aberto] ), REMOVEFILTERS ( 'Calendário' ), 'Calendário'[Data] = _d - 30 ) )` |
| Saldo acima de 60 dias 30 dias antes | Carteira diária | não | R$ #,0.00 | `VAR _d = [Data da foto] RETURN IF ( NOT ISBLANK ( _d ), CALCULATE ( SUM ( 'Carteira diária'[saldo_acima_60_dias] ), REMOVEFILTERS ( 'Calendário' ), 'Calendário'[Data] = _d - 30 ) )` |
| % acima de 60 dias 30 dias antes | Carteira diária | não | 0.0% | `DIVIDE ( [Saldo acima de 60 dias 30 dias antes], [Saldo 30 dias antes] )` |
| Ticket médio 30 dias antes | Carteira diária | sim | R$ #,0.00 | `DIVIDE ( [Saldo 30 dias antes], [Pendências 30 dias antes] )` |
| Fechamento do mês anterior | Carteira diária | sim | R$ #,0.00 | `VAR _d = [Data da foto] RETURN IF ( NOT ISBLANK ( _d ), CALCULATE ( SUM ( 'Carteira diária'[saldo_em_aberto] ), REMOVEFILTERS ( 'Calendário' ), 'Calendário'[Data] = EOMONTH ( _d, -1 ) ) )` |
| Saldo no início do mês | Carteira diária | sim | R$ #,0.00 | `VAR _d = [Data da foto] VAR _ini = CALCULATE ( MIN ( 'Carteira diária'[Data] ), ALL ( 'Carteira diária' ), DATESBETWEEN ( 'Calendário'[Data], EOMONTH ( _d, -1 ) + 1, _d ) ) RETURN IF ( NOT ISBLANK ( _d ), CALCULATE ( SUM ( 'Carteira diária'[saldo_em_aberto] ), REMOVEFILTERS ( 'Calendário' ), 'Calendário'[Data] = _ini ) )` |
| Variação mensal do saldo | Carteira diária | sim | 0.0% | `DIVIDE ( [Saldo em aberto] - [Fechamento do mês anterior], [Fechamento do mês anterior] )` |
| Crescimento da carteira no mês | Carteira diária | não | R$ #,0.00 | `IF ( NOT ISBLANK ( [Saldo em aberto] ), [Saldo em aberto] - [Saldo no início do mês] )` |
| Rótulo saldo | Carteira diária | sim | — | `VAR _a = [Saldo em aberto] VAR _b = [Saldo 30 dias antes] RETURN IF ( NOT ISBLANK ( _a ) && NOT ISBLANK ( _b ), FORMAT ( DIVIDE ( _a - _b, _b ), "+0.0%;-0.0%" ) & " vs. 30 dias antes" )` |
| Rótulo pendências | Carteira diária | sim | — | `VAR _a = [Pendências em aberto] VAR _b = [Pendências 30 dias antes] RETURN IF ( NOT ISBLANK ( _a ) && NOT ISBLANK ( _b ), FORMAT ( DIVIDE ( _a - _b, _b ), "+0.0%;-0.0%" ) & " vs. 30 dias antes" )` |
| Rótulo ticket | Carteira diária | sim | — | `VAR _a = [Ticket médio da pendência] VAR _b = [Ticket médio 30 dias antes] RETURN IF ( NOT ISBLANK ( _a ) && NOT ISBLANK ( _b ), FORMAT ( DIVIDE ( _a - _b, _b ), "+0.0%;-0.0%" ) & " vs. 30 dias antes" )` |
| Rótulo multa e juros | Carteira diária | sim | — | `VAR _a = [Multa e juros em aberto] VAR _b = [Multa e juros 30 dias antes] RETURN IF ( NOT ISBLANK ( _a ) && NOT ISBLANK ( _b ), FORMAT ( DIVIDE ( _a - _b, _b ), "+0.0%;-0.0%" ) & " vs. 30 dias antes" )` |
| Rótulo acima de 60 dias | Carteira diária | não | — | `VAR _a = [% do saldo acima de 60 dias] VAR _b = [% acima de 60 dias 30 dias antes] RETURN IF ( NOT ISBLANK ( _a ) && NOT ISBLANK ( _b ), FORMAT ( ( _a - _b ) * 100, "+0.0;-0.0" ) & " p.p. vs. 30 dias antes" )` |
| Eventos recebidos | Qualidade | sim | #,0 | `SUM ( 'Qualidade'[eventos_recebidos] )` |
| Eventos aptos | Qualidade | sim | #,0 | `SUM ( 'Qualidade'[eventos_aptos] )` |
| Eventos barrados | Qualidade | sim | #,0 | `SUM ( 'Qualidade'[eventos_barrados] )` |
| Eventos duplicados | Qualidade | não | #,0 | `SUM ( 'Qualidade'[eventos_duplicados] )` |
| E-mail ausente | Qualidade | sim | #,0 | `SUM ( 'Qualidade'[email_ausente] )` |
| CPF inválido | Qualidade | sim | #,0 | `SUM ( 'Qualidade'[cpf_invalido] )` |
| CEP malformado | Qualidade | sim | #,0 | `SUM ( 'Qualidade'[cep_malformado] )` |
| Forma de pagamento não cadastrada | Qualidade | sim | #,0 | `SUM ( 'Qualidade'[forma_pagamento_nao_cadastrada] )` |
| Taxa de barrados | Qualidade | sim | 0.0% | `DIVIDE ( [Eventos barrados], [Eventos recebidos] )` |
| Valor recuperado | Recuperação | sim | R$ #,0.00 | `SUM ( 'Recuperação'[valor_recuperado] )` |
| Pendências pagas | Recuperação | sim | #,0 | `SUM ( 'Recuperação'[pendencias_pagas] )` |
| Multa e juros recebidos | Recuperação | sim | R$ #,0.00 | `SUM ( 'Recuperação'[multa_juros_recebidos] )` |
| Ticket médio recuperado | Recuperação | sim | R$ #,0.00 | `DIVIDE ( [Valor recuperado], [Pendências pagas] )` |
| Recuperado no mês anterior | Recuperação | sim | R$ #,0.00 | `CALCULATE ( [Valor recuperado], DATEADD ( 'Calendário'[Data], -1, MONTH ) )` |
| Variação mensal do recuperado | Recuperação | sim | 0.0% | `DIVIDE ( [Valor recuperado] - [Recuperado no mês anterior], [Recuperado no mês anterior] )` |
| Recuperado acumulado no ano | Recuperação | sim | R$ #,0.00 | `TOTALYTD ( [Valor recuperado], 'Calendário'[Data] )` |
| Variação mensal do recuperado (último mês completo) | Recuperação | não | 0.0% | `VAR _ultima = CALCULATE ( MAX ( 'Recuperação'[Data da baixa] ), ALL ( 'Recuperação' ) ) VAR _fim = IF ( _ultima = EOMONTH ( _ultima, 0 ), _ultima, EOMONTH ( _ultima, -1 ) ) RETURN CALCULATE ( [Variação mensal do recuperado], REMOVEFILTERS ( 'Calendário' ), DATESBETWEEN ( 'Calendário'[Data], EOMONTH ( _fim, -1 ) + 1, _fim ) )` |
| Mês completo | Recuperação | sim | — | `VAR _ultima = CALCULATE ( MAX ( 'Recuperação'[Data da baixa] ), ALL ( 'Recuperação' ) ) RETURN IF ( NOT ISBLANK ( [Valor recuperado] ), IF ( MAX ( 'Calendário'[Data] ) <= _ultima, "Sim", "Não" ) )` |
| Valor recuperado nos 7 dias anteriores | Recuperação | sim | R$ #,0.00 | `IF ( NOT ISBLANK ( [Valor recuperado] ), VAR _d = MAX ( 'Calendário'[Data] ) RETURN CALCULATE ( [Valor recuperado], REMOVEFILTERS ( 'Calendário' ), DATESBETWEEN ( 'Calendário'[Data], _d - 7, _d - 1 ) ) )` |
| Média diária dos 7 dias anteriores | Recuperação | sim | R$ #,0.00 | `DIVIDE ( [Valor recuperado nos 7 dias anteriores], 7 )` |
| Valor recuperado nos 30 dias anteriores | Recuperação | sim | R$ #,0.00 | `IF ( NOT ISBLANK ( [Valor recuperado] ), VAR _d = MAX ( 'Calendário'[Data] ) RETURN CALCULATE ( [Valor recuperado], REMOVEFILTERS ( 'Calendário' ), DATESBETWEEN ( 'Calendário'[Data], _d - 30, _d - 1 ) ) )` |
| Média diária dos 30 dias anteriores | Recuperação | sim | R$ #,0.00 | `DIVIDE ( [Valor recuperado nos 30 dias anteriores], 30 )` |
| Pendências que entraram | Safras | sim | #,0 | `SUM ( 'Safras'[pendencias_entraram] )` |
| Pendências pagas da safra | Safras | sim | #,0 | `SUM ( 'Safras'[pendencias_pagas] )` |
| Taxa de recuperação | Safras | sim | 0.0% | `DIVIDE ( [Pendências pagas da safra], [Pendências que entraram] )` |
| Valor das parcelas que entraram | Safras | não | R$ #,0.00 | `SUM ( 'Safras'[valor_parcelas_entraram] )` |
| Valor recuperado da safra | Safras | sim | R$ #,0.00 | `SUM ( 'Safras'[valor_recuperado] )` |

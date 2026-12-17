# Linhagem · Pós-venda · negócio (exemplo fictício)

Do visual à tabela do Databricks. As medidas seguem as que elas chamam.

## Tabelas do modelo e origem no Databricks

| Tabela do modelo | Origem | Conector | Filtros e renomes na carga | Pendência |
|---|---|---|---|---|
| Calendário | pos_venda.bi.calendario | Databricks | — | — |
| Canal de venda | pos_venda.bi.canal_venda | Databricks | — | — |
| Carteira diária | pos_venda.bi.carteira_diaria | Databricks | — | — |
| Forma de pagamento | pos_venda.bi.forma_pagamento | Databricks | — | — |
| Produto | pos_venda.bi.produto | Databricks | — | — |
| Qualidade | pos_venda.bi.qualidade_diaria | Databricks | — | — |
| Recuperação | pos_venda.bi.recuperacao_diaria | Databricks | — | — |
| Safras | pos_venda.bi.safras | Databricks | — | — |

## Do visual às colunas

| Página | Visual | Medidas | Tabelas lidas | Colunas usadas |
|---|---|---|---|---|
| Carteira em aberto | Saldo em aberto | Saldo em aberto, Data da foto | pos_venda.bi.carteira_diaria, pos_venda.bi.calendario | Carteira diária[Data], Calendário[Data], Carteira diária[saldo_em_aberto] |
| Carteira em aberto | Pendências em aberto | Pendências em aberto, Data da foto | pos_venda.bi.carteira_diaria, pos_venda.bi.calendario | Carteira diária[Data], Calendário[Data], Carteira diária[pendencias_em_aberto] |
| Carteira em aberto | Ticket médio da pendência | Ticket médio da pendência, Saldo em aberto, Data da foto, Pendências em aberto | pos_venda.bi.carteira_diaria, pos_venda.bi.calendario | Carteira diária[Data], Calendário[Data], Carteira diária[saldo_em_aberto], Carteira diária[pendencias_em_aberto] |
| Carteira em aberto | Multa e juros em aberto | Multa e juros em aberto, Data da foto | pos_venda.bi.carteira_diaria, pos_venda.bi.calendario | Carteira diária[Data], Calendário[Data], Carteira diária[multa_juros_em_aberto] |
| Carteira em aberto | Saldo por faixa de atraso | Saldo em aberto, Data da foto | pos_venda.bi.carteira_diaria, pos_venda.bi.calendario | Carteira diária[Faixa de atraso], Carteira diária[Data], Calendário[Data], Carteira diária[saldo_em_aberto] |
| Carteira em aberto | Saldo por status de cobrança | Saldo em aberto, Data da foto | pos_venda.bi.carteira_diaria, pos_venda.bi.calendario | Carteira diária[Status de cobrança], Carteira diária[Data], Calendário[Data], Carteira diária[saldo_em_aberto] |
| Carteira em aberto | Saldo por grupo de motivo | Saldo em aberto, Data da foto | pos_venda.bi.carteira_diaria, pos_venda.bi.calendario | Carteira diária[Grupo do motivo], Carteira diária[Data], Calendário[Data], Carteira diária[saldo_em_aberto] |
| Carteira em aberto | Saldo por forma de pagamento | Saldo em aberto, Data da foto | pos_venda.bi.forma_pagamento, pos_venda.bi.carteira_diaria, pos_venda.bi.calendario | Forma de pagamento[Forma de pagamento], Carteira diária[Data], Calendário[Data], Carteira diária[saldo_em_aberto] |
| Carteira em aberto | Carteira por produto e canal | Saldo em aberto, Data da foto, Pendências em aberto, % do saldo acima de 60 dias, Saldo acima de 60 dias, Ticket médio da pendência | pos_venda.bi.produto, pos_venda.bi.canal_venda, pos_venda.bi.carteira_diaria, pos_venda.bi.calendario | Produto[Produto], Canal de venda[Canal de venda], Carteira diária[Data], Calendário[Data], Carteira diária[saldo_em_aberto], Carteira diária[pendencias_em_aberto], Carteira diária[saldo_acima_60_dias] |
| Carteira em aberto | Fechamento mensal por produto e canal | Saldo no início do mês, Data da foto, Saldo em aberto, Fechamento do mês anterior, Variação mensal do saldo, Pendências em aberto | pos_venda.bi.calendario, pos_venda.bi.produto, pos_venda.bi.canal_venda, pos_venda.bi.carteira_diaria | Calendário[Mês], Produto[Produto], Canal de venda[Canal de venda], Carteira diária[Data], Calendário[Data], Carteira diária[saldo_em_aberto], Carteira diária[pendencias_em_aberto] |
| Recuperação | Valor recuperado | Valor recuperado | pos_venda.bi.recuperacao_diaria | Recuperação[valor_recuperado] |
| Recuperação | Pendências pagas | Pendências pagas | pos_venda.bi.recuperacao_diaria | Recuperação[pendencias_pagas] |
| Recuperação | Ticket médio recuperado | Ticket médio recuperado, Valor recuperado, Pendências pagas | pos_venda.bi.recuperacao_diaria | Recuperação[valor_recuperado], Recuperação[pendencias_pagas] |
| Recuperação | Multa e juros recebidos | Multa e juros recebidos | pos_venda.bi.recuperacao_diaria | Recuperação[multa_juros_recebidos] |
| Recuperação | Valor recuperado por mês e forma de pagamento | Valor recuperado | pos_venda.bi.calendario, pos_venda.bi.recuperacao_diaria, pos_venda.bi.forma_pagamento | Calendário[Mês], Recuperação[valor_recuperado], Forma de pagamento[Forma de pagamento] |
| Recuperação | Em que faixa de atraso as pendências são pagas | Pendências pagas | pos_venda.bi.recuperacao_diaria | Recuperação[Faixa de atraso na baixa], Recuperação[pendencias_pagas] |
| Recuperação | Recuperação por produto e canal | Valor recuperado, Pendências pagas, Ticket médio recuperado, Multa e juros recebidos | pos_venda.bi.produto, pos_venda.bi.canal_venda, pos_venda.bi.recuperacao_diaria | Produto[Produto], Canal de venda[Canal de venda], Recuperação[valor_recuperado], Recuperação[pendencias_pagas], Recuperação[multa_juros_recebidos] |
| Recuperação | Recuperação mês a mês e acumulado no ano | Mês completo, Valor recuperado, Recuperado no mês anterior, Variação mensal do recuperado, Recuperado acumulado no ano | pos_venda.bi.calendario, pos_venda.bi.recuperacao_diaria | Calendário[Mês], Recuperação[Data da baixa], Recuperação[valor_recuperado], Calendário[Data] |
| Recuperação | Valor recuperado por dia e médias móveis | Valor recuperado, Média diária dos 7 dias anteriores, Valor recuperado nos 7 dias anteriores, Média diária dos 30 dias anteriores, Valor recuperado nos 30 dias anteriores | pos_venda.bi.calendario, pos_venda.bi.recuperacao_diaria | Calendário[Data], Recuperação[valor_recuperado] |
| Safras | Taxa de recuperação | Taxa de recuperação, Pendências pagas da safra, Pendências que entraram | pos_venda.bi.safras | Safras[pendencias_pagas], Safras[pendencias_entraram] |
| Safras | Pendências que entraram | Pendências que entraram | pos_venda.bi.safras | Safras[pendencias_entraram] |
| Safras | Pendências pagas | Pendências pagas da safra | pos_venda.bi.safras | Safras[pendencias_pagas] |
| Safras | Valor recuperado das safras | Valor recuperado da safra | pos_venda.bi.safras | Safras[valor_recuperado] |
| Safras | Taxa de recuperação por safra e canal | Taxa de recuperação, Pendências pagas da safra, Pendências que entraram | pos_venda.bi.safras, pos_venda.bi.canal_venda | Safras[Safra de entrada], Safras[pendencias_pagas], Safras[pendencias_entraram], Canal de venda[Canal de venda] |
| Safras | Taxa de recuperação por forma de pagamento | Taxa de recuperação, Pendências pagas da safra, Pendências que entraram | pos_venda.bi.forma_pagamento, pos_venda.bi.safras | Forma de pagamento[Forma de pagamento], Safras[pendencias_pagas], Safras[pendencias_entraram] |
| Safras | Safras por produto | Pendências que entraram, Pendências pagas da safra, Taxa de recuperação, Valor recuperado da safra | pos_venda.bi.safras, pos_venda.bi.produto | Safras[Safra de entrada], Produto[Produto], Safras[pendencias_entraram], Safras[pendencias_pagas], Safras[valor_recuperado] |
| Qualidade dos dados | Eventos recebidos | Eventos recebidos | pos_venda.bi.qualidade_diaria | Qualidade[eventos_recebidos] |
| Qualidade dos dados | Eventos barrados | Eventos barrados | pos_venda.bi.qualidade_diaria | Qualidade[eventos_barrados] |
| Qualidade dos dados | Taxa de barrados | Taxa de barrados, Eventos barrados, Eventos recebidos | pos_venda.bi.qualidade_diaria | Qualidade[eventos_barrados], Qualidade[eventos_recebidos] |
| Qualidade dos dados | Forma de pagamento não cadastrada | Forma de pagamento não cadastrada | pos_venda.bi.qualidade_diaria | Qualidade[forma_pagamento_nao_cadastrada] |
| Qualidade dos dados | Eventos recebidos por dia: aptos e barrados | Eventos aptos, Eventos barrados | pos_venda.bi.calendario, pos_venda.bi.qualidade_diaria | Calendário[Data], Qualidade[eventos_aptos], Qualidade[eventos_barrados] |
| Qualidade dos dados | Avisos de qualidade por dia | CPF inválido, E-mail ausente, CEP malformado, Forma de pagamento não cadastrada | pos_venda.bi.calendario, pos_venda.bi.qualidade_diaria | Calendário[Data], Qualidade[cpf_invalido], Qualidade[email_ausente], Qualidade[cep_malformado], Qualidade[forma_pagamento_nao_cadastrada] |

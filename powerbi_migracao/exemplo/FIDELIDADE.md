# Fidelidade · Pós-venda · negócio (exemplo fictício)

De 36 visuais com conteúdo: 36 iguais, 0 com troca, 0 traduzidos pelo agente (a conferir) e 0 pendentes.

Vale para as três entregas: o destaque cruzado ao clicar num gráfico, o detalhamento (drill) e as dicas personalizadas do Power BI não são migrados. Cores por regra dentro de tabela também não. Os botões (bookmarks) funcionam dentro da página no HTML e no React; no AI/BI, o que só aparecia por um deles está numa página própria, com o nome dele.

## Visual por visual

| Página | Visual | No Power BI | Aqui | Situação | Nota |
|---|---|---|---|---|---|
| Carteira em aberto | Carteira em aberto (foto mais recente) | textbox | texto | igual | — |
| Carteira em aberto | Saldo em aberto | card | número | igual | — |
| Carteira em aberto | Pendências em aberto | card | número | igual | — |
| Carteira em aberto | Ticket médio da pendência | card | número | igual | — |
| Carteira em aberto | Multa e juros em aberto | card | número | igual | — |
| Carteira em aberto | Saldo por faixa de atraso | clusteredColumnChart | colunas | igual | — |
| Carteira em aberto | Saldo por status de cobrança | clusteredColumnChart | colunas | igual | — |
| Carteira em aberto | Saldo por grupo de motivo | clusteredColumnChart | colunas | igual | — |
| Carteira em aberto | Saldo por forma de pagamento | clusteredColumnChart | colunas | igual | — |
| Carteira em aberto | Carteira por produto e canal | tableEx | tabela | igual | — |
| Carteira em aberto | Fechamento mensal por produto e canal | tableEx | tabela | igual | — |
| Recuperação | Recuperação | textbox | texto | igual | — |
| Recuperação | Valor recuperado | card | número | igual | — |
| Recuperação | Pendências pagas | card | número | igual | — |
| Recuperação | Ticket médio recuperado | card | número | igual | — |
| Recuperação | Multa e juros recebidos | card | número | igual | — |
| Recuperação | Valor recuperado por mês e forma de pagamento | columnChart | colunas | igual | — |
| Recuperação | Em que faixa de atraso as pendências são pagas | clusteredColumnChart | colunas | igual | — |
| Recuperação | Recuperação por produto e canal | tableEx | tabela | igual | — |
| Recuperação | Recuperação mês a mês e acumulado no ano | tableEx | tabela | igual | — |
| Recuperação | Valor recuperado por dia e médias móveis | lineChart | linha | igual | — |
| Safras | Safras | textbox | texto | igual | — |
| Safras | Taxa de recuperação | card | número | igual | — |
| Safras | Pendências que entraram | card | número | igual | — |
| Safras | Pendências pagas | card | número | igual | — |
| Safras | Valor recuperado das safras | card | número | igual | — |
| Safras | Taxa de recuperação por safra e canal | lineChart | linha | igual | — |
| Safras | Taxa de recuperação por forma de pagamento | clusteredColumnChart | colunas | igual | — |
| Safras | Safras por produto | tableEx | tabela | igual | — |
| Qualidade dos dados | Qualidade dos dados | textbox | texto | igual | — |
| Qualidade dos dados | Eventos recebidos | card | número | igual | — |
| Qualidade dos dados | Eventos barrados | card | número | igual | — |
| Qualidade dos dados | Taxa de barrados | card | número | igual | — |
| Qualidade dos dados | Forma de pagamento não cadastrada | card | número | igual | — |
| Qualidade dos dados | Eventos recebidos por dia: aptos e barrados | columnChart | colunas | igual | — |
| Qualidade dos dados | Avisos de qualidade por dia | lineChart | linha | igual | — |

## O que muda só no AI/BI

- Carteira em aberto / Saldo em aberto: o subtítulo calculado não existe no contador do AI/BI; ele fica no HTML e no React
- Carteira em aberto / Pendências em aberto: o subtítulo calculado não existe no contador do AI/BI; ele fica no HTML e no React
- Carteira em aberto / Ticket médio da pendência: o subtítulo calculado não existe no contador do AI/BI; ele fica no HTML e no React
- Carteira em aberto / Multa e juros em aberto: o subtítulo calculado não existe no contador do AI/BI; ele fica no HTML e no React
- a tabela do AI/BI não tem linha de total calculada pela medida: o total fica no HTML e no React

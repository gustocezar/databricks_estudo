# Conferência das metric views · piloto_credito

Gerado por `governanca/gerar_ontologia_sql.py --dominio piloto_credito --conferir`: cada metric view contra um SQL de referência na gold, linha a linha (T5.4, P19).

| Conferência | Linhas | Iguais | Resultado |
|---|---|---|---|
| carteira: saldo, parcelas e clientes na foto mais recente, por produto | 5 | 5 | ok |
| carteira: abertura, fechamento e variação do mês, no total (L86) | 1 | 1 | ok |
| carteira: abertura do mês por produto e canal soma o total (L86) | 1 | 1 | ok |
| atraso: saldo em atraso, acima de 90 e contratos, por dia | 30 | 30 | ok |
| atraso: percentuais e parcelas em atraso na foto mais recente, no total | 1 | 1 | ok |
| recebimentos: líquido, pago e estornado, por mês | 6 | 6 | ok |
| recebimentos: pagamentos, estornos e contratos que pagaram, no total | 1 | 1 | ok |
| qualidade: checagens, reprovações e regras com falha, por base | 4 | 4 | ok |
| qualidade: reprovações por regra batem com as métricas do DQX (dq_metricas_regras) | 15 | 15 | ok |

**9 de 9 conferências iguais.**

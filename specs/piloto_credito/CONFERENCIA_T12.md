# Conferência da descoberta guiada (T1.2) contra o gabarito · piloto_credito · 06/12/2026

> Escrito à mão depois das duas rodadas de `governanca/descobrir_base.py descobrir`. O gabarito está em
> [`base_ficticia.py`](../aplicar-base-bruta/base_ficticia.py) (`gabarito`) e só foi aberto depois da primeira rodada.
> A saída da segunda rodada está em [`DESCOBERTA.md`](DESCOBERTA.md).

| Defeito | Base | 1ª rodada | 2ª rodada | Como aparece |
|---|---|---|---|---|
| A1 cliente duplicado (92) | `origem_a` | sim | sim | quase-chave `cliente_id`, 92 repetidas |
| A2 CPF nulo (0,2%) | `origem_a` | só na tabela de colunas | sim | pergunta: identificador com nulos |
| A3 nascimento no futuro (19) | `origem_a` | sim | sim | incoerência |
| B1 contrato de cliente inexistente (205) | `origem_b` | **não** | sim | relação pela quase-chave do cadastro: 205 órfãos, N:N pela duplicata |
| B2 valor contratado negativo (48) | `origem_b` | sim | sim | pergunta de sinal |
| B3 moeda USD (94) | `origem_b` | só no domínio | sim | pergunta: 2 moedas |
| C1 posição duplicada (1.228) | `origem_c` | sim | sim | quase-chave (dia, contrato): 1.870 = 1.228 duplicatas + 642 nulos |
| C2 contrato nulo (642) | `origem_c` | sim | sim | pergunta: chave com nulos |
| C3 contrato inexistente (1.770 linhas) | `origem_c` | sim | sim | relação N:1, 1.695 valores órfãos |
| C4 saldo que não fecha (1.758) | `origem_c` | sim | sim | identidade em 99,71% |
| C5 atraso negativo (302) | `origem_c` | **não** | sim | incoerência: contagem negativa |
| D1 data em texto dd/MM/yyyy | `origem_d` | **não** | sim | incoerência e pergunta: data em texto |
| D2 segundo formato de data (992) | `origem_d` | **não** | sim | o mesmo achado, com a contagem por formato |
| D3 pagamento duplicado (196) | `origem_d` | sim | sim | quase-chave `pagamento_id` |
| D4 estorno negativo (637) | `origem_d` | sim | sim | pergunta de sinal |
| D5 valor em DOUBLE | `origem_d` | sim | sim | pergunta: DECIMAL na silver |
| **Total** | | **10 de 16** (+2 parciais) | **16 de 16** (16 de 17 com o D6, abaixo) | |

**Ruído da primeira rodada, retirado na segunda:**
- "data de vencimento no futuro" (261.485 linhas): parcela que ainda vai vencer é normal;
- "saldo = principal + juros" em 75%: uma identidade parcial, que a identidade completa (99,71%) já explica.

**Regras novas** (`descobrir_base.py`, cada uma com teste; 47 de 47):
- renda e salário entram como dinheiro;
- a data guardada em texto é contada por formato;
- contagem e prazo negativos são incoerência;
- a data futura por natureza (vencimento, validade, fim) não é incoerência;
- a identidade contida numa melhor sai;
- a moeda com mais de um valor e o identificador com nulos viram pergunta;
- a quase-chave do destino, com até 5% de duplicata, também liga as bases.

**Fora do alcance da T1.2, de propósito:** a falta de descrição, de tags e de chave declarada, que a descoberta mostra
com o selo [UC] e cuja cobrança é da conformidade (E7).

**Depois (06/12, T2.3):** o gerador também planta pagamentos com data no futuro (100 linhas), que faltavam no
gabarito. A descoberta não perguntou por eles; quem achou foi a regra candidata `pagamento_no_futuro`, aprovada no G4.
O gabarito ganhou o D6. Contra o gabarito completo, a T1.2 fica em 16 de 17.

# Decisões · harness

Só o dono decide. Uma linha por decisão, com a data; o agente registra o que o dono respondeu, sem completar por ele.

| # | Pergunta | Decisão | Data |
|---|---|---|---|
| D-101 | G20 · O spec está aprovado? O loop noturno pode fazer as tarefas do agente? | aprovado; o loop noturno fica fora. Entraram, com o mesmo sim, a origem de cada fase e a fase 8 | 19/12/2026 |
| D-104 | G21 · A prova no VS Code pode ficar para depois, sem travar a fase 2? | sim: ela vai para a etapa 4 do plano da versão madura, junto com o teste externo. A D-102 continua aberta | 19/12/2026 |
| D-105 | O leitor do rastro (fase 4), a avaliação repetida da Genie (fase 6) e a apresentação final (fase 7) entram na `v2.0.0`? | não: ficam para depois dela. A fase 8 continua | 23/12/2026 |
| D-107 | Adiantar as ligações que a D-106 deixava para depois do teste externo? | sim, "adiantar as ligações" (troca a D-106) | 26/12/2026 |
| D-108 | G21 · No ambiente do teste externo, o Copilot pode usar as skills do repositório? (parte da D-102) | sim, "skills sao permitidos"; hooks e rastro em arquivo seguem sem resposta | 01/01/2027 |
| D-109 | No ambiente do teste externo, o Copilot pode ler nomes de tabelas, de colunas e fórmulas de um relatório? (pergunta 3 da parte 0 do roteiro) | sim; totais e faixas de valores seguem sem resposta | 01/01/2027 |
| D-106 | Quando fazer as ligações que faltam entre os caminhos (relatório migrado até a apresentação, fábrica até os painéis)? | depois do teste externo | 26/12/2026 |

## Esperando o dono

| # | Gate | Pergunta |
|---|---|---|
| D-102 | G21 | No ambiente do teste externo, são permitidos os hooks e o rastro em arquivo? (skills: sim, D-108) |
| D-103 | G25 | Público, data, formato e marca da apresentação final? (depois da `v2.0.0`, D-105) |

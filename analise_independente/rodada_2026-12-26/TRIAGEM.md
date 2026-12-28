# Triagem da rodada de 26/12/2026

As contraprovas A1, A2 e A3 foram repetidas aqui, no mesmo commit (`3b57c19`, a v1.18.0), com o mesmo resultado. O dono autorizou a correção no mesmo dia.

| # | Achado | Conclusão | Situação |
|---|---|---|---|
| A1 | Dois relatórios do lote com o mesmo apelido: um escreve por cima do outro | procede, prioridade 1 | corrigido: os apelidos que ficariam iguais ganham um código tirado do nome inteiro, e o lote para se ainda houver repetição. O `.PBIP` em maiúsculas entra no lote |
| A2 | `mudar.py aplicar` aceita o agente e a regressão reprovada; recusa `.PBIP` | procede, prioridade 1 | corrigido: a regressão é refeita na hora; reprovada, não entra; incompleta, só com `--ciente`. A leitura da migração também falhava com `.PBIP`, e foi corrigida |
| A2, item 4 | Falha no meio da gravação deixa o projeto pela metade | procede; o revisor só leu no código, e aqui foi reproduzido com a gravação simulada | corrigido: ou entra tudo, ou o projeto volta ao que era |
| A3 | Nome de cliente e CEP passam no HTML da migração e no H06 | procede, prioridade 1. Era conhecido como melhoria (achado 9 de 25/12) e foi adiado por engano: a prioridade estava errada | corrigido **de outro jeito**, explicado abaixo |
| A4 | O HTML não avisa que o filtro por pessoa do Power BI não veio | procede, prioridade 3 | corrigido: aviso no alto do arquivo |
| A4 | `CONVERSAO.md` não diz o que a conversão confere; CHANGELOG grande | melhoria | depois da v2.0.0 |

## Por que o A3 não seguiu a sugestão

O revisor sugeriu usar `padroes_pii.sugere_dado_pessoal` em toda parte. Ela responde a outra pergunta (que coluna do catálogo merece a tag) e, sozinha, abriria
outro buraco: não reconhece `cliente_id`, `cnpj`, `nascimento` nem `segurado`, e barraria `loja_nome`, `canal_nome` e `receptor_id` (que contém "cep"). O mesmo módulo ganhou
`identifica_pessoa`, usada pela migração, pelo painel HTML e pelo estúdio. Um teste confere que o que a auditoria marca nos contratos também é barrado na saída. As
listas da descoberta da base e da linhagem continuam próprias: são mais largas e não geram arquivo.

Um detalhe do relatório não procede: `homologar.py` tinha a trava do agente, mas com uma lista própria, e não com `NAO_ASSINA`. Hoje todos usam `governanca/aprovador.py`.

## Reavaliação da v1.18.1

A [reavaliação](REAVALIACAO.md), no commit `347a677`, confirmou A1 a A3 e o aviso do A4, e achou 4 desencaixes entre a fábrica, a trava do Copilot e as skills.

| # | Achado | Conclusão | Situação |
|---|---|---|---|
| D1 | `fabrica.py evidencia` não dá `PASS` em nenhuma das 33 tarefas sem gate do modelo | procede, prioridade 2 e não 1: a fábrica responde `UNPROVEN`, não aprova nada falso, e boa parte depende da pessoa ou do Databricks | depois do teste no trabalho |
| D2 | A trava deixa `recortes` e `homologar` rodarem sem perguntar, e pergunta em conferência que só lê arquivo | procede, prioridade 1. Um exemplo não procede: `ficticio --destino` só grava arquivos na máquina | corrigido; a busca achou mais 4 comandos sem pergunta (`cenario.py detectar`, `genie.py criar`, `comparar --executar` e `mudar.py desfazer`). Todo comando citado nos guias agora precisa estar classificado |
| D3 | `/mudar-powerbi` e `/aplicar-base-bruta` não mandam fechar com o Outcome Brief | procede; o `AGENTS.md` já mandava | corrigido, e `portas.py checar` reprova skill sem isso |
| D4 | O relatório migrado não vira apresentação, e a fábrica não chega aos painéis | procede, já visto aqui no mesmo dia | depois do teste no trabalho, por decisão do dono |
| — | `aprovador.py` aceita "Claude Opus" | não verificado aqui; não bloqueia: o nome é um registro, não uma assinatura | depois do teste no trabalho |

## Reavaliação da v1.18.2

A [segunda reavaliação](REAVALIACAO_2.md), no commit `8950a01`, confirmou D2 e D3 e não achou bloqueio para o teste no trabalho. No mesmo dia, o dono pediu para adiantar as
ligações (D-107), e o que tinha ficado para depois entrou na v1.19.0.

| # | Achado | Conclusão | Situação |
|---|---|---|---|
| — | Opção antes do subcomando (`migrar.py --perfil p consultar x`) passa sem pergunta | procede, prioridade 3 | corrigido: a trava lê as opções, com ou sem valor, e o comando quebrado em linhas |
| D1 | Nenhuma tarefa do modelo chega a `PASS` | procede | corrigido onde a prova cabe sem rede: T8.1, T8.4, T9.1 e, com a pasta preenchida, T9.2. As outras dependem do Databricks ou da pessoa e seguem `UNPROVEN` |
| D4 | O relatório migrado não vira apresentação, e a fábrica não chega aos painéis | procede | corrigido: `migrar.py apresentar`, e as tarefas T6.3 e T9.2 citam o painel HTML, a migração e a apresentação |

## Reavaliação da v1.19.0

A [terceira reavaliação](REAVALIACAO_3.md), no commit `07aebda`, confirmou as três correções e não achou bloqueio.

| # | Achado | Conclusão | Situação |
|---|---|---|---|
| — | Filtro salvo no Power BI: o slide mostra o total, e quatro dos seis modelos não avisavam. Não está no relatório; apareceu aqui, ao conferi-lo | prioridade 2: o número está certo, mas não bate com a tela do Power BI, sem explicação | corrigido na v1.19.1 |

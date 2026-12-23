# Tarefas · harness

> Contrato: [SPEC](SPEC.md). Próximo passo: `python3 governanca/fabrica.py status --pasta specs/harness`. Marque `[x]` só depois de rodar a
> **verificação** e anotar o comando e o que ele mostrou em "Resultado". Tarefa com **G#** para e pede o dono.

## Fase 0 · Aprovação

- [x] **T0.1 · G20** Aprovar o spec e dizer se o loop noturno pode trabalhar nele.
  - Verificação: decisão D-101 registrada.
  - Resultado: 19/12/2026, D-101: aprovado, com o loop fora. A trava é o `specs/harness/FORA_DO_LOOP.md`, com caso em `noturno.py testar` e 1 de 1 mutante pego.

## Fase 1 · Prova do Copilot

- [x] **T1.1** Escrever no roteiro da prova como ligar o rastro em arquivo, sem texto nem identidade, e onde guardá-lo.
  - Verificação: `PROVA_COPILOT.md` cita as opções com o link da documentação, e `python3 docs/validar_docs.py` dá "documentação ok".
    Falha quando a opção citada não existe na documentação do dia.
  - Resultado: 19/12/2026: seção "Ligar o rastro" em `specs/aplicar-base-bruta/PROVA_COPILOT.md`; as 9 opções citadas conferidas na página do VS Code do dia; `validar_docs.py`: documentação ok.
- [ ] **T1.2 · G21** Rodar as 3 provas no Copilot do VS Code, com o rastro ligado, e dizer o que a empresa permite.
  - Verificação: a tabela do roteiro preenchida, com versão e modelo; decisão D-102 registrada.
  - Resultado: de lado até o teste no trabalho (D-104). No Copilot CLI, as provas 1 e 3 passaram 3 de 3 em 19/12; falta o VS Code, na parte 2 do [roteiro](ROTEIRO_TRABALHO.md).

## Fase 2 · Instruções enxutas

- [x] **T2.1** Levar a lista "Fonte × gerado" para um arquivo que o código também lê.
  - Verificação: todo arquivo gerado da tabela de hoje está na lista nova. Falha quando um some.
  - Resultado: 19/12/2026: `governanca/gerados.yml`, com 55 entradas: as 50 da tabela antiga, sem faltar nenhuma, 4 que ela esquecia e a do `GERADOS.md`. `gerados.py testar` 11/11, `checar` sem falha, 4 de 4 mutantes pegos.
- [x] **T2.2** Encurtar o `AGENTS.md`, com a segurança no começo, e checar o tamanho em `portas.py`.
  - Verificação: `python3 governanca/portas.py checar` sem falha com menos de 32.768 bytes; os casos de tamanho e de ordem em
    `portas.py testar`; mutante pego por `python3 governanca/mutantes.py checar`.
  - Resultado: 19/12/2026: de 42.863 para cerca de 14.500 bytes, com a segurança na primeira seção. Limite de 20.000 bytes em `portas.py`; `testar` 22/22 e 6 de 6 mutantes pegos (3 saíram `VIVO` antes dos casos).
- [x] **T2.3 · G22** Commit e push da fase 2.
  - Verificação: o CI do commit verde.
  - Resultado: 19/12/2026: commit `3ce624d`, com o sim do dono; CI verde na [execução 50555996819](https://github.com/gustocezar/databricks_estudo/actions/runs/50555996819).

## Fase 3 · Hooks

- [x] **T3.1** Escrever `governanca/guarda.py` com os casos de permitir, negar e perguntar.
  - Verificação: `python3 governanca/guarda.py testar` sem falha, com entrada quebrada, tempo de resposta e caminho de Windows entre os
    casos; mutantes pegos. Falha quando uma ação proibida passa ou uma permitida é barrada.
  - Resultado: 19/12/2026: `python3 governanca/guarda.py testar` 111/111, com entrada vazia, quebrada e sem ferramenta, prazo e caminho de Windows; 17 de 17 mutantes pegos.
- [x] **T3.2** Ligar o script em `.github/hooks/harness.json` e acrescentá-lo ao CI.
  - Verificação: `python3 governanca/guarda.py checar` confirma que cada evento aponta para um comando que existe; o `ci.yml` roda os dois.
  - Resultado: 19/12/2026: `.github/hooks/harness.json` com 4 eventos (antes, depois, falha e fim); `guarda.py checar` ok; o `ci.yml` roda o `testar` e o `checar`.
- [x] **T3.3 · G22** Commit e push da fase 3.
  - Verificação: o CI do commit verde.
  - Resultado: 19/12/2026: commit `7ca5f04`, com o sim do dono; CI verde no [run 50559016027](https://github.com/gustocezar/databricks_estudo/actions/runs/50559016027).
- [ ] **T3.4 · G23** Tentar no Copilot do VS Code editar um arquivo gerado e fazer um commit.
  - Verificação: a edição foi negada e o commit pediu o sim, com a data e a versão anotadas.
  - Resultado: de lado até o teste no trabalho (D-104). No Copilot CLI 1.0.122, em 19/12, o commit foi barrado em 10 de 10 rodadas, e a edição do gerado não passou em 6 de 6; falta o VS Code, em que o "perguntar" abre a tela para a pessoa: parte 2 do [roteiro](ROTEIRO_TRABALHO.md).

## Fase 4 · Leitor do rastro

- [ ] **T4.1** Escrever `governanca/rastro.py`: tempo, tokens, ferramenta que falhou, repetição e skill usada.
  - Verificação: `python3 governanca/rastro.py testar` com rastro fictício; totais iguais ao esperado e nenhum texto ou nome na saída.
  - Resultado: de lado até depois da `v2.0.0` (D-105).
- [ ] **T4.2 · G21** Gravar outro rastro no VS Code, depois da fase 2; o agente lê os dois e compara.
  - Verificação: os tokens e as ferramentas do resumo batem com a tela do Copilot; a comparação está anotada.
  - Resultado: de lado até depois da `v2.0.0` (D-105).
- [ ] **T4.3 · G22** Commit e push da fase 4.
  - Verificação: o CI do commit verde, sem o arquivo de rastro no Git.
  - Resultado: de lado até depois da `v2.0.0` (D-105).

## Fase 5 · "Feito" só com prova

- [x] **T5.1** Criar `fabrica.py evidencia`, que roda a verificação e grava `PASS`, `FAIL` ou `UNPROVEN`.
  - Verificação: `python3 governanca/fabrica.py testar` com os 3 resultados e o código de saída; mutantes pegos; o estado das bases que já
    existem não muda. Falha quando uma tarefa sem comando sai como `PASS`.
  - Resultado: 19/12/2026: `python3 governanca/fabrica.py testar` com os 3 resultados e os códigos de saída (0, 1 e 3); 15 de 15 mutantes pegos; estado e `NEXT=` das bases existentes iguais aos de antes.
- [x] **T5.2 · G22** Commit e push da fase 5.
  - Verificação: o CI do commit verde.
  - Resultado: 19/12/2026: commit `7ca5f04`, com o sim do dono; CI verde no [run 50559016027](https://github.com/gustocezar/databricks_estudo/actions/runs/50559016027).

## Fase 6 · Avaliação da Genie com repetição

- [ ] **T6.1** Acrescentar repetição, variação, tempo e tipo de falha ao `genie.py avaliar`.
  - Verificação: `python3 governanca/genie.py testar` com respostas fictícias. Falha quando uma pergunta que acerta 2 de 3 conta como certa.
  - Resultado: de lado até depois da `v2.0.0` (D-105).
- [ ] **T6.2 · G24** Rodar a avaliação real, com 3 repetições.
  - Verificação: o relatório traz o acerto, a variação e a cota gasta.
  - Resultado: de lado até depois da `v2.0.0` (D-105).
- [ ] **T6.3 · G22** Commit e push da fase 6.
  - Verificação: o CI do commit verde.
  - Resultado: de lado até depois da `v2.0.0` (D-105).

## Fase 7 · Apresentação final

- [ ] **T7.1 · G25** Definir público, data, formato e marca.
  - Verificação: decisão D-103 registrada.
  - Resultado: de lado até depois da `v2.0.0` (D-105).
- [ ] **T7.2** Montar o material e o roteiro da demonstração, com a fonte de cada número.
  - Verificação: a checagem das fontes passa no CI; o arquivo abre sem internet e sem o Claude.
  - Resultado: de lado até depois da `v2.0.0` (D-105).
- [ ] **T7.3 · G25** Ensaiar com tempo marcado e aprovar.
  - Verificação: o tempo do ensaio e os ajustes anotados.
  - Resultado: de lado até depois da `v2.0.0` (D-105).
- [ ] **T7.4 · G22** Commit e push da fase 7.
  - Verificação: o CI do commit verde.
  - Resultado: de lado até depois da `v2.0.0` (D-105).

## Fase 8 · Diferença explicada

- [x] **T8.1** Dar a cada diferença da homologação do Power BI uma classe: defeito na origem, no antigo, mudança aprovada, defeito nosso,
  contrato ambíguo ou sem explicação.
  - Verificação: `python3 powerbi_migracao/migrar.py testar` sem falha e mutantes pegos. Falha quando uma diferença sem explicação deixa o
    parecer sair `HOMOLOGADO`.
  - Resultado: 23/12/2026: `migrar.py testar` 325/325 e mutantes do portão `homologacao` todos pegos; diferença sem explicação dá `REPROVADO`.
- [x] **T8.2** Usar as mesmas classes em `linhagem_base.py comparar`.
  - Verificação: `python3 governanca/linhagem_base.py testar` com um caso de cada classe e mutantes pegos.
  - Resultado: 23/12/2026: `linhagem_base.py testar` sem falha, com um caso de cada classe; mutantes de `comparacao` e `classes_diferenca` todos pegos.
- [x] **T8.3 · G22** Commit e push da fase 8.
  - Verificação: o CI do commit verde.
  - Resultado: 23/12, commit `7c89315`, com o CI verde (execução 51243601795).

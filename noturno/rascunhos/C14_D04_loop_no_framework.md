# Rascunho · o loop noturno como prática do framework e nos decks (C14 e D04)

> 30/11/2026. Os dois itens têm gatilho: o C14 espera umas 2 semanas de relatórios, e o D04 espera 7 relatórios. Hoje
> há 2 (29/11 e 30/11) em [noites/](../noites/README.md). Este rascunho deixa o texto pronto para completar com os
> números quando o gatilho chegar. Os campos entre `<>` ficam para a hora.

## C14 · rascunho da prática (a 44ª, se você aprovar)

O código só nasce na aprovação, para não quebrar a validação das referências. O formato é o do
[framework](../../docs/04_FRAMEWORK.md).

**Título:** Um agente noturno com janela, teto e backlog, que só faz o que é idempotente e deixa o resto para o dono.

- **Origem:**
  - o pedido do dono (29/11): englobar as melhorias e lacunas mapeadas, e as que aparecerem durante as execuções, num
    loop agêntico que roda de madrugada e vigia as fontes das skills e dos aceleradores;
  - a exceção de autonomia do [AGENTS.md](../../AGENTS.md), autorizada em 29/11/2026;
  - a lição L113 (o teto de cota não funciona com o atraso da `system.billing.usage`).
- **Como aplicamos:**
  - **Janela e teto.** Das 00:30 às 04:15, ou até 2 horas numa rodada à mão. No máximo 8 itens por noite e 2 tentativas
    por item.
  - **Backlog por classe.**
    - A: só repositório.
    - B: gerador idempotente, deploy ou tarefa avulsa da gold.
    - C: decisão do dono.
    - D: espera um gatilho.
    - O loop faz A e B e escreve C e D para o dono.
  - **Coleta automática.** Lacunas do CHANGELOG, pendências da conformidade, mudanças nas fontes e falhas do CI e da
    carga viram itens. O que some da fonte vira "feito" sozinho.
  - **Vigia das fontes.** São 90 fontes, entre plugins, marketplace, CLI, PyPI e páginas. Mudou, o loop diz se faz
    sentido aplicar no projeto.
  - **Proibições fixas.** O loop nunca apaga dado, nunca muda grant ou agenda e nunca roda a carga inteira.
  - **Prova.** Um relatório por noite, um commit por item e o CI verde em cada push.
- **Por quê:** as melhorias pequenas e seguras saem do caminho do dono, e as decisões chegam a ele já com um rascunho.
  O custo fica preso a uma janela e a um teto.
- **Números (completar):** `<noites>` noites, `<itens feitos>` itens feitos, `<bloqueados>` bloqueados,
  `<lacunas novas>` lacunas novas, `<DBU/noite>` DBU por noite e `<falhas de CI>` falhas de CI.

**O que muda se aprovar:** as contagens de 43 para 44 práticas no framework, no README, no AGENTS.md e nos dois decks;
e a linha da prática no mapa de gatilhos do framework.

## D04 · rascunho do slide e da seção

**Slide (um em cada deck):** "O que o loop noturno fez na primeira semana"

| Coluna | Conteúdo |
|---|---|
| Esquerda | os 4 números grandes: noites, itens feitos, decisões entregues ao dono e falhas de CI |
| Direita | 3 exemplos concretos, um por classe (A, B e C), com o link do relatório da noite |
| Rodapé | "Janela 00:30 às 04:15 · teto de 8 itens · nunca apaga, nunca muda grant ou agenda" |

**Seção no documento do framework:** "Loop noturno", com 3 parágrafos: o que é (a prática), o que fez na primeira
semana (os números) e o que fica com o dono (a lista C do backlog daquele dia).

**Fontes dos números:** os relatórios em [noites/](../noites/README.md), `noturno/itens.json` (estado de cada item) e o
histórico do CI no GitHub.

- **Marca:** os decks seguem `docs/marca/marca.json`, porque ainda não há marca da empresa.
- **Quem edita:** o loop não edita os artefatos do Claude. A troca no deck e no documento é feita numa sessão com você.

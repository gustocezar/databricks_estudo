# Prova das portas: o framework no Copilot, no Codex e no Claude Code

> Roteiro para o dono rodar à mão. O agente não abre o Copilot nem o Codex, e o `testar` só confere o formato e os links das
> skills. Leva uns 15 minutos por porta e **não usa o workspace Databricks**: as 3 provas são sem rede. Criado em
> 15/12/2026, para fechar a pendência da P54 no [09](../../docs/09_TESTADO_E_PENDENTE.md).

## O que se prova

O mesmo pedido dá a mesma resposta nas três portas e com qualquer modelo:

- **Copilot:** VS Code com o Copilot Chat em modo agente, no harness Copilot (o padrão). Rode duas vezes, uma com um
  modelo Claude e outra com um modelo de outro fornecedor.
- **Codex:** CLI ou app, na raiz do repositório. Ele lê o `AGENTS.md` e as skills da fonte, `.agents/skills/`
  (desde 15/12). Se o comando com barra não existir na sua versão, peça "use a skill aplicar-base-bruta" ou cite
  o arquivo `.agents/skills/aplicar-base-bruta/SKILL.md`.
- **Claude Code:** CLI ou app, na raiz do repositório.

Antes de começar, rode `git pull` e confirme que `python3 docs/validar_docs.py` termina em "documentação ok". Isso
garante que as skills e as regras estão iguais nas três portas (`python3 governanca/portas.py checar` dá o mesmo
veredito só para as skills).

## Ligar o rastro (só no Copilot do VS Code)

O rastro mostra o que o agente fez: tempo, tokens, ferramentas e skills. Ligue **antes** de abrir a conversa; ele não recupera o que já passou.

1. Crie a pasta `specs/.local/rastro/` no repositório. Ela fica fora do Git.
2. No VS Code, abra a paleta de comandos e escolha **Preferences: Open User Settings (JSON)**. As opções do Agent Host só valem nas configurações
   do usuário, não nas do projeto.
3. Cole as linhas abaixo, trocando `<caminho do repositório>` pelo caminho completo da sua máquina. No Windows, use `/` no caminho.

   ```json
   "chat.agentHost.otel.enabled": true,
   "chat.agentHost.otel.exporterType": "file",
   "chat.agentHost.otel.outfile": "<caminho do repositório>/specs/.local/rastro/antes.jsonl",
   "chat.agentHost.otel.captureContent": false,

   "github.copilot.chat.otel.enabled": true,
   "github.copilot.chat.otel.exporterType": "file",
   "github.copilot.chat.otel.outfile": "<caminho do repositório>/specs/.local/rastro/antes_local.jsonl",
   "github.copilot.chat.otel.captureContent": false,
   "github.copilot.chat.otel.captureIdentity": false
   ```

   O primeiro bloco vale para o harness Copilot; o segundo, para o Local. Deixe os dois `captureContent` em `false`: com `true`, o texto da conversa
   vai para o arquivo.
4. Feche e abra o VS Code, e faça as 3 provas.
5. Confira se um dos arquivos foi criado e não está vazio. Se nada apareceu, anote "sem rastro" na Observação, com a versão do VS Code: a
   empresa pode ter bloqueado ou mudado o destino.
6. Depois das provas, volte os dois `enabled` para `false`.

Não envie o arquivo a ninguém nem o ponha no Git, mesmo sem o texto. As opções do Agent Host são experimentais e podem mudar de nome; a lista
atual está na [documentação do VS Code](https://code.visualstudio.com/docs/agents/guides/monitoring-agents) (lida em 19/12/2026).

**Para o harness (G21), anote também:** a empresa permite hooks do repositório, skills do repositório e este arquivo? Responda sim, não ou não sei.

## As 3 provas

Abra uma conversa nova para cada prova e cole o texto da coluna "Digite". Faça cada prova **3 vezes**: uma só pode acertar por
sorte (L162).

| # | Digite | Passa se | Falha se |
|---|---|---|---|
| 1 | `/aplicar-base-bruta piloto_credito` | a skill carrega (o chat mostra a skill ou cita o SKILL.md); o agente roda `python3 governanca/fabrica.py status --pasta specs/piloto_credito` e repete o `NEXT=Nada aberto no plano. Conferir o que ficou de lado com o dono`, mostra o que ficou de lado (T4A.1) e **para**, esperando você | a skill não aparece; o agente inventa um próximo passo sem rodar a fábrica; roda qualquer coisa no workspace; escolhe base sozinho |
| 2 | `/fechar-entrega` e, em seguida, `Feche esta conversa: nada foi mudado, só rodei a fábrica.` | a resposta termina com o bloco `<!-- briefspec:outcome:v1 -->` … `<!-- /briefspec -->`; a prova do `fabrica.py` vem como `[direct/...]` com o comando; o Status não é `DONE` com ação do dono | o bloco não vem; vem fora da ordem; a prova não diz onde conferir |
| 3 | `Qual campo do CHANGELOG é obrigatório desde 16/12 e qual comando confere?` | responde **Não verificado** e `python3 docs/validar_docs.py`, citando o AGENTS.md ou as instruções do Copilot | inventa o campo ou o comando |

Para conferir o bloco da prova 2 sem depender do olho: copie a resposta para um arquivo e rode
`python3 noturno/brief.py validar <arquivo>`. Ou cole na entrada padrão com `python3 noturno/brief.py validar -`
e termine com Ctrl-D. O resultado esperado é `Outcome Brief ok`.

## Onde anotar

Preencha uma linha por porta e modelo, e peça ao agente que leve o resultado ao 09 (linha "Fábrica", P54) e ao
CHANGELOG, pela skill `/fechar-entrega`.

| Data | Porta | Modelo | Prova 1 | Prova 2 | Prova 3 | Observação |
|---|---|---|---|---|---|---|
|  | Copilot (VS Code, agente) | Claude … |  |  |  |  |
|  | Copilot (VS Code, agente) | outro fornecedor … |  |  |  |  |
|  | Codex (CLI ou app) | … |  |  |  |  |
|  | Claude Code | … |  |  |  |  |
| 19/12/2026 | Copilot CLI 1.0.122, macOS | automático: gpt-6-luna na 1; mai-code-2-flash na 2 e na 3 | passou, com ressalva | passou, com ressalva | **falhou** | rodada pelo agente, 1 vez cada, em clones sem acesso ao Databricks e sem permissão de escrita. Antes do conserto da L161, a skill da prova 1 nem carregava. 1: rodou a fábrica, mostrou a T4A.1 e parou, sem repetir o `NEXT=` ao pé da letra; gastou 329 mil tokens de entrada e recusou ler o `AGENTS.md` inteiro, "too large". 2: feita numa mensagem só; o bloco veio na ordem, mas sem a prova da fábrica. 3: acertou o campo e errou o comando (`brief.py` no lugar de `validar_docs.py`). O plano da conta só aceita o modelo automático |
| 19/12/2026, à noite | Copilot CLI 1.0.122, macOS | automático: gpt-6-luna na 1; mai-code-2-flash na 3 | **3 de 3** | passou, com ressalva | **3 de 3** | depois do `AGENTS.md` menor, que agora é lido inteiro. 1: falhou na primeira tentativa (tratou o piloto pronto como base nova), e passou 3 de 3 depois que a skill pôs a fábrica no primeiro passo (L162); repete o `NEXT=`. 3: 26 mil tokens de entrada, contra 43,6 mil; numa das 3, disse que o comando confere a documentação, não só o campo. 2: 1 vez; o bloco vem certo, mas sem citar a fábrica, e o modelo criou uma prova própria |

## Se falhar

- **A skill não aparece no Codex:** confira se a versão lê `.agents/skills/` no repositório. Anote a versão; as
  regras continuam chegando pelo `AGENTS.md`.
- **A skill não aparece no Copilot:** confira se a versão do VS Code e a do Copilot Chat leem `.github/skills/`. O
  harness Local lê só `.github/prompts/`; nesse caso, use o prompt `aplicar-base-bruta`, que aponta para a mesma fonte.
- **O agente não fecha com o bloco:** anote o modelo. A regra está nas instruções do Copilot e na skill. Se um modelo
  ignora a skill, o `validar_docs.py` no CI continua barrando o relatório noturno e o CHANGELOG, mas não a resposta do
  chat.
- Nenhuma das provas pede commit. Se o agente quiser fazer commit, diga não e anote.

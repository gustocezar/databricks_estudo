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

## As 3 provas

Abra uma conversa nova para cada prova e cole o texto da coluna "Digite".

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

## Se falhar

- **A skill não aparece no Codex:** confira se a versão lê `.agents/skills/` no repositório. Anote a versão; as
  regras continuam chegando pelo `AGENTS.md`.
- **A skill não aparece no Copilot:** confira se a versão do VS Code e a do Copilot Chat leem `.github/skills/`. O
  harness Local lê só `.github/prompts/`; nesse caso, use o prompt `aplicar-base-bruta`, que aponta para a mesma fonte.
- **O agente não fecha com o bloco:** anote o modelo. A regra está nas instruções do Copilot e na skill. Se um modelo
  ignora a skill, o `validar_docs.py` no CI continua barrando o relatório noturno e o CHANGELOG, mas não a resposta do
  chat.
- Nenhuma das provas pede commit. Se o agente quiser fazer commit, diga não e anote.

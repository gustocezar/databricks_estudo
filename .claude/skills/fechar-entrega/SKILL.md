---
name: fechar-entrega
description: Fecha uma mudança neste repositório do mesmo jeito no Copilot, no Codex e no Claude Code, com qualquer modelo. Registra o CHANGELOG com a conferência e o que não foi verificado, gera o inventário, roda as checagens sem rede e termina com um Outcome Brief que separa o que foi provado do que foi só relatado. Use ao terminar qualquer mudança, antes de pedir o sim para o commit, e no relatório do loop noturno.
argument-hint: nada, ou o assunto da mudança
---
<!-- GERADO por governanca/portas.py a partir de .agents/skills/fechar-entrega/SKILL.md. Não edite: mude a fonte e rode `python3 governanca/portas.py gerar`. -->
<!-- Fonte única desta skill, na porta aberta que o Codex lê. O Copilot (.github/skills/) e o Claude Code
     (.claude/skills/) recebem cópias geradas por governanca/portas.py. Não depende de plugin nem de hook instalado na máquina:
     o contrato está aqui e quem confere é o noturno/brief.py, que também roda no CI. -->

**No Windows**, escreva `python` onde os comandos abaixo dizem `python3`, com o ambiente `.venv` ativo.

Você terminou uma mudança neste repositório. Feche-a assim, nesta ordem.

1. **CHANGELOG** ([docs/CHANGELOG.md](../../../docs/CHANGELOG.md)): uma entrada no topo do dia, pelo modelo do próprio
   arquivo, com estes campos:
   - **O que mudou**, **Por quê** e **Onde**;
   - **Conferência:** o comando que você rodou e o resultado que viu;
   - **Não verificado:** o que ficou sem prova e por quê, ou "nada". Desde 16/12 o `docs/validar_docs.py` reprova a
     entrada sem esse campo;
   - **Docs atualizadas.**
2. **O resto da documentação**, pela seção "A cada mudança" do [AGENTS.md](../../../AGENTS.md):
   - `python3 docs/gerar_inventario.py`;
   - trilha, playbook, lições (`L##`) e framework (`P##`), conforme o caso, sem renumerar o que existe;
   - se houve erro no caminho, o histórico (P55): `python3 governanca/licoes.py buscar "<mensagem de erro>"`. Se ele voltou, some a
     volta e a tentativa descartada ao caso em `governanca/licoes/casos.yml`. Se é novo, escreva a lição e registre em
     `simples` o que impede de novo. Depois, `licoes.py gerar` e `licoes.py checar`;
   - a Situação em `docs/README.md`;
   - o [09](../../../docs/09_TESTADO_E_PENDENTE.md): o que passou a ser testado entra com a data; o que ficou sem
     testar entra com o motivo.
3. **Checagens sem rede:**
   - `python3 docs/validar_docs.py` precisa terminar em "documentação ok";
   - o `testar` de cada script que você mudou;
   - `python3 governanca/apelidos.py verificar` (nome real de base nunca vai para o Git, R10);
   - varra o diff em busca de token, e-mail e caminho local (L70).
4. **Outcome Brief** no fim da sua resposta (e, no loop noturno, no fim de `noturno/noites/AAAA-MM-DD.md`), entre os
   marcadores e com os campos nesta ordem:

   ```markdown
   <!-- briefspec:outcome:v1 -->
   ## Outcome Brief

   Status: DONE | REVIEW | DECIDE | BLOCKED | FAILED
   Outcome: uma frase com o que ficou verdadeiro.
   Human action: None | a menor ação do dono

   Proof:
   - [direct/pass] `comando que você rodou` → resultado que viu

   Gaps:
   - None | o que não foi provado

   Next:
   - None | até 3 passos

   Open:
   - None | até 3 decisões em aberto
   <!-- /briefspec -->
   ```

   - Cada prova começa por `[base/resultado]` e diz onde conferir: um comando, um caminho, uma URL ou um commit.
     - `direct`: você rodou nesta conversa e viu a saída;
     - `derived`: você inferiu de uma prova direta, e escreve a inferência;
     - `reported`: outra fonte disse (o CI de outro commit, um relatório, outra sessão), e você não conferiu.
   - Na base, use `direct` só para o que você viu. Na dúvida, é `reported`.
   - `DONE` só sem ação do dono, sem lacuna e com pelo menos uma prova `direct/pass`. Commit ou push que espera o sim
     do dono é `REVIEW`. Uma escolha do dono é `DECIDE`, com a escolha em Open.
   - Para conferir o bloco: grave-o num arquivo temporário e rode `python3 noturno/brief.py validar <arquivo>`, ou
     passe-o pela entrada padrão com `python3 noturno/brief.py validar -`.
5. **Commit e push só com o sim do dono.** A exceção é o loop noturno, dentro da janela e das regras de
   [noturno/README.md](../../../noturno/README.md).

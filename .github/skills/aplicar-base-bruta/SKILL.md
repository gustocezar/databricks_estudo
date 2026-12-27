---
name: aplicar-base-bruta
description: Aplica o framework do pos_venda a uma base bruta (pendências de pagamento ou outra) que já está no Databricks, seguindo o SPEC de specs/aplicar-base-bruta, uma tarefa por vez, com os gates do dono e o próximo passo dado pela fábrica (governanca/fabrica.py). Use quando o pedido for aplicar o framework a uma base nova, retomar uma base em specs/<apelido>/ ou saber o próximo passo dela.
argument-hint: "apelido da base (ex.: piloto_credito) ou nada, para começar pelo G0"
---
<!-- GERADO por governanca/portas.py a partir de .agents/skills/aplicar-base-bruta/SKILL.md. Não edite: mude a fonte e rode `python3 governanca/portas.py gerar`. -->
<!-- Fonte única desta skill, na porta aberta que o Codex lê. O Copilot (.github/skills/) e o Claude Code
     (.claude/skills/) recebem cópias geradas por governanca/portas.py; o prompt antigo (.github/prompts/, harness
     Local, até 02/2027) aponta para a cópia do Copilot. -->

**No Windows**, escreva `python` onde os comandos abaixo dizem `python3`, com o ambiente `.venv` ativo.

Você vai aplicar o framework deste repositório a uma base bruta de pendências de pagamento que já está no Databricks,
seguindo o contrato [specs/aplicar-base-bruta/SPEC.md](../../../specs/aplicar-base-bruta/SPEC.md).

1. **Antes de ler ou perguntar qualquer coisa, veja se a base já começou.** Se veio um apelido e a pasta `specs/<apelido>/` existe, o G0 dela
   já foi respondido: não pergunte de novo. O primeiro comando é este (sem rede, P54):

   ```bash
   python3 governanca/fabrica.py status --pasta specs/<apelido>
   ```

   Mostre ao dono o `ESTADO=` e o `NEXT=` como saíram e siga o que eles dizem:
   - `SEGUIR`: faça a tarefa indicada;
   - `ESPERA_DONO` ou `INICIAR`: mostre o gate e espere o dono;
   - `BLOQUEADO` (saída 2): corrija o registro que ele aponta antes de qualquer outra tarefa; nunca invente o Resultado;
   - `PRONTO`: mostre o que ficou de lado ao dono. Para pôr uma tarefa de lado, comece o Resultado por "não rodado",
     "não feito", "não se aplica", "fora do plano" ou "de lado", com o motivo; gate só com a D-### do dono;
   - `ARQUIVADA`: o dono encerrou a base (`ARQUIVADA.md`); não faça nada nela sem ele reabrir.
   Rode o `status` de novo depois de cada tarefa: a ordem vem das evidências gravadas, não da memória da conversa.
2. Leia o [AGENTS.md](../../../AGENTS.md) e, só nas seções da tarefa em mãos, o [SPEC](../../../specs/aplicar-base-bruta/SPEC.md) e o
   [guia 06](../../../docs/06_GUIA_BASE_BRUTA.md), que são longos.
3. **Só para base nova**, sem pasta em `specs/`: comece pelo G0 (SPEC § 10) e crie a pasta copiando
   `specs/aplicar-base-bruta/modelos/*.md`. **Nunca escolha a base sozinho (R9)**, mesmo que ache tabelas candidatas. Pergunte:
   - quais bases entram no processo e o papel de cada uma (fonte de fato, de dimensão ou das duas);
   - qual desenho vale: 1 (uma base gera fatos e dimensões), 2 (várias bases num modelo integrado, com dimensões
     conformadas) ou 3 (dimensões compartilhadas e um fato por base);
   - o perfil do Databricks CLI;
   - um apelido genérico para cada base e para o conjunto (`origem_a`, `origem_b`…). O nome real vai só para
     `specs/.local/origens.yml`, fora do Git (R10, SPEC § 11).

   Com a base no mapa local, rode `python3 governanca/linhagem_base.py verificar <base>... --saida specs/<apelido>`
   (SPEC § 14) e mostre o que já existe a partir dela. Se há fato ou dimensão, pergunte e espere a escolha do dono:
   A (avaliar o que existe), B (gerar novo e comparar) ou C (seguir do zero). Registre em D-007.
4. Para saber qual comando rodar em cada tarefa e o que esperar, use o
   [passo a passo](../../../specs/aplicar-base-bruta/PASSO_A_PASSO.md). Não invente comando: se o passo a passo não traz
   um comando para a tarefa, diga isso.
5. Execute **uma tarefa por vez**:
   - rode a verificação dela com `python3 governanca/fabrica.py evidencia --pasta specs/<apelido> --tarefa T#.#`: o código de saída
     decide. `UNPROVEN` quer dizer que falta a pessoa ou o Databricks; não é aprovação, e você não escreve `PASS` à mão;
   - anote o resultado na linha "Resultado";
   - só então marque `[x]`.
6. Numa tarefa com **G#**, pare antes de executar. Mostre o que vai fazer e o que já foi decidido, e espere a aprovação.
7. Depois da T1.3, rode `python3 governanca/modulos.py avaliar --pasta specs/<apelido>`, mostre o `MODULOS.md` e pergunte
   quais módulos entram: um, alguns, os recomendados ou todos (G11, SPEC § 15). Com a resposta, rode `planejar
   --gravar-tarefas` e registre a escolha em DECISOES.md. Não escolha módulos sozinho.
8. Ao fim de cada etapa (E0 a E9), mostre o critério de aceite do SPEC § 6 e diga se passou.

Regras do SPEC § 5, sempre:
- não escreva na base bruta (R1);
- pare nos gates (R2);
- não marque tarefa sem verificação (R3);
- cite a origem `P##`, `M#` ou `L##` de cada decisão (R4);
- copie os módulos em vez de editá-los (R5);
- varra o que for commitar (R6);
- agendas nascem pausadas (R7);
- pare se a cota ou a permissão acabar (R8);
- nunca escolha a base sozinho: pergunte e espere o G0 (R9);
- nome real de base nunca vai para o Git; rode `python3 governanca/apelidos.py verificar` antes de cada commit (R10).
- nenhuma linha crua nem dado pessoal sai do Databricks para você: leia só os agregados do `descobrir_base.py` (R11);
- grão e chave saem dos dados (SPEC § 13): proponha com a evidência, pergunte ao dono o que os dados não decidem e
  pergunte também qual motor usar (D-005). Número só com selo [SQL] ou [Genie conferida]; hipótese vai ao dono; leia
  também os metadados e a linhagem das origens para propor as relações e os joins.

## Ao terminar

Se mudou algum arquivo, feche com o Outcome Brief da skill `/fechar-entrega`: o que foi provado, o que não foi e o que espera a pessoa.

---
name: aplicar-base-bruta
description: Aplica o framework do pos_venda a uma base bruta (pendências de pagamento ou outra) que já está no Databricks, seguindo o SPEC de specs/aplicar-base-bruta, uma tarefa por vez, com os gates do dono e o próximo passo dado pela fábrica (governanca/fabrica.py). Use quando o pedido for aplicar o framework a uma base nova, retomar uma base em specs/<apelido>/ ou saber o próximo passo dela.
argument-hint: apelido da base (ex.: piloto_credito) ou nada, para começar pelo G0
---

Ponteiro para o Claude Code. A skill tem uma fonte só, a do Copilot: leia
[`.github/skills/aplicar-base-bruta/SKILL.md`](../../../.github/skills/aplicar-base-bruta/SKILL.md) e siga-a por inteiro,
a partir do passo 1. Não copie o conteúdo para cá: mude só a fonte.

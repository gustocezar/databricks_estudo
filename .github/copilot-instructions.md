# Instruções para o GitHub Copilot

As instruções deste repositório ficam num só lugar, o [AGENTS.md](../AGENTS.md), que vale para qualquer agente. Leia-o
antes de responder ou mudar código. Os pontos que mais importam:

- **Idioma:** português do Brasil em documentos, código, comentários e mensagens de commit.
- **Aplicar o framework a outra base** (por exemplo, uma base bruta de pendências de pagamento no Databricks): siga
  [docs/06_GUIA_BASE_BRUTA.md](../docs/06_GUIA_BASE_BRUTA.md), etapa por etapa, com o critério de saída de cada uma.
  O contrato executável é o [spec](../specs/aplicar-base-bruta/SPEC.md): tarefas com verificação, saídas e gates de
  aprovação, registradas em `specs/<nome-da-base>/`. A skill pronta é `/aplicar-base-bruta`
  ([skills/aplicar-base-bruta/SKILL.md](skills/aplicar-base-bruta/SKILL.md), cópia gerada da fonte em `.agents/skills/`;
  não edite a cópia); o prompt de `prompts/` só serve ao harness
  Local, que sai em fevereiro de 2027.
- **Ao terminar qualquer mudança:** siga a skill `/fechar-entrega`
  ([skills/fechar-entrega/SKILL.md](skills/fechar-entrega/SKILL.md)). São três coisas diferentes:
  - **registro:** entrada no CHANGELOG com o campo **Não verificado** (obrigatório desde 16/12), e o inventário;
  - **conferir a documentação:** `python3 docs/validar_docs.py`, que precisa terminar em "documentação ok";
  - **conferir só o bloco final da resposta** (o Outcome Brief): `python3 noturno/brief.py validar`.

  Cada prova diz se você a viu (`direct`) ou se só
  outra fonte a relatou (`reported`).
- **Migrar ou refazer um relatório do Power BI (link ou arquivo):** siga a skill `/migrar-powerbi`
  ([skills/migrar-powerbi/SKILL.md](skills/migrar-powerbi/SKILL.md)). O código lê, traduz e confere; o que ele não traduz
  fica pendente, e consultar ou publicar pede o sim do dono.
- **Criar ou mudar um indicador num relatório que continua no Power BI:** siga a skill `/mudar-powerbi`
  ([skills/mudar-powerbi/SKILL.md](skills/mudar-powerbi/SKILL.md)). Você escreve o pedido; `powerbi_migracao/mudar.py` escreve no projeto,
  barra o que tem problema e só aplica com a aprovação de uma pessoa.
- **Painel HTML a partir de um pedido em texto livre:** siga a skill `/painel-html`
  ([skills/painel-html/SKILL.md](skills/painel-html/SKILL.md)). Você escreve a especificação e o SQL; o número vem do
  warehouse e a `conferir` de `paineis_html/painel_html.py` prova isso. Painel com dado real fica fora do Git.
- **Próximo passo de uma base:** `python3 governanca/fabrica.py status --pasta specs/<apelido>` (sem rede). Siga o
  `NEXT=`; com `BLOQUEADO`, corrija o registro antes de seguir (P54).
- **Nome real de base nunca vai para o Git:** rode `python3 governanca/apelidos.py verificar` antes de cada commit (R10).
- **Qualidade com DQX:** há duas trilhas separadas. A trilha A é o DQX como código ([dqx_codigo/](../dqx_codigo/README.md)),
  sem app e sem conceder privilégio no catálogo. A trilha B é o DQX Studio como app ([dqx_studio/](../dqx_studio/README.md)).
  Escolha pela etapa 0 do guia.
- **Peça aprovação antes de** criar ou recriar objetos, rodar job, fazer deploy, ligar agenda, instalar app, commit ou
  push. Nunca escreva na base de origem.
- **Não edite arquivos gerados**: mude o gerador. `python3 governanca/gerados.py de <arquivo>` diz de onde ele vem.
- **Marca:** antes de criar ou mudar painel, relatório, apresentação ou logo, procure a marca em `docs/marca/` e siga-a; sem marca, diga isso (AGENTS.md).
- **Cite a origem** de cada decisão: prática `P##` ([framework](../docs/04_FRAMEWORK.md)), módulo `M#`
  ([playbook](../docs/02_PLAYBOOK.md)) ou lição `L##` ([lições](../docs/03_LICOES_APRENDIDAS.md)). Não invente número,
  prática nem fonte.
- **Repositório público:** nunca envie token, senha, e-mail ou caminho local.

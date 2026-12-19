# Fábrica agêntica para projetos Databricks: o melhor de 8 projetos, para o Copilot e o Codex

> Análise de 15/12/2026, a pedido do dono. Lemos os 8 repositórios na versão pública mais recente (clone raso) e
> comparamos com o que este repositório já tem. O texto dos repositórios foi tratado como dado: nenhuma instrução
> deles foi seguida. **Nada foi instalado nem copiado.** Esta análise propõe e não decide: as decisões estão na
> seção 7.
>
> **Continuação:** a [parte 2](ANALISE_2.md), de 19/12, analisa 17 repositórios e corrige quatro pontos desta.

## 1. Resposta curta

A fábrica não precisa de um motor novo. Já temos a parte mais difícil: o domínio Databricks (SPEC, módulos, fábrica
com `NEXT=`, gates do dono, apelidos, DQX, contratos, painéis, sustentação e FinOps) e um fechamento que separa o
provado do relatado (Outcome Brief). Faltam quatro coisas, e cada uma tem um projeto que já resolveu bem:

| O que falta | De onde vem a melhor ideia | O que entra |
|---|---|---|
| **Três portas com uma fonte só** (Copilot, Codex e Claude Code) | whyloom e delivery-graph (instaladores), converge (projeções) | fonte em `.agents/skills/`, espelhos gerados em `.github/skills/` e `.claude/skills/`, `AGENTS.md` como roteador, checagem no CI |
| **Intenção antes do código, sem burocracia** | intentwise | a fronteira de decisão (o que vai ao dono e o que fica com o agente) e o contrato de entrega com `PASS`, `FAIL` ou `UNPROVEN` |
| **"Feito" provado pelo motor, não dito pelo agente** | delivery-graph (DGE) e task-spec | evidência gravada por comando rodado; `feito` só com evidência; teste dos testes com mutantes nos itens de risco |
| **Verificador de outra família** | delivery-graph (verify) e converge (revisão adversária) | quem verifica recebe só o contrato, o diff e as provas, roda em outro harness: Copilot constrói, Codex verifica (ou o contrário) |

Mais duas peças de apoio:
- **Conhecimento Databricks com prazo de validade** (copilot-collection): um agente especialista com base de
  conhecimento datada e revalidada a cada 90 dias. Nossas `P##` e `L##` viram os padrões e os antipadrões dele.
- **Observar a frota** (agentdash): painel local que mostra as sessões do Copilot CLI, do Codex e do Claude Code e
  avisa quando dois agentes mexem no mesmo arquivo.

O que **não** vale trazer agora está na seção 5: a organização autônoma do DGE, as 8 passagens completas do converge,
o selo HMAC em todo item e o whyloom como peça central.

## 2. O que cada projeto é, de verdade

Contagem de testes e evals feita no clone (arquivos com "test" no nome ou em `tests/`, `evals/`).

| Projeto | O que é | Portas | Maturidade observada | Licença |
|---|---|---|---|---|
| **copilot-collection** | coleção de agentes, skills, instruções por padrão de arquivo, hooks e workflows para o Copilot, com foco em Microsoft (Fabric, Foundry, Power BI, Azure DevOps) | Copilot CLI e VS Code | 7 agentes com base de conhecimento (~15 arquivos cada), 22 skills, validador de 311 linhas contra a especificação de agentes; poucos testes (4) | MIT |
| **delivery-graph** (DGE) | grafo de entrega (demanda → requisito → trilha → nó) em `graph.json`, com o `done` imposto pelo motor: `verified` só pelo `dge verify` com evidência em disco | Claude Code e Copilot (adaptadores de execução); manifestos para Codex, Cursor, Kimi, opencode | 70 arquivos de teste; motor em Node; o próprio roadmap admite que a verificação cruzada entre agentes ainda é destino | MIT |
| **intentwise** | uma skill pequena: intenção → implicações → decisões que importam → autonomia → evidência; contrato de entrega e verificação `PASS`/`FAIL`/`UNPROVEN` | qualquer harness que leia Agent Skills | skill de 53 linhas, 7 referências, validador de contrato e 13 testes/evals | MIT |
| **archflow** | gera um HTML animado da arquitetura a partir do código, com um layout de medalhão para ETL e Databricks | Claude Code (plugin) | 4 modelos HTML, sem testes | **sem arquivo LICENSE** (o README cita MIT) |
| **agentdash** | painel de terminal só de leitura que liga cada sessão de agente à sua worktree e detecta colisão de arquivos | lê sessões de Claude Code, Copilot CLI e Codex (verificados) | Go, 11 arquivos de teste | MIT |
| **whyloom** | memória do projeto: grafo de arquivos e símbolos ligado a decisões, restrições e alternativas rejeitadas; uma decisão só governa se aponta para código real | Codex (`.agents/skills`), Copilot (`.github/skills`), Claude Code; servidor MCP só de leitura | Python, 54 arquivos de teste, publicado no PyPI | MIT |
| **converge** | coordenador fino entre Seamwise (decomposição) e Task-Spec (tarefa): 8 passagens, da ideia ao PR, cada uma com seu gate; autoridade sem duplicação | Codex e Kimi (`.agents/skills`), Claude Code, Grok; **sem porta do Copilot** | bash e Python, 148 arquivos de teste | MIT |
| **task-spec** | contrato de uma tarefa atômica: escopo, evals executáveis, selo HMAC, entrega ao executor e aceite independente; auditoria dos evals com mutantes | Codex (`integrations/codex`), Claude Code, GitHub Action; **sem porta do Copilot** | bash, 34 arquivos de teste; o piloto B deste repositório (15/12) rodou o ciclo inteiro | MIT |

Duas leituras importam para a decisão:
- **Copilot e Codex não têm o mesmo suporte.** Só três projetos cobrem o Copilot (copilot-collection, DGE e
  whyloom). O converge e o task-spec cobrem o Codex, mas não o Copilot. A fábrica precisa garantir as duas portas por
  conta própria, e não herdar isso de um projeto.
- **Os projetos do mesmo autor se sobrepõem.** O DGE, o converge e o task-spec resolvem o mesmo problema (o "pronto"
  com prova) em camadas diferentes. Adotar os três juntos criaria três fontes de verdade para o estado de uma
  tarefa. O converge diz isso com todas as letras: capacidade duplicada é tolerável, autoridade duplicada não.

## 3. O que este repositório já tem (e onde ele já é melhor)

| Peça | Onde está | Equivalente nos projetos | Situação |
|---|---|---|---|
| Domínio Databricks de ponta a ponta | `specs/aplicar-base-bruta/` (SPEC, passo a passo, `modulos.yml`), `governanca/`, `dqx_*`, `contratos/`, `sustentacao/`, `finops/` | nenhum projeto tem; o copilot-collection tem Fabric, não Databricks | **vantagem nossa** |
| Próximo passo único, que falha fechado | `governanca/fabrica.py status` (`NEXT=`, P54) | `evidence-to-next-pass` do converge; `dge status` | equivalente |
| Gates do dono e decisões numeradas | G0 a G11, `D-###`, R1 a R11 | fronteira de decisão do intentwise; os 7 gates do DGE | equivalente, mas sem uma regra explícita de **o que não perguntar** |
| Fechamento com prova | `/fechar-entrega`, `noturno/brief.py` (Outcome Brief) | relatório de verificação do DGE; `PASS`/`FAIL`/`UNPROVEN` do intentwise | equivalente; falta o `UNPROVEN` por critério |
| Duas portas com fonte única | `.github/skills/` + ponteiro `.claude/skills/`, checagem no `validar_docs.py` | instaladores do whyloom e do DGE | **falta a porta do Codex** (`.agents/skills/`) |
| Por quê de cada decisão | `P##`, `L##`, `D-###`, CHANGELOG | registros do whyloom | equivalente em conteúdo; **sem ligação com o arquivo** que a decisão governa |
| Vigia das fontes e loop noturno | `noturno/` | revalidação de 90 dias do copilot-collection | parecido; falta a data de validade por arquivo de conhecimento |
| Tarefa selada com aceite | piloto B do Task-Spec (`noturno/TASKSPEC.md`) | task-spec | provado uma vez; recomendação: não usar como portão do loop ainda |

## 4. O que pegar de cada um, e por quê

### 4.1 Portas: uma fonte, três destinos (whyloom, DGE, converge)

**Ideia:** cada harness lê um diretório diferente. Segundo os próprios instaladores, o Codex lê `.agents/skills/`, o
Copilot lê `.github/skills/` e o Claude Code lê `.claude/skills/`. O whyloom resolve isso com um instalador por
plataforma. O DGE detecta o harness pela pasta-marcador. O converge projeta exatamente as mesmas skills em cada
destino.

**Como entra aqui:**
- A fonte passa a ser `.agents/skills/<nome>/SKILL.md`, o padrão aberto que o Codex lê sem ajuste.
- `.github/skills/` e `.claude/skills/` viram ponteiros gerados por um script (`portas.py gerar`), nunca escritos à
  mão.
- A checagem que já existe no `validar_docs.py` passa a cobrir as três portas.
- O `AGENTS.md` continua como roteador. O Codex o lê nativamente; o Copilot o lê e também o `copilot-instructions.md`,
  que segue com as 7 regras obrigatórias.

**Por quê:** é a peça de menor custo e maior efeito. Sem ela, o Codex simplesmente não enxerga as skills.

**A confirmar na prova:** o roteiro `PROVA_COPILOT.md` ganha uma coluna para o Codex. A doc oficial de cada harness
muda rápido; os caminhos acima vêm do código dos projetos, não de teste nosso.

### 4.2 Intenção: a fronteira de decisão (intentwise)

**Ideia:** antes de construir, o agente lê o repositório e separa o que é do dono (impacto alto, reversão cara,
segurança, dado pessoal, semântica de falha, compatibilidade) do que é dele (nome, lugar do módulo, refatoração
mecânica). Ele pergunta só o primeiro grupo, com uma recomendação. O resultado é um contrato curto: intenção,
resultado observável, decisões, restrições, critérios de aceite e a evidência exigida em cada critério. Na entrega,
cada critério sai como `PASS`, `FAIL` ou `UNPROVEN`. Nunca se rebaixa a evidência exigida.

**Como entra aqui:** uma skill `definir-entrega`, que grava `specs/<apelido>/CONTRATO.md`. A fronteira Databricks já
está escrita nas nossas regras: custo e cota, deploy, agenda ligada, grant no Unity Catalog, dado pessoal, a base de
origem (R1), o nome real da base (R10), regra de qualidade aprovada (P41). O que falta é a lista do que o agente
**não** pergunta. O `brief.py` passa a aceitar `UNPROVEN` como resultado de uma prova.

**Por quê:** ataca os dois erros mais caros dos agentes em dados: construir a coisa errada e perguntar demais.

### 4.3 "Feito" com prova executada (DGE e task-spec)

**Ideia do DGE:** a tarefa não chega a `done` sem `verified`, e `verified` só é criado pelo comando de verificação
contra evidência gravada em disco. Nenhum caminho, nem o automático, pula esse passo. **Ideia do task-spec:** o eval
precisa distinguir o trabalho do estado anterior. Ele passa com a mudança e falha no estado anterior e nos mutantes
declarados (`eval-audit`).

**Como entra aqui:**
- `fabrica.py evidencia <tarefa> -- <comando>` roda o comando, grava a saída, o código de saída, o hash e a data em
  `specs/<apelido>/evidencias/` e só então aceita o `[x]`.
- O `status` passa a bloquear (`BLOQUEADO`) uma tarefa marcada sem evidência executada. Hoje ele já bloqueia
  Resultado vazio e prova citada que não existe.
- O `eval-audit` com 2 ou 3 mutantes vale só para os itens que mudam portões (fábrica, E9, qualidade), como o piloto
  B recomendou.

**Por quê:** é o "pronto sem prova", que foi o achado alto das revisões independentes. Com a evidência executada, o
`direct` do Outcome Brief deixa de depender da honestidade do agente.

### 4.4 Verificador de outra família (DGE verify e converge Pass 4)

**Ideia:** quem verifica roda num contexto novo e recebe só o contrato, o diff e as provas, nunca o raciocínio de quem
construiu. Para risco alto, roda em outro harness, e se não houver outro, falha fechado. O converge usa um modelo de
outra família como adversário antes de dar a tarefa por resolvida.

**Como entra aqui:** Copilot e Codex já são duas famílias. Uma skill `verificar-entrega` monta o pacote do
verificador (contrato, `git diff`, evidências) e escreve o veredito por critério em
`specs/<apelido>/verificacoes/`. A regra é que quem constrói não verifica, nos itens de risco (gates G#, mudanças na
gold, regra de qualidade, contrato ODCS).

**Por quê:** o dono vai usar os dois harnesses de qualquer jeito. Transformar isso em verificação cruzada custa quase
nada e é o que nenhum harness sozinho oferece.

### 4.5 Especialista Databricks com prazo de validade (copilot-collection)

**Ideia:** um agente por domínio, com corpo curto e uma base de conhecimento separada: conceitos, padrões prontos,
antipadrões (o errado e o certo lado a lado), referência rápida e um `_manifest.yaml` com `last_validated` e
confiança por arquivo. Um hook avisa quando a base passa de 90 dias, e uma skill a revalida.

**Como entra aqui:**
- Um `databricks-especialista` com base montada das nossas fontes: `L##` vira antipadrão, `P##` vira padrão e o
  roteiro de cada bloco vira referência.
- A Free Edition fica como restrição explícita: 1 warehouse, cota, 3 apps, sem Claude no Model Serving.
- A revalidação entra no vigia do loop noturno (`noturno/fontes/`), que já acompanha as skills e os aceleradores.
- Formato de agente do Copilot: `.github/agents/<nome>.agent.md`. No Codex, o mesmo conteúdo entra como skill.

**Por quê:** o conhecimento Databricks envelhece rápido (CLI, bundles, DQX, Genie). Uma base com data de validade
torna isso visível, em vez de o agente responder de memória.

### 4.6 Apoios opcionais

- **agentdash:** útil no dia em que houver dois agentes em paralelo (por exemplo, Copilot e Codex em worktrees). Não
  precisa de integração, porque só lê. Requer Go para compilar.
- **whyloom:** a regra dele é a melhor ideia de memória que vimos: uma decisão só governa se aponta para código real.
  Vale um piloto de leitura (`context` e `impact`) quando a fábrica estiver estável. Ele indexa Python, mas não
  notebook, SQL nem YAML de bundle como linguagem própria. No nosso caso, boa parte do "porquê" está exatamente aí.
- **archflow:** o layout de medalhão é bonito para apresentações. Sem arquivo de licença no repositório, use só como
  referência visual, sem copiar os modelos. Já temos diagramas gerados em `docs/modelo_dados/`.
- **copilot-collection, hooks:** o `secrets-scanner` no fim da sessão espelha a nossa varredura (L70). Como hook, é
  conveniência. A barreira continua no CI.

## 5. O que deixar de fora (por enquanto)

| Não trazer | Por quê |
|---|---|
| Organização autônoma do DGE (`orchestrate`, agentes sintetizados, reorganização por A/B) | autonomia que pede governança e cota que a Free Edition não tem; o próprio DGE diz que o lado cruzado ainda é destino |
| As 8 passagens completas do converge (BRD → tech-spec → ADR → raias → revisão → Task-Spec → issues → loop) | cerimônia demais para produto de dados; nosso SPEC já faz a descida com etapas E0 a E9; pegamos só a revisão adversária e o "próximo passo pela evidência" |
| Selo HMAC do task-spec em todo item | a chave precisa morar fora do agente; muda o commit direto no `main` do loop (decisão de 29/11) |
| `graph.json` do DGE como fonte de estado | duplicaria a autoridade com `specs/<apelido>/TAREFAS.md` e o `fabrica.py`; pegamos a regra (feito só com evidência), não o armazenamento |
| whyloom como núcleo | não cobre SQL, notebook e bundle; o nosso "porquê" vive em `P##`, `L##`, `D-###` e CHANGELOG |
| Os agentes Microsoft do copilot-collection | outro domínio (Fabric, Foundry); pegamos o formato e a disciplina, não o conteúdo |

## 6. Arquitetura proposta

```text
                 ┌──────────── portas (geradas de uma fonte) ────────────┐
 dono ─pedido─▶  │ .agents/skills (Codex) · .github/skills (Copilot)     │
                 │ .claude/skills (Claude Code) · AGENTS.md (roteador)   │
                 └───────────────────────────┬───────────────────────────┘
                                             ▼
 1 definir-entrega ─▶ CONTRATO.md (intenção, decisões do dono, critérios, evidência exigida)   [intentwise]
                                             ▼
 2 aplicar-base-bruta / módulos ─▶ fabrica.py status → NEXT= (um passo por vez, gates G#)     [já temos]
                                             ▼
 3 executar ─▶ fabrica.py evidencia T# -- <comando>  (saída, hash, data; sem isso não há [x])  [DGE]
                                             ▼
 4 verificar-entrega (outro harness: contrato + diff + evidências) → PASS / FAIL / UNPROVEN    [DGE, converge]
   + eval-audit com mutantes nos itens que mudam portões                                      [task-spec]
                                             ▼
 5 fechar-entrega ─▶ CHANGELOG (Não verificado) + Outcome Brief (brief.py)                    [já temos]

 apoio: databricks-especialista (base datada, revalidada pelo noturno)   [copilot-collection]
        agentdash para ver a frota · whyloom em piloto de leitura          [opcionais]
 CI: validar_docs (portas, regras, CHANGELOG, Outcome Brief), testar de cada script, apelidos, varredura L70
```

**Onde mora:** o núcleo, que serve a qualquer projeto (portas, `definir-entrega`, evidência, `verificar-entrega`,
`fechar-entrega`, `brief.py`), sai para um repositório-modelo próprio. O pacote Databricks (SPEC, módulos, `fabrica.py`,
geradores, especialista) fica como módulo que o modelo instala. Este repositório vira o primeiro consumidor e a
referência. É a decisão 1 da seção 7.

## 7. Sequência e decisões do dono

| Fase | Entrega | Prova de saída | Custo de workspace |
|---|---|---|---|
| **F0** | porta do Codex: fonte em `.agents/skills/`, espelhos gerados, `validar_docs` com 3 portas | o roteiro das duas portas, agora com três (Copilot, Codex, Claude Code), passa | nenhum |
| **F1** | skill `definir-entrega` e `UNPROVEN` no `brief.py` | um contrato real numa base (por exemplo, sinistros), com o dono aprovando só as decisões da fronteira | nenhum |
| **F2** | `fabrica.py evidencia` e o bloqueio de `[x]` sem evidência executada | `fabrica.py testar` com os casos novos; uma tarefa do piloto refeita com evidência | só se a tarefa rodar SQL (com o sim do dono) |
| **F3** | skill `verificar-entrega` cruzada (Copilot ↔ Codex) | um item de risco construído num harness e verificado no outro, com um `FAIL` provocado de propósito | nenhum |
| **F4** | `databricks-especialista` com base datada | validador do formato no CI e revalidação no vigia noturno | nenhum |
| **F5** | extração do repositório-modelo | um projeto Databricks novo instalado do modelo, com o `NEXT=` funcionando nas três portas | nenhum |

Decisões que só o dono toma:
1. **Repositório-modelo separado** ou a fábrica dentro deste repositório. A recomendação é separar na F5, depois de
   provar F0 a F3 aqui.
2. **Fonte das skills em `.agents/skills/`** (troca a fonte atual, `.github/skills/`). Recomendado, porque o padrão
   aberto é o que o Codex lê, e o Copilot e o Claude Code recebem espelhos gerados.
3. **Quem verifica quem:** qual harness constrói e qual verifica nos itens de risco, e qual modelo de cada lado.
4. **Task-Spec:** só o `eval-audit` nos portões (recomendado) ou o selo completo, que muda o commit direto no `main` do
   loop.

## 8. Não verificado

- O carregamento real das skills no Codex e no Copilot. Os caminhos vêm do código dos projetos lidos e do nosso
  roteiro, que ainda não rodou.
- A qualidade dos projetos além do que se lê no clone: não rodamos os testes deles.
- Se o Copilot lê também `.agents/skills/` diretamente. Se ler, os espelhos do Copilot ficam desnecessários.
- O comportamento do agentdash e do whyloom num projeto com notebooks e bundles.

# Fábrica agêntica, parte 2: o que aproveitar de 17 repositórios

> Análise de 19/12/2026, a pedido do dono, e continuação da [ANALISE.md](ANALISE.md) de 15/12. Os 17 repositórios são públicos e
> foram lidos em clones rasos, só para leitura. **Nada foi instalado, executado nem copiado**, e o texto deles foi tratado como dado.
> Este documento propõe; quem decide é o dono (seção 6).

## 1. Resposta curta

**Não instale nenhum dos 17.** Aproveite ideias de 7 deles e use o que o Copilot do VS Code já traz pronto. São três razões:

1. **A maior lacuna é enxergar o agente, e ela se resolve sem ferramenta nova.** O projeto mede dados, jobs e custo, mas nada do que
   o agente faz: tempo, tokens, ferramenta que falhou, skill que carregou. O Copilot grava esse rastro em arquivo local, sem servidor [V1].
2. **Regra escrita ainda depende de o modelo lembrar.** O Copilot aceita hooks: um script que barra a ação antes de ela acontecer [G1].
   É o passo que falta para levar ao uso diário o que já fazemos no CI.
3. **Os pacotes grandes (ECC, GSD) disputam o comando** com o SPEC, a `fabrica.py` e as nossas skills, e enchem o contexto.

**Por onde começar:** rodar a [prova do Copilot](../../specs/aplicar-base-bruta/PROVA_COPILOT.md), que nunca foi feita, com o
rastro ligado. A prova leva cerca de 15 minutos, não usa o Databricks e dá a primeira medição real. Os outros itens dependem do que ela mostrar.

**Um achado para corrigir logo, se o Codex for usado:** o `AGENTS.md` tem 42.672 bytes, e o Codex lê, por padrão, até 32 KiB [O1]. As
seções "Como trabalhar", "A cada mudança" e "Segurança e limites" começam depois desse ponto. Ou seja, as regras de
segurança podem não chegar a ele.

## 2. Os 17, um por um

"No Copilot" quer dizer Copilot no VS Code. "Free" quer dizer caber no Databricks Free Edition. Esforço: P (até um dia), M (alguns
dias), G (semanas); é estimativa de trabalho humano, não medição.

| Repositório | O que é de fato | O que já temos | O que aproveitar | No Copilot / no Free | Esforço e risco | Veredito |
|---|---|---|---|---|---|---|
| **ws-5-langfuse-observability** | roteiro de workshop para observar um agente com Langfuse; a pasta do código está vazia de propósito | gabarito da Genie, testes sem rede | o método: um rastro por pergunta, avaliador por código antes do juiz de IA, comparar versões com repetição, falha revisada vira gabarito | método sim / Langfuse não: sobe em Docker, com cerca de 8 GB | M; sem licença, só ideia | **Adaptar** o método |
| **uc-northwind-pay-edp** | caso de bootcamp: sistema legado × planta nova de dados | homologação do Power BI, comparação de modelos, paridade de KPI | separar "igual ao antigo" de "certo pelo contrato" e classificar cada diferença | sim / sim | M; sem licença, só ideia | **Adaptar** |
| **brief-spec** 0.6.0 | formato e validador do fecho de uma tarefa | já usamos o formato, com [brief.py](../../noturno/brief.py) | avisar quando o commit mudou depois da prova; cartão para o Teams, mais tarde | suporte "experimental" / sim | P; baixo | **Adaptar** uma ideia |
| **intentwise** | skill pequena de intenção, decisão e evidência | Outcome Brief, gates do dono | o veredito `UNPROVEN` (não provado), que a análise de 15/12 já indicava e ainda não foi feito | sim / sim | P; baixo | **Adaptar** (F1 da parte 1) |
| **gsd-core** | ciclo completo de planejar, executar e verificar, com instalador | SPEC, `TAREFAS.md`, `fabrica.py`, módulos | cada verificação diz **quando falha**; "não li" é diferente de "não existe"; investigação só de leitura | instala, com 1 hook só consultivo / sim | P para as ideias, G para o pacote; duas autoridades | **Adaptar** ideias; não instalar |
| **ECC** 2.2.3 | coleção de 72 agentes, 329 skills e hooks | 4 skills próprias, portões, P55 | medir se a skill foi seguida; a ponte que não fecha com resíduo sem explicação | só instruções no chat; os hooks não foram levados / sim | P para as ideias; contexto cheio e cadeia de suprimentos | **Adaptar** 2 ideias; descartar o pacote |
| **archflow** | HTML animado de arquitetura, com layout de medalhão | [mapa das funcionalidades](../../docs/funcionalidades/mapa.html), marca | referência visual para o slide de arquitetura, com gerador nosso | é plugin do Claude Code / sim | P; sem arquivo de licença | **Adaptar** a ideia |
| **graphify** | grafo de código local, sem modelo de IA para o código; lê SQL e YAML | `rg`, mapa do AGENTS, linhagem de dados | responder "o que quebra se eu mudar isto?" | tem instalador para o Copilot / sim, roda na máquina | M; não achei leitor de notebook; guarda as perguntas num log local | **Adiar**: piloto medido |
| **task-spec** | tarefa assinada que se verifica sozinha | o [piloto](../../noturno/TASKSPEC.md) já decidiu: só os mutantes | nada novo; este espelho (3.7.0) está atrás do usado no piloto (3.9.0) | sim / sim | já pago | **Adiar** (mantém a decisão) |
| **whyloom** | grafo das decisões do código | framework `P##`, lições, CHANGELOG | nada além do que o graphify cobre melhor (SQL e YAML) | parcial / sim | M | **Adiar** |
| **agentdash** | painel de terminal que observa sessões | nada igual | ideia de ver colisão entre agentes | não: lê o Copilot CLI, não o chat do VS Code / sim | M; só macOS e Linux | **Adiar** |
| **gsd-graph** | grafo de fatos de documentos, com citação | `licoes.py buscar`, documentos com fonte | nada agora; não indexa o nosso código | o Copilot não está na lista / sim | M | **Descartar** |
| **converge** | 8 passagens de revisão adversária | portões e mutantes | nada novo desde 15/12 | parcial / sim | G; cerimônia | **Descartar** agora |
| **seamwise** | divide uma iniciativa grande em raias | SPEC e módulos | nada: o projeto tem uma pessoa | parcial / sim | G; cerimônia | **Descartar** |
| **gsd-pi** | agente de terminal próprio, concorrente do Copilot | nada igual | sessão de depuração gravada (ideia) | não é plugin / sim | G | **Descartar** |
| **scroll-world** | página com vídeo 3D feito por serviço pago de IA | estúdio e apresentações | nada: é enfeite, custa por vídeo e manda conteúdo para fora | não se aplica | M; custo e sigilo | **Descartar** |
| **rea** | engenharia reversa de programas e sites | nada, e não precisamos | nada | não se aplica | alto risco de política da empresa | **Descartar** |

**O que mudou desde 15/12:** nada em seamwise, intentwise, converge, archflow, whyloom, task-spec, agentdash, brief-spec e
northwind (0 commits no branch padrão). O que a parte 1 disse deles continua valendo.

**Licença.** northwind, ws-5 e archflow não têm arquivo de licença: só a ideia, escrita por nós, nunca o código. graphify é
Apache-2.0; os demais são MIT, com o aviso mantido se algum trecho for copiado.

## 3. Os objetivos do dono: o que existe, o que falta, o que fazer

| Objetivo | Já existe | Falta | Melhor opção |
|---|---|---|---|
| **Observabilidade dos agentes e da IA** | custo e uso da Genie no FinOps; gabarito da Genie | nenhum rastro do que o agente faz | rastro nativo do Copilot em arquivo, lido por um script nosso; MLflow no Databricks depois |
| **Monitoramento** | sustentação, conformidade, FinOps, alertas | acompanhar a qualidade da IA no tempo | acerto, custo e tempo por versão, com o mesmo gabarito e repetição |
| **Desempenho agêntico** | 4 skills curtas, `NEXT=` único, módulos | medir antes de mexer; `AGENTS.md` pesado (cerca de 10 mil tokens, estimados, por sessão) | encurtar o `AGENTS.md` e comparar o rastro antes e depois |
| **Depuração e rastreio** | `licoes.py buscar` (P55), runbooks | ligar a falha ao passo em que ela nasceu | rastro + hook que chama a busca depois de uma falha; no VS Code, os Agent Debug Logs [V2] |
| **Mais determinismo** | geradores, portões, 230 mutantes, testes sem rede | a regra só age no CI ou se o modelo lembrar | hooks que barram na hora; `UNPROVEN` no lugar de "feito" |
| **Apresentação final** | 4 apresentações no Claude, por público | uma versão única, atual e que abra em qualquer máquina sem o Claude | um arquivo `.pptx` ou HTML, com a fonte de cada número e roteiro da demonstração |

### Determinístico ou agêntico, em cada camada

A regra é uma só: **o modelo propõe, o código decide, e a pessoa aprova o que é irreversível.**

| Camada | Fica com o modelo | Fica com o código |
|---|---|---|
| Pedido e plano | entender o pedido e perguntar | `fabrica.py` diz o próximo passo |
| Geração | escrever a regra, o SQL e o painel na fonte | os geradores escrevem o arquivo final |
| Ação | escolher a ferramenta | o hook barra arquivo gerado, commit, deploy e consulta sem o sim |
| Resposta da Genie | transformar a pergunta em SQL | metric view calcula; o gabarito confere |
| Verificação | explicar a diferença | o script compara e bloqueia o que ficou sem explicação |
| Fecho | escrever o resumo | `brief.py validar` confere |

### Onde rodaria a observabilidade

| Opção | Onde roda | Cabe hoje? |
|---|---|---|
| **Copilot em arquivo + leitor nosso** (recomendada) | na máquina da pessoa | sim: sem servidor, cota ou app |
| MLflow Tracing | no Databricks, com rastros em tabelas do Unity Catalog [D1] | talvez: não ocupa vaga de app, mas a consulta gasta a cota do warehouse; falta testar no Free Edition |
| Langfuse | Docker na máquina ou servidor da empresa | não no Databricks: os 3 apps estão em uso; só se a empresa já tiver um |

Por padrão, o rastro do Copilot **não** grava o texto da conversa. Deixe assim: o texto pode ter dado pessoal. O arquivo fica fora do Git.

## 4. Plano, na ordem

> O plano virou um spec executável em [specs/harness](../../specs/harness/SPEC.md), com a autonomia, as paradas e o CI de cada fase.

| # | O que | Onde entra | Como conferir | Depende do dono? |
|---|---|---|---|---|
| **1** | **Prova do Copilot com o rastro ligado.** As 3 provas que já existem, agora com o arquivo de rastro | `specs/aplicar-base-bruta/PROVA_COPILOT.md` (a tabela está vazia) | tabela preenchida, com versão e modelo; o arquivo mostra qual skill carregou | **Sim**: só ele tem o Copilot aberto, e a empresa pode restringir |
| **2** | **`AGENTS.md` abaixo de 32 KiB**, com a segurança no começo e as tabelas grandes em arquivo próprio | `AGENTS.md`, `governanca/portas.py` (checagem do tamanho) | `portas.py checar` reprova acima do limite; mutante pego; o rastro compara os tokens antes e depois | Sim para o commit |
| **3** | **Hooks do Copilot**: barrar edição de arquivo gerado; pedir o sim em commit, push, deploy e consulta; buscar no histórico depois de uma falha; exigir o Outcome Brief no fim | `.github/hooks/`, com a lógica num só script em `governanca/` | casos de permitir, negar e erro sem rede, mais mutantes; depois, a mesma ação barrada no VS Code | Sim: commit, e saber se a empresa permite hooks |
| **4** | **Leitor do rastro**: tempo, tokens, ferramenta que falhou, repetição e skill usada, sem texto nem nome | `governanca/rastro.py` | `testar` com rastro fictício; totais iguais aos do item 1 | Só o arquivo do item 1 |
| **5** | **`fabrica.py evidencia` com `UNPROVEN`**: "feito" exige comando rodado, e cada prova diz quando falharia. Na homologação e na comparação, separar "igual ao antigo" de "certo pelo contrato" | `governanca/fabrica.py`, `linhagem_base.py`, `powerbi_migracao/homologar.py` | tarefa sem prova sai `UNPROVEN`; diferença sem explicação bloqueia; mutantes | Sim para o commit; o aceite de diferença continua com ele |
| **6** | **Avaliar a IA com repetição**: cada pergunta da Genie 3 vezes, com acerto, variação, tempo e tipo de falha | `governanca/genie.py` (hoje roda 1 vez) | lógica testada sem rede; depois, uma rodada real | **Sim**: gasta a cota |
| **7** | **Apresentação final**: problema, arquitetura, demonstração, ganhos, controles e o que falta | pasta nova em `docs/`, cores de `docs/marca/marca.json` | cada número com a fonte; ensaio cronometrado; abre sem internet e sem o Claude | **Sim**: público, tempo, formato e marca |

Se a apresentação já tiver data, o item 7 passa para logo depois do item 1.

**Cuidados nos hooks (item 3):**
- se o script dá erro, o Copilot nega a ação; se ele **estoura o tempo, a ação passa** [G1]. Por isso o hook soma ao CI, não o
  substitui, e precisa ser rápido;
- os scripts precisam de versão para Windows, porque o sistema da outra máquina pode ser outro;
- o bloqueio no fim da sessão tem limite de tentativas; sem isso, vira laço.

## 5. O que esta análise corrige na de 15/12

| A parte 1 dizia | Agora |
|---|---|
| Um verificador de outra família: Copilot constrói, Codex confere | pode não existir: com configuração gerenciada pela empresa, o VS Code desliga Claude e Codex, salvo permissão [V3]. O substituto é um agente verificador no próprio Copilot, só de leitura e com outro modelo [V4] |
| agentdash para observar a frota | não lê o chat do VS Code; o rastro nativo é melhor |
| Piloto do whyloom para o grafo | se houver piloto de grafo, é o graphify, que lê SQL e YAML; medir contra a busca comum |
| Dúvida sobre a skill aparecer duas vezes no Copilot | a documentação do CLI diz que, com nomes iguais, vale a primeira pasta [G2]; falta ver na tela do VS Code |

## 6. Decisões do dono

1. Rodar o item 1. É a única que destrava as outras.
2. A empresa permite hooks, skills do repositório e o rastro em arquivo?
3. A apresentação final tem data, público e formato?

## 7. Não verificado

- **Nada foi executado** nos 17 repositórios. Testes, ganhos e economia de tokens que eles anunciam são alegação deles.
- rea, ECC, gsd-core, gsd-pi e graphify são grandes: foram lidos por README, documentos e arquivos principais, não linha a linha.
- Rastro, hooks, agentes e skills do Copilot vêm da documentação, não de teste. As opções de rastro do Agent Host são
  experimentais e podem mudar de nome.
- Não sabemos a versão do VS Code, o sistema nem a política do ambiente de destino.
- O MLflow com rastros no Unity Catalog não foi testado no Free Edition. A página de limites não o cita entre os bloqueios, o que não prova que funciona.
- O corte do `AGENTS.md` no Codex vem da documentação e do tamanho do arquivo; não foi visto numa sessão. Não achamos limite
  equivalente publicado para o Copilot.
- O graphify não foi testado com os nossos SQL, YAML e notebooks.
- O repositório que seria a origem do task-spec deu 404; a versão 3.9.0 do piloto não foi comparada com este espelho.
- Os tokens são estimativa: caracteres divididos por 4.

## 8. Fontes

**Repositórios** (commit lido):

| Repositório | Commit | Licença | Arquivos que sustentam a avaliação |
|---|---|---|---|
| [uc-northwind-pay-edp](https://github.com/luanmorenommaciel/uc-northwind-pay-edp) | `7ac6382` | sem licença | `validation/golden-match/golden_match.py` |
| [seamwise](https://github.com/luanmorenommaciel/seamwise) | `a49748e` | MIT | README |
| [brief-spec](https://github.com/luanmorenommaciel/brief-spec) | `4bedea6` | MIT | README e a tabela de suporte por ferramenta |
| [ws-5-langfuse-observability](https://github.com/gustocezar/ws-5-langfuse-observability) | `4f364aa` | sem licença | README, os 14 prompts, `src/observability/` |
| [rea](https://github.com/morluto/rea) | `98f8f53` | MIT | README |
| [ECC](https://github.com/affaan-m/ECC) | `794513a` | MIT | README e as skills `skill-comply`, `metric-reconciliation`, `loop-design-check` e `agent-introspection-debugging` |
| [intentwise](https://github.com/rafaelolsr/intentwise) | `b10981b` | MIT | a skill e suas referências |
| [converge](https://github.com/niltontac/converge) | `f6df8af` | MIT | README |
| [archflow](https://github.com/rafaelolsr/archflow) | `40bff6a` | README cita MIT, sem arquivo | README e modelos HTML |
| [whyloom](https://github.com/gustocezar/whyloom) | `7972276` | MIT | README |
| [gsd-core](https://github.com/open-gsd/gsd-core) | `f42dd5f` | MIT | README, `forensics.md`, instalador do Copilot |
| [gsd-pi](https://github.com/open-gsd/gsd-pi) | `86c1c3b` | MIT | README |
| [gsd-graph](https://github.com/open-gsd/gsd-graph) | `b105e4d` | MIT | README |
| [task-spec](https://github.com/malungodigital/task-spec) | `f027899` | MIT | README |
| [scroll-world](https://github.com/oso95/scroll-world) | `71cc36d` | MIT | README |
| [agentdash](https://github.com/rafaelolsr/agentdash) | `ccc83c8` | MIT | README |
| [graphify](https://github.com/Graphify-Labs/graphify) | `05849b4` | Apache-2.0 | README, extratores e instaladores |

**Documentação oficial** (lida em 19/12/2026):

- [V1] VS Code, monitorar agentes com OpenTelemetry: <https://code.visualstudio.com/docs/agents/guides/monitoring-agents>
- [V2] VS Code, Agent Debug Logs: <https://code.visualstudio.com/docs/agents/agent-troubleshooting/chat-debug-view>
- [V3] VS Code, tipos de agente e configuração gerenciada: `agent-harnesses.md`, `hooks.md` e `agent-skills.md` em
  <https://github.com/microsoft/vscode-docs>
- [V4] VS Code, agentes personalizados: <https://code.visualstudio.com/docs/agent-customization/custom-agents>
- [G1] GitHub, referência de hooks do Copilot, e [G2] referência de comandos do Copilot CLI (`cli-command-reference.md`):
  <https://github.com/github/docs>
- [O1] OpenAI, AGENTS.md no Codex (`project_doc_max_bytes`, 32 KiB): <https://developers.openai.com/codex/guides/agents-md>
- [D1] Databricks, rastros do MLflow no Unity Catalog:
  <https://docs.databricks.com/aws/en/mlflow3/genai/tracing/trace-unity-catalog>; limites do Free Edition:
  <https://docs.databricks.com/aws/en/getting-started/free-edition-limitations>

**Deste projeto:** [AGENTS.md](../../AGENTS.md), [ANALISE.md](ANALISE.md), [TASKSPEC.md](../../noturno/TASKSPEC.md),
[fabrica.py](../../governanca/fabrica.py), [portas.py](../../governanca/portas.py), [mutantes.py](../../governanca/mutantes.py),
[licoes.py](../../governanca/licoes.py), [genie.py](../../governanca/genie.py), [homologar.py](../../powerbi_migracao/homologar.py)
e o [manual do cliente](../../docs/08_MANUAL_DO_CLIENTE.md), seção 13.

## 9. Power BI no copilot-collection (22/12/2026)

Pedido do dono: o que o [copilot-collection](https://github.com/rafaelolsr/copilot-collection) (commit `87a023e`, MIT) acrescenta ao Power BI. Ele tem
um agente de DAX e TMDL, instruções de escrita e a skill `powerbi-reverse-engineer`, que lê modelos e projeta uma tabela única no Fabric.

| O que ele traz | Temos? | Decisão |
|---|---|---|
| Ler TMDL: tabelas, medidas, relações, papéis | sim, e também `.pbix`, `.pbit`, link e visuais (`powerbi_migracao/leitor.py`) | não adotar |
| Juntar vários modelos numa base comum | em parte: o `lote.py` lê vários, mas não compara um relatório com o outro | **adotar a ideia, 1º**: tabelas em comum e a mesma medida com fórmulas diferentes, com destino na gold e nas metric views |
| Revisão de DAX por regras | em parte: faltam `FORMAT()` em medida, data fixa na fórmula e divisão com `/` | **adotar, 2º**: como achados do assessment |
| Horário de atualização, histórico, fontes e gateway pela API do Power BI | não | **adotar, 3º**: define a frequência da carga; pede login e permissão |
| Servidor MCP de modelagem da Microsoft | não | opcional: só com `--readonly` e com a aprovação da empresa |
| Tabela única no Fabric | não se aplica | descartar: aqui o destino é a gold em estrela, no Databricks |

**Dois pontos dele que não procedem:** a skill diz que o servidor da Microsoft não tem `--readonly`, e o
[README oficial](https://github.com/microsoft/powerbi-modeling-mcp) traz essa opção; as instruções proíbem tabulação no TMDL, e a
[documentação](https://learn.microsoft.com/en-us/analysis-services/tmdl/tmdl-overview) diz que o padrão é uma tabulação. Por isso o conteúdo não deve ser
copiado sem conferência.

### Mudar o Power BI por código, sem abrir o Power BI

**Situação em 22/12:** as etapas 2 e 3 estão prontas em [mudar.py](../../powerbi_migracao/MUDAR.md), com a aprovação registrada e a volta atrás em
arquivos. Da etapa 1, só o projeto `.pbip`; o link, a esteira e a publicação faltam.

O objetivo do dono tem duas saídas com a mesma leitura: migrar para HTML ou React, que já existe, e **mudar o próprio Power BI por código**, que
falta. Hoje o projeto lê a definição pela API do Fabric e escreve um projeto do zero (`gerar_powerbi.py`), mas não altera um
relatório existente nem publica.

| Etapa | O que faz | Precisa de |
|---|---|---|
| 1. Trazer | guarda o modelo (TMDL) e o relatório (PBIR) em texto, como ponto de partida no Git da empresa | o `.pbip`, ou o link com permissão de escrita no item |
| 2. Mudar | a partir de um pedido em YAML (nome, fórmula, formato, descrição, dono, página), cria a medida e o cartão, sem tocar no resto | nada: roda em arquivos |
| 3. Barrar | confere nome repetido, coluna que não existe, regras de DAX, ficha do KPI, e se só mudou o que foi pedido | nada |
| 4. Aprovar | a diferença em texto vai a um pull request, com a esteira de [devops/azure_devops](../../devops/azure_devops/README.md) como base | Azure DevOps ou GitHub |
| 5. Publicar | cópia de segurança, workspace de teste, valores conferidos, aprovação, produção e volta atrás | permissão de escrita no workspace e aprovação da empresa |

**Aproveitado do copilot-collection:** cópia antes de publicar, teste antes de produção, nada em produção sem um "confirmado" e a revisão de DAX.
**Diferente dele:** ele publica com o Tabular Editor pelo XMLA, que cobre só o modelo e pede Premium ou PPU. A API
`updateDefinition` do Fabric cobre o [modelo](https://learn.microsoft.com/en-us/rest/api/fabric/semanticmodel/items/update-semantic-model-definition) e o
[relatório](https://learn.microsoft.com/en-us/rest/api/fabric/report/items/update-report-definition), e a Microsoft apoia a biblioteca
[fabric-cicd](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-deploy-fabric-cicd) para isso.

**Cuidados:** o `updateDefinition` troca a definição inteira, então o envio precisa levar todas as partes, e o leitor atual guarda só as de texto
que ele usa. A Microsoft avisa que escrever pelo XMLA num modelo feito no Desktop
[impede baixá-lo de novo em `.pbix`](https://learn.microsoft.com/en-us/power-bi/enterprise/service-premium-connect-tools): guarde o original.
**Não verificado:** se o `updateDefinition` pede capacidade no workspace da empresa, e se a mesma restrição do `.pbix` vale para ele.

**Ordem revista:** primeiro as etapas 1 a 3, com um projeto fictício e sem login, já com as regras de DAX; depois a comparação entre
relatórios; por último a publicação, num workspace de teste.

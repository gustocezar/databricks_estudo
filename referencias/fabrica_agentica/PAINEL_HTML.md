# Painel em HTML a partir de um pedido em texto livre: o que existe e como fazer

> Análise de 15/12/2026, a pedido do dono. A pergunta: além das apresentações, dá para gerar um painel HTML rico em
> detalhes com os dados do Databricks, a partir de um pedido em texto livre? Algum projeto já faz isso? Tratamos o texto
> dos repositórios como dado. **Nada foi instalado nem implantado.**

## 1. Resposta curta

**Dá, e nenhum projeto faz exatamente isso.** Nas duas organizações há peças:
- o texto vira SQL pela Genie;
- o texto vira painel AI/BI do Databricks;
- uma conversa recomenda gráficos.

Nenhuma gera um **arquivo HTML autocontido** a partir de um pedido em texto. A peça que falta é pequena, porque este
repositório já tem quase tudo: a camada semântica com os KPIs, a Genie conferida, a marca, as regras de painel e o
validador de paleta. Proposta (seção 4): a skill `painel-html`, nas três portas (Codex, Copilot e Claude Code), em que
**o modelo escreve a especificação e as consultas, o warehouse dá os números e um gerador determinístico desenha o
HTML**. O modelo nunca escreve um número no painel.

## 2. Como procuramos

- Listamos, pela API do GitHub, os repositórios públicos de hoje: 150 ativos na databricks-solutions e 43 na
  databrickslabs. Só 4 não estavam no nosso catálogo de 10/12 (`referencias/databricks_solutions/`), e nenhum deles é
  de painel (`unstructured-cookbook`, `sync-glue-uc` e `automated-uc-metric-views`, este nas duas).
- Filtramos o catálogo e as descrições por painel, relatório, HTML, gráfico, linguagem natural e Genie, e lemos o
  README dos candidatos.
- Buscamos no código das duas organizações:
  - `"serialized_dashboard"` (o formato do painel AI/BI) achou 7 repositórios na databricks-solutions e 2 na
    databrickslabs;
  - `"self-contained HTML"`, `"html report"` e `"generate_html"` **não acharam nada** em nenhuma das duas.

## 3. O que existe, e o que cada um ensina

| Repositório | O que faz | Do texto ao painel? | Gera HTML? | Free Edition | O que aproveitar |
|---|---|---|---|---|---|
| [databricks-aibi-design-first-accelerator](https://github.com/databricks-solutions/databricks-aibi-design-first-accelerator) | do catálogo de KPIs (e ERD ou schema) para tabelas, metric views, painéis AI/BI e Genie, por uma sequência de prompts rodada pela Genie | sim, a partir de um `kpi_spec`, não de uma frase solta | não, gera painel AI/BI | com ressalvas (catálogo `Candidato`) | a ideia de uma **especificação intermediária** versionada e a fonte única `MEASURE()` |
| [databricks-forge](https://github.com/databricks-solutions/databricks-forge) | descobre casos de uso nos metadados e os ativa como Genie, painéis validados, metric views e SQL | em parte (casos sugeridos) | não | com ressalvas | **validar o painel gerado antes de entregar** |
| [genie-visualization-interface](https://github.com/databricks-solutions/genie-visualization-interface) | chat com a Genie (Angular e Node) que pede a um modelo o tipo de gráfico | sim, por pergunta | não, é um app | com ressalvas (ocuparia a última vaga de app) | **o tipo de gráfico decidido pela forma do resultado** |
| [dbx-unifiedchat](https://github.com/databricks-solutions/dbx-unifiedchat) | vários agentes (LangGraph) consultam vários espaços Genie e juntam as respostas | sim, só texto e tabela | não | com ressalvas (app, Lakebase, modelos Claude) | perguntas que cruzam domínios |
| [solution-builder](https://github.com/databricks-solutions/solution-builder) | um agente constrói soluções inteiras a partir de blueprints; gera diagrama e deck | sim, da solução | gera deck, não painel de dados | com ressalvas | **revisar o produto gerado antes de mostrar** |
| [databrickslabs/kasal](https://github.com/databrickslabs/kasal) | desenho visual de fluxos de agentes; pode montar painel AI/BI | por fluxo de agentes | não | com ressalvas (app) | só a ideia |
| [ai-dev-kit](https://github.com/databricks-solutions/ai-dev-kit) | origem das skills Databricks, entre elas a de painel AI/BI | o agente monta o painel AI/BI a partir do pedido | não | sim (`Candidato`) | é o que este projeto já usa para os painéis |

Dos 8 projetos da [análise da fábrica](ANALISE.md), só o **archflow** gera HTML autocontido, mas de arquitetura e não
de dados. Ele também não tem arquivo de licença, então serve só como ideia.

**Duas rotas que o Databricks já oferece, sem projeto:**
- **Painel AI/BI (Lakeview) gerado pelo agente:** é o que fazemos hoje, com `governanca/paineis.py` (`checar`, `api`,
  `conferir`). Fica no workspace, com permissão e credencial embutida (C32). Não é um arquivo para mandar por e-mail.
- **Genie:** a pergunta em texto vira SQL sobre os espaços e as metric views. É a melhor tradutora de texto para
  consulta que temos, e no pos_venda ela já é conferida (N28, selo [Genie conferida]).

## 4. O desenho proposto: skill `painel-html`

```text
pedido em texto livre ("quero ver a carteira em aberto por safra e faixa de atraso, com o que mudou no mês")
   │
   ▼ 1 entender (agente, sem rede)
   │    lê a ontologia e as fichas dos KPIs (governanca/kpis/FICHAS.md); pergunta ao dono só o que muda o resultado
   │    (período, recorte, comparação); o resto ele decide (fronteira de decisão, intentwise)
   ▼ 2 especificar (agente) → specs/paineis/<nome>/painel.yml
   │    páginas, KPIs no topo, gráficos, filtros; cada widget aponta para um dataset com SQL sobre as metric views
   │    (MEASURE) ou sobre a gold; cada KPI cita a ficha (P52)
   ▼ 3 checar a especificação (script, sem rede)
   │    as regras do governanca/paineis.py (C01 a C08) valendo para o HTML; KPI sem ficha; saldo somado entre dias
   │    (semiaditivo); coluna com dado pessoal ou cliente_id (só agregados, R11); mais de 8 categorias
   ▼ 4 consultar (warehouse, com o sim do dono para a cota) → dados.json
   │    roda cada dataset pelo governanca/sql_util.py; grava só agregados, com a consulta, a hora e o hash
   ▼ 5 desenhar (gerador determinístico, sem modelo) → painel.html autocontido
   │    cores do docs/marca/marca.json, regras da skill dataviz (validador de paleta), dica ao passar o mouse,
   │    tabela por trás de cada gráfico, modo escuro, notas de rodapé com a fonte de cada número
   ▼ 6 conferir (script) → todo número do HTML existe no dados.json; KPI igual ao da v_kpi_paridade
   ▼ 7 fechar (skill fechar-entrega) → Outcome Brief: o que foi provado (consultas, conferência) e o que não foi
```

**Por que o modelo não desenha o HTML direto:** um modelo que escreve HTML com números inventa números e muda o
layout a cada pedido. Aqui ele faz o que faz bem: entender o pedido, escolher KPIs e gráficos e escrever SQL. O que
precisa ser exato fica com o código: os números vêm do warehouse e o desenho vem de um gerador com testes. É a mesma
separação da fábrica: o agente propõe, o motor prova.

**Bônus da especificação intermediária:** o mesmo `painel.yml` pode gerar também um painel AI/BI (`.lvdash.json`) para
o workspace. Assim o dono escolhe a saída sem refazer o pedido: o HTML para mandar a quem não tem acesso ao Databricks,
e o AI/BI para quem tem.

**Onde a Genie entra:** como tradutora opcional no passo 2. O agente pergunta à Genie e usa o SQL dela só quando o
resultado bate com o agregado de referência, como no selo [Genie conferida] (N28). Sem a Genie, o agente escreve o
SQL sobre as metric views.

**Riscos e cuidados:**
- **Cota:** cada painel roda consultas no warehouse. Os dados ficam em `dados.json`, então redesenhar o painel não gasta
  cota de novo.
- **Dado pessoal:** só agregados saem do Databricks (R11). A checagem do passo 3 barra `cliente_id`, CPF e as colunas
  com a tag `dado_pessoal`.
- **Repositório público:** o HTML tem números de negócio. Mesmo com dados sintéticos, a pasta de saída dos painéis
  reais fica fora do Git (como `specs/.local/`), e só os exemplos vão para o repositório.
- **Painel bonito e errado:** a conferência do passo 6 é o portão, e não o olho.

## 5. Proposta de fases

| Fase | Entrega | Prova de saída | Workspace |
|---|---|---|---|
| H1 (feita em 15/12) | formato do `painel.yml`, o checador (passo 3) e o gerador HTML (passo 5) com dados de exemplo | `painel_html.py testar` sem rede; um HTML de exemplo aberto no navegador e conferido na tela | não |
| H2 (feita em 15/12) | a skill `painel-html` nas três portas, os passos 1, 2, 4, 6 e 7 | um pedido real no pos_venda vira um HTML com a conferência dos números OK | sim, só leitura, com o seu sim |
| H3 | saída também em AI/BI a partir do mesmo `painel.yml` | `paineis.py checar` passa no `.lvdash.json` gerado | só se publicar |
| H4 | Genie como tradutora opcional | pergunta conferida contra o agregado de referência | sim, com o seu sim |

## 6. Decisões do dono

1. **Saída principal:** HTML autocontido (recomendado, pelo pedido) ou painel AI/BI no workspace.
2. **Quem usa:** só o time, pelo agente (skill), ou pessoas de negócio sozinhas (exigiria um app e a última vaga, e
   um modelo no Model Serving; o Free Edition não tem Claude).
3. **Onde ficam os painéis gerados:** decidido em 15/12: fora do Git, em `specs/.local/paineis/`; só o exemplo fictício fica no repositório.

## 7. Não verificado

- O código dos candidatos além do README e da busca no código (a busca indexa só o ramo principal).
- Se a Genie do Free Edition entrega o SQL de cada resposta pela API sem custo extra relevante de cota.
- A H1 está feita (15/12): [`paineis_html/`](../../paineis_html/README.md), com o exemplo fictício conferido na tela.
  A H2 também (15/12): skill `/painel-html`, `consultar` só de leitura e um pedido real em
  `specs/.local/paineis/carteira_diretoria/` (fora do Git), conferido. A skill ainda não foi rodada no Copilot nem no
  Codex, e o painel só foi aberto no Chrome.

# pos_venda · estudo de Databricks

Domínio **pós-venda de seguro de vida** (parcelas pendentes de pagamento) construído de ponta a ponta no **Databricks
Free Edition**: dados sintéticos, medalhão, carga diária com histórico, qualidade (pipeline + DQX Studio), governança no
Unity Catalog, ontologia com metric views, Genie para o financeiro, painéis AI/BI, painéis a partir de um pedido em texto
livre, uma opção Power BI para comparação e a migração de um relatório do Power BI para AI/BI, React ou HTML.

Os dados de clientes são **sintéticos**, gerados com o [dbldatagen](https://github.com/databrickslabs/dbldatagen)
(semente fixa em `01_gerar_one_table.py`).

## Fluxograma do projeto

O caminho do dado, da origem até quem usa, e o que confere cada trecho. As caixas laranja barram ou avisam; as azuis são
o que as pessoas abrem.

```mermaid
flowchart TD
    O["Dados sintéticos<br/>one-table, 500 mil linhas"]

    subgraph carga ["Carga diária · 05:00"]
        direction TB
        PR{{"Portão: 36 cenários<br/>de regra de negócio<br/>se um falha, nada roda"}}
        B["Bronze<br/>eventos como chegaram"]
        BA{{"Barreira de qualidade"}}
        QT["Quarentena<br/>a linha com erro e o motivo"]
        SI["Silver<br/>histórico e estado atual"]
        GO["Gold · modelo estrela<br/>saldo do dia, baixas, movimentos<br/>e mês fechado"]
        PR -- "passou" --> B --> BA
        BA -- "erro" --> QT
        BA -- "certo ou com aviso" --> SI --> GO
    end

    O --> PR

    subgraph significado ["Significado único"]
        CT["Contrato da gold<br/>colunas, chaves, dono e prazo"]
        MV["Ontologia e metric views<br/>cada métrica definida uma vez"]
        CT ~~~ MV
    end

    GO --> MV
    CT -. "diz o que a gold promete" .-> GO

    subgraph uso ["Quem usa"]
        GE["Genie<br/>pergunta em português"]
        AB["Painéis AI/BI"]
        PB["Power BI<br/>em avaliação"]
        MI["Migração do Power BI<br/>link, arquivo ou pasta, em teste"]
        HO{{"Assessment e homologação<br/>baseline, valores, tempo"}}
        ES["Estúdio de painéis<br/>pedido em texto, tabela ou CSV"]
        TE["Bot do Teams<br/>em simulação"]
        EN["HTML ou app React"]
    end

    MV --> GE
    MV --> AB
    MV --> PB
    PB --> MI
    MI -- "refaz" --> EN
    MI -- "refaz" --> AB
    MI --> HO
    HO -. "não bate: causa e refazer" .-> MI
    FI["Dados fictícios<br/>quando falta a origem"] -. "só para ver, nunca homologa" .-> MI
    GE -- "escreve a consulta" --> ES
    ES --> EN
    ES --> TE

    subgraph vigia ["Conferência de todo dia"]
        direction LR
        V1{{"06:20 · alerta<br/>atraso e falha"}}
        V2{{"06:30 · DQX Studio<br/>regras de qualidade"}}
        V3{{"06:45 · sonda<br/>contrato, chaves e KPIs"}}
        V1 ~~~ V2 ~~~ V3
    end

    GO -.-> vigia

    classDef trava fill:#FBE6DA,stroke:#A94A14,color:#14213D
    classDef pessoa fill:#DCE8F1,stroke:#2F6690,color:#14213D
    class PR,BA,V1,V2,V3 trava
    class GE,AB,PB,MI,ES,TE,EN pessoa
```

| Trecho | Onde está no repositório |
|---|---|
| Origem e carga | `01_gerar_one_table.py`, [`carga_diaria/`](carga_diaria/README.md), [`regras/`](regras/README.md) |
| Significado único | [`contratos/`](contratos/README.md), [`governanca/`](governanca/README.md) |
| Quem usa | `governanca/genie.py`, [`paineis_financeiros/`](paineis_financeiros/README.md), [`paineis_html/`](paineis_html/README.md), [`powerbi_migracao/`](powerbi_migracao/README.md) |
| Conferência de todo dia | [`sustentacao/`](sustentacao/README.md), [`dqx_studio/`](dqx_studio/README.md), [`conformidade/`](conformidade/README.md) |

Tudo isso é código: um script gera cada peça, o dono aprova o deploy e o CI testa em todo push. O custo de cada parte está
em [`finops/`](finops/README.md).

## Fluxo do framework

Os 7 passos para levar o framework a uma base nova, com o ciclo que vale em toda mudança. O detalhe de cada passo
está em [Como usar num case parecido](docs/04_FRAMEWORK.md#como-usar-num-case-parecido). Os passos com **G#** param e
pedem o sim do dono antes de seguir.

```mermaid
flowchart TD
    P1["1 · Perfil da base<br/>Passo 0 do playbook: como chega, o que muda,<br/>medidas, dado pessoal, quem consome"]
    P2["2 · Acesso e o que já existe<br/>cenário só código, plataforma ou apps (P43)<br/>linhagem da base (P45)"]
    Q{"Já existe modelo<br/>a partir da base?"}
    P3["3 · Módulos e práticas<br/>assessment e plano por módulos (P50)<br/>mapa de gatilhos · G11"]
    P4["4 · Construir por camadas<br/>módulos M1 a M13 do playbook<br/>critério de saída em cada um"]
    P5["5 · Réguas de fora<br/>avaliação independente (P24 a P26)<br/>triagem achado por achado"]
    P6["6 · Fechar com números gravados<br/>antes × depois (P49) · maturidade (P53)<br/>versão com critérios de aceite"]
    P7["7 · Registrar<br/>CHANGELOG · trilha · lições · situação"]

    P1 --> P2 --> Q
    Q -- "sim: avaliar ou comparar (G0)" --> P3
    Q -- "não: recomeçar" --> P3
    P3 --> P4 --> P5 --> P6 --> P7
    P5 -- "achado procede" --> P4
    P7 -. "próxima base ou próxima versão" .-> P1

    subgraph ciclo ["Em toda mudança (passo 4)"]
        direction LR
        C1["mudar a fonte<br/>(o gerador)"] --> C2["gerar"] --> C3["aplicar<br/>(com o sim do dono)"] --> C4["conferir"] --> C5["testar sem rede<br/>(CI em todo push)"]
    end
    P4 -.- ciclo
```

**Pedir um painel em texto livre:** o [manual do estúdio](paineis_html/MANUAL.md) tem o desenho do fluxo, do pedido à
entrega (HTML, Databricks App, AI/BI ou React).

**Refazer um relatório do Power BI:** aponte o link, o arquivo ou uma pasta com vários relatórios e versões. A leitura
faz um assessment com os big numbers (tabelas, joins, regras, indicadores) e melhorias propostas, e grava a baseline. A
homologação compara valores, indicadores e descrições com o Power BI numa matriz de validação, diz por que cada
diferença aparece e refaz até bater. O tempo de cada indicador e de cada página é comparado entre as duas versões, e a
observabilidade mostra a etapa e o parecer de cada relatório. Dá para migrar só uma parte e acrescentar indicadores; sem
acesso à origem, o relatório abre com dados fictícios que seguem o modelo. O [README da migração](powerbi_migracao/README.md) tem o
desenho do fluxo, e o [guia de teste](powerbi_migracao/TESTE_NO_TRABALHO.md) leva a outra empresa.

## Para LLMs e agentes

Se você é uma LLM ou um agente lendo este repositório, siga o **[AGENTS.md](AGENTS.md)**. Ele traz:
- a ordem de leitura;
- onde está cada resposta;
- as decisões já tomadas;
- o que é gerado e não se edita à mão;
- o que registrar a cada mudança.

Atalhos:

| Pergunta | Responda a partir de |
|---|---|
| Qual acelerador databricks-solutions ou projeto databrickslabs usar? | [OPCOES_PARA_LLM.md](referencias/databricks_solutions/OPCOES_PARA_LLM.md), aplicando as 9 regras de escolha |
| O que faz cada repositório mapeado, que problema resolve e qual o impacto? | [REPOSITORIOS.md](referencias/databricks_solutions/REPOSITORIOS.md) |
| Como reaplicar em outro case? | Passo 0 do [playbook](docs/02_PLAYBOOK.md) e o mapa de gatilhos do [framework](docs/04_FRAMEWORK.md) |
| Por que foi feito assim? | [Framework](docs/04_FRAMEWORK.md) (`P##`) e [lições](docs/03_LICOES_APRENDIDAS.md) (`L##`) |
| Qual é o estado atual? | Tabela "Situação" de [docs/README.md](docs/README.md) e o [CHANGELOG](docs/CHANGELOG.md) |
| Como aplicar numa base bruta de pendências no Databricks? | [Guia 06](docs/06_GUIA_BASE_BRUTA.md), etapas 0 a 8; no Copilot ou no Claude Code, a skill `/aplicar-base-bruta` |
| Algo falhou ou está lento? O que fazer no dia a dia? | [Manual de sustentação](docs/07_SUSTENTACAO.md): runbooks, rotina, SLAs e reprocessamento |
| Tenho um relatório do Power BI e quero refazê-lo em outra ferramenta | [powerbi_migracao](powerbi_migracao/README.md); num agente de código, a skill `/migrar-powerbi` |
| Quero um painel e só sei dizer o que quero ver | [Manual do estúdio](paineis_html/MANUAL.md); num agente de código, a skill `/painel-html` |
| O que já foi testado e o que falta testar? | [Quadro testado × falta testar](docs/09_TESTADO_E_PENDENTE.md): por bloco, por etapa do spec e por prática, com o motivo de cada pendência (cota, sim do dono, negócio, segredos do CI, Windows, base real) |

## Aplicar numa base sua (com o Copilot)

O [guia 06](docs/06_GUIA_BASE_BRUTA.md) leva tudo o que foi feito aqui para uma base bruta de pendências de pagamento
que já está no Databricks.

1. Abra o repositório no VS Code com o GitHub Copilot Chat em modo agente. Ele lê sozinho as
   [instruções](.github/copilot-instructions.md).
2. No chat, rode `/aplicar-base-bruta` e informe a tabela, o perfil do CLI e o nome da base. O agente segue o
   [spec](specs/aplicar-base-bruta/SPEC.md) e registra a ficha, o mapeamento, as decisões e o progresso em
   `specs/<nome-da-base>/`.
3. O agente começa pelas permissões e escolhe a trilha da qualidade:
   - **A · DQX como código** ([`dqx_codigo/`](dqx_codigo/README.md)): biblioteca num job, sem app e sem conceder
     privilégio no catálogo;
   - **B · DQX Studio como app** ([`dqx_studio/`](dqx_studio/README.md)): precisa conceder `USE CATALOG` e
     `CREATE SCHEMA` ao service principal do app.
4. Em cada etapa, ele para no critério de saída e pede aprovação antes de criar objeto, rodar job ou fazer deploy.

## Preparar a máquina

```bash
python3 bootstrap.py
```

Mostra o que falta e não muda nada. Com `instalar`, cria o `.venv` com as bibliotecas e pergunta antes de cada ferramenta; com `conferir`, diz se
está tudo pronto. No Windows, use `py` no lugar de `python3`. Os logins são seus, e o comando de cada um aparece no fim.

## Por onde começar

| Documento | Responde |
|---|---|
| [docs/README.md](docs/README.md) | mapa da documentação e situação de cada bloco |
| [Trilha de aprendizagem](docs/01_TRILHA_DE_APRENDIZAGEM.md) | o que foi feito, em que ordem e por quê (fases 0 a 37) |
| [Playbook](docs/02_PLAYBOOK.md) | como recriar a estrutura ou aplicá-la a outra base |
| [Lições aprendidas](docs/03_LICOES_APRENDIDAS.md) | armadilhas reais e a regra que ficou (`L##`) |
| [Framework](docs/04_FRAMEWORK.md) | as 55 práticas aplicadas: de onde vieram, como aplicamos, por quê e quando reaplicar |
| [Skills e ganhos](docs/05_SKILLS_E_GANHOS.md) | as skills consultadas, onde entraram, o ganho de cada uma e o plano de ação para os dados ruins |
| [Guia para outra base](docs/06_GUIA_BASE_BRUTA.md) | como aplicar tudo numa base bruta de pendências no Databricks, com o Copilot, e as duas trilhas do DQX (código ou app) |
| [Manual de sustentação](docs/07_SUSTENTACAO.md) | o que roda, metas, onde olhar, rotina, runbooks, reprocessamento, deploy, RACI e indicadores |
| [Governança e consumo](docs/10_GOVERNANCA_E_CONSUMO.md) | o módulo de governança, completude, métricas, ontologia, painéis e apps em 8 pilares, com a maturidade de cada um medida pelas evidências gravadas |
| [Funcionalidades](docs/11_FUNCIONALIDADES.md) | as 10 funcionalidades do projeto: o que cada uma faz, onde ver, o nível no quadro de maturidade, a demonstração sem cota e as lacunas em ordem de impacto; com o [mapa visual](docs/funcionalidades/mapa.html) |
| [Testado × falta testar](docs/09_TESTADO_E_PENDENTE.md) | o que já foi provado, com a data e o número, e o que ainda não rodou de verdade, com o motivo |
| [Manual e playbook do cliente](docs/08_MANUAL_DO_CLIENTE.md) | para a área dona do dado: os produtos, como ler os números, até onde confiar, os ritos com o time de dados e as apresentações por público (P48) |
| [CHANGELOG](docs/CHANGELOG.md) | o que mudou, quando e como foi conferido |
| [Versões](docs/VERSOES.md) | o que cada versão promete, o que estava implantado e o que ficou sem verificar (da v1.0.0, de 04/12, à v1.12.0, de 19/12) |
| [Inventário](docs/INVENTARIO.md) | retrato atual de scripts, bundles, objetos, painéis e jobs (gerado) |

## Pastas

| Pasta | Conteúdo |
|---|---|
| `01_gerar_one_table.py` | gerador dos dados sintéticos (one-table) |
| [`medalhao/`](medalhao/README.md) | bronze, silver e gold (star schema) |
| [`carga_diaria/`](carga_diaria/README.md) | job diário com histórico e portão de regras |
| [`dqx_studio/`](dqx_studio/README.md) | regras de qualidade, DQX Studio e painel de qualidade (trilha B: DQX como app) |
| [`dqx_codigo/`](dqx_codigo/README.md) | DQX como código, sem app: checagens em YAML, notebook e bundle (trilha A, modelo) |
| [`specs/`](specs/aplicar-base-bruta/SPEC.md) | o spec para aplicar o framework a outra base e o progresso de cada base, só com apelidos |
| `dominios/` | os pilotos: crédito (do medalhão aos painéis) e sinistros (só regras e qualidade) |
| [`contratos/`](contratos/README.md) | o contrato de dados da gold (ODCS) e a conferência diária |
| `.agents/skills/` | as skills, fonte única para o Codex; `.github/skills/` e `.claude/skills/` são cópias geradas para o Copilot e o Claude Code |
| [`devops/azure_devops/`](devops/azure_devops/README.md) | modelo de esteira para o Azure DevOps da empresa: dev, homologação e produção com aprovação |
| [`governanca/`](governanca/README.md) | descrições, tags, ontologia, metric views e espaços Genie |
| [`regras/`](regras/README.md) | regras de negócio como funções do Unity Catalog testadas por cenários (BDD) |
| [`paineis_financeiros/`](paineis_financeiros/README.md) | painéis AI/BI e projeto Power BI (PBIP) |
| [`paineis_html/`](paineis_html/README.md) | painéis a partir de um pedido em texto livre: estúdio local, app React e bot do Teams em simulação ([manual](paineis_html/MANUAL.md)) |
| [`powerbi_migracao/`](powerbi_migracao/README.md) | um relatório do Power BI, pelo link, arquivo ou pasta, refeito em AI/BI, React e HTML, com assessment e baseline, linhagem, matriz de prós e contras, homologação, tempo e observabilidade e [guia de teste](powerbi_migracao/TESTE_NO_TRABALHO.md) |
| [`finops/`](finops/README.md) | custo e uso do workspace no padrão FOCUS: por funcionalidade, projeto, time de plataforma e squad, com boas práticas |
| [`conformidade/`](conformidade/README.md) | conformidade dos dados e do workspace (descrições, tags governadas, LGPD, estrutura, uso, jobs e alertas) e a avaliação da observabilidade existente |
| [`tuning/`](tuning/README.md) | tuning e performance das tabelas largas: colunas fora da janela de estatística do Delta, uso medido nas consultas e recomendação para o dono (P47) |
| [`sustentacao/`](sustentacao/README.md) | sustentação em produção: tempo de execução dos jobs e do pipeline diários, linha de base, desvios, SLA, volume, matriz por tarefa, painel e alerta |
| [`noturno/`](noturno/README.md) | o loop noturno: plano, limites, backlog e o relatório de cada noite |
| [`docs/`](docs/README.md) | a documentação, as versões, a marca e o inventário |
| [`referencias/`](referencias/databricks_solutions/OPCOES_PARA_LLM.md) | catálogo dos 152 repositórios databricks-solutions e dos 43 ativos da databrickslabs, o [mapa do que cada um resolve](referencias/databricks_solutions/REPOSITORIOS.md) e o guia de opções para LLM (qual usar a seguir) |

## Para rodar no seu workspace

O workspace vem do perfil do Databricks CLI. O warehouse e os parâmetros `Host` e `HttpPath` do Power BI apontam para os do
autor. Troque pelos seus e siga o [roteiro de reconstrução](docs/02_PLAYBOOK.md#roteiro-de-reconstrução-do-pos_venda).
Nenhum token ou senha fica no repositório: a autenticação é a do Databricks CLI (`~/.databrickscfg`).

# pos_venda · do dado bruto ao painel conferido, com governança por código

Um framework para Databricks e Power BI: lê uma base ou um relatório, mostra o que melhorar, constrói o que você aprovar e prova que os números batem.

![Fluxo animado do projeto: uma base, um relatório do Power BI ou um pedido entra; o código entende; você decide; o código constrói, migra ou cria; confere com a origem; você aprova; as pessoas usam; e o projeto vigia todo dia](docs/fluxo_macro.svg)

## Resumo

- **O problema:** relatório e base crescem sem dono, sem regra escrita e sem prova de que o número está certo.
- **O que o projeto faz:** entende o que existe, organiza o dado, refaz ou muda o relatório, e confere cada número com a origem.
- **Quem decide:** você. Nada é publicado, rodado ou alterado sem o seu sim.
- **O que ele entrega:** modelo de dados, regras de qualidade, painéis em HTML, React, AI/BI ou Power BI, Genie, apresentações e vigilância diária.
- **O caso de referência:** o **pós-venda de seguro de vida** (parcelas pendentes de pagamento), de ponta a ponta no **Databricks Free Edition**, com dados
  **sintéticos** gerados com o [dbldatagen](https://github.com/databrickslabs/dbldatagen).

**Situação em 01/01/2027:** última versão publicada, a [v1.20.0](docs/VERSOES.md), com a galeria de modelos animados e, no relatório migrado, filtros, subtotais,
dicas e cliques entre os gráficos. Falta o teste com um relatório real em outro ambiente; a v2.0.0 sai depois dele. O que está provado e o que
falta está no [quadro testado × falta testar](docs/09_TESTADO_E_PENDENTE.md).

## Índice

| Nesta página | Documentos principais | Apresentações e exemplos |
|---|---|---|
| [Como funciona](#como-funciona) | [Mapa da documentação](docs/README.md) | **[O projeto inteiro](https://claude.ai/artifact/R2vf3ZYk2raNnK5qFwesaF)**, com índice central ([cópia](docs/apresentacoes/projeto_inteiro/)) |
| [Como os agentes trabalham](#como-os-agentes-trabalham) | [Etapas e portões](docs/12_FLUXOS.md#as-etapas-e-os-portões) | [Fluxo agêntico, nos slides](https://claude.ai/artifact/R2vf3ZYk2raNnK5qFwesaF#slide-7) |
| [O que você quer fazer?](#o-que-você-quer-fazer) | [Onde está cada resposta](docs/ONDE_ESTA.md) | [Do dado bruto à decisão](https://claude.ai/artifact/42ETRwthehBBTmNjmju1X1), sem código ([cópia](docs/apresentacoes/do_dado_bruto_a_decisao/)) |
| [Comece em 3 passos](#comece-em-3-passos) | [Playbook](docs/02_PLAYBOOK.md) | [Módulos, conexões e comandos](https://claude.ai/artifact/YbMS6bAyi4kxh2DJzjhGgo) ([cópia](docs/apresentacoes/modulos_conexoes_e_comandos/)) |
| [Formas de instalar](#formas-de-instalar) | [Preparar a máquina](bootstrap.py) | [Instalação, nos slides](https://claude.ai/artifact/R2vf3ZYk2raNnK5qFwesaF#slide-45) |
| [O que protege você](#o-que-protege-você) | [Manual do cliente](docs/08_MANUAL_DO_CLIENTE.md) | [Apresentações por público](docs/08_MANUAL_DO_CLIENTE.md) |
| [Limites conhecidos](#limites-conhecidos) | [Migrar um Power BI](powerbi_migracao/README.md) | [Relatório refeito em HTML](powerbi_migracao/exemplo/html/relatorio.html) |
| [Documentação](#documentação) | [Sustentação](docs/07_SUSTENTACAO.md) | [Galeria de modelos](paineis_html/README.md) |
| [Rodar no seu workspace](#rodar-no-seu-workspace) | [Testado × falta testar](docs/09_TESTADO_E_PENDENTE.md) | [Mapa das funcionalidades](docs/funcionalidades/mapa.html) |
| [Para LLMs e agentes](#para-llms-e-agentes) | [CHANGELOG](docs/CHANGELOG.md) | [Antes × depois do piloto](specs/piloto_credito/ANTES_DEPOIS.md) |

Os links das apresentações no Claude são privados: só abrem para quem o dono liberou. A cópia dos slides está no repositório. Arquivo `.html` precisa ser baixado para abrir no navegador.

## Como funciona

No desenho do alto, **nas caixas laranja quem decide é você;** nas azuis, o código trabalha. Quando a conferência não bate, a etapa anterior é refeita.

<details>
<summary><b>O mesmo fluxo, parado e com mais detalhe</b></summary>

```mermaid
flowchart TD
    E1(["Base no Databricks"]) --> A
    E2(["Relatório do Power BI"]) --> A
    E3(["Pedido em texto"]) --> A

    A["<b>1 · Entender</b><br/>assessment, linhagem<br/>e o que já existe"]
    A --> D1{{"<b>2 · Você decide</b><br/>o que continua, o que sai<br/>e o que melhora"}}

    D1 --> C1["<b>3 · Modelo de dados</b><br/>carga, qualidade, gold"]
    D1 --> C2["<b>3 · Migrar</b><br/>HTML, React, AI/BI"]
    D1 --> C3["<b>3 · Mudar o Power BI</b><br/>por código"]
    D1 --> C4["<b>3 · Criar painel</b><br/>e apresentação"]
    O[("<b>Ontologia</b><br/>indicador oficial,<br/>dono e versão")]

    C1 --> F
    C2 --> F
    C2 -. "vira apresentação" .-> C4
    C3 --> F
    C4 --> F
    O -.-> C4
    O -.-> F

    F["<b>4 · Conferir</b><br/>números, regras<br/>e o que mais mudou;<br/>não bateu, refaz"]
    F --> D2{{"<b>5 · Você aprova</b><br/>com nome, data<br/>e volta atrás"}}
    D2 --> P(["<b>6 · Usar</b><br/>painéis, Power BI,<br/>Genie e apps"])
    P --> V["<b>7 · Vigiar todo dia</b><br/>atraso, qualidade<br/>e indicadores"]

    classDef voce fill:#A94A14,stroke:#A94A14,color:#FBFAF7
    classDef codigo fill:#2F6690,stroke:#2F6690,color:#FBFAF7
    classDef ponta fill:#ECE7DD,stroke:#9AA3AE,color:#14213D
    classDef base fill:#14213D,stroke:#F2A477,color:#FBFAF7
    class D1,D2 voce
    class A,C1,C2,C3,C4,F,V codigo
    class E1,E2,E3,P ponta
    class O base
```

</details>

A ontologia já serve os painéis, a Genie e a conferência diária. Ao mudar o Power BI, indicador novo sem ficha pede justificativa. Na migração, por enquanto, ela só avisa
quando já existe um indicador de mesmo nome. O caminho do dado e os 7 passos para uma base nova têm desenho próprio em [Fluxos](docs/12_FLUXOS.md).

## Como os agentes trabalham

![Fluxo agêntico animado: você pede; a skill dá o passo a passo; o agente lê qual é o próximo passo, executa uma tarefa de um módulo e roda a prova; se falhou, corrige; no portão, você decide; com o sim, segue até a entrega](docs/fluxo_agentico.svg)

O agente não escolhe o que fazer nem declara que deu certo: ele lê **um só próximo passo**, e um comando diz se passou. No **portão**, só você responde.

| Skill | O que faz | Melhor momento | O que esperar | Para passar adiante |
|---|---|---|---|---|
| `/aplicar-base-bruta` | organiza uma base, do diagnóstico à operação | a base não tem modelo, regra ou dono | diagnóstico, camadas, regras e painéis, com provas | responder ao [portão da vez](docs/12_FLUXOS.md#as-etapas-e-os-portões), de G0 a G11 |
| `/migrar-powerbi` | refaz o relatório em HTML, React ou AI/BI | o relatório vai sair do Power BI, ou você quer comparar | relatório refeito, origem do dado e pendências | parecer `HOMOLOGADO` e o seu sim para publicar |
| `/mudar-powerbi` | cria, altera ou renomeia um indicador por código | o relatório continua no Power BI | proposta, o que mais mudou e volta atrás | regressão não reprovada e o seu sim para aplicar |
| `/painel-html` | cria painel e apresentação a partir de um pedido | o indicador existe e falta a tela | painel com números conferidos | o sim para consultar e a conferência sem erro |
| `/fechar-entrega` | registra, testa e resume | no fim de toda mudança | histórico, testes e resumo com provas | testes passando e o seu sim para enviar |

**Onde cada pessoa entra** (divisão sugerida; quem decide em cada portão é sempre o dono da base):

| Perfil | Começa por | O que ganha | Portões em que ajuda |
|---|---|---|---|
| Engenharia de dados | `/aplicar-base-bruta` | carga, barreira e manual prontos para adaptar | G1, G2, G5, G6, G8, G9, G10 |
| Análise de dados | `/painel-html` e `/mudar-powerbi` | indicador com uma conta só e painel conferido | G3 e G4 |
| Engenharia de IA | Genie, ontologia e as skills | respostas medidas com gabarito e agentes com trava | G7 |
| FDE, o engenheiro que implanta junto do cliente | diagnóstico, e depois a skill do caso | roteiro repetível e o ganho medido | G0 e G11 |

## O que você quer fazer?

As skills rodam no Copilot, no Codex e no Claude Code. Os comandos fazem o mesmo, sem agente.

| Quero… | Skill | Comando ou guia |
|---|---|---|
| começar por uma tela que explica cada passo | — | `python3 paineis_html/estudio.py servir` · [manual](paineis_html/MANUAL.md) |
| levar o framework a uma base minha | `/aplicar-base-bruta` | [guia](docs/06_GUIA_BASE_BRUTA.md) |
| refazer um relatório do Power BI em HTML, React ou AI/BI | `/migrar-powerbi` | `migrar.py tudo <link ou arquivo> --nome <apelido>` · [guia](powerbi_migracao/README.md) |
| escolher as melhorias do relatório e acompanhar cada uma | `/migrar-powerbi` | `migrar.py melhorias <apelido>` · [guia](powerbi_migracao/README.md#melhorias-aprovadas-da-proposta-à-prova) |
| criar, mudar ou renomear um indicador e continuar no Power BI | `/mudar-powerbi` | `mudar.py propor <projeto .pbip> <pedido.yml> --nome <nome>` · [guia](powerbi_migracao/MUDAR.md) |
| transformar um `.pbix` ou `.pbit` em projeto que se muda por código | `/mudar-powerbi` | `converter.py <arquivo>` · [guia](powerbi_migracao/MUDAR.md#do-pbix-ou-pbit-ao-projeto) |
| saber o que mais mudou nos números | `/mudar-powerbi` | `mudar.py regressao <nome>` · [guia](powerbi_migracao/MUDAR.md#regressão-o-que-mais-mudou) |
| criar um painel dizendo o que quero ver | `/painel-html` | `python3 paineis_html/estudio.py servir` · [manual](paineis_html/MANUAL.md) |
| montar uma apresentação com os números do painel | `/painel-html` | `apresentacao.py sugerir <pasta>`; de um relatório migrado, antes `migrar.py apresentar <apelido>` · [guia](paineis_html/README.md) |
| levar à esteira do Azure DevOps | — | [modelo](devops/azure_devops/README.md) |
| resolver uma falha ou lentidão | — | [manual de sustentação](docs/07_SUSTENTACAO.md) |

`migrar.py`, `mudar.py` e `converter.py` ficam em `powerbi_migracao/`; `apresentacao.py`, em `paineis_html/`.

## Comece em 3 passos

1. **Prepare a máquina.** O comando mostra o que falta e não muda nada. Com `instalar`, cria o `.venv` e pergunta antes de cada ferramenta. No Windows, use `py` no lugar de `python3`.

   ```bash
   python3 bootstrap.py
   ```

2. **Veja um exemplo pronto, sem Databricks:** o [relatório do Power BI refeito em HTML](powerbi_migracao/exemplo/html/relatorio.html), com dados fictícios. Baixe e abra no navegador.
3. **Use o seu.** Abra a pasta no VS Code, no Codex ou no Claude Code e chame a skill da tabela acima. O teste em outro ambiente tem [roteiro próprio](specs/harness/ROTEIRO_TRABALHO.md).

## Formas de instalar

São duas escolhas separadas: como preparar a máquina e quanto usar no Databricks.

**Na máquina** (Windows, macOS ou Linux). No Windows, use `py` no lugar de `python3`.

| Modo | Comando | Quando usar |
|---|---|---|
| Só olhar | `python3 bootstrap.py` | ver o que falta, sem mudar nada |
| **Completo** | `python3 bootstrap.py instalar` | você pode instalar programas; ele pergunta antes de cada um. No Linux, as ferramentas ficam por sua conta |
| Só bibliotecas | `python3 bootstrap.py instalar --bibliotecas` | a instalação de programas é bloqueada |

Git e Databricks CLI são necessários. VS Code, Copilot CLI, GitHub CLI e Node são opcionais. No fim, `python3 bootstrap.py conferir` diz se está pronto.

**No Databricks**, conforme o seu acesso. Dá para começar no N0 e subir depois, sem refazer.

| Nível | O que usa | O que precisa |
|---|---|---|
| **N0 · só código** | notebooks, jobs, SQL e painéis | ler a base e ter um schema seu |
| **N1 · plataforma** | mais tabelas de sistema, tags e conta de serviço | acesso a esses recursos |
| **N2 · apps** | mais aplicativos e o banco Lakebase | vaga de app e poder dar permissões no catálogo |

`python3 governanca/cenario.py detectar` descobre o nível só com leitura, mas consulta o warehouse. Você também não precisa de tudo: os
[módulos](specs/aplicar-base-bruta/modulos.yml) são escolhidos depois do diagnóstico da base. Para migrar um relatório do Power BI, não é preciso instalar nada no Databricks.

## O que protege você

- **Nada muda sem o seu sim:** deploy, job, publicação e alteração de relatório param e perguntam.
- **O que não foi conferido nunca aparece como aprovado.** Visual que não deu para calcular é listado, com o motivo.
- **Toda mudança deixa rastro:** quem aprovou, o que mudou, a conferência e como desfazer.
- **Dado pessoal e nome real de base não vão para o Git.** O CI barra. A autenticação é a do Databricks CLI: nenhum token ou senha fica aqui.
- **O CI testa em todo push,** e retira cada trava de propósito para provar que um teste percebe.

## Limites conhecidos

- No Windows, os testes passam numa máquina do GitHub, só com dado fictício. O Power BI Desktop, outra máquina e um relatório real, com a
  homologação completa, ainda não foram provados.
- Mudar o Power BI por código não cria página, tabela, coluna nem relação, e não publica.
- A regressão usa dado fictício: mostra até onde a mudança chega, não se o valor está certo.

## Documentação

| Documento | Responde |
|---|---|
| [docs/README.md](docs/README.md) | mapa da documentação e situação de cada bloco |
| [Fluxos](docs/12_FLUXOS.md) | os desenhos: o caminho do dado, da origem a quem usa, e os 7 passos para uma base nova |
| [Trilha de aprendizagem](docs/01_TRILHA_DE_APRENDIZAGEM.md) | o que foi feito, em que ordem e por quê (fases 0 a 40) |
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
| [Apresentações](docs/apresentacoes/README.md) | para explicar o projeto: uma que reúne tudo, com índice central, e as duas que a formam, a animada e sem código, para quem decide, e a dos módulos, comandos e resultado esperado |
| [CHANGELOG](docs/CHANGELOG.md) | o que mudou, quando e como foi conferido |
| [Versões](docs/VERSOES.md) | o que cada versão promete, o que estava implantado e o que ficou sem verificar (da v1.0.0, de 04/12, à v1.20.0, de 01/01/2027) |
| [Inventário](docs/INVENTARIO.md) | retrato atual de scripts, bundles, objetos, painéis e jobs (gerado) |

<details>
<summary><b>O que há em cada pasta</b></summary>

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
| [`devops/azure_devops/`](devops/azure_devops/README.md) | modelo de esteira para o Azure DevOps: dev, homologação e produção com aprovação |
| [`governanca/`](governanca/README.md) | descrições, tags, ontologia, metric views e espaços Genie |
| [`regras/`](regras/README.md) | regras de negócio como funções do Unity Catalog testadas por cenários (BDD) |
| [`paineis_financeiros/`](paineis_financeiros/README.md) | painéis AI/BI e projeto Power BI (PBIP) |
| [`paineis_html/`](paineis_html/README.md) | painéis a partir de um pedido em texto livre: estúdio local, app React e bot do Teams em simulação ([manual](paineis_html/MANUAL.md)) |
| [`powerbi_migracao/`](powerbi_migracao/README.md) | um relatório do Power BI, pelo link, arquivo ou pasta, refeito em AI/BI, React e HTML, com assessment e baseline, linhagem, mapa das tabelas ligado ao Unity Catalog, matriz de prós e contras, homologação, tempo e observabilidade e [guia de teste](powerbi_migracao/TESTE_NO_TRABALHO.md) |
| [`finops/`](finops/README.md) | custo e uso do workspace no padrão FOCUS: por funcionalidade, projeto, time de plataforma e squad, com boas práticas |
| [`conformidade/`](conformidade/README.md) | conformidade dos dados e do workspace (descrições, tags governadas, LGPD, estrutura, uso, jobs e alertas) e a avaliação da observabilidade existente |
| [`tuning/`](tuning/README.md) | tuning e performance das tabelas largas: colunas fora da janela de estatística do Delta, uso medido nas consultas e recomendação para o dono (P47) |
| [`sustentacao/`](sustentacao/README.md) | sustentação em produção: tempo de execução dos jobs e do pipeline diários, linha de base, desvios, SLA, volume, matriz por tarefa, painel e alerta |
| [`noturno/`](noturno/README.md) | o loop noturno: plano, limites, backlog e o relatório de cada noite |
| [`docs/`](docs/README.md) | a documentação, as versões, a marca e o inventário |
| [`referencias/`](referencias/databricks_solutions/OPCOES_PARA_LLM.md) | catálogo dos 152 repositórios databricks-solutions e dos 43 ativos da databrickslabs, o [mapa do que cada um resolve](referencias/databricks_solutions/REPOSITORIOS.md) e o guia de opções para LLM (qual usar a seguir) |

</details>

## Rodar no seu workspace

O workspace vem do perfil do Databricks CLI. O warehouse e os parâmetros `Host` e `HttpPath` do Power BI apontam para os do autor: troque pelos seus e siga o
[roteiro de reconstrução](docs/02_PLAYBOOK.md#roteiro-de-reconstrução-do-pos_venda).

## Para LLMs e agentes

Siga o **[AGENTS.md](AGENTS.md)**: ordem de leitura, decisões já tomadas, o que é gerado e o que registrar a cada mudança. A resposta de cada pergunta está em
[ONDE_ESTA.md](docs/ONDE_ESTA.md), e a escolha entre os aceleradores da Databricks, em [OPCOES_PARA_LLM.md](referencias/databricks_solutions/OPCOES_PARA_LLM.md).

## Licença

[MIT](LICENSE): pode usar, copiar, mudar e distribuir, inclusive em produto comercial, mantendo o aviso de autoria. Sem garantia. As ferramentas e os
repositórios de terceiros citados em [`referencias/`](referencias/databricks_solutions/OPCOES_PARA_LLM.md) seguem a licença de cada um.

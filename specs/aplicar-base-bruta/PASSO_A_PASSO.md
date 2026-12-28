# Passo a passo de implementação · comandos em ordem

> Versão 2.3 · 02/12/2026 (descoberta guiada pelos dados e ótica financeira; a 2.2 trouxe o G0, o apelido no Git e a
> análise física das origens; a 2.1 pôs o detector de cenário, P43). Complemento do [SPEC](SPEC.md): o SPEC diz **o que** precisa estar pronto, as
> [TAREFAS](modelos/TAREFAS.md) dizem **como conferir**, e este arquivo diz **qual comando rodar, em que ordem e o que
> esperar**. O porquê de cada passo está no [guia 06](../../docs/06_GUIA_BASE_BRUTA.md).

## Como ler

- **Ordem.** Execute os passos de cima para baixo. Cada passo começa pela tarefa que ele cumpre (`T3.4`).
- **Aprovação.** Passo com **⛔ G#** para antes de rodar e pede aprovação (R2).
- **Variáveis de exemplo:**
  - `<perfil>`: perfil do Databricks CLI;
  - `<base>`: tabela bruta, no comando só (o nome real nunca vai para arquivo do Git, R10);
  - `<apelido>`: o apelido genérico do conjunto (`specs/<apelido>/`) ou de uma base (`origem_a`);
  - `<cat>`: catálogo de destino;
  - `<pasta>`: pasta do código novo, onde ficam as cópias dos módulos do pos_venda (R5).
- **Esperado.** Os números do pos_venda aparecem como referência: na sua base, o que precisa bater são as igualdades,
  não os valores.
- **Depois de cada passo:** anote o resultado em `specs/<apelido>/TAREFAS.md` e só então marque `[x]` (R3).
- **O que já foi ensaiado.** Este passo a passo nunca rodou de ponta a ponta numa base real (C08). O que cada etapa
  já provou no pos_venda e o que falta está na seção 2 do
  [quadro testado × falta testar](../../docs/09_TESTADO_E_PENDENTE.md).

## 0 · Uma vez, antes de tudo

```bash
databricks --version                                   # CLI v0.29x ou mais novo
databricks auth login --profile <perfil>               # se o perfil não estiver válido
databricks auth profiles                               # o perfil precisa aparecer como "Valid: YES"
cd <pasta>/regras && uv venv .venv --python 3.12 && uv pip install --python .venv/bin/python -r requirements.txt
```

Esperado: perfil válido; `.venv` com `databricks-sdk` e `behave`. O perfil também aponta o workspace: nenhum
`databricks.yml` tem host fixo (C30), e todo `bundle validate` e `bundle deploy` vai para o host do `<perfil>` (ou do
`DATABRICKS_CONFIG_PROFILE`). Para conferir antes do primeiro deploy, `databricks bundle summary -t dev --profile
<perfil>` mostra o usuário, a pasta e as URLs no host certo; o `bundle validate -o json` não traz `workspace.host`
quando ele vem do perfil. Os scripts que importam o SDK (por exemplo,
`gerar_powerbi.py visoes`) rodam com `<pasta>/regras/.venv/bin/python`.

Os scripts de análise (`linhagem_base.py`, `analisar_origens.py`, `descobrir_base.py` e `tuning.py`) usam o perfil e o warehouse do pos_venda. Em outro
workspace, aponte os seus antes de rodar: `POS_VENDA_PERFIL=<perfil>` e `POS_VENDA_WAREHOUSE=<id>`, como variáveis de ambiente. Com outro perfil e sem o
warehouse, as consultas são recusadas. O `genie.py` e os scripts que publicam ainda têm o perfil fixo no código.

## E0 · Acesso e permissões

| Passo | Comando | Esperado |
|---|---|---|
| T0.0 ⛔ G0 | — (perguntas do SPEC § 10); depois grave o mapa local `specs/.local/origens.yml` e rode `python3 governanca/apelidos.py verificar` | `ORIGENS.md` com bases, papéis, desenho e matriz; D-000; nenhum nome real nos arquivos do Git |
| T0.0b ⛔ G0 | `python3 governanca/linhagem_base.py verificar <base>... --saida specs/<apelido>` (só API, cerca de 1 min); se há modelo e o dono escolheu A: `python3 governanca/linhagem_base.py avaliar --saida specs/<apelido>` | `LINHAGEM.md` com o que já existe a partir da base e as opções A, B e C; D-007; na A, `ASSESSMENT.md` com o que melhorar por prática (no pos_venda, 88 de 92 checagens) |
| T0.1 | `databricks current-user me --profile <perfil>` | o seu usuário |
| T0.2 | `python3 governanca/cenario.py detectar --perfil <perfil> --destino <cat> --base <base> --limite-apps <N> --saida specs/<apelido>` (só leitura, cerca de 1,5 min), seguido de `python3 governanca/apelidos.py aplicar specs/<apelido>/` (o `CENARIO.md` cita a base pelo nome real); para conferir à mão: `SHOW GRANTS ON CATALOG <cat>`, `SHOW GRANTS ON SCHEMA <schema>` e a consulta do dono (FICHA § Consultas do perfil) | `specs/<apelido>/CENARIO.md` com o nível que cabe, o caminho de cada bloco e o que falta para o completo; `sou_dono_catalogo` e `sou_dono_schema` (L93) |
| T0.3 ⛔ G1 | — (decisão) | D-001: catálogo, schemas e pasta |
| T0.4 ⛔ G2 | — (decisão, SPEC § 8; parta do `CENARIO.md`) | D-002: trilha A ou B, e o caminho dos outros blocos |
| T0.5 | `python3 governanca/analisar_origens.py analisar <base>... --saida specs/<apelido>` (só leitura) e `python3 governanca/apelidos.py aplicar specs/<apelido>/` | `ANALISE_ORIGENS.md` com apelidos e as recomendações por tabela; no pos_venda, a fato da gold já tem clustering, e a otimização preditiva escolhe as colunas de data skipping do bronze |
| T0.6 | nas origens com mais de 32 colunas: `python3 tuning/tuning.py inventario --base <apelido>` (só API), `uso --base <apelido> --executar` (warehouse, com o sim do dono) e `recomendar --base <apelido>` | `specs/<apelido>/TUNING.md` com as colunas fora da janela, o uso em filtro e junção e as recomendações; no pos_venda, as 3 origens têm 74, 91 e 97 colunas, com otimização preditiva e `CLUSTER BY AUTO` |

## E1 · Ficha da base

| Passo | Comando | Esperado |
|---|---|---|
| T1.1 | `databricks experimental aitools tools discover-schema <base> --profile <perfil>` | colunas e tipos na ficha |
| T1.2 | `python3 governanca/descobrir_base.py descobrir <base>... --saida specs/<apelido>` (só leitura e só agregados; `--sem-faixas` se a política pedir) e `python3 governanca/apelidos.py aplicar specs/<apelido>/` | `DESCOBERTA.md`: grão e chave propostos com a evidência, ótica financeira, domínios e as perguntas para o dono |
| T1.2b | as consultas da FICHA § Consultas do perfil (modelo do pos_venda), no que a descoberta não cobriu | linhas por dia, faixas que o dono pedir |
| T1.3 ⛔ G3 | — | ficha sem pergunta em branco e perfil (A a E) escolhido |

### Escolha dos módulos (⛔ G11, SPEC § 15, P50)

| Passo | Comando | Esperado |
|---|---|---|
| assessment | `python3 governanca/modulos.py avaliar --pasta specs/<apelido>` (sem rede) | `MODULOS.md`: o estado de cada módulo com a evidência e os recomendados |
| plano ⛔ G11 | `python3 governanca/modulos.py planejar --pasta specs/<apelido> --modulos <a,b>` (ou `--recomendados`, ou `--todos`) `--gravar-tarefas` | `PLANO.md` com os módulos, o motivo de cada um e o que ficou de fora; `TAREFAS.md` só com as tarefas do plano; a escolha em DECISOES.md |

## E2 · Mapeamento e regras do negócio

| Passo | Comando | Esperado |
|---|---|---|
| T2.1 | — (MAPEAMENTO) | todo conceito com coluna, derivação ou "não se aplica" |
| T2.2 | — (decisão) | D-003: eventos ou foto completa |
| T2.3 ⛔ G4 | a área dona responde ao [questionário](../../regras/questionario/QUESTIONARIO_NEGOCIO.md); depois `cp -r regras/catalogo <pasta>/regras/`, edite `catalogo_regras.yml` e rode `python3 <pasta>/regras/catalogo/gerar_catalogo.py validar` | "catálogo válido"; versão e vigência pela data do dado (P41) |

## E3 · Medalhão, barreira e regras de cálculo

```bash
# T3.1: copie os módulos e troque catálogo, tabela de origem e colunas (R5)
cp -r carga_diaria medalhao regras <pasta>/
grep -rn "pos_venda" <pasta>/carga_diaria <pasta>/medalhao <pasta>/regras   # só comentários, ou nada

# T3.2: funções de regra, cenários e paridade (P20, L56)
cd <pasta>/regras && .venv/bin/python funcoes.py && .venv/bin/behave && .venv/bin/python paridade.py
```

Esperado: cenários 100% (no pos_venda, 36 de 36); paridade sem divergência.

| Passo | Comando | Esperado |
|---|---|---|
| T3.3 ⛔ G5 | apague o bloco `variables` do target `dev` (as escolhas do workspace do pos_venda, L106); `cd <pasta>/carga_diaria && python3 gerar_carga.py && databricks bundle deploy -t dev --profile <perfil> --var="carga_schedule_status=PAUSED" --var="trilha_dqx=A"` e depois `databricks bundle run carga_setup -t dev --profile <perfil>` | `databricks bundle validate -t dev --profile <perfil> -o json \| jq -r '.resources.jobs.carga_diaria.schedule.pause_status'` = `PAUSED` (R7); schemas e bronze criados. Trilha A até o Studio existir, mesmo na trilha B (L105) |
| T3.4 a T3.6 ⛔ G6 | `databricks bundle run carga_diaria -t dev --profile <perfil> --params data_inicio=<d1>,data_fim=<d2>` (qualquer intervalo, L103) | run SUCCESS; portão 100%; aptos + quarentena = bronze; fato = silver na foto |
| T3.7 | `python3 <pasta>/governanca/aplicar_rely.py verificar` e, se der 100%, `aplicar` e `conferir` | toda PK única e sem nulo; "PK com RELY: N/N" (L100) |
| T3.7, só na opção B | `python3 governanca/linhagem_base.py comparar --saida specs/<apelido> --novo <cat.schema> --existente <cat.schema> --executar [--dia <col existente>:<col novo>]` | `COMPARACAO.md` com os pares, as diferenças e a paridade de linhas, chaves e somas (a fato snapshot, dia a dia); par pendente pede o `--dia`; cada diferença decidida em D-007 |

## E4 · Qualidade: siga só a trilha escolhida em T0.4

### Trilha A · DQX como código

```bash
cp -r dqx_codigo <pasta>/
python3 <pasta>/regras/catalogo/gerar_catalogo.py gerar          # escreve o YAML do DQX a partir do catálogo
cd <pasta>/dqx_codigo && databricks bundle validate -t dev --profile <perfil>
```

| Passo | Comando | Esperado |
|---|---|---|
| T4A.3 ⛔ G6 | `databricks bundle deploy -t dev --profile <perfil>` e `databricks bundle run dqx_codigo -t dev --profile <perfil> --notebook-params "modo=ensaio,filtro=<janela>"`; depois `python3 <pasta>/regras/catalogo/gerar_catalogo.py ensaio <run_id>` | "ensaio ok": DQX = SQL em todas as checagens; erros = quarentena da barreira (L95) |
| T4A.3 ⛔ G6 | o mesmo `bundle run`, sem `modo=ensaio` | run SUCCESS; toda regra em `dq_metricas_regras`, mesmo com zero (L84) |
| T4A.4 | `python3 <pasta>/dqx_studio/painel/gerar_painel.py` (adaptado) e `bundle deploy` do painel | todas as consultas testadas antes do deploy (P12) |

### Trilha B · DQX Studio como app

| Passo | Comando | Esperado |
|---|---|---|
| T4B.1 e T4B.2 ⛔ G8 | os passos de [dqx_studio/README.md](../../dqx_studio/README.md); depois `cd <pasta>/carga_diaria && databricks bundle deploy -t dev --profile <perfil> --var="carga_schedule_status=PAUSED" --var="trilha_dqx=B"` | app RUNNING e "Application startup complete" (L85); a tarefa `ligar_dqx_studio` passa a ligar o app (L105) |
| T4B.3 | `python3 registro_studio.py planejar` e depois `aplicar` | tabelas no menu do Studio |
| T4B.4 ⛔ G6 | `python3 registro_studio.py executar` | todas as execuções SUCCESS; reprovados = quarentena |

### Comum às duas trilhas

| Passo | Comando | Esperado |
|---|---|---|
| T4.8 ⛔ G5 | `python3 <pasta>/regras/catalogo/gerar_catalogo.py aplicar`, depois `conferir`, depois `cd <pasta>/regras && .venv/bin/behave catalogo/features` | `conferir` sem falha; falhas da barreira na visão = quarentena; cenários do catálogo 100% |
| T4.9 | — (rito com o dono) | dono e dia da triagem semanal em DECISOES |

## E5 · Governança, semântica e modelo de dados

```bash
cd <pasta>/governanca
python3 auditar_metadados.py                     # T5.1: retrato das descrições e tags
python3 aplicar_descricoes.py                    # T5.1: descrições por nome de coluna (descricoes_colunas.py)
python3 auditar_metadados.py && python3 aplicar_semantica.py   # T5.2: tags, domínio, Pages e Wikis
python3 gerar_ontologia_sql.py && python3 aplicar_sql.py ontologia_sql.json   # T5.3 e T5.4: ontologia e metric views
```

| Passo | Comando | Esperado |
|---|---|---|
| T5.1 | `python3 auditar_metadados.py` | 100% das colunas das camadas principais descritas |
| T5.2 | `python3 aplicar_semantica.py` | tags aplicadas e "Wikis publicadas: N/N" |
| T5.5 | `python3 modelo_dados.py gerar` e depois `conferir` (P42) | `docs/modelo_dados/` com um diagrama por base; toda tabela numa base; toda FK no modelo; chave única nos dados; linhagem de entrada em toda tabela do fluxo |
| T5.6 | `python3 auditar_metadados.py && python3 aplicar_semantica.py` (de novo, depois do modelo) | "Wikis publicadas: N/N" em **todo** ativo, cada Wiki com chave, relacionamentos e linhagem |

Recriou uma view? Rode `aplicar_semantica.py` de novo: `CREATE OR REPLACE VIEW` apaga tags e Wiki (L31).

## E6 · Consumo

| Passo | Comando | Esperado |
|---|---|---|
| T6.0 | ler `docs/marca/` da **sua** empresa (ou criar a pasta com o modelo de [docs/marca/README.md](../../docs/marca/README.md)) | cores vindas de `marca.json`; paleta nova validada (L97) |
| T6.1 ⛔ G7 | `python3 genie.py gerar`, depois `validar`, depois `criar` | todo SQL de exemplo e de avaliação SUCCEEDED |
| T6.2 | `python3 genie.py avaliar` | acerto ≥ meta (no pos_venda, 30 de 30 desde 01/12/2026) |
| T6.3 ⛔ G6 | `python3 <pasta>/paineis_financeiros/gerar_paineis.py` e `bundle deploy`; depois `python3 governanca/paineis.py checar --painel <nome>`, `api --painel <nome>` e `conferir --painel <nome> --gravar --saida specs/<apelido>` (gasta cota); se houver Power BI: `gerar_powerbi.py visoes`, depois `gerar_powerbi.py`, depois `gerar_powerbi.py referencia` | "conferência: ok"; 0 erros nos três portões do P46 (dataset sem dado e widget que não compila são erro); PARIDADE 100%; dimensões do BI com chave única (L101) |

**Painel HTML: opcional; quando é ele a entrega, conta na T6.3 e vira apresentação na T9.2.** Serve para a pessoa ver o dado antes de
decidir qual painel fixo vale a pena.

| Caminho | Comando | Esperado |
|---|---|---|
| tela local, para quem não programa | `python3 paineis_html/estudio.py servir` (dados fictícios) ou `servir --genie` (usa os espaços da T6.1 e gasta cota: peça o sim do dono) | o painel na tela, com a consulta de cada gráfico; "Como entregar" recomenda o caminho pelo acesso |
| agente de código | skill `/painel-html` | `painel_html.py checar` e `conferir` sem erro |

Painel com dado real fica em `specs/.local/paineis/`, fora do Git. O [manual](../../paineis_html/MANUAL.md) explica a tela.

**Opcional, sem tarefa própria: refazer um relatório do Power BI que já existe sobre a base.** Ainda não foi provado com um
relatório real; siga o [guia de teste](../../powerbi_migracao/TESTE_NO_TRABALHO.md).

| Passo | Comando | Esperado |
|---|---|---|
| ler e refazer | `python3 powerbi_migracao/migrar.py tudo <link ou arquivo> --nome <apelido>` (uma pasta: `lote <pasta> --nome <lote>`), ou a skill `/migrar-powerbi` | `ASSESSMENT.md` com big numbers, riscos e melhorias, e a baseline; linhagem, modelo, matriz e o relatório em HTML, React e AI/BI; o que não traduz aparece em `PENDENCIAS.md` |
| decidir | o dono lê `MATRIZ.md` e responde às pendências em `decisoes.yml` | caminho escolhido e nenhuma pendência aberta |
| ligar a origem ao Unity Catalog | `migrar.py linhagem <apelido> --perfil <perfil>` (só API, sem warehouse) | `LINHAGEM.md` do visual à base bruta; sai com 1 se faltar tabela, coluna ou acesso à linhagem |
| consultar e homologar | `migrar.py consultar` (gasta cota: peça o sim do dono), `migrar.py homologar` e, quando não bate, `migrar.py refazer` (até 3 rodadas) | `HOMOLOGACAO.md` com o parecer HOMOLOGADO |
| tempo e acompanhamento | `migrar.py desempenho <apelido>` (pelo arquivo, `--analisador` com a exportação do Performance Analyzer) e `migrar.py observar` | `DESEMPENHO.md` com Power BI × Databricks por indicador e página; `OBSERVABILIDADE.md` com a etapa e o parecer de cada relatório |

A saída fica em `specs/.local/powerbi/`, fora do Git. Publicar é decisão do dono (G6): o `publicar` só mostra o comando.

## E7 · Operação, custo e conformidade

| Passo | Comando | Esperado |
|---|---|---|
| T7.1 | — (matriz de resiliência do playbook) | cada falha conhecida com sinal e ação |
| T7.2 ⛔ G10 | liste as tags que já existem nas tabelas e na computação e **pergunte ao dono quais são obrigatórias** (P44); grave a resposta e os perfis em `governanca/tags_obrigatorias.yml`; ponha as tags nos `resources/*.yml` (`environment: ${bundle.target}`) e rode `python3 governanca/tags_obrigatorias.py checar` | `checar` sem falha; a decisão do dono anotada no arquivo, com data |
| T7.2 | `python3 governanca/tags_obrigatorias.py politicas` e entregue o passo a passo ao dono, que cria as políticas de uso pela tela (L122); com o ID no arquivo, `budget_policy_id` nos YAML; `bundle deploy` (G6) e `inventario` | PLT01 e TAG01 sem falha nos ativos da base; `inventario` sem falta nos jobs e pipelines da base |
| T7.2 | `python3 finops/gerar_finops.py gerar`, depois `aplicar`, depois `conferir` | nenhum custo da base sem dono |
| T7.3 | `python3 conformidade/gerar_conformidade.py politicas`, `alertas`, `aplicar`, `registrar` e `conferir`, nessa ordem | "conferência: ok"; histórico do dia com uma linha por regra |
| T7.5 ⛔ G6 | `python3 governanca/modelo_dados.py aplicar`; depois `cd conformidade && databricks bundle deploy -t dev --profile <perfil>` e `bundle run sonda_conformidade` | job SUCCESS com as tarefas `sonda` e `chaves`; `chaves_unicas` com todas as chaves únicas (L100) |

## E8 · Sustentação (antes de ligar as agendas)

| Passo | Comando | Esperado |
|---|---|---|
| T8.1 | `python3 sustentacao/gerar_sustentacao.py testar` | passa sem criar objeto |
| T8.2 ⛔ G5 | `python3 sustentacao/gerar_sustentacao.py aplicar` e depois `conferir` | execuções = tabelas de sistema; toda coluna descrita |
| T8.3 ⛔ G6 | `cd sustentacao && databricks bundle deploy -t dev --profile <perfil> --var="alerta_status=PAUSED"` | painel publicado; alerta **pausado** (R7, L106); até 4 disparos por dia |
| T8.4 | — (manual a partir de `docs/07_SUSTENTACAO.md`) | runbook por tarefa |

## E9 · Antes × depois (fechamento, P49)

| Passo | Comando | Esperado |
|---|---|---|
| T9.1 | `python3 governanca/antes_depois.py gerar --dominio <nome>` e depois `checar` | `ANTES_DEPOIS.md` com 9 de 9 dimensões medidas; sem rede, sem cota |
| T9.2 | `python3 paineis_html/apresentacao.py sugerir <pasta do painel>`, depois `gerar` e `conferir`; se o painel é um relatório migrado, antes `python3 powerbi_migracao/migrar.py apresentar <apelido>`; o slide de antes × depois sai de `ANTES_DEPOIS.md` (P48) | "conferência ok"; cada número do slide está na tabela gerada |

## Fechamento · agendas, commit e push (T7.4 ⛔ G9)

```bash
# ligar as agendas: só com aprovação (R7)
cd <pasta>/carga_diaria && databricks bundle deploy -t dev --var="carga_schedule_status=UNPAUSED" --profile <perfil>

# antes de cada commit (R6): varredura, testes sem rede e documentação
git grep -nIE 'dapi[0-9a-f]{20,}|ghp_[A-Za-z0-9]{20,}|/Users/[A-Za-z]|[A-Za-z0-9._%+-]+@gmail\.com' || echo "sem achados"
python3 regras/catalogo/gerar_catalogo.py testar && python3 regras/catalogo/gerar_catalogo.py validar
python3 docs/validar_docs.py && python3 docs/gerar_inventario.py
```

Esperado:
- a varredura sem achados;
- "todos os testes passaram" e "catálogo válido";
- "documentação ok";
- o CHANGELOG com a conferência de cada passo.

O CI (`.github/workflows/ci.yml`) roda as mesmas checagens em todo push.

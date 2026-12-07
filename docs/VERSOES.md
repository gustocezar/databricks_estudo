# Versões · pos_venda

Uma versão é uma tag anotada `vX.Y.Z` num commit do `main` e uma release no GitHub com as notas desta página. O
[CHANGELOG](CHANGELOG.md) continua registrando cada mudança. Esta página registra só o que cada versão promete, o que
estava implantado no workspace e o que ficou sem verificar.

- **Maior** (`X`): muda o que quem reaplica usa, como o contrato da gold, o layout dos bundles ou o spec.
- **Menor** (`Y`): prática nova, bloco novo ou deploy que fecha uma pendência.
- **Correção** (`Z`): conserto sem mudar o que já foi prometido.

O loop noturno continua fazendo commit direto no `main`. A tag marca um commit e não muda com ele.

## Como fechar uma versão

1. Pôr em dia o [quadro testado × falta testar](09_TESTADO_E_PENDENTE.md) e a tabela "Situação" de
   [docs/README.md](README.md).
2. Rodar o que o CI roda, sem rede: `python3 docs/validar_docs.py`, os `testar` da etapa de verificações do
   `.github/workflows/ci.yml` e `python3 governanca/apelidos.py verificar`.
3. Conferir o que está implantado, só pela API:
   - `python3 governanca/paineis.py api` (deriva dos painéis);
   - `python3 governanca/tags_obrigatorias.py inventario` (tags dos jobs e pipelines);
   - o commit do último deploy de cada bundle, no `metadata.json` do estado do bundle no workspace.
4. Escrever a seção da versão aqui e a entrada no CHANGELOG. Depois, commit e push, e esperar o CI verde.
5. Criar a tag anotada e a release, com o texto da seção da versão. Commit, push, tag e release pedem o sim do dono.

## Próxima versão (planejada) · critérios de aceite

Registrado em 07/12/2026, a pedido do dono (direcionamento da diretoria de dados). A versão só fecha se, além dos
passos acima:

- **Caso integrado:** `python3 governanca/caso_integrado.py conferir --gravar` responde da gold a pergunta da
  diretoria (clientes ativos, produtos, parcelas pagas e inadimplentes), e a conta fecha nas 12 conferências: as
  partes somam o todo e os números são os das fichas dos KPIs (P52). Cada achado tem a explicação escrita. A resposta
  fica em [governanca/caso_integrado/RESPOSTA.md](../governanca/caso_integrado/RESPOSTA.md).
- **Mesmo KPI, mesmo número:** a `v_kpi_divergencias` vazia na última sonda.
- **Schema drift:** as mudanças de `v_schema_drift` desde a versão anterior explicadas (ou nenhuma).

O número e a tag continuam com o dono.

## v1.2.0 · 05/12/2026 · Genie pronta para pessoas

Versão menor sobre a v1.1.0, planejada em 04/12. Ajusta os 2 espaços Genie pela régua do scanner sem perder acertos,
atualiza o app de prontidão e confere a coerência das versões numa carga real. Tudo foi feito com o sim do dono. Não
muda o que as versões anteriores prometeram.

**Fora desta versão, por decisão do dono (05/12):** os segredos do CI (item 4 do plano, C06). Os bundles e os 36
cenários BDD continuam conferidos aqui e no portão diário da carga, mas não no CI. P02, P03 e P20 seguem com "não
verificado".

### O que mudou no workspace

| Item do plano | Resultado |
|---|---|
| 1 · Genie: itens 4, 7 e 8 do [scanner](../governanca/genie/scanner/TRIAGEM.md) | instruções com 1.984 e 1.988 caracteres; 10 exemplos de SQL em cada espaço, todos com orientação de uso; o trecho de filtro "Foto mais recente". `validar` 43/43 |
| 2 · Gabarito da Genie (30 perguntas) | **30/30** na terceira rodada. A primeira (28/30) teve uma variação e um falso "revisar" do comparador, corrigido com teste; a segunda (29/30), uma regressão da orientação de uso do acumulado do ano, corrigida (L132). Nas duas, os espaços voltaram à cópia anterior, como manda o critério |
| 3 · App de prontidão na v1.5.2 (C17) | PRs triados antes; nota de 95,5 para 84,3, com a queda toda de régua: Domínios fora da nota sem `MANAGE DISCOVER`, e Métricas e Genie medidas de outro jeito. Os outros pilares ficaram iguais. O app continua sem acesso a `main` e `workspace` e foi parado de novo |
| 7 · Coerência das versões dentro da carga (C19) | a conferência da manhã de 05/12 deu tudo ok, com 0 versões incoerentes em 34.026.469 linhas |

Os itens 5 (políticas de uso, P44) e 6 (máscara ou grants, C01) continuam com o dono. Os itens 8 (N0 por uma
identidade sem privilégio) e 9 (metas definitivas da sustentação, perto de 15/12) eram opcionais e ficam para depois.

### Como foi conferida

Os critérios do plano, com o do CI retirado pelo dono:

- Genie com 30/30 no gabarito depois dos ajustes: `governanca/genie/avaliacao_v12_0412c.log`.
- Nota de prontidão igual ou maior, ou a queda explicada: `avaliar.py comparar 6 7`, com
  `avaliacao_antes_v152.json` e `avaliacao_depois_v152.json` em `governanca/ontologia_readiness/`.
- Conferência da manhã de 05/12 toda ok (`carga_diaria/conferir_dia.py`).
- `governanca/paineis.py api`: os 5 painéis publicados, 0 erros e 0 avisos.
- `governanca/tags_obrigatorias.py inventario`: **8 de 16** jobs e pipelines com as 4 tags, como na v1.1.0.
- `docs/validar_docs.py` (numa cópia limpa do repositório), os 16 `testar` do CI e `governanca/apelidos.py verificar`
  rodaram na máquina local antes do commit. A tag só foi criada depois do CI verde no commit dela.

### Limitações conhecidas

Continuam as da v1.1.0, menos as que esta versão fechou. O [quadro](09_TESTADO_E_PENDENTE.md) traz o detalhe.

- **CI sem segredos (C06):** o job `bundles` continua pulado no CI. Os bundles e os cenários BDD só são validados aqui
  e no portão diário da carga.
- **Genie:** falta rodar o scanner de novo para ver a nota depois da v1.2 (P26), e o uso por pessoas reais (P21, P33)
  é o passo seguinte. Antes de abrir para mais gente, a decisão sobre máscara ou grants (C01).
- **Prontidão:** a nota de Domínios pede `MANAGE DISCOVER` na conta para o service principal (P25).
- **Decisões do dono:** o evento fora de ordem (C26), o alerta "Queries Lentas" do bundle `observabilidade-framework`,
  que está quebrado e é só leitura aqui, e as políticas de uso (P44).
- O resto segue como na v1.1.0: dia sem cota (L125, L130), metas definitivas da sustentação, negócio (C05), pessoas
  (P33, P48), Power BI Desktop (C07) e uma base real (C08).


## v1.1.0 · 04/12/2026 · deploys pendentes e conferências com cota

Versão menor sobre a v1.0.0, prevista nas notas dela. Implanta o que estava só no código e roda as conferências que
esperavam a cota, tudo com o sim do dono. Não muda o que a v1.0.0 prometeu.

### O que mudou no workspace

| Item | Resultado |
|---|---|
| Sonda da conformidade (deploy) | tarefas `chaves`, `sonda` e `contrato`, com as 4 tags; a agenda das 06:45 continua ligada |
| Tarefa `contrato`, rodada uma vez só ela | 46 s; 17 tabelas prometidas, 0 quebras e 0 avisos em `pos_venda.conformidade.contrato_conferencia` |
| Medalhão (deploy) | os 2 jobs e o pipeline com as 4 tags e a descrição nova da dimensão de forma de pagamento; as agendas continuam pausadas |
| DQX como código (deploy) | o job com os checks gerados pelo catálogo de regras (P41) e as 4 tags; continua sem agenda |
| Tuning (C20) | `publicar` gravou `pos_venda.tuning` (3 tabelas, 240 colunas, 3 recomendações); o painel foi implantado pelo bundle |
| `conferir` dos painéis (C21) | 5 painéis, 39 datasets (38 com dado; o `ds_alerta` vazio é o dia bom) e 122 widgets compilados no warehouse, 0 erros. A primeira rodada deu 2 erros do próprio verificador, corrigidos com teste (L131) |

Agora todos os bundles do repositório estão implantados e iguais ao código. Antes de cada deploy, rodei `bundle
validate -o json` para conferir as agendas resolvidas.

### Como foi conferida

- `governanca/tags_obrigatorias.py inventario`: **8 de 16** jobs e pipelines com as 4 tags (eram 3). Os outros 8
  estão fora do repositório.
- `governanca/paineis.py api`: os 5 painéis publicados, sem erro e sem deriva.
- `governanca/paineis.py conferir`: 0 erros nos 5 painéis, em 5 minutos de warehouse.
- `governanca/paineis.py testar`: 55 de 55, com os 2 casos novos da L131.
- `docs/validar_docs.py` e os testes sem rede do CI rodaram na máquina local antes do commit. A tag só foi criada
  depois do CI verde no commit dela.

### Limitações conhecidas

Continuam as da v1.0.0, menos as que esta versão fechou: os deploys pendentes, a tarefa `contrato`, o tuning e o
`conferir` dos painéis. O [quadro](09_TESTADO_E_PENDENTE.md) traz o detalhe.

- **Decisão do dono:** reprocessar 03/12 ou registrar que não precisa (C22). Esta versão saiu sem essa decisão.
- **Tags:** as 8 de fora do repositório e as políticas de uso (P44).
- O resto segue como na v1.0.0: dia sem cota (L125, L130), metas definitivas da sustentação, segredos no CI (C06),
  negócio (C05), pessoas (P33, P48), Power BI Desktop (C07) e uma base real (C08).

## v1.0.0 · 04/12/2026 · caso de referência pos_venda

Primeira versão marcada. Fecha o caso de referência: o domínio pós-venda de seguro de vida, construído de ponta a
ponta no Databricks Free Edition com dados sintéticos. Traz o framework com 48 práticas, de P01 a P48, as lições L01 a L130 e a trilha das
fases 0 a 30.

**Veredito:** madura como caso de referência, mas ainda não provada como framework reaplicável. O spec nunca rodou
numa base real (C08). Essa prova fica para uma versão seguinte.

### O que entra

| Bloco | Onde |
|---|---|
| Dados, medalhão e carga diária: agendada às 05:00 desde 24/11, com histórico, fatos snapshot e de baixas e SCD2 | [carga_diaria/](../carga_diaria/README.md), [medalhao/](../medalhao/README.md) |
| Qualidade: portão com os cenários BDD, DQX Studio (trilha B), DQX como código (trilha A) e catálogo de regras com vigência (P41) | [regras/](../regras/README.md), [dqx_studio/](../dqx_studio/README.md), [dqx_codigo/](../dqx_codigo/README.md) |
| Governança: metadados e Wikis, modelo de dados, contrato ODCS da gold e tags obrigatórias (P44) | [governanca/](../governanca/README.md), [modelo_dados/](modelo_dados/README.md), [contratos/](../contratos/README.md) |
| Semântica: ontologia, metric views, Genie, painéis AI/BI e opção Power BI | [paineis_financeiros/](../paineis_financeiros/README.md) |
| Operação: sustentação (meta 06:15, runbooks, conferência da manhã), conformidade, FinOps (FOCUS), tuning e loop noturno | [07 · Sustentação](07_SUSTENTACAO.md), [conformidade/](../conformidade/README.md), [finops/](../finops/README.md), [tuning/](../tuning/README.md), [noturno/](../noturno/README.md) |
| Reaplicação: spec 2.6, guia para outra base, detector de cenário (P43) e linhagem da base (P45) | [SPEC](../specs/aplicar-base-bruta/SPEC.md), [06 · Guia](06_GUIA_BASE_BRUTA.md) |
| Entrega por público: manual do cliente e apresentações (P48) | [08 · Manual do cliente](08_MANUAL_DO_CLIENTE.md) |

### O que estava implantado no workspace

Conferido em 04/12 pela API. A versão fala do repositório. Esta tabela mostra o que já está implantado e o que só
existe no código.

| Bundle | Igual ao repositório? |
|---|---|
| `carga_diaria` | **sim**, deploy de 04/12: tarefa 40 religando o Lakebase (L130), coerência das versões (C19) e as 4 tags |
| `paineis_financeiros`, `dqx_studio/painel`, `sustentacao` | **sim**: os 4 painéis sem deriva (`paineis.py api`). No `databricks.yml` da sustentação, o alerta ligado passou para o target `dev`, com o mesmo valor resolvido |
| `conformidade` | **não**: a sonda roda as tarefas `chaves` e `sonda`. A tarefa `contrato` e as tags `environment` e `cost_center` esperam deploy |
| `medalhao` (primeira versão, pausado) | **não**: as tags e a descrição da dimensão de forma de pagamento esperam deploy |
| `dqx_codigo` (trilha A, modelo) | **não**: os checks gerados pelo catálogo de regras (P41) e as tags esperam deploy |
| `tuning` | **nunca implantado**: o painel e os recursos esperam publicação (C20) |

Agendas ligadas: carga às 05:00, alerta da sustentação às 06:20, DQX Studio às 06:30 e sonda da conformidade às 06:45.

As visões, metric views, espaços Genie e outros objetos do catálogo são aplicados por script e foram conferidos nas
datas do CHANGELOG. Esta versão não os conferiu de novo.

### Como foi conferida

- Conferência da manhã de 04/12 (`carga_diaria/conferir_dia.py ler`): carga com sucesso às 05:00, em 16 minutos, e
  as 12 tabelas avaliadas pelo DQX Studio depois das 06:30.
- Itens de cota de 04/12 (N32 a N36): contrato lido pelo warehouse igual à leitura pela API, uso do tuning medido,
  coerência das versões medida e ensaiada.
- `governanca/paineis.py api`: 4 painéis sem erro e sem deriva.
- `governanca/tags_obrigatorias.py inventario`: 3 de 16 jobs e pipelines com as 4 tags.
- `docs/validar_docs.py` e os testes sem rede do CI rodaram na máquina local antes do commit.
- A tag só foi criada depois do CI verde no commit dela.

### Limitações conhecidas

Nenhuma delas bloqueia a versão. O detalhe de cada uma está no [quadro](09_TESTADO_E_PENDENTE.md): 23 práticas, de 48 na época,
ainda têm algo não verificado.

| Espera | O quê |
|---|---|
| Só o tempo | Primeira coerência das versões dentro da carga e primeiro campo `lakebase` da tarefa 40 (05/12); metas definitivas da sustentação (20 execuções agendadas) |
| Um dia sem cota | O religar real do Lakebase pela tarefa 40 (L130) e o aviso do dia sem cota (L125) |
| Cota e o sim do dono | `conferir` dos painéis (C21), reprocessamento de 03/12 (C22), publicação do tuning (C20) |
| Deploy com o sim do dono | Tarefa `contrato` da sonda; tags dos bundles da conformidade, do medalhão e do DQX como código; políticas de uso (P44) |
| Decisão do dono | C01, C14, C15, C17, C24, a P43 com identidade sem privilégio, o loop noturno na nuvem (C23) e os itens de conformidade fora do pos_venda |
| Fora desta máquina | Segredos do Databricks no CI (C06), respostas do negócio (C05), usuários reais da Genie (P33), leitura das apresentações (P48), Power BI Desktop (C07) |
| Uma base real | O spec de ponta a ponta (C08) e a paridade da linhagem (P45) |

### Depois desta versão

- Se a conferência da manhã de 05/12 achar falha, o conserto sai como `v1.0.1`.
- Os deploys pendentes (conformidade, medalhão, DQX como código e tuning) e as conferências que pedem cota cabem numa
  versão menor.
- O spec rodado numa base real (C08) é o que permite chamar o projeto de framework reaplicado.

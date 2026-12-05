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

## Próxima versão: v1.2 · Genie pronta para pessoas e CI completo (planejada)

> **Planejada em 04/12/2026.** A seção da v1.2.0 só é escrita no fechamento, com a conferência real. Este plano pode
> mudar com o dono. **Andamento (04/12):** o item 1 foi aplicado e avaliado (item 2) duas vezes. Os espaços voltaram
> à configuração anterior nas duas, como manda o critério:
> - 28/30: uma reprovação foi variação da Genie e a outra, um falso "revisar" do comparador, que foi corrigido;
> - 29/30: o "acumulado do ano até novembro" veio mês a mês, nas duas tentativas com a v1.2 e em nenhuma com a
>   configuração antiga. É regressão, provavelmente da orientação de uso do exemplo de acumulado (L132).
>
> Com a orientação reescrita, a terceira rodada deu **30/30**, e a v1.2 ficou nos espaços: os itens 1 e 2 estão feitos.
> **05/12:** a conferência da manhã deu tudo ok, com 0 versões incoerentes em 34.026.469 linhas: o item 7 está feito (C19).
> **05/12, C17:** a v1.5.2 do app foi implantada. A nota foi de 95,5 para 84,3, e a queda é toda de régua (Domínios fora
> da nota sem `MANAGE DISCOVER`; Métricas e Genie medidas de outro jeito). Os outros pilares ficaram iguais: o item 3 está
> feito, com a queda explicada. A v1.5.2 do app, que o item 3 esperava, saiu, e os PRs dela foram triados (C17); segue com o sim do
> dono e a cota.

**Objetivo:** fechar a pendência de 7 a 9 práticas, de 18 que ainda têm algo não verificado, e deixar a Genie pronta
para o primeiro uso por pessoas reais.

| # | Item | Quem faz | Fecha |
|---|---|---|---|
| 1 | Genie: itens 4, 7 e 8 do [scanner](../governanca/genie/scanner/TRIAGEM.md). Instruções abaixo de 2.000 caracteres, orientação de uso nos exemplos de SQL (chegando a 10) e um trecho de filtro "foto mais recente", em `governanca/genie.py`; depois `validar` e `criar` | agente, com o sim do dono | P26 |
| 2 | Gabarito da Genie de novo (`genie.py avaliar`, 30 perguntas), obrigatório depois do item 1 | agente, com cota | mantém a P21 em 30/30 |
| 3 | Atualizar o app `genie-ontology-readiness` (C17): triagem dos PRs antes (L41) e nota de prontidão antes e depois. O app continua sem acesso a `main` e `workspace` | agente, com o sim do dono | P25 |
| 4 | Segredos `DATABRICKS_HOST` e `DATABRICKS_TOKEN` no GitHub (C06) | dono | P02, P03, P20 |
| 5 | Políticas de uso `pos-venda` e `observabilidade`, criadas pela tela, e a decisão sobre os 8 recursos fora do repositório | dono | P44 |
| 6 | Máscara ou grants no dado pessoal antes de abrir a Genie para mais gente (C01) | dono decide, agente aplica | condição para o uso real |
| 7 | Coerência das versões dentro da carga (C19), a partir da carga de 05/12 | tempo | P05 |
| 8 | Semântica N0 e Genie aplicadas por uma identidade sem privilégio (opcional) | agente, com o sim do dono | P43 |
| 9 | Metas definitivas da sustentação, com 20 execuções agendadas (opcional; perto de 15/12) | tempo | P40 |

**Fica fora da v1.2:**
- o uso real da Genie (P21, P33), que é o passo logo depois dela;
- as respostas do negócio (C05, P41);
- a leitura das apresentações (P48);
- o Power BI Desktop (C07, P23);
- o piloto numa base real (C08, P39, P45), que marca a versão do framework reaplicado;
- o dia sem cota (P01, P11, P28).

**Critérios para fechar:**
- Genie com 30/30 no gabarito depois dos ajustes; se cair, a mudança volta e não há release;
- o job `bundles` do CI rodando de fato, não pulado, com os bundles validados e os 36 cenários BDD;
- a nota de prontidão igual ou maior depois do C17;
- a conferência da manhã de 05/12 (`carga_diaria/conferir_dia.py`) toda ok, com 0 versões incoerentes;
- como nas versões anteriores, a tag só depois do CI verde no commit dela.

Sem os itens 8 e 9, cabe em 05/12. Com o item 9, fica para perto de 15/12.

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
ponta no Databricks Free Edition com dados sintéticos. Traz as 48 práticas do framework, as lições L01 a L130 e a trilha das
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

Nenhuma delas bloqueia a versão. O detalhe de cada uma está no [quadro](09_TESTADO_E_PENDENTE.md): 23 das 48 práticas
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

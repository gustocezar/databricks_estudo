# Maturidade do módulo de governança e consumo

> Gerado por `python3 governanca/maturidade.py avaliar`, só com o que já está gravado no repositório (sem rede).
> Não edite: rode de novo. O guia é o [docs/10_GOVERNANCA_E_CONSUMO.md](../../docs/10_GOVERNANCA_E_CONSUMO.md).

Níveis: **0 ausente**, **1 existe** (código e objetos), **2 medido** (conferência gravada prova), **3 gerido** (meta, dono e rotina diária, nada esperando decisão). O pilar fica no maior nível com todos os critérios dele e dos de baixo atendidos.

**Média dos 8 pilares:** 2,5 de 3.

| Pilar | Nível | Para subir |
|---|---|---|
| [Catálogo, metadados e acesso](#catalogo) | 2 · medido | tags obrigatórias em todo job e pipeline; descrição na meta no workspace inteiro (DOC01) |
| [Modelo de dados e contratos](#modelo) | 3 · gerido | — |
| [Qualidade e completude](#qualidade) | 1 · existe | as dimensões esperadas do score têm regra |
| [Métricas e KPIs](#metricas) | 3 · gerido | — |
| [Ontologia e semântica](#ontologia) | 3 · gerido | — |
| [Painéis e BI](#paineis) | 3 · gerido | — |
| [Genie e apps](#genie_apps) | 2 · medido | boas práticas da Genie prontas no scanner |
| [Operação: conformidade, custo e sustentação](#operacao) | 3 · gerido | — |

## Catálogo, metadados e acesso

<a id="catalogo"></a>**Pergunta:** Todo ativo se explica sozinho, o dado pessoal está marcado e só quem deve lê? **Práticas:** P13, P14, P15, P16, P44; C01. **Nível:** 2 · medido.

| Nível | Critério | Atende | Evidência | Fonte |
|---|---|---|---|---|
| 1 | tabelas e visões principais descritas | sim | 82 de 82 tabelas e visões principais com descrição | `governanca/auditoria_metadados.json` |
| 1 | dado pessoal marcado por tag | sim | 273 de 273 colunas de dado pessoal com a tag dado_pessoal | `governanca/auditoria_metadados.json` |
| 2 | colunas principais descritas | sim | 2202 de 2202 colunas principais com descrição | `governanca/auditoria_metadados.json` |
| 2 | Wikis publicadas | sim | 184 de 184 Wikis publicadas | `governanca/semantica_aplicada.json` |
| 2 | permissões mínimas da Genie geradas | sim | grupo genie_pos_venda_leitores: 15 permissões mínimas, só as fontes dos espaços | `governanca/acesso_genie.json` |
| 3 | tags obrigatórias em todo job e pipeline | não | 10 de 18 jobs e pipelines com as 4 tags obrigatórias (em 2026-12-07) | `governanca/tags_inventario.json` |
| 3 | descrição na meta no workspace inteiro (DOC01) | não | DOC01 (tabela descrita) 78.7% no workspace inteiro, meta 100.0% (em 2026-12-06) | `conformidade/conferencia.json` |

## Modelo de dados e contratos

<a id="modelo"></a>**Pergunta:** Cada ativo tem chave, relação e uma promessa escrita que se confere todo dia? **Práticas:** P05, P08, P42; contrato ODCS. **Nível:** 3 · gerido.

| Nível | Critério | Atende | Evidência | Fonte |
|---|---|---|---|---|
| 1 | ativos da gold com chave declarada | sim | 20 de 20 ativos da gold com chave declarada | `governanca/modelo_dados.json` |
| 1 | contrato da gold com dono e prazo | sim | contrato ODCS v3.1.0 da gold com dono (team) e prazo (slaProperties) | `contratos/pos_venda_gold.odcs.yaml` |
| 2 | unicidade e contrato conferidos na sonda | sim | sonda diária das 06:45 com teste de chaves e do contrato | `conformidade/databricks.yml` |
| 3 | mudança de layout vigiada todo dia | sim | sonda diária das 06:45 com foto das colunas (schema drift) | `conformidade/databricks.yml` |

## Qualidade e completude

<a id="qualidade"></a>**Pergunta:** Sabemos o que é dado certo, medimos todo dia e a completude se mede por coluna? **Práticas:** P09, P11, P41, P51; N56, N57. **Nível:** 1 · existe.

| Nível | Critério | Atende | Evidência | Fonte |
|---|---|---|---|---|
| 1 | regras com versão, vigência, motivo e aprovação | sim | 15 regras, 15 de 15 versões com vigência, motivo, origem e aprovação | `regras/catalogo/catalogo_regras.yml` |
| 1 | completude por coluna crítica | sim | v_completude: 6 tabelas e 53 colunas críticas da bronze e da gold (N56) | `governanca/qualidade_central.py` |
| 2 | as dimensões esperadas do score têm regra | não | as 5 dimensões esperadas do score com regra; falta tempestividade; completude em 4 de 15 regras | `regras/catalogo/catalogo_regras.yml` |
| 3 | completude por coluna ligada ao score | não | N56 (completude no score): em_andamento | `noturno/itens.json` |
| 3 | completude dos pilotos contada no score | não | N57 (pilotos): aberto | `noturno/itens.json` |
| 3 | regra crítica (P0) declarada pelo dono | não | 0 versões de regra com severidade P0 declarada pelo dono (veto do dia, P51) | `regras/catalogo/catalogo_regras.yml` |

## Métricas e KPIs

<a id="metricas"></a>**Pergunta:** Cada KPI tem ficha, dono e versão, e dá o mesmo número em todo consumidor? **Práticas:** P18, P19, P52. **Nível:** 3 · gerido.

| Nível | Critério | Atende | Evidência | Fonte |
|---|---|---|---|---|
| 1 | metric views como fonte das métricas | sim | 4 metric views na ontologia | `governanca/ontologia.sql` |
| 1 | fichas de KPI completas e com dono | sim | 9 fichas de KPI, 9 com definição, fórmula, aditividade, versão e consumidores; 9 com dono | `governanca/kpis/kpis.json` |
| 2 | paridade do KPI entre os consumidores | sim | 38 comparações KPI × consumidor iguais, 0 diferentes (em 07/12/2026) | `governanca/kpis/PARIDADE.md` |
| 2 | a pergunta da diretoria fecha (caso integrado) | sim | caso integrado: 12 de 12 conferências fecham | `governanca/caso_integrado/resposta.json` |
| 3 | paridade conferida todo dia | sim | sonda diária das 06:45 com paridade dos KPIs | `conformidade/databricks.yml` |

## Ontologia e semântica

<a id="ontologia"></a>**Pergunta:** As entidades se ligam sem identificador pessoal e a base está pronta para a ontologia? **Práticas:** P17, P25. **Nível:** 3 · gerido.

| Nível | Critério | Atende | Evidência | Fonte |
|---|---|---|---|---|
| 1 | entidades ligadas por chave substituta | sim | a ontologia liga as entidades por cliente_sk; cliente_id fora de comentário: 0 | `governanca/ontologia.sql` |
| 2 | prontidão medida, nota 80 ou mais | sim | prontidão da ontologia 94.7 (Ontology-ready), 5 avaliações, a última em 2026-11-26; meta 80.0 | `governanca/ontologia_readiness/avaliacao_pos_venda_5.json` |
| 3 | prontidão 90 ou mais, com histórico | sim | prontidão da ontologia 94.7 (Ontology-ready), 5 avaliações, a última em 2026-11-26; meta 90.0 | `governanca/ontologia_readiness/avaliacao_pos_venda_5.json` |

## Painéis e BI

<a id="paineis"></a>**Pergunta:** Os painéis seguem a marca, estão publicados, têm dado e batem com os KPIs? **Práticas:** P22, P23, P46. **Nível:** 3 · gerido.

| Nível | Critério | Atende | Evidência | Fonte |
|---|---|---|---|---|
| 1 | painéis gerados por código, com a marca | sim | 8 painéis gerados por código; cores de docs/marca/marca.json | `*.lvdash.json` |
| 1 | projeto Power BI gerado e auditado | sim | projeto Power BI gerado por código, com auditoria e paridade na ficha dos KPIs | `paineis_financeiros/powerbi/auditoria/README.md` |
| 2 | estrutura e boas práticas (checar) | sim | checar: 5 painéis, 0 erros (em 2026-12-03) | `governanca/paineis/checar.json` |
| 2 | publicação (api) | sim | api: 5 painéis, 0 erros (em 2026-12-04) | `governanca/paineis/api.json` |
| 3 | dado e consultas sem erro (conferir) | sim | conferir: 5 painéis, 0 erros (em 2026-12-04) | `governanca/paineis/conferir.json` |

## Genie e apps

<a id="genie_apps"></a>**Pergunta:** A Genie acerta as perguntas de cada público e os apps cabem no limite, com dono e custo? **Práticas:** P21, P24, P26, P38. **Nível:** 2 · medido.

| Nível | Critério | Atende | Evidência | Fonte |
|---|---|---|---|---|
| 1 | espaços Genie por público | sim | 2 espaços Genie por público (analista, diretor) | `governanca/genie/espacos.json` |
| 1 | apps no limite do Free Edition | sim | 2 apps no workspace (dqx-studio, genie-ontology-readiness), limite de 3 | `governanca/tags_inventario.json` |
| 2 | Genie com 90% de acerto ou mais | sim | avaliação da Genie: 29 de 30 perguntas certas contra o gabarito SQL (meta 90%) | `governanca/genie/avaliacao.json` |
| 2 | apps com as tags obrigatórias | sim | 2 de 2 apps com as tags obrigatórias | `governanca/tags_inventario.json` |
| 3 | boas práticas da Genie prontas no scanner | não | scanner de boas práticas da Genie: 8/12 Not Ready; 8/12 Not Ready | `governanca/genie/scanner/TRIAGEM.md` |

## Operação: conformidade, custo e sustentação

<a id="operacao"></a>**Pergunta:** Sabemos se as regras continuam valendo, quanto custa e se a carga chega no prazo? **Práticas:** P28, P30, P35, P37, P40. **Nível:** 3 · gerido.

| Nível | Critério | Atende | Evidência | Fonte |
|---|---|---|---|---|
| 1 | conformidade conferida | sim | conformidade: 9 de 9 conferências ok (em 2026-12-06) | `conformidade/conferencia.json` |
| 2 | custo (FOCUS) conferido | sim | FinOps: 10 de 10 conferências ok | `finops/conferencia.json` |
| 2 | sustentação conferida | sim | sustentação: 13 de 13 conferências ok (em 2026-12-06) | `sustentacao/conferencia.json` |
| 3 | sonda em dia e toda regra com dado | sim | histórico da conformidade sem atraso (0 dias) e 0 regras sem dados; 340 pendências abertas | `conformidade/conferencia.json` |
| 3 | SLA com alerta | sim | 1 job com SLA, alerta de sustentação disparado 21 vezes em 30 dias | `sustentacao/conferencia.json` |

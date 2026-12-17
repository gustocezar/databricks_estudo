# 10 · Módulo de governança e consumo

> Para o time de dados e para quem vai aplicar o framework em outra base. Junta num só lugar o que está espalhado em
> cerca de 25 práticas (P13 a P26, P35 a P52) e em 6 módulos do spec (`governanca`, `modelo_dados`, `semantica`,
> `genie`, `paineis` e `operacao`). Última atualização: **16/12/2026**.
>
> O estado de cada pilar não é escrito aqui à mão: ele vem do quadro
> [MATURIDADE.md](../governanca/maturidade/MATURIDADE.md), que `python3 governanca/maturidade.py avaliar` gera, sem
> rede, a partir do que as etapas já gravaram (P53).

## Sumário

1. [Para que serve](#para-que-serve)
2. [Como os pilares se ligam](#como-os-pilares-se-ligam)
3. [Níveis de maturidade e como medir](#níveis-de-maturidade-e-como-medir)
4. [Rotina diária](#rotina-diária)
5. Os 8 pilares:
   1. [Catálogo, metadados e acesso](#pilar-1--catálogo-metadados-e-acesso)
   2. [Modelo de dados e contratos](#pilar-2--modelo-de-dados-e-contratos)
   3. [Qualidade e completude](#pilar-3--qualidade-e-completude)
   4. [Métricas e KPIs](#pilar-4--métricas-e-kpis)
   5. [Ontologia e semântica](#pilar-5--ontologia-e-semântica)
   6. [Painéis e BI](#pilar-6--painéis-e-bi)
   7. [Genie e apps](#pilar-7--genie-e-apps)
   8. [Operação: conformidade, custo e sustentação](#pilar-8--operação-conformidade-custo-e-sustentação)
6. [Aplicar o módulo em outra base](#aplicar-o-módulo-em-outra-base)
7. [Papéis e decisões do dono](#papéis-e-decisões-do-dono)
8. [Lacunas e próximos passos](#lacunas-e-próximos-passos)

## Para que serve

O medalhão entrega dado certo. Este módulo responde ao que vem depois:

- **quem acha** o dado;
- **se dá para confiar** nele;
- **se o número é o mesmo** em todo lugar;
- **como as pessoas o usam**: painel, Power BI, Genie ou app;
- **se tudo continua valendo amanhã**.

Ele não cria camada nova de dado: governa e expõe a gold, a ontologia e as visões que já existem.

Cada pilar tem 8 partes:

- uma **pergunta** que ele precisa responder;
- **o que existe** aqui (objetos do workspace e arquivos);
- **como funciona**;
- **como aplicar**;
- **como conferir**;
- as **armadilhas** (`L##`);
- **o que falta**;
- os critérios que o medidor usa.

## Como os pilares se ligam

```mermaid
flowchart LR
  subgraph Base
    G[gold: fatos e dimensões]
    R[regras com vigência]
  end
  subgraph Governança
    C[1 · catálogo: descrição, tags, dado pessoal, Wiki, acesso]
    M[2 · modelo de dados e contrato ODCS]
    Q[3 · qualidade e completude: score, v_completude]
  end
  subgraph Semântica
    O[5 · ontologia: entidades por cliente_sk]
    K[4 · métricas: metric views e fichas de KPI]
  end
  subgraph Consumo
    P[6 · painéis AI/BI e Power BI]
    GE[7 · Genie por público]
    A[7 · apps: DQX Studio, prontidão]
  end
  OP[8 · operação: conformidade, FinOps, sustentação]
  G --> C --> O
  G --> M --> O
  R --> Q
  G --> Q
  O --> K
  K --> P
  K --> GE
  Q --> A
  Q --> P
  OP -.mede.-> C & M & Q & K & P & GE & A
```

A ordem importa:

- a ontologia só fica boa com o catálogo descrito (L32);
- a Genie só acerta com metric views e Pages (L25);
- a paridade dos KPIs só existe depois que todo consumidor lê a mesma medida (P52).

A operação mede tudo todo dia, e é ela que segura o nível 3 de cada pilar.

## Níveis de maturidade e como medir

| Nível | Nome | O que precisa ser verdade |
|---|---|---|
| 0 | ausente | nem o código nem os objetos existem |
| 1 | existe | o código está no repositório e os objetos estão no workspace |
| 2 | medido | uma conferência gravada prova que o pilar entrega o que promete |
| 3 | gerido | há meta, dono e rotina diária, e nada do pilar espera decisão |

O pilar fica no maior nível em que ele e os níveis de baixo têm todos os critérios atendidos. Um critério sem fonte
gravada conta como não atendido: o medidor não supõe. Ao lado de cada evidência vem a data da fonte, então fonte
velha aparece no quadro. Para mudar um critério, edite a lista `PILARES` em
[governanca/maturidade.py](../governanca/maturidade.py) e rode `testar`.

```bash
python3 governanca/maturidade.py avaliar
```

```bash
python3 governanca/maturidade.py testar
```

O medidor não substitui as conferências: ele só lê o que elas gravaram. Para subir um nível, rode a conferência do
pilar (cada seção diz qual) e meça de novo.

## Rotina diária

| Hora (Brasília) | O quê | Pilares que alimenta |
|---|---|---|
| 05:00 | carga diária: bronze, silver com barreira, gold | todos (o dado do dia) |
| 06:20 | alerta de sustentação (meta de término 06:15) | 8 |
| 06:30 | DQX Studio avalia as regras | 3, 7 |
| 06:45 | sonda: conformidade, chaves, contrato, KPIs e drift | 1, 2, 4, 8 |
| 07:00 | piloto C08 (alerta 07:35, meta 07:30) | 3, 8 |
| contínuo | monitor de anomalia (Data Quality Monitoring) na gold | 3 |

As agendas ligadas são decisão do dono. Para pausar, use as variáveis do bundle descritas no
[AGENTS.md](../AGENTS.md), na seção "Decisões já tomadas".

---

## Pilar 1 · Catálogo, metadados e acesso

**Pergunta:** todo ativo se explica sozinho, o dado pessoal está marcado e só quem deve lê?
**Práticas:** P13, P14, P15, P16, P44 e a decisão C01.
**Módulo do spec:** `governanca` (T5.1, T5.2).

### O que existe

| Peça | Onde |
|---|---|
| descrição de toda tabela e coluna | `COMMENT` no Unity Catalog; auditoria em `governanca/auditoria_metadados.json` |
| domínio `pos_venda`, subdomínios `cobranca`, `carteira` e `qualidade`, governed tags (`data_owner`, `subject_area`, `entidade`, `tipo_ativo`, `atualizacao`, certificação) | `governanca/aplicar_semantica.py`, `governanca/semantica_aplicada.json` |
| 18 Pages e uma Wiki por ativo | `governanca/ontologia.py` (conteúdo), `aplicar_semantica.py` (publicação) |
| dado pessoal pela tag `dado_pessoal`, sem máscara | decisão do dono; heurística `PII` e `NAO_PII` em `governanca/auditar_metadados.py` |
| tags obrigatórias de custo (`project`, `team`, `environment`, `cost_center`) | `governanca/tags_obrigatorias.yml` (fonte única), [TAGS_OBRIGATORIAS.md](../governanca/TAGS_OBRIGATORIAS.md) |
| permissões mínimas da Genie (grupo `genie_pos_venda_leitores`) | `governanca/acesso_genie.py`, `governanca/acesso_genie.json` |
| nome real de base fora do Git | `governanca/apelidos.py verificar`, `specs/.local/origens.yml` |

### Como funciona

1. A auditoria lê o Unity Catalog pela API e grava o que tem e o que falta: descrição, tags e candidatas a dado
   pessoal.
2. A semântica aplica o plano de tags *a partir da auditoria gravada*, publica as Pages e as Wikis e marca o dado
   pessoal. Por isso a auditoria vem sempre antes (L138).
3. A conformidade (pilar 8) confere todo dia as regras de documentação (DOC01, DOC03 e outras) no workspace
   inteiro, legado incluído.

### Como aplicar

```bash
python3 governanca/auditar_metadados.py
```

```bash
python3 governanca/aplicar_semantica.py
```

```bash
python3 governanca/tags_obrigatorias.py inventario
```

```bash
python3 governanca/acesso_genie.py gerar
```

Na outra base, passe `--dominio <apelido>` aos scripts que aceitam a opção; os domínios ficam em
`governanca/dominios.py`. Aplicar as permissões (`acesso_genie.py aplicar`) muda o workspace e precisa do sim do dono.

### Como conferir

- `auditar_metadados.py` (API, sem cota): a tabela final mostra as principais com descrição e o dado pessoal sem tag.
- `acesso_genie.py conferir`.
- `tags_obrigatorias.py checar` (sem rede, no CI).

### Armadilhas

| Lição | O que acontece |
|---|---|
| L21, L31, L42 | recriar uma view apaga tags e Wiki; use `garantir_view` ou rode a semântica depois |
| L22 | tag de coluna de view não se grava por SQL; vai pela API de entity tag assignments |
| L45, L47 | governed tag sem lista de valores recusa qualquer valor, e um valor novo leva segundos para valer |
| L55 | dado pessoal marcado só nas camadas oficiais deixa o legado exposto |
| L133 | o Free Edition não cria grupo da conta: as permissões são repassadas aos membros |

Em 07/12, a heurística de dado pessoal deixou de marcar `nome` sozinho: as 5 colunas com esse nome são nomes de
recurso ou de KPI, e nome de pessoa vem sempre com prefixo.

### Critérios do medidor

| Nível | Critério |
|---|---|
| 1 | tabelas e visões principais descritas |
| 1 | dado pessoal marcado por tag |
| 2 | colunas principais descritas |
| 2 | Wikis publicadas |
| 2 | permissões mínimas da Genie geradas |
| 3 | as 4 tags obrigatórias em todo job e pipeline |
| 3 | DOC01 na meta no workspace inteiro |

---

## Pilar 2 · Modelo de dados e contratos

**Pergunta:** cada ativo tem chave, relação e uma promessa escrita que se confere todo dia?
**Práticas:** P05, P08, P42 e o contrato ODCS.
**Módulo do spec:** `modelo_dados` (T5.5, T7.5).

### O que existe

| Peça | Onde |
|---|---|
| modelo de entidade e relacionamento por base, com diagrama | [docs/modelo_dados/](modelo_dados/README.md), por `governanca/modelo_dados.py` (`CHAVES`, `RELACOES`) |
| chaves primárias com `RELY` só na gold; estrangeiras sem `RELY` (há órfãs de propósito) | `governanca/aplicar_rely.py`, decisão do dono |
| teste diário de unicidade das chaves | tarefa `chaves` da sonda; tabela `pos_venda.conformidade.chaves_unicas` |
| contrato ODCS v3.1.0 da estrela da gold: colunas, chave, relações, dado pessoal, dono, prazo e as regras que provam | `contratos/pos_venda_gold.odcs.yaml`, por `governanca/contratos.py`; conferido pela tarefa `contrato` da sonda |
| foto diária das colunas e mudança de layout | `governanca/schema_drift.py`; `pos_venda.conformidade.v_schema_drift`, tarefa `drift` da sonda |

### Como funciona

As chaves e as relações lógicas vivem em código, e o resto vem do Unity Catalog. O contrato junta três fontes:

- os metadados lidos do catálogo;
- a ontologia;
- o SLA da sustentação.

Todo dia a sonda testa as chaves, confere o contrato e tira a foto das colunas. Uma mudança de layout aparece no dia
seguinte, e as que vêm das camadas de fora ficam marcadas.

### Como aplicar e conferir

```bash
python3 governanca/modelo_dados.py gerar
```

```bash
python3 governanca/contratos.py ler
```

```bash
python3 governanca/contratos.py gerar
```

```bash
python3 governanca/contratos.py validar
```

```bash
python3 governanca/schema_drift.py conferir
```

`modelo_dados.py aplicar` e `schema_drift.py aplicar` gastam cota e precisam do sim do dono. Para uma base que já tem
modelo, `modelo_dados.py comparar_linhagem` compara o modelo declarado com a linhagem do Unity Catalog (P45).

### Armadilhas

| Lição | O que acontece |
|---|---|
| L72 | sem `RELY`, o plano da visão por trás da metric view lê todas as dimensões |
| L100 | chave primária declarada não é imposta; só o teste diário pega repetição |
| L111 | o atributo de hoje e o atributo do dia (SCD2, tipo 7) respondem perguntas diferentes |

### Critérios do medidor

| Nível | Critério |
|---|---|
| 1 | ativos da gold com chave declarada |
| 1 | contrato com dono e prazo |
| 2 | chaves e contrato conferidos na sonda |
| 3 | schema drift na sonda |

---

## Pilar 3 · Qualidade e completude

**Pergunta:** sabemos o que é dado certo, medimos todo dia e a completude se mede por coluna?
**Práticas:** P09, P10, P11, P12, P38, P41 e P51; backlog N56 e N57.
**Módulos do spec:** `regras` (T2.3, T4.8, T4.9) e `qualidade` (T0.4, T4A e T4B).

### O que existe

| Peça | Onde |
|---|---|
| barreira no pipeline: erro barra, aviso entra com ressalva | silver e quarentena da carga diária (`carga_diaria/gerar_carga.py`) |
| catálogo de regras com versão, vigência, motivo, origem e aprovação | `regras/catalogo/catalogo_regras.yml`, `pos_venda.regras` |
| triagem das falhas, questionário do negócio, retroalimentação | `v_falhas_regras`, `v_triagem_pendente`, [questionário](../regras/questionario/QUESTIONARIO_NEGOCIO.md) |
| DQX em duas trilhas: Studio como app (trilha B, pos_venda) e biblioteca num job (trilha A) | [dqx_studio/](../dqx_studio/README.md), [dqx_codigo/](../dqx_codigo/README.md) |
| nota diária (Data Quality Score) com severidade P0 a P3, veto da regra crítica e cobertura das dimensões | `regras/catalogo/gerar_catalogo.py`; `v_score_qualidade`, `v_score_dimensao` |
| visão central de todos os domínios: score, falhas, reconciliação, incidentes, qualidade por atributo de negócio, custo | `pos_venda.qualidade_central`, por `governanca/qualidade_central.py` |
| **completude por coluna crítica**: taxa de preenchimento por tabela, coluna e dia | `pos_venda.qualidade_central.v_completude` (lista `COMPLETUDE`) |
| monitor de anomalia (frescor e volume) na gold | Data Quality Monitoring; resultado em `system.data_quality_monitoring.table_results` (L140) |
| painel de qualidade | `dqx_studio/painel/gerar_painel.py` |

### Completude: as duas medidas

A completude se mede de dois jeitos, que se completam:

- **Por regra (no score):** a regra diz o que não pode faltar e quanto pode faltar (limite). Hoje são 4 das 15
  regras do pós-venda: `pendencia_id_nulo`, `baixa_sem_data_ou_valor_pago`, `email_ausente` e
  `forma_pagamento_ausente`.
- **Por coluna (`v_completude`):** a taxa de preenchimento de cada coluna crítica, todo dia, sem precisar de regra.
  São 60 colunas em 6 tabelas (7 da bronze entraram em 08/12 pela triagem das candidatas do DQProfiler): o evento da bronze e, na gold, as 2 fatos e as dimensões de cliente, apólice e
  produto. Valor vazio conta como não preenchido. Coluna condicional, como `data_baixa` e `valor_pago` (que só
  existem no evento de baixa), só conta nas linhas em que deveria existir.

A taxa por coluna mostra o que a regra não cobre. No último dia medido em 07/12, faltavam:

- 4.337 celulares e 3.587 e-mails na `dim_cliente`;
- 73 pendências sem `numero_apolice` na foto de 09/01/2027.

A causa ainda não foi medida. Uma coluna crítica com taxa estável abaixo de 100% vira candidata a regra nova, que
nasce com versão, vigência e o sim do dono (P41).

### Como aplicar e conferir

```bash
python3 regras/catalogo/gerar_catalogo.py gerar
```

```bash
python3 governanca/qualidade_central.py testar
```

```bash
python3 governanca/qualidade_central.py conferir
```

A `conferir` gasta cota e confere a central contra as fontes:

- falhas e score, domínio a domínio;
- reconciliação de bronze contra silver mais quarentena;
- incidentes;
- qualidade por atributo;
- custo contra o FinOps;
- completude contra a contagem direta.

Use `aplicar` só com o sim do dono. A escolha da trilha do DQX é da etapa 0 do [guia 06](06_GUIA_BASE_BRUTA.md).

### Armadilhas

| Lição | O que acontece |
|---|---|
| L17 | a nota da tabela no Studio só aparece depois do recálculo |
| L19 | o Lakebase do Studio desliga com a cota |
| L20 | execução extra aparece como semana nova no painel |
| L139 | parar o processo local não cancela a consulta no warehouse; prefira `LEFT ANTI JOIN` |
| L140 | o schema `system.data_quality_monitoring` só aparece depois da primeira varredura |

### Critérios do medidor

| Nível | Critério |
|---|---|
| 1 | regras com versão e vigência |
| 1 | completude por coluna |
| 2 | as 5 dimensões esperadas do score com regra (hoje falta tempestividade) |
| 3 | completude ligada ao score (N56) |
| 3 | completude dos pilotos contada no score (N57) |
| 3 | ao menos uma regra P0 declarada pelo dono |

---

## Pilar 4 · Métricas e KPIs

**Pergunta:** cada KPI tem ficha, dono e versão, e dá o mesmo número em todo consumidor?
**Práticas:** P18, P19 e P52.
**Módulo do spec:** `semantica` (T5.4).

### O que existe

| Peça | Onde |
|---|---|
| 4 metric views: `mv_carteira_em_aberto`, `mv_recuperacao`, `mv_safra_recuperacao`, `mv_qualidade_dados` | `pos_venda.ontologia`, por `governanca/gerar_ontologia_sql.py` |
| padrões: saldo semiaditivo (vale o último dia), mês anterior, acumulados, ranking | P19; a regra "nunca some saldos de dias diferentes" está nas decisões do AGENTS |
| 9 fichas de KPI com definição, fórmula, unidade, aditividade, contexto, dono, versão e consumidores | [FICHAS.md](../governanca/kpis/FICHAS.md), por `governanca/kpis.py` |
| paridade diária entre gold, metric view, painel, Power BI e Genie | `v_kpi_paridade`, `v_kpi_divergencias`, [PARIDADE.md](../governanca/kpis/PARIDADE.md); tarefa `kpis` da sonda |
| a pergunta da diretoria respondida da gold, com 12 conferências | [caso integrado](../governanca/caso_integrado/RESPOSTA.md) |

### Como funciona

A ficha é a definição; a metric view é o cálculo; os consumidores leem a metric view ou as visões `bi` agregadas a
partir dela (L67). Todo dia a sonda roda a consulta de cada consumidor e compara com a referência (a gold, ou a
metric view quando não há gold simples). Uma divergência fica em `v_kpi_divergencias`.

### Como aplicar e conferir

```bash
python3 governanca/gerar_ontologia_sql.py
```

```bash
python3 governanca/kpis.py gerar
```

```bash
python3 governanca/kpis.py testar
```

```bash
python3 governanca/kpis.py conferir
```

```bash
python3 governanca/caso_integrado.py conferir --gravar
```

As duas `conferir` gastam cota. KPI novo começa pela ficha em `kpis()`, depois a medida na metric view e só então o
consumidor.

### Armadilhas

| Lição | O que acontece |
|---|---|
| L31 | recriar metric view apaga tags e Wiki |
| L32 | campo sem descrição confunde a IA |
| L38 | mês incompleto distorce variação: compare só meses completos |
| L101, L104 | dimensão do Power BI fora da metric view e "30 dias antes" contado em fotos deram número diferente |

### Critérios do medidor

| Nível | Critério |
|---|---|
| 1 | metric views |
| 1 | fichas completas e com dono |
| 2 | paridade sem divergência |
| 2 | caso integrado fecha |
| 3 | paridade na sonda diária |

---

## Pilar 5 · Ontologia e semântica

**Pergunta:** as entidades se ligam sem identificador pessoal e a base está pronta para a ontologia?
**Práticas:** P17 e P25.
**Módulo do spec:** `semantica` (T5.3, T5.6).

### O que existe

| Peça | Onde |
|---|---|
| entidades (cliente, apólice, produto, corretor, ponto de venda, pendência, pagamento, evento de cobrança, posição da carteira), catálogo de entidades, relações e glossário | `pos_venda.ontologia`, por `governanca/ontologia.py` e `gerar_ontologia_sql.py` |
| ligação por `cliente_sk`, nunca por `cliente_id` | decisão do dono; o medidor confere que `cliente_id` só aparece em comentário |
| função certificada `curva_abc_corretores` | `pos_venda.ontologia`, nos 2 espaços Genie (L118) |
| prontidão da ontologia com histórico das notas | `governanca/ontologia_readiness/`, app `genie-ontology-readiness` |

### Como aplicar e conferir

```bash
python3 governanca/gerar_ontologia_sql.py
```

```bash
python3 governanca/ontologia_readiness/avaliar.py rodar
```

```bash
python3 governanca/ontologia_readiness/avaliar.py historico
```

A última nota gravada é 94,7 (Ontology-ready), de 26/11. Ela não reflete as visões criadas depois; reavalie antes
de comparar.

### Armadilhas

| Lição | O que acontece |
|---|---|
| L25 | Page atômica com seção "Como validar" gera as perguntas de avaliação |
| L37 | mudar o tipo de uma dimensão muda o comportamento da Genie |
| L96 | as tabelas de catálogo da ontologia acusaram frescor: são estáticas, e a regra precisou saber disso |

### Critérios do medidor

| Nível | Critério |
|---|---|
| 1 | entidades por chave substituta |
| 2 | prontidão 80 ou mais |
| 3 | prontidão 90 ou mais, com histórico |

---

## Pilar 6 · Painéis e BI

**Pergunta:** os painéis seguem a marca, estão publicados, têm dado e batem com os KPIs?
**Práticas:** P12, P22, P23 e P46.
**Módulo do spec:** `paineis` (T6.0, T6.3).

### O que existe

| Painel | Gerador |
|---|---|
| diretoria e analista (uma página por fato: carteira, recuperação, safras, qualidade) | `paineis_financeiros/gerar_paineis.py` |
| qualidade de dados | `dqx_studio/painel/gerar_painel.py` |
| sustentação | `sustentacao/gerar_sustentacao.py` |
| tuning | `tuning/tuning.py painel` |
| piloto C08: qualidade, crédito e sustentação | `dominios/piloto_credito/gerar_painel*.py`, `gerar_sustentacao.py --dominio` |
| painel a partir de um pedido em texto livre: HTML, app React e estúdio local | `paineis_html/painel_html.py` e `paineis_html/estudio.py` ([manual](../paineis_html/MANUAL.md)) |
| relatório do Power BI refeito em AI/BI, React ou HTML, a partir do link ou do arquivo (em teste) | `powerbi_migracao/migrar.py` ([README](../powerbi_migracao/README.md)) |
| Power BI lendo as visões `bi` agregadas das metric views | `paineis_financeiros/powerbi/gerar_powerbi.py`, [auditoria](../paineis_financeiros/powerbi/auditoria/README.md) |

Todas as cores vêm de `docs/marca/marca.json`. Ainda não há marca da empresa, e as cores do projeto não se chamam
marca.

### Como funciona: os 3 portões (P46)

1. **`checar`** (sem rede, no CI): estrutura, versões dos widgets, grade de 12 colunas, campos × encodings e boas
   práticas.
2. **`api`** (sem warehouse): está publicado, e o que está publicado é o que foi gerado. Com `--todos`, valida o
   workspace inteiro (44 painéis em 03/12).
3. **`conferir`** (warehouse, com o sim do dono): toda consulta roda e tem dado.

Só depois dos 3 portões o painel está pronto. A paridade dos KPIs (pilar 4) confere o número do painel e o do Power
BI.

### Como aplicar e conferir

Antes de qualquer coisa visual, leia a marca (seção "Como trabalhar" do AGENTS).

```bash
python3 governanca/paineis.py checar
```

```bash
python3 governanca/paineis.py api
```

```bash
python3 governanca/paineis.py conferir
```

### Armadilhas

| Lição | O que acontece |
|---|---|
| L39 | versão errada do widget quebra o painel; gere e confira por código |
| L66 | uma página por fato responde "cada fato para quem" |
| L68 | o projeto Power BI gerado sem Power BI na máquina se valida contra os esquemas oficiais |
| L97 | paleta nova de séries só entra depois do validador |
| L126, L128, L136 | painel trazido de fora e primeiro deploy do piloto: erros que só a publicação e a conferência pegam |

### Critérios do medidor

| Nível | Critério |
|---|---|
| 1 | painéis gerados por código, com a marca |
| 1 | Power BI gerado e auditado |
| 2 | `checar` sem erro |
| 2 | `api` sem erro |
| 3 | `conferir` sem erro |

Os relatórios dos portões cobrem os 5 painéis do pós-venda. Os 3 do piloto têm conferência própria no CHANGELOG.

---

## Pilar 7 · Genie e apps

**Pergunta:** a Genie acerta as perguntas de cada público e os apps cabem no limite, com dono e custo?
**Práticas:** P21, P24, P26 e P38; decisões de plataforma.
**Módulo do spec:** `genie` (T6.1, T6.2).

### Genie

| Peça | Onde |
|---|---|
| 2 espaços por público (`analista` e `diretor`), com instruções curtas, exemplos, funções certificadas e benchmarks | `governanca/genie.py` (`gerar`, `criar`), `governanca/genie/*.json` |
| avaliação contra gabarito SQL (29 de 30 na última gravada) | `genie.py avaliar` e `reavaliar`, `governanca/genie/avaliacao.json` |
| régua externa de boas práticas (12 itens) e triagem achado por achado | [TRIAGEM.md](../governanca/genie/scanner/TRIAGEM.md) |
| acesso pelo grupo `genie_pos_venda_leitores` (pilar 1) | `governanca/acesso_genie.py` |

Os comandos abaixo gastam cota. A triagem do scanner segue a L41/L71: aprovação sem dado de entrada conta como
"não avaliado".

```bash
python3 governanca/genie.py validar
```

```bash
python3 governanca/genie.py avaliar
```

### Apps

| App | Para quê | Estado |
|---|---|---|
| `dqx-studio` | regras e avaliação de qualidade (trilha B), com Lakebase `dqx-studio-db` | em uso, avalia às 06:30 |
| `genie-ontology-readiness` | nota de prontidão da ontologia (P25) | em uso; sem acesso aos catálogos `main` e `workspace` |
| `painel-carteira` | painel React que consulta com o acesso de quem abre; ocupa a terceira e última vaga desde 15/12 (o Genie Workbench continua adiado) | `paineis_html/painel_html.py appkit` |

Os limites do Free Edition são 3 apps, 1 projeto Lakebase e 1 warehouse (L03, L49). Todo app recebe as tags
obrigatórias (pilar 1) e entra no custo por funcionalidade (pilar 8). Quem não pode conceder privilégio no catálogo
a um app segue a trilha A do DQX, em código (P38, P43).

### Armadilhas

| Lição | O que acontece |
|---|---|
| L61 | função do Unity Catalog entra na Genie em `instructions.sql_functions` |
| L65 | data fixa nas instruções envelhece a cada carga |
| L73 | o scanner só conta descrições de coluna gravadas no espaço |
| L78 | as perguntas de novembro vieram todas pela API: o uso humano ainda não foi medido |
| L87 | a pergunta errada da reconferência mostrou onde a instrução estava ambígua |

### Critérios do medidor

| Nível | Critério |
|---|---|
| 1 | espaços por público |
| 1 | apps no limite |
| 2 | Genie com 90% de acerto ou mais |
| 2 | apps com as tags |
| 3 | scanner sem "Not Ready" (hoje 8 de 12 nos 2 espaços) |

---

## Pilar 8 · Operação: conformidade, custo e sustentação

**Pergunta:** sabemos se as regras continuam valendo, quanto custa e se a carga chega no prazo?
**Práticas:** P28, P30 a P37 e P40.
**Módulos do spec:** `operacao` (T7.1 a T7.3) e `sustentacao` (T8).

| Bloco | Onde | O que mede |
|---|---|---|
| conformidade | [conformidade/](../conformidade/README.md), `pos_venda.conformidade` | 27 regras com meta, origem e correção sobre todo ativo do workspace; pendências por squad e por catálogo |
| FinOps | [finops/](../finops/README.md), `pos_venda.finops` | custo no padrão FOCUS a preço de lista, por funcionalidade, squad e plataforma; uso de pessoas e de automação |
| custo da qualidade | `pos_venda.qualidade_central.v_custo` | custo dos jobs de qualidade por domínio e por mil linhas medidas |
| sustentação | [sustentacao/](../sustentacao/README.md), `pos_venda.sustentacao` | tempo por tarefa, linha de base, desvio, SLA e volume por execução |
| runbooks | [07_SUSTENTACAO.md](07_SUSTENTACAO.md) | o que fazer quando a cota acaba, o token vence, o app para ou a carga atrasa |

Os comandos abaixo gastam cota. Cada `conferir` grava a `conferencia.json` que o medidor lê.

```bash
python3 conformidade/gerar_conformidade.py conferir
```

```bash
python3 finops/gerar_finops.py conferir
```

```bash
python3 sustentacao/gerar_sustentacao.py conferir
```

### Critérios do medidor

| Nível | Critério |
|---|---|
| 1 | conformidade conferida |
| 2 | FinOps e sustentação conferidos |
| 3 | sonda em dia, toda regra com dado e SLA com alerta |

O nível 3 da operação não quer dizer zero pendência. As 340 pendências abertas da conformidade são o trabalho que
ela aponta, e a meta de cada regra fica no quadro dela.

---

## Aplicar o módulo em outra base

O módulo segue o [spec](../specs/aplicar-base-bruta/SPEC.md) e o [passo a passo](../specs/aplicar-base-bruta/PASSO_A_PASSO.md):

1. Rode o assessment dos módulos (P50) para ver o que a base já tem e o que falta.

   ```bash
   python3 governanca/modulos.py avaliar --pasta specs/<apelido>
   ```

2. Confira o acesso: no nível só código (N0), cada bloco tem um caminho próprio (P43).

   ```bash
   python3 governanca/cenario.py detectar
   ```

3. Siga a ordem do diagrama: catálogo e modelo, depois qualidade, ontologia e métricas, por último o consumo. Os
   módulos do spec que cobrem cada pilar estão no cabeçalho de cada seção.
4. Use o apelido (`origem_a`) em todo arquivo; o nome real nunca vai para o Git (R10).
5. Feche com o antes × depois (P49) e meça a maturidade. Os critérios do medidor leem as fontes do pós-venda; para
   outra base, aponte as fontes do domínio na lista `PILARES` ou crie uma lista por domínio. Isso fica no backlog
   como evolução do medidor.

## Papéis e decisões do dono

| Quem | Faz o quê neste módulo |
|---|---|
| dono do dado (`financeiro_pos_venda`) | aprova regra e versão, declara P0, responde ao questionário, decide máscara, acesso e agendas |
| time de dados | mantém os geradores, roda as conferências, faz a triagem dos achados e registra no CHANGELOG |
| plataforma | warehouse, cota, apps e tags de custo |
| consumidores (diretoria, analistas) | usam painéis e Genie; reportam divergência, que vira caso na paridade ou na triagem |

Os ritos com o cliente e o que cada público recebe estão no [manual do cliente](08_MANUAL_DO_CLIENTE.md) (P48).

## Lacunas e próximos passos

O quadro [MATURIDADE.md](../governanca/maturidade/MATURIDADE.md) diz, para cada pilar, o que falta para subir de
nível. Em 07/12, as lacunas eram estas:

| Lacuna | Pilar | Quem destrava |
|---|---|---|
| completude ligada ao score e triagem das 68 candidatas do DQProfiler (N56) | 3 | time de dados |
| completude dos pilotos fora do score (N57) | 3 | time de dados |
| nenhuma regra de tempestividade, uma das 5 dimensões esperadas do score | 3 | dono (o que é "chegou a tempo") |
| nenhuma regra P0 declarada | 3 | dono |
| 8 de 18 jobs e pipelines sem as 4 tags obrigatórias | 1 | dono dos jobs; os do `observabilidade-framework` só se leem |
| DOC01 em 78,7% no workspace inteiro (o legado puxa para baixo) | 1 | dono do legado |
| scanner da Genie em 8 de 12 nos 2 espaços | 7 | time de dados, com triagem |
| prontidão da ontologia sem reavaliação desde 26/11 | 5 | time de dados |
| causa das lacunas de preenchimento (por exemplo, 73 pendências sem apólice) | 3 | time de dados, medindo |

Depois de 07/12: a regra de tempestividade entrou em 08/12 (`baixa_informada_no_prazo`), e a regra P0 foi declarada
pelo dono em 09/12 (`baixa_sem_data_ou_valor_pago`); o pilar 3 chegou ao nível 3 no quadro.

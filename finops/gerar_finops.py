"""Visões de custo e uso (FinOps) no schema pos_venda.finops, com base FOCUS 1.5.

Grupos de visões:
- base FOCUS 1.5 (`focus_custo_uso`): o dataset Cost and Usage da especificação FinOps FOCUS, a partir de
  system.billing.usage e system.billing.list_prices, mais colunas `x_` do projeto (projeto, time, BRL, funcionalidade);
- custo por funcionalidade do Databricks, custo SQL por consulta e custo por projeto;
- uso: painéis, Genie (UI × API), consultas e jobs;
- time de plataforma e time de squad;
- boas práticas de custo (Well-Architected da Databricks, powerbi-analyzer, dbx-adoption-monitor);
- metric views `mv_finops_custo` e `mv_finops_uso` (uso da Genie e dos painéis, N12).

Origem: a base FOCUS adapta `focus/focus_query_1_4.sql` do repositório databricks-solutions/cloud-infra-costs
(commit 70905cf), escrita para a FOCUS 1.4; desde 09/12/2026 a base segue a FOCUS 1.5, que só acrescenta 4 colunas
condicionais, aqui NULL (finops/FOCUS_1_5.md). Diferenças: só `list_prices` (Free Edition), BilledCost = 0 enquanto não houver fatura (a
especificação exige o valor faturado), ResourceId da Genie = espaço, e as colunas `x_`. O custo por consulta segue
o rateio por tempo de execução de databricks-solutions/dbx-adoption-monitor (02_dbsql_cost_per_query.sql).

Não altera nada em `finops.observability` (decisão do dono): só lê o câmbio e o desconto de v_focus_price_config.

Uso:
    python3 finops/gerar_finops.py ativos     # atualiza ativos.json (nomes de painéis, espaços Genie, Lakebase, alertas)
    python3 finops/gerar_finops.py gerar      # escreve finops/finops.sql
    python3 finops/gerar_finops.py aplicar    # cria o schema e as visões (só recria a que mudou, com tags e Wiki)
    python3 finops/gerar_finops.py aplicar squad_custo_mensal   # só as visões nomeadas (sem recriar a metric view)
    python3 finops/gerar_finops.py materializar [dias]   # refaz os últimos dias da tabela do rateio do SQL (N106)
    python3 finops/gerar_finops.py conferir   # cada visão responde + totais batem com o faturamento
    python3 finops/gerar_finops.py conferir --sem-contagem   # só os totais (as visões já responderam na mesma rodada)
"""
import json
import pathlib
import re
import subprocess
import sys

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(RAIZ / "governanca"))
sys.path.insert(0, str(RAIZ / "carga_diaria"))
from sql_util import CotaEsgotada, executar  # noqa: E402
import views_preservadas as vp  # noqa: E402

S = "pos_venda.finops"
PERFIL = "dbx-workshop"
TABELA_RATEIO = "rateio_sql_consulta"   # rateio do SQL por consulta, gravado (N106, L148)
DIAS_RATEIO = 3      # dias refeitos a cada atualização: o billing chega com atraso
JANELA = 30          # dias das visões de boas práticas, top recursos e warehouses
# visão executiva e operacional (finops/PLANO_EXECUTIVO.md; limiares aprovados pelo dono em 12/12/2026, D2: rever em 2 semanas)
ANOM_FATOR, ANOM_MIN_USD = 1.5, 1      # dia anômalo: acima de 1,5 vez a média dos 7 dias anteriores e de US$ 1
FORECAST_HIST, FORECAST_DIAS = 90, 30  # forecast: histórico de 90 dias (o mês de outubro quase não teve custo), 30 dias à frente
FORECAST_MIN_DIAS = 20                 # série de funcionalidade só entra no forecast com custo em 20 dias ou mais do histórico
FORECAST_METODO = "ai_forecast"        # D3: ai_forecast; "tendencia_sql" é o plano B (média de 28 dias + tendência linear)
REG_BASE_DE, REG_BASE_ATE, REG_RECENTE = 8, 35, 7   # linha de base: 8 a 35 dias atrás; recente: últimos 7 dias
REG_MIN_BASE, REG_MIN_RECENTE = 5, 3   # execuções mínimas em cada período
REG_FATOR, REG_MIN_S = 1.5, 1          # regressão: p50 recente acima de 1,5 vez o da base e mais de 1 s mais lento
REG_ALERTA_RAZAO = 2                   # o alerta só avisa regressão do pos_venda com o p50 dobrado ou mais
ERROS_SEMANAS = 12                     # tendência de erros: 12 semanas

# ------------------------------------------------------------------------------------------------ atribuição
# Ordem: a primeira regra que casar vale. tipo_recurso: tag_projeto (custom_tags['project']), job, alerta (alerta SQL),
# pipeline, app, genie, painel, lakebase, endpoint, warehouse, servico, consulta (texto da consulta SQL). padrao: LIKE.
# tipo_time: squad, plataforma, compartilhado. O que não casar fica "não atribuído".
SQUAD_PV, PLATAFORMA, COMPART = "Squad pós-venda", "Plataforma · engenharia-dados", "Plataforma (compartilhado)"
REGRAS = [
    (10, "tag_projeto", "observabilidade-framework", "observabilidade-framework", PLATAFORMA, "plataforma"),
    (20, "job", "pos_venda%", "pos_venda", SQUAD_PV, "squad"),
    (21, "job", "dqx-studio%", "pos_venda", SQUAD_PV, "squad"),
    (22, "job", "%ligar_dqx_studio%", "pos_venda", SQUAD_PV, "squad"),
    (23, "job", "grant-lakebase-sp", "pos_venda", SQUAD_PV, "squad"),
    (24, "job", "%[Observabilidade]%", "observabilidade-framework", PLATAFORMA, "plataforma"),
    (25, "alerta", "%[Observabilidade]%", "observabilidade-framework", PLATAFORMA, "plataforma"),   # alertas SQL (L79)
    (30, "pipeline", "pos_venda%", "pos_venda", SQUAD_PV, "squad"),
    (31, "pipeline", "%dbx-agentic-psp%", "dbx-agentic-psp", "Squad dbx-agentic-psp", "squad"),
    (40, "app", "dqx-studio", "pos_venda", SQUAD_PV, "squad"),
    (41, "app", "genie-ontology-readiness", "pos_venda", SQUAD_PV, "squad"),
    (42, "app", "dr-silva%", "dr-silva", "Squad dr-silva", "squad"),
    (43, "app", "dbx-community-rj", "dbx-community-rj", "Squad dbx-community-rj", "squad"),
    (44, "app", "central-dado-hub", "central-dado-hub", "Squad central-dado-hub", "squad"),
    (50, "genie", "Pós-venda%", "pos_venda", SQUAD_PV, "squad"),
    (51, "genie", "DQX Studio%", "pos_venda", SQUAD_PV, "squad"),
    (52, "genie", "%Observabilidade%", "observabilidade-framework", PLATAFORMA, "plataforma"),
    (53, "genie", "%FOCUS%", "observabilidade-framework", PLATAFORMA, "plataforma"),
    (54, "genie", "DBX Agentic PSP%", "dbx-agentic-psp", "Squad dbx-agentic-psp", "squad"),
    (60, "painel", "pos_venda%", "pos_venda", SQUAD_PV, "squad"),
    (61, "painel", "%DQX Quality%", "pos_venda", SQUAD_PV, "squad"),
    (62, "painel", "%[Observabilidade]%", "observabilidade-framework", PLATAFORMA, "plataforma"),
    (63, "painel", "%FOCUS%", "observabilidade-framework", PLATAFORMA, "plataforma"),
    (64, "painel", "%Databricks %", "observabilidade-framework", PLATAFORMA, "plataforma"),
    (70, "lakebase", "dqx-studio%", "pos_venda", SQUAD_PV, "squad"),
    (80, "consulta", "pos_venda", "pos_venda", SQUAD_PV, "squad"),
    (81, "consulta", "finops", "observabilidade-framework", PLATAFORMA, "plataforma"),
    (82, "consulta", "system", "observabilidade-framework", PLATAFORMA, "plataforma"),   # monitoramento sobre tabelas de sistema
    (90, "warehouse", "%", "compartilhado", COMPART, "compartilhado"),
    (91, "endpoint", "%", "compartilhado", COMPART, "compartilhado"),
    (92, "servico", "%", "compartilhado", COMPART, "compartilhado"),
]

FUNCIONALIDADE = {
    "SQL": "SQL warehouse (DBSQL)", "JOBS": "Jobs (Lakeflow Jobs)", "DLT": "Pipelines declarativos (Lakeflow)",
    "GENIE": "Genie", "LAKEBASE": "Lakebase (Postgres)", "DATABASE": "Lakebase (Postgres)", "APPS": "Databricks Apps",
    "DEFAULT_STORAGE": "Armazenamento padrão", "PREDICTIVE_OPTIMIZATION": "Otimização preditiva",
    "NETWORKING": "Rede (egress e conectividade)", "MODEL_SERVING": "Model Serving", "AI_GATEWAY": "AI Gateway",
    "AI_FUNCTIONS": "AI Functions", "VECTOR_SEARCH": "Vector Search", "INTERACTIVE": "Computação interativa",
    "ALL_PURPOSE": "Cluster all-purpose", "NOTEBOOKS": "Notebooks serverless",
}
ENDPOINT = ("MODEL_SERVING", "AI_GATEWAY", "AI_FUNCTIONS", "VECTOR_SEARCH")


def lista_sql(itens):
    return ", ".join(f"'{i}'" for i in itens)


def q(s):
    return s.replace("'", "''")


# ------------------------------------------------------------------------------------------------ descrições
FOCUS_DESCR = {
    "AllocatedMethodId": "FOCUS 1.5 (condicional): método de alocação; não disponível nas tabelas de sistema (NULL).",
    "AllocatedMethodDetails": "FOCUS 1.5 (recomendada): detalhes da alocação; não disponível (NULL).",
    "AllocatedResourceId": "FOCUS 1.5 (condicional): recurso que recebeu a alocação; não disponível (NULL).",
    "AllocatedResourceName": "FOCUS 1.5 (condicional): nome do recurso que recebeu a alocação; não disponível (NULL).",
    "AllocatedServiceName": "FOCUS 1.5 (condicional, nova na 1.5): serviço que recebeu a alocação; NULL, porque não há alocação dividida (AllocatedMethodId é NULL).",
    "AllocatedTags": "FOCUS 1.5 (condicional): tags do recurso alocado; não disponível (NULL).",
    "AvailabilityZone": "FOCUS 1.5 (recomendada): zona de disponibilidade; não disponível (NULL).",
    "BilledCost": "FOCUS 1.5 (obrigatória): custo faturado, em BillingCurrency. 0 no Free Edition, que não emite fatura; a especificação exige o valor faturado, não estimado.",
    "BillingAccountId": "FOCUS 1.5 (obrigatória): conta Databricks (account_id).",
    "BillingAccountName": "FOCUS 1.5 (obrigatória): nome da conta; as tabelas de sistema não trazem, então repete o account_id.",
    "BillingAccountType": "FOCUS 1.5 (condicional): tipo da conta de cobrança; não disponível (NULL).",
    "BillingCurrency": "FOCUS 1.5 (obrigatória): moeda de cobrança (USD, a moeda dos preços de lista).",
    "BillingPeriodEnd": "FOCUS 1.5 (obrigatória): fim exclusivo do período de cobrança (primeiro dia do mês seguinte).",
    "BillingPeriodStart": "FOCUS 1.5 (obrigatória): início do período de cobrança (primeiro dia do mês).",
    "CapacityReservationId": "FOCUS 1.5 (condicional): reserva de capacidade; não se aplica (NULL).",
    "CapacityReservationStatus": "FOCUS 1.5 (condicional): situação da reserva de capacidade; não se aplica (NULL).",
    "ChargeCategory": "FOCUS 1.5 (obrigatória): categoria da cobrança; sempre Usage (consumo).",
    "ChargeClass": "FOCUS 1.5 (obrigatória, aceita nulo): Correction só para correções de período fechado; NULL aqui.",
    "ChargeDescription": "FOCUS 1.5 (obrigatória): descrição da cobrança (o SKU).",
    "ChargeFrequency": "FOCUS 1.5 (recomendada): frequência da cobrança; sempre Usage-Based.",
    "ChargePeriodEnd": "FOCUS 1.5 (obrigatória): fim da janela de consumo (usage_end_time).",
    "ChargePeriodStart": "FOCUS 1.5 (obrigatória): início da janela de consumo (usage_start_time).",
    "CommitmentDiscountCategory": "FOCUS 1.5 (condicional): categoria do desconto por compromisso; não disponível (NULL).",
    "CommitmentDiscountId": "FOCUS 1.5 (condicional): desconto por compromisso; não disponível (NULL).",
    "CommitmentDiscountName": "FOCUS 1.5 (condicional): nome do desconto por compromisso; não disponível (NULL).",
    "CommitmentDiscountQuantity": "FOCUS 1.5 (condicional): quantidade do compromisso; não disponível (NULL).",
    "CommitmentDiscountStatus": "FOCUS 1.5 (condicional): situação do compromisso; não disponível (NULL).",
    "CommitmentDiscountType": "FOCUS 1.5 (condicional): tipo do compromisso; não disponível (NULL).",
    "CommitmentDiscountUnit": "FOCUS 1.5 (condicional): unidade do compromisso; não disponível (NULL).",
    "CommitmentProgramEligibilityDetails": "FOCUS 1.5 (condicional): elegibilidade a programas de compromisso; não disponível (NULL).",
    "ConsumedQuantity": "FOCUS 1.5 (condicional): quantidade consumida, na ConsumedUnit (DBU, DSU, GB).",
    "ConsumedUnit": "FOCUS 1.5 (condicional): unidade consumida (DBU, DSU ou GB).",
    "ContractApplied": "FOCUS 1.5 (condicional): contrato aplicado; não disponível (NULL).",
    "ContractedCost": "FOCUS 1.5 (obrigatória): custo após desconto negociado = ListCost × (1 − desconto global da configuração).",
    "ContractedUnitPrice": "FOCUS 1.5 (condicional): preço unitário após desconto negociado, em USD.",
    "CredentialId": "FOCUS 1.5 (condicional, nova na 1.5): credencial usada no consumo; as tabelas de sistema não trazem (NULL).",
    "EffectiveCost": "FOCUS 1.5 (obrigatória): custo efetivo, com as promoções e os descontos da conta, de system.billing.cost (Beta). Registro que ainda não chegou lá usa o ContractedCost.",
    "HostProviderName": "FOCUS 1.5 (obrigatória): nuvem que hospeda o recurso (ex.: Amazon Web Services).",
    "InvoiceDetailId": "FOCUS 1.5 (condicional): item da fatura; não disponível (NULL).",
    "InvoiceId": "FOCUS 1.5 (condicional): fatura; não disponível (NULL).",
    "InvoiceIssuerName": "FOCUS 1.5 (obrigatória): emissor da fatura (Databricks).",
    "ListCost": "FOCUS 1.5 (obrigatória): custo a preço de lista em USD = quantidade × preço de lista vigente no consumo. É a medida usada nas visões de custo.",
    "ListUnitPrice": "FOCUS 1.5 (condicional): preço de lista unitário em USD (system.billing.list_prices); NULL quando o SKU não tem preço (ex.: GENIE_FREE_USAGE).",
    "PricingCategory": "FOCUS 1.5 (condicional): categoria de preço; Standard.",
    "PricingCurrency": "FOCUS 1.5 (condicional): moeda do preço (USD).",
    "PricingCurrencyContractedUnitPrice": "FOCUS 1.5 (condicional): preço contratado na moeda do preço.",
    "PricingCurrencyEffectiveCost": "FOCUS 1.5 (condicional): custo efetivo na moeda do preço.",
    "PricingCurrencyListUnitPrice": "FOCUS 1.5 (condicional): preço de lista na moeda do preço.",
    "PricingQuantity": "FOCUS 1.5 (obrigatória): quantidade precificada (igual à consumida).",
    "PricingUnit": "FOCUS 1.5 (obrigatória): unidade de preço (DBU, DSU ou GB).",
    "PrincipalId": "FOCUS 1.5 (condicional, nova na 1.5): o principal que executou o consumo (identity_metadata.run_as: e-mail da pessoa ou id do service principal), por decisão do dono em 09/12 (C34). Igual a x_ExecutadoPor; NULL quando o billing não traz quem rodou.",
    "RegionId": "FOCUS 1.5 (condicional): região do metastore.",
    "RegionName": "FOCUS 1.5 (condicional): nome da região do metastore.",
    "RequesterDetails": "FOCUS 1.5 (condicional, nova na 1.5): array JSON com a entrada Principal (Type User com Email, ou Type Service Principal); nunca nula quando PrincipalId tem valor, e NULL quando PrincipalId e CredentialId são NULL.",
    "ResourceId": "FOCUS 1.5 (condicional): recurso que gerou o consumo (job, pipeline, warehouse, app, espaço Genie, projeto Lakebase, endpoint) ou o produto.",
    "ResourceName": "FOCUS 1.5 (condicional): nome do recurso; cai no id quando o nome não existe.",
    "ResourceType": "FOCUS 1.5 (condicional): tipo do recurso (Job, SQL Warehouse, Application, Genie Agent...).",
    "ServiceCategory": "FOCUS 1.5 (obrigatória): categoria do serviço, nos valores da especificação (Analytics, Databases, Storage...).",
    "ServiceName": "FOCUS 1.5 (obrigatória): serviço Databricks (billing_origin_product).",
    "ServiceProviderName": "FOCUS 1.5 (obrigatória): provedor do serviço (Databricks).",
    "ServiceSubcategory": "FOCUS 1.5 (recomendada): subcategoria do serviço.",
    "SkuId": "FOCUS 1.5 (condicional): SKU.",
    "SkuMeter": "FOCUS 1.5 (condicional): medidor do SKU (usage_type).",
    "SkuPriceDetails": "FOCUS 1.5 (condicional): características do produto (product_features) em JSON, com prefixo x_.",
    "SkuPriceId": "FOCUS 1.5 (condicional): identificador do preço (o SKU).",
    "SubAccountId": "FOCUS 1.5 (condicional): workspace.",
    "SubAccountName": "FOCUS 1.5 (condicional): nome do workspace.",
    "SubAccountType": "FOCUS 1.5 (condicional): tipo da subconta (Workspace).",
    "Tags": "FOCUS 1.5 (condicional): tags do consumo (custom_tags).",
    "x_DataUso": "Coluna própria: dia do consumo (usage_date).",
    "x_Funcionalidade": "Coluna própria: funcionalidade do Databricks em português (SQL warehouse, Jobs, Genie, Lakebase...).",
    "x_Serverless": "Coluna própria: verdadeiro quando o consumo é serverless (product_features.is_serverless).",
    "x_Photon": "Coluna própria: verdadeiro quando usou Photon (product_features.is_photon).",
    "x_TipoRecurso": "Coluna própria: tipo usado na atribuição (job, pipeline, app, genie, lakebase, endpoint, warehouse, servico).",
    "x_Recurso": "Coluna própria: nome do recurso usado na atribuição.",
    "x_Projeto": "Coluna própria: projeto dono do custo, pela tag project ou pelas regras de finops/gerar_finops.py.",
    "x_Time": "Coluna própria: time dono do custo.",
    "x_TipoTime": "Coluna própria: squad, plataforma, compartilhado ou não atribuído.",
    "x_OrigemAtribuicao": "Coluna própria: como o custo foi atribuído (tag, regra, compartilhado ou sem regra).",
    "x_CanalGenie": "Coluna própria: canal da Genie (UI = pessoas, API = automação e avaliações).",
    "x_ExecucaoJob": "Coluna própria: execução do job (job_run_id).",
    "x_ExecutadoPor": "Coluna própria: identidade que executou o consumo (identity_metadata.run_as).",
    "x_CambioUsdBrl": "Coluna própria: câmbio USD→BRL da configuração (finops.observability.v_focus_price_config).",
    "x_CustoListaBRL": "Coluna própria: ListCost convertido para reais pelo câmbio da configuração.",
    "x_CustoEfetivoBRL": "Coluna própria: EffectiveCost convertido para reais.",
    "x_Plano": "Coluna própria: plano do workspace (Free Edition).",
    "x_SemPreco": "Coluna própria: verdadeiro quando o SKU não tem preço de lista (uso gratuito, ex.: GENIE_FREE_USAGE).",
}

D = {   # descrições das colunas das demais visões (mesmo nome, mesma descrição)
    "moeda_cobranca": "Moeda dos preços de lista (USD).", "cambio_usd_brl": "Câmbio USD→BRL usado nas colunas em reais.",
    "data_cambio": "Data do câmbio.", "desconto_global_pct": "Desconto negociado global, em %, aplicado ao ContractedCost.",
    "modo_preco": "Modo de preço da configuração (LIST = preço de lista).", "plano": "Plano do workspace.",
    "faturado": "Verdadeiro quando há fatura a reconciliar; falso no Free Edition (BilledCost = 0).",
    "origem_config": "De onde vêm o câmbio e o desconto.",
    "ordem": "Prioridade da regra (a menor vence).", "tipo_recurso": "Tipo de recurso a que a regra se aplica.",
    "padrao": "Padrão LIKE comparado com o nome do recurso.", "projeto": "Projeto dono do custo ou do uso.",
    "time": "Time dono do custo ou do uso.", "tipo_time": "squad, plataforma, compartilhado ou não atribuído.",
    "tipo": "Tipo do ativo (painel, genie, lakebase).", "id": "Identificador do ativo.", "nome": "Nome do ativo como aparece no workspace.",
    "mes": "Primeiro dia do mês.", "dia": "Dia a que se referem as métricas da linha.", "hora": "Hora de início, truncada na hora cheia.",
    "categoria_focus": "ServiceCategory da FOCUS.", "subcategoria_focus": "ServiceSubcategory da FOCUS.",
    "produto": "Produto Databricks (billing_origin_product).", "funcionalidade": "Funcionalidade do Databricks em português.",
    "serverless": "Verdadeiro quando serverless.", "unidade": "Unidade de consumo (DBU, DSU, GB).",
    "quantidade": "Quantidade consumida na unidade.", "custo_lista_usd": "Custo a preço de lista, em USD (FOCUS ListCost).",
    "custo_lista_brl": "Custo a preço de lista, em reais.", "custo_efetivo_usd": "Custo efetivo, em USD (FOCUS EffectiveCost).",
    "custo_ativo_usd": "Parte do custo de lista em que o warehouse trabalhou na consulta, em USD, de system.billing.attributed_cost (Beta). 0: a consulta não gerou trabalho. NULL: o Databricks ainda não publicou a hora, ou ela é anterior a 18/11/2026.",
    "custo_parado_usd": "Resto do custo de lista: o warehouse ligado, esperando, em USD (custo_lista_usd − custo_ativo_usd). NULL quando o custo ativo é NULL.",
    "custo_faturado_usd": "Custo faturado, em USD (FOCUS BilledCost; 0 no Free Edition).",
    "pct_do_mes": "Participação no custo de lista do mês, em %.", "recursos": "Recursos distintos com consumo.",
    "warehouse_id": "Identificador do SQL warehouse.", "statement_id": "Consulta (statement_id do query.history); NULL na linha de warehouse ocioso.",
    "origem": "De onde veio a consulta (Painel AI/BI, Genie, Alerta SQL, Job, Pipeline, CLI/SDK, App, Power BI, Outro) ou 'Warehouse ocioso'.",
    "situacao": "Situação de execução da consulta.", "duracao_s": "Duração total da consulta, em segundos.",
    "fila_s": "Espera por capacidade e por computação, em segundos.", "peso_ms": "Tempo de trabalho usado no rateio do custo da hora, em ms.",
    "origem_atribuicao": "Como o custo chegou ao projeto (direta, rateio por consulta, compartilhado, tag, regra, sem regra).",
    "dias_com_custo": "Dias com custo no período.",
    "painel_id": "Identificador do painel AI/BI.", "painel": "Nome do painel.", "views_publicado": "Aberturas da versão publicada.",
    "views_rascunho": "Aberturas da versão de edição (rascunho).", "consultas_painel": "Consultas executadas pelo painel.",
    "usuarios": "Usuários distintos.", "espaco_id": "Identificador do espaço Genie.", "espaco": "Nome do espaço Genie.",
    "canal": "Canal: UI (pessoas) ou API (automação e avaliações).", "perguntas": "Perguntas enviadas à Genie.",
    "leituras_resposta": "Leituras de resposta (polling da API ou abertura na UI).", "aberturas": "Aberturas do espaço.",
    "dbus": "DBUs consumidos.", "execucoes": "Número de execuções no período da linha.", "falhas": "Execuções com falha.",
    "taxa_falha_pct": "Execuções com falha sobre o total, em %.", "duracao_p50_s": "Mediana da duração, em segundos.",
    "duracao_p95_s": "Percentil 95 da duração, em segundos.", "fila_media_s": "Espera média na fila, em segundos.",
    "pct_com_fila": "Consultas que esperaram mais de 1 s, em %.", "gb_lidos": "Gigabytes lidos.",
    "job_id": "Identificador do job no workspace.", "job": "Nome do job no workspace.", "sucessos": "Execuções com sucesso.",
    "duracao_media_min": "Duração média da execução, em minutos.", "custo_falhas_usd": "Custo a preço de lista das execuções com falha, em USD.",
    "custo_por_execucao_usd": "Custo de lista médio por execução, em USD.",
    "media_7d_usd": "Média do custo de lista dos 7 dias anteriores, em USD.", "variacao_vs_media_pct": "Variação sobre a média dos 7 dias anteriores, em %.",
    "anomalia": "Verdadeiro quando o dia passa de 1,5 vez a média dos 7 dias anteriores e de US$ 1.",
    "pct_do_total": "Participação no total do período, em %.", "posicao": "Posição no ranking por custo.",
    "recurso": "Nome do recurso.", "warehouse": "Nome do warehouse.", "tipo_warehouse": "Tipo do warehouse.",
    "tamanho": "Tamanho do warehouse.", "min_clusters": "Clusters mínimos.", "max_clusters": "Clusters máximos.",
    "auto_stop_min": "Minutos sem uso até desligar.", "consultas_30d": "Consultas nos últimos 30 dias.",
    "custo_30d_usd": "Custo de lista nos últimos 30 dias, em USD.", "ocioso_pct": "Parte do custo em horas sem consulta, em %.",
    "fila_p95_s": "Percentil 95 da espera na fila, em segundos.",
    "custo_mes_anterior_usd": "Custo de lista do mês anterior, em USD.", "variacao_mensal_pct": "Variação sobre o mês anterior, em %.",
    "pct_do_projeto": "Participação no custo do projeto no mês, em %.",
    "indicador": "Indicador de custo unitário ou de uso.", "custo_unitario_usd": "Custo de lista por unidade, em USD.",
    "valor": "Valor do indicador.",
    "codigo": "Código da prática (WAF CO-xx-yy, powerbi-analyzer SS-xxx, FOCUS ou dbx-adoption-monitor).",
    "pratica": "Nome da boa prática de custo avaliada.", "fonte": "De onde vem a prática.", "publico": "Para quem é a prática (plataforma ou squad).",
    "metrica": "O que é medido.", "meta": "Meta da prática.", "leitura": "Como ler o resultado.",
    "recomendacao": "O que fazer quando não atende.",
}


def cols(*nomes, extra=None):
    extra = extra or {}
    return [(n, extra.get(n) or FOCUS_DESCR.get(n) or D[n]) for n in nomes]


def cols_rateio():
    return cols("hora", "warehouse_id", "statement_id", "origem", "projeto", "time", "tipo_time", "situacao", "duracao_s", "fila_s", "peso_ms", "gb_lidos",
                        "custo_lista_usd", "custo_efetivo_usd", "custo_lista_brl", "custo_ativo_usd", "custo_parado_usd", "executado_por")
COMENTARIO_TABELA_RATEIO = ("Custo do SQL warehouse rateado por consulta, gravado (N106, L148): o mesmo cálculo da visão "
                            "custo_sql_por_consulta_calc, refeito nos últimos dias por gerar_finops.py materializar e pelo job "
                            "pos_venda_finops_rateio_sql. As visões do FinOps leem esta tabela pela custo_sql_por_consulta.")


# ------------------------------------------------------------------------------------------------ visões
def ativos():
    try:
        return json.loads((AQUI / "ativos.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        sys.exit("rode antes: python3 finops/gerar_finops.py ativos")


def rateio_sql(desde=None):
    """Rateio do custo do SQL warehouse por consulta (o padrão do dbx-adoption-monitor). Com `desde` (expressão SQL de
    data), lê só as horas e as consultas a partir dela: o rateio é por hora e warehouse, então cada hora sai inteira e
    igual ao cálculo completo. É a consulta da tabela rateio_sql_consulta (N106, L148) e da visão _calc."""
    f_horas = f" AND ChargePeriodStart >= {desde}" if desde else ""
    f_consultas = f" AND h.start_time >= {desde}" if desde else ""
    # o ativo não passa do custo da consulta: o Databricks mede a consulta inteira, e aqui ela cabe na hora em que começou
    ativo = "CASE WHEN x.hora >= cob.ini AND x.hora < cob.fim THEN least(coalesce(atv.ativo, 0), x.custo_lista_usd) END"
    return f"""WITH atv AS (
  SELECT usage_metadata.sql.statement_id AS statement_id, sum(active_usage_list_cost) AS ativo FROM system.billing.attributed_cost
  WHERE usage_metadata.sql.statement_id IS NOT NULL GROUP BY ALL),
cob AS (   -- horas que o Databricks já publicou; a primeira fica fora, porque começa no meio
  SELECT date_trunc('HOUR', min(start_time)) + INTERVAL 1 HOUR AS ini, date_trunc('HOUR', max(end_time)) AS fim FROM system.billing.attributed_cost),
horas AS (
  SELECT ResourceId AS warehouse_id, date_trunc('HOUR', ChargePeriodStart) AS hora,
    sum(ListCost) AS custo_lista_usd, sum(EffectiveCost) AS custo_efetivo_usd, sum(x_CustoListaBRL) AS custo_lista_brl
  FROM {S}.focus_custo_uso WHERE x_TipoRecurso = 'warehouse'{f_horas} GROUP BY ALL),
jobs AS (
  SELECT job_id, max_by(name, ts) AS name FROM (
    SELECT job_id, name, change_time AS ts FROM system.lakeflow.jobs
    UNION ALL
    SELECT usage_metadata.job_id, usage_metadata.job_name, usage_end_time FROM system.billing.usage
    WHERE usage_metadata.job_id IS NOT NULL AND usage_metadata.job_name IS NOT NULL) GROUP BY job_id),
pipelines AS (SELECT pipeline_id, name FROM system.lakeflow.pipelines QUALIFY row_number() OVER (PARTITION BY pipeline_id ORDER BY change_time DESC) = 1),
c0 AS (
  SELECT h.*, ga.nome AS nome_genie, pa.nome AS nome_painel, al.nome AS nome_alerta, j.name AS nome_job, p.name AS nome_pipeline,
    CASE
      WHEN lower(h.statement_text) LIKE '%pos_venda.finops.%' THEN 'finops'
      WHEN lower(h.statement_text) LIKE '%pos_venda.%' THEN 'pos_venda'
      WHEN lower(h.statement_text) LIKE '%finops.%' THEN 'finops'
      WHEN lower(h.statement_text) LIKE '%system.%' THEN 'system'
      ELSE 'outro' END AS marca_texto
  FROM system.query.history h
  LEFT JOIN {S}.config_ativos ga ON ga.tipo = 'genie' AND ga.id = h.query_source.genie_space_id
  LEFT JOIN {S}.config_ativos pa ON pa.tipo = 'painel' AND pa.id = h.query_source.dashboard_id
  LEFT JOIN {S}.config_ativos al ON al.tipo = 'alerta' AND al.id = h.query_source.alert_id
  LEFT JOIN jobs j ON j.job_id = h.query_source.job_info.job_id
  LEFT JOIN pipelines p ON p.pipeline_id = h.query_source.pipeline_info.pipeline_id
  WHERE h.compute.warehouse_id IS NOT NULL{f_consultas}),
c AS (
  SELECT h.statement_id, h.compute.warehouse_id AS warehouse_id, date_trunc('HOUR', h.start_time) AS hora, h.execution_status AS situacao,
    h.executed_by AS executado_por,
    h.total_duration_ms / 1000.0 AS duracao_s,
    (coalesce(h.waiting_at_capacity_duration_ms, 0) + coalesce(h.waiting_for_compute_duration_ms, 0)) / 1000.0 AS fila_s,
    greatest(coalesce(h.total_task_duration_ms, 0) + coalesce(h.result_fetch_duration_ms, 0) + coalesce(h.compilation_duration_ms, 0), 1) AS peso_ms,
    coalesce(h.read_bytes, 0) / 1e9 AS gb_lidos,
    CASE
      WHEN h.query_source.genie_space_id IS NOT NULL THEN 'Genie'
      WHEN h.query_source.dashboard_id IS NOT NULL OR h.query_source.legacy_dashboard_id IS NOT NULL THEN 'Painel AI/BI'
      WHEN h.query_source.alert_id IS NOT NULL THEN 'Alerta SQL'
      WHEN h.query_source.job_info.job_id IS NOT NULL THEN 'Job'
      WHEN h.query_source.pipeline_info.pipeline_id IS NOT NULL THEN 'Pipeline'
      WHEN h.client_application ILIKE '%power bi%' THEN 'Power BI'
      WHEN h.client_application IN ('Databricks CLI', 'Databricks SQL Connector for Python') THEN 'CLI/SDK'
      WHEN h.client_application ILIKE '%genie-ontology-readiness%' THEN 'App'
      WHEN h.client_application ILIKE '%catalog explorer%' THEN 'Catalog Explorer'
      ELSE 'Outro' END AS origem,
    -- a origem com nome conhecido decide; sem nome (painel fora da foto, alerta novo), decide o texto da consulta
    CASE
      WHEN h.nome_genie IS NOT NULL THEN 'genie'
      WHEN h.nome_painel IS NOT NULL THEN 'painel'
      WHEN h.nome_alerta IS NOT NULL THEN 'alerta'
      WHEN h.nome_job IS NOT NULL THEN 'job'
      WHEN h.nome_pipeline IS NOT NULL THEN 'pipeline'
      ELSE 'consulta' END AS tipo_recurso,
    coalesce(h.nome_genie, h.nome_painel, h.nome_alerta, h.nome_job, h.nome_pipeline, h.marca_texto) AS recurso
  FROM c0 h),
ca AS (
  SELECT c.*, g.projeto, g.time, g.tipo_time FROM c
  LEFT JOIN {S}.config_atribuicao g ON g.tipo_recurso = c.tipo_recurso AND c.recurso LIKE g.padrao
  QUALIFY row_number() OVER (PARTITION BY c.statement_id ORDER BY g.ordem) = 1),
x AS (
SELECT ca.hora, ca.warehouse_id, ca.statement_id, ca.origem,
  coalesce(ca.projeto, 'não atribuído') AS projeto, coalesce(ca.time, 'Não atribuído') AS time, coalesce(ca.tipo_time, 'não atribuído') AS tipo_time,
  ca.situacao, ca.duracao_s, ca.fila_s, ca.peso_ms, ca.gb_lidos,
  coalesce(hr.custo_lista_usd * ca.peso_ms / sum(ca.peso_ms) OVER (PARTITION BY ca.warehouse_id, ca.hora), 0) AS custo_lista_usd,
  coalesce(hr.custo_efetivo_usd * ca.peso_ms / sum(ca.peso_ms) OVER (PARTITION BY ca.warehouse_id, ca.hora), 0) AS custo_efetivo_usd,
  coalesce(hr.custo_lista_brl * ca.peso_ms / sum(ca.peso_ms) OVER (PARTITION BY ca.warehouse_id, ca.hora), 0) AS custo_lista_brl,
  ca.executado_por
FROM ca LEFT JOIN horas hr ON hr.warehouse_id = ca.warehouse_id AND hr.hora = ca.hora
UNION ALL
SELECT hr.hora, hr.warehouse_id, CAST(NULL AS STRING), 'Warehouse ocioso', 'compartilhado', '{COMPART}', 'compartilhado',
  CAST(NULL AS STRING), CAST(NULL AS DOUBLE), CAST(NULL AS DOUBLE), CAST(NULL AS BIGINT), CAST(NULL AS DOUBLE),
  hr.custo_lista_usd, hr.custo_efetivo_usd, hr.custo_lista_brl, CAST(NULL AS STRING)
FROM horas hr LEFT ANTI JOIN (SELECT DISTINCT warehouse_id, hora FROM c) t ON t.warehouse_id = hr.warehouse_id AND t.hora = hr.hora)
SELECT x.hora, x.warehouse_id, x.statement_id, x.origem, x.projeto, x.time, x.tipo_time, x.situacao, x.duracao_s, x.fila_s, x.peso_ms, x.gb_lidos,
  x.custo_lista_usd, x.custo_efetivo_usd, x.custo_lista_brl,
  {ativo} AS custo_ativo_usd, x.custo_lista_usd - {ativo} AS custo_parado_usd, x.executado_por
FROM x CROSS JOIN cob LEFT JOIN atv ON atv.statement_id = x.statement_id"""


def visoes():
    A = ativos()
    func = " ".join(f"WHEN '{k}' THEN '{v}'" for k, v in FUNCIONALIDADE.items())
    regras = ",\n  ".join(f"({o}, '{t}', '{q(p)}', '{q(pr)}', '{q(ti)}', '{tt}')" for o, t, p, pr, ti, tt in REGRAS)
    linhas_ativos = [("painel", i, n) for i, n in A["paineis"].items()] + [("genie", i, n) for i, n in A["genie"].items()] + \
                    [("lakebase", i, n) for i, n in A["lakebase"].items()] + [("alerta", i, n) for i, n in A.get("alertas", {}).items()]
    vals_ativos = ",\n  ".join(f"('{t}', '{i}', '{q(n)}')" for t, i, n in linhas_ativos)
    V = []

    V.append(("config_custo", "Parâmetros de custo do FinOps: moeda, câmbio, desconto e plano. Lê finops.observability.v_focus_price_config (só leitura).",
              cols("moeda_cobranca", "cambio_usd_brl", "data_cambio", "desconto_global_pct", "modo_preco", "plano", "faturado", "origem_config"),
              """SELECT 'USD' AS moeda_cobranca,
  CAST(coalesce(c.usd_to_brl_rate, 5.50) AS DECIMAL(10,4)) AS cambio_usd_brl,
  c.fx_rate_date AS data_cambio,
  CAST(coalesce(c.global_discount_pct, 0) AS DECIMAL(10,4)) AS desconto_global_pct,
  coalesce(c.default_price_mode, 'LIST') AS modo_preco,
  'Free Edition' AS plano,
  false AS faturado,
  'finops.observability.v_focus_price_config (somente leitura)' AS origem_config
FROM (SELECT 1 AS um) d
LEFT JOIN (SELECT * FROM finops.observability.v_focus_price_config ORDER BY fx_rate_date DESC LIMIT 1) c ON true"""))

    V.append(("config_atribuicao", "Regras de atribuição de custo e uso a projeto e time (editar em finops/gerar_finops.py, lista REGRAS). A primeira regra que casar vale.",
              cols("ordem", "tipo_recurso", "padrao", "projeto", "time", "tipo_time"),
              f"""SELECT * FROM VALUES
  {regras}
AS r(ordem, tipo_recurso, padrao, projeto, time, tipo_time)"""))

    V.append(("config_ativos", f"Nomes de painéis, espaços Genie, projetos Lakebase e alertas SQL (foto da API em {A['gerado_em']}, por `gerar_finops.py ativos`).",
              cols("tipo", "id", "nome"),
              f"""SELECT * FROM VALUES
  {vals_ativos}
AS a(tipo, id, nome)"""))

    focus_sql = f"""WITH cfg AS (SELECT * FROM {S}.config_custo),
precos AS (
  SELECT sku_name, usage_unit, cloud, price_start_time,
         coalesce(price_end_time, TIMESTAMP '2999-12-31') AS price_end_time,
         CAST(pricing.default AS DECIMAL(30, 15)) AS preco
  FROM system.billing.list_prices WHERE currency_code = 'USD'),
-- custo já com as promoções e os descontos da conta, pelo próprio Databricks (Beta); registro sem par usa a nossa conta
ce AS (
  -- 15 casas dos dois lados do coalesce: com tipos diferentes, ele cortava em 6 e a soma saía do valor do Databricks
  SELECT related_usage_record_id AS record_id, CAST(sum(effective_cost) AS DECIMAL(30, 15)) AS efetivo FROM system.billing.cost
  WHERE currency_code = 'USD' GROUP BY ALL),
pipelines AS (
  SELECT pipeline_id, name FROM system.lakeflow.pipelines
  QUALIFY row_number() OVER (PARTITION BY pipeline_id ORDER BY change_time DESC) = 1),
warehouses AS (
  SELECT warehouse_id, warehouse_name FROM system.compute.warehouses
  QUALIFY row_number() OVER (PARTITION BY warehouse_id ORDER BY change_time DESC) = 1),
u AS (
  SELECT u.record_id, u.account_id, u.workspace_id, w.workspace_name, u.sku_name, u.cloud,
    u.usage_start_time, u.usage_end_time, u.usage_date, u.usage_quantity, u.usage_unit, u.usage_type,
    u.custom_tags, u.billing_origin_product, u.product_features,
    u.usage_metadata.job_id AS job_id, u.usage_metadata.job_name AS job_name, u.usage_metadata.job_run_id AS job_run_id,
    u.usage_metadata.dlt_pipeline_id AS dlt_pipeline_id, u.usage_metadata.warehouse_id AS warehouse_id,
    u.usage_metadata.app_id AS app_id, u.usage_metadata.app_name AS app_name,
    u.usage_metadata.endpoint_id AS endpoint_id, u.usage_metadata.endpoint_name AS endpoint_name,
    u.usage_metadata.project_id AS lakebase_project_id, u.usage_metadata.database_instance_id AS database_instance_id,
    u.usage_metadata.genie.agent_id AS genie_space_id, u.usage_metadata.genie.channel AS genie_canal,
    u.usage_metadata.cluster_id AS cluster_id, u.usage_metadata.notebook_id AS notebook_id,
    u.identity_metadata.run_as AS run_as,
    p.preco, pl.name AS pipeline_name, wh.warehouse_name
  FROM system.billing.usage u
  LEFT JOIN precos p ON u.sku_name = p.sku_name AND u.usage_unit = p.usage_unit AND u.cloud = p.cloud
    AND u.usage_end_time > p.price_start_time AND u.usage_end_time <= p.price_end_time
  LEFT JOIN system.access.workspaces_latest w ON u.account_id = w.account_id AND u.workspace_id = w.workspace_id
  LEFT JOIN pipelines pl ON u.usage_metadata.dlt_pipeline_id = pl.pipeline_id
  LEFT JOIN warehouses wh ON u.usage_metadata.warehouse_id = wh.warehouse_id),
r AS (
  SELECT u.*,
    CASE
      WHEN billing_origin_product = 'JOBS' THEN 'job'
      WHEN billing_origin_product = 'DLT' THEN 'pipeline'
      WHEN billing_origin_product = 'APPS' THEN 'app'
      WHEN billing_origin_product = 'GENIE' THEN 'genie'
      WHEN billing_origin_product IN ('LAKEBASE', 'DATABASE') THEN 'lakebase'
      WHEN billing_origin_product IN ({lista_sql(ENDPOINT)}) THEN 'endpoint'
      WHEN billing_origin_product = 'SQL' AND warehouse_id IS NOT NULL THEN 'warehouse'
      ELSE 'servico' END AS tipo_recurso,
    CASE
      WHEN billing_origin_product = 'JOBS' THEN coalesce(job_name, job_id)
      WHEN billing_origin_product = 'DLT' THEN coalesce(pipeline_name, dlt_pipeline_id)
      WHEN billing_origin_product = 'APPS' THEN coalesce(app_name, app_id)
      WHEN billing_origin_product = 'GENIE' THEN coalesce(ga.nome, genie_space_id, 'Genie (sem espaço)')
      WHEN billing_origin_product IN ('LAKEBASE', 'DATABASE') THEN coalesce(la.nome, lakebase_project_id, database_instance_id)
      WHEN billing_origin_product IN ({lista_sql(ENDPOINT)}) THEN coalesce(endpoint_name, endpoint_id)
      WHEN billing_origin_product = 'SQL' THEN coalesce(warehouse_name, warehouse_id)
      ELSE billing_origin_product END AS recurso,
    custom_tags['project'] AS tag_projeto, custom_tags['team'] AS tag_time
  FROM u
  LEFT JOIN {S}.config_ativos ga ON ga.tipo = 'genie' AND ga.id = u.genie_space_id
  LEFT JOIN {S}.config_ativos la ON la.tipo = 'lakebase' AND la.id = u.lakebase_project_id),
a AS (
  SELECT r.record_id, g.projeto, g.time, g.tipo_time,
    CASE WHEN g.tipo_recurso = 'tag_projeto' THEN 'tag' WHEN g.tipo_time = 'compartilhado' THEN 'compartilhado' ELSE 'regra' END AS origem
  FROM r JOIN {S}.config_atribuicao g
    ON (g.tipo_recurso = 'tag_projeto' AND r.tag_projeto LIKE g.padrao)
    OR (g.tipo_recurso = r.tipo_recurso AND r.recurso LIKE g.padrao)
  QUALIFY row_number() OVER (PARTITION BY r.record_id ORDER BY g.ordem) = 1)
SELECT
  CAST(NULL AS STRING) AS AllocatedMethodId,
  CAST(NULL AS STRING) AS AllocatedMethodDetails,
  CAST(NULL AS STRING) AS AllocatedResourceId,
  CAST(NULL AS STRING) AS AllocatedResourceName,
  CAST(NULL AS STRING) AS AllocatedServiceName,
  CAST(NULL AS STRING) AS AllocatedTags,
  CAST(NULL AS STRING) AS AvailabilityZone,
  CAST(CASE WHEN cfg.faturado THEN coalesce(ce.efetivo, CAST(coalesce(r.usage_quantity * r.preco, 0) * (1 - cfg.desconto_global_pct / 100) AS DECIMAL(30, 15))) ELSE 0 END AS DECIMAL(30, 15)) AS BilledCost,
  r.account_id AS BillingAccountId,
  r.account_id AS BillingAccountName,
  CAST(NULL AS STRING) AS BillingAccountType,
  cfg.moeda_cobranca AS BillingCurrency,
  CAST(date_trunc('MONTH', r.usage_date) + INTERVAL 1 MONTH AS TIMESTAMP) AS BillingPeriodEnd,
  CAST(date_trunc('MONTH', r.usage_date) AS TIMESTAMP) AS BillingPeriodStart,
  CAST(NULL AS STRING) AS CapacityReservationId,
  CAST(NULL AS STRING) AS CapacityReservationStatus,
  'Usage' AS ChargeCategory,
  CAST(NULL AS STRING) AS ChargeClass,
  r.sku_name AS ChargeDescription,
  'Usage-Based' AS ChargeFrequency,
  r.usage_end_time AS ChargePeriodEnd,
  r.usage_start_time AS ChargePeriodStart,
  CAST(NULL AS STRING) AS CommitmentDiscountCategory,
  CAST(NULL AS STRING) AS CommitmentDiscountId,
  CAST(NULL AS STRING) AS CommitmentDiscountName,
  CAST(NULL AS DECIMAL(30, 15)) AS CommitmentDiscountQuantity,
  CAST(NULL AS STRING) AS CommitmentDiscountStatus,
  CAST(NULL AS STRING) AS CommitmentDiscountType,
  CAST(NULL AS STRING) AS CommitmentDiscountUnit,
  CAST(NULL AS STRING) AS CommitmentProgramEligibilityDetails,
  CAST(r.usage_quantity AS DECIMAL(30, 15)) AS ConsumedQuantity,
  r.usage_unit AS ConsumedUnit,
  CAST(NULL AS STRING) AS ContractApplied,
  CAST(coalesce(r.usage_quantity * r.preco, 0) * (1 - cfg.desconto_global_pct / 100) AS DECIMAL(30, 15)) AS ContractedCost,
  CAST(r.preco * (1 - cfg.desconto_global_pct / 100) AS DECIMAL(30, 15)) AS ContractedUnitPrice,
  CAST(NULL AS STRING) AS CredentialId,
  CAST(coalesce(ce.efetivo, CAST(coalesce(r.usage_quantity * r.preco, 0) * (1 - cfg.desconto_global_pct / 100) AS DECIMAL(30, 15))) AS DECIMAL(30, 15)) AS EffectiveCost,
  CASE r.cloud WHEN 'AWS' THEN 'Amazon Web Services' WHEN 'AZURE' THEN 'Microsoft Azure' WHEN 'GCP' THEN 'Google Cloud Platform' ELSE r.cloud END AS HostProviderName,
  CAST(NULL AS STRING) AS InvoiceDetailId,
  CAST(NULL AS STRING) AS InvoiceId,
  'Databricks' AS InvoiceIssuerName,
  CAST(coalesce(r.usage_quantity * r.preco, 0) AS DECIMAL(30, 15)) AS ListCost,
  CAST(r.preco AS DECIMAL(30, 15)) AS ListUnitPrice,
  'Standard' AS PricingCategory,
  cfg.moeda_cobranca AS PricingCurrency,
  CAST(r.preco * (1 - cfg.desconto_global_pct / 100) AS DECIMAL(30, 15)) AS PricingCurrencyContractedUnitPrice,
  CAST(coalesce(ce.efetivo, CAST(coalesce(r.usage_quantity * r.preco, 0) * (1 - cfg.desconto_global_pct / 100) AS DECIMAL(30, 15))) AS DECIMAL(30, 15)) AS PricingCurrencyEffectiveCost,
  CAST(r.preco AS DECIMAL(30, 15)) AS PricingCurrencyListUnitPrice,
  CAST(r.usage_quantity AS DECIMAL(30, 15)) AS PricingQuantity,
  r.usage_unit AS PricingUnit,
  r.run_as AS PrincipalId,
  split(current_metastore(), ':')[1] AS RegionId,
  split(current_metastore(), ':')[1] AS RegionName,
  CASE WHEN r.run_as IS NOT NULL THEN to_json(array(named_struct('key', 'Principal', 'value',
    CASE WHEN r.run_as LIKE '%@%' THEN named_struct('Type', 'User', 'Email', r.run_as)
         ELSE named_struct('Type', 'Service Principal', 'Email', CAST(NULL AS STRING)) END))) END AS RequesterDetails,
  CASE
    WHEN r.billing_origin_product = 'JOBS' THEN coalesce(r.job_id, r.billing_origin_product)
    WHEN r.billing_origin_product = 'DLT' THEN coalesce(r.dlt_pipeline_id, r.billing_origin_product)
    WHEN r.billing_origin_product = 'SQL' AND r.sku_name LIKE '%JOBS_SERVERLESS%' THEN coalesce(r.dlt_pipeline_id, r.billing_origin_product)
    WHEN r.billing_origin_product = 'SQL' THEN coalesce(r.warehouse_id, r.billing_origin_product)
    WHEN r.billing_origin_product = 'APPS' THEN coalesce(r.app_id, r.billing_origin_product)
    WHEN r.billing_origin_product = 'GENIE' THEN coalesce(r.genie_space_id, r.billing_origin_product)
    WHEN r.billing_origin_product IN ('LAKEBASE', 'DATABASE') THEN coalesce(r.lakebase_project_id, r.database_instance_id, r.billing_origin_product)
    WHEN r.billing_origin_product IN ({lista_sql(ENDPOINT)}) THEN coalesce(r.endpoint_id, r.endpoint_name, r.billing_origin_product)
    WHEN r.billing_origin_product IN ('INTERACTIVE', 'NOTEBOOKS') THEN coalesce(r.notebook_id, r.billing_origin_product)
    WHEN r.billing_origin_product = 'ALL_PURPOSE' THEN coalesce(r.cluster_id, r.billing_origin_product)
    ELSE r.billing_origin_product END AS ResourceId,
  r.recurso AS ResourceName,
  CASE r.billing_origin_product
    WHEN 'JOBS' THEN 'Job' WHEN 'DLT' THEN 'Spark Declarative Pipeline' WHEN 'SQL' THEN 'SQL Warehouse'
    WHEN 'APPS' THEN 'Application' WHEN 'GENIE' THEN 'Genie Agent' WHEN 'LAKEBASE' THEN 'Database Project'
    WHEN 'DATABASE' THEN 'Database Instance' WHEN 'MODEL_SERVING' THEN 'Model Serving Endpoint' WHEN 'AI_GATEWAY' THEN 'AI Gateway'
    WHEN 'AI_FUNCTIONS' THEN 'AI Function' WHEN 'VECTOR_SEARCH' THEN 'Vector Search Endpoint' WHEN 'DEFAULT_STORAGE' THEN 'Storage'
    WHEN 'PREDICTIVE_OPTIMIZATION' THEN 'Predictive Optimization' WHEN 'NETWORKING' THEN 'Networking'
    WHEN 'ALL_PURPOSE' THEN 'Cluster' WHEN 'INTERACTIVE' THEN 'Compute' WHEN 'NOTEBOOKS' THEN 'Notebook'
    ELSE coalesce(r.billing_origin_product, 'Other') END AS ResourceType,
  CASE
    WHEN r.billing_origin_product IN ('ALL_PURPOSE', 'INTERACTIVE', 'NOTEBOOKS', 'SHARED_SERVERLESS_COMPUTE') THEN 'Compute'
    WHEN r.billing_origin_product IN ('JOBS', 'DLT') THEN 'Analytics'
    WHEN r.billing_origin_product IN ('MODEL_SERVING', 'VECTOR_SEARCH', 'FOUNDATION_MODEL_TRAINING', 'AGENT_EVALUATION', 'AI_GATEWAY',
                                      'AI_FUNCTIONS', 'AGENT_BRICKS', 'AI_RUNTIME', 'SUPERVISOR_AGENT', 'GENIE', 'FEATURE_STORE') THEN 'AI and Machine Learning'
    WHEN r.billing_origin_product IN ('DEFAULT_STORAGE') THEN 'Storage'
    WHEN r.billing_origin_product IN ('DATABASE', 'LAKEBASE', 'ONLINE_TABLES', 'SQL', 'LAKEHOUSE_REAL_TIME') THEN 'Databases'
    WHEN r.billing_origin_product IN ('LAKEHOUSE_MONITORING', 'DATA_QUALITY_MONITORING', 'PREDICTIVE_OPTIMIZATION', 'CLEAN_ROOM',
                                      'DATA_SHARING', 'DISASTER_RECOVERY') THEN 'Management and Governance'
    WHEN r.billing_origin_product IN ('FINE_GRAINED_ACCESS_CONTROL', 'DATA_CLASSIFICATION') THEN 'Security'
    WHEN r.billing_origin_product IN ('NETWORKING') THEN 'Networking'
    WHEN r.billing_origin_product IN ('LAKEFLOW_CONNECT') THEN 'Integration'
    WHEN r.billing_origin_product IN ('BASE_ENVIRONMENTS') THEN 'Developer Tools'
    WHEN r.billing_origin_product IN ('APPS') THEN 'Web'
    ELSE 'Other' END AS ServiceCategory,
  r.billing_origin_product AS ServiceName,
  'Databricks' AS ServiceProviderName,
  CASE
    WHEN r.billing_origin_product IN ('JOBS', 'DLT') THEN 'Data Processing'
    WHEN r.billing_origin_product IN ('MODEL_SERVING', 'AI_GATEWAY', 'AI_FUNCTIONS') THEN 'AI Platforms'
    WHEN r.billing_origin_product IN ('GENIE', 'AGENT_BRICKS', 'SUPERVISOR_AGENT', 'AI_RUNTIME', 'FOUNDATION_MODEL_TRAINING') THEN 'Generative AI'
    WHEN r.billing_origin_product = 'DEFAULT_STORAGE' THEN 'Object Storage'
    WHEN r.billing_origin_product IN ('SQL', 'LAKEHOUSE_REAL_TIME') THEN 'Data Warehouses'
    WHEN r.billing_origin_product IN ('DATABASE', 'LAKEBASE', 'ONLINE_TABLES') THEN 'Relational Databases'
    WHEN r.billing_origin_product = 'PREDICTIVE_OPTIMIZATION' THEN 'Cost Management'
    WHEN r.billing_origin_product = 'NETWORKING' THEN 'Network Connectivity'
    WHEN r.billing_origin_product = 'APPS' THEN 'Application Platforms'
    WHEN r.billing_origin_product IN ('ALL_PURPOSE') THEN 'Virtual Machines'
    WHEN r.billing_origin_product IN ('INTERACTIVE', 'NOTEBOOKS', 'SHARED_SERVERLESS_COMPUTE') THEN 'Serverless Compute'
    ELSE 'Other (Other)' END AS ServiceSubcategory,
  r.sku_name AS SkuId,
  r.usage_type AS SkuMeter,
  to_json(map_from_entries(filter(transform(map_entries(from_json(to_json(r.product_features), 'map<string, string>')),
    e -> named_struct('key', concat('x_', e.key), 'value', e.value)), kv -> kv.value IS NOT NULL))) AS SkuPriceDetails,
  r.sku_name AS SkuPriceId,
  r.workspace_id AS SubAccountId,
  r.workspace_name AS SubAccountName,
  'Workspace' AS SubAccountType,
  r.custom_tags AS Tags,
  r.usage_date AS x_DataUso,
  CASE r.billing_origin_product {func} ELSE initcap(replace(r.billing_origin_product, '_', ' ')) END AS x_Funcionalidade,
  coalesce(r.product_features.is_serverless, false) AS x_Serverless,
  coalesce(r.product_features.is_photon, false) AS x_Photon,
  r.tipo_recurso AS x_TipoRecurso,
  r.recurso AS x_Recurso,
  coalesce(a.projeto, r.tag_projeto, 'não atribuído') AS x_Projeto,
  coalesce(a.time, r.tag_time, 'Não atribuído') AS x_Time,
  coalesce(a.tipo_time, CASE WHEN r.tag_projeto IS NOT NULL THEN 'squad' END, 'não atribuído') AS x_TipoTime,
  coalesce(a.origem, CASE WHEN r.tag_projeto IS NOT NULL THEN 'tag' END, 'sem regra') AS x_OrigemAtribuicao,
  CASE r.genie_canal WHEN 'UI' THEN 'UI (pessoas)' WHEN 'API' THEN 'API (automação)' ELSE r.genie_canal END AS x_CanalGenie,
  r.job_run_id AS x_ExecucaoJob,
  r.run_as AS x_ExecutadoPor,
  cfg.cambio_usd_brl AS x_CambioUsdBrl,
  CAST(coalesce(r.usage_quantity * r.preco, 0) * cfg.cambio_usd_brl AS DECIMAL(30, 6)) AS x_CustoListaBRL,
  CAST(coalesce(ce.efetivo, CAST(coalesce(r.usage_quantity * r.preco, 0) * (1 - cfg.desconto_global_pct / 100) AS DECIMAL(30, 15))) * cfg.cambio_usd_brl AS DECIMAL(30, 6)) AS x_CustoEfetivoBRL,
  cfg.plano AS x_Plano,
  r.preco IS NULL AS x_SemPreco
FROM r
CROSS JOIN cfg
LEFT JOIN a ON a.record_id = r.record_id
LEFT JOIN ce ON ce.record_id = r.record_id"""
    colunas_focus = list(FOCUS_DESCR)
    V.append(("focus_custo_uso", "Dataset FOCUS 1.5 Cost and Usage do workspace (system.billing.usage × list_prices), com colunas x_ de funcionalidade, projeto, time e reais. Base de todas as visões de custo. Adaptado de databricks-solutions/cloud-infra-costs.",
              cols(*colunas_focus), focus_sql))

    COLS_RATEIO = cols_rateio()
    V.append(("custo_sql_por_consulta_calc", "Rateio do SQL warehouse por consulta calculado na hora, sobre o system.query.history inteiro (leitura de minutos, L148). Usado para gravar e conferir a tabela rateio_sql_consulta; as outras visões leem a tabela, pela custo_sql_por_consulta.",
              COLS_RATEIO, rateio_sql()))
    V.append(("custo_sql_por_consulta", "Custo do SQL warehouse rateado por consulta: o custo de cada hora é dividido pelas consultas da hora, na proporção do tempo de trabalho (padrão do dbx-adoption-monitor). Horas sem consulta ficam como 'Warehouse ocioso'. Lê a tabela rateio_sql_consulta, atualizada todo dia (N106).",
              COLS_RATEIO, f"SELECT {', '.join(c for c, _ in COLS_RATEIO)} FROM {S}.{TABELA_RATEIO}"))

    V.append(("custo_por_funcionalidade", "Custo por funcionalidade do Databricks por mês, com a categoria FOCUS, serverless e a participação no mês.",
              cols("mes", "categoria_focus", "subcategoria_focus", "produto", "funcionalidade", "serverless", "unidade", "quantidade",
                   "custo_lista_usd", "custo_lista_brl", "custo_efetivo_usd", "custo_faturado_usd", "pct_do_mes", "recursos"),
              f"""SELECT CAST(BillingPeriodStart AS DATE) AS mes, ServiceCategory AS categoria_focus, ServiceSubcategory AS subcategoria_focus,
  ServiceName AS produto, x_Funcionalidade AS funcionalidade, x_Serverless AS serverless, PricingUnit AS unidade,
  sum(ConsumedQuantity) AS quantidade, sum(ListCost) AS custo_lista_usd, sum(x_CustoListaBRL) AS custo_lista_brl,
  sum(EffectiveCost) AS custo_efetivo_usd, sum(BilledCost) AS custo_faturado_usd,
  round(100 * sum(ListCost) / nullif(sum(sum(ListCost)) OVER (PARTITION BY CAST(BillingPeriodStart AS DATE)), 0), 2) AS pct_do_mes,
  count(DISTINCT ResourceId) AS recursos
FROM {S}.focus_custo_uso GROUP BY ALL"""))

    V.append(("custo_por_projeto_diario", "Custo por dia, projeto, time e funcionalidade. O SQL warehouse entra rateado por consulta; o resto vem direto da base FOCUS. A soma bate com focus_custo_uso.",
              cols("dia", "projeto", "time", "tipo_time", "funcionalidade", "origem_atribuicao", "custo_lista_usd", "custo_efetivo_usd", "custo_lista_brl"),
              f"""SELECT x_DataUso AS dia, x_Projeto AS projeto, x_Time AS time, x_TipoTime AS tipo_time, x_Funcionalidade AS funcionalidade,
  x_OrigemAtribuicao AS origem_atribuicao, sum(ListCost) AS custo_lista_usd, sum(EffectiveCost) AS custo_efetivo_usd, sum(x_CustoListaBRL) AS custo_lista_brl
FROM {S}.focus_custo_uso WHERE x_TipoRecurso <> 'warehouse' GROUP BY ALL
UNION ALL
SELECT CAST(hora AS DATE), projeto, time, tipo_time, '{FUNCIONALIDADE['SQL']}',
  CASE WHEN statement_id IS NULL THEN 'compartilhado' ELSE 'rateio por consulta' END,
  sum(custo_lista_usd), sum(custo_efetivo_usd), sum(custo_lista_brl)
FROM {S}.custo_sql_por_consulta GROUP BY ALL"""))

    # ---------------------------------------------------------------------------------------------- uso
    V.append(("uso_paineis_diario", "Uso dos painéis AI/BI por dia (system.access.audit): aberturas da versão publicada e do rascunho, consultas e usuários distintos. Padrão do dbx-adoption-monitor.",
              cols("dia", "painel_id", "painel", "projeto", "time", "tipo_time", "views_publicado", "views_rascunho", "consultas_painel", "usuarios"),
              f"""WITH e AS (
  SELECT event_date AS dia, request_params.dashboard_id AS painel_id,
    count_if(action_name = 'getPublishedDashboard') AS views_publicado,
    count_if(action_name = 'getDashboard') AS views_rascunho,
    count_if(action_name = 'executeQuery') AS consultas_painel,
    count(DISTINCT user_identity.email) AS usuarios
  FROM system.access.audit
  WHERE service_name = 'dashboards' AND action_name IN ('getPublishedDashboard', 'getDashboard', 'executeQuery')
    AND request_params.dashboard_id IS NOT NULL
  GROUP BY ALL),
n AS (SELECT e.*, coalesce(a.nome, e.painel_id) AS painel FROM e LEFT JOIN {S}.config_ativos a ON a.tipo = 'painel' AND a.id = e.painel_id),
t AS (
  SELECT n.*, g.projeto, g.time, g.tipo_time FROM n
  LEFT JOIN {S}.config_atribuicao g ON g.tipo_recurso = 'painel' AND n.painel LIKE g.padrao
  QUALIFY row_number() OVER (PARTITION BY n.dia, n.painel_id ORDER BY g.ordem) = 1)
SELECT dia, painel_id, painel, coalesce(projeto, 'não atribuído') AS projeto, coalesce(time, 'Não atribuído') AS time,
  coalesce(tipo_time, 'não atribuído') AS tipo_time, views_publicado, views_rascunho, consultas_painel, usuarios
FROM t"""))

    V.append(("uso_genie_diario", "Uso da Genie por dia, espaço e canal: perguntas, leituras, aberturas e usuários (audit) com os DBUs e o custo (base FOCUS). Separa pessoas (UI) de automação e avaliações (API), como recomenda o dbx-adoption-monitor.",
              cols("dia", "espaco_id", "espaco", "projeto", "time", "tipo_time", "canal", "perguntas", "leituras_resposta", "aberturas", "usuarios",
                   "dbus", "custo_lista_usd"),
              f"""WITH ev AS (
  SELECT event_date AS dia, request_params.space_id AS espaco_id,
    CASE WHEN user_agent ILIKE '%mozilla%' THEN 'UI (pessoas)' ELSE 'API (automação)' END AS canal,
    count_if(action_name IN ('genieStartConversationMessage', 'genieCreateConversationMessage')) AS perguntas,
    count_if(action_name = 'genieGetConversationMessage') AS leituras_resposta,
    count_if(action_name IN ('getSpace', 'genieGetSpace')) AS aberturas,
    count(DISTINCT user_identity.email) AS usuarios
  FROM system.access.audit
  WHERE service_name = 'aibiGenie' AND request_params.space_id IS NOT NULL
  GROUP BY ALL),
co AS (
  SELECT x_DataUso AS dia, ResourceId AS espaco_id, x_CanalGenie AS canal, sum(ConsumedQuantity) AS dbus, sum(ListCost) AS custo_lista_usd
  FROM {S}.focus_custo_uso WHERE x_TipoRecurso = 'genie' AND ResourceId <> 'GENIE' GROUP BY ALL),
j AS (
  SELECT coalesce(ev.dia, co.dia) AS dia, coalesce(ev.espaco_id, co.espaco_id) AS espaco_id, coalesce(ev.canal, co.canal) AS canal,
    coalesce(ev.perguntas, 0) AS perguntas, coalesce(ev.leituras_resposta, 0) AS leituras_resposta, coalesce(ev.aberturas, 0) AS aberturas,
    coalesce(ev.usuarios, 0) AS usuarios, coalesce(co.dbus, 0) AS dbus, coalesce(co.custo_lista_usd, 0) AS custo_lista_usd
  FROM ev FULL OUTER JOIN co ON ev.dia = co.dia AND ev.espaco_id = co.espaco_id AND ev.canal = co.canal),
n AS (SELECT j.*, coalesce(a.nome, j.espaco_id) AS espaco FROM j LEFT JOIN {S}.config_ativos a ON a.tipo = 'genie' AND a.id = j.espaco_id),
t AS (
  SELECT n.*, g.projeto, g.time, g.tipo_time FROM n
  LEFT JOIN {S}.config_atribuicao g ON g.tipo_recurso = 'genie' AND n.espaco LIKE g.padrao
  QUALIFY row_number() OVER (PARTITION BY n.dia, n.espaco_id, n.canal ORDER BY g.ordem) = 1)
SELECT dia, espaco_id, espaco, coalesce(projeto, 'não atribuído') AS projeto, coalesce(time, 'Não atribuído') AS time,
  coalesce(tipo_time, 'não atribuído') AS tipo_time, canal, perguntas, leituras_resposta, aberturas, usuarios, dbus, custo_lista_usd
FROM t"""))

    V.append(("uso_consultas_diario", "Consultas SQL por dia, origem e projeto: execuções, falhas, duração, fila e custo rateado (a partir de custo_sql_por_consulta).",
              cols("dia", "origem", "projeto", "time", "tipo_time", "execucoes", "falhas", "duracao_p50_s", "duracao_p95_s", "fila_media_s",
                   "pct_com_fila", "gb_lidos", "custo_lista_usd", "custo_ativo_usd", "custo_parado_usd"),
              f"""SELECT CAST(hora AS DATE) AS dia, origem, projeto, time, tipo_time,
  count(*) AS execucoes, count_if(situacao = 'FAILED') AS falhas,
  round(percentile_approx(duracao_s, 0.5), 2) AS duracao_p50_s, round(percentile_approx(duracao_s, 0.95), 2) AS duracao_p95_s,
  round(avg(fila_s), 2) AS fila_media_s, round(100 * avg(CASE WHEN fila_s > 1 THEN 1 ELSE 0 END), 2) AS pct_com_fila,
  round(sum(gb_lidos), 3) AS gb_lidos, sum(custo_lista_usd) AS custo_lista_usd,
  sum(custo_ativo_usd) AS custo_ativo_usd, sum(custo_parado_usd) AS custo_parado_usd
FROM {S}.custo_sql_por_consulta WHERE statement_id IS NOT NULL GROUP BY ALL"""))

    V.append(("uso_jobs_diario", "Execuções de job por dia: sucessos, falhas, duração e custo (system.lakeflow.job_run_timeline × base FOCUS), com o custo das execuções com falha.",
              cols("dia", "job_id", "job", "projeto", "time", "tipo_time", "execucoes", "sucessos", "falhas", "duracao_media_min",
                   "custo_lista_usd", "custo_falhas_usd", "custo_por_execucao_usd"),
              f"""WITH execs AS (
  SELECT job_id, run_id, min(period_start_time) AS inicio, max(period_end_time) AS fim,
    max_by(result_state, period_end_time) AS resultado
  FROM system.lakeflow.job_run_timeline GROUP BY job_id, run_id),
jobs AS (SELECT job_id, name FROM system.lakeflow.jobs QUALIFY row_number() OVER (PARTITION BY job_id ORDER BY change_time DESC) = 1),
custo AS (SELECT x_ExecucaoJob AS run_id, sum(ListCost) AS custo_lista_usd FROM {S}.focus_custo_uso WHERE x_TipoRecurso = 'job' AND x_ExecucaoJob IS NOT NULL GROUP BY ALL),
e AS (
  SELECT CAST(x.inicio AS DATE) AS dia, x.job_id, x.run_id, coalesce(j.name, x.job_id) AS job, x.resultado,
    (unix_timestamp(x.fim) - unix_timestamp(x.inicio)) / 60.0 AS minutos, coalesce(c.custo_lista_usd, 0) AS custo
  FROM execs x LEFT JOIN jobs j ON j.job_id = x.job_id LEFT JOIN custo c ON c.run_id = x.run_id),
t AS (
  SELECT e.*, g.projeto, g.time, g.tipo_time FROM e
  LEFT JOIN {S}.config_atribuicao g ON g.tipo_recurso = 'job' AND e.job LIKE g.padrao
  QUALIFY row_number() OVER (PARTITION BY e.job_id, e.run_id ORDER BY g.ordem) = 1)
SELECT dia, job_id, job, coalesce(projeto, 'não atribuído') AS projeto, coalesce(time, 'Não atribuído') AS time,
  coalesce(tipo_time, 'não atribuído') AS tipo_time,
  count(*) AS execucoes, count_if(resultado = 'SUCCEEDED') AS sucessos,
  count_if(resultado IN ('FAILED', 'ERROR', 'TIMED_OUT', 'INTERNAL_ERROR')) AS falhas,
  round(avg(minutos), 2) AS duracao_media_min, sum(custo) AS custo_lista_usd,
  sum(CASE WHEN resultado IN ('FAILED', 'ERROR', 'TIMED_OUT', 'INTERNAL_ERROR') THEN custo ELSE 0 END) AS custo_falhas_usd,
  sum(custo) / count(*) AS custo_por_execucao_usd
FROM t GROUP BY ALL"""))

    # ---------------------------------------------------------------------------------------------- plataforma
    V.append(("plataforma_custo_diario", "Time de plataforma: custo diário por funcionalidade, com a média dos 7 dias anteriores e a marcação de anomalia.",
              cols("dia", "funcionalidade", "custo_lista_usd", "custo_lista_brl", "media_7d_usd", "variacao_vs_media_pct", "anomalia"),
              f"""WITH d AS (
  SELECT x_DataUso AS dia, x_Funcionalidade AS funcionalidade, sum(ListCost) AS custo_lista_usd, sum(x_CustoListaBRL) AS custo_lista_brl
  FROM {S}.focus_custo_uso GROUP BY ALL),
m AS (
  SELECT d.*, avg(custo_lista_usd) OVER (PARTITION BY funcionalidade ORDER BY dia ROWS BETWEEN 7 PRECEDING AND 1 PRECEDING) AS media_7d_usd
  FROM d)
SELECT dia, funcionalidade, custo_lista_usd, custo_lista_brl, media_7d_usd,
  round(100 * (custo_lista_usd - media_7d_usd) / nullif(media_7d_usd, 0), 1) AS variacao_vs_media_pct,
  coalesce(custo_lista_usd > 1.5 * media_7d_usd AND custo_lista_usd > 1, false) AS anomalia
FROM m"""))

    V.append(("plataforma_atribuicao_mensal", "Time de plataforma: quanto do custo de cada mês tem dono (tag, regra), é compartilhado ou não tem regra. Mede a prática WAF CO-03-01 (tags para atribuição).",
              cols("mes", "origem_atribuicao", "tipo_time", "custo_lista_usd", "pct_do_mes", "recursos"),
              f"""SELECT CAST(BillingPeriodStart AS DATE) AS mes, x_OrigemAtribuicao AS origem_atribuicao, x_TipoTime AS tipo_time,
  sum(ListCost) AS custo_lista_usd,
  round(100 * sum(ListCost) / nullif(sum(sum(ListCost)) OVER (PARTITION BY CAST(BillingPeriodStart AS DATE)), 0), 2) AS pct_do_mes,
  count(DISTINCT ResourceId) AS recursos
FROM {S}.focus_custo_uso GROUP BY ALL"""))

    V.append(("plataforma_top_recursos", f"Time de plataforma: recursos que mais custaram nos últimos {JANELA} dias, com projeto e time. O SQL warehouse aparece como compartilhado; o rateio dele por consulta está em custo_por_projeto_diario.",
              cols("posicao", "tipo_recurso", "recurso", "funcionalidade", "projeto", "time", "tipo_time", "custo_lista_usd", "custo_lista_brl", "pct_do_total", "dias_com_custo"),
              f"""WITH r AS (
  SELECT x_TipoRecurso AS tipo_recurso, x_Recurso AS recurso, x_Funcionalidade AS funcionalidade, x_Projeto AS projeto, x_Time AS time,
    x_TipoTime AS tipo_time, sum(ListCost) AS custo_lista_usd, sum(x_CustoListaBRL) AS custo_lista_brl, count(DISTINCT x_DataUso) AS dias_com_custo
  FROM {S}.focus_custo_uso WHERE x_DataUso >= current_date() - INTERVAL {JANELA} DAYS GROUP BY ALL)
SELECT row_number() OVER (ORDER BY custo_lista_usd DESC) AS posicao, tipo_recurso, recurso, funcionalidade, projeto, time, tipo_time,
  custo_lista_usd, custo_lista_brl, round(100 * custo_lista_usd / nullif(sum(custo_lista_usd) OVER (), 0), 2) AS pct_do_total, dias_com_custo
FROM r"""))

    V.append(("plataforma_warehouses", f"Time de plataforma: configuração atual de cada SQL warehouse com custo, consultas, fila e ociosidade dos últimos {JANELA} dias (práticas WAF CO-02-02 e powerbi-analyzer SS-005).",
              cols("warehouse_id", "warehouse", "tipo_warehouse", "tamanho", "min_clusters", "max_clusters", "auto_stop_min", "consultas_30d",
                   "custo_30d_usd", "ocioso_pct", "fila_p95_s", "pct_com_fila"),
              f"""WITH w AS (
  SELECT warehouse_id, warehouse_name, warehouse_type, warehouse_size, min_clusters, max_clusters, auto_stop_minutes
  FROM system.compute.warehouses WHERE delete_time IS NULL
  QUALIFY row_number() OVER (PARTITION BY warehouse_id ORDER BY change_time DESC) = 1),
c AS (
  SELECT warehouse_id, count(statement_id) AS consultas_30d, sum(custo_lista_usd) AS custo_30d_usd,
    round(100 * sum(CASE WHEN statement_id IS NULL THEN custo_lista_usd ELSE 0 END) / nullif(sum(custo_lista_usd), 0), 2) AS ocioso_pct,
    round(percentile_approx(fila_s, 0.95), 2) AS fila_p95_s,
    round(100 * avg(CASE WHEN statement_id IS NULL THEN NULL WHEN fila_s > 1 THEN 1 ELSE 0 END), 2) AS pct_com_fila
  FROM {S}.custo_sql_por_consulta WHERE hora >= current_date() - INTERVAL {JANELA} DAYS GROUP BY warehouse_id)
SELECT w.warehouse_id, w.warehouse_name AS warehouse, w.warehouse_type AS tipo_warehouse, w.warehouse_size AS tamanho,
  w.min_clusters, w.max_clusters, w.auto_stop_minutes AS auto_stop_min,
  coalesce(c.consultas_30d, 0) AS consultas_30d, coalesce(c.custo_30d_usd, 0) AS custo_30d_usd, c.ocioso_pct, c.fila_p95_s, c.pct_com_fila
FROM w LEFT JOIN c ON c.warehouse_id = w.warehouse_id"""))

    # ---------------------------------------------------------------------------------------------- squad
    # mês anterior = o mês de calendário anterior. Antes era lag(), que pegava a última linha e pulava o mês em que a
    # funcionalidade não teve custo (L104)
    V.append(("squad_custo_mensal", "Time de squad: custo mensal de cada projeto por funcionalidade, participação no projeto e variação sobre o mês anterior.",
              cols("mes", "projeto", "time", "funcionalidade", "custo_lista_usd", "custo_lista_brl", "pct_do_projeto", "custo_mes_anterior_usd", "variacao_mensal_pct"),
              f"""WITH m AS (
  SELECT CAST(date_trunc('MONTH', dia) AS DATE) AS mes, projeto, time, funcionalidade,
    sum(custo_lista_usd) AS custo_lista_usd, sum(custo_lista_brl) AS custo_lista_brl
  FROM {S}.custo_por_projeto_diario WHERE tipo_time = 'squad' GROUP BY ALL),
a AS (
  SELECT m.*, p.custo_lista_usd AS custo_mes_anterior_usd FROM m
  LEFT JOIN m p ON p.projeto = m.projeto AND p.funcionalidade = m.funcionalidade AND p.mes = add_months(m.mes, -1))
SELECT mes, projeto, time, funcionalidade, custo_lista_usd, custo_lista_brl,
  round(100 * custo_lista_usd / nullif(sum(custo_lista_usd) OVER (PARTITION BY mes, projeto), 0), 2) AS pct_do_projeto,
  custo_mes_anterior_usd, round(100 * (custo_lista_usd - custo_mes_anterior_usd) / nullif(custo_mes_anterior_usd, 0), 1) AS variacao_mensal_pct
FROM a"""))

    V.append(("squad_custo_unitario", "Time de squad: custo unitário por mês e projeto (por execução de job, consulta SQL, visualização de painel, pergunta à Genie e dia de app).",
              cols("mes", "projeto", "indicador", "custo_lista_usd", "quantidade", "unidade", "custo_unitario_usd"),
              f"""WITH j AS (
  SELECT CAST(date_trunc('MONTH', dia) AS DATE) AS mes, projeto, sum(custo_lista_usd) AS custo, sum(execucoes) AS qtd
  FROM {S}.uso_jobs_diario WHERE tipo_time = 'squad' GROUP BY ALL),
q AS (
  SELECT CAST(date_trunc('MONTH', dia) AS DATE) AS mes, projeto, sum(custo_lista_usd) AS custo, sum(execucoes) AS qtd
  FROM {S}.uso_consultas_diario WHERE tipo_time = 'squad' GROUP BY ALL),
pc AS (
  SELECT CAST(date_trunc('MONTH', dia) AS DATE) AS mes, projeto, sum(custo_lista_usd) AS custo
  FROM {S}.uso_consultas_diario WHERE tipo_time = 'squad' AND origem = 'Painel AI/BI' GROUP BY ALL),
pv AS (
  SELECT CAST(date_trunc('MONTH', dia) AS DATE) AS mes, projeto, sum(views_publicado + views_rascunho) AS qtd
  FROM {S}.uso_paineis_diario WHERE tipo_time = 'squad' GROUP BY ALL),
g AS (
  SELECT CAST(date_trunc('MONTH', dia) AS DATE) AS mes, projeto, sum(custo_lista_usd) AS custo, sum(perguntas) AS qtd
  FROM {S}.uso_genie_diario WHERE tipo_time = 'squad' GROUP BY ALL),
ap AS (
  SELECT CAST(date_trunc('MONTH', dia) AS DATE) AS mes, projeto, sum(custo_lista_usd) AS custo, count(DISTINCT dia) AS qtd
  FROM {S}.custo_por_projeto_diario WHERE tipo_time = 'squad' AND funcionalidade = '{FUNCIONALIDADE['APPS']}' GROUP BY ALL)
SELECT mes, projeto, 'Execução de job' AS indicador, custo AS custo_lista_usd, qtd AS quantidade, 'execuções' AS unidade, custo / nullif(qtd, 0) AS custo_unitario_usd FROM j
UNION ALL SELECT mes, projeto, 'Consulta SQL', custo, qtd, 'consultas', custo / nullif(qtd, 0) FROM q
UNION ALL SELECT coalesce(pc.mes, pv.mes), coalesce(pc.projeto, pv.projeto), 'Visualização de painel', coalesce(pc.custo, 0), coalesce(pv.qtd, 0),
  'visualizações', coalesce(pc.custo, 0) / nullif(pv.qtd, 0) FROM pc FULL OUTER JOIN pv ON pc.mes = pv.mes AND pc.projeto = pv.projeto
UNION ALL SELECT mes, projeto, 'Pergunta à Genie', custo, qtd, 'perguntas', custo / nullif(qtd, 0) FROM g
UNION ALL SELECT mes, projeto, 'Dia de app ativo', custo, qtd, 'dias', custo / nullif(qtd, 0) FROM ap"""))

    V.append(("squad_uso_diario", "Time de squad: uso diário dos ativos de cada projeto em formato longo (painéis, Genie por canal, consultas, execuções de job).",
              cols("dia", "projeto", "time", "indicador", "valor"),
              f"""SELECT dia, projeto, time, 'Visualizações de painel' AS indicador, CAST(sum(views_publicado + views_rascunho) AS DOUBLE) AS valor
FROM {S}.uso_paineis_diario WHERE tipo_time = 'squad' GROUP BY ALL
UNION ALL SELECT dia, projeto, time, concat('Perguntas à Genie · ', canal), CAST(sum(perguntas) AS DOUBLE) FROM {S}.uso_genie_diario WHERE tipo_time = 'squad' GROUP BY ALL
UNION ALL SELECT dia, projeto, time, 'Usuários da Genie (UI)', CAST(sum(usuarios) AS DOUBLE) FROM {S}.uso_genie_diario WHERE tipo_time = 'squad' AND canal = 'UI (pessoas)' GROUP BY ALL
UNION ALL SELECT dia, projeto, time, 'Consultas SQL', CAST(sum(execucoes) AS DOUBLE) FROM {S}.uso_consultas_diario WHERE tipo_time = 'squad' GROUP BY ALL
UNION ALL SELECT dia, projeto, time, 'Execuções de job', CAST(sum(execucoes) AS DOUBLE) FROM {S}.uso_jobs_diario WHERE tipo_time = 'squad' GROUP BY ALL
UNION ALL SELECT dia, projeto, time, 'Falhas de job', CAST(sum(falhas) AS DOUBLE) FROM {S}.uso_jobs_diario WHERE tipo_time = 'squad' GROUP BY ALL"""))

    # ---------------------------------------------------------------------------------------------- boas práticas
    J = f"current_date() - INTERVAL {JANELA} DAYS"
    V.append(("boas_praticas_custo", f"Boas práticas de custo medidas nos últimos {JANELA} dias: pilar de custo do Well-Architected da Databricks (databricks-waf), powerbi-analyzer, dbx-adoption-monitor e FOCUS. Uma linha por prática, com meta e situação.",
              cols("codigo", "pratica", "fonte", "publico", "metrica", "valor", "meta", "situacao", "leitura", "recomendacao"),
              f"""WITH f AS (SELECT * FROM {S}.focus_custo_uso WHERE x_DataUso >= {J}),
computo AS (SELECT * FROM f WHERE ServiceName IN ('SQL', 'JOBS', 'DLT', 'ALL_PURPOSE', 'INTERACTIVE', 'NOTEBOOKS', 'MODEL_SERVING', 'APPS')),
k AS (
  SELECT
    100 * sum(CASE WHEN x_Serverless THEN ListCost ELSE 0 END) / nullif(sum(ListCost), 0) AS pct_serverless,
    100 * sum(CASE WHEN ServiceName IN ('ALL_PURPOSE', 'INTERACTIVE') THEN ListCost ELSE 0 END) / nullif(sum(ListCost), 0) AS pct_all_purpose
  FROM computo),
t AS (
  SELECT
    100 * sum(CASE WHEN size(Tags) > 0 THEN ListCost ELSE 0 END) / nullif(sum(ListCost), 0) AS pct_tag,
    100 * sum(CASE WHEN x_OrigemAtribuicao IN ('tag', 'regra') THEN ListCost ELSE 0 END) / nullif(sum(ListCost), 0) AS pct_dono,
    100 * sum(CASE WHEN x_TipoTime = 'não atribuído' THEN ListCost ELSE 0 END) / nullif(sum(ListCost), 0) AS pct_sem_dono,
    100 * count_if(x_SemPreco AND ServiceName <> 'GENIE') / nullif(count(*), 0) AS pct_sem_preco
  FROM f),
b AS (
  SELECT 100 * sum(CASE WHEN u.usage_metadata.budget_policy_id IS NOT NULL THEN u.usage_quantity ELSE 0 END) / nullif(sum(u.usage_quantity), 0) AS pct_budget
  FROM system.billing.usage u WHERE u.usage_date >= {J} AND u.product_features.is_serverless),
w AS (SELECT count(*) AS total, count_if(auto_stop_min <= 10 AND auto_stop_min > 0) AS ok FROM {S}.plataforma_warehouses),
wq AS (SELECT max(ocioso_pct) AS ocioso_pct, max(pct_com_fila) AS pct_com_fila FROM {S}.plataforma_warehouses),
an AS (SELECT count(DISTINCT dia) AS dias FROM {S}.plataforma_custo_diario WHERE anomalia AND dia >= {J}),
st AS (
  SELECT sum(CASE WHEN x_DataUso >= {J} THEN ConsumedQuantity ELSE 0 END) AS atual,
         sum(CASE WHEN x_DataUso < {J} AND x_DataUso >= current_date() - INTERVAL {2 * JANELA} DAYS THEN ConsumedQuantity ELSE 0 END) AS anterior
  FROM {S}.focus_custo_uso WHERE ServiceName = 'DEFAULT_STORAGE'),
po AS (SELECT coalesce(sum(ConsumedQuantity), 0) AS dbus FROM f WHERE ServiceName = 'PREDICTIVE_OPTIMIZATION'),
jf AS (SELECT 100 * sum(custo_falhas_usd) / nullif(sum(custo_lista_usd), 0) AS pct_falhas FROM {S}.uso_jobs_diario WHERE dia >= {J}),
gn AS (SELECT 100 * sum(CASE WHEN canal = 'API (automação)' THEN perguntas ELSE 0 END) / nullif(sum(perguntas), 0) AS pct_api FROM {S}.uso_genie_diario WHERE dia >= {J}),
pn AS (SELECT 100 * sum(views_rascunho) / nullif(sum(views_publicado + views_rascunho), 0) AS pct_rascunho FROM {S}.uso_paineis_diario WHERE dia >= {J}),
linhas AS (
  SELECT 'CO-01-06' AS codigo, 'Usar serviços serverless' AS pratica, 'Well-Architected Databricks (databricks-waf)' AS fonte, 'plataforma' AS publico,
    '% do custo de computação em serverless' AS metrica, round(k.pct_serverless, 1) AS valor, '>= 90%' AS meta, k.pct_serverless >= 90 AS ok,
    'Serverless dispensa dimensionar e desligar clusters e cobra só o uso.' AS leitura, 'Migrar jobs e consultas de clusters clássicos para serverless.' AS recomendacao FROM k
  UNION ALL SELECT 'CO-01-02', 'Usar computação de job, não all-purpose', 'Well-Architected Databricks (databricks-waf)', 'plataforma',
    '% do custo de computação em clusters all-purpose ou interativos', round(k.pct_all_purpose, 1), '<= 10%', k.pct_all_purpose <= 10,
    'Cluster all-purpose custa mais por DBU que job compute e costuma ficar ligado à toa.', 'Rodar cargas agendadas como jobs; deixar all-purpose para exploração.' FROM k
  UNION ALL SELECT 'CO-02-02', 'Desligar automaticamente o que não está em uso', 'Well-Architected Databricks (databricks-waf)', 'plataforma',
    'Warehouses com auto stop de até 10 minutos', CAST(w.ok AS DOUBLE), concat(CAST(w.total AS STRING), ' de ', CAST(w.total AS STRING)), w.ok = w.total,
    'Warehouse ligado sem consulta custa como se estivesse trabalhando.', 'Reduzir auto_stop_minutes para 10 ou menos.' FROM w
  UNION ALL SELECT 'CO-03-01', 'Usar tags para atribuir custo', 'Well-Architected Databricks (databricks-waf)', 'plataforma',
    '% do custo com tag de projeto ou time', round(t.pct_tag, 1), '>= 80%', t.pct_tag >= 80,
    'Sem tag, o custo só tem dono por regra de nome (finops/gerar_finops.py), que quebra quando o nome muda.', 'Pôr as tags project e team nos jobs, pipelines, apps e warehouses (ou usar budget policies serverless).' FROM t
  UNION ALL SELECT 'CO-03-01b', 'Todo custo com dono', 'FOCUS (alocação) e este projeto', 'plataforma',
    '% do custo sem projeto (nem tag, nem regra, nem compartilhado)', round(t.pct_sem_dono, 1), '<= 10%', t.pct_sem_dono <= 10,
    'Custo sem dono não entra em nenhum showback de squad.', 'Criar regra em REGRAS ou tag no recurso; recursos já removidos ficam aqui.' FROM t
  UNION ALL SELECT 'CO-03-02', 'Orçamento e políticas de orçamento', 'Well-Architected Databricks (databricks-waf)', 'plataforma',
    '% do consumo serverless com budget policy', round(b.pct_budget, 1), '>= 80%', coalesce(b.pct_budget, 0) >= 80,
    'Budget policy marca o consumo serverless com o dono e permite alertas por orçamento.', 'Criar budget policies por squad e exigir nos usuários.' FROM b
  UNION ALL SELECT 'CO-03-03', 'Monitorar custos contra o esperado', 'Well-Architected Databricks (databricks-waf)', 'plataforma',
    'Dias com anomalia (custo > 1,5 × média de 7 dias)', CAST(an.dias AS DOUBLE), 'revisar cada dia', true,
    'Atende por existir monitoramento; o número é a fila de dias a investigar em plataforma_custo_diario.', 'Investigar os dias marcados e ajustar a origem do pico.' FROM an
  UNION ALL SELECT 'CO-03-05', 'Monitorar volume e crescimento do armazenamento', 'Well-Architected Databricks (databricks-waf)', 'plataforma',
    concat('Crescimento do armazenamento (DSU) sobre os ', '{JANELA}', ' dias anteriores, em %'), round(100 * (st.atual - st.anterior) / nullif(st.anterior, 0), 1), '<= 20%',
    coalesce(100 * (st.atual - st.anterior) / nullif(st.anterior, 0), 0) <= 20,
    'Armazenamento cresce em silêncio; tabelas temporárias e histórico longo inflam a conta.', 'Rever tabelas grandes sem uso e a retenção do histórico Delta.' FROM st
  UNION ALL SELECT 'CO-03-06', 'VACUUM e retenção do histórico Delta', 'Well-Architected Databricks (databricks-waf)', 'plataforma',
    'DBUs de otimização preditiva no período (VACUUM e OPTIMIZE automáticos)', round(po.dbus, 2), '> 0', po.dbus > 0,
    'Com a otimização preditiva ativa, o Databricks roda VACUUM e OPTIMIZE sozinho.', 'Ativar a otimização preditiva no catálogo.' FROM po
  UNION ALL SELECT 'SS-005', 'Fila do warehouse sob controle', 'powerbi-analyzer (cheat sheet Power BI on Databricks)', 'plataforma',
    '% das consultas que esperaram mais de 1 s', wq.pct_com_fila, '<= 10%', coalesce(wq.pct_com_fila, 0) <= 10,
    'Fila alta indica warehouse pequeno ou sem escala para a concorrência.', 'Aumentar max_clusters ou o tamanho; no Free Edition o warehouse é fixo.' FROM wq
  UNION ALL SELECT 'WH-OCIOSO', 'Pouco custo de warehouse ocioso', 'dbx-adoption-monitor (custo por consulta)', 'plataforma',
    '% do custo do warehouse em horas sem consulta', wq.ocioso_pct, '<= 30%', coalesce(wq.ocioso_pct, 0) <= 30,
    'Hora paga sem consulta é desperdício; o rateio por consulta mostra quanto.', 'Reduzir o auto stop e concentrar cargas em janelas.' FROM wq
  UNION ALL SELECT 'JOB-FALHA', 'Pouco custo em execuções com falha', 'Este projeto (lição de operação)', 'squad',
    '% do custo de jobs em execuções que falharam', round(jf.pct_falhas, 1), '<= 5%', coalesce(jf.pct_falhas, 0) <= 5,
    'Execução que falha cobra e não entrega.', 'Corrigir as falhas recorrentes em uso_jobs_diario.' FROM jf
  UNION ALL SELECT 'GENIE-CANAL', 'Separar uso humano da Genie de automação', 'dbx-adoption-monitor', 'squad',
    '% das perguntas à Genie vindas da API (automação e avaliações)', round(gn.pct_api, 1), 'medir', true,
    'Avaliações automáticas inflam o uso; adoção real é o canal UI.', 'Ler adoção pelo canal UI (pessoas) em uso_genie_diario.' FROM gn
  UNION ALL SELECT 'PAINEL-PUBLICADO', 'Consumo pelo painel publicado', 'dbx-adoption-monitor', 'squad',
    '% das aberturas no rascunho (edição) em vez do publicado', round(pn.pct_rascunho, 1), '<= 30%', coalesce(pn.pct_rascunho, 0) <= 30,
    'Aberturas no rascunho são edição; consumo de negócio é o publicado.', 'Compartilhar o link publicado com o negócio.' FROM pn
  UNION ALL SELECT 'FOCUS-PRECO', 'Todo consumo com preço de lista', 'FOCUS 1.5 (ListCost)', 'plataforma',
    '% das linhas pagas sem preço de lista', round(t.pct_sem_preco, 2), '0%', coalesce(t.pct_sem_preco, 0) = 0,
    'Linha sem preço some do custo; GENIE_FREE_USAGE é gratuito e fica fora da conta.', 'Conferir SKUs novos em system.billing.list_prices.' FROM t)
SELECT codigo, pratica, fonte, publico, metrica, valor, meta,
  CASE WHEN valor IS NULL THEN 'sem dado' WHEN ok THEN 'atende' ELSE 'atenção' END AS situacao, leitura, recomendacao
FROM linhas"""))
    visoes_executivas(V)
    return V


# ------------------------------------------------------------------------------------------------ visão executiva e operacional
# Desenho e decisões do dono (12/12/2026, D1 a D4) em finops/PLANO_EXECUTIVO.md. O texto das consultas nunca sai das
# visões (R11): a regressão usa a mesma limpeza do tuning (LIMPEZA) e devolve só uma assinatura (sha2) e um statement_id.
sys.path.insert(0, str(RAIZ / "tuning"))
from tuning import LIMPEZA, NAO_CONSULTA, lit  # noqa: E402

D.update({
    "executado_por": "Quem rodou (executed_by do query.history ou PrincipalId da FOCUS): e-mail da pessoa ou id do service principal. Dado pessoal (tag dado_pessoal = contato), como no C34.",
    "consumidor": "Quem consumiu: e-mail da pessoa ou id do service principal. Dado pessoal (tag dado_pessoal = contato); o painel mostra só o pseudônimo (D1).",
    "consumidor_pseudonimo": "Pseudônimo estável do consumidor (pessoa- ou sp- e 6 caracteres do sha2): é o que o painel mostra, sem e-mail (decisão D1 de 12/12/2026).",
    "tipo_consumidor": "pessoa (e-mail) ou service principal.",
    "consultas": "Consultas no SQL warehouse.", "taxa_falha_pct": "Execuções com falha sobre o total, em %.",
    "custo_sql_usd": "Custo do SQL warehouse rateado pelas consultas, em USD (de custo_sql_por_consulta).",
    "perguntas_genie_ui": "Perguntas à Genie pela interface (pessoas).", "perguntas_genie_api": "Perguntas à Genie pela API (automação e avaliações).",
    "aberturas_paineis": "Aberturas de painel AI/BI (publicado e rascunho).",
    "custo_direto_usd": "Custo de lista do que o consumidor rodou fora do warehouse (jobs, apps, pipelines), pelo PrincipalId da FOCUS, em USD.",
    "custo_total_usd": "Custo SQL rateado mais custo direto, em USD.",
    "previsao_fim_mes_usd": "Só no mês corrente, na linha Total: custo realizado até ontem mais a soma do forecast diário até o fim do mês, em USD.",
    "previsao_min_usd": "Limite inferior da previsão de fim de mês (soma dos limites diários; faixa conservadora), em USD.",
    "previsao_max_usd": "Limite superior da previsão de fim de mês (soma dos limites diários; faixa conservadora), em USD.",
    "realizado_ate_ontem_usd": "Só no mês corrente, na linha Total: custo de lista do dia 1 até ontem, em USD.",
    "custo_jobs_usd": "Custo de lista de Jobs, em USD.", "custo_apps_usd": "Custo de lista de Databricks Apps, em USD.",
    "custo_genie_usd": "Custo de lista da Genie, em USD.", "custo_lakebase_usd": "Custo de lista do Lakebase, em USD.",
    "custo_outros_usd": "Custo de lista das outras funcionalidades, em USD.",
    "aberturas_publicado": "Aberturas da versão publicada dos painéis do projeto.", "aberturas_rascunho": "Aberturas do rascunho dos painéis do projeto.",
    "execucoes_job": "Execuções de job do projeto.", "dias_app": "Dias com app ativo.",
    "custo_por_pergunta_usd": "Custo da Genie por pergunta (todos os canais), em USD.",
    "custo_por_abertura_usd": "Custo das consultas dos painéis por abertura (publicado e rascunho), em USD.",
    "custo_por_consulta_usd": "Custo SQL rateado por consulta, em USD.", "custo_por_execucao_usd": "Custo de lista médio por execução de job, em USD.",
    "custo_dia_usd": "Custo de lista do dia (todas as funcionalidades), em USD.",
    "delta_dia_usd": "Custo do dia menos a média dos 7 dias anteriores (dias sem custo contam como zero), em USD.",
    "motivo": "Por que o dia é anômalo: o total do dia e/ou as funcionalidades marcadas em plataforma_custo_diario.",
    "dimensao": "Dimensão da decomposição: funcionalidade, recurso, projeto ou consumidor (pseudônimo).",
    "item": "Item da dimensão (funcionalidade, recurso, projeto ou pseudônimo do consumidor).",
    "custo_item_usd": "Custo de lista do item no dia, em USD.", "media_item_7d_usd": "Média do item nos 7 dias anteriores (zero nos dias sem custo), em USD.",
    "delta_usd": "Custo do item no dia menos a média dele nos 7 dias anteriores, em USD. Em cada dimensão, os deltas somam o delta do dia.",
    "pct_do_delta": "Parte do aumento do dia explicada pelo item, em % (só quando o delta do dia é positivo).",
    "serie": "Série prevista: Total ou uma funcionalidade com custo em pelo menos 20 dias do histórico.",
    "previsto_usd": "Custo de lista previsto para o dia, em USD (piso 0).", "minimo_usd": "Limite inferior do intervalo de previsão, em USD (piso 0).",
    "maximo_usd": "Limite superior do intervalo de previsão, em USD.",
    "metodo": "ai_forecast (função de IA do Databricks SQL) ou tendencia_sql (plano B: tendência linear de 28 dias, intervalo de 1,96 desvio).",
    "gerado_em": "Dia em que a previsão foi calculada (a visão recalcula a cada leitura).",
    "assinatura": "Assinatura da consulta: 16 caracteres do sha2 do texto sem comentários, literais, números e espaços repetidos. O texto não sai da visão (R11).",
    "tabelas": "Tabelas catalogo.schema.tabela citadas em FROM e JOIN.",
    "execucoes_base": "Execuções FINISHED na linha de base (8 a 35 dias atrás).", "execucoes_recente": "Execuções FINISHED nos últimos 7 dias.",
    "p50_base_s": "Mediana da duração na linha de base, em segundos.", "p50_recente_s": "Mediana da duração nos últimos 7 dias, em segundos.",
    "p95_base_s": "Percentil 95 da duração na linha de base, em segundos.", "p95_recente_s": "Percentil 95 da duração nos últimos 7 dias, em segundos.",
    "razao_p50": "p50 recente sobre o p50 da linha de base.",
    "gb_por_execucao_base": "GB lidos por execução na linha de base.", "gb_por_execucao_recente": "GB lidos por execução nos últimos 7 dias.",
    "fila_media_base_s": "Espera média na fila na linha de base, em segundos.", "fila_media_recente_s": "Espera média na fila nos últimos 7 dias, em segundos.",
    "regressao": "Verdadeiro quando o p50 recente passa de 1,5 vez o da base e fica mais de 1 s mais lento.",
    "provavel_causa": "Leitura da regressão: mais dado lido (GB por execução 1,5 vez maior), fila do warehouse, ou plano, computação ou concorrência.",
    "exemplo_statement_id": "statement_id de uma execução recente, para abrir no Query History (o texto não sai da visão).",
    "semana": "Segunda-feira da semana.", "tipo_erro": "Classe do erro entre colchetes na mensagem (ex.: DELTA_CONCURRENT_APPEND) ou sem_codigo. A mensagem não sai (pode ter literal).",
    "falhas_semana_anterior": "Falhas do mesmo tipo e origem na semana anterior.", "variacao_falhas": "Falhas da semana menos as da semana anterior.",
    "variacao_pct": "Variação sobre a semana anterior, em %.", "execucoes_origem": "Execuções da origem na semana (todas as situações).",
})


def pseudo(c):
    """Pseudônimo estável de quem rodou (D1): o painel mostra isto, nunca o e-mail."""
    return (f"CASE WHEN {c} IS NULL THEN 'sem principal' WHEN {c} LIKE '%@%' THEN concat('pessoa-', substr(sha2(lower({c}), 256), 1, 6)) "
            f"ELSE concat('sp-', substr(sha2({c}, 256), 1, 6)) END")


# origem de uma consulta em qualquer computação (warehouse e serverless), na regra de custo_sql_por_consulta mais notebook e job serverless
ORIGEM_QH = """CASE
      WHEN h.query_source.genie_space_id IS NOT NULL THEN 'Genie'
      WHEN h.query_source.dashboard_id IS NOT NULL OR h.query_source.legacy_dashboard_id IS NOT NULL THEN 'Painel AI/BI'
      WHEN h.query_source.alert_id IS NOT NULL THEN 'Alerta SQL'
      WHEN h.query_source.job_info.job_id IS NOT NULL AND h.compute.warehouse_id IS NULL THEN 'Job (serverless)'
      WHEN h.query_source.job_info.job_id IS NOT NULL THEN 'Job'
      WHEN h.query_source.pipeline_info.pipeline_id IS NOT NULL THEN 'Pipeline'
      WHEN h.query_source.notebook_id IS NOT NULL THEN 'Notebook'
      WHEN h.client_application ILIKE '%power bi%' THEN 'Power BI'
      WHEN h.client_application IN ('Databricks CLI', 'Databricks SQL Connector for Python') THEN 'CLI/SDK'
      WHEN h.client_application ILIKE '%genie-ontology-readiness%' THEN 'App'
      WHEN h.client_application ILIKE '%catalog explorer%' THEN 'Catalog Explorer'
      ELSE 'Outro' END"""


def texto_normalizado(col="h.statement_text"):
    """Texto da consulta sem comentários, literais e crases (LIMPEZA do tuning), números trocados por ? e espaços únicos."""
    t = col
    for pad, troca in LIMPEZA:
        t = f"regexp_replace({t}, {lit(pad)}, {lit(troca)})"
    t = f"regexp_replace({t}, {lit(NUMERO_RE)}, '?')"
    return f"trim(regexp_replace(lower({t}), {lit(ESPACOS_RE)}, ' '))"


NUMERO_RE = r"(?<![A-Za-z_])[0-9]+(?:[.][0-9]+)?"     # número solto (não o de um identificador como t1)
ESPACOS_RE = r"[ \t\r\n]+"
ERRO_RE = r"[\[]([A-Z][A-Z0-9_]+)[\]]"              # classe do erro: [DELTA_CONCURRENT_APPEND] ...
TABELAS_RE = r"\b(?:from|join)\s+([a-z_][a-z0-9_]*[.][a-z_][a-z0-9_]*[.][a-z_][a-z0-9_]*)"


def forecast_sql():
    obs = f"""WITH cal AS (SELECT explode(sequence(date_sub(current_date(), {FORECAST_HIST}), date_sub(current_date(), 1))) AS ds),
f AS (
  SELECT x_DataUso AS ds, x_Funcionalidade AS serie, sum(ListCost) AS y FROM {S}.focus_custo_uso
  WHERE x_DataUso >= date_sub(current_date(), {FORECAST_HIST}) AND x_DataUso < current_date() GROUP BY ALL),
s AS (SELECT serie FROM f GROUP BY serie HAVING count_if(y > 0) >= {FORECAST_MIN_DIAS} UNION ALL SELECT 'Total'),
fa AS (SELECT ds, serie, y FROM f UNION ALL SELECT ds, 'Total', sum(y) FROM f GROUP BY ds),
obs AS (
  SELECT cal.ds, s.serie, CAST(coalesce(fa.y, 0) AS DOUBLE) AS y
  FROM cal CROSS JOIN s LEFT JOIN fa ON fa.ds = cal.ds AND fa.serie = s.serie)"""
    if FORECAST_METODO == "ai_forecast":
        return f"""{obs}
SELECT CAST(ds AS DATE) AS dia, serie, greatest(y_forecast, 0) AS previsto_usd, greatest(y_lower, 0) AS minimo_usd,
  greatest(y_upper, 0) AS maximo_usd, 'ai_forecast' AS metodo, current_date() AS gerado_em
FROM ai_forecast(TABLE(SELECT CAST(ds AS TIMESTAMP) AS ds, serie, y FROM obs), horizon => date_add(current_date(), {FORECAST_DIAS}),
  time_col => 'ds', value_col => 'y', group_col => 'serie')"""
    return f"""{obs},
r AS (
  SELECT serie, regr_slope(y, unix_date(ds)) AS b, regr_intercept(y, unix_date(ds)) AS a FROM obs
  WHERE ds >= date_sub(current_date(), 28) GROUP BY serie),
e AS (
  SELECT o.serie, coalesce(stddev(o.y - (r.a + r.b * unix_date(o.ds))), 0) AS dp FROM obs o JOIN r ON r.serie = o.serie
  WHERE o.ds >= date_sub(current_date(), 28) GROUP BY o.serie),
fut AS (SELECT explode(sequence(current_date(), date_add(current_date(), {FORECAST_DIAS - 1}))) AS dia)
SELECT fut.dia, r.serie, greatest(r.a + r.b * unix_date(fut.dia), 0) AS previsto_usd,
  greatest(r.a + r.b * unix_date(fut.dia) - 1.96 * e.dp, 0) AS minimo_usd, greatest(r.a + r.b * unix_date(fut.dia) + 1.96 * e.dp, 0) AS maximo_usd,
  'tendencia_sql' AS metodo, current_date() AS gerado_em
FROM fut CROSS JOIN r JOIN e ON e.serie = r.serie"""


def visoes_executivas(V):
    global COLUNAS_REGRESSAO
    COLUNAS_REGRESSAO = cols("assinatura", "origem", "projeto", "tabelas", "execucoes_base", "execucoes_recente", "p50_base_s", "p50_recente_s",
                             "p95_base_s", "p95_recente_s", "razao_p50", "gb_por_execucao_base", "gb_por_execucao_recente", "fila_media_base_s",
                             "fila_media_recente_s", "regressao", "provavel_causa", "exemplo_statement_id")
    F = FUNCIONALIDADE
    mes = "CAST(date_trunc('MONTH', dia) AS DATE)"
    V.append(("forecast_custo", f"Forecast do custo de lista dos próximos {FORECAST_DIAS} dias, total e por funcionalidade, com intervalo (D3: ai_forecast; plano B em SQL). Histórico de {FORECAST_HIST} dias, sem o dia de hoje (parcial). Recalcula a cada leitura.",
              cols("dia", "serie", "previsto_usd", "minimo_usd", "maximo_usd", "metodo", "gerado_em"), forecast_sql()))

    hoje_mes = "CAST(date_trunc('MONTH', current_date()) AS DATE)"
    V.append(("exec_custo_mensal", "Diretor de dados: custo mensal por projeto e time, mais a linha Total, com a variação sobre o mês anterior e, no mês corrente, a previsão de fim de mês (realizado até ontem + forecast). O SQL entra rateado por consulta; sem a linha Total, a soma bate com focus_custo_uso.",
              cols("mes", "projeto", "time", "tipo_time", "custo_lista_usd", "custo_lista_brl", "pct_do_mes", "custo_mes_anterior_usd",
                   "variacao_mensal_pct", "dias_com_custo", "realizado_ate_ontem_usd", "previsao_fim_mes_usd", "previsao_min_usd", "previsao_max_usd"),
              f"""WITH d AS (
  SELECT dia, {mes} AS mes, projeto, time, tipo_time, custo_lista_usd, custo_lista_brl FROM {S}.custo_por_projeto_diario),
p AS (
  SELECT mes, projeto, max(time) AS time, max(tipo_time) AS tipo_time, sum(custo_lista_usd) AS custo_lista_usd,
    sum(custo_lista_brl) AS custo_lista_brl, count(DISTINCT dia) AS dias_com_custo
  FROM d GROUP BY mes, projeto
  UNION ALL
  SELECT mes, 'Total', 'Total', 'total', sum(custo_lista_usd), sum(custo_lista_brl), count(DISTINCT dia) FROM d GROUP BY mes),
a AS (
  SELECT p.*, ant.custo_lista_usd AS custo_mes_anterior_usd,
    sum(CASE WHEN p.projeto <> 'Total' THEN p.custo_lista_usd END) OVER (PARTITION BY p.mes) AS total_mes
  FROM p LEFT JOIN p ant ON ant.projeto = p.projeto AND ant.mes = add_months(p.mes, -1)),
r AS (SELECT sum(custo_lista_usd) AS realizado FROM d WHERE dia >= {hoje_mes} AND dia < current_date()),
fc AS (
  SELECT sum(previsto_usd) AS previsto, sum(minimo_usd) AS minimo, sum(maximo_usd) AS maximo FROM {S}.forecast_custo
  WHERE serie = 'Total' AND dia >= current_date() AND dia <= last_day(current_date()))
SELECT mes, projeto, time, tipo_time, custo_lista_usd, custo_lista_brl,
  round(100 * custo_lista_usd / nullif(total_mes, 0), 2) AS pct_do_mes, custo_mes_anterior_usd,
  round(100 * (custo_lista_usd - custo_mes_anterior_usd) / nullif(custo_mes_anterior_usd, 0), 1) AS variacao_mensal_pct, dias_com_custo,
  CASE WHEN projeto = 'Total' AND mes = {hoje_mes} THEN (SELECT realizado FROM r) END AS realizado_ate_ontem_usd,
  CASE WHEN projeto = 'Total' AND mes = {hoje_mes} THEN (SELECT coalesce(realizado, 0) FROM r) + (SELECT previsto FROM fc) END AS previsao_fim_mes_usd,
  CASE WHEN projeto = 'Total' AND mes = {hoje_mes} THEN (SELECT coalesce(realizado, 0) FROM r) + (SELECT minimo FROM fc) END AS previsao_min_usd,
  CASE WHEN projeto = 'Total' AND mes = {hoje_mes} THEN (SELECT coalesce(realizado, 0) FROM r) + (SELECT maximo FROM fc) END AS previsao_max_usd
FROM a"""))

    V.append(("exec_area_usuaria", "Diretor da área usuária: custo e uso de cada projeto por mês (custo por funcionalidade, Genie de pessoas e de automação, painel publicado e rascunho, consultas, jobs, apps) e o custo unitário por pergunta, abertura de painel, consulta e execução de job (mesmas contas de squad_custo_unitario).",
              cols("mes", "projeto", "time", "tipo_time", "custo_lista_usd", "custo_mes_anterior_usd", "variacao_mensal_pct", "custo_sql_usd",
                   "custo_jobs_usd", "custo_apps_usd", "custo_genie_usd", "custo_lakebase_usd", "custo_outros_usd", "perguntas_genie_ui",
                   "perguntas_genie_api", "aberturas_publicado", "aberturas_rascunho", "consultas", "execucoes_job", "dias_app",
                   "custo_por_pergunta_usd", "custo_por_abertura_usd", "custo_por_consulta_usd", "custo_por_execucao_usd"),
              f"""WITH c AS (
  SELECT {mes} AS mes, projeto, max(time) AS time, max(tipo_time) AS tipo_time, sum(custo_lista_usd) AS custo_lista_usd,
    sum(CASE WHEN funcionalidade = '{F['SQL']}' THEN custo_lista_usd ELSE 0 END) AS custo_sql_usd,
    sum(CASE WHEN funcionalidade = '{F['JOBS']}' THEN custo_lista_usd ELSE 0 END) AS custo_jobs_usd,
    sum(CASE WHEN funcionalidade = '{F['APPS']}' THEN custo_lista_usd ELSE 0 END) AS custo_apps_usd,
    sum(CASE WHEN funcionalidade = '{F['GENIE']}' THEN custo_lista_usd ELSE 0 END) AS custo_genie_usd,
    sum(CASE WHEN funcionalidade = '{F['LAKEBASE']}' THEN custo_lista_usd ELSE 0 END) AS custo_lakebase_usd,
    count(DISTINCT CASE WHEN funcionalidade = '{F['APPS']}' THEN dia END) AS dias_app
  FROM {S}.custo_por_projeto_diario GROUP BY ALL),
g AS (
  SELECT {mes} AS mes, projeto, sum(CASE WHEN canal = 'UI (pessoas)' THEN perguntas ELSE 0 END) AS perguntas_genie_ui,
    sum(CASE WHEN canal <> 'UI (pessoas)' THEN perguntas ELSE 0 END) AS perguntas_genie_api, sum(perguntas) AS perguntas,
    sum(custo_lista_usd) AS custo_genie
  FROM {S}.uso_genie_diario GROUP BY ALL),
pa AS (
  SELECT {mes} AS mes, projeto, sum(views_publicado) AS aberturas_publicado, sum(views_rascunho) AS aberturas_rascunho
  FROM {S}.uso_paineis_diario GROUP BY ALL),
qc AS (
  SELECT {mes} AS mes, projeto, sum(execucoes) AS consultas, sum(custo_lista_usd) AS custo_consultas,
    sum(CASE WHEN origem = 'Painel AI/BI' THEN custo_lista_usd ELSE 0 END) AS custo_painel
  FROM {S}.uso_consultas_diario GROUP BY ALL),
j AS (SELECT {mes} AS mes, projeto, sum(execucoes) AS execucoes_job, sum(custo_lista_usd) AS custo_execucoes FROM {S}.uso_jobs_diario GROUP BY ALL)
SELECT c.mes, c.projeto, c.time, c.tipo_time, c.custo_lista_usd, ant.custo_lista_usd AS custo_mes_anterior_usd,
  round(100 * (c.custo_lista_usd - ant.custo_lista_usd) / nullif(ant.custo_lista_usd, 0), 1) AS variacao_mensal_pct,
  c.custo_sql_usd, c.custo_jobs_usd, c.custo_apps_usd, c.custo_genie_usd, c.custo_lakebase_usd,
  c.custo_lista_usd - c.custo_sql_usd - c.custo_jobs_usd - c.custo_apps_usd - c.custo_genie_usd - c.custo_lakebase_usd AS custo_outros_usd,
  coalesce(g.perguntas_genie_ui, 0) AS perguntas_genie_ui, coalesce(g.perguntas_genie_api, 0) AS perguntas_genie_api,
  coalesce(pa.aberturas_publicado, 0) AS aberturas_publicado, coalesce(pa.aberturas_rascunho, 0) AS aberturas_rascunho,
  coalesce(qc.consultas, 0) AS consultas, coalesce(j.execucoes_job, 0) AS execucoes_job, c.dias_app,
  g.custo_genie / nullif(g.perguntas, 0) AS custo_por_pergunta_usd,
  qc.custo_painel / nullif(pa.aberturas_publicado + pa.aberturas_rascunho, 0) AS custo_por_abertura_usd,
  qc.custo_consultas / nullif(qc.consultas, 0) AS custo_por_consulta_usd,
  j.custo_execucoes / nullif(j.execucoes_job, 0) AS custo_por_execucao_usd
FROM c
LEFT JOIN c ant ON ant.projeto = c.projeto AND ant.mes = add_months(c.mes, -1)
LEFT JOIN g ON g.mes = c.mes AND g.projeto = c.projeto
LEFT JOIN pa ON pa.mes = c.mes AND pa.projeto = c.projeto
LEFT JOIN qc ON qc.mes = c.mes AND qc.projeto = c.projeto
LEFT JOIN j ON j.mes = c.mes AND j.projeto = c.projeto"""))

    V.append(("consumo_por_pessoa", "Cientistas, analistas e plataforma: consumo por dia e consumidor (consultas no warehouse, falhas, duração, custo SQL rateado, Genie pela UI e pela API, aberturas de painel e custo do que rodou fora do warehouse). A coluna consumidor é dado pessoal (tag); o painel usa só o pseudônimo (D1).",
              cols("dia", "consumidor", "consumidor_pseudonimo", "tipo_consumidor", "consultas", "falhas", "taxa_falha_pct", "duracao_p50_s",
                   "duracao_p95_s", "gb_lidos", "custo_sql_usd", "perguntas_genie_ui", "perguntas_genie_api", "aberturas_paineis",
                   "custo_direto_usd", "custo_total_usd"),
              f"""WITH s AS (
  SELECT CAST(hora AS DATE) AS dia, executado_por AS c, 1 AS consultas, CASE WHEN situacao = 'FAILED' THEN 1 ELSE 0 END AS falhas, duracao_s,
    gb_lidos, custo_lista_usd AS custo_sql, 0 AS pui, 0 AS papi, 0 AS ab, 0 AS cd
  FROM {S}.custo_sql_por_consulta WHERE statement_id IS NOT NULL
  UNION ALL
  SELECT event_date, user_identity.email, 0, 0, CAST(NULL AS DOUBLE), 0, 0,
    count_if(user_agent ILIKE '%mozilla%'), count_if(NOT user_agent ILIKE '%mozilla%' OR user_agent IS NULL), 0, 0
  FROM system.access.audit
  WHERE service_name = 'aibiGenie' AND action_name IN ('genieStartConversationMessage', 'genieCreateConversationMessage')
  GROUP BY ALL
  UNION ALL
  SELECT event_date, user_identity.email, 0, 0, CAST(NULL AS DOUBLE), 0, 0, 0, 0, count(*), 0
  FROM system.access.audit
  WHERE service_name = 'dashboards' AND action_name IN ('getPublishedDashboard', 'getDashboard') AND request_params.dashboard_id IS NOT NULL
  GROUP BY ALL
  UNION ALL
  SELECT x_DataUso, PrincipalId, 0, 0, CAST(NULL AS DOUBLE), 0, 0, 0, 0, 0, sum(ListCost)
  FROM {S}.focus_custo_uso WHERE x_TipoRecurso <> 'warehouse' AND PrincipalId IS NOT NULL GROUP BY ALL)
SELECT dia, c AS consumidor, {pseudo('c')} AS consumidor_pseudonimo,
  CASE WHEN c LIKE '%@%' THEN 'pessoa' WHEN c IS NULL THEN 'sem identificação' ELSE 'service principal' END AS tipo_consumidor,
  sum(consultas) AS consultas, sum(falhas) AS falhas, round(100 * sum(falhas) / nullif(sum(consultas), 0), 2) AS taxa_falha_pct,
  round(percentile_approx(duracao_s, 0.5), 2) AS duracao_p50_s, round(percentile_approx(duracao_s, 0.95), 2) AS duracao_p95_s,
  round(sum(gb_lidos), 3) AS gb_lidos, sum(custo_sql) AS custo_sql_usd, sum(pui) AS perguntas_genie_ui, sum(papi) AS perguntas_genie_api,
  sum(ab) AS aberturas_paineis, sum(cd) AS custo_direto_usd, sum(custo_sql) + sum(cd) AS custo_total_usd
FROM s GROUP BY dia, c"""))

    ini = f"date_sub(current_date(), {JANELA * 3 + 7})"
    V.append(("anomalia_impacto", f"Plataforma e diretor de dados: em cada dia anômalo dos últimos {JANELA * 3} dias (total do dia acima de {ANOM_FATOR} vez a média dos 7 dias anteriores e de US$ {ANOM_MIN_USD}, ou funcionalidade marcada em plataforma_custo_diario), o que puxou o aumento: delta de cada funcionalidade, recurso, projeto e consumidor (pseudônimo) sobre a própria média. Em cada dimensão, os deltas somam o delta do dia.",
              cols("dia", "custo_dia_usd", "media_7d_usd", "delta_dia_usd", "motivo", "dimensao", "item", "custo_item_usd", "media_item_7d_usd",
                   "delta_usd", "pct_do_delta", "posicao"),
              f"""WITH tot AS (
  SELECT x_DataUso AS dia, sum(ListCost) AS c FROM {S}.focus_custo_uso WHERE x_DataUso >= {ini} AND x_DataUso < current_date() GROUP BY ALL),
tm AS (SELECT dia, c, sum(c) OVER (ORDER BY unix_date(dia) RANGE BETWEEN 7 PRECEDING AND 1 PRECEDING) / 7 AS m FROM tot),
fa AS (
  SELECT dia, concat_ws(', ', array_sort(collect_set(funcionalidade))) AS fs FROM {S}.plataforma_custo_diario
  WHERE anomalia AND dia >= date_sub(current_date(), {JANELA * 3}) AND dia < current_date() GROUP BY dia),
dias AS (
  SELECT tm.dia, tm.c AS custo_dia_usd, tm.m AS media_7d_usd, tm.c - coalesce(tm.m, 0) AS delta_dia_usd,
    concat_ws('; ', CASE WHEN tm.c > {ANOM_FATOR} * tm.m AND tm.c > {ANOM_MIN_USD} THEN 'total do dia' END,
      CASE WHEN fa.fs IS NOT NULL THEN concat('funcionalidade: ', fa.fs) END) AS motivo
  FROM tm LEFT JOIN fa ON fa.dia = tm.dia
  WHERE tm.dia >= date_sub(current_date(), {JANELA * 3}) AND ((tm.c > {ANOM_FATOR} * tm.m AND tm.c > {ANOM_MIN_USD}) OR fa.fs IS NOT NULL)),
s AS (
  SELECT x_DataUso AS dia, 'funcionalidade' AS dimensao, x_Funcionalidade AS item, ListCost AS c FROM {S}.focus_custo_uso WHERE x_DataUso >= {ini}
  UNION ALL
  SELECT x_DataUso, 'recurso', concat(x_Funcionalidade, ' · ', coalesce(x_Recurso, '?')), ListCost FROM {S}.focus_custo_uso WHERE x_DataUso >= {ini}
  UNION ALL
  SELECT dia, 'projeto', projeto, custo_lista_usd FROM {S}.custo_por_projeto_diario WHERE dia >= {ini}
  UNION ALL
  SELECT x_DataUso, 'consumidor', {pseudo('PrincipalId')}, ListCost FROM {S}.focus_custo_uso WHERE x_DataUso >= {ini} AND x_TipoRecurso <> 'warehouse'
  UNION ALL
  SELECT CAST(hora AS DATE), 'consumidor', CASE WHEN statement_id IS NULL THEN 'warehouse ocioso' ELSE {pseudo('executado_por')} END, custo_lista_usd
  FROM {S}.custo_sql_por_consulta WHERE hora >= {ini}),
j AS (
  SELECT d.dia, s.dimensao, s.item, sum(CASE WHEN s.dia = d.dia THEN s.c ELSE 0 END) AS ci, sum(CASE WHEN s.dia < d.dia THEN s.c ELSE 0 END) / 7 AS mi
  FROM dias d JOIN s ON s.dia BETWEEN date_sub(d.dia, 7) AND d.dia GROUP BY ALL)
SELECT d.dia, d.custo_dia_usd, d.media_7d_usd, d.delta_dia_usd, d.motivo, j.dimensao, j.item, j.ci AS custo_item_usd, j.mi AS media_item_7d_usd,
  j.ci - j.mi AS delta_usd, CASE WHEN d.delta_dia_usd > 0 THEN round(100 * (j.ci - j.mi) / d.delta_dia_usd, 1) END AS pct_do_delta,
  row_number() OVER (PARTITION BY d.dia, j.dimensao ORDER BY j.ci - j.mi DESC) AS posicao
FROM dias d JOIN j ON j.dia = d.dia"""))

    V.append(("alerta_custo", "O que o alerta de custo avisa: se ontem foi dia anômalo, as 5 funcionalidades que mais puxaram o aumento (de anomalia_impacto). Vazio é o dia bom.",
              cols("dia", "motivo", "item", "custo_item_usd", "media_item_7d_usd", "delta_usd", "pct_do_delta"),
              f"""SELECT dia, motivo, item, custo_item_usd, media_item_7d_usd, delta_usd, pct_do_delta FROM {S}.anomalia_impacto
WHERE dia = date_sub(current_date(), 1) AND dimensao = 'funcionalidade' AND posicao <= 5 AND delta_usd > 0"""))

    base_ini, base_fim, rec = (f"date_sub(current_date(), {n})" for n in (REG_BASE_ATE, REG_BASE_DE, REG_RECENTE))
    V.append(("consultas_regressao", f"Plataforma e squads: a mesma consulta (assinatura do texto sem literais, R11) com o p50 dos últimos {REG_RECENTE} dias comparado com a sua própria linha de base ({REG_BASE_DE} a {REG_BASE_ATE} dias atrás). Só consultas com {REG_MIN_BASE} execuções ou mais na base e {REG_MIN_RECENTE} ou mais no recente. O texto não sai da visão.",
              COLUNAS_REGRESSAO,
              f"""WITH h AS (
  SELECT h.statement_id, h.start_time, h.total_duration_ms / 1000.0 AS dur, coalesce(h.read_bytes, 0) / 1e9 AS gb,
    (coalesce(h.waiting_at_capacity_duration_ms, 0) + coalesce(h.waiting_for_compute_duration_ms, 0)) / 1000.0 AS fila,
    {ORIGEM_QH} AS origem,
    {texto_normalizado()} AS n
  FROM system.query.history h
  WHERE h.start_time >= {base_ini} AND h.execution_status = 'FINISHED' AND h.statement_text IS NOT NULL
    AND lower(h.statement_text) NOT LIKE '%system.query.history%'),
q AS (
  SELECT statement_id, start_time, dur, gb, fila, origem, n, substr(sha2(n, 256), 1, 16) AS assinatura,
    CASE WHEN start_time >= {rec} THEN 'recente' WHEN start_time < {base_fim} THEN 'base' END AS periodo
  FROM h WHERE NOT n RLIKE {lit(NAO_CONSULTA)}),
a AS (
  SELECT assinatura, mode(origem) AS origem, max_by(n, start_time) AS n,
    count_if(periodo = 'base') AS execucoes_base, count_if(periodo = 'recente') AS execucoes_recente,
    percentile_approx(CASE WHEN periodo = 'base' THEN dur END, 0.5) AS p50_base_s, percentile_approx(CASE WHEN periodo = 'recente' THEN dur END, 0.5) AS p50_recente_s,
    percentile_approx(CASE WHEN periodo = 'base' THEN dur END, 0.95) AS p95_base_s, percentile_approx(CASE WHEN periodo = 'recente' THEN dur END, 0.95) AS p95_recente_s,
    avg(CASE WHEN periodo = 'base' THEN gb END) AS gb_por_execucao_base, avg(CASE WHEN periodo = 'recente' THEN gb END) AS gb_por_execucao_recente,
    avg(CASE WHEN periodo = 'base' THEN fila END) AS fila_media_base_s, avg(CASE WHEN periodo = 'recente' THEN fila END) AS fila_media_recente_s,
    max_by(CASE WHEN periodo = 'recente' THEN statement_id END, CASE WHEN periodo = 'recente' THEN start_time END) AS exemplo_statement_id
  FROM q WHERE periodo IS NOT NULL GROUP BY assinatura
  HAVING count_if(periodo = 'base') >= {REG_MIN_BASE} AND count_if(periodo = 'recente') >= {REG_MIN_RECENTE}),
r AS (
  SELECT a.*, coalesce(a.p50_recente_s > {REG_FATOR} * a.p50_base_s AND a.p50_recente_s - a.p50_base_s > {REG_MIN_S}, false) AS regressao
  FROM a)
SELECT r.assinatura, r.origem, coalesce(c.projeto, 'não atribuído') AS projeto,
  array_join(array_distinct(regexp_extract_all(r.n, {lit(TABELAS_RE)}, 1)), ', ') AS tabelas,
  r.execucoes_base, r.execucoes_recente, round(r.p50_base_s, 2) AS p50_base_s, round(r.p50_recente_s, 2) AS p50_recente_s,
  round(r.p95_base_s, 2) AS p95_base_s, round(r.p95_recente_s, 2) AS p95_recente_s,
  round(r.p50_recente_s / nullif(r.p50_base_s, 0), 2) AS razao_p50,
  round(r.gb_por_execucao_base, 4) AS gb_por_execucao_base, round(r.gb_por_execucao_recente, 4) AS gb_por_execucao_recente,
  round(r.fila_media_base_s, 2) AS fila_media_base_s, round(r.fila_media_recente_s, 2) AS fila_media_recente_s, r.regressao,
  CASE WHEN NOT r.regressao THEN NULL
    WHEN r.gb_por_execucao_recente >= 1.5 * r.gb_por_execucao_base AND r.gb_por_execucao_recente > 0.01 THEN 'mais dado lido'
    WHEN r.fila_media_recente_s - r.fila_media_base_s >= 0.5 * (r.p50_recente_s - r.p50_base_s) THEN 'fila do warehouse'
    ELSE 'plano, computação ou concorrência' END AS provavel_causa,
  r.exemplo_statement_id
FROM r LEFT JOIN {S}.custo_sql_por_consulta c ON c.statement_id = r.exemplo_statement_id"""))

    V.append(("alerta_regressao", f"O que o alerta de regressão avisa: consultas do pos_venda com o p50 dos últimos {REG_RECENTE} dias {REG_ALERTA_RAZAO} vezes ou mais o da própria linha de base (de consultas_regressao). Vazio é o dia bom.",
              cols("assinatura", "origem", "tabelas", "p50_base_s", "p50_recente_s", "razao_p50", "provavel_causa", "exemplo_statement_id"),
              f"""SELECT assinatura, origem, tabelas, p50_base_s, p50_recente_s, razao_p50, provavel_causa, exemplo_statement_id
FROM {S}.consultas_regressao WHERE regressao AND razao_p50 >= {REG_ALERTA_RAZAO} AND projeto = 'pos_venda'"""))

    sem_ini = f"date_sub(CAST(date_trunc('WEEK', current_date()) AS DATE), {ERROS_SEMANAS * 7})"
    V.append(("erros_tendencia", f"Plataforma e squads: falhas de consulta por semana, origem e tipo de erro nas últimas {ERROS_SEMANAS} semanas, em qualquer computação (warehouse e serverless), comparadas com a semana anterior. O tipo é a classe do erro; a mensagem não sai.",
              cols("semana", "origem", "tipo_erro", "falhas", "falhas_semana_anterior", "variacao_falhas", "variacao_pct", "execucoes_origem",
                   "taxa_falha_pct", "exemplo_statement_id"),
              f"""WITH b AS (
  SELECT CAST(date_trunc('WEEK', h.start_time) AS DATE) AS semana, {ORIGEM_QH} AS origem, h.execution_status AS situacao,
    CASE WHEN h.execution_status = 'FAILED' THEN coalesce(nullif(regexp_extract(h.error_message, {lit(ERRO_RE)}, 1), ''), 'sem_codigo') END AS tipo_erro,
    h.statement_id, h.start_time
  FROM system.query.history h WHERE h.start_time >= {sem_ini}),
e AS (SELECT semana, origem, count(*) AS execucoes FROM b GROUP BY ALL),
f AS (
  SELECT semana, origem, tipo_erro, count(*) AS falhas, max_by(statement_id, start_time) AS exemplo
  FROM b WHERE situacao = 'FAILED' GROUP BY ALL),
g AS (
  SELECT coalesce(a.semana, date_add(p.semana, 7)) AS semana, coalesce(a.origem, p.origem) AS origem, coalesce(a.tipo_erro, p.tipo_erro) AS tipo_erro,
    coalesce(a.falhas, 0) AS falhas, coalesce(p.falhas, 0) AS falhas_semana_anterior, a.exemplo
  FROM f a FULL OUTER JOIN f p ON p.semana = date_sub(a.semana, 7) AND p.origem = a.origem AND p.tipo_erro = a.tipo_erro)
SELECT g.semana, g.origem, g.tipo_erro, g.falhas, g.falhas_semana_anterior, g.falhas - g.falhas_semana_anterior AS variacao_falhas,
  round(100 * (g.falhas - g.falhas_semana_anterior) / nullif(g.falhas_semana_anterior, 0), 1) AS variacao_pct,
  coalesce(e.execucoes, 0) AS execucoes_origem, round(100 * g.falhas / nullif(e.execucoes, 0), 2) AS taxa_falha_pct, g.exemplo AS exemplo_statement_id
FROM g LEFT JOIN e ON e.semana = g.semana AND e.origem = g.origem
WHERE g.semana <= CAST(date_trunc('WEEK', current_date()) AS DATE) AND g.semana > {sem_ini}"""))


MV = f"""CREATE OR REPLACE VIEW {S}.mv_finops_custo
WITH METRICS
LANGUAGE YAML
AS $$
version: 1.1
source: {S}.focus_custo_uso
comment: "Custo do workspace no padrão FOCUS 1.5. Use Custo de lista (USD ou BRL) para comparar: no Free Edition o custo faturado é 0. Quantidade consumida mistura unidades (DBU, DSU, GB): filtre a unidade antes de somar."
dimensions:
  - name: Mês
    expr: "CAST(BillingPeriodStart AS DATE)"
    comment: "Primeiro dia do mês do consumo."
  - name: Dia
    expr: x_DataUso
    comment: "Dia do consumo."
  - name: Funcionalidade
    expr: x_Funcionalidade
    comment: "Funcionalidade do Databricks (SQL warehouse, Jobs, Genie, Lakebase, Apps...)."
  - name: Categoria FOCUS
    expr: ServiceCategory
    comment: "Categoria de serviço da especificação FOCUS."
  - name: Produto
    expr: ServiceName
    comment: "Produto Databricks (billing_origin_product)."
  - name: Projeto
    expr: x_Projeto
    comment: "Projeto dono do custo (tag ou regra de atribuição)."
  - name: Time
    expr: x_Time
    comment: "Time dono do custo."
  - name: Tipo de time
    expr: x_TipoTime
    comment: "squad, plataforma, compartilhado ou não atribuído."
  - name: Origem da atribuição
    expr: x_OrigemAtribuicao
    comment: "tag, regra, compartilhado ou sem regra."
  - name: Serverless
    expr: x_Serverless
    comment: "Verdadeiro quando o consumo é serverless."
  - name: Unidade
    expr: PricingUnit
    comment: "Unidade de consumo (DBU, DSU, GB)."
  - name: Recurso
    expr: x_Recurso
    comment: "Nome do recurso que gerou o consumo."
measures:
  - name: Custo de lista (USD)
    expr: SUM(ListCost)
    comment: "Custo a preço de lista em dólares (FOCUS ListCost)."
  - name: Custo de lista (BRL)
    expr: SUM(x_CustoListaBRL)
    comment: "Custo a preço de lista em reais, pelo câmbio da configuração."
  - name: Custo efetivo (USD)
    expr: SUM(EffectiveCost)
    comment: "Custo após descontos (FOCUS EffectiveCost)."
  - name: Custo faturado (USD)
    expr: SUM(BilledCost)
    comment: "Custo faturado (FOCUS BilledCost); 0 no Free Edition."
  - name: Quantidade consumida
    expr: SUM(ConsumedQuantity)
    comment: "Quantidade consumida; filtre uma Unidade antes de somar."
  - name: Recursos
    expr: COUNT(DISTINCT ResourceId)
    comment: "Recursos distintos com consumo."
$$"""

# Uso da Genie e dos painéis (N12), no padrão do dbx-adoption-monitor: separa a pergunta de pessoa (canal UI) da automação e
# das avaliações (canal API), e a abertura do painel publicado (consumo) da abertura do rascunho (desenvolvimento). Usuários
# distintos não se somam entre dias, então a metric view não tem medida de usuários: leia em uso_genie_diario por dia.
MV_USO = f"""CREATE OR REPLACE VIEW {S}.mv_finops_uso
WITH METRICS
LANGUAGE YAML
AS $$
version: 1.1
source: |
  SELECT dia, 'Genie' AS ferramenta, espaco AS ativo, projeto, time, tipo_time, canal, perguntas, leituras_resposta,
    aberturas, 0 AS views_publicado, 0 AS views_rascunho, 0 AS consultas_painel, custo_lista_usd
  FROM {S}.uso_genie_diario
  UNION ALL
  SELECT dia, 'Painel AI/BI', painel, projeto, time, tipo_time, 'não se aplica', 0, 0, 0, views_publicado, views_rascunho,
    consultas_painel, 0
  FROM {S}.uso_paineis_diario
comment: "Uso da Genie e dos painéis AI/BI por dia, ativo, projeto e time. Separa a pergunta de pessoa (canal UI) da automação e das avaliações (canal API) e o painel publicado do rascunho. Adoção real = perguntas de pessoas e aberturas do publicado (L78)."
dimensions:
  - name: Dia
    expr: dia
    comment: "Dia do uso (system.access.audit)."
  - name: Mês
    expr: "date_trunc('MONTH', dia)"
    comment: "Primeiro dia do mês do uso."
  - name: Ferramenta
    expr: ferramenta
    comment: "Genie ou Painel AI/BI."
  - name: Ativo
    expr: ativo
    comment: "Nome do espaço Genie ou do painel."
  - name: Projeto
    expr: projeto
    comment: "Projeto dono do ativo (regra de atribuição da FinOps)."
  - name: Time
    expr: time
    comment: "Time dono do ativo."
  - name: Canal da Genie
    expr: canal
    comment: "UI (pessoas) ou API (automação e avaliações); 'não se aplica' para painel."
measures:
  - name: Perguntas à Genie
    expr: SUM(perguntas)
    comment: "Todas as perguntas, de pessoas e de automação."
  - name: Perguntas de pessoas
    expr: "SUM(perguntas) FILTER (WHERE canal = 'UI (pessoas)')"
    comment: "Perguntas feitas pela interface: a adoção real."
  - name: Perguntas de automação e avaliação
    expr: "SUM(perguntas) FILTER (WHERE canal = 'API (automação)')"
    comment: "Perguntas pela API: avaliações automáticas (genie.py avaliar) e integrações."
  - name: Percentual de perguntas de pessoas
    expr: "SUM(perguntas) FILTER (WHERE canal = 'UI (pessoas)') / NULLIF(SUM(perguntas), 0)"
    comment: "Perguntas de pessoas sobre todas as perguntas."
  - name: Dias com pergunta de pessoa
    expr: "COUNT(DISTINCT dia) FILTER (WHERE canal = 'UI (pessoas)' AND perguntas > 0)"
    comment: "Dias em que alguém perguntou pela interface."
  - name: Aberturas do painel publicado
    expr: SUM(views_publicado)
    comment: "Aberturas da versão publicada: o consumo."
  - name: Aberturas do rascunho
    expr: SUM(views_rascunho)
    comment: "Aberturas do rascunho: desenvolvimento e manutenção."
  - name: Consultas dos painéis
    expr: SUM(consultas_painel)
    comment: "Consultas executadas pelos widgets dos painéis."
  - name: Custo da Genie (USD)
    expr: SUM(custo_lista_usd)
    comment: "Custo de lista da Genie (base FOCUS); o custo dos painéis fica no warehouse."
  - name: Custo por pergunta (USD)
    expr: "SUM(custo_lista_usd) / NULLIF(SUM(perguntas), 0)"
    comment: "Custo de lista da Genie dividido por todas as perguntas."
$$"""


def ddl(nome, comentario, colunas, consulta):
    lista = ",\n  ".join(f"{c} COMMENT '{q(d)}'" for c, d in colunas)
    return f"CREATE OR REPLACE VIEW {S}.{nome} (\n  {lista}\n)\nCOMMENT '{q(comentario)}'\nAS {consulta}"


def norm(t):
    return re.sub(r"\s+", " ", t or "").strip()


def sql(s, exigir=True, espera=600):
    estado, erro, linhas = executar(s, espera=espera)
    if exigir and estado != "SUCCEEDED":
        raise RuntimeError(f"{s[:120]}... -> {estado}: {erro[:400]}")
    return linhas


def cmd_ativos():
    def cli(*args):
        r = subprocess.run(["databricks", *args, "--profile", PERFIL, "-o", "json"], capture_output=True, text=True)
        return json.loads(r.stdout or "[]")
    paineis = {d["dashboard_id"]: d.get("display_name", "") for d in cli("lakeview", "list")}
    genie = {s["space_id"]: s.get("title", "") for s in (cli("genie", "list-spaces") or {}).get("spaces", [])}
    lakebase = {p.get("uid"): (p.get("name") or "").replace("projects/", "") for p in cli("postgres", "list-projects")}
    al = cli("alerts-v2", "list-alerts")
    al = al if isinstance(al, list) else (al or {}).get("alerts", [])
    alertas = {a["id"]: re.sub(r"^\[dev [^\]]+\]\s*", "", a.get("display_name", "")) for a in al}   # sem o usuário do bundle
    import datetime
    d = {"gerado_em": datetime.date.today().isoformat(), "paineis": paineis, "genie": genie, "lakebase": lakebase, "alertas": alertas}
    (AQUI / "ativos.json").write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"ativos.json: {len(paineis)} painéis, {len(genie)} espaços Genie, {len(lakebase)} projetos Lakebase, {len(alertas)} alertas SQL")


def cmd_gerar():
    V = visoes()
    partes = [f"CREATE SCHEMA IF NOT EXISTS {S} COMMENT 'Visões FinOps (FOCUS 1.5): custo e uso do workspace, por funcionalidade, projeto e time. Gerado por finops/gerar_finops.py.'"]
    partes += [ddl(*v) for v in V] + [MV, MV_USO]
    gerar_job_rateio()
    (AQUI / "finops.sql").write_text(";\n\n".join(partes) + ";\n", encoding="utf-8")
    print(f"finops/finops.sql: schema + {len(V)} visões + 2 metric views")
    return V


def sql_atualizar_rateio(dias=DIAS_RATEIO):
    """Refaz os últimos `dias` da tabela do rateio numa operação só (INSERT ... REPLACE WHERE, atômica no Delta).
    O mesmo texto vai para o job diário (src/rateio_diario.sql)."""
    desde = f"date_sub(current_date(), {int(dias)})"
    lista = ", ".join(c for c, _ in cols_rateio())
    return (f"INSERT INTO {S}.{TABELA_RATEIO} REPLACE WHERE hora >= {desde}\n"
            f"SELECT {lista}, current_timestamp() AS _atualizado_em FROM (\n{rateio_sql(desde)}\n)")


TIPO_NOVO = {"custo_ativo_usd": "DECIMAL(38, 6)", "custo_parado_usd": "DECIMAL(38, 6)"}


def garantir_tabela_rateio():
    """Cria a tabela do rateio na primeira vez, com o cálculo completo (o único rateio pesado). Já existindo, não mexe."""
    existe = sql(f"SELECT count(*) AS n FROM {S.split('.')[0]}.information_schema.tables "
                 f"WHERE table_schema = '{S.split('.')[1]}' AND table_name = '{TABELA_RATEIO}'")[0]["n"]
    if int(existe):
        tem = {r["column_name"] for r in sql(f"SELECT column_name FROM {S.split('.')[0]}.information_schema.columns "
                                             f"WHERE table_schema = '{S.split('.')[1]}' AND table_name = '{TABELA_RATEIO}'")}
        antes, novas = None, []
        for c, d in cols_rateio():              # coluna nova entra na mesma posição: o INSERT grava por posição
            if c not in tem:
                sql(f"ALTER TABLE {S}.{TABELA_RATEIO} ADD COLUMN {c} {TIPO_NOVO[c]} COMMENT '{q(d)}' AFTER {antes}")
                novas.append(c)
            antes = c
        return f"existe; colunas novas: {', '.join(novas)} (grave com materializar)" if novas else "existe"
    lista = ", ".join(c for c, _ in cols_rateio())
    sql(f"CREATE TABLE {S}.{TABELA_RATEIO} CLUSTER BY (hora) "
        f"COMMENT '{q(COMENTARIO_TABELA_RATEIO)}' AS SELECT {lista}, current_timestamp() AS _atualizado_em FROM ({rateio_sql()})",
        espera=1800)
    for c, d in cols_rateio() + [("_atualizado_em", "Quando a linha foi gravada pela última atualização da tabela.")]:
        sql(f"ALTER TABLE {S}.{TABELA_RATEIO} ALTER COLUMN {c} COMMENT '{q(d)}'")
    # as mesmas tags governadas da visão que a tabela substitui (domain, data_owner, subject_area, P44)
    tags = sql(f"SELECT tag_name, tag_value FROM {S.split('.')[0]}.information_schema.table_tags "
               f"WHERE schema_name = '{S.split('.')[1]}' AND table_name = 'custo_sql_por_consulta'", exigir=False) or []
    if tags:
        pares = ", ".join(f"'{q(t['tag_name'])}' = '{q(t['tag_value'] or '')}'" for t in tags)
        sql(f"ALTER TABLE {S}.{TABELA_RATEIO} SET TAGS ({pares})")
    return "criada"


def cmd_materializar(args=()):
    """Refaz os últimos N dias (padrão DIAS_RATEIO) da tabela do rateio; cria a tabela se ainda não existir."""
    dias = int(args[0]) if args else DIAS_RATEIO
    print(f"tabela {TABELA_RATEIO}: {garantir_tabela_rateio()}")
    sql(sql_atualizar_rateio(dias), espera=1800)
    r = sql(f"SELECT count(*) AS linhas, max(_atualizado_em) AS em FROM {S}.{TABELA_RATEIO}")[0]
    print(f"atualizada: últimos {dias} dias; {r['linhas']} linhas; {r['em']}")


def gerar_job_rateio():
    """O job diário que atualiza a tabela do rateio: src/rateio_diario.sql e resources/rateio.yml (gerados)."""
    (AQUI / "src").mkdir(exist_ok=True)
    (AQUI / "src" / "rateio_diario.sql").write_text(
        "-- Gerado por finops/gerar_finops.py (N106): não edite à mão.\n"
        f"-- Refaz os últimos {DIAS_RATEIO} dias da tabela {S}.{TABELA_RATEIO} (o billing chega com atraso).\n"
        + sql_atualizar_rateio() + ";\n", encoding="utf-8")
    (AQUI / "resources" / "rateio.yml").write_text(f"""# Gerado por finops/gerar_finops.py (N106): não edite à mão.
resources:
  jobs:
    rateio_sql:
      name: pos_venda_finops_rateio_sql
      budget_policy_id: 0436008d-bb82-4018-b8d5-75e712a4600f   # política de uso pos-venda (C02; ID em governanca/tags_obrigatorias.yml)
      description: >-
        Atualiza a tabela {S}.{TABELA_RATEIO}: o custo do SQL warehouse rateado por consulta, refeito nos últimos
        {DIAS_RATEIO} dias. As visões do FinOps e o painel leem a tabela, e não o system.query.history inteiro (N106, L148).
      tags:
        dominio: pos_venda
        abordagem: finops
        project: pos_venda        # tags de custo da FinOps (PLT01, P31)
        team: squad-pos-venda
        environment: ${{bundle.target}}   # tags obrigatórias: governanca/tags_obrigatorias.yml (C02, P44)
        cost_center: cc-pos-venda   # provisório até o dono definir o centro de custo
      max_concurrent_runs: 1
      timeout_seconds: 1800
      schedule:
        # todo dia às 07:00: antes dos alertas do FinOps (07:10 e 07:15), depois da carga e da sonda
        quartz_cron_expression: "0 0 7 * * ?"
        timezone_id: America/Sao_Paulo
        pause_status: ${{var.rateio_status}}
      tasks:
        - task_key: rateio
          sql_task:
            warehouse_id: ${{var.warehouse_id}}
            file:
              path: ../src/rateio_diario.sql
""", encoding="utf-8")


def cmd_aplicar(nomes=()):
    """Sem nomes: o schema, todas as visões e a metric view. Com nomes: só essas.

    A visão que mudou é recriada por garantir_view, que devolve descrições, tags e Wiki (CREATE OR REPLACE VIEW apaga
    tags e Wiki). A metric view é recriada sempre, e isso apaga as tags e a Wiki dela (L31): por isso, com nomes, ela só
    entra quando é nomeada.
    """
    V = cmd_gerar()
    desconhecidas = sorted(set(nomes) - {v[0] for v in V} - {"mv_finops_custo", "mv_finops_uso"})
    if desconhecidas:
        sys.exit(f"visões desconhecidas: {desconhecidas}")
    sql(f"CREATE SCHEMA IF NOT EXISTS {S} COMMENT 'Visões FinOps (FOCUS 1.5): custo e uso do workspace, por funcionalidade, projeto e time. Gerado por finops/gerar_finops.py.'")
    api = vp.api_cli(PERFIL)
    for nome, comentario, colunas, consulta in V:
        if nomes and nome not in nomes:
            continue
        if nome == "custo_sql_por_consulta":
            print(f"tabela    {TABELA_RATEIO}: {garantir_tabela_rateio()}")   # a visão lê a tabela (N106)
        acao = vp.garantir_view(f"{S}.{nome}", comentario, consulta, sql, api, ddl=ddl(nome, comentario, colunas, consulta))
        if acao == "igual":
            sql(f"COMMENT ON TABLE {S}.{nome} IS '{q(comentario)}'")     # mantém a descrição em dia sem recriar
        print(f"{acao:9} {nome}")
    if not nomes or "mv_finops_custo" in nomes:
        sql(MV)
        print("aplicada  mv_finops_custo (recriar apaga tags e Wiki: rode governanca/aplicar_semantica.py depois, L31)")
    if not nomes or "mv_finops_uso" in nomes:
        sql(MV_USO)
        print("aplicada  mv_finops_uso")


EXEC_TOTAIS = {}


def checks_executivos(custo_focus_total):
    """Checagens das visões executivas e operacionais (finops/PLANO_EXECUTIVO.md, seção 3.8), com o backtest do forecast."""
    LONGA = 1800
    r = sql(f"""SELECT
  (SELECT sum(custo_lista_usd) FROM {S}.exec_custo_mensal WHERE projeto <> 'Total') AS exec_projetos,
  -- na mesma consulta: o billing cresce durante a conferência (15 min), e a diferença não é erro da visão
  (SELECT sum(custo_lista_usd) FROM {S}.custo_por_projeto_diario) AS projeto_agora,
  (SELECT max(abs(t.custo_lista_usd - x.soma)) FROM {S}.exec_custo_mensal t
     JOIN (SELECT mes, sum(custo_lista_usd) AS soma FROM {S}.exec_custo_mensal WHERE projeto <> 'Total' GROUP BY mes) x ON x.mes = t.mes
     WHERE t.projeto = 'Total') AS exec_total_dif""", espera=LONGA)[0]
    r.update(sql(f"""SELECT
  (SELECT sum(custo_sql_usd) FROM {S}.consumo_por_pessoa) AS pessoa_sql,
  (SELECT sum(custo_lista_usd) FROM {S}.custo_sql_por_consulta WHERE statement_id IS NOT NULL) AS sql_consultas""", espera=LONGA)[0])
    r.update(sql(f"""SELECT
  (SELECT max(abs(sd - dd)) FROM (SELECT dia, dimensao, sum(delta_usd) AS sd, max(delta_dia_usd) AS dd FROM {S}.anomalia_impacto GROUP BY ALL)) AS anomalia_dif,
  (SELECT count(DISTINCT dia) FROM {S}.anomalia_impacto) AS dias_anomalos""", espera=LONGA)[0])
    r.update(sql(f"""SELECT
  (SELECT count(*) FROM (SELECT serie, count(*) AS n FROM {S}.forecast_custo GROUP BY serie HAVING n NOT BETWEEN 29 AND 31)) AS series_fora,
  (SELECT count(*) FROM {S}.forecast_custo WHERE minimo_usd < 0 OR minimo_usd > previsto_usd OR previsto_usd > maximo_usd) AS forecast_fora,
  (SELECT count(DISTINCT serie) FROM {S}.forecast_custo) AS series,
  (SELECT count(*) FROM pos_venda.information_schema.columns WHERE table_schema = 'finops' AND table_name = 'consultas_regressao'
     AND column_name NOT IN ({lista_sql(c for c, _ in COLUNAS_REGRESSAO)})) AS regressao_colunas_extras,
  (SELECT count(*) FROM {S}.consultas_regressao) AS assinaturas, (SELECT count_if(regressao) FROM {S}.consultas_regressao) AS regressoes,
  (SELECT sum(falhas) FROM {S}.erros_tendencia WHERE semana = date_sub(CAST(date_trunc('WEEK', current_date()) AS DATE), 7)) AS erros_semana,
  (SELECT count_if(execution_status = 'FAILED') FROM system.query.history
     WHERE CAST(date_trunc('WEEK', start_time) AS DATE) = date_sub(CAST(date_trunc('WEEK', current_date()) AS DATE), 7)) AS erros_qh""", espera=LONGA)[0])
    e = {k: (float(v) if v is not None else None) for k, v in r.items()}
    # backtest: o mesmo método com corte 14 dias antes, comparado com o custo real desses 14 dias (só a série Total)
    bt = sql(f"""WITH cal AS (SELECT explode(sequence(date_sub(current_date(), {FORECAST_HIST + 14}), date_sub(current_date(), 15))) AS ds),
f AS (SELECT x_DataUso AS ds, sum(ListCost) AS y FROM {S}.focus_custo_uso WHERE x_DataUso >= date_sub(current_date(), {FORECAST_HIST + 14}) GROUP BY ALL),
obs AS (SELECT CAST(cal.ds AS TIMESTAMP) AS ds, CAST(coalesce(f.y, 0) AS DOUBLE) AS y FROM cal LEFT JOIN f ON f.ds = cal.ds),
p AS (SELECT CAST(ds AS DATE) AS dia, greatest(y_forecast, 0) AS prev, greatest(y_lower, 0) AS mn, greatest(y_upper, 0) AS mx
      FROM ai_forecast(TABLE(obs), horizon => date_sub(current_date(), 0), time_col => 'ds', value_col => 'y'))
SELECT count(*) AS dias, avg(abs(p.prev - coalesce(f.y, 0))) AS erro_medio_abs, sum(p.prev) AS previsto_14d, sum(coalesce(f.y, 0)) AS real_14d,
  count_if(coalesce(f.y, 0) BETWEEN p.mn AND p.mx) AS dias_na_faixa
FROM p LEFT JOIN f ON f.ds = p.dia WHERE p.dia < current_date()""", espera=LONGA)[0]
    e.update({f"backtest_{k}": (float(v) if v is not None else None) for k, v in bt.items()})
    EXEC_TOTAIS.update(e)

    def igual(a, b, tol=1e-6):
        return a is not None and b is not None and abs(a - b) <= tol * max(1, abs(a))
    return [
        ("exec_custo_mensal (sem Total) = custo por projeto", igual(e["exec_projetos"], e["projeto_agora"]),
         f"{e['exec_projetos']:.4f} = {e['projeto_agora']:.4f}"),
        ("exec_custo_mensal: Total = soma dos projetos", (e["exec_total_dif"] or 0) < 1e-6, f"maior diferença {e['exec_total_dif']}"),
        ("consumo_por_pessoa: custo SQL = rateio das consultas", igual(e["pessoa_sql"], e["sql_consultas"]), f"{e['pessoa_sql']:.4f} = {e['sql_consultas']:.4f}"),
        ("anomalia_impacto: deltas somam o delta do dia", (e["anomalia_dif"] or 0) < 0.001,
         f"{e['dias_anomalos']:.0f} dias; maior diferença US$ {e['anomalia_dif'] or 0:.6f}"),
        ("forecast_custo: 30 dias por série, mínimo ≤ previsto ≤ máximo", e["series_fora"] == 0 and e["forecast_fora"] == 0,
         f"{e['series']:.0f} séries; {e['series_fora']:.0f} fora do horizonte; {e['forecast_fora']:.0f} linhas fora da faixa"),
        ("forecast_custo: backtest de 14 dias (informativo)", bt["dias"] is not None and float(bt["dias"]) > 0,
         f"erro médio US$ {e['backtest_erro_medio_abs']:.2f}/dia; previsto {e['backtest_previsto_14d']:.2f} × real {e['backtest_real_14d']:.2f}; "
         f"{e['backtest_dias_na_faixa']:.0f} de {e['backtest_dias']:.0f} dias na faixa"),
        ("consultas_regressao: sem coluna de texto (R11)", e["regressao_colunas_extras"] == 0,
         f"{e['assinaturas']:.0f} assinaturas, {e['regressoes']:.0f} regressões"),
        ("erros_tendencia: falhas da semana passada = query.history", e["erros_semana"] == e["erros_qh"],
         f"{e['erros_semana']:.0f} = {e['erros_qh']:.0f}"),
    ]


def cmd_conferir(contar=True):
    """contar=False (--sem-contagem): pula o count(*) de cada visão e confere só os totais; a contagem pulada fica no json."""
    V = visoes()
    erros = 0
    print("== cada visão responde" + ("" if contar else ": pulado (--sem-contagem)"))
    for nome, *_ in (V + [("mv_finops_custo",), ("mv_finops_uso",)] if contar else []):
        consulta = (f"SELECT MEASURE(`Custo de lista (USD)`) AS n FROM {S}.{nome}" if nome == "mv_finops_custo"
                    else f"SELECT MEASURE(`Perguntas à Genie`) AS n FROM {S}.{nome}" if nome == "mv_finops_uso"
                    else f"SELECT count(*) AS n FROM {S}.{nome}")
        try:
            n = sql(consulta)[0]["n"]
            print(f"  ok    {nome:30} {n}")
        except RuntimeError as e:
            erros += 1
            print(f"  ERRO  {nome:30} {str(e)[-200:]}")
    print("== totais")
    # Billing x FOCUS só até 2 dias antes: o system.billing.usage recebe linhas durante a conferência (que leva uns
    # 15 minutos) e a FOCUS é uma visão sobre ele; sem o corte, a igualdade falha à toa (09/12: 35.387 x 35.389).
    CORTE = "date_sub(current_date(), 2)"
    r = sql(f"""WITH base AS (
  SELECT count(*) AS linhas, sum(u.usage_quantity * p.preco) AS custo FROM system.billing.usage u
  LEFT JOIN (SELECT sku_name, usage_unit, cloud, price_start_time, coalesce(price_end_time, TIMESTAMP '2999-12-31') AS price_end_time,
             CAST(pricing.default AS DECIMAL(30, 15)) AS preco FROM system.billing.list_prices WHERE currency_code = 'USD') p
    ON u.sku_name = p.sku_name AND u.usage_unit = p.usage_unit AND u.cloud = p.cloud
   AND u.usage_end_time > p.price_start_time AND u.usage_end_time <= p.price_end_time
  WHERE u.usage_date < {CORTE})
SELECT (SELECT linhas FROM base) AS linhas_billing, (SELECT count(*) FROM {S}.focus_custo_uso WHERE x_DataUso < {CORTE}) AS linhas_focus,
  (SELECT custo FROM base) AS custo_billing, (SELECT sum(ListCost) FROM {S}.focus_custo_uso WHERE x_DataUso < {CORTE}) AS custo_focus,
  (SELECT sum(ListCost) FROM {S}.focus_custo_uso) AS custo_focus_total,
  (SELECT sum(custo_lista_usd) FROM {S}.custo_por_funcionalidade) AS custo_funcionalidade,
  (SELECT sum(custo_lista_usd) FROM {S}.custo_por_projeto_diario) AS custo_projeto,
  (SELECT sum(custo_lista_usd) FROM {S}.custo_por_projeto_diario WHERE dia < {CORTE}) AS custo_projeto_corte,
  (SELECT sum(ListCost) FROM {S}.focus_custo_uso WHERE x_TipoRecurso = 'warehouse') AS custo_sql_focus,
  (SELECT sum(custo_lista_usd) FROM {S}.custo_sql_por_consulta_calc) AS custo_sql_rateado,
  (SELECT sum(custo_lista_usd) FROM {S}.custo_sql_por_consulta WHERE hora < {CORTE}) AS custo_rateio_tabela,
  (SELECT sum(custo_lista_usd) FROM {S}.custo_sql_por_consulta_calc WHERE hora < {CORTE}) AS custo_rateio_calc,
  (SELECT sum(EffectiveCost) FROM {S}.focus_custo_uso WHERE x_DataUso < {CORTE}) AS efetivo_focus,
  (SELECT sum(c.effective_cost) FROM system.billing.cost c JOIN system.billing.usage u ON u.record_id = c.related_usage_record_id
     WHERE u.usage_date < {CORTE} AND c.currency_code = 'USD') AS efetivo_databricks,
  (SELECT sum(custo_ativo_usd + custo_parado_usd - custo_lista_usd) FROM {S}.custo_sql_por_consulta) AS ativo_parado_dif,
  (SELECT count_if(custo_parado_usd < 0 OR custo_ativo_usd < 0) FROM {S}.custo_sql_por_consulta) AS ativo_parado_negativo,
  (SELECT sum(custo_ativo_usd) FROM {S}.custo_sql_por_consulta WHERE hora < {CORTE}) AS ativo_tabela,
  (SELECT sum(active_usage_list_cost) FROM system.billing.attributed_cost WHERE start_time < {CORTE}
     AND start_time >= (SELECT date_trunc('HOUR', min(start_time)) + INTERVAL 1 HOUR FROM system.billing.attributed_cost)) AS ativo_databricks,
  (SELECT count(*) FROM {S}.custo_sql_por_consulta WHERE hora < {CORTE}) AS linhas_rateio_tabela,
  (SELECT count(*) FROM {S}.custo_sql_por_consulta_calc WHERE hora < {CORTE}) AS linhas_rateio_calc,
  (SELECT count(*) FROM {S}.focus_custo_uso WHERE ServiceCategory NOT IN ('AI and Machine Learning', 'Analytics', 'Business Applications', 'Compute',
     'Databases', 'Developer Tools', 'Identity', 'Integration', 'Internet of Things', 'Management and Governance', 'Media', 'Migration', 'Mobile',
     'Multicloud', 'Networking', 'Security', 'Storage', 'Web', 'Other')) AS categoria_fora_da_focus,
  (SELECT sum(perguntas) FROM {S}.uso_genie_diario) AS perguntas_uso,
  (SELECT MEASURE(`Perguntas à Genie`) FROM {S}.mv_finops_uso) AS perguntas_mv,
  (SELECT MEASURE(`Perguntas de pessoas`) + MEASURE(`Perguntas de automação e avaliação`) FROM {S}.mv_finops_uso) AS perguntas_canais_mv,
  (SELECT sum(views_publicado + views_rascunho) FROM {S}.uso_paineis_diario) AS aberturas_uso,
  (SELECT MEASURE(`Aberturas do painel publicado`) + MEASURE(`Aberturas do rascunho`) FROM {S}.mv_finops_uso) AS aberturas_mv,
  (SELECT sum(custo_lista_usd) FROM {S}.uso_genie_diario) AS custo_genie_uso,
  (SELECT MEASURE(`Custo da Genie (USD)`) FROM {S}.mv_finops_uso) AS custo_genie_mv,
  (SELECT count(*) FROM {S}.focus_custo_uso WHERE BilledCost IS NULL OR EffectiveCost IS NULL OR ListCost IS NULL OR ContractedCost IS NULL
     OR ChargeCategory IS NULL OR ServiceName IS NULL OR ChargePeriodStart IS NULL OR BillingCurrency IS NULL) AS obrigatorias_nulas,
  (SELECT count(*) FROM {S}.focus_custo_uso WHERE PrincipalId IS NOT NULL) AS linhas_com_principal,
  (SELECT count(*) FROM {S}.focus_custo_uso WHERE (PrincipalId IS NOT NULL AND RequesterDetails IS NULL)
     OR NOT (PrincipalId <=> x_ExecutadoPor)
     OR (PrincipalId IS NOT NULL AND get_json_object(RequesterDetails, '$[0].key') <> 'Principal')) AS solicitante_fora_da_regra""", espera=1800)[0]
    f = {k: (float(v) if v is not None else None) for k, v in r.items()}
    def igual(a, b, tol=1e-6):
        return a is not None and b is not None and abs(a - b) <= tol * max(1, abs(a))
    checks = [
        ("linhas da base FOCUS = linhas do billing (até D-2)", f["linhas_focus"] == f["linhas_billing"], f"{f['linhas_focus']:.0f} = {f['linhas_billing']:.0f}"),
        ("custo FOCUS = uso × preço de lista (até D-2)", igual(f["custo_focus"], f["custo_billing"]), f"{f['custo_focus']:.4f} = {f['custo_billing']:.4f}"),
        ("custo por funcionalidade = FOCUS", igual(f["custo_funcionalidade"], f["custo_focus_total"]), f"{f['custo_funcionalidade']:.4f}"),
        # até D-2: entre duas atualizações da tabela do rateio (N106), o SQL das horas novas só está na FOCUS
        ("custo por projeto (com rateio SQL) = FOCUS (até D-2)", igual(f["custo_projeto_corte"], f["custo_focus"]),
         f"{f['custo_projeto_corte']:.4f} = {f['custo_focus']:.4f}"),
        ("SQL rateado por consulta = SQL da FOCUS", igual(f["custo_sql_rateado"], f["custo_sql_focus"]), f"{f['custo_sql_rateado']:.4f} = {f['custo_sql_focus']:.4f}"),
        ("tabela do rateio = cálculo completo (até D-2, N106)", igual(f["custo_rateio_tabela"], f["custo_rateio_calc"]) and f["linhas_rateio_tabela"] == f["linhas_rateio_calc"],
         f"{f['custo_rateio_tabela']:.4f} = {f['custo_rateio_calc']:.4f}; {f['linhas_rateio_tabela']:.0f} = {f['linhas_rateio_calc']:.0f} linhas"),
        ("custo efetivo = system.billing.cost (até D-2)", igual(f["efetivo_focus"], f["efetivo_databricks"]),
         f"{f['efetivo_focus']:.4f} = {f['efetivo_databricks']:.4f}"),
        ("SQL: ativo + parado = custo da consulta, sem negativo", f["ativo_parado_negativo"] == 0 and abs(f["ativo_parado_dif"] if f["ativo_parado_dif"] is not None else 1) < 1e-6,
         f"diferença {f['ativo_parado_dif']}; {f['ativo_parado_negativo']:.0f} negativas"),
        ("SQL: ativo = attributed_cost, até 2% a menos (até D-2)", bool(f["ativo_databricks"]) and 0.98 <= (f["ativo_tabela"] or 0) / f["ativo_databricks"] <= 1 + 1e-6,
         f"{f['ativo_tabela'] or 0:.4f} de {f['ativo_databricks'] or 0:.4f}"),
        ("ServiceCategory só com valores da FOCUS", f["categoria_fora_da_focus"] == 0, f"{f['categoria_fora_da_focus']:.0f} linhas fora"),
        ("colunas obrigatórias sem nulo", f["obrigatorias_nulas"] == 0, f"{f['obrigatorias_nulas']:.0f} linhas com nulo"),
        ("FOCUS 1.5: PrincipalId = quem rodou, com RequesterDetails (C34)", f["solicitante_fora_da_regra"] == 0,
         f"{f['linhas_com_principal']:.0f} linhas com principal; {f['solicitante_fora_da_regra']:.0f} fora da regra"),
        ("mv_finops_uso: perguntas = uso_genie_diario", igual(f["perguntas_mv"], f["perguntas_uso"]) and igual(f["perguntas_canais_mv"], f["perguntas_uso"]),
         f"{f['perguntas_mv']:.0f} = {f['perguntas_uso']:.0f}; pessoas + automação = {f['perguntas_canais_mv']:.0f}"),
        ("mv_finops_uso: aberturas = uso_paineis_diario", igual(f["aberturas_mv"], f["aberturas_uso"]), f"{f['aberturas_mv']:.0f} = {f['aberturas_uso']:.0f}"),
        ("mv_finops_uso: custo da Genie = uso_genie_diario", igual(f["custo_genie_mv"], f["custo_genie_uso"]),
         f"{f['custo_genie_mv']:.4f} = {f['custo_genie_uso']:.4f}"),
    ]
    checks += checks_executivos(f["custo_focus_total"])
    f.update(EXEC_TOTAIS)
    for nome, ok, det in checks:
        erros += not ok
        print(f"  {'ok  ' if ok else 'ERRO'}  {nome:46} {det}")
    (AQUI / "conferencia.json").write_text(json.dumps({"contagem_das_visoes": "feita" if contar else "pulada (--sem-contagem)", "totais": f, "checks": [{"check": n, "ok": bool(o), "detalhe": d} for n, o, d in checks]},
                                                      ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("conferência:", "ok" if not erros else f"{erros} problema(s)")
    return erros


if __name__ == "__main__":
    acao = sys.argv[1] if len(sys.argv) > 1 else "gerar"
    try:
        {"ativos": cmd_ativos, "gerar": cmd_gerar, "aplicar": lambda: cmd_aplicar(sys.argv[2:]),
         "materializar": lambda: cmd_materializar(sys.argv[2:])}.get(acao, lambda: None)()
        if acao == "conferir":
            sys.exit(1 if cmd_conferir("--sem-contagem" not in sys.argv) else 0)
        if acao not in ("ativos", "gerar", "aplicar", "conferir", "materializar"):
            sys.exit(__doc__)
    except CotaEsgotada as e:
        sys.exit(f"warehouse indisponível (cota diária do Free Edition): {e}")

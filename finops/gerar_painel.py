#!/usr/bin/env python3
"""Painel AI/BI "pos_venda · FinOps" e os alertas SQL de custo e de regressão de consulta, sobre pos_venda.finops.

  python3 finops/gerar_painel.py   -> src/pos_venda_finops.lvdash.json e resources/finops.yml (+ conferência da estrutura)

Desenho em finops/PLANO_EXECUTIVO.md, aprovado pelo dono em 12/12/2026:
  - seis páginas: Executivo (diretor de dados), Área usuária (diretor da área), Consumo (cientistas e analistas),
    Anomalias e Forecast, Consultas e Erros (plataforma e squads);
  - D1: o consumo por pessoa aparece só pelo pseudônimo; o e-mail fica na visão, com a tag dado_pessoal, e nenhum dataset
    o seleciona (o painel é publicado com a credencial embutida, C32: quem vê lê pela credencial de quem publicou);
  - D3: o forecast é o ai_forecast da visão forecast_custo;
  - D4: os dois alertas nascem pausados (R7) e rodam uma vez por dia (PLT06).
As consultas usam nomes simples (dataset_catalog = pos_venda, dataset_schema = finops no bundle). As visões são geradas
por finops/gerar_finops.py. Cores: só de docs/marca/marca.json (ainda não é a marca da empresa).
"""
import json
import re
import pathlib
import sys

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(RAIZ / "docs" / "marca"))
sys.path.insert(0, str(AQUI))
import marca as M  # noqa: E402  fonte única das cores (docs/marca/marca.json); ainda não é a marca da empresa
from gerar_finops import ANOM_FATOR, FORECAST_DIAS, REG_ALERTA_RAZAO, REG_BASE_ATE, REG_BASE_DE, REG_FATOR, REG_RECENTE  # noqa: E402

PAINEL = AQUI / "src" / "pos_venda_finops.lvdash.json"
SAIDA_YML = AQUI / "resources" / "finops.yml"
PAINEL_NOME = "pos_venda · FinOps"
FUSO = "America/Sao_Paulo"
PROJETO_AREA = "pos_venda"     # projeto padrão da página Área usuária
ALERTAS = [
    # chave, nome, resumo, descrição, visão, coluna, cron (horário de Brasília)
    ("alerta_custo_anomalo", "pos_venda · FinOps: custo anômalo ontem", "Custo do workspace anômalo ontem",
     f"Ontem o custo de lista passou de {ANOM_FATOR} vez a média dos 7 dias anteriores (no total ou numa funcionalidade). "
     "Veja pos_venda.finops.alerta_custo (o que puxou o aumento) e a página Anomalias e Forecast do painel.",
     "alerta_custo", "itens", "0 10 7 * * ?"),
    ("alerta_regressao_consulta", "pos_venda · FinOps: consulta mais lenta que a própria linha de base",
     "Consulta do pos_venda mais lenta que a própria linha de base",
     f"Uma consulta do pos_venda ficou com o p50 dos últimos {REG_RECENTE} dias {REG_ALERTA_RAZAO} vezes ou mais o da própria linha de base "
     f"({REG_BASE_DE} a {REG_BASE_ATE} dias atrás). Veja pos_venda.finops.alerta_regressao e a página Consultas do painel.",
     "alerta_regressao", "consultas", "0 15 7 * * ?"),
]

USD = {"type": "number-currency", "currencyCode": "USD", "abbreviation": "compact", "decimalPlaces": {"type": "max", "places": 2}}
USD4 = {"type": "number-currency", "currencyCode": "USD", "decimalPlaces": {"type": "max", "places": 4}}
NUM = {"type": "number", "decimalPlaces": {"type": "max", "places": 2}}
INT = {"type": "number", "abbreviation": "compact", "decimalPlaces": {"type": "max", "places": 1}}
MES_ATUAL = "CAST(date_trunc('MONTH', current_date()) AS DATE)"


# ------------------------------------------------------------------------------------------------ peças
def campo(c):
    return {"name": c, "expression": f"`{c}`"}


def pos(x, y, w, h):
    return {"x": x, "y": y, "width": w, "height": h}


def frame(titulo, descricao=None):
    f = {"showTitle": True, "title": titulo}
    if descricao:
        f.update({"showDescription": True, "description": descricao})
    return f


def texto(nome, linhas, p):
    # o AI/BI junta as linhas sem separador: sem o "\n" e a linha em branco, o título e o parágrafo viram um título só
    # (e o painel publicado difere do arquivo). Mesmo formato de paineis_financeiros/gerar_paineis.py.
    out = []
    for i, linha in enumerate(linhas):
        if i:
            out.append("\n")
        out.append(linha if linha.endswith("\n") or i == len(linhas) - 1 else linha + "\n")
    return {"widget": {"name": nome, "multilineTextboxSpec": {"lines": out}}, "position": p}


def contador(nome, ds, coluna, titulo, p, fmt=None, descricao=None):
    enc = {"value": {"fieldName": coluna, "displayName": titulo}}
    if fmt:
        enc["value"]["format"] = fmt
    return {"widget": {"name": nome, "queries": [{"name": "main_query", "query": {"datasetName": ds, "fields": [campo(coluna)], "disaggregated": True}}],
                       "spec": {"version": 2, "widgetType": "counter", "encodings": enc, "frame": frame(titulo, descricao)}},
            "position": p}


def tabela(nome, ds, colunas, titulo, p, descricao=None):
    """colunas: lista de (coluna, rótulo, formato|None)."""
    enc = {"columns": [dict({"fieldName": c, "displayName": r}, **({"format": f} if f else {})) for c, r, f in colunas]}
    return {"widget": {"name": nome, "queries": [{"name": "main_query", "query": {"datasetName": ds, "fields": [campo(c) for c, *_ in colunas],
                                                                                "disaggregated": True}}],
                       "spec": {"version": 2, "widgetType": "table", "encodings": enc, "frame": frame(titulo, descricao)}},
            "position": p}


def barras_empilhadas(nome, ds, x, y, cor, titulo, p, x_rotulo, y_rotulo, cor_rotulo, fmt=USD, descricao=None):
    fy = {"name": f"sum({y})", "expression": f"SUM(`{y}`)"}
    enc = {"x": {"fieldName": x, "scale": {"type": "categorical", "sort": {"by": "alphabetical"}}, "displayName": x_rotulo},
           "y": {"fieldName": fy["name"], "scale": {"type": "quantitative"}, "displayName": y_rotulo, "format": fmt},
           "color": {"fieldName": cor, "scale": {"type": "categorical"}, "displayName": cor_rotulo}}
    return {"widget": {"name": nome, "queries": [{"name": "main_query", "query": {"datasetName": ds, "fields": [campo(x), fy, campo(cor)],
                                                                                "disaggregated": False}}],
                       "spec": {"version": 3, "widgetType": "bar", "encodings": enc, "frame": frame(titulo, descricao)}},
            "position": p}


def barras_agrupadas(nome, ds, x, ys, titulo, p, x_rotulo, fmt=INT, descricao=None):
    """ys: lista de (coluna, rótulo)."""
    fys = [{"name": f"sum({c})", "expression": f"SUM(`{c}`)"} for c, _ in ys]
    enc = {"x": {"fieldName": x, "scale": {"type": "categorical", "sort": {"by": "alphabetical"}}, "displayName": x_rotulo},
           "y": {"scale": {"type": "quantitative"}, "format": fmt,
                 "fields": [{"fieldName": f["name"], "displayName": r} for f, (_, r) in zip(fys, ys)]}}
    return {"widget": {"name": nome, "queries": [{"name": "main_query", "query": {"datasetName": ds, "fields": [campo(x)] + fys, "disaggregated": False}}],
                       "spec": {"version": 3, "widgetType": "bar", "encodings": enc, "frame": frame(titulo, descricao)}},
            "position": p}


def linhas(nome, ds, x, ys, titulo, p, x_rotulo, fmt=USD, descricao=None):
    """Linhas no mesmo eixo (sem eixo duplo, A07). ys: lista de (coluna, rótulo)."""
    fys = [{"name": f"sum({c})", "expression": f"SUM(`{c}`)"} for c, _ in ys]
    enc = {"x": {"fieldName": x, "scale": {"type": "temporal"}, "displayName": x_rotulo},
           "y": {"scale": {"type": "quantitative"}, "format": fmt,
                 "fields": [{"fieldName": f["name"], "displayName": r} for f, (_, r) in zip(fys, ys)]}}
    return {"widget": {"name": nome, "queries": [{"name": "main_query", "query": {"datasetName": ds, "fields": [campo(x)] + fys, "disaggregated": False}}],
                       "spec": {"version": 3, "widgetType": "line", "encodings": enc, "frame": frame(titulo, descricao)}},
            "position": p}


def filtro(nome, coluna, datasets, titulo, p):
    qs = [{"name": f"f_{coluna}_{d}", "query": {"datasetName": d, "fields": [campo(coluna)], "disaggregated": False}} for d in datasets]
    enc = {"fields": [{"fieldName": coluna, "displayName": titulo, "queryName": q["name"]} for q in qs]}
    return {"widget": {"name": nome, "queries": qs, "spec": {"version": 2, "widgetType": "filter-multi-select", "encodings": enc,
                                                              "frame": frame(titulo)}}, "position": p}


# ------------------------------------------------------------------------------------------------ datasets
def datasets():
    return [
        # Executivo
        ("ds_exec_kpi", "Executivo: mês corrente, previsão e mês anterior", f"""WITH t AS (
  SELECT mes, custo_lista_usd, previsao_fim_mes_usd, previsao_min_usd, previsao_max_usd FROM exec_custo_mensal WHERE projeto = 'Total'),
a AS (SELECT custo_lista_usd, previsao_fim_mes_usd, previsao_min_usd, previsao_max_usd FROM t WHERE mes = {MES_ATUAL}),
b AS (SELECT custo_lista_usd FROM t WHERE mes = add_months({MES_ATUAL}, -1))
SELECT a.custo_lista_usd AS custo_mes, a.previsao_fim_mes_usd AS previsao, a.previsao_min_usd AS previsao_min, a.previsao_max_usd AS previsao_max,
  b.custo_lista_usd AS mes_anterior,
  round(100 * (a.previsao_fim_mes_usd - b.custo_lista_usd) / nullif(b.custo_lista_usd, 0), 1) AS previsao_vs_anterior_pct,
  (SELECT round(100 * sum(CASE WHEN tipo_time = 'não atribuído' THEN custo_lista_usd ELSE 0 END) / nullif(sum(custo_lista_usd), 0), 1)
   FROM exec_custo_mensal WHERE projeto <> 'Total' AND mes = {MES_ATUAL}) AS sem_dono_pct
FROM a LEFT JOIN b ON true"""),
        ("ds_exec_mensal", "Executivo: custo mensal por projeto (6 meses)", f"""WITH m AS (
  SELECT mes, projeto, custo_lista_usd FROM exec_custo_mensal WHERE projeto <> 'Total' AND mes >= add_months({MES_ATUAL}, -5)),
r AS (SELECT projeto, row_number() OVER (ORDER BY sum(custo_lista_usd) DESC) AS posicao FROM m GROUP BY projeto)
SELECT date_format(m.mes, 'yyyy-MM') AS mes, CASE WHEN r.posicao <= 6 THEN m.projeto ELSE 'outros' END AS projeto, sum(m.custo_lista_usd) AS custo_lista_usd
FROM m JOIN r ON r.projeto = m.projeto GROUP BY ALL"""),
        ("ds_exec_diario", "Executivo: custo diário realizado e previsto", f"""SELECT x_DataUso AS dia, sum(ListCost) AS realizado, CAST(NULL AS DOUBLE) AS previsto,
  CAST(NULL AS DOUBLE) AS minimo, CAST(NULL AS DOUBLE) AS maximo
FROM focus_custo_uso WHERE x_DataUso >= date_sub(current_date(), 45) AND x_DataUso < current_date() GROUP BY x_DataUso
UNION ALL
SELECT dia, CAST(NULL AS DOUBLE), previsto_usd, minimo_usd, maximo_usd FROM forecast_custo WHERE serie = 'Total'"""),
        ("ds_exec_projetos", "Executivo: projetos no mês corrente", f"""SELECT projeto, time, tipo_time, custo_lista_usd, custo_mes_anterior_usd, variacao_mensal_pct, pct_do_mes, dias_com_custo
FROM exec_custo_mensal WHERE projeto <> 'Total' AND mes = {MES_ATUAL} ORDER BY custo_lista_usd DESC"""),
        # Área usuária
        ("ds_area_kpi", f"Área usuária: {PROJETO_AREA} no mês corrente", f"""SELECT custo_lista_usd, variacao_mensal_pct, custo_por_pergunta_usd, custo_por_abertura_usd, custo_por_consulta_usd,
  custo_por_execucao_usd
FROM exec_area_usuaria WHERE projeto = '{PROJETO_AREA}' AND mes = {MES_ATUAL}"""),
        ("ds_area_mes", "Área usuária: custo e uso por projeto e mês (6 meses)", f"""SELECT date_format(mes, 'yyyy-MM') AS mes, projeto, time, custo_lista_usd, custo_sql_usd, custo_jobs_usd, custo_apps_usd,
  custo_genie_usd, custo_lakebase_usd, custo_outros_usd, perguntas_genie_ui, perguntas_genie_api, aberturas_publicado, aberturas_rascunho,
  consultas, execucoes_job, dias_app, custo_por_pergunta_usd, custo_por_abertura_usd, custo_por_consulta_usd, custo_por_execucao_usd
FROM exec_area_usuaria WHERE tipo_time = 'squad' AND mes >= add_months({MES_ATUAL}, -5)"""),
        # Consumo (D1: só o pseudônimo; a coluna consumidor, com e-mail, nunca é selecionada)
        ("ds_consumo_kpi", "Consumo: últimos 30 dias", """SELECT count(DISTINCT CASE WHEN tipo_consumidor = 'pessoa' THEN consumidor_pseudonimo END) AS pessoas,
  count(DISTINCT CASE WHEN tipo_consumidor = 'service principal' THEN consumidor_pseudonimo END) AS service_principals,
  sum(consultas) AS consultas, round(100 * sum(falhas) / nullif(sum(consultas), 0), 2) AS taxa_falha_pct, sum(custo_total_usd) AS custo_total_usd
FROM consumo_por_pessoa WHERE dia >= date_sub(current_date(), 30)"""),
        ("ds_consumo", "Consumo por consumidor (pseudônimo), últimos 30 dias", """SELECT consumidor_pseudonimo, tipo_consumidor, sum(consultas) AS consultas, sum(falhas) AS falhas,
  round(100 * sum(falhas) / nullif(sum(consultas), 0), 2) AS taxa_falha_pct, round(sum(gb_lidos), 2) AS gb_lidos, sum(custo_sql_usd) AS custo_sql_usd,
  sum(custo_direto_usd) AS custo_direto_usd, sum(custo_total_usd) AS custo_total_usd, sum(perguntas_genie_ui) AS perguntas_genie_ui,
  sum(perguntas_genie_api) AS perguntas_genie_api, sum(aberturas_paineis) AS aberturas_paineis
FROM consumo_por_pessoa WHERE dia >= date_sub(current_date(), 30) GROUP BY ALL ORDER BY custo_total_usd DESC"""),
        ("ds_consumo_dia", "Consumo por dia e tipo de consumidor (60 dias)", """SELECT dia, tipo_consumidor, sum(custo_total_usd) AS custo_total_usd, sum(consultas) AS consultas
FROM consumo_por_pessoa WHERE dia >= date_sub(current_date(), 60) GROUP BY ALL"""),
        # Anomalias e Forecast
        ("ds_anom_kpi", "Anomalias e forecast: resumo", f"""SELECT (SELECT count(DISTINCT dia) FROM anomalia_impacto) AS dias_anomalos,
  (SELECT count(*) FROM alerta_custo) AS itens_alerta,
  (SELECT sum(previsto_usd) FROM forecast_custo WHERE serie = 'Total') AS previsto_30d,
  (SELECT sum(maximo_usd) FROM forecast_custo WHERE serie = 'Total') AS previsto_30d_max"""),
        ("ds_custo_dia", "Custo diário e média dos 7 dias anteriores (90 dias)", """WITH t AS (
  SELECT x_DataUso AS dia, sum(ListCost) AS custo FROM focus_custo_uso
  WHERE x_DataUso >= date_sub(current_date(), 97) AND x_DataUso < current_date() GROUP BY x_DataUso),
m AS (SELECT dia, custo, sum(custo) OVER (ORDER BY unix_date(dia) RANGE BETWEEN 7 PRECEDING AND 1 PRECEDING) / 7 AS media_7d FROM t)
SELECT dia, custo, media_7d FROM m WHERE dia >= date_sub(current_date(), 90)"""),
        ("ds_anomalias", "O que puxou cada dia anômalo (3 maiores por dimensão)", """SELECT dia, motivo, custo_dia_usd, media_7d_usd, dimensao, item, delta_usd, pct_do_delta
FROM anomalia_impacto WHERE posicao <= 3 AND delta_usd > 0 ORDER BY dia DESC, dimensao, posicao"""),
        ("ds_forecast_serie", f"Forecast dos próximos {FORECAST_DIAS} dias por série", """SELECT serie, sum(previsto_usd) AS previsto_usd, sum(minimo_usd) AS minimo_usd, sum(maximo_usd) AS maximo_usd,
  max(metodo) AS metodo
FROM forecast_custo GROUP BY serie ORDER BY CASE WHEN serie = 'Total' THEN 0 ELSE 1 END, previsto_usd DESC"""),
        # Consultas
        ("ds_reg_kpi", "Consultas: resumo da regressão", """SELECT count(*) AS assinaturas, count_if(regressao) AS regressoes,
  count_if(regressao AND projeto = 'pos_venda') AS regressoes_pos_venda, (SELECT count(*) FROM alerta_regressao) AS consultas_alerta
FROM consultas_regressao"""),
        ("ds_regressao", "Consultas mais lentas que a própria linha de base", """SELECT assinatura, origem, projeto, tabelas, execucoes_base, execucoes_recente, p50_base_s, p50_recente_s, razao_p50,
  p95_base_s, p95_recente_s, gb_por_execucao_base, gb_por_execucao_recente, fila_media_recente_s, provavel_causa, exemplo_statement_id
FROM consultas_regressao WHERE regressao ORDER BY razao_p50 DESC"""),
        ("ds_latencia", "Consultas no warehouse por origem (30 dias)", """SELECT origem, sum(execucoes) AS execucoes, sum(falhas) AS falhas,
  round(100 * sum(falhas) / nullif(sum(execucoes), 0), 2) AS taxa_falha_pct, round(max(duracao_p95_s), 2) AS pior_p95_diario_s,
  round(avg(duracao_p50_s), 2) AS p50_medio_s, round(avg(fila_media_s), 2) AS fila_media_s, sum(custo_lista_usd) AS custo_lista_usd,
  sum(custo_ativo_usd) AS custo_ativo_usd, sum(custo_parado_usd) AS custo_parado_usd
FROM uso_consultas_diario WHERE dia >= date_sub(current_date(), 30) GROUP BY origem ORDER BY execucoes DESC"""),
        # Erros
        ("ds_erros_kpi", "Erros: semana passada × anterior e alertas SQL", """WITH s AS (SELECT date_sub(CAST(date_trunc('WEEK', current_date()) AS DATE), 7) AS passada)
SELECT (SELECT sum(falhas) FROM erros_tendencia, s WHERE semana = s.passada) AS falhas_semana,
  (SELECT sum(falhas_semana_anterior) FROM erros_tendencia, s WHERE semana = s.passada) AS falhas_anterior,
  (SELECT round(100 * (sum(falhas) - sum(falhas_semana_anterior)) / nullif(sum(falhas_semana_anterior), 0), 1) FROM erros_tendencia, s
   WHERE semana = s.passada) AS variacao_pct,
  (SELECT round(100 * sum(falhas) / nullif(sum(execucoes), 0), 1) FROM uso_consultas_diario
   WHERE origem = 'Alerta SQL' AND dia >= date_sub(current_date(), 30)) AS falha_alertas_pct"""),
        ("ds_erros_semana", "Falhas por semana e origem", """WITH t AS (SELECT origem, row_number() OVER (ORDER BY sum(falhas) DESC) AS posicao FROM erros_tendencia GROUP BY origem)
SELECT date_format(e.semana, 'yyyy-MM-dd') AS semana, CASE WHEN t.posicao <= 7 THEN e.origem ELSE 'outras' END AS origem, sum(e.falhas) AS falhas
FROM erros_tendencia e JOIN t ON t.origem = e.origem GROUP BY ALL"""),
        ("ds_erros_tipo", "Tipos de erro da semana passada × anterior", """SELECT tipo_erro, origem, falhas, falhas_semana_anterior, variacao_falhas, variacao_pct, taxa_falha_pct, exemplo_statement_id
FROM erros_tendencia WHERE semana = date_sub(CAST(date_trunc('WEEK', current_date()) AS DATE), 7)
ORDER BY falhas DESC LIMIT 15"""),
    ]


# ------------------------------------------------------------------------------------------------ páginas
def paginas():
    P = []
    P.append(("executivo", "Executivo", [
        texto("h_exec", ["## Custo do workspace · visão do diretor de dados",
                         "Custo a preço de lista (USD; o Free Edition não fatura). O SQL warehouse entra rateado por consulta. A previsão de fim de mês "
                         f"soma o realizado até ontem ao forecast diário (ai_forecast) dos dias que faltam; a faixa é conservadora."], pos(0, 0, 12, 2)),
        contador("k_exec_mes", "ds_exec_kpi", "custo_mes", "Custo do mês até hoje", pos(0, 2, 2, 3), USD),
        contador("k_exec_prev", "ds_exec_kpi", "previsao", "Previsão de fim de mês", pos(2, 2, 2, 3), USD),
        contador("k_exec_min", "ds_exec_kpi", "previsao_min", "Previsão: mínimo", pos(4, 2, 2, 3), USD),
        contador("k_exec_max", "ds_exec_kpi", "previsao_max", "Previsão: máximo", pos(6, 2, 2, 3), USD),
        contador("k_exec_ant", "ds_exec_kpi", "mes_anterior", "Mês anterior (fechado)", pos(8, 2, 2, 3), USD),
        contador("k_exec_semdono", "ds_exec_kpi", "sem_dono_pct", "Sem dono no mês (%)", pos(10, 2, 2, 3), NUM,
                 "Parte do custo do mês sem regra de atribuição (projeto 'não atribuído')."),
        barras_empilhadas("g_exec_mensal", "ds_exec_mensal", "mes", "custo_lista_usd", "projeto", "Custo mensal por projeto", pos(0, 5, 6, 7),
                          "Mês", "Custo de lista (USD)", "Projeto", descricao="Seis meses; os projetos além dos 6 maiores entram em 'outros'."),
        linhas("g_exec_diario", "ds_exec_diario", "dia", [("realizado", "Realizado"), ("previsto", "Previsto"), ("minimo", "Previsto: mínimo"),
                                                         ("maximo", "Previsto: máximo")],
               f"Custo diário: 45 dias realizados e {FORECAST_DIAS} previstos", pos(6, 5, 6, 7), "Dia"),
        tabela("t_exec_projetos", "ds_exec_projetos", [("projeto", "Projeto", None), ("time", "Time", None), ("tipo_time", "Tipo", None),
                                                       ("custo_lista_usd", "Custo no mês", USD), ("custo_mes_anterior_usd", "Mês anterior", USD),
                                                       ("variacao_mensal_pct", "Variação (%)", NUM), ("pct_do_mes", "Parte do mês (%)", NUM),
                                                       ("dias_com_custo", "Dias com custo", None)],
               "Projetos no mês corrente", pos(0, 12, 12, 6), "A variação compara o mês corrente (incompleto) com o mês anterior inteiro."),
    ]))
    P.append(("area_usuaria", "Área usuária", [
        texto("h_area", [f"## Custo e uso por área · {PROJETO_AREA} nos cartões",
                         "Os cartões são do projeto pos_venda no mês corrente. Os gráficos e a tabela mostram os squads; use o filtro de projeto. "
                         "Custo unitário: o custo da funcionalidade dividido pelo uso (pergunta à Genie, abertura de painel, consulta, execução de job)."],
              pos(0, 0, 12, 2)),
        contador("k_area_custo", "ds_area_kpi", "custo_lista_usd", "Custo do mês", pos(0, 2, 2, 3), USD),
        contador("k_area_var", "ds_area_kpi", "variacao_mensal_pct", "Variação sobre o mês anterior (%)", pos(2, 2, 2, 3), NUM),
        contador("k_area_pergunta", "ds_area_kpi", "custo_por_pergunta_usd", "Custo por pergunta à Genie", pos(4, 2, 2, 3), USD4),
        contador("k_area_abertura", "ds_area_kpi", "custo_por_abertura_usd", "Custo por abertura de painel", pos(6, 2, 2, 3), USD4),
        contador("k_area_consulta", "ds_area_kpi", "custo_por_consulta_usd", "Custo por consulta", pos(8, 2, 2, 3), USD4),
        contador("k_area_job", "ds_area_kpi", "custo_por_execucao_usd", "Custo por execução de job", pos(10, 2, 2, 3), USD4),
        filtro("f_area_projeto", "projeto", ["ds_area_mes"], "Projeto", pos(0, 5, 12, 1)),
        barras_agrupadas("g_area_genie", "ds_area_mes", "mes", [("perguntas_genie_ui", "Pessoas (UI)"), ("perguntas_genie_api", "Automação e avaliações (API)")],
                         "Perguntas à Genie: pessoas × automação", pos(0, 6, 6, 6), "Mês"),
        barras_agrupadas("g_area_paineis", "ds_area_mes", "mes", [("aberturas_publicado", "Painel publicado"), ("aberturas_rascunho", "Rascunho")],
                         "Aberturas de painel: publicado × rascunho", pos(6, 6, 6, 6), "Mês",
                         descricao="Consumo de negócio é o publicado; o rascunho é edição."),
        tabela("t_area", "ds_area_mes", [("mes", "Mês", None), ("projeto", "Projeto", None), ("custo_lista_usd", "Custo", USD),
                                         ("custo_sql_usd", "SQL", USD), ("custo_jobs_usd", "Jobs", USD), ("custo_apps_usd", "Apps", USD),
                                         ("custo_genie_usd", "Genie", USD), ("custo_lakebase_usd", "Lakebase", USD), ("consultas", "Consultas", None),
                                         ("execucoes_job", "Execuções de job", None), ("dias_app", "Dias de app", None),
                                         ("custo_por_consulta_usd", "Por consulta", USD4), ("custo_por_pergunta_usd", "Por pergunta", USD4),
                                         ("custo_por_abertura_usd", "Por abertura", USD4), ("custo_por_execucao_usd", "Por execução", USD4)],
               "Custo, uso e custo unitário por projeto e mês", pos(0, 12, 12, 7)),
    ]))
    P.append(("consumo", "Consumo", [
        texto("h_consumo", ["## Consumo por pessoa e service principal (últimos 30 dias)",
                            "Cada consumidor aparece por um **pseudônimo** estável (pessoa- ou sp- e 6 caracteres do sha2); o e-mail não sai no painel (decisão "
                            "do dono, D1). Consultas e custo SQL são do warehouse, rateado por consulta; custo direto é o que a pessoa rodou fora dele."],
              pos(0, 0, 12, 2)),
        contador("k_consumo_pessoas", "ds_consumo_kpi", "pessoas", "Pessoas", pos(0, 2, 2, 3)),
        contador("k_consumo_sp", "ds_consumo_kpi", "service_principals", "Service principals", pos(2, 2, 2, 3)),
        contador("k_consumo_consultas", "ds_consumo_kpi", "consultas", "Consultas no warehouse", pos(4, 2, 3, 3), INT),
        contador("k_consumo_falha", "ds_consumo_kpi", "taxa_falha_pct", "Consultas com falha (%)", pos(7, 2, 2, 3), NUM),
        contador("k_consumo_custo", "ds_consumo_kpi", "custo_total_usd", "Custo atribuído a consumidores", pos(9, 2, 3, 3), USD),
        tabela("t_consumo", "ds_consumo", [("consumidor_pseudonimo", "Consumidor", None), ("tipo_consumidor", "Tipo", None),
                                           ("consultas", "Consultas", None), ("falhas", "Falhas", None), ("taxa_falha_pct", "Falha (%)", NUM),
                                           ("gb_lidos", "GB lidos", NUM), ("custo_sql_usd", "Custo SQL", USD), ("custo_direto_usd", "Custo direto", USD),
                                           ("custo_total_usd", "Custo total", USD), ("perguntas_genie_ui", "Genie (UI)", None),
                                           ("perguntas_genie_api", "Genie (API)", None), ("aberturas_paineis", "Aberturas de painel", None)],
               "Consumo por consumidor", pos(0, 5, 12, 6)),
        barras_empilhadas("g_consumo_dia", "ds_consumo_dia", "dia", "custo_total_usd", "tipo_consumidor", "Custo por dia e tipo de consumidor",
                          pos(0, 11, 12, 6), "Dia", "Custo de lista (USD)", "Tipo"),
    ]))
    P.append(("anomalias", "Anomalias e Forecast", [
        texto("h_anom", ["## Anomalias de custo e forecast",
                         f"Dia anômalo: o total do dia passa de {ANOM_FATOR} vez a média dos 7 dias anteriores e de US$ 1, ou uma funcionalidade passa. "
                         "A tabela abre o aumento do dia por funcionalidade, recurso, projeto e consumidor (pseudônimo): em cada dimensão, os deltas "
                         f"somam o aumento do dia. O forecast é o ai_forecast de {FORECAST_DIAS} dias sobre 90 dias de histórico."], pos(0, 0, 12, 2)),
        contador("k_anom_dias", "ds_anom_kpi", "dias_anomalos", "Dias anômalos (90 dias)", pos(0, 2, 3, 3)),
        contador("k_anom_alerta", "ds_anom_kpi", "itens_alerta", "Itens no alerta de ontem", pos(3, 2, 3, 3), descricao="Vazio (0) é o dia bom."),
        contador("k_anom_prev", "ds_anom_kpi", "previsto_30d", f"Previsto nos próximos {FORECAST_DIAS} dias", pos(6, 2, 3, 3), USD),
        contador("k_anom_prev_max", "ds_anom_kpi", "previsto_30d_max", "Previsto: máximo", pos(9, 2, 3, 3), USD),
        linhas("g_anom_dia", "ds_custo_dia", "dia", [("custo", "Custo do dia"), ("media_7d", "Média dos 7 dias anteriores")],
               "Custo diário e média dos 7 dias anteriores", pos(0, 5, 12, 6), "Dia"),
        tabela("t_anom", "ds_anomalias", [("dia", "Dia", None), ("motivo", "Motivo", None), ("custo_dia_usd", "Custo do dia", USD),
                                          ("media_7d_usd", "Média 7 dias", USD), ("dimensao", "Dimensão", None), ("item", "Item", None),
                                          ("delta_usd", "Aumento (US$)", USD4), ("pct_do_delta", "Parte do aumento (%)", NUM)],
               "O que puxou cada dia anômalo", pos(0, 11, 8, 8), "Os 3 itens que mais subiram em cada dimensão."),
        tabela("t_forecast", "ds_forecast_serie", [("serie", "Série", None), ("previsto_usd", "Previsto", USD), ("minimo_usd", "Mínimo", USD),
                                                   ("maximo_usd", "Máximo", USD), ("metodo", "Método", None)],
               f"Forecast dos próximos {FORECAST_DIAS} dias", pos(8, 11, 4, 8),
               "A soma das funcionalidades não precisa bater com o Total: cada série tem o seu modelo."),
    ]))
    P.append(("consultas", "Consultas", [
        texto("h_cons", ["## Consultas mais lentas que elas mesmas",
                         f"A mesma consulta (assinatura do texto sem comentários, literais e números; o texto não sai) com o p50 dos últimos {REG_RECENTE} "
                         f"dias comparado com a sua própria linha de base ({REG_BASE_DE} a {REG_BASE_ATE} dias atrás). Regressão: mais de {REG_FATOR} vez "
                         "e mais de 1 s. Para ver a consulta, abra o exemplo no Query History."], pos(0, 0, 12, 2)),
        contador("k_cons_assin", "ds_reg_kpi", "assinaturas", "Consultas com linha de base", pos(0, 2, 3, 3)),
        contador("k_cons_reg", "ds_reg_kpi", "regressoes", "Regressões", pos(3, 2, 3, 3)),
        contador("k_cons_reg_pv", "ds_reg_kpi", "regressoes_pos_venda", "Regressões do pos_venda", pos(6, 2, 3, 3)),
        contador("k_cons_alerta", "ds_reg_kpi", "consultas_alerta", f"No alerta ({REG_ALERTA_RAZAO}× ou mais)", pos(9, 2, 3, 3)),
        tabela("t_regressao", "ds_regressao", [("assinatura", "Assinatura", None), ("origem", "Origem", None), ("projeto", "Projeto", None),
                                               ("tabelas", "Tabelas", None), ("execucoes_base", "Execuções (base)", None),
                                               ("execucoes_recente", "Execuções (7 dias)", None), ("p50_base_s", "p50 base (s)", NUM),
                                               ("p50_recente_s", "p50 agora (s)", NUM), ("razao_p50", "Razão", NUM),
                                               ("gb_por_execucao_base", "GB/exec. base", NUM), ("gb_por_execucao_recente", "GB/exec. agora", NUM),
                                               ("fila_media_recente_s", "Fila (s)", NUM), ("provavel_causa", "Causa provável", None),
                                               ("exemplo_statement_id", "Exemplo (statement_id)", None)],
               "Regressões", pos(0, 5, 12, 7)),
        barras_agrupadas("g_latencia", "ds_latencia", "origem", [("execucoes", "Execuções"), ("falhas", "Falhas")],
                         "Consultas e falhas no warehouse por origem (30 dias)", pos(0, 12, 12, 7), "Origem"),
        tabela("t_latencia", "ds_latencia", [("origem", "Origem", None), ("execucoes", "Execuções", None), ("taxa_falha_pct", "Falha (%)", NUM),
                                             ("p50_medio_s", "p50 médio (s)", NUM), ("pior_p95_diario_s", "Pior p95 diário (s)", NUM),
                                             ("fila_media_s", "Fila média (s)", NUM), ("custo_lista_usd", "Custo", USD),
                                             ("custo_ativo_usd", "Trabalhando", USD), ("custo_parado_usd", "Parado", USD)],
               "Latência e custo por origem (30 dias)", pos(0, 19, 12, 6),
               "Trabalhando: o warehouse rodando a consulta. Parado: ligado, esperando. As últimas horas ainda não separadas ficam só no custo."),
    ]))
    P.append(("erros", "Erros", [
        texto("h_erros", ["## Erros de consulta: semana × semana",
                          "Todas as computações (warehouse, jobs e notebooks serverless). O tipo é a classe do erro na mensagem; a mensagem não sai. "
                          "Os alertas SQL do bundle observabilidade-framework (só leitura) falham na maior parte das avaliações: o achado fica com o dono."],
               pos(0, 0, 12, 2)),
        contador("k_erros_semana", "ds_erros_kpi", "falhas_semana", "Falhas na semana passada", pos(0, 2, 3, 3), INT),
        contador("k_erros_ant", "ds_erros_kpi", "falhas_anterior", "Falhas na semana anterior", pos(3, 2, 3, 3), INT),
        contador("k_erros_var", "ds_erros_kpi", "variacao_pct", "Variação (%)", pos(6, 2, 3, 3), NUM),
        contador("k_erros_alertas", "ds_erros_kpi", "falha_alertas_pct", "Avaliações de alerta SQL com falha (%)", pos(9, 2, 3, 3), NUM,
                 "Últimos 30 dias, consultas de origem Alerta SQL no warehouse."),
        barras_empilhadas("g_erros_semana", "ds_erros_semana", "semana", "falhas", "origem", "Falhas por semana e origem", pos(0, 5, 12, 6),
                          "Semana (segunda-feira)", "Falhas", "Origem", fmt=INT),
        tabela("t_erros_tipo", "ds_erros_tipo", [("tipo_erro", "Tipo de erro", None), ("origem", "Origem", None), ("falhas", "Falhas", None),
                                                 ("falhas_semana_anterior", "Semana anterior", None), ("variacao_falhas", "Variação", None),
                                                 ("variacao_pct", "Variação (%)", NUM), ("taxa_falha_pct", "Falha na origem (%)", NUM),
                                                 ("exemplo_statement_id", "Exemplo (statement_id)", None)],
               "Tipos de erro da semana passada", pos(0, 11, 12, 7)),
    ]))
    return P


def painel():
    quebra = lambda s: [l + "\n" for l in s.split("\n")]  # noqa: E731
    return {
        "datasets": [{"name": n, "displayName": d, "queryLines": quebra(s)} for n, d, s in datasets()],
        "pages": [{"name": n, "displayName": d, "pageType": "PAGE_TYPE_CANVAS", "layoutVersion": "GRID_V1", "layout": L} for n, d, L in paginas()],
        "uiSettings": {"theme": M.tema_aibi()},
    }


def conferir_painel(p):
    """Estrutura, sem rede: campos × encodings, versões, datasets usados e grade de 12 colunas sem sobreposição nem buraco."""
    erros = []
    nomes_ds = {d["name"] for d in p["datasets"]}
    usados_ds = set()
    versoes = {"counter": 2, "table": 2, "bar": 3, "line": 3, "filter-multi-select": 2}
    for pg in p["pages"]:
        ocupado = {}
        for item in pg["layout"]:
            w, ps = item["widget"], item["position"]
            for yy in range(ps["y"], ps["y"] + ps["height"]):
                for xx in range(ps["x"], ps["x"] + ps["width"]):
                    if (xx, yy) in ocupado:
                        erros.append(f"{pg['name']}: {w['name']} sobrepõe {ocupado[(xx, yy)]} em ({xx},{yy})")
                    ocupado[(xx, yy)] = w["name"]
            if "spec" not in w:
                continue
            spec = w["spec"]
            if spec["version"] != versoes[spec["widgetType"]]:
                erros.append(f"{w['name']}: versão {spec['version']} para {spec['widgetType']}")
            for qq in w["queries"]:
                usados_ds.add(qq["query"]["datasetName"])
                if qq["query"]["datasetName"] not in nomes_ds:
                    erros.append(f"{w['name']}: dataset inexistente")
            campos = {f["name"] for qq in w["queries"] for f in qq["query"]["fields"]}
            enc = spec["encodings"]
            usados = [c["fieldName"] for c in enc.get("columns", [])]
            for k in ("x", "y", "color", "value"):
                if k in enc:
                    usados += [f["fieldName"] for f in enc[k].get("fields", [])] or [enc[k]["fieldName"]]
            usados += [f["fieldName"] for f in enc.get("fields", [])] if spec["widgetType"].startswith("filter") else []
            faltam = [u for u in usados if u not in campos]
            if faltam:
                erros.append(f"{w['name']}: encodings sem campo na consulta: {faltam}")
        altura = max(y for _, y in ocupado) + 1
        buracos = [(x, y) for y in range(altura) for x in range(12) if (x, y) not in ocupado]
        if buracos:
            erros.append(f"{pg['name']}: {len(buracos)} células vazias na grade, a primeira em {buracos[0]}")
    if nomes_ds - usados_ds:
        erros.append(f"datasets sem widget: {sorted(nomes_ds - usados_ds)}")
    for d in p["datasets"]:
        if re.search(r"\bconsumidor\b", "".join(d["queryLines"]).lower()):
            erros.append(f"{d['name']}: seleciona a coluna consumidor (e-mail); use consumidor_pseudonimo (D1)")
    return erros


def bundle_yml():
    alertas = ""
    for chave, nome, resumo, descr, visao, col, cron in ALERTAS:
        alertas += f"""
    {chave}:
      display_name: "{nome}"
      custom_summary: "{resumo}"
      custom_description: >-
        {descr}
      query_text: "SELECT count(*) AS {col} FROM pos_venda.finops.{visao}"
      warehouse_id: ${{var.warehouse_id}}
      evaluation:
        comparison_operator: GREATER_THAN
        source:
          name: {col}
          display: {col}
        threshold:
          value:
            double_value: 0
        empty_result_state: OK
        notification:
          notify_on_ok: false
          subscriptions:
            - user_email: ${{workspace.current_user.userName}}
      schedule:
        # 1 disparo por dia (regra PLT06: até 4), depois da carga das 05:00 e da sustentação das 06:20
        quartz_cron_schedule: "{cron}"
        timezone_id: {FUSO}
        pause_status: ${{var.alerta_status}}
"""
    return f"""# Gerado por finops/gerar_painel.py: não edite à mão.
resources:
  dashboards:
    painel_finops:
      display_name: "{PAINEL_NOME}"
      file_path: ../src/{PAINEL.name}
      warehouse_id: ${{var.warehouse_id}}
      # as consultas usam nomes simples de view; catálogo e schema vêm daqui
      dataset_catalog: pos_venda
      dataset_schema: finops
      embed_credentials: true

  alerts:{alertas}"""


def main():
    p = painel()
    erros = conferir_painel(p)
    if erros:
        sys.exit("painel com problema:\n  " + "\n  ".join(erros))
    PAINEL.parent.mkdir(parents=True, exist_ok=True)
    PAINEL.write_text(json.dumps(p, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    SAIDA_YML.parent.mkdir(parents=True, exist_ok=True)
    SAIDA_YML.write_text(bundle_yml(), encoding="utf-8")
    n = sum(len(pg["layout"]) for pg in p["pages"])
    print(f"{PAINEL.relative_to(RAIZ)}: {len(p['pages'])} páginas, {len(p['datasets'])} datasets, {n} widgets (estrutura ok); "
          f"{SAIDA_YML.relative_to(RAIZ)} (painel + {len(ALERTAS)} alertas pausados)")


if __name__ == "__main__":
    main()

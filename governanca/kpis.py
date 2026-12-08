"""Observabilidade semântica (lacuna 5 da diretoria de dados): o mesmo KPI dá o mesmo número em todo consumidor.

Cada KPI tem uma ficha (definição, fórmula, unidade, aditividade, contexto, dono, versão e testes) e uma consulta por
consumidor, todas no mesmo contexto:
- **gold** (a referência): o cálculo direto na tabela fato, sem camada semântica;
- **metric_view**: a medida governada da ontologia (`pos_venda.ontologia.mv_*`);
- **painel**: o dataset do painel AI/BI, como o `gerar_paineis.py` o publica;
- **powerbi**: a lógica das medidas DAX sobre as visões `pos_venda.bi` (o Power BI Desktop não se consulta daqui; a
  paridade do próprio Power BI fica no VALORES_DE_REFERENCIA.md do `gerar_powerbi.py referencia`);
- **genie**: o gabarito SQL da pergunta da Genie (a resposta da Genie é julgada contra ele pelo `genie.py avaliar`).

Quando não há gold simples (a taxa de recuperação por safra), a referência é a metric view.

    python3 governanca/kpis.py gerar      # sem rede: governanca/kpis.sql, governanca/kpis/FICHAS.md e kpis.json
    python3 governanca/kpis.py testar     # sem rede
    python3 governanca/kpis.py aplicar    # cota: fichas, consultas, histórico e visões em pos_venda.ontologia
    python3 governanca/kpis.py conferir   # cota: roda as consultas e compara com a referência (--gravar grava o histórico)

A conferência diária roda na sonda (tarefa `kpis`, `conformidade/src/kpis_diarios.py`), que lê as consultas publicadas.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import pathlib
import sys

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(RAIZ / "paineis_financeiros"))

PASTA = AQUI / "kpis"
SQL_ARQ = AQUI / "kpis.sql"
S = "pos_venda.ontologia"
G = "pos_venda.gold"
B = "pos_venda.bi"
FATO = f"{G}.fact_pagamento_pendente_snapshot"
MV_C = f"{S}.mv_carteira_em_aberto"
CONSUMIDORES = ["gold", "metric_view", "painel", "powerbi", "genie"]
# tolerância absoluta por unidade: meio centavo em R$, nada em contagem e 1e-6 em razão (0,0001 p.p.; as visões
# pos_venda.bi guardam a razão com 6 casas). Mais a relativa de 1e-9, para somas grandes em ponto flutuante.
TOLERANCIA = {"BRL": 0.005, "quantidade": 0.0, "percentual": 1e-6}
TOL_REL = 1e-9
FOTO_GOLD = f"data_referencia_sk = (SELECT max(data_referencia_sk) FROM {FATO})"
FOTO_BI = f"data_referencia = (SELECT max(data_referencia) FROM {B}.carteira_diaria)"


def painel(ds, expr, filtro=None):
    """Valor que o painel AI/BI mostra: a expressão do widget sobre o dataset publicado."""
    import gerar_paineis as gp
    corpo = "".join(gp.DS[ds]["queryLines"])
    return f"SELECT {expr} AS v FROM (\n{corpo}\n) AS ds" + (f" WHERE {filtro}" if filtro else "")


def genie(chave, coluna):
    """Valor do gabarito SQL da pergunta da Genie (a mesma consulta contra a qual a resposta da Genie é julgada)."""
    import genie as gn
    return f"SELECT {coluna} AS v FROM (\n{gn.B[chave][1]}\n) AS g"


def mv(medida, mv_=MV_C, filtro="`Foto mais recente` = true"):
    return f"SELECT MEASURE(`{medida}`) AS v FROM {mv_}" + (f" WHERE {filtro}" if filtro else "")


HOJE = "foto mais recente (o último dia da carteira)"
TUDO = "todo o período"


def kpis():
    """As fichas. A versão sobe quando a definição muda; o histórico guarda a versão de cada conferência."""
    return [
        {"id": "saldo_em_aberto", "nome": "Saldo em aberto", "unidade": "BRL", "aditividade": "semiaditivo", "contexto": HOJE,
         "definicao": "Quanto os clientes devem hoje: parcelas pendentes mais multa e juros, na foto do dia.",
         "formula": "soma de valor_total_pendente na foto mais recente; nunca some dias diferentes",
         "medida": ("mv_carteira_em_aberto", "Saldo em aberto"),
         "sql": {"gold": f"SELECT SUM(valor_total_pendente) AS v FROM {FATO} WHERE {FOTO_GOLD}",
                 "metric_view": mv("Saldo em aberto"),
                 "painel": painel("ds_carteira_dia", "saldo", "atual = true"),
                 "powerbi": f"SELECT SUM(saldo_em_aberto) AS v FROM {B}.carteira_diaria WHERE {FOTO_BI}",
                 "genie": genie("saldo_hoje", "saldo")}},
        {"id": "pendencias_em_aberto", "nome": "Pendências em aberto", "unidade": "quantidade", "aditividade": "semiaditivo",
         "contexto": HOJE, "definicao": "Parcelas pendentes na foto do dia.",
         "formula": "contagem de linhas da fato na foto mais recente",
         "medida": ("mv_carteira_em_aberto", "Pendências em aberto"),
         "sql": {"gold": f"SELECT COUNT(1) AS v FROM {FATO} WHERE {FOTO_GOLD}",
                 "metric_view": mv("Pendências em aberto"),
                 "painel": painel("ds_carteira_dia", "pendencias", "atual = true"),
                 "powerbi": f"SELECT SUM(pendencias_em_aberto) AS v FROM {B}.carteira_diaria WHERE {FOTO_BI}",
                 "genie": genie("pendencias_clientes_hoje", "pendencias")}},
        {"id": "pct_saldo_acima_60_dias", "nome": "Percentual do saldo acima de 60 dias", "unidade": "percentual",
         "aditividade": "não aditivo (razão)", "contexto": HOJE,
         "definicao": "Indicador de risco: parte do saldo com mais de 60 dias de atraso.",
         "formula": "saldo com dias_atraso > 60 dividido pelo saldo em aberto, na foto mais recente",
         "medida": ("mv_carteira_em_aberto", "Percentual do saldo acima de 60 dias"),
         "sql": {"gold": f"SELECT SUM(valor_total_pendente) FILTER (WHERE dias_atraso > 60) / SUM(valor_total_pendente) AS v "
                         f"FROM {FATO} WHERE {FOTO_GOLD}",
                 "metric_view": mv("Percentual do saldo acima de 60 dias"),
                 "painel": painel("ds_carteira_dia", "pct_60", "atual = true"),
                 "powerbi": f"SELECT SUM(saldo_acima_60_dias) / SUM(saldo_em_aberto) AS v FROM {B}.carteira_diaria WHERE {FOTO_BI}",
                 "genie": genie("pct60_hoje", "pct")}},
        {"id": "ticket_medio_pendencia", "nome": "Ticket médio da pendência", "unidade": "BRL", "aditividade": "não aditivo (razão)",
         "contexto": HOJE, "definicao": "Valor médio de uma pendência em aberto.",
         "formula": "saldo em aberto dividido por pendências em aberto, na foto mais recente",
         "medida": ("mv_carteira_em_aberto", "Ticket médio da pendência"),
         "sql": {"gold": f"SELECT SUM(valor_total_pendente) / COUNT(1) AS v FROM {FATO} WHERE {FOTO_GOLD}",
                 "metric_view": mv("Ticket médio da pendência"),
                 "painel": painel("ds_carteira_dia", "ticket", "atual = true"),
                 "powerbi": f"SELECT SUM(saldo_em_aberto) / SUM(pendencias_em_aberto) AS v FROM {B}.carteira_diaria WHERE {FOTO_BI}"}},
        {"id": "multa_juros_em_aberto", "nome": "Multa e juros em aberto", "unidade": "BRL", "aditividade": "semiaditivo",
         "contexto": HOJE, "definicao": "Encargos por atraso acumulados nas pendências em aberto.",
         "formula": "soma de valor_multa + valor_juros na foto mais recente",
         "medida": ("mv_carteira_em_aberto", "Multa e juros em aberto"),
         "sql": {"gold": f"SELECT SUM(valor_multa + valor_juros) AS v FROM {FATO} WHERE {FOTO_GOLD}",
                 "metric_view": mv("Multa e juros em aberto"),
                 "painel": painel("ds_carteira_dia", "encargos", "atual = true"),
                 "powerbi": f"SELECT SUM(multa_juros_em_aberto) AS v FROM {B}.carteira_diaria WHERE {FOTO_BI}"}},
        {"id": "clientes_com_pendencia", "nome": "Clientes com pendência", "unidade": "quantidade",
         "aditividade": "não aditivo (contagem distinta)", "contexto": HOJE,
         "definicao": "Clientes com ao menos uma pendência em aberto, pela chave substituta (sem dado pessoal).",
         "formula": "contagem distinta de cliente_sk na foto mais recente",
         "medida": ("mv_carteira_em_aberto", "Clientes com pendência"),
         "sql": {"gold": f"SELECT COUNT(DISTINCT cliente_sk) AS v FROM {FATO} WHERE {FOTO_GOLD}",
                 "metric_view": mv("Clientes com pendência"),
                 "painel": painel("ds_carteira_dia", "clientes", "atual = true"),
                 "genie": genie("pendencias_clientes_hoje", "clientes")}},
        {"id": "valor_recuperado", "nome": "Valor recuperado", "unidade": "BRL", "aditividade": "aditivo", "contexto": TUDO,
         "definicao": "Quanto foi pago nas baixas de pendências.",
         "formula": "soma de valor_pago das baixas",
         "medida": ("mv_recuperacao", "Valor recuperado"),
         "sql": {"gold": f"SELECT SUM(valor_pago) AS v FROM {G}.fact_baixa",
                 "metric_view": mv("Valor recuperado", f"{S}.mv_recuperacao", None),
                 "painel": painel("ds_recuperacao", "SUM(recuperado)"),
                 "powerbi": f"SELECT SUM(valor_recuperado) AS v FROM {B}.recuperacao_diaria"}},
        {"id": "taxa_recuperacao", "nome": "Taxa de recuperação", "unidade": "percentual", "aditividade": "não aditivo (razão)",
         "contexto": TUDO + " (todas as safras)",
         "definicao": "Parte das pendências que entraram e já foram pagas.",
         "formula": "pendências pagas da safra dividido por pendências que entraram",
         "medida": ("mv_safra_recuperacao", "Taxa de recuperação"),
         "sql": {"metric_view": mv("Taxa de recuperação", f"{S}.mv_safra_recuperacao", None),
                 "painel": painel("ds_safra", "SUM(pagas) / SUM(entradas)"),
                 "powerbi": f"SELECT SUM(pendencias_pagas) / SUM(pendencias_entraram) AS v FROM {B}.safras"}},
        {"id": "taxa_barrados", "nome": "Taxa de barrados", "unidade": "percentual", "aditividade": "não aditivo (razão)",
         "contexto": TUDO, "definicao": "Parte dos eventos do sistema de origem que a barreira de qualidade segurou.",
         "formula": "eventos barrados dividido por eventos recebidos",
         "medida": ("mv_qualidade_dados", "Taxa de barrados"),
         "sql": {"gold": f"SELECT SUM(eventos_barrados) / SUM(eventos_recebidos) AS v FROM {G}.dq_qualidade_diaria",
                 "metric_view": mv("Taxa de barrados", f"{S}.mv_qualidade_dados", None),
                 "painel": painel("ds_qualidade", "SUM(barrados) / SUM(recebidos)"),
                 "powerbi": f"SELECT SUM(eventos_barrados) / SUM(eventos_recebidos) AS v FROM {B}.qualidade_diaria"}},
    ]


def dono():
    import ontologia as O
    return O.RESPONSAVEL


VERSAO = 1
DESDE = "2026-12-07"


def referencia(k):
    return "gold" if "gold" in k["sql"] else "metric_view"


def consultas():
    """(kpi, versão, consumidor, é referência, tolerância, sql) na ordem das fichas."""
    return [(k["id"], VERSAO, c, c == referencia(k), TOLERANCIA[k["unidade"]], k["sql"][c])
            for k in kpis() for c in CONSUMIDORES if c in k["sql"]]


def q(t):
    return "'" + str(t).replace("\\", "\\\\").replace("'", "\\'") + "'"


def ddl():
    ks, d = kpis(), dono()
    fichas = ",\n".join(
        f"  ({q(k['id'])}, {q(k['nome'])}, {VERSAO}, DATE'{DESDE}', {q(k['definicao'])}, {q(k['formula'])}, {q(k['unidade'])}, "
        f"{q(k['aditividade'])}, {q(k['contexto'])}, {q(d)}, {q(k['medida'][0])}, {q(k['medida'][1])}, {q(referencia(k))}, "
        f"{q(', '.join(c for c in CONSUMIDORES if c in k['sql']))})" for k in ks)
    cons = ",\n".join(f"  ({q(i)}, {v}, {q(c)}, {'true' if r else 'false'}, CAST({tol!r} AS DOUBLE), {q(s)})"
                       for i, v, c, r, tol, s in consultas())
    return [
        f"""CREATE OR REPLACE VIEW {S}.kpi_fichas (
  kpi COMMENT 'Identificador do KPI.', nome COMMENT 'Nome de negócio (o mesmo da medida).',
  versao COMMENT 'Versão da definição; sobe quando a definição muda.', desde COMMENT 'Início da versão.',
  definicao COMMENT 'O que o KPI mede, em linguagem de negócio.', formula COMMENT 'Como se calcula.',
  unidade COMMENT 'BRL, quantidade ou percentual.', aditividade COMMENT 'Aditivo, semiaditivo ou não aditivo.',
  contexto COMMENT 'Recorte em que todos os consumidores são comparados.', dono COMMENT 'Papel responsável pela definição.',
  metric_view COMMENT 'Metric view da ontologia que governa a medida.', medida COMMENT 'Nome da medida na metric view.',
  referencia COMMENT 'Consumidor que dá o valor de referência (gold, ou a metric view quando não há gold simples).',
  consumidores COMMENT 'Consumidores conferidos todo dia.')
COMMENT 'Fichas dos KPIs (observabilidade semântica, P52): definição, fórmula, dono, versão e consumidores. Gerado por governanca/kpis.py.'
AS SELECT * FROM VALUES
{fichas}
AS t(kpi, nome, versao, desde, definicao, formula, unidade, aditividade, contexto, dono, metric_view, medida, referencia, consumidores)""",
        f"""CREATE OR REPLACE VIEW {S}.kpi_consultas (
  kpi COMMENT 'Identificador do KPI (kpi_fichas).', versao COMMENT 'Versão da ficha.',
  consumidor COMMENT 'gold, metric_view, painel, powerbi ou genie.', referencia COMMENT 'Verdadeiro no consumidor de referência.',
  tolerancia COMMENT 'Diferença absoluta aceita: 0,005 em R$, 0 em contagem e 1e-6 em percentual (mais 1e-9 relativo).',
  sql COMMENT 'Consulta que devolve o valor do KPI como o consumidor o calcula (coluna v), no contexto da ficha.')
COMMENT 'Consultas de cada KPI por consumidor, lidas pela tarefa kpis da sonda diária (P52). Gerado por governanca/kpis.py.'
AS SELECT * FROM VALUES
{cons}
AS t(kpi, versao, consumidor, referencia, tolerancia, sql)""",
        f"""CREATE TABLE IF NOT EXISTS {S}.kpi_paridade (
  verificado_em TIMESTAMP COMMENT 'Momento da conferência (UTC).',
  kpi STRING COMMENT 'Identificador do KPI.', versao INT COMMENT 'Versão da ficha conferida.',
  consumidor STRING COMMENT 'gold, metric_view, painel, powerbi ou genie.',
  valor DOUBLE COMMENT 'Valor que o consumidor calcula.', valor_referencia DOUBLE COMMENT 'Valor do consumidor de referência.',
  diferenca DOUBLE COMMENT 'valor menos valor_referencia.',
  igual BOOLEAN COMMENT 'Verdadeiro quando a diferença cabe na tolerância da consulta (kpi_consultas) ou em 1e-9 relativo.',
  erro STRING COMMENT 'Erro da consulta, quando o consumidor não respondeu.')
COMMENT 'Histórico da paridade dos KPIs entre os consumidores (P52): uma linha por KPI, consumidor e conferência. Gravado pela sonda diária e por governanca/kpis.py conferir --gravar.'""",
        f"""CREATE OR REPLACE VIEW {S}.v_kpi_paridade (
  kpi COMMENT 'Identificador do KPI.', nome COMMENT 'Nome de negócio.', consumidor COMMENT 'Consumidor conferido.',
  verificado_em COMMENT 'Última conferência.', valor COMMENT 'Valor do consumidor.', valor_referencia COMMENT 'Valor de referência.',
  diferenca COMMENT 'Diferença para a referência.', igual COMMENT 'Dentro da tolerância.', erro COMMENT 'Erro da consulta.',
  situacao COMMENT 'igual, diferente, erro ou sem_conferencia.')
COMMENT 'Última conferência de cada KPI em cada consumidor, na versão atual da ficha (P52). Um KPI sem conferência da versão atual aparece como sem_conferencia, não como saudável: a medição de uma versão anterior não vale para a nova (N69).'
AS WITH u AS (
  SELECT * FROM {S}.kpi_paridade QUALIFY row_number() OVER (PARTITION BY kpi, consumidor, versao ORDER BY verificado_em DESC) = 1
)
SELECT c.kpi, f.nome, c.consumidor, u.verificado_em, u.valor, u.valor_referencia, u.diferenca, u.igual, u.erro,
       CASE WHEN u.kpi IS NULL THEN 'sem_conferencia' WHEN u.erro IS NOT NULL THEN 'erro' WHEN u.igual THEN 'igual' ELSE 'diferente' END
FROM {S}.kpi_consultas c JOIN {S}.kpi_fichas f ON f.kpi = c.kpi
LEFT JOIN u ON u.kpi = c.kpi AND u.consumidor = c.consumidor AND u.versao = c.versao""",
        f"""CREATE OR REPLACE VIEW {S}.v_kpi_divergencias (
  kpi COMMENT 'Identificador do KPI.', nome COMMENT 'Nome de negócio.', consumidor COMMENT 'Consumidor que diverge.',
  verificado_em COMMENT 'Última conferência.', valor COMMENT 'Valor do consumidor.', valor_referencia COMMENT 'Valor de referência.',
  diferenca COMMENT 'Diferença para a referência.', erro COMMENT 'Erro da consulta.', situacao COMMENT 'diferente, erro ou sem_conferencia.')
COMMENT 'KPIs que hoje não dão o mesmo número em todo consumidor (P52): o que a sonda acusa. Vazia quando está tudo igual.'
AS SELECT kpi, nome, consumidor, verificado_em, valor, valor_referencia, diferenca, erro, situacao
FROM {S}.v_kpi_paridade WHERE situacao <> 'igual'""",
    ]


def fichas_md():
    linhas = ["# Fichas dos KPIs · observabilidade semântica (P52)", "",
              "Gerado por `python3 governanca/kpis.py gerar`: não edite. Cada KPI é conferido todo dia em cada consumidor, no",
              "mesmo contexto; a diferença para a referência aparece em `pos_venda.ontologia.v_kpi_divergencias`.", "",
              "| KPI | Unidade | Aditividade | Contexto | Referência | Consumidores |", "|---|---|---|---|---|---|"]
    ks, d = kpis(), dono()
    linhas += [f"| {k['nome']} | {k['unidade']} | {k['aditividade']} | {k['contexto']} | {referencia(k)} | "
               f"{', '.join(c for c in CONSUMIDORES if c in k['sql'])} |" for k in ks]
    for k in ks:
        linhas += ["", f"## {k['nome']} (`{k['id']}`)", "",
                   f"- **Definição:** {k['definicao']}", f"- **Fórmula:** {k['formula']}.",
                   f"- **Unidade:** {k['unidade']}; **aditividade:** {k['aditividade']}; **contexto:** {k['contexto']}.",
                   f"- **Medida governada:** `{S}.{k['medida'][0]}`, medida `{k['medida'][1]}`.",
                   f"- **Dono:** `{d}`; **versão:** {VERSAO}, desde {DESDE}.",
                   f"- **Testes:** paridade diária entre {', '.join(c for c in CONSUMIDORES if c in k['sql'])}, com referência "
                   f"em `{referencia(k)}`" + ("; a resposta da própria Genie é julgada contra o gabarito por `genie.py avaliar`."
                                              if "genie" in k["sql"] else ".")]
    return "\n".join(linhas) + "\n"


def cmd_gerar():
    PASTA.mkdir(exist_ok=True)
    SQL_ARQ.write_text("-- Gerado por governanca/kpis.py gerar: não edite.\n\n" + ";\n\n".join(ddl()) + ";\n", encoding="utf-8")
    (PASTA / "FICHAS.md").write_text(fichas_md(), encoding="utf-8")
    dados = [{**{k: v for k, v in f.items() if k != "sql"}, "medida": list(f["medida"]), "referencia": referencia(f),
              "consumidores": [c for c in CONSUMIDORES if c in f["sql"]], "versao": VERSAO, "desde": DESDE} for f in kpis()]
    (PASTA / "kpis.json").write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"gravado: {SQL_ARQ.relative_to(RAIZ)}, governanca/kpis/FICHAS.md e kpis.json ({len(dados)} KPIs, {len(consultas())} consultas)")


def comparar(valor, ref, tol):
    """(igual, diferença). None de um lado só é diferente; os dois None são iguais (KPI vazio nos dois)."""
    if valor is None or ref is None:
        return valor is None and ref is None, None
    dif = valor - ref
    return abs(dif) <= max(tol, abs(ref) * TOL_REL), dif


def cmd_testar():
    casos = []
    ks = kpis()
    ids = [k["id"] for k in ks]
    casos.append(("ids únicos", len(ids) == len(set(ids))))
    vp = next(x for x in ddl() if x.startswith(f"CREATE OR REPLACE VIEW {S}.v_kpi_paridade ("))
    casos.append(("paridade pela versão atual: a medição da v1 não vale para a v2 (N69)",
                  "PARTITION BY kpi, consumidor, versao" in vp and "u.versao = c.versao" in vp))
    casos.append(("toda ficha completa", all(all(k.get(c) for c in ("nome", "definicao", "formula", "unidade", "aditividade",
                                                                       "contexto", "medida")) for k in ks)))
    casos.append(("todo KPI com referência e ao menos 2 outros consumidores",
                  all(referencia(k) in k["sql"] and len(k["sql"]) >= 3 for k in ks)))
    casos.append(("só consumidores conhecidos", all(set(k["sql"]) <= set(CONSUMIDORES) for k in ks)))
    casos.append(("toda consulta devolve a coluna v", all(" AS v " in s or s.startswith("SELECT MEASURE") and " AS v" in s
                                                          for *_, s in consultas())))
    import gerar_paineis as gp
    casos.append(("datasets do painel existem", all(any(f"\n{''.join(d['queryLines'])}\n" in s for d in gp.DS.values())
                                                    for _, _, c, _, _, s in consultas() if c == "painel")))
    import genie as gn
    casos.append(("gabaritos da Genie existem", all(any(f"\n{p[1]}\n" in s for p in gn.B.values())
                                                    for _, _, c, _, _, s in consultas() if c == "genie")))
    import gerar_ontologia_sql as gos
    texto_mv = "\n".join(gos.SQL)
    casos.append(("cada medida existe na metric view", all(f"CREATE OR REPLACE VIEW {S}.{k['medida'][0]}" in texto_mv
                                                           and f"- name: {k['medida'][1]}\n" in texto_mv for k in ks)))
    casos.append(("saldo semiaditivo filtra a foto em todo consumidor",
                  all(("Foto mais recente" in s or "max(data_referencia" in s or "atual = true" in s)
                      for i, _, c, _, _, s in consultas() if i == "saldo_em_aberto")))
    casos.append(("sem cliente_id nem e-mail nas consultas (ontologia sem identificador pessoal)",
                  not any(re.search(r"\b(cliente_id|cliente_cpf|cliente_rg|cliente_nome|email|telefone)\b", s, re.I) for *_, s in consultas())))
    R, P, N = TOLERANCIA["BRL"], TOLERANCIA["percentual"], TOLERANCIA["quantidade"]
    casos.append(("comparar: meio centavo em R$", comparar(100.004, 100.0, R)[0] and not comparar(100.01, 100.0, R)[0]))
    casos.append(("comparar: percentual com 6 casas passa, meio ponto percentual não",
                  comparar(0.651559, 0.65155934109455, P)[0] and not comparar(0.656559, 0.65155934109455, P)[0]))
    casos.append(("comparar: contagem exata", comparar(265252.0, 265252.0, N)[0] and not comparar(265251.0, 265252.0, N)[0]))
    casos.append(("comparar: tolerância relativa em número grande", comparar(33213719.68 + 0.001, 33213719.68, 0.0)[0]))
    casos.append(("comparar: vazio de um lado é diferente", not comparar(None, 1.0, R)[0] and comparar(None, None, R)[0]))
    casos.append(("toda unidade tem tolerância", all(k["unidade"] in TOLERANCIA for k in ks)))
    d = ddl()
    casos.append(("DDL: 4 visões e 1 tabela, sem DROP", len(d) == 5 and sum("CREATE TABLE IF NOT EXISTS" in x for x in d) == 1
                  and not any("DROP " in x.upper() for x in d)))
    casos.append(("DDL: aspas das consultas escapadas", "\\'" in d[1] and d[1].count("(") > 0))
    casos.append(("sem conferência não é saudável", "sem_conferencia" in d[3] and "situacao <> 'igual'" in d[4]))
    falhas = sum(not ok for _, ok in casos)
    for n, ok in casos:
        print(f"{'ok   ' if ok else 'FALHA'} {n}")
    print(f"{len(casos) - falhas}/{len(casos)}")
    sys.exit(1 if falhas else 0)


def cmd_aplicar():
    import sql_util
    sys.exit(1 if sql_util.executar_lista(ddl(), rotulo=lambda x: " ".join(x.split()[:5])[:70]) else 0)


def valor(linhas):
    if not linhas:
        return None
    v = list(linhas[0].values())[0]
    return float(v) if v not in (None, "") else None


def cmd_conferir():
    import sql_util
    gravar = "--gravar" in sys.argv
    agora = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None, microsecond=0)
    resultado, ok = [], True
    for k in kpis():
        vals = {}
        for c, s in k["sql"].items():
            st, err, linhas = sql_util.executar(s, catalogo="pos_venda", schema="ontologia")
            vals[c] = (valor(linhas), None) if st == "SUCCEEDED" else (None, (err or st)[:300])
        ref = vals[referencia(k)][0]
        for c in CONSUMIDORES:
            if c not in vals:
                continue
            v, err = vals[c]
            igual, dif = (False, None) if err else comparar(v, ref, TOLERANCIA[k["unidade"]])
            ok &= igual
            resultado.append((k["id"], c, v, ref, dif, igual, err))
            print(f"{'ok ' if igual else 'DIF'} {k['id']:26} {c:12} {v!s:>22} ref {ref!s:>22}" + (f"  erro: {err}" if err else ""))
    md = ["# Paridade dos KPIs entre os consumidores (P52)", "",
          f"Gerado por `python3 governanca/kpis.py conferir` em {agora:%d/%m/%Y %H:%M} UTC. Referência: gold (ou a metric view).", "",
          "| KPI | Consumidor | Valor | Referência | Igual |", "|---|---|---|---|---|"]
    md += [f"| {i} | {c} | {'' if v is None else f'{v:,.6f}'.rstrip('0').rstrip('.')} | "
           f"{'' if r is None else f'{r:,.6f}'.rstrip('0').rstrip('.')} | {'sim' if g else ('**erro**' if e else '**NÃO**')} |"
           for i, c, v, r, _, g, e in resultado]
    PASTA.mkdir(exist_ok=True)
    (PASTA / "PARIDADE.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"{sum(r[5] for r in resultado)}/{len(resultado)} iguais à referência", "· PARIDADE: 100%" if ok else "· há diferenças")
    if gravar:
        lit = lambda x: "NULL" if x is None else repr(float(x))  # noqa: E731
        vals = ",\n".join(f"(TIMESTAMP'{agora}', {q(i)}, {VERSAO}, {q(c)}, {lit(v)}, {lit(r)}, {lit(d)}, {str(g).lower()}, "
                          f"{'NULL' if e is None else q(e)})" for i, c, v, r, d, g, e in resultado)
        st, err, _ = sql_util.executar(f"INSERT INTO {S}.kpi_paridade VALUES\n{vals}")
        print("histórico:", st, err or "")
        ok &= st == "SUCCEEDED"
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    {"gerar": cmd_gerar, "testar": cmd_testar, "aplicar": cmd_aplicar, "conferir": cmd_conferir}[
        sys.argv[1] if len(sys.argv) > 1 else "testar"]()

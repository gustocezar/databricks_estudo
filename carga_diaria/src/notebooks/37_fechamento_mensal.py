# Databricks notebook source
# MAGIC %md
# MAGIC # pos_venda · 37 · Gold · fechamento mensal congelado
# MAGIC Congela (versão 1) todo mês cujo último dia já está na fato snapshot e que ainda não tem fechamento: o saldo do
# MAGIC último dia e o recuperado líquido do mês, só com os movimentos registrados até o fechamento (`data_registro_sk`).
# MAGIC A tabela **só acrescenta linhas**: mês congelado não é regravado, nem quando a snapshot do dia é recalculada.
# MAGIC Reabrir um mês: rode esta tarefa com `reabrir_periodo` (yyyy-MM) e `motivo_reabertura`; grava a versão seguinte,
# MAGIC com os valores de agora e o motivo. `v_fechamento_mensal` mostra a versão vigente; `v_fechamento_diferencas`, cada
# MAGIC ajuste retroativo (N104). Código: `carga_diaria/fechamento.py`.

# COMMAND ----------

import json
import re

dbutils.widgets.text("execucao_id", "")
dbutils.widgets.text("reabrir_periodo", "")
dbutils.widgets.text("motivo_reabertura", "")
_EXEC = dbutils.widgets.get("execucao_id").strip()
EXEC_SQL = f"CAST({int(_EXEC)} AS BIGINT)" if _EXEC.isdigit() else "CAST(NULL AS BIGINT)"   # N107: run_id do job
REABRIR = dbutils.widgets.get("reabrir_periodo").strip()
MOTIVO = dbutils.widgets.get("motivo_reabertura").strip()

CAT = "pos_venda"
GOLD = f"{CAT}.gold"
FECH = "pos_venda.gold.fact_fechamento_mensal"
spark.sql("CREATE TABLE IF NOT EXISTS pos_venda.gold.fact_fechamento_mensal (\n  fechamento_sk BIGINT NOT NULL COMMENT 'Chave da linha do fechamento: xxhash64 do período, da versão, do produto e da faixa de atraso.',\n  periodo_contabil STRING NOT NULL COMMENT 'Período contábil do fechamento (yyyy-MM, o da dim_data).',\n  data_fechamento_sk INT NOT NULL COMMENT 'Último dia do período contábil (yyyyMMdd) para dim_data: o dia da foto do saldo.',\n  versao_fechamento INT NOT NULL COMMENT 'Versão do fechamento do mês: 1 no congelamento; a seguinte a cada reabertura com motivo. Vale a maior.',\n  congelado_em TIMESTAMP NOT NULL COMMENT 'Momento em que a versão foi gravada. Uma versão gravada não muda.',\n  motivo STRING NOT NULL COMMENT 'Por que a versão existe: fechamento mensal (versão 1) ou o motivo informado na reabertura.',\n  produto_sk BIGINT COMMENT 'Chave do produto para dim_produto.',\n  faixa_atraso_sk BIGINT COMMENT 'Chave da faixa de atraso para dim_faixa_atraso: no saldo, a do último dia do mês; no recuperado, a do dia do pagamento.',\n  qtd_pendencias_abertas INT NOT NULL COMMENT 'Pendências em aberto no último dia do mês (da fato snapshot).',\n  valor_parcela_aberto DECIMAL(16,2) NOT NULL COMMENT 'Soma das parcelas em aberto no último dia do mês, em R$. Semiaditivo: não some meses.',\n  valor_total_pendente DECIMAL(16,2) NOT NULL COMMENT 'Saldo em aberto no último dia do mês em R$ (parcela + multa + juros, da fato snapshot). Semiaditivo: não some meses.',\n  qtd_baixas_liquidas INT NOT NULL COMMENT 'Baixas líquidas do mês (pagamentos menos estornos que desfazem pagamento), da fato de movimentos.',\n  valor_recuperado_liquido DECIMAL(16,2) NOT NULL COMMENT 'Recuperado líquido no mês em R$ (pagamentos menos estornos), da fato de movimentos. Aditivo entre meses.',\n  _execucao_id BIGINT COMMENT 'Execução do job de carga que gravou a linha (run_id do Lakeflow Jobs); casa com pos_venda.sustentacao.execucoes_tarefa. Nulo nas linhas gravadas antes de 12/12/2026 (N107).',\n  CONSTRAINT pk_fact_fechamento_mensal PRIMARY KEY (fechamento_sk) RELY\n)\nCOMMENT 'Fechamento mensal congelado: saldo do ultimo dia e recuperado liquido do mes, por produto e faixa. So acrescenta linhas; reabrir um mes grava a versao seguinte com o motivo (N104).'")

def _lit(t):
    return "'" + t.replace("\\", "\\\\").replace("'", "\\'") + "'"

# COMMAND ----------

antes = spark.table(FECH).count()
if REABRIR:
    if not re.fullmatch(r"\d{4}-\d{2}", REABRIR) or len(MOTIVO) < 10:
        raise Exception("reabertura recusada: informe reabrir_periodo (yyyy-MM) e um motivo_reabertura com ao menos 10 caracteres")
    atual = spark.sql(f"SELECT max(versao_fechamento) AS v FROM {FECH} WHERE periodo_contabil = '{REABRIR}'").first()["v"]
    if atual is None:
        raise Exception(f"reabertura recusada: {REABRIR} ainda nao tem fechamento")
    spark.sql("INSERT INTO pos_venda.gold.fact_fechamento_mensal (fechamento_sk, periodo_contabil, data_fechamento_sk, versao_fechamento, congelado_em, motivo, produto_sk, faixa_atraso_sk, qtd_pendencias_abertas, valor_parcela_aberto, valor_total_pendente, qtd_baixas_liquidas, valor_recuperado_liquido, _execucao_id)\nSELECT xxhash64(v.periodo_contabil, @@VERSAO@@, v.produto_sk, v.faixa_atraso_sk) AS fechamento_sk,\n  v.periodo_contabil, v.data_fechamento_sk, @@VERSAO@@ AS versao_fechamento, current_timestamp() AS congelado_em,\n  @@MOTIVO@@ AS motivo, v.produto_sk, v.faixa_atraso_sk, v.qtd_pendencias_abertas, v.valor_parcela_aberto, v.valor_total_pendente, v.qtd_baixas_liquidas, v.valor_recuperado_liquido, @@EXEC@@ AS _execucao_id\nFROM (WITH p AS (SELECT periodo_contabil, data_sk AS data_fechamento_sk FROM pos_venda.gold.dim_data WHERE ultimo_dia_mes AND periodo_contabil = '@@PERIODO@@'),\nsaldo AS (\n  SELECT p.periodo_contabil, p.data_fechamento_sk, s.produto_sk, s.faixa_atraso_sk,\n    sum(s.qtd_pendencias) AS qtd_pendencias_abertas, sum(s.valor_parcela) AS valor_parcela_aberto,\n    sum(s.valor_total_pendente) AS valor_total_pendente\n  FROM p JOIN pos_venda.gold.fact_pagamento_pendente_snapshot s ON s.data_referencia_sk = p.data_fechamento_sk\n  GROUP BY ALL\n),\nrec AS (\n  SELECT p.periodo_contabil, p.data_fechamento_sk, m.produto_sk, m.faixa_atraso_sk,\n    sum(m.qtd_baixas) AS qtd_baixas_liquidas, sum(m.valor_pago) AS valor_recuperado_liquido\n  FROM p JOIN pos_venda.gold.fact_movimento_financeiro m\n    ON m.data_movimento_sk BETWEEN CAST(replace(p.periodo_contabil, '-', '') || '01' AS INT) AND p.data_fechamento_sk \n  GROUP BY ALL\n)\nSELECT coalesce(saldo.periodo_contabil, rec.periodo_contabil) AS periodo_contabil,\n  coalesce(saldo.data_fechamento_sk, rec.data_fechamento_sk) AS data_fechamento_sk,\n  coalesce(saldo.produto_sk, rec.produto_sk) AS produto_sk, coalesce(saldo.faixa_atraso_sk, rec.faixa_atraso_sk) AS faixa_atraso_sk,\n  CAST(coalesce(qtd_pendencias_abertas, 0) AS INT) AS qtd_pendencias_abertas,\n  CAST(coalesce(valor_parcela_aberto, 0) AS DECIMAL(16,2)) AS valor_parcela_aberto,\n  CAST(coalesce(valor_total_pendente, 0) AS DECIMAL(16,2)) AS valor_total_pendente,\n  CAST(coalesce(qtd_baixas_liquidas, 0) AS INT) AS qtd_baixas_liquidas,\n  CAST(coalesce(valor_recuperado_liquido, 0) AS DECIMAL(16,2)) AS valor_recuperado_liquido\nFROM saldo FULL OUTER JOIN rec\n  ON rec.periodo_contabil = saldo.periodo_contabil AND rec.produto_sk <=> saldo.produto_sk AND rec.faixa_atraso_sk <=> saldo.faixa_atraso_sk) v".replace("@@PERIODO@@", REABRIR).replace("@@VERSAO@@", str(atual + 1))
              .replace("@@MOTIVO@@", _lit(MOTIVO)).replace("@@EXEC@@", EXEC_SQL))
    acao = f"{REABRIR} reaberto: versao {atual + 1}"
else:
    novos = [r["periodo_contabil"] for r in spark.sql('SELECT d.periodo_contabil, d.data_sk AS data_fechamento_sk\n  FROM pos_venda.gold.dim_data d\n  WHERE d.ultimo_dia_mes\n    AND d.data_sk IN (SELECT DISTINCT data_referencia_sk FROM pos_venda.gold.fact_pagamento_pendente_snapshot)\n    AND d.periodo_contabil NOT IN (SELECT periodo_contabil FROM pos_venda.gold.fact_fechamento_mensal)').collect()]
    if novos:
        spark.sql("INSERT INTO pos_venda.gold.fact_fechamento_mensal (fechamento_sk, periodo_contabil, data_fechamento_sk, versao_fechamento, congelado_em, motivo, produto_sk, faixa_atraso_sk, qtd_pendencias_abertas, valor_parcela_aberto, valor_total_pendente, qtd_baixas_liquidas, valor_recuperado_liquido, _execucao_id)\nSELECT xxhash64(v.periodo_contabil, 1, v.produto_sk, v.faixa_atraso_sk) AS fechamento_sk,\n  v.periodo_contabil, v.data_fechamento_sk, 1 AS versao_fechamento, current_timestamp() AS congelado_em,\n  'fechamento mensal' AS motivo, v.produto_sk, v.faixa_atraso_sk, v.qtd_pendencias_abertas, v.valor_parcela_aberto, v.valor_total_pendente, v.qtd_baixas_liquidas, v.valor_recuperado_liquido, @@EXEC@@ AS _execucao_id\nFROM (WITH p AS (SELECT d.periodo_contabil, d.data_sk AS data_fechamento_sk\n  FROM pos_venda.gold.dim_data d\n  WHERE d.ultimo_dia_mes\n    AND d.data_sk IN (SELECT DISTINCT data_referencia_sk FROM pos_venda.gold.fact_pagamento_pendente_snapshot)\n    AND d.periodo_contabil NOT IN (SELECT periodo_contabil FROM pos_venda.gold.fact_fechamento_mensal)),\nsaldo AS (\n  SELECT p.periodo_contabil, p.data_fechamento_sk, s.produto_sk, s.faixa_atraso_sk,\n    sum(s.qtd_pendencias) AS qtd_pendencias_abertas, sum(s.valor_parcela) AS valor_parcela_aberto,\n    sum(s.valor_total_pendente) AS valor_total_pendente\n  FROM p JOIN pos_venda.gold.fact_pagamento_pendente_snapshot s ON s.data_referencia_sk = p.data_fechamento_sk\n  GROUP BY ALL\n),\nrec AS (\n  SELECT p.periodo_contabil, p.data_fechamento_sk, m.produto_sk, m.faixa_atraso_sk,\n    sum(m.qtd_baixas) AS qtd_baixas_liquidas, sum(m.valor_pago) AS valor_recuperado_liquido\n  FROM p JOIN pos_venda.gold.fact_movimento_financeiro m\n    ON m.data_movimento_sk BETWEEN CAST(replace(p.periodo_contabil, '-', '') || '01' AS INT) AND p.data_fechamento_sk AND m.data_registro_sk <= p.data_fechamento_sk\n  GROUP BY ALL\n)\nSELECT coalesce(saldo.periodo_contabil, rec.periodo_contabil) AS periodo_contabil,\n  coalesce(saldo.data_fechamento_sk, rec.data_fechamento_sk) AS data_fechamento_sk,\n  coalesce(saldo.produto_sk, rec.produto_sk) AS produto_sk, coalesce(saldo.faixa_atraso_sk, rec.faixa_atraso_sk) AS faixa_atraso_sk,\n  CAST(coalesce(qtd_pendencias_abertas, 0) AS INT) AS qtd_pendencias_abertas,\n  CAST(coalesce(valor_parcela_aberto, 0) AS DECIMAL(16,2)) AS valor_parcela_aberto,\n  CAST(coalesce(valor_total_pendente, 0) AS DECIMAL(16,2)) AS valor_total_pendente,\n  CAST(coalesce(qtd_baixas_liquidas, 0) AS INT) AS qtd_baixas_liquidas,\n  CAST(coalesce(valor_recuperado_liquido, 0) AS DECIMAL(16,2)) AS valor_recuperado_liquido\nFROM saldo FULL OUTER JOIN rec\n  ON rec.periodo_contabil = saldo.periodo_contabil AND rec.produto_sk <=> saldo.produto_sk AND rec.faixa_atraso_sk <=> saldo.faixa_atraso_sk) v".replace("@@EXEC@@", EXEC_SQL))
    acao = "congelados: " + (", ".join(sorted(novos)) if novos else "nenhum mes novo")
depois = spark.table(FECH).count()

fk_status = {}
for col, dim, dcol in [('produto_sk', 'dim_produto', 'produto_sk'), ('faixa_atraso_sk', 'dim_faixa_atraso', 'faixa_atraso_sk'), ('data_fechamento_sk', 'dim_data', 'data_sk')]:
    nome = f"fk_fech_{col}"
    try:
        spark.sql(f"ALTER TABLE {FECH} ADD CONSTRAINT {nome} FOREIGN KEY ({col}) REFERENCES {GOLD}.{dim}({dcol})")
        fk_status[nome] = "criada"
    except Exception as e:
        msg = str(e)
        fk_status[nome] = "ja existia" if ("already exists" in msg or "ALREADY_EXISTS" in msg) else "ERRO: " + msg[:160]

# COMMAND ----------

# as visões: CREATE OR REPLACE VIEW apaga tags e Wiki, então só recria quando a definição muda (views_preservadas)
"""Cria ou atualiza views do Unity Catalog sem perder a governança.

`CREATE OR REPLACE VIEW` apaga as tags da view, as tags das colunas e a Wiki (as descrições de coluna de um
`SELECT *` são herdadas da tabela de origem e sobrevivem). Teste de 20/11/2026: `CREATE OR REPLACE TABLE ... AS
SELECT` mantém tudo; a view perde as tags. Por isso:

  - se a view já existe com a mesma definição, não faz nada (o caso de todo dia);
  - se não existe, cria;
  - se a definição mudou, guarda tags, tags de coluna, descrições explícitas e Wiki, recria e devolve tudo. A exceção é
    a coluna que o DDL descreve: vale a descrição do DDL, que é a do código (17/12/2026).

Usado pelo job diário (embutido no notebook 25 por gerar_carga.py), pelo replay (dqx_studio/regras/rodar_ciclos.py)
e pelas views do painel (dqx_studio/painel/aplicar_e_testar.py).

  sql(texto) -> list[dict]                     executa SQL e devolve as linhas
  api(metodo, caminho, corpo=None) -> (status, dict)   REST do workspace; opcional (sem ela, tags e Wiki não voltam)
"""
import json
import re
import subprocess
import urllib.parse


def _norm(s):
    return re.sub(r"\s+", " ", (s or "")).strip().rstrip(";").strip()


def _q(s):
    return (s or "").replace("\\", "\\\\").replace("'", "\\'")


def _foto(nome, sql, api):
    cat, sch, tab = nome.split(".")
    f = {
        "descricoes": {r["column_name"]: r["comment"] for r in sql(
            f"SELECT column_name, comment FROM {cat}.information_schema.columns "
            f"WHERE table_schema = '{sch}' AND table_name = '{tab}' AND comment IS NOT NULL")},
        "tags": [(r["tag_name"], r["tag_value"]) for r in sql(
            f"SELECT tag_name, tag_value FROM {cat}.information_schema.table_tags "
            f"WHERE schema_name = '{sch}' AND table_name = '{tab}'")],
        "tags_coluna": [(r["column_name"], r["tag_name"], r["tag_value"]) for r in sql(
            f"SELECT column_name, tag_name, tag_value FROM {cat}.information_schema.column_tags "
            f"WHERE schema_name = '{sch}' AND table_name = '{tab}'")],
        "wiki": None,
    }
    if api:
        st, w = api("GET", f"/api/2.0/knowledge/tables/{nome}/page")
        if st == 200 and w.get("body"):
            f["wiki"] = {"body": w["body"], "description": w.get("description") or "", "state": w.get("state") or "PUBLISHED"}
    return f


def _tag(api, tipo, entidade, chave, valor):
    corpo = {"entity_type": tipo, "entity_name": entidade, "tag_key": chave}
    if valor not in (None, ""):
        corpo["tag_value"] = valor
    st, r = api("POST", "/api/2.1/unity-catalog/entity-tag-assignments", corpo)
    return st == 200 or "already" in json.dumps(r).lower()


def _descritas(ddl, consulta):
    """As colunas que o DDL descreve (`coluna COMMENT '...'` na lista antes do AS)."""
    lista = re.sub(r"'(?:[^'\\]|\\.)*'", "''", (ddl or "").split(consulta)[0], flags=re.S)     # o texto das descrições não conta
    return set(re.findall(r"[(,]\s*`?(\w+)`?\s+COMMENT\s+''", lista))


def _devolver(nome, foto, sql, api, log, do_ddl=frozenset()):
    cat, sch, tab = nome.split(".")
    agora = {r["column_name"]: r["comment"] for r in sql(
        f"SELECT column_name, comment FROM {cat}.information_schema.columns WHERE table_schema = '{sch}' AND table_name = '{tab}'")}
    n_desc = 0
    for col, txt in foto["descricoes"].items():
        if col in agora and col not in do_ddl and agora[col] != txt:
            sql(f"COMMENT ON COLUMN {nome}.`{col}` IS '{_q(txt)}'")
            n_desc += 1
    ok_tags = ok_col = 0
    wiki = "sem Wiki"
    if api:
        ok_tags = sum(_tag(api, "tables", nome, k, v) for k, v in foto["tags"])
        ok_col = sum(_tag(api, "columns", f"{nome}.{c}", k, v) for c, k, v in foto["tags_coluna"] if c in agora)
        if foto["wiki"]:
            st, _ = api("PATCH", f"/api/2.0/knowledge/tables/{nome}/page?update_mask=body,description,state", foto["wiki"])
            wiki = "Wiki devolvida" if st == 200 else f"Wiki falhou ({st})"
    log(f"  {nome}: recriada; devolvidas {n_desc} descrições, {ok_tags}/{len(foto['tags'])} tags, "
        f"{ok_col}/{len(foto['tags_coluna'])} tags de coluna, {wiki}")


def garantir_view(nome, comentario, consulta, sql, api=None, log=print, ddl=None):
    """Cria a view se não existe, recria só se a definição mudou (devolvendo a governança). Retorna o que fez.

    ddl: DDL completo a executar no lugar do `CREATE OR REPLACE VIEW nome COMMENT .. AS consulta` montado aqui
    (por exemplo, com a lista de colunas e seus COMMENT). A comparação de definição continua usando `consulta`: mudar só
    uma descrição do DDL devolve "igual" e não chega à view.
    """
    cat, sch, tab = nome.split(".")
    atual = sql(f"SELECT view_definition FROM {cat}.information_schema.views WHERE table_schema = '{sch}' AND table_name = '{tab}'")
    if atual and _norm(atual[0]["view_definition"]) == _norm(consulta):
        return "igual"
    foto = _foto(nome, sql, api) if atual else None
    sql(ddl or f"CREATE OR REPLACE VIEW {nome} COMMENT '{_q(comentario)}' AS {consulta}")
    if foto is None:
        log(f"  {nome}: criada (rode governanca/aplicar_semantica.py para tags e Wiki)")
        return "criada"
    _devolver(nome, foto, sql, api, log, _descritas(ddl, consulta))
    return "recriada"


def descrever_colunas(nome, descricoes, sql):
    """Grava a descrição das colunas que ainda não a têm igual (views com colunas calculadas não herdam descrição)."""
    cat, sch, tab = nome.split(".")
    agora = {r["column_name"]: r["comment"] for r in sql(
        f"SELECT column_name, comment FROM {cat}.information_schema.columns WHERE table_schema = '{sch}' AND table_name = '{tab}'")}
    n = 0
    for col, txt in descricoes.items():
        if col in agora and agora[col] != txt:
            sql(f"COMMENT ON COLUMN {nome}.`{col}` IS '{_q(txt)}'")
            n += 1
    return n, [c for c in agora if c not in descricoes and not agora[c]]


def api_cli(perfil):
    """REST do workspace pelo Databricks CLI (uso local: replay e painel)."""
    def api(metodo, caminho, corpo=None):
        cmd = ["databricks", "api", metodo.lower(), caminho, "--profile", perfil]
        if corpo is not None:
            cmd += ["--json", json.dumps(corpo)]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            return 400, {"erro": (r.stderr or r.stdout)[:300]}
        try:
            return 200, json.loads(r.stdout or "{}")
        except ValueError:
            return 200, {}
    return api


def api_sdk():
    """REST do workspace pelo SDK (uso no notebook do job, com a identidade do job)."""
    from databricks.sdk import WorkspaceClient
    w = WorkspaceClient()

    def api(metodo, caminho, corpo=None):
        base, _, qs = caminho.partition("?")
        try:
            return 200, w.api_client.do(metodo, base, query=dict(urllib.parse.parse_qsl(qs)) or None, body=corpo) or {}
        except Exception as e:  # noqa: BLE001 - devolve o erro para o log em vez de parar a carga
            return 400, {"erro": str(e)[:300]}
    return api


def _sql(q):
    return [r.asDict() for r in spark.sql(q).collect()]

acao_vig = garantir_view(f"{GOLD}.v_fechamento_mensal", "", 'SELECT fechamento_sk, periodo_contabil, data_fechamento_sk, versao_fechamento, congelado_em, motivo, produto_sk, faixa_atraso_sk, qtd_pendencias_abertas, valor_parcela_aberto, valor_total_pendente, qtd_baixas_liquidas, valor_recuperado_liquido, _execucao_id FROM pos_venda.gold.fact_fechamento_mensal QUALIFY versao_fechamento = max(versao_fechamento) OVER (PARTITION BY periodo_contabil)', _sql, api_sdk(), ddl="CREATE OR REPLACE VIEW pos_venda.gold.v_fechamento_mensal (\n  fechamento_sk COMMENT 'Chave da linha do fechamento: xxhash64 do período, da versão, do produto e da faixa de atraso.',\n  periodo_contabil COMMENT 'Período contábil do fechamento (yyyy-MM, o da dim_data).',\n  data_fechamento_sk COMMENT 'Último dia do período contábil (yyyyMMdd) para dim_data: o dia da foto do saldo.',\n  versao_fechamento COMMENT 'Versão do fechamento do mês: 1 no congelamento; a seguinte a cada reabertura com motivo. Vale a maior.',\n  congelado_em COMMENT 'Momento em que a versão foi gravada. Uma versão gravada não muda.',\n  motivo COMMENT 'Por que a versão existe: fechamento mensal (versão 1) ou o motivo informado na reabertura.',\n  produto_sk COMMENT 'Chave do produto para dim_produto.',\n  faixa_atraso_sk COMMENT 'Chave da faixa de atraso para dim_faixa_atraso: no saldo, a do último dia do mês; no recuperado, a do dia do pagamento.',\n  qtd_pendencias_abertas COMMENT 'Pendências em aberto no último dia do mês (da fato snapshot).',\n  valor_parcela_aberto COMMENT 'Soma das parcelas em aberto no último dia do mês, em R$. Semiaditivo: não some meses.',\n  valor_total_pendente COMMENT 'Saldo em aberto no último dia do mês em R$ (parcela + multa + juros, da fato snapshot). Semiaditivo: não some meses.',\n  qtd_baixas_liquidas COMMENT 'Baixas líquidas do mês (pagamentos menos estornos que desfazem pagamento), da fato de movimentos.',\n  valor_recuperado_liquido COMMENT 'Recuperado líquido no mês em R$ (pagamentos menos estornos), da fato de movimentos. Aditivo entre meses.',\n  _execucao_id COMMENT 'Execução do job de carga que gravou a linha (run_id do Lakeflow Jobs); casa com pos_venda.sustentacao.execucoes_tarefa. Nulo nas linhas gravadas antes de 12/12/2026 (N107).'\n)\nCOMMENT 'Fechamento mensal vigente: a maior versao de cada periodo contabil (N104).'\nAS SELECT fechamento_sk, periodo_contabil, data_fechamento_sk, versao_fechamento, congelado_em, motivo, produto_sk, faixa_atraso_sk, qtd_pendencias_abertas, valor_parcela_aberto, valor_total_pendente, qtd_baixas_liquidas, valor_recuperado_liquido, _execucao_id FROM pos_venda.gold.fact_fechamento_mensal QUALIFY versao_fechamento = max(versao_fechamento) OVER (PARTITION BY periodo_contabil)")
acao_dif = garantir_view(f"{GOLD}.v_fechamento_diferencas", "", "WITH c AS (SELECT fechamento_sk, periodo_contabil, data_fechamento_sk, versao_fechamento, congelado_em, motivo, produto_sk, faixa_atraso_sk, qtd_pendencias_abertas, valor_parcela_aberto, valor_total_pendente, qtd_baixas_liquidas, valor_recuperado_liquido, _execucao_id FROM pos_venda.gold.fact_fechamento_mensal QUALIFY versao_fechamento = max(versao_fechamento) OVER (PARTITION BY periodo_contabil)),\nr AS (WITH p AS (SELECT DISTINCT periodo_contabil, data_fechamento_sk FROM pos_venda.gold.fact_fechamento_mensal),\nsaldo AS (\n  SELECT p.periodo_contabil, p.data_fechamento_sk, s.produto_sk, s.faixa_atraso_sk,\n    sum(s.qtd_pendencias) AS qtd_pendencias_abertas, sum(s.valor_parcela) AS valor_parcela_aberto,\n    sum(s.valor_total_pendente) AS valor_total_pendente\n  FROM p JOIN pos_venda.gold.fact_pagamento_pendente_snapshot s ON s.data_referencia_sk = p.data_fechamento_sk\n  GROUP BY ALL\n),\nrec AS (\n  SELECT p.periodo_contabil, p.data_fechamento_sk, m.produto_sk, m.faixa_atraso_sk,\n    sum(m.qtd_baixas) AS qtd_baixas_liquidas, sum(m.valor_pago) AS valor_recuperado_liquido\n  FROM p JOIN pos_venda.gold.fact_movimento_financeiro m\n    ON m.data_movimento_sk BETWEEN CAST(replace(p.periodo_contabil, '-', '') || '01' AS INT) AND p.data_fechamento_sk \n  GROUP BY ALL\n)\nSELECT coalesce(saldo.periodo_contabil, rec.periodo_contabil) AS periodo_contabil,\n  coalesce(saldo.data_fechamento_sk, rec.data_fechamento_sk) AS data_fechamento_sk,\n  coalesce(saldo.produto_sk, rec.produto_sk) AS produto_sk, coalesce(saldo.faixa_atraso_sk, rec.faixa_atraso_sk) AS faixa_atraso_sk,\n  CAST(coalesce(qtd_pendencias_abertas, 0) AS INT) AS qtd_pendencias_abertas,\n  CAST(coalesce(valor_parcela_aberto, 0) AS DECIMAL(16,2)) AS valor_parcela_aberto,\n  CAST(coalesce(valor_total_pendente, 0) AS DECIMAL(16,2)) AS valor_total_pendente,\n  CAST(coalesce(qtd_baixas_liquidas, 0) AS INT) AS qtd_baixas_liquidas,\n  CAST(coalesce(valor_recuperado_liquido, 0) AS DECIMAL(16,2)) AS valor_recuperado_liquido\nFROM saldo FULL OUTER JOIN rec\n  ON rec.periodo_contabil = saldo.periodo_contabil AND rec.produto_sk <=> saldo.produto_sk AND rec.faixa_atraso_sk <=> saldo.faixa_atraso_sk),\nv AS (SELECT periodo_contabil, max(versao_fechamento) AS versao_fechamento, max(congelado_em) AS congelado_em\n      FROM c GROUP BY periodo_contabil)\nSELECT coalesce(c.periodo_contabil, r.periodo_contabil) AS periodo_contabil, v.versao_fechamento, v.congelado_em,\n  coalesce(c.produto_sk, r.produto_sk) AS produto_sk, coalesce(c.faixa_atraso_sk, r.faixa_atraso_sk) AS faixa_atraso_sk,\n  coalesce(c.qtd_pendencias_abertas, 0) AS qtd_pendencias_abertas_congelado, coalesce(r.qtd_pendencias_abertas, 0) AS qtd_pendencias_abertas_recalculado, coalesce(r.qtd_pendencias_abertas, 0) - coalesce(c.qtd_pendencias_abertas, 0) AS qtd_pendencias_abertas_ajuste,\n  coalesce(c.valor_parcela_aberto, 0) AS valor_parcela_aberto_congelado, coalesce(r.valor_parcela_aberto, 0) AS valor_parcela_aberto_recalculado, coalesce(r.valor_parcela_aberto, 0) - coalesce(c.valor_parcela_aberto, 0) AS valor_parcela_aberto_ajuste,\n  coalesce(c.valor_total_pendente, 0) AS valor_total_pendente_congelado, coalesce(r.valor_total_pendente, 0) AS valor_total_pendente_recalculado, coalesce(r.valor_total_pendente, 0) - coalesce(c.valor_total_pendente, 0) AS valor_total_pendente_ajuste,\n  coalesce(c.qtd_baixas_liquidas, 0) AS qtd_baixas_liquidas_congelado, coalesce(r.qtd_baixas_liquidas, 0) AS qtd_baixas_liquidas_recalculado, coalesce(r.qtd_baixas_liquidas, 0) - coalesce(c.qtd_baixas_liquidas, 0) AS qtd_baixas_liquidas_ajuste,\n  coalesce(c.valor_recuperado_liquido, 0) AS valor_recuperado_liquido_congelado, coalesce(r.valor_recuperado_liquido, 0) AS valor_recuperado_liquido_recalculado, coalesce(r.valor_recuperado_liquido, 0) - coalesce(c.valor_recuperado_liquido, 0) AS valor_recuperado_liquido_ajuste\nFROM c FULL OUTER JOIN r\n  ON r.periodo_contabil = c.periodo_contabil AND r.produto_sk <=> c.produto_sk AND r.faixa_atraso_sk <=> c.faixa_atraso_sk\nJOIN v ON v.periodo_contabil = coalesce(c.periodo_contabil, r.periodo_contabil)\nWHERE coalesce(c.qtd_pendencias_abertas, 0) <> coalesce(r.qtd_pendencias_abertas, 0) OR coalesce(c.valor_parcela_aberto, 0) <> coalesce(r.valor_parcela_aberto, 0) OR coalesce(c.valor_total_pendente, 0) <> coalesce(r.valor_total_pendente, 0) OR coalesce(c.qtd_baixas_liquidas, 0) <> coalesce(r.qtd_baixas_liquidas, 0) OR coalesce(c.valor_recuperado_liquido, 0) <> coalesce(r.valor_recuperado_liquido, 0)", _sql, api_sdk(), ddl="CREATE OR REPLACE VIEW pos_venda.gold.v_fechamento_diferencas (\n  periodo_contabil COMMENT 'Período contábil no formato yyyy-MM. Hoje é o mês civil; a coluna existe para o dono trocar a regra sem mudar as consultas.',\n  versao_fechamento COMMENT 'Versão vigente (a maior) do fechamento do mês.',\n  congelado_em COMMENT 'Momento em que a versão vigente foi gravada.',\n  produto_sk COMMENT 'Chave substituta do produto para dim_produto.',\n  faixa_atraso_sk COMMENT 'Chave substituta da faixa de atraso para dim_faixa_atraso (calculada no dia da foto).',\n  qtd_pendencias_abertas_congelado COMMENT 'Na versão vigente do fechamento: pendências em aberto no último dia do mês.',\n  qtd_pendencias_abertas_recalculado COMMENT 'Recalculado agora (todos os movimentos e a foto de hoje do último dia): pendências em aberto no último dia do mês.',\n  qtd_pendencias_abertas_ajuste COMMENT 'Ajuste retroativo = recalculado menos congelado: pendências em aberto no último dia do mês.',\n  valor_parcela_aberto_congelado COMMENT 'Na versão vigente do fechamento: soma das parcelas em aberto no último dia do mês, em R$.',\n  valor_parcela_aberto_recalculado COMMENT 'Recalculado agora (todos os movimentos e a foto de hoje do último dia): soma das parcelas em aberto no último dia do mês, em R$.',\n  valor_parcela_aberto_ajuste COMMENT 'Ajuste retroativo = recalculado menos congelado: soma das parcelas em aberto no último dia do mês, em R$.',\n  valor_total_pendente_congelado COMMENT 'Na versão vigente do fechamento: saldo em aberto no último dia do mês, em R$.',\n  valor_total_pendente_recalculado COMMENT 'Recalculado agora (todos os movimentos e a foto de hoje do último dia): saldo em aberto no último dia do mês, em R$.',\n  valor_total_pendente_ajuste COMMENT 'Ajuste retroativo = recalculado menos congelado: saldo em aberto no último dia do mês, em R$.',\n  qtd_baixas_liquidas_congelado COMMENT 'Na versão vigente do fechamento: baixas líquidas do mês.',\n  qtd_baixas_liquidas_recalculado COMMENT 'Recalculado agora (todos os movimentos e a foto de hoje do último dia): baixas líquidas do mês.',\n  qtd_baixas_liquidas_ajuste COMMENT 'Ajuste retroativo = recalculado menos congelado: baixas líquidas do mês.',\n  valor_recuperado_liquido_congelado COMMENT 'Na versão vigente do fechamento: recuperado líquido do mês, em R$.',\n  valor_recuperado_liquido_recalculado COMMENT 'Recalculado agora (todos os movimentos e a foto de hoje do último dia): recuperado líquido do mês, em R$.',\n  valor_recuperado_liquido_ajuste COMMENT 'Ajuste retroativo = recalculado menos congelado: recuperado líquido do mês, em R$.'\n)\nCOMMENT 'Ajustes retroativos: o fechamento vigente de cada mes comparado com o mes recalculado agora; so as linhas que mudaram (N104).'\nAS WITH c AS (SELECT fechamento_sk, periodo_contabil, data_fechamento_sk, versao_fechamento, congelado_em, motivo, produto_sk, faixa_atraso_sk, qtd_pendencias_abertas, valor_parcela_aberto, valor_total_pendente, qtd_baixas_liquidas, valor_recuperado_liquido, _execucao_id FROM pos_venda.gold.fact_fechamento_mensal QUALIFY versao_fechamento = max(versao_fechamento) OVER (PARTITION BY periodo_contabil)),\nr AS (WITH p AS (SELECT DISTINCT periodo_contabil, data_fechamento_sk FROM pos_venda.gold.fact_fechamento_mensal),\nsaldo AS (\n  SELECT p.periodo_contabil, p.data_fechamento_sk, s.produto_sk, s.faixa_atraso_sk,\n    sum(s.qtd_pendencias) AS qtd_pendencias_abertas, sum(s.valor_parcela) AS valor_parcela_aberto,\n    sum(s.valor_total_pendente) AS valor_total_pendente\n  FROM p JOIN pos_venda.gold.fact_pagamento_pendente_snapshot s ON s.data_referencia_sk = p.data_fechamento_sk\n  GROUP BY ALL\n),\nrec AS (\n  SELECT p.periodo_contabil, p.data_fechamento_sk, m.produto_sk, m.faixa_atraso_sk,\n    sum(m.qtd_baixas) AS qtd_baixas_liquidas, sum(m.valor_pago) AS valor_recuperado_liquido\n  FROM p JOIN pos_venda.gold.fact_movimento_financeiro m\n    ON m.data_movimento_sk BETWEEN CAST(replace(p.periodo_contabil, '-', '') || '01' AS INT) AND p.data_fechamento_sk \n  GROUP BY ALL\n)\nSELECT coalesce(saldo.periodo_contabil, rec.periodo_contabil) AS periodo_contabil,\n  coalesce(saldo.data_fechamento_sk, rec.data_fechamento_sk) AS data_fechamento_sk,\n  coalesce(saldo.produto_sk, rec.produto_sk) AS produto_sk, coalesce(saldo.faixa_atraso_sk, rec.faixa_atraso_sk) AS faixa_atraso_sk,\n  CAST(coalesce(qtd_pendencias_abertas, 0) AS INT) AS qtd_pendencias_abertas,\n  CAST(coalesce(valor_parcela_aberto, 0) AS DECIMAL(16,2)) AS valor_parcela_aberto,\n  CAST(coalesce(valor_total_pendente, 0) AS DECIMAL(16,2)) AS valor_total_pendente,\n  CAST(coalesce(qtd_baixas_liquidas, 0) AS INT) AS qtd_baixas_liquidas,\n  CAST(coalesce(valor_recuperado_liquido, 0) AS DECIMAL(16,2)) AS valor_recuperado_liquido\nFROM saldo FULL OUTER JOIN rec\n  ON rec.periodo_contabil = saldo.periodo_contabil AND rec.produto_sk <=> saldo.produto_sk AND rec.faixa_atraso_sk <=> saldo.faixa_atraso_sk),\nv AS (SELECT periodo_contabil, max(versao_fechamento) AS versao_fechamento, max(congelado_em) AS congelado_em\n      FROM c GROUP BY periodo_contabil)\nSELECT coalesce(c.periodo_contabil, r.periodo_contabil) AS periodo_contabil, v.versao_fechamento, v.congelado_em,\n  coalesce(c.produto_sk, r.produto_sk) AS produto_sk, coalesce(c.faixa_atraso_sk, r.faixa_atraso_sk) AS faixa_atraso_sk,\n  coalesce(c.qtd_pendencias_abertas, 0) AS qtd_pendencias_abertas_congelado, coalesce(r.qtd_pendencias_abertas, 0) AS qtd_pendencias_abertas_recalculado, coalesce(r.qtd_pendencias_abertas, 0) - coalesce(c.qtd_pendencias_abertas, 0) AS qtd_pendencias_abertas_ajuste,\n  coalesce(c.valor_parcela_aberto, 0) AS valor_parcela_aberto_congelado, coalesce(r.valor_parcela_aberto, 0) AS valor_parcela_aberto_recalculado, coalesce(r.valor_parcela_aberto, 0) - coalesce(c.valor_parcela_aberto, 0) AS valor_parcela_aberto_ajuste,\n  coalesce(c.valor_total_pendente, 0) AS valor_total_pendente_congelado, coalesce(r.valor_total_pendente, 0) AS valor_total_pendente_recalculado, coalesce(r.valor_total_pendente, 0) - coalesce(c.valor_total_pendente, 0) AS valor_total_pendente_ajuste,\n  coalesce(c.qtd_baixas_liquidas, 0) AS qtd_baixas_liquidas_congelado, coalesce(r.qtd_baixas_liquidas, 0) AS qtd_baixas_liquidas_recalculado, coalesce(r.qtd_baixas_liquidas, 0) - coalesce(c.qtd_baixas_liquidas, 0) AS qtd_baixas_liquidas_ajuste,\n  coalesce(c.valor_recuperado_liquido, 0) AS valor_recuperado_liquido_congelado, coalesce(r.valor_recuperado_liquido, 0) AS valor_recuperado_liquido_recalculado, coalesce(r.valor_recuperado_liquido, 0) - coalesce(c.valor_recuperado_liquido, 0) AS valor_recuperado_liquido_ajuste\nFROM c FULL OUTER JOIN r\n  ON r.periodo_contabil = c.periodo_contabil AND r.produto_sk <=> c.produto_sk AND r.faixa_atraso_sk <=> c.faixa_atraso_sk\nJOIN v ON v.periodo_contabil = coalesce(c.periodo_contabil, r.periodo_contabil)\nWHERE coalesce(c.qtd_pendencias_abertas, 0) <> coalesce(r.qtd_pendencias_abertas, 0) OR coalesce(c.valor_parcela_aberto, 0) <> coalesce(r.valor_parcela_aberto, 0) OR coalesce(c.valor_total_pendente, 0) <> coalesce(r.valor_total_pendente, 0) OR coalesce(c.qtd_baixas_liquidas, 0) <> coalesce(r.qtd_baixas_liquidas, 0) OR coalesce(c.valor_recuperado_liquido, 0) <> coalesce(r.valor_recuperado_liquido, 0)")

meses = [r.asDict() for r in spark.sql(f"SELECT periodo_contabil, max(versao_fechamento) AS versao, count(*) AS linhas, "
                                       f"CAST(sum(valor_total_pendente) AS STRING) AS saldo, CAST(sum(valor_recuperado_liquido) AS STRING) AS recuperado "
                                       f"FROM {GOLD}.v_fechamento_mensal GROUP BY 1 ORDER BY 1").collect()]
ajustes = spark.sql(f"SELECT count(*) AS n FROM {GOLD}.v_fechamento_diferencas").first()["n"]
dbutils.notebook.exit(json.dumps({"acao": acao, "linhas_acrescentadas": depois - antes, "meses": meses, "ajustes_retroativos": ajustes,
                                  "visoes": {"vigente": acao_vig, "diferencas": acao_dif}, "fks": fk_status,
                                  "execucao_id": _EXEC or None}, default=str))

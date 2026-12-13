"""Fechamento mensal congelado (N104): o número de um mês apresentado não muda sem registro.

`gold.fact_fechamento_mensal` é uma fato agregada que só acrescenta linhas. Grão: período contábil × versão do
fechamento × produto × faixa de atraso (PK fechamento_sk). Duas famílias de medida, cada uma pela sua regra:

- saldo em aberto no último dia do mês (da fato snapshot, que é semiaditiva: vale só o último dia, nunca a soma);
- recuperado líquido no mês (da fato de movimentos, aditiva), só com os movimentos registrados até o último dia do
  mês (`data_registro_sk`, N101): o mês fica como estava no fechamento, mesmo congelado depois.

Regras:
- a carga congela (versão 1) todo mês cujo último dia já está na fato snapshot e que ainda não tem fechamento;
  mês congelado não é regravado, nem quando a snapshot do dia é recalculada;
- reabrir um mês só com o parâmetro `reabrir_periodo` (yyyy-MM) e um `motivo_reabertura`: grava a versão seguinte,
  com os valores recalculados agora e o motivo. As versões anteriores continuam na tabela;
- `v_fechamento_mensal` mostra a versão vigente (a maior) de cada mês;
- `v_fechamento_diferencas` compara a versão vigente com o mês recalculado agora e lista cada ajuste retroativo
  (pagamento registrado depois do fechamento, estorno, foto da snapshot recalculada).

O período contábil é o da `dim_data` (N103), hoje o mês civil.
"""

TABELA = "fact_fechamento_mensal"
VISAO = "v_fechamento_mensal"
DIFERENCAS = "v_fechamento_diferencas"

COLUNAS = [
    ("fechamento_sk", "BIGINT", True), ("periodo_contabil", "STRING", True), ("data_fechamento_sk", "INT", True),
    ("versao_fechamento", "INT", True), ("congelado_em", "TIMESTAMP", True), ("motivo", "STRING", True),
    ("produto_sk", "BIGINT", False), ("faixa_atraso_sk", "BIGINT", False),
    ("qtd_pendencias_abertas", "INT", True), ("valor_parcela_aberto", "DECIMAL(16,2)", True),
    ("valor_total_pendente", "DECIMAL(16,2)", True), ("qtd_baixas_liquidas", "INT", True),
    ("valor_recuperado_liquido", "DECIMAL(16,2)", True), ("_execucao_id", "BIGINT", False),
]
MEDIDAS = ["qtd_pendencias_abertas", "valor_parcela_aberto", "valor_total_pendente", "qtd_baixas_liquidas",
           "valor_recuperado_liquido"]

FKS = [("produto_sk", "dim_produto", "produto_sk"), ("faixa_atraso_sk", "dim_faixa_atraso", "faixa_atraso_sk"),
       ("data_fechamento_sk", "dim_data", "data_sk")]


def sql_valores(gold, periodos, so_registrado_ate_fechamento):
    """Valores dos meses de `periodos` (subconsulta com periodo_contabil e data_fechamento_sk), por produto e faixa.
    Com `so_registrado_ate_fechamento`, o recuperado só conta os movimentos registrados até o último dia do mês."""
    registro = "AND m.data_registro_sk <= p.data_fechamento_sk" if so_registrado_ate_fechamento else ""
    return f"""WITH p AS ({periodos}),
saldo AS (
  SELECT p.periodo_contabil, p.data_fechamento_sk, s.produto_sk, s.faixa_atraso_sk,
    sum(s.qtd_pendencias) AS qtd_pendencias_abertas, sum(s.valor_parcela) AS valor_parcela_aberto,
    sum(s.valor_total_pendente) AS valor_total_pendente
  FROM p JOIN {gold}.fact_pagamento_pendente_snapshot s ON s.data_referencia_sk = p.data_fechamento_sk
  GROUP BY ALL
),
rec AS (
  SELECT p.periodo_contabil, p.data_fechamento_sk, m.produto_sk, m.faixa_atraso_sk,
    sum(m.qtd_baixas) AS qtd_baixas_liquidas, sum(m.valor_pago) AS valor_recuperado_liquido
  FROM p JOIN {gold}.fact_movimento_financeiro m
    ON m.data_movimento_sk BETWEEN CAST(replace(p.periodo_contabil, '-', '') || '01' AS INT) AND p.data_fechamento_sk {registro}
  GROUP BY ALL
)
SELECT coalesce(saldo.periodo_contabil, rec.periodo_contabil) AS periodo_contabil,
  coalesce(saldo.data_fechamento_sk, rec.data_fechamento_sk) AS data_fechamento_sk,
  coalesce(saldo.produto_sk, rec.produto_sk) AS produto_sk, coalesce(saldo.faixa_atraso_sk, rec.faixa_atraso_sk) AS faixa_atraso_sk,
  CAST(coalesce(qtd_pendencias_abertas, 0) AS INT) AS qtd_pendencias_abertas,
  CAST(coalesce(valor_parcela_aberto, 0) AS DECIMAL(16,2)) AS valor_parcela_aberto,
  CAST(coalesce(valor_total_pendente, 0) AS DECIMAL(16,2)) AS valor_total_pendente,
  CAST(coalesce(qtd_baixas_liquidas, 0) AS INT) AS qtd_baixas_liquidas,
  CAST(coalesce(valor_recuperado_liquido, 0) AS DECIMAL(16,2)) AS valor_recuperado_liquido
FROM saldo FULL OUTER JOIN rec
  ON rec.periodo_contabil = saldo.periodo_contabil AND rec.produto_sk <=> saldo.produto_sk AND rec.faixa_atraso_sk <=> saldo.faixa_atraso_sk"""


def periodos_a_congelar(gold, fato):
    """Meses cujo último dia já está na fato snapshot e que ainda não têm fechamento."""
    return f"""SELECT d.periodo_contabil, d.data_sk AS data_fechamento_sk
  FROM {gold}.dim_data d
  WHERE d.ultimo_dia_mes
    AND d.data_sk IN (SELECT DISTINCT data_referencia_sk FROM {gold}.fact_pagamento_pendente_snapshot)
    AND d.periodo_contabil NOT IN (SELECT periodo_contabil FROM {fato})"""


def periodo_unico(gold, periodo):
    return f"SELECT periodo_contabil, data_sk AS data_fechamento_sk FROM {gold}.dim_data WHERE ultimo_dia_mes AND periodo_contabil = '{periodo}'"


def sql_inserir(fato, gold, periodos, versao, motivo, so_registrado, execucao):
    """INSERT das linhas de uma versão (append-only). `versao` é uma expressão SQL (pode depender do período)."""
    lista = ", ".join(c for c, _, _ in COLUNAS)
    return f"INSERT INTO {fato} ({lista})\n" + sql_linhas(gold, periodos, versao, motivo, so_registrado, execucao)


def sql_linhas(gold, periodos, versao, motivo, so_registrado, execucao="CAST(NULL AS BIGINT)"):
    """SELECT das linhas de uma versão do fechamento, com as colunas de COLUNAS."""
    return f"""SELECT xxhash64(v.periodo_contabil, {versao}, v.produto_sk, v.faixa_atraso_sk) AS fechamento_sk,
  v.periodo_contabil, v.data_fechamento_sk, {versao} AS versao_fechamento, current_timestamp() AS congelado_em,
  {motivo} AS motivo, v.produto_sk, v.faixa_atraso_sk, {", ".join("v." + m for m in MEDIDAS)}, {execucao} AS _execucao_id
FROM ({sql_valores(gold, periodos, so_registrado)}) v"""


def consulta_vigente(fato):
    lista = ", ".join(c for c, _, _ in COLUNAS)
    return (f"SELECT {lista} FROM {fato} "
            f"QUALIFY versao_fechamento = max(versao_fechamento) OVER (PARTITION BY periodo_contabil)")


def consulta_diferencas(fato, gold):
    """Versão vigente × o mês recalculado agora (todos os movimentos e a foto de hoje do último dia)."""
    vig = consulta_vigente(fato)
    periodos = f"SELECT DISTINCT periodo_contabil, data_fechamento_sk FROM {fato}"
    dif = " OR ".join(f"coalesce(c.{m}, 0) <> coalesce(r.{m}, 0)" for m in MEDIDAS)
    cols = ",\n  ".join(f"coalesce(c.{m}, 0) AS {m}_congelado, coalesce(r.{m}, 0) AS {m}_recalculado, "
                        f"coalesce(r.{m}, 0) - coalesce(c.{m}, 0) AS {m}_ajuste" for m in MEDIDAS)
    return f"""WITH c AS ({vig}),
r AS ({sql_valores(gold, periodos, False)}),
v AS (SELECT periodo_contabil, max(versao_fechamento) AS versao_fechamento, max(congelado_em) AS congelado_em
      FROM c GROUP BY periodo_contabil)
SELECT coalesce(c.periodo_contabil, r.periodo_contabil) AS periodo_contabil, v.versao_fechamento, v.congelado_em,
  coalesce(c.produto_sk, r.produto_sk) AS produto_sk, coalesce(c.faixa_atraso_sk, r.faixa_atraso_sk) AS faixa_atraso_sk,
  {cols}
FROM c FULL OUTER JOIN r
  ON r.periodo_contabil = c.periodo_contabil AND r.produto_sk <=> c.produto_sk AND r.faixa_atraso_sk <=> c.faixa_atraso_sk
JOIN v ON v.periodo_contabil = coalesce(c.periodo_contabil, r.periodo_contabil)
WHERE {dif}"""


# ------------------------------------------------------------------------------------------------ ensaio
# Só leitura: uma tabela de fechamento de faz de conta (subconsulta) com nov/2026 e dez/2026 congelados pela regra.
# Em nov/2026, uma linha leva 100,00 a menos de recuperado (o ajuste plantado). Dez/2026 foi reaberto: a versão 2 tem os
# valores de agora, então só a versão 2 vale e o mês não tem diferença. Esperado: 1 diferença, em nov/2026, de +100,00.
def ensaio_sql(gold):
    per = lambda p, d: f"SELECT '{p}' AS periodo_contabil, {d} AS data_fechamento_sk"
    nov = sql_linhas(gold, per("2026-11", 20261130), "1", "'fechamento mensal'", True)
    dez1 = sql_linhas(gold, per("2026-12", 20261231), "1", "'fechamento mensal'", True)
    dez2 = sql_linhas(gold, per("2026-12", 20261231), "2", "'ensaio de reabertura'", False)
    lista = ", ".join(c if c != "valor_recuperado_liquido" else
                      "CAST(valor_recuperado_liquido - CASE WHEN r = 1 THEN 100 ELSE 0 END AS DECIMAL(16,2)) AS valor_recuperado_liquido"
                      for c, _, _ in COLUNAS)
    fato = (f"(SELECT {lista} FROM (SELECT *, row_number() OVER (ORDER BY valor_recuperado_liquido DESC) AS r FROM ({nov})) "
            f"UNION ALL {dez1} UNION ALL {dez2})")
    vig = (f"SELECT periodo_contabil, versao_fechamento, count(*) AS linhas FROM ({consulta_vigente(fato)}) GROUP BY ALL")
    return consulta_diferencas(fato, gold), vig


def _ensaio():
    """python3 carga_diaria/fechamento.py ensaio: roda o ensaio no warehouse (só leitura)."""
    import pathlib
    import sys
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "governanca"))
    from sql_util import executar
    dif, vig = ensaio_sql("pos_venda.gold")
    e1, err1, linhas = executar(dif)
    e2, err2, versoes = executar(vig)
    if e1 != "SUCCEEDED" or e2 != "SUCCEEDED":
        sys.exit(f"ensaio: {e1} {err1[:300]} | {e2} {err2[:300]}")
    versoes = sorted((r["periodo_contabil"], int(r["versao_fechamento"])) for r in versoes)
    checks = [
        ("vigente: nov/2026 na versão 1 e dez/2026 na versão 2", versoes == [("2026-11", 1), ("2026-12", 2)]),
        ("1 linha de diferença", len(linhas) == 1),
        ("a diferença é de nov/2026", bool(linhas) and linhas[0]["periodo_contabil"] == "2026-11"),
        ("ajuste do recuperado = +100,00", bool(linhas) and float(linhas[0]["valor_recuperado_liquido_ajuste"]) == 100.0),
        ("saldo sem ajuste", bool(linhas) and float(linhas[0]["valor_total_pendente_ajuste"]) == 0.0),
    ]
    for nome, ok in checks:
        print("ok  " if ok else "ERRO", nome)
    print(f"ensaio do fechamento: {sum(ok for _, ok in checks)}/{len(checks)}")
    sys.exit(0 if all(ok for _, ok in checks) else 1)


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["ensaio"]:
        _ensaio()
    else:
        sys.exit("uso: python3 carga_diaria/fechamento.py ensaio")

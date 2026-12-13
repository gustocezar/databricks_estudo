"""Fato de movimentos financeiros da gold (N101, C42 opção B, escolha do dono em 12/12/2026).

Grão: 1 linha por movimento, que é um evento BAIXA (pagamento) ou ESTORNO da silver, sem as cópias duplicadas
(mesma pendência, tipo e data de extração). A tabela só acrescenta linhas: um estorno de mês fechado entra como linha
negativa no mês do estorno, e o mês original não muda.

- PAGAMENTO: sinal +1, medidas do evento, data do movimento = data da baixa.
- ESTORNO: sinal -1. Desfaz o último pagamento ativo da pendência (o último antes dele, se não houve outro estorno
  depois desse pagamento) e espelha esse pagamento: as mesmas dimensões e as mesmas medidas, com sinal negativo.
  A data do movimento é o dia em que o estorno chegou. Sem pagamento ativo, o estorno entra com medidas 0, para não
  sumir do registro (na base, os estornos vêm do incidente I16 e nenhum tem pagamento ativo).
- Pagamento parcial: o grão é o movimento, não a pendência, então dois pagamentos da mesma pendência são duas linhas.

`data_registro_sk` é o dia em que o evento chegou. O recuperado de um mês, como estava numa data D, é a soma dos
movimentos do mês com `data_registro_sk <= D`: o fechamento fica reproduzível.

As chaves das versões (SCD2) seguem a fato snapshot: a versão vigente no dia de registro do pagamento (no estorno, a
do pagamento desfeito). Como as dimensões de versão são recalculadas a cada carga (C19, L120), o notebook confere essas
duas chaves em todas as linhas e corrige por MERGE só as que mudaram. São chaves substitutas, não valores: o MERGE não
reescreve nenhum valor financeiro.

Este módulo só monta o SQL. O gerador copia o texto pronto para o notebook 35; o mesmo SQL roda sobre uma tabela de
eventos de ensaio (`ensaio_sql`) para provar estorno de mês fechado e pagamento parcial sem tocar a gold.
"""

TABELA = "fact_movimento_financeiro"

# colunas do evento que descrevem o pagamento: no estorno com alvo, vêm do pagamento desfeito
FONTE = ["numero_apolice", "numero_parcela", "data_vencimento", "data_baixa", "data_extracao", "cliente_id", "produto_codigo",
         "corretor_id", "ponto_venda_codigo", "periodicidade_pagamento", "forma_pagamento", "motivo_pendencia", "dias_atraso",
         "valor_parcela", "valor_multa", "valor_juros", "valor_pago"]

# (coluna, tipo SQL, NOT NULL) na ordem da tabela
COLUNAS = [
    ("movimento_sk", "BIGINT", True), ("pendencia_id", "STRING", True), ("tipo_movimento", "STRING", True),
    ("sinal", "INT", True), ("movimento_estornado_sk", "BIGINT", False),
    ("numero_apolice", "STRING", False), ("numero_parcela", "INT", False),
    ("data_movimento_sk", "INT", True), ("data_registro_sk", "INT", True), ("data_vencimento_sk", "INT", False),
    ("cliente_sk", "BIGINT", False), ("cliente_versao_sk", "BIGINT", False), ("apolice_sk", "BIGINT", False),
    ("apolice_versao_sk", "BIGINT", False), ("produto_sk", "BIGINT", False), ("corretor_sk", "BIGINT", False),
    ("ponto_venda_sk", "BIGINT", False), ("periodicidade_sk", "BIGINT", False), ("forma_pagamento_sk", "BIGINT", False),
    ("motivo_pendencia_sk", "BIGINT", False), ("faixa_atraso_sk", "BIGINT", False),
    ("qtd_baixas", "INT", False), ("valor_parcela", "DECIMAL(14,2)", False), ("valor_multa", "DECIMAL(14,2)", False),
    ("valor_juros", "DECIMAL(14,2)", False), ("valor_pago", "DECIMAL(14,2)", False), ("dias_atraso_na_baixa", "INT", False),
    ("_carga_ts", "TIMESTAMP", False), ("_execucao_id", "BIGINT", False),
]

# colunas da visão fact_baixa (as da tabela antiga, na mesma ordem, mais _execucao_id), com a origem na fato de movimentos
COLUNAS_BAIXA = [
    ("pendencia_id", "pendencia_id"), ("numero_apolice", "numero_apolice"), ("numero_parcela", "numero_parcela"),
    ("data_baixa_sk", "data_movimento_sk"), ("data_vencimento_sk", "data_vencimento_sk"),
    ("cliente_sk", "cliente_sk"), ("cliente_versao_sk", "cliente_versao_sk"), ("apolice_sk", "apolice_sk"),
    ("apolice_versao_sk", "apolice_versao_sk"), ("produto_sk", "produto_sk"), ("corretor_sk", "corretor_sk"),
    ("ponto_venda_sk", "ponto_venda_sk"), ("periodicidade_sk", "periodicidade_sk"), ("forma_pagamento_sk", "forma_pagamento_sk"),
    ("motivo_pendencia_sk", "motivo_pendencia_sk"), ("faixa_atraso_sk", "faixa_atraso_sk"), ("qtd_baixas", "qtd_baixas"),
    ("valor_parcela", "valor_parcela"), ("valor_multa", "valor_multa"), ("valor_juros", "valor_juros"),
    ("valor_pago", "valor_pago"), ("dias_atraso_na_baixa", "dias_atraso_na_baixa"), ("_carga_ts", "_carga_ts"),
    ("_execucao_id", "_execucao_id"),
]

# chaves estrangeiras informativas (sem RELY: forma de pagamento tem órfãs de propósito)
FKS = [("cliente_sk", "dim_cliente", "cliente_sk"), ("cliente_versao_sk", "dim_cliente_versao", "cliente_versao_sk"),
       ("apolice_sk", "dim_apolice", "apolice_sk"), ("apolice_versao_sk", "dim_apolice_versao", "apolice_versao_sk"),
       ("produto_sk", "dim_produto", "produto_sk"), ("corretor_sk", "dim_corretor", "corretor_sk"),
       ("ponto_venda_sk", "dim_ponto_venda", "ponto_venda_sk"), ("periodicidade_sk", "dim_periodicidade", "periodicidade_sk"),
       ("forma_pagamento_sk", "dim_forma_pagamento", "forma_pagamento_sk"),
       ("motivo_pendencia_sk", "dim_motivo_pendencia", "motivo_pendencia_sk"),
       ("faixa_atraso_sk", "dim_faixa_atraso", "faixa_atraso_sk"), ("data_movimento_sk", "dim_data", "data_sk"),
       ("data_registro_sk", "dim_data", "data_sk"), ("data_vencimento_sk", "dim_data", "data_sk")]


def _dsk(c):
    return f"CAST(date_format({c}, 'yyyyMMdd') AS INT)"


def sql_movimentos(eventos, gold, regras, execucao="CAST(NULL AS BIGINT)"):
    """SELECT de todos os movimentos (as colunas de COLUNAS, com os nomes). `eventos` é a silver ou um ensaio."""
    cols_ev = ", ".join(c for c in FONTE if c != "data_extracao")
    base = ",\n    ".join(f"CASE WHEN p.movimento_sk IS NOT NULL THEN p.{c} ELSE a.{c} END AS b_{c}" for c in FONTE)
    medida = lambda c, t: f"CAST(m.sinal * m.efetivo * coalesce(m.b_{c}, 0) AS {t}) AS {c}"
    return f"""WITH ev AS (   -- eventos financeiros sem as cópias duplicadas (mesma pendência, tipo e dia de extração)
  SELECT pendencia_id, tipo_evento, data_extracao, _silver_ts, {cols_ev}
  FROM {eventos} WHERE tipo_evento IN ('BAIXA', 'ESTORNO')
  QUALIFY row_number() OVER (PARTITION BY pendencia_id, tipo_evento, data_extracao ORDER BY _silver_ts) = 1
),
o AS (
  SELECT ev.*, CASE tipo_evento WHEN 'BAIXA' THEN 'PAGAMENTO' ELSE 'ESTORNO' END AS tipo_movimento,
    xxhash64(pendencia_id, CASE tipo_evento WHEN 'BAIXA' THEN 'PAGAMENTO' ELSE 'ESTORNO' END, data_extracao) AS movimento_sk,
    row_number() OVER (PARTITION BY pendencia_id
                       ORDER BY data_extracao, CASE tipo_evento WHEN 'BAIXA' THEN 0 ELSE 1 END, _silver_ts) AS ordem
  FROM ev
),
r AS (   -- o último pagamento e o último estorno antes de cada movimento da pendência
  SELECT o.*,
    max(CASE WHEN tipo_movimento = 'PAGAMENTO' THEN ordem END) OVER w AS ult_pag,
    max(CASE WHEN tipo_movimento = 'ESTORNO' THEN ordem END) OVER w AS ult_est
  FROM o WINDOW w AS (PARTITION BY pendencia_id ORDER BY ordem ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING)
),
a AS (   -- o estorno desfaz o último pagamento, se nenhum estorno veio depois dele
  SELECT r.*, CASE WHEN tipo_movimento = 'ESTORNO' AND ult_pag IS NOT NULL AND (ult_est IS NULL OR ult_pag > ult_est)
                   THEN ult_pag END AS ordem_estornada
  FROM r
),
m AS (
  SELECT a.movimento_sk, a.pendencia_id, a.tipo_movimento, a.data_extracao AS registro, p.movimento_sk AS estornado_sk,
    CASE WHEN a.tipo_movimento = 'PAGAMENTO' THEN 1 ELSE -1 END AS sinal,
    CASE WHEN a.tipo_movimento = 'PAGAMENTO' OR p.movimento_sk IS NOT NULL THEN 1 ELSE 0 END AS efetivo,
    {base}
  FROM a LEFT JOIN o p ON p.pendencia_id = a.pendencia_id AND p.ordem = a.ordem_estornada
)
SELECT
  m.movimento_sk, m.pendencia_id, m.tipo_movimento, m.sinal, m.estornado_sk AS movimento_estornado_sk,
  m.b_numero_apolice AS numero_apolice, CAST(m.b_numero_parcela AS INT) AS numero_parcela,
  {_dsk("CASE WHEN m.tipo_movimento = 'PAGAMENTO' THEN coalesce(m.b_data_baixa, m.registro) ELSE m.registro END")} AS data_movimento_sk,
  {_dsk('m.registro')} AS data_registro_sk, {_dsk('m.b_data_vencimento')} AS data_vencimento_sk,
  xxhash64(m.b_cliente_id) AS cliente_sk, cv.cliente_versao_sk, xxhash64(m.b_numero_apolice) AS apolice_sk, av.apolice_versao_sk,
  xxhash64(m.b_produto_codigo) AS produto_sk, xxhash64(coalesce(m.b_corretor_id, 'NAO_INFORMADO')) AS corretor_sk,
  xxhash64(m.b_ponto_venda_codigo) AS ponto_venda_sk, xxhash64(m.b_periodicidade_pagamento) AS periodicidade_sk,
  xxhash64(m.b_forma_pagamento) AS forma_pagamento_sk, xxhash64(m.b_motivo_pendencia) AS motivo_pendencia_sk,
  xxhash64({regras}.faixa_atraso(CAST(m.b_dias_atraso AS INT))) AS faixa_atraso_sk,
  CAST(m.sinal * m.efetivo AS INT) AS qtd_baixas,
  {medida('valor_parcela', 'DECIMAL(14,2)')}, {medida('valor_multa', 'DECIMAL(14,2)')},
  {medida('valor_juros', 'DECIMAL(14,2)')}, {medida('valor_pago', 'DECIMAL(14,2)')},
  CAST(m.b_dias_atraso AS INT) AS dias_atraso_na_baixa,
  current_timestamp() AS _carga_ts, {execucao} AS _execucao_id
FROM m
LEFT JOIN {gold}.dim_apolice_versao av
  ON av.numero_apolice = m.b_numero_apolice AND m.b_data_extracao >= av.vigente_de AND (av.vigente_ate IS NULL OR m.b_data_extracao < av.vigente_ate)
LEFT JOIN {gold}.dim_cliente_versao cv
  ON cv.cliente_sk = xxhash64(m.b_cliente_id) AND m.b_data_extracao >= cv.vigente_de AND (cv.vigente_ate IS NULL OR m.b_data_extracao < cv.vigente_ate)"""


def sql_acrescentar(fato, eventos, gold, regras, execucao):
    """Só acrescenta os movimentos que ainda não estão na fato (append-only)."""
    lista = ", ".join(c for c, _, _ in COLUNAS)
    return (f"INSERT INTO {fato} ({lista})\nSELECT n.* FROM (\n{sql_movimentos(eventos, gold, regras, execucao)}\n) n\n"
            f"WHERE NOT EXISTS (SELECT 1 FROM {fato} x WHERE x.movimento_sk = n.movimento_sk)")


def sql_coerencia_versoes(fato, gold, aplicar):
    """Versões (SCD2) esperadas para cada movimento, pela data de registro do pagamento (no estorno, do desfeito).

    aplicar=False: conta as linhas com chave de versão diferente da esperada. aplicar=True: MERGE só nessas linhas.
    """
    fonte = f"""SELECT mv.movimento_sk, cv.cliente_versao_sk AS cv_sk, av.apolice_versao_sk AS av_sk
  FROM (SELECT x.movimento_sk, x.cliente_sk, x.numero_apolice,
               to_date(CAST(coalesce(p.data_registro_sk, x.data_registro_sk) AS STRING), 'yyyyMMdd') AS d
        FROM {fato} x LEFT JOIN {fato} p ON p.movimento_sk = x.movimento_estornado_sk) mv
  LEFT JOIN {gold}.dim_apolice_versao av
    ON av.numero_apolice = mv.numero_apolice AND mv.d >= av.vigente_de AND (av.vigente_ate IS NULL OR mv.d < av.vigente_ate)
  LEFT JOIN {gold}.dim_cliente_versao cv
    ON cv.cliente_sk = mv.cliente_sk AND mv.d >= cv.vigente_de AND (cv.vigente_ate IS NULL OR mv.d < cv.vigente_ate)"""
    difere = "(NOT (t.cliente_versao_sk <=> s.cv_sk) OR NOT (t.apolice_versao_sk <=> s.av_sk))"
    if not aplicar:
        return f"SELECT count(*) AS incoerentes FROM {fato} t JOIN ({fonte}) s ON s.movimento_sk = t.movimento_sk WHERE {difere}"
    return (f"MERGE INTO {fato} t USING ({fonte}) s ON t.movimento_sk = s.movimento_sk\n"
            f"WHEN MATCHED AND {difere} THEN UPDATE SET t.cliente_versao_sk = s.cv_sk, t.apolice_versao_sk = s.av_sk")


def consulta_baixa(fato):
    """A visão fact_baixa: 1 linha por pendência paga, o primeiro pagamento depois do último estorno (a regra de antes)."""
    sel = ", ".join(c if c == o else f"{o} AS {c}" for c, o in COLUNAS_BAIXA)
    return (f"WITH est AS (SELECT pendencia_id, max(data_registro_sk) AS ultimo_estorno FROM {fato} "
            f"WHERE tipo_movimento = 'ESTORNO' GROUP BY pendencia_id), "
            f"p AS (SELECT m.* FROM {fato} m LEFT JOIN est ON est.pendencia_id = m.pendencia_id "
            f"WHERE m.tipo_movimento = 'PAGAMENTO' AND (est.ultimo_estorno IS NULL OR m.data_registro_sk > est.ultimo_estorno) "
            f"QUALIFY row_number() OVER (PARTITION BY m.pendencia_id ORDER BY m.data_registro_sk, m.movimento_sk) = 1) "
            f"SELECT {sel} FROM p")


# ------------------------------------------------------------------------------------------------ ensaio
# Eventos de ensaio (sem dado pessoal): A paga em 15/12 e é estornada em 05/01 (mês fechado); B paga em duas parcelas
# (pagamento parcial); C é estornada sem pagamento ativo; D paga, é estornada e paga de novo.
ENSAIO = [
    # pendencia, tipo, extracao, baixa, valor_pago
    ("PDA", "BAIXA", "2026-12-15", "2026-12-15", 100.00),
    ("PDA", "ESTORNO", "2027-01-05", None, None),
    ("PDB", "BAIXA", "2026-12-10", "2026-12-10", 40.00),
    ("PDB", "BAIXA", "2026-12-20", "2026-12-20", 60.00),
    ("PDC", "ESTORNO", "2026-12-11", None, None),
    ("PDD", "BAIXA", "2026-12-01", "2026-12-01", 30.00),
    ("PDD", "BAIXA", "2026-12-01", "2026-12-01", 30.00),   # cópia duplicada do evento
    ("PDD", "ESTORNO", "2026-12-03", None, None),
    ("PDD", "BAIXA", "2026-12-04", "2026-12-04", 31.00),
]


def ensaio_eventos():
    """Os eventos de ensaio como subconsulta com as colunas que sql_movimentos lê."""
    linhas = []
    for i, (pid, tipo, ext, baixa, pago) in enumerate(ENSAIO):
        b = f"DATE'{baixa}'" if baixa else "CAST(NULL AS DATE)"
        v = f"CAST({pago} AS DECIMAL(14,2))" if pago is not None else "CAST(NULL AS DECIMAL(14,2))"
        linhas.append(f"('{pid}', '{tipo}', DATE'{ext}', TIMESTAMP'2027-01-10 00:00:00' + make_interval(0,0,0,0,0,0,{i}), "
                      f"'AP{pid}', 1, DATE'2026-11-30', {b}, 'CL{pid}', 'PROD', CAST(NULL AS STRING), 'PV', 'MENSAL', 'BOLETO', "
                      f"'ATRASO', 5, CAST(10 AS DECIMAL(14,2)), CAST(1 AS DECIMAL(14,2)), CAST(1 AS DECIMAL(14,2)), {v})")
    cols = ("pendencia_id, tipo_evento, data_extracao, _silver_ts, numero_apolice, numero_parcela, data_vencimento, data_baixa, "
            "cliente_id, produto_codigo, corretor_id, ponto_venda_codigo, periodicidade_pagamento, forma_pagamento, "
            "motivo_pendencia, dias_atraso, valor_parcela, valor_multa, valor_juros, valor_pago")
    return "(SELECT * FROM VALUES\n  " + ",\n  ".join(linhas) + f"\n  AS t({cols}))"


def ensaio_sql(gold, regras):
    """Resultado esperado do ensaio, por pendência: recuperado por mês do movimento e baixas líquidas."""
    return (f"WITH mv AS ({sql_movimentos(ensaio_eventos(), gold, regras)})\n"
            "SELECT pendencia_id, tipo_movimento, data_movimento_sk, data_registro_sk, sinal, qtd_baixas, valor_pago,\n"
            "  movimento_estornado_sk IS NOT NULL AS desfaz_pagamento\nFROM mv ORDER BY pendencia_id, data_registro_sk, tipo_movimento")


ESPERADO = [
    # pendencia, tipo, data_movimento, sinal, qtd, valor
    ("PDA", "PAGAMENTO", 20261215, 1, 1, 100.00),
    ("PDA", "ESTORNO", 20270105, -1, -1, -100.00),   # estorno de mês fechado: linha negativa em janeiro
    ("PDB", "PAGAMENTO", 20261210, 1, 1, 40.00),
    ("PDB", "PAGAMENTO", 20261220, 1, 1, 60.00),     # pagamento parcial: duas linhas
    ("PDC", "ESTORNO", 20261211, -1, 0, 0.00),       # estorno sem pagamento ativo: não move valor
    ("PDD", "PAGAMENTO", 20261201, 1, 1, 30.00),     # a cópia duplicada some
    ("PDD", "ESTORNO", 20261203, -1, -1, -30.00),
    ("PDD", "PAGAMENTO", 20261204, 1, 1, 31.00),
]


def _ensaio():
    """python3 carga_diaria/movimentos.py ensaio: roda o SQL sobre os eventos de ensaio no warehouse (só leitura)."""
    import pathlib
    import sys
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "governanca"))
    from sql_util import executar
    estado, erro, linhas = executar(ensaio_sql("pos_venda.gold", "pos_venda.regras"))
    if estado != "SUCCEEDED":
        sys.exit(f"ensaio: {estado} {erro[:400]}")
    obtido = [(r["pendencia_id"], r["tipo_movimento"], int(r["data_movimento_sk"]), int(r["sinal"]), int(r["qtd_baixas"]),
               float(r["valor_pago"])) for r in linhas]
    ok = obtido == ESPERADO
    for o, e in zip(obtido, ESPERADO):
        print(("ok  " if o == e else "ERRO"), o, "" if o == e else f"(esperado {e})")
    if len(obtido) != len(ESPERADO):
        print(f"ERRO: {len(obtido)} linhas, esperadas {len(ESPERADO)}")
    dez = sum(v for _, _, d, _, _, v in obtido if 20261201 <= d <= 20261231)
    jan = sum(v for _, _, d, _, _, v in obtido if 20270101 <= d <= 20270131)
    print(f"recuperado por mês do movimento: dez/2026 {dez:.2f} · jan/2027 {jan:.2f}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["ensaio"]:
        _ensaio()
    else:
        sys.exit("uso: python3 carga_diaria/movimentos.py ensaio")

"""Base bruta fictícia de carteira de crédito, para ensaiar o spec /aplicar-base-bruta numa base que não é o pos_venda.

Quatro tabelas de um "sistema de origem" de crédito, sem descrição, sem tag e sem chave declarada, como chegam de
verdade, com defeitos plantados de propósito. O gabarito (lista DEFEITOS) diz o que foi plantado e em que proporção;
`conferir` conta cada defeito nos dados, para comparar depois com o que o framework achou sozinho (C08).

Os dados são inventados (hash determinístico sobre `range()`); nenhum CPF, nome ou valor vem de pessoa real. O nome do
catálogo e do schema entra só em tempo de execução (`--destino`) e fica no mapa local `specs/.local/origens.yml`, fora
do Git (R10): nos documentos, as tabelas são origem_a a origem_d.

Uso:
  python3 specs/aplicar-base-bruta/base_ficticia.py gerar --destino <catalogo>.<schema>     # cria as 4 tabelas (cota)
  python3 specs/aplicar-base-bruta/base_ficticia.py conferir --destino <catalogo>.<schema>  # conta os defeitos (cota)
  python3 specs/aplicar-base-bruta/base_ficticia.py gabarito                                # o que foi plantado
  python3 specs/aplicar-base-bruta/base_ficticia.py testar                                  # sem rede
"""
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "governanca"))

N_CLIENTES, N_CONTRATOS, N_ATIVOS, DIAS_POSICAO, N_PAGAMENTOS = 30000, 50000, 20000, 30, 200000
DATA_FIM = "2026-11-30"                  # último dia da foto da posição

# apelido de cada tabela (o que vai para o Git) e o nome físico dela dentro do destino
TABELAS = {"origem_a": "cadastro_clientes", "origem_b": "contratos", "origem_c": "posicao_parcelas",
           "origem_d": "pagamentos"}

# gabarito: (código, tabela, o que foi plantado, proporção aproximada, SQL que conta nos dados)
DEFEITOS = [
    ("A1", "origem_a", "linha de cliente duplicada por inteiro", 0.003,
     "SELECT count(*) - count(DISTINCT cliente_id) FROM {a}"),
    ("A2", "origem_a", "CPF nulo", 0.002, "SELECT count_if(cpf IS NULL) FROM {a}"),
    ("A3", "origem_a", "data de nascimento no futuro", 0.0005, "SELECT count_if(data_nascimento > current_date()) FROM {a}"),
    ("B1", "origem_b", "contrato de cliente que não existe no cadastro (órfão)", 0.004,
     "SELECT count(*) FROM {b} c LEFT ANTI JOIN (SELECT DISTINCT cliente_id FROM {a}) k USING (cliente_id)"),
    ("B2", "origem_b", "valor contratado negativo", 0.001, "SELECT count_if(valor_contratado < 0) FROM {b}"),
    ("B3", "origem_b", "moeda diferente de BRL", 0.002, "SELECT count_if(moeda <> 'BRL') FROM {b}"),
    ("C1", "origem_c", "linha da posição duplicada (mesmo dia, contrato e parcela)", 0.002,
     "SELECT count(*) - count(DISTINCT data_base, contrato_id, numero_parcela) - count_if(contrato_id IS NULL) FROM {c}"),
    ("C2", "origem_c", "contrato nulo na posição", 0.001, "SELECT count_if(contrato_id IS NULL) FROM {c}"),
    ("C3", "origem_c", "contrato da posição que não existe (órfão)", 0.003,
     "SELECT count(*) FROM {c} p LEFT ANTI JOIN {b} k USING (contrato_id) WHERE p.contrato_id IS NOT NULL"),
    ("C4", "origem_c", "saldo devedor diferente de principal + juros + multa", 0.003,
     "SELECT count_if(valor_saldo_devedor <> valor_principal + valor_juros + valor_multa) FROM {c}"),
    ("C5", "origem_c", "dias de atraso negativos", 0.0005, "SELECT count_if(dias_atraso < 0) FROM {c}"),
    ("D1", "origem_d", "data do pagamento em texto, no formato dd/MM/yyyy (tipo errado)", 0.995,
     "SELECT count_if(data_pagamento RLIKE '^[0-9]{{2}}/[0-9]{{2}}/[0-9]{{4}}$') FROM {d}"),
    ("D2", "origem_d", "data do pagamento noutro formato (yyyy-MM-dd) no meio", 0.005,
     "SELECT count_if(data_pagamento RLIKE '^[0-9]{{4}}-[0-9]{{2}}-[0-9]{{2}}$') FROM {d}"),
    ("D3", "origem_d", "pagamento duplicado (mesmo pagamento_id)", 0.001,
     "SELECT count(*) - count(DISTINCT pagamento_id) FROM {d}"),
    ("D4", "origem_d", "estorno como valor negativo", 0.003, "SELECT count_if(valor_pago < 0) FROM {d}"),
    ("D5", "origem_d", "valor em DOUBLE (perde centavo)", 1.0,
     "SELECT count(*) FROM {d} WHERE typeof(valor_pago) = 'double'"),
    # D6 sempre foi plantado (sal 'futuro'), mas faltava no gabarito até 06/12: quem achou foi a regra candidata
    # pagamento_no_futuro, no G4 do piloto C08
    ("D6", "origem_d", "data do pagamento no futuro", 0.0005,
     "SELECT count_if(coalesce(try_to_date(data_pagamento, 'dd/MM/yyyy'), try_to_date(data_pagamento, 'yyyy-MM-dd')) "
     "> current_date()) FROM {d}"),
]


def u(expr, sal):
    """Número em [0, 1) determinístico a partir da expressão e de um sal."""
    return f"(pmod(xxhash64({expr}, '{sal}'), 1000000) / 1000000.0)"


def lista(valores):
    return "array(" + ", ".join(f"'{v}'" for v in valores) + ")"


def escolher(valores, expr, sal):
    return f"element_at({lista(valores)}, cast({u(expr, sal)} * {len(valores)} AS INT) + 1)"


NOMES = ["Ana", "Bruno", "Carla", "Diego", "Elisa", "Fabio", "Gabriela", "Heitor", "Isabela", "Joao", "Karina",
         "Lucas", "Mariana", "Nicolas", "Olivia", "Paulo", "Rafaela", "Samuel", "Tatiana", "Vitor"]
SOBRENOMES = ["Almeida", "Barbosa", "Cardoso", "Dias", "Esteves", "Ferraz", "Gomes", "Hora", "Ilha", "Jardim",
              "Lopes", "Moura", "Nogueira", "Prado", "Queiroz", "Rocha", "Siqueira", "Teles", "Vidal", "Xavier"]
UFS = ["SP", "RJ", "MG", "RS", "PR", "BA", "PE", "CE", "SC", "GO"]


def sql_clientes(d):
    return f"""CREATE OR REPLACE TABLE {d}.{TABELAS['origem_a']} AS
WITH base AS (
  SELECT concat('CL', lpad(cast(id AS STRING), 7, '0')) AS cliente_id,
         CASE WHEN {u('id', 'cpfnulo')} < 0.002 THEN NULL
              ELSE lpad(cast(pmod(xxhash64(id, 'cpf'), 99999999999) AS STRING), 11, '0') END AS cpf,
         concat({escolher(NOMES, 'id', 'nome')}, ' ', {escolher(SOBRENOMES, 'id', 'sobrenome')}) AS nome,
         CASE WHEN {u('id', 'nascfut')} < 0.0005 THEN date_add(current_date(), 400)
              ELSE date_sub(DATE'2006-01-01', cast({u('id', 'idade')} * 16000 AS INT)) END AS data_nascimento,
         {escolher(UFS, 'id', 'uf')} AS uf,
         cast(round(1500 + pow({u('id', 'renda')}, 2) * 25000, 2) AS DECIMAL(14,2)) AS renda_mensal,
         date_sub(DATE'{DATA_FIM}', cast({u('id', 'cadastro')} * 3000 AS INT)) AS data_cadastro,
         {escolher(['VAREJO', 'VAREJO', 'SERVIDOR', 'ALTA_RENDA'], 'id', 'segmento')} AS segmento,
         {u('id', 'dupcli')} < 0.003 AS _duplicar
  FROM range(1, {N_CLIENTES + 1})
)
SELECT * EXCEPT (_duplicar) FROM base
UNION ALL
SELECT * EXCEPT (_duplicar) FROM base WHERE _duplicar"""


def sql_contratos(d):
    prod = escolher(["CONSIGNADO", "CONSIGNADO", "PESSOAL", "VEICULO", "CARTAO"], "id", "produto")
    return f"""CREATE OR REPLACE TABLE {d}.{TABELAS['origem_b']} AS
WITH base AS (
  SELECT id,
         concat('CT', lpad(cast(id AS STRING), 8, '0')) AS contrato_id,
         CASE WHEN {u('id', 'orfao')} < 0.004 THEN concat('CL9', lpad(cast(id AS STRING), 6, '0'))
              ELSE concat('CL', lpad(cast(1 + pmod(xxhash64(id, 'cli'), {N_CLIENTES}) AS STRING), 7, '0')) END AS cliente_id,
         {prod} AS produto,
         date_sub(DATE'{DATA_FIM}', cast({u('id', 'contratacao')} * 900 AS INT) + 30) AS data_contratacao,
         round(1000 + pow({u('id', 'valor')}, 2) * 80000, 2) AS principal,
         {escolher(['AGENCIA', 'APP', 'CORRESPONDENTE', 'INTERNET'], 'id', 'canal')} AS canal,
         CASE WHEN {u('id', 'moeda')} < 0.002 THEN 'USD' ELSE 'BRL' END AS moeda,
         {u('id', 'negativo')} < 0.001 AS negativo
  FROM range(1, {N_CONTRATOS + 1})
), taxa AS (
  SELECT *, CASE produto WHEN 'CONSIGNADO' THEN 0.0179 WHEN 'PESSOAL' THEN 0.0459 WHEN 'VEICULO' THEN 0.0189
                         ELSE 0.0799 END AS taxa_mensal,
            CASE produto WHEN 'CONSIGNADO' THEN 84 WHEN 'PESSOAL' THEN 24 WHEN 'VEICULO' THEN 48 ELSE 12 END AS prazo_meses
  FROM base
)
SELECT contrato_id, cliente_id, produto, data_contratacao,
       cast(CASE WHEN negativo THEN -principal ELSE principal END AS DECIMAL(14,2)) AS valor_contratado,
       cast(taxa_mensal AS DECIMAL(6,4)) AS taxa_mensal, prazo_meses,
       cast(round(principal * taxa_mensal / (1 - pow(1 + taxa_mensal, -prazo_meses)), 2) AS DECIMAL(14,2)) AS valor_parcela,
       canal, moeda
FROM taxa"""


def sql_posicao(d):
    b = TABELAS["origem_b"]
    return f"""CREATE OR REPLACE TABLE {d}.{TABELAS['origem_c']} AS
WITH dias AS (SELECT date_sub(DATE'{DATA_FIM}', cast(id AS INT)) AS data_base, cast(id AS INT) AS k
              FROM range(0, {DIAS_POSICAO})),
ativos AS (SELECT * FROM {d}.{b} WHERE cast(substr(contrato_id, 3) AS INT) <= {N_ATIVOS}),
linha AS (
  SELECT dias.data_base, dias.k, a.contrato_id, a.data_contratacao, a.prazo_meses, a.valor_parcela, a.taxa_mensal,
         least(a.prazo_meses, cast(floor(datediff(dias.data_base, a.data_contratacao) / 30) AS INT) + 1) AS numero_parcela,
         CASE WHEN {u('a.contrato_id', 'inad')} < 0.25 THEN cast({u('a.contrato_id', 'atraso')} * 150 AS INT) + {DIAS_POSICAO} - dias.k
              ELSE 0 END AS atraso,
         {u('concat(a.contrato_id, cast(dias.data_base AS STRING))', 'r')} AS r
  FROM ativos a CROSS JOIN dias
  WHERE a.data_contratacao < dias.data_base
), valores AS (
  SELECT *, add_months(data_contratacao, numero_parcela) AS data_vencimento,
         round(valor_parcela * 0.78, 2) AS principal, round(valor_parcela * 0.22, 2) AS juros,
         CASE WHEN atraso > 0 THEN round(valor_parcela * (0.02 + 0.00033 * atraso), 2) ELSE 0 END AS multa
  FROM linha
), saida AS (
  SELECT data_base,
         CASE WHEN r < 0.001 THEN NULL
              WHEN r < 0.004 THEN concat('CT9', substr(contrato_id, 4)) ELSE contrato_id END AS contrato_id,
         numero_parcela, data_vencimento,
         cast(principal AS DECIMAL(14,2)) AS valor_principal, cast(juros AS DECIMAL(14,2)) AS valor_juros,
         cast(multa AS DECIMAL(14,2)) AS valor_multa,
         cast(principal + juros + multa + CASE WHEN r BETWEEN 0.5 AND 0.503 THEN 10 ELSE 0 END AS DECIMAL(14,2))
           AS valor_saldo_devedor,
         CASE WHEN r BETWEEN 0.7 AND 0.7005 THEN -3 ELSE atraso END AS dias_atraso,
         CASE WHEN atraso = 0 THEN 'EM_DIA' WHEN atraso > 120 THEN 'RENEGOCIADO' ELSE 'ATRASADO' END AS status,
         r BETWEEN 0.9 AND 0.902 AS _duplicar
  FROM valores
)
SELECT * EXCEPT (_duplicar) FROM saida
UNION ALL
SELECT * EXCEPT (_duplicar) FROM saida WHERE _duplicar"""


def sql_pagamentos(d):
    b = TABELAS["origem_b"]
    return f"""CREATE OR REPLACE TABLE {d}.{TABELAS['origem_d']} AS
WITH base AS (
  SELECT concat('PG', lpad(cast(id AS STRING), 9, '0')) AS pagamento_id,
         concat('CT', lpad(cast(1 + pmod(xxhash64(id, 'ct'), {N_CONTRATOS}) AS STRING), 8, '0')) AS contrato_id,
         cast(1 + pmod(xxhash64(id, 'parc'), 12) AS INT) AS numero_parcela,
         CASE WHEN {u('id', 'futuro')} < 0.0005 THEN date_add(current_date(), 20)
              ELSE date_sub(DATE'{DATA_FIM}', cast({u('id', 'dia')} * 180 AS INT)) END AS dia,
         {u('id', 'formato')} < 0.005 AS iso,
         {u('id', 'estorno')} < 0.003 AS estorno,
         {u('id', 'dup')} < 0.001 AS _duplicar,
         0.97 + {u('id', 'desc')} * 0.03 AS fator,
         {escolher(['BOLETO', 'PIX', 'DEBITO_AUTOMATICO', 'DESCONTO_FOLHA'], 'id', 'forma')} AS forma_pagamento
  FROM range(1, {N_PAGAMENTOS + 1})
), saida AS (
  SELECT p.pagamento_id, p.contrato_id, p.numero_parcela,
         CASE WHEN p.iso THEN date_format(p.dia, 'yyyy-MM-dd') ELSE date_format(p.dia, 'dd/MM/yyyy') END AS data_pagamento,
         cast(c.valor_parcela AS DOUBLE) * p.fator * CASE WHEN p.estorno THEN -1 ELSE 1 END AS valor_pago,
         CASE WHEN p.estorno THEN 'ESTORNO' ELSE p.forma_pagamento END AS forma_pagamento,
         p._duplicar
  FROM base p JOIN {d}.{b} c USING (contrato_id)
)
SELECT * EXCEPT (_duplicar) FROM saida
UNION ALL
SELECT * EXCEPT (_duplicar) FROM saida WHERE _duplicar"""


def destino_valido(destino):
    if not re.fullmatch(r"[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*", destino or ""):
        sys.exit("--destino deve ser <catalogo>.<schema>, em minúsculas")
    return destino


def nomes(d):
    return {k[-1]: f"{d}.{v}" for k, v in TABELAS.items()}


def cmd_gerar(d):
    from sql_util import executar
    cat, sch = d.split(".")
    for passo, sql in [("schema", f"CREATE SCHEMA IF NOT EXISTS {d}"),
                       ("origem_a", sql_clientes(d)), ("origem_b", sql_contratos(d)),
                       ("origem_c", sql_posicao(d)), ("origem_d", sql_pagamentos(d))]:
        estado, erro, _ = executar(sql)
        print(f"{passo}: {estado} {erro[:300]}")
        if estado != "SUCCEEDED":
            return 1
    return 0


def cmd_conferir(d):
    from sql_util import executar
    n = nomes(d)
    falhas = 0
    for cod, tab, texto, prop, sql in DEFEITOS:
        _, _, tot = executar(f"SELECT count(*) AS n FROM {n[tab[-1]]}")
        estado, erro, r = executar(sql.format(**n).replace("SELECT ", "SELECT (", 1).replace(" FROM", ") AS achados FROM", 1))
        if estado != "SUCCEEDED":
            print(f"{cod}  erro: {erro[:200]}")
            falhas += 1
            continue
        achados, total = int(r[0]["achados"]), int(tot[0]["n"])
        pct = 100 * achados / total if total else 0
        ok = achados > 0 and prop * 100 / 2 <= pct <= prop * 100 * 2      # amostra aleatória: dentro do dobro
        falhas += not ok
        print(f"{'ok  ' if ok else 'FORA'}  {cod} {tab}: {texto}: {achados} de {total} ({pct:.3f}%, plantado ~{prop * 100:g}%)")
    return 1 if falhas else 0


def cmd_gabarito():
    for cod, tab, texto, prop, _ in DEFEITOS:
        print(f"{cod}  {tab}  {texto}  (~{prop * 100:g}%)")
    print("\nsem descrição, sem tag e sem chave declarada em nenhuma das 4 tabelas (o framework deve apontar)")
    return 0


def cmd_testar():
    d = "cat.sch"
    sqls = [sql_clientes(d), sql_contratos(d), sql_posicao(d), sql_pagamentos(d)]
    casos = [
        ("cada tabela vira um CREATE OR REPLACE no destino", all(s.startswith(f"CREATE OR REPLACE TABLE {d}.") for s in sqls)),
        ("os 4 apelidos cobrem as 4 tabelas", sorted(TABELAS) == ["origem_a", "origem_b", "origem_c", "origem_d"]),
        ("todo defeito aponta para uma tabela conhecida", all(t in TABELAS for _, t, _, _, _ in DEFEITOS)),
        ("os códigos do gabarito são únicos", len({c for c, *_ in DEFEITOS}) == len(DEFEITOS)),
        ("o SQL de conferência se monta com os nomes", all("{" not in s.format(**nomes(d)).replace("{2}", "").replace("{4}", "")
                                                            for *_, s in DEFEITOS)),
        ("dinheiro em DECIMAL, menos o pagamento (defeito D5)", "DECIMAL(14,2)" in sqls[0] and "AS DOUBLE" in sqls[3]),
        ("duplicatas plantadas em 3 tabelas", sum("UNION ALL" in s for s in sqls) == 3),
        ("o destino só aceita catalogo.schema", re.fullmatch(r"[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*", "a_1.b") is not None
         and re.fullmatch(r"[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*", "a.b; DROP") is None),
        ("nenhum nome de catálogo fixo no código", "pos_venda" not in "".join(sqls)),
    ]
    falhas = 0
    for nome, ok in casos:
        print(f"{'ok' if ok else 'FALHOU':6} {nome}")
        falhas += not ok
    print("todos os testes passaram" if not falhas else f"{falhas} teste(s) falharam")
    return 1 if falhas else 0


if __name__ == "__main__":
    args = sys.argv[1:]
    cmd = args[0] if args else ""
    if cmd == "testar":
        sys.exit(cmd_testar())
    if cmd == "gabarito":
        sys.exit(cmd_gabarito())
    if cmd in ("gerar", "conferir") and "--destino" in args:
        d = destino_valido(args[args.index("--destino") + 1])
        sys.exit(cmd_gerar(d) if cmd == "gerar" else cmd_conferir(d))
    sys.exit(__doc__)

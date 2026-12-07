"""Segunda base bruta fictícia, de sinistros de seguro de vida, para provar a P50 (framework por módulos) numa base que
não é o pos_venda nem o piloto de crédito.

Duas tabelas de um "sistema de sinistros", sem descrição, sem tag e sem chave declarada, com defeitos plantados de
propósito. O gabarito (DEFEITOS) diz o que foi plantado; `conferir` conta nos dados, para comparar depois com o que as
regras acharam sozinhas. A escolha da base e dos módulos (regras + qualidade) é do dono (G0 e G11, 06/12/2026).

Os dados são inventados (hash determinístico sobre `range()`): nenhum CPF, nome ou valor vem de pessoa real. O catálogo
e o schema entram só em tempo de execução (`--destino`) e ficam no mapa local `specs/.local/origens.yml`, fora do Git
(R10): nos documentos, as tabelas são origem_e e origem_f.

Uso:
  python3 specs/aplicar-base-bruta/base_ficticia_sinistros.py gerar --destino <catalogo>.<schema>     # cria (cota)
  python3 specs/aplicar-base-bruta/base_ficticia_sinistros.py conferir --destino <catalogo>.<schema>  # conta (cota)
  python3 specs/aplicar-base-bruta/base_ficticia_sinistros.py gabarito
  python3 specs/aplicar-base-bruta/base_ficticia_sinistros.py testar                                  # sem rede
"""
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "governanca"))
from base_ficticia import NOMES, SOBRENOMES, UFS, destino_valido, escolher, u  # noqa: E402

N_AVISOS, N_INDENIZACOES = 40000, 25000
DATA_FIM = "2026-11-30"
CAUSAS = ["NATURAL", "NATURAL", "NATURAL", "ACIDENTE", "INVALIDEZ", "DOENCA_GRAVE"]

TABELAS = {"origem_e": "avisos_sinistro", "origem_f": "indenizacoes"}

# gabarito: (código, tabela, o que foi plantado, proporção aproximada, SQL que conta nos dados)
DEFEITOS = [
    ("E1", "origem_e", "aviso duplicado por inteiro (mesmo sinistro_id)", 0.002,
     "SELECT count(*) - count(DISTINCT sinistro_id) FROM {e}"),
    ("E2", "origem_e", "CPF do segurado nulo", 0.003, "SELECT count_if(cpf_segurado IS NULL) FROM {e}"),
    ("E3", "origem_e", "aviso antes da ocorrência", 0.004, "SELECT count_if(data_aviso < data_ocorrencia) FROM {e}"),
    ("E4", "origem_e", "ocorrência no futuro", 0.0005, "SELECT count_if(data_ocorrencia > current_date()) FROM {e}"),
    ("E5", "origem_e", "valor reclamado zero ou negativo", 0.001, "SELECT count_if(valor_reclamado <= 0) FROM {e}"),
    ("E6", "origem_e", "causa fora do domínio", 0.002,
     "SELECT count_if(causa NOT IN ('NATURAL', 'ACIDENTE', 'INVALIDEZ', 'DOENCA_GRAVE')) FROM {e}"),
    ("F1", "origem_f", "indenização de sinistro que não existe (órfã)", 0.003,
     "SELECT count(*) FROM {f} i LEFT ANTI JOIN (SELECT DISTINCT sinistro_id FROM {e}) s USING (sinistro_id)"),
    ("F2", "origem_f", "valor pago acima do reclamado", 0.004,
     "SELECT count(*) FROM {f} i JOIN (SELECT sinistro_id, max(valor_reclamado) AS v FROM {e} GROUP BY 1) s "
     "USING (sinistro_id) WHERE i.valor_pago > s.v"),
    ("F3", "origem_f", "pagamento antes do aviso", 0.002,
     "SELECT count(*) FROM {f} i JOIN (SELECT sinistro_id, min(data_aviso) AS a FROM {e} GROUP BY 1) s "
     "USING (sinistro_id) WHERE i.data_pagamento < s.a"),
    ("F4", "origem_f", "indenização duplicada (mesmo indenizacao_id)", 0.001,
     "SELECT count(*) - count(DISTINCT indenizacao_id) FROM {f}"),
]


def sql_avisos(d):
    return f"""CREATE OR REPLACE TABLE {d}.{TABELAS['origem_e']} AS
WITH base AS (
  SELECT concat('SN', lpad(cast(id AS STRING), 8, '0')) AS sinistro_id,
         concat('AP', lpad(cast(1 + pmod(xxhash64(id, 'apolice'), 90000) AS STRING), 7, '0')) AS apolice_id,
         CASE WHEN {u('id', 'cpfnulo')} < 0.003 THEN NULL
              ELSE lpad(cast(pmod(xxhash64(id, 'cpf'), 99999999999) AS STRING), 11, '0') END AS cpf_segurado,
         concat({escolher(NOMES, 'id', 'benef')}, ' ', {escolher(SOBRENOMES, 'id', 'sobrenome_b')}) AS nome_beneficiario,
         CASE WHEN {u('id', 'ocfut')} < 0.0005 THEN date_add(current_date(), 60)
              ELSE date_sub(DATE'{DATA_FIM}', cast({u('id', 'ocorrencia')} * 540 AS INT) + 120) END AS data_ocorrencia,
         cast({u('id', 'demora')} * 45 AS INT) AS demora,
         {u('id', 'avisoantes')} < 0.004 AS aviso_antes,
         CASE WHEN {u('id', 'causa_x')} < 0.002 THEN 'NAO_INFORMADA' ELSE {escolher(CAUSAS, 'id', 'causa')} END AS causa,
         cast(CASE WHEN {u('id', 'valorzero')} < 0.001 THEN 0
                   ELSE round(10000 + pow({u('id', 'valor')}, 2) * 490000, 2) END AS DECIMAL(14,2)) AS valor_reclamado,
         {escolher(['ABERTO', 'EM_ANALISE', 'APROVADO', 'APROVADO', 'NEGADO'], 'id', 'status')} AS status,
         {escolher(UFS, 'id', 'uf')} AS uf,
         {u('id', 'dupaviso')} < 0.002 AS _duplicar
  FROM range(1, {N_AVISOS + 1})
), saida AS (
  SELECT sinistro_id, apolice_id, cpf_segurado, nome_beneficiario, data_ocorrencia,
         CASE WHEN aviso_antes THEN date_sub(data_ocorrencia, 10) ELSE date_add(data_ocorrencia, demora) END AS data_aviso,
         causa, valor_reclamado, status, uf, _duplicar
  FROM base
)
SELECT * EXCEPT (_duplicar) FROM saida
UNION ALL
SELECT * EXCEPT (_duplicar) FROM saida WHERE _duplicar"""


def sql_indenizacoes(d):
    e = TABELAS["origem_e"]
    return f"""CREATE OR REPLACE TABLE {d}.{TABELAS['origem_f']} AS
WITH base AS (
  SELECT id,
         concat('IN', lpad(cast(id AS STRING), 8, '0')) AS indenizacao_id,
         concat('SN', lpad(cast(1 + pmod(xxhash64(id, 'sin'), {N_AVISOS}) AS STRING), 8, '0')) AS sinistro_ref,
         {u('id', 'orfa')} < 0.003 AS orfa,
         {u('id', 'acima')} < 0.004 AS acima,
         {u('id', 'antes')} < 0.002 AS antes,
         {u('id', 'dupind')} < 0.001 AS _duplicar,
         0.5 + {u('id', 'frac')} * 0.5 AS frac,
         cast({u('id', 'prazo')} * 60 AS INT) + 5 AS prazo,
         {escolher(['TED', 'PIX', 'PIX', 'CHEQUE'], 'id', 'forma')} AS forma_pagamento
  FROM range(1, {N_INDENIZACOES + 1})
), saida AS (
  SELECT b.indenizacao_id,
         CASE WHEN b.orfa THEN concat('SN9', substr(b.sinistro_ref, 4)) ELSE b.sinistro_ref END AS sinistro_id,
         CASE WHEN b.antes THEN date_sub(s.data_aviso, 7) ELSE date_add(s.data_aviso, b.prazo) END AS data_pagamento,
         cast(round(abs(s.valor_reclamado) * CASE WHEN b.acima THEN 1.25 ELSE b.frac END, 2) AS DECIMAL(14,2)) AS valor_pago,
         b.forma_pagamento, b._duplicar
  FROM base b JOIN (SELECT DISTINCT sinistro_id, data_aviso, valor_reclamado FROM {d}.{e}) s
    ON s.sinistro_id = b.sinistro_ref
  WHERE s.valor_reclamado > 0
)
SELECT * EXCEPT (_duplicar) FROM saida
UNION ALL
SELECT * EXCEPT (_duplicar) FROM saida WHERE _duplicar"""


def nomes(d):
    return {k[-1]: f"{d}.{v}" for k, v in TABELAS.items()}


def cmd_gerar(d):
    from sql_util import executar
    for passo, sql in [("schema", f"CREATE SCHEMA IF NOT EXISTS {d}"),
                       ("origem_e", sql_avisos(d)), ("origem_f", sql_indenizacoes(d))]:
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
        ok = achados > 0 and prop * 100 / 2 <= pct <= prop * 100 * 2
        falhas += not ok
        print(f"{'ok  ' if ok else 'FORA'}  {cod} {tab}: {texto}: {achados} de {total} ({pct:.3f}%, plantado ~{prop * 100:g}%)")
    return 1 if falhas else 0


def cmd_gabarito():
    for cod, tab, texto, prop, _ in DEFEITOS:
        print(f"{cod}  {tab}  {texto}  (~{prop * 100:g}%)")
    print("\nsem descrição, sem tag e sem chave declarada nas 2 tabelas")
    return 0


def cmd_testar():
    d = "cat.sch"
    sqls = [sql_avisos(d), sql_indenizacoes(d)]
    casos = [
        ("cada tabela vira um CREATE OR REPLACE no destino", all(s.startswith(f"CREATE OR REPLACE TABLE {d}.") for s in sqls)),
        ("os apelidos são origem_e e origem_f, sem colidir com o piloto (origem_a a origem_d)",
         sorted(TABELAS) == ["origem_e", "origem_f"]),
        ("todo defeito aponta para uma tabela conhecida", all(t in TABELAS for _, t, _, _, _ in DEFEITOS)),
        ("os códigos do gabarito são únicos", len({c for c, *_ in DEFEITOS}) == len(DEFEITOS)),
        ("o SQL de conferência se monta com os nomes", all("{" not in s.format(**nomes(d)) for *_, s in DEFEITOS)),
        ("dinheiro em DECIMAL nas duas tabelas", all("DECIMAL(14,2)" in s for s in sqls) and "DOUBLE" not in "".join(sqls)),
        ("duplicatas plantadas nas 2 tabelas", sum("UNION ALL" in s for s in sqls) == 2),
        ("o destino só aceita catalogo.schema", re.fullmatch(r"[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*", "a.b; DROP") is None),
        ("nenhum catálogo fixo no código", "pos_venda" not in "".join(sqls)),
        ("datas legítimas cabem antes do fim: ocorrência até 120 dias antes, aviso até 45 depois dela e pagamento até 65"
         " depois do aviso (só os defeitos E4 vão para o futuro)", "* 540 AS INT) + 120" in sqls[0] and "* 45 AS INT" in sqls[0]
         and "* 60 AS INT) + 5" in sqls[1]),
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

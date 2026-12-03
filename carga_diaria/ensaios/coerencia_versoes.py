"""Ensaio da coerência das versões na fato histórica (C19, L120; achado 1 da reavaliação de 02/12).

O caso da reavaliação: o cliente C1 tem o perfil A no dia 1 e o B no dia 3. A foto do dia 3 grava a versão de B que começa
no dia 3. Chega atrasado um evento do dia 2 já com B: a dimensão move o início de B para o dia 2 e a chave muda. Reprocessar
só o dia 2 deixa as fotos dos dias 3 e 4 apontando para uma chave que saiu da dimensão.

Dois modos, com o mesmo SQL de carga_diaria/coerencia_versoes.py (o que o notebook 30 recebe):
  testar  sem rede, em SQLite: o caso acima, versão nula onde já havia versão, versão de outro dono, versão que não cobre o
          dia, nula legítima, só a apólice, e o portão reprovando (dimensão com buraco, versão duplicada);
  rodar   no workspace (gasta cota): o caso acima numa cópia pequena, com o MERGE do Delta, num schema temporário
          (pos_venda.zz_ensaio_c19_<sufixo>) apagado no fim, mesmo se o ensaio falhar;
  medir   no workspace, só leitura: a conferência na fato real (quantas linhas incoerentes há hoje e quanto tempo leva).
Uso: python3 carga_diaria/ensaios/coerencia_versoes.py testar|rodar|medir
"""
import sqlite3
import sys
import time
import uuid
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "carga_diaria"))
sys.path.insert(0, str(RAIZ / "governanca"))
import coerencia_versoes as cv  # noqa: E402

DIAS = [20261201, 20261202, 20261203, 20261204]


def iso(sk):
    s = str(int(sk))
    return f"{s[:4]}-{s[4:6]}-{s[6:]}"


def versoes(eventos):
    """Como a dimensão (ilhas de perfis iguais): eventos = [(dono, dia_sk, perfil)] -> [(chave, dono, de, ate)]."""
    por_dono = {}
    for dono, dia, perfil in sorted(set(eventos)):
        por_dono.setdefault(dono, {})[dia] = perfil
    linhas = []
    for dono, dias in por_dono.items():
        inicios, anterior = [], object()
        for dia in sorted(dias):
            if dias[dia] != anterior:
                inicios.append(dia)
            anterior = dias[dia]
        for i, ini in enumerate(inicios):
            ate = iso(inicios[i + 1]) if i + 1 < len(inicios) else None
            linhas.append((f"{dono}@{ini}", dono, iso(ini), ate))
    return linhas


def vigente(dims, dono, dia):
    """A junção por intervalo do notebook 30, em Python."""
    for chave, d, de, ate in dims:
        if d == dono and de <= iso(dia) and (ate is None or iso(dia) < ate):
            return chave
    return None


class Modelo:
    """Fato e dimensões de versão em SQLite, com a carga de um intervalo como no notebook 30 (troca só o intervalo)."""

    def __init__(self):
        self.db = sqlite3.connect(":memory:")
        self.db.row_factory = sqlite3.Row
        self.db.create_function("to_date", 2, lambda x, _fmt: iso(x))
        self.db.executescript("""
            CREATE TABLE fato (data_referencia_sk INT, pendencia_id TEXT, cliente_sk TEXT, numero_apolice TEXT,
                               cliente_versao_sk TEXT, apolice_versao_sk TEXT);
            CREATE TABLE dim_cliente_versao (cliente_versao_sk TEXT, cliente_sk TEXT, vigente_de TEXT, vigente_ate TEXT);
            CREATE TABLE dim_apolice_versao (apolice_versao_sk TEXT, numero_apolice TEXT, vigente_de TEXT, vigente_ate TEXT);""")
        self.ev_cli, self.ev_apo, self.pend = [], [], []

    def dims(self):
        self.dc, self.da = versoes(self.ev_cli), versoes(self.ev_apo)
        self.db.execute("DELETE FROM dim_cliente_versao")
        self.db.execute("DELETE FROM dim_apolice_versao")
        self.db.executemany("INSERT INTO dim_cliente_versao VALUES (?,?,?,?)", self.dc)
        self.db.executemany("INSERT INTO dim_apolice_versao VALUES (?,?,?,?)", self.da)

    def carregar(self, dias):
        self.dims()
        ph = ",".join("?" * len(dias))
        self.db.execute(f"DELETE FROM fato WHERE data_referencia_sk IN ({ph})", dias)
        for pid, cli, apo in self.pend:
            for d in dias:
                self.db.execute("INSERT INTO fato VALUES (?,?,?,?,?,?)",
                                (d, pid, cli, apo, vigente(self.dc, cli, d), vigente(self.da, apo, d)))

    def consultar(self, sql):
        return dict(self.db.execute(sql).fetchone())

    def reconciliar(self, sql):
        return self.db.execute(sql).rowcount

    def garantir(self):
        return cv.garantir_coerencia("fato", "main", self.consultar, self.reconciliar, cv.sql_reconciliar_sqlite)

    def versao(self, pid, dia, col="cliente_versao_sk"):
        return self.db.execute(f"SELECT {col} FROM fato WHERE pendencia_id = ? AND data_referencia_sk = ?", (pid, dia)).fetchone()[0]

    def gravar(self, pid, dia, col, valor):
        self.db.execute(f"UPDATE fato SET {col} = ? WHERE pendencia_id = ? AND data_referencia_sk = ?", (valor, pid, dia))


def base():
    m = Modelo()
    m.ev_cli = [("C1", 20261201, "A"), ("C1", 20261203, "B"), ("C3", 20261203, "Z")]
    m.ev_apo = [("AP1", 20261201, "X"), ("AP3", 20261201, "Y")]
    m.pend = [("p1", "C1", "AP1"), ("p3", "C3", "AP3")]
    m.carregar(DIAS)
    return m


def testar():
    falhas = []

    def caso(nome, cond, detalhe=""):
        print(("ok    " if cond else "FALHA ") + nome + (f" ({detalhe})" if detalhe and not cond else ""))
        if not cond:
            falhas.append(nome)

    # 1. carga em ordem: nada incoerente, nada trocado; a nula de C3 nos dias 1 e 2 é legítima (sem versão ainda)
    m = base()
    r = m.garantir()
    caso("carga em ordem não acusa nada (inclusive a nula legítima)", r["linhas_incoerentes_antes"] == 0 and r["corrigidas"] == 0, r)
    caso("nula legítima continua nula", m.versao("p3", 20261202) is None)

    # 2. o caso da reavaliação: evento atrasado do dia 2 com B, e só o dia 2 reprocessado
    m = base()
    m.ev_cli.append(("C1", 20261202, "B"))
    m.carregar([20261202])
    antes = m.consultar(cv.sql_conferencia("fato", "main"))
    caso("sem reconciliação, as fotos dos dias 3 e 4 ficam apontando para a chave que saiu",
         antes["cliente_versao_sk"] == 2 and m.versao("p1", 20261203) == "C1@20261203", dict(antes))
    r = m.garantir()
    caso("a reconciliação troca exatamente as 2 linhas", r["corrigidas"] == 2 and r["linhas_incoerentes_depois"] == 0, r)
    caso("dias 3 e 4 passam para a versão B que começa no dia 2",
         m.versao("p1", 20261203) == m.versao("p1", 20261204) == "C1@20261202")
    caso("dia 1 continua na versão A", m.versao("p1", 20261201) == "C1@20261201")
    caso("rodar de novo não troca nada (idempotente)", m.garantir()["corrigidas"] == 0)

    # 3. versão nula onde o dono já tinha versão; 4. versão de outro dono; 5. versão do mesmo dono que não cobre o dia
    for nome, valor, esperado in [("nula onde já havia versão", None, "C1@20261203"),
                                  ("versão de outro dono", "C3@20261203", "C1@20261203"),
                                  ("versão do mesmo dono que não cobre o dia", "C1@20261201", "C1@20261203"),
                                  ("chave que não existe na dimensão", "C1@20261130", "C1@20261203")]:
        m = base()
        m.gravar("p1", 20261204, "cliente_versao_sk", valor)
        r = m.garantir()
        caso(nome, r["incoerentes_antes"]["cliente_versao_sk"] == 1 and r["corrigidas"] == 1
             and m.versao("p1", 20261204) == esperado, r)

    # 6. só a apólice: a coluna do cliente não muda
    m = base()
    m.ev_apo = [("AP1", 20261201, "X"), ("AP1", 20261203, "W"), ("AP3", 20261201, "Y")]
    m.carregar(DIAS)                       # dias 3 e 4 gravados com AP1@20261203
    m.ev_apo.append(("AP1", 20261202, "W"))
    m.carregar([20261202])                 # evento atrasado do dia 2: a versão W passa a começar no dia 2; só o dia 2 regravado
    cli_antes = [m.versao("p1", d) for d in DIAS]
    r = m.garantir()
    caso("só a apólice incoerente: 2 linhas trocadas, cliente intacto",
         r["incoerentes_antes"] == {"cliente_versao_sk": 0, "apolice_versao_sk": 2} and r["corrigidas"] == 2
         and [m.versao("p1", d) for d in DIAS] == cli_antes
         and m.versao("p1", 20261204, "apolice_versao_sk") == "AP1@20261202", r)

    # 7. portão: dimensão com buraco (versão do meio apagada) deixa linha sem versão possível; a tarefa tem de falhar
    m = base()
    m.ev_cli += [("C1", 20261202, "M")]
    m.carregar(DIAS)                       # versões A [1,2), M [2,3), B [3,)
    m.db.execute("DELETE FROM dim_cliente_versao WHERE cliente_versao_sk = 'C1@20261202'")
    try:
        m.garantir()
        caso("portão reprova quando a reconciliação não resolve (buraco na dimensão)", False)
    except cv.VersoesIncoerentes as e:
        caso("portão reprova quando a reconciliação não resolve (buraco na dimensão)", "depois da reconciliação" in str(e)
             or "MERGE trocou" in str(e), str(e)[:120])

    # 8. versão duplicada na dimensão: a conferência veria linhas a mais; não pode aprovar
    m = base()
    m.db.execute("INSERT INTO dim_cliente_versao SELECT * FROM dim_cliente_versao WHERE cliente_versao_sk = 'C1@20261201'")
    try:
        m.garantir()
        caso("versão duplicada na dimensão reprova (conferência não viu a fato exata)", False)
    except cv.VersoesIncoerentes as e:
        caso("versão duplicada na dimensão reprova (conferência não viu a fato exata)", "conferência viu" in str(e), str(e)[:120])

    print(f"\n{'reprovado' if falhas else 'aprovado'}: {len(falhas)} falha(s)")
    return 1 if falhas else 0


# ------------------------------------------------------------------------------------------- workspace
def _sql(s):
    from sql_util import executar
    estado, erro, linhas = executar(s)
    if estado != "SUCCEEDED":
        raise RuntimeError(f"{estado}: {erro[:300]}\n{s[:200]}")
    return linhas


def rodar():
    """O caso da reavaliação numa cópia pequena, com o MERGE do Delta e o to_date do Spark."""
    sch = f"pos_venda.zz_ensaio_c19_{uuid.uuid4().hex[:8]}"
    m = base()                               # o mesmo cenário do teste local, gerado em Python
    m.ev_cli.append(("C1", 20261202, "B"))
    dims_depois = versoes(m.ev_cli), versoes(m.ev_apo)
    fato_antes = [dict(r) for r in m.db.execute("SELECT * FROM fato ORDER BY 1, 2")]

    def valores(linhas, cols, datas=()):
        def v(c, x):
            if x is None:
                return "NULL"
            return f"DATE'{x}'" if c in datas else (str(x) if isinstance(x, int) else f"'{x}'")
        return ", ".join("(" + ", ".join(v(c, r[c]) for c in cols) + ")" for r in linhas)

    falhas = []
    _sql(f"CREATE SCHEMA {sch} COMMENT 'ensaio C19, apagado no fim'")
    try:
        cf = ["data_referencia_sk", "pendencia_id", "cliente_sk", "numero_apolice", "cliente_versao_sk", "apolice_versao_sk"]
        _sql(f"CREATE TABLE {sch}.fato AS SELECT CAST(data_referencia_sk AS INT) AS data_referencia_sk, pendencia_id, cliente_sk, "
             f"numero_apolice, cliente_versao_sk, apolice_versao_sk FROM VALUES {valores(fato_antes, cf)} AS t({', '.join(cf)})")
        for nome, chave, dono, linhas in [("dim_cliente_versao", "cliente_versao_sk", "cliente_sk", dims_depois[0]),
                                          ("dim_apolice_versao", "apolice_versao_sk", "numero_apolice", dims_depois[1])]:
            cols = [chave, dono, "vigente_de", "vigente_ate"]
            rows = [dict(zip(cols, r)) for r in linhas]
            _sql(f"CREATE TABLE {sch}.{nome} AS SELECT * FROM VALUES {valores(rows, cols, ('vigente_de', 'vigente_ate'))} "
                 f"AS t({', '.join(cols)})")
        # o dia 2 reprocessado com a dimensão nova (como o REPLACE WHERE do notebook 30)
        _sql(f"UPDATE {sch}.fato SET cliente_versao_sk = 'C1@20261202' WHERE pendencia_id = 'p1' AND data_referencia_sk = 20261202")
        t0 = time.time()
        r = cv.garantir_coerencia(f"{sch}.fato", sch, lambda s: _sql(s)[0],
                                  lambda s: int(_sql(s)[0]["num_updated_rows"]))
        print(f"relatório: {r} ({time.time() - t0:.1f}s)")
        if not (r["incoerentes_antes"]["cliente_versao_sk"] == 2 and r["corrigidas"] == 2 and r["linhas_incoerentes_depois"] == 0):
            falhas.append("reconciliação no Delta")
        got = {x["data_referencia_sk"]: x["cliente_versao_sk"] for x in
               _sql(f"SELECT data_referencia_sk, cliente_versao_sk FROM {sch}.fato WHERE pendencia_id = 'p1' ORDER BY 1")}
        print(f"versões de p1 por dia: {got}")
        if got != {"20261201": "C1@20261201", "20261202": "C1@20261202", "20261203": "C1@20261202", "20261204": "C1@20261202"}:
            falhas.append("versões finais")
        r2 = cv.garantir_coerencia(f"{sch}.fato", sch, lambda s: _sql(s)[0], lambda s: int(_sql(s)[0]["num_updated_rows"]))
        if r2["corrigidas"] != 0:
            falhas.append("idempotência")
        # portão no Delta: buraco na dimensão
        _sql(f"DELETE FROM {sch}.dim_cliente_versao WHERE cliente_versao_sk = 'C1@20261202'")
        try:
            cv.garantir_coerencia(f"{sch}.fato", sch, lambda s: _sql(s)[0], lambda s: int(_sql(s)[0]["num_updated_rows"]))
            falhas.append("portão no Delta")
        except cv.VersoesIncoerentes as e:
            print(f"portão reprovou, como esperado: {str(e)[:160]}")
    finally:
        _sql(f"DROP SCHEMA IF EXISTS {sch} CASCADE")
        print(f"schema {sch} apagado")
    print(f"\n{'reprovado' if falhas else 'aprovado'}: {falhas or 'sem falhas'}")
    return 1 if falhas else 0


def medir():
    """Só leitura: a conferência na fato real."""
    t0 = time.time()
    r = _sql(cv.sql_conferencia("pos_venda.gold.fact_pagamento_pendente_snapshot", "pos_venda.gold"))[0]
    print(f"conferência da fato real: {r} ({time.time() - t0:.1f}s)")
    return 0


if __name__ == "__main__":
    modo = sys.argv[1] if len(sys.argv) > 1 else "testar"
    sys.exit({"testar": testar, "rodar": rodar, "medir": medir}[modo]())

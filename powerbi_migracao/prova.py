"""Prova da tradução sem Databricks: dados fictícios do modelo Power BI do projeto, o SQL traduzido rodando no DuckDB e as
51 medidas recalculadas à parte, em Python, linha a linha. Se as duas contas diferem, a tradução está errada."""
from __future__ import annotations

import calendar
import datetime as dt
import pathlib
import random
import re

import dax as X
import leitor as L

RAIZ = pathlib.Path(__file__).resolve().parents[1]
PBIP = RAIZ / "paineis_financeiros" / "powerbi" / "projeto"
D = dt.date


def para_duckdb(sql: str) -> str:
    """Databricks SQL → DuckDB, só para a prova."""
    sql = re.sub(r"`([^`]*)`", r'"\1"', sql)
    sql = re.sub(r"(?i)\bdatediff\(", "dias_entre(", sql)
    sql = re.sub(r"\bdate_format\((.*?), '([dMy/. -]+)'\)", lambda m: f"strftime({m[1]}, '" + m[2].replace("dd", "%d").replace("MM", "%m").replace("yyyy", "%Y").replace("yy", "%y") + "')", sql)
    return re.sub(r"\b(dayofweek|weekday|format_number)\(", r"spark_\1(", sql)


MACROS = """
CREATE MACRO add_months(d, n) AS CAST(CAST(d AS DATE) + to_months(CAST(n AS INTEGER)) AS DATE);
CREATE MACRO dias_entre(a, b) AS date_diff('day', CAST(b AS DATE), CAST(a AS DATE));
CREATE MACRO spark_dayofweek(d) AS dayofweek(d) + 1;
CREATE MACRO spark_weekday(d) AS isodow(d) - 1;
CREATE MACRO spark_format_number(x, n) AS format('{:,.' || CAST(n AS VARCHAR) || 'f}', CAST(x AS DOUBLE));
"""


def conexao(tabelas: dict[str, tuple[list[tuple[str, str]], list[tuple]]]):
    """Banco em memória com as tabelas {catalogo.schema.tabela: ([(coluna, tipo)], linhas)}."""
    import duckdb
    con = duckdb.connect()
    con.execute(MACROS)
    for nome, (cols, linhas) in tabelas.items():
        p = nome.split(".")
        if len(p) == 3:
            con.execute(f"ATTACH IF NOT EXISTS ':memory:' AS {p[0]}")
        if len(p) > 1:
            con.execute(f"CREATE SCHEMA IF NOT EXISTS {'.'.join(p[:-1])}")
        con.execute(f"CREATE TABLE {nome} ({', '.join(f'{chr(34)}{c}{chr(34)} {t}' for c, t in cols)})")
        if linhas:
            con.executemany(f"INSERT INTO {nome} VALUES ({', '.join('?' * len(cols))})", linhas)
    return con


def rodar(con, sql: str):
    r = con.execute(para_duckdb(sql))
    return [c[0] for c in r.description], r.fetchall()


def dados_ficticios(seed=7):
    """Carteira pequena, com buracos de propósito: dia sem foto, forma sem cadastro, mês incompleto e produto sem baixa."""
    rnd = random.Random(seed)
    prods, canais, formas = ["Vida Um", "Vida Dois", "Vida Três"], ["Banco", "Corretor"], ["Boleto", "Pix", "NAO_CADASTRADA"]
    ini, fim = D(2025, 11, 1), D(2026, 3, 18)
    dias = [ini + dt.timedelta(i) for i in range((fim - ini).days + 14)]
    cal = [(d, d.replace(day=1), d.year, d.month) for d in dias]
    cart, rec, saf, qua = [], [], [], []
    for d in dias:
        if d > fim:
            continue
        for p in prods:
            for c in canais:
                for f in formas:
                    if rnd.random() < .35 and d.day not in (1, 18) and d.month != 1:
                        continue
                    if not (d == D(2026, 1, 1) or (p == "Vida Três" and c == "Banco")):
                        s = round(rnd.uniform(100, 900), 2)
                        cart.append((d, p, c, f, rnd.choice(["1 a 30", "Acima de 60"]), "Ativa", "Banco", s, rnd.randint(1, 9), round(s * .9, 2), round(s * .1, 2), round(s * rnd.random(), 2), round(s * .2, 2)))
                    if p != "Vida Três" and rnd.random() < .5:
                        v = round(rnd.uniform(50, 400), 2)
                        rec.append((d, p, c, f, "1 a 30", v, rnd.randint(1, 5), round(v * .05, 2)))
        n = rnd.randint(50, 90)
        qua.append((d, n, n - 5, 5, 2, 3, 1, 0, rnd.randint(0, 2)))
    for m in sorted({d.replace(day=1) for d in dias if d <= fim}):
        for p in prods:
            for c in canais:
                for f in formas:
                    n = rnd.randint(5, 20)
                    saf.append((m, p, c, f, n, rnd.randint(0, n), n * 100.5, n * 40.25))
    n2, i8 = "DECIMAL(18,2)", "BIGINT"
    b = "pos_venda.bi."
    return {
        b + "calendario": ([("data", "DATE"), ("mes", "DATE"), ("ano", "INT"), ("mes_do_ano", "INT")], cal),
        b + "produto": ([("produto", "VARCHAR"), ("categoria_produto", "VARCHAR")], [(p, "A" if i < 2 else "B") for i, p in enumerate(prods)]),
        b + "canal_venda": ([("canal_venda", "VARCHAR")], [(c,) for c in canais]),
        b + "forma_pagamento": ([("forma_pagamento", "VARCHAR"), ("grupo_forma_pagamento", "VARCHAR")], [("Boleto", "Papel"), ("Pix", "Digital")]),
        b + "carteira_diaria": ([("data_referencia", "DATE"), ("produto", "VARCHAR"), ("canal_venda", "VARCHAR"), ("forma_pagamento", "VARCHAR"), ("faixa_atraso", "VARCHAR"), ("status_cobranca", "VARCHAR"),
                                 ("grupo_motivo", "VARCHAR"), ("saldo_em_aberto", n2), ("pendencias_em_aberto", i8), ("valor_parcelas_em_aberto", n2), ("multa_juros_em_aberto", n2),
                                 ("saldo_acima_60_dias", n2), ("saldo_cobranca_externa", n2)], cart),
        b + "recuperacao_diaria": ([("data_baixa", "DATE"), ("produto", "VARCHAR"), ("canal_venda", "VARCHAR"), ("forma_pagamento", "VARCHAR"), ("faixa_atraso_na_baixa", "VARCHAR"),
                                    ("valor_recuperado", n2), ("pendencias_pagas", i8), ("multa_juros_recebidos", n2)], rec),
        b + "safras": ([("safra_entrada", "DATE"), ("produto", "VARCHAR"), ("canal_venda", "VARCHAR"), ("forma_pagamento", "VARCHAR"), ("pendencias_entraram", i8), ("pendencias_pagas", i8),
                        ("valor_parcelas_entraram", n2), ("valor_recuperado", n2)], saf),
        b + "qualidade_diaria": ([("dia", "DATE"), ("eventos_recebidos", i8), ("eventos_aptos", i8), ("eventos_barrados", i8), ("eventos_duplicados", i8), ("email_ausente", i8), ("cpf_invalido", i8),
                                  ("cep_malformado", i8), ("forma_pagamento_nao_cadastrada", i8)], qua),
    }


# ---------- a conta à parte, sem SQL ----------

def eom(d, n=0):
    m = d.year * 12 + d.month - 1 + n
    a, b = divmod(m, 12)
    return D(a, b + 1, calendar.monthrange(a, b + 1)[1])


def _menos(a, b):
    return None if a is None and b is None else (a or 0) - (b or 0)


def _div(a, b):
    return None if a is None or not b else a / b


def _br(x, casas):                                         # a máscara "0.0%" não tem separador de milhar
    return f"{x:.{casas}f}".replace(".", ",")


class Conta:
    """As medidas escritas à mão em Python, com o contexto como conjuntos: datas do calendário, produto, canal e forma."""

    def __init__(self, dados):
        self.t = {k.split(".")[-1]: [dict(zip([c for c, _ in cols], ls)) for ls in linhas] for k, (cols, linhas) in dados.items()}
        self.cal = [r["data"] for r in self.t["calendario"]]
        self.formas = {r["forma_pagamento"] for r in self.t["forma_pagamento"]}
        self.ult = max(r["data_baixa"] for r in self.t["recuperacao_diaria"])

    def soma(self, tab, col, c, datas=None):
        cd = {"carteira_diaria": "data_referencia", "recuperacao_diaria": "data_baixa", "qualidade_diaria": "dia"}.get(tab)
        vs = []
        for r in self.t[tab]:
            if cd and datas is not None and r[cd] not in datas:
                continue
            if tab != "qualidade_diaria":
                if c.get("produto") and r["produto"] != c["produto"] or c.get("canal_venda") and r["canal_venda"] != c["canal_venda"]:
                    continue
                if "forma" in c and (r["forma_pagamento"] if r["forma_pagamento"] in self.formas else None) != c["forma"]:
                    continue
            vs.append(float(r[col]))
        return sum(vs) if vs else None

    def tudo(self, c):
        """c: {datas: conjunto ou None, produto, canal_venda, forma}"""
        dts = c.get("datas")
        cart = [r["data_referencia"] for r in self.t["carteira_diaria"] if dts is None or r["data_referencia"] in dts]
        d = max(cart) if cart else None
        s = lambda col, dia: None if d is None else self.soma("carteira_diaria", col, c, {dia})      # noqa: E731
        o = {"Data da foto": d}
        col = {"Saldo em aberto": "saldo_em_aberto", "Pendências em aberto": "pendencias_em_aberto", "Valor das parcelas em aberto": "valor_parcelas_em_aberto", "Multa e juros em aberto": "multa_juros_em_aberto",
               "Saldo acima de 60 dias": "saldo_acima_60_dias", "Saldo em cobrança externa": "saldo_cobranca_externa"}
        for n, k in col.items():
            o[n] = s(k, d)
        a30 = d and d - dt.timedelta(30)
        for n, k in {"Saldo 30 dias antes": "saldo_em_aberto", "Pendências 30 dias antes": "pendencias_em_aberto", "Multa e juros 30 dias antes": "multa_juros_em_aberto", "Saldo acima de 60 dias 30 dias antes": "saldo_acima_60_dias"}.items():
            o[n] = s(k, a30)
        o["% do saldo acima de 60 dias"] = _div(o["Saldo acima de 60 dias"], o["Saldo em aberto"])
        o["Ticket médio da pendência"] = _div(o["Saldo em aberto"], o["Pendências em aberto"])
        o["% acima de 60 dias 30 dias antes"] = _div(o["Saldo acima de 60 dias 30 dias antes"], o["Saldo 30 dias antes"])
        o["Ticket médio 30 dias antes"] = _div(o["Saldo 30 dias antes"], o["Pendências 30 dias antes"])
        o["Fechamento do mês anterior"] = s("saldo_em_aberto", d and eom(d, -1))
        no_mes = [r["data_referencia"] for r in self.t["carteira_diaria"] if d and d.replace(day=1) <= r["data_referencia"] <= d]
        o["Saldo no início do mês"] = s("saldo_em_aberto", min(no_mes)) if no_mes else None
        o["Variação mensal do saldo"] = _div(_menos(o["Saldo em aberto"], o["Fechamento do mês anterior"]), o["Fechamento do mês anterior"])
        o["Crescimento da carteira no mês"] = None if o["Saldo em aberto"] is None else _menos(o["Saldo em aberto"], o["Saldo no início do mês"])
        for n, a, b in (("Rótulo saldo", "Saldo em aberto", "Saldo 30 dias antes"), ("Rótulo pendências", "Pendências em aberto", "Pendências 30 dias antes"), ("Rótulo ticket", "Ticket médio da pendência", "Ticket médio 30 dias antes"),
                        ("Rótulo multa e juros", "Multa e juros em aberto", "Multa e juros 30 dias antes")):
            x, y = o[a], o[b]
            v = None if x is None or y is None else (x - y) / y
            o[n] = None if v is None else ("-" if v < 0 else "+") + _br(abs(v) * 100, 1) + "% vs. 30 dias antes"
        x, y = o["% do saldo acima de 60 dias"], o["% acima de 60 dias 30 dias antes"]
        o["Rótulo acima de 60 dias"] = None if x is None or y is None else ("-" if x < y else "+") + _br(abs(x - y) * 100, 1) + " p.p. vs. 30 dias antes"
        R = lambda k, q: self.soma("recuperacao_diaria", k, c, q)          # noqa: E731
        o["Valor recuperado"], o["Pendências pagas"], o["Multa e juros recebidos"] = R("valor_recuperado", dts), R("pendencias_pagas", dts), R("multa_juros_recebidos", dts)
        o["Ticket médio recuperado"] = _div(o["Valor recuperado"], o["Pendências pagas"])
        ds = [x for x in self.cal if dts is None or x in dts]

        def mes_antes(q):
            q, r = set(q), set()
            for x in q:
                y = min(x.day, eom(x, -1).day)
                r.add(eom(x, -1).replace(day=y))
            for x in q:                                     # DATEADD: período que fecha um mês leva o fim do mês anterior inteiro
                if x == eom(x) and x - dt.timedelta(1) in q:
                    r |= {y for y in self.cal if eom(x, -1).replace(day=min(x.day, eom(x, -1).day)) <= y <= eom(x, -1)}
            return r

        def var_mes(q):
            a, b = R("valor_recuperado", q), R("valor_recuperado", mes_antes(q))
            return b, _div(_menos(a, b), b)
        o["Recuperado no mês anterior"], o["Variação mensal do recuperado"] = var_mes(ds) if ds else (None, None)
        if dts is None:
            o["Variação mensal do recuperado"] = _div(_menos(o["Valor recuperado"], o["Recuperado no mês anterior"]), o["Recuperado no mês anterior"])
        mx = max(ds) if ds else None
        o["Recuperado acumulado no ano"] = R("valor_recuperado", {x for x in self.cal if x.year == mx.year and x <= mx}) if mx else None
        fim = self.ult if self.ult == eom(self.ult) else eom(self.ult, -1)
        o["Variação mensal do recuperado (último mês completo)"] = var_mes({x for x in self.cal if fim.replace(day=1) <= x <= fim})[1]
        tem = o["Valor recuperado"] is not None
        o["Mês completo"] = None if not tem else "Sim" if mx is None or mx <= self.ult else "Não"
        for n in (7, 30):
            v = R("valor_recuperado", {mx - dt.timedelta(i) for i in range(1, n + 1)}) if tem and mx else None
            o[f"Valor recuperado nos {n} dias anteriores"], o[f"Média diária dos {n} dias anteriores"] = v, None if v is None else v / n
        for n, k in {"Pendências que entraram": "pendencias_entraram", "Pendências pagas da safra": "pendencias_pagas", "Valor das parcelas que entraram": "valor_parcelas_entraram", "Valor recuperado da safra": "valor_recuperado"}.items():
            o[n] = self.soma("safras", k, c)
        o["Taxa de recuperação"] = _div(o["Pendências pagas da safra"], o["Pendências que entraram"])
        for n, k in {"Eventos recebidos": "eventos_recebidos", "Eventos aptos": "eventos_aptos", "Eventos barrados": "eventos_barrados", "Eventos duplicados": "eventos_duplicados", "E-mail ausente": "email_ausente",
                     "CPF inválido": "cpf_invalido", "CEP malformado": "cep_malformado", "Forma de pagamento não cadastrada": "forma_pagamento_nao_cadastrada"}.items():
            o[n] = self.soma("qualidade_diaria", k, c, dts)
        o["Taxa de barrados"] = _div(o["Eventos barrados"], o["Eventos recebidos"])
        return o


def iguais(a, b) -> bool:
    if a is None or b is None:
        return a is None and b is None
    if isinstance(a, (str, dt.date)) or isinstance(b, (str, dt.date)):
        return a == b
    return abs(float(a) - float(b)) <= 1e-6 * max(1, abs(float(b)))


def provar(verboso=False) -> tuple[int, list[str]]:
    """(contas comparadas, diferenças)"""
    modelo = L.ler(str(PBIP / "pos_venda_negocio.pbip"))["modelo"]
    dados = dados_ficticios()
    con, conta = conexao(dados), Conta(dados)
    nomes = [n for x in modelo["tabelas"].values() for n in x["medidas"]]
    med = [{"t": "med", "tabela": "", "nome": n} for n in nomes]
    col = lambda t, c: {"t": "col", "tabela": t, "nome": c}        # noqa: E731
    mes = lambda v: {"datas": {d for d in conta.cal if d.replace(day=1) == v}}      # noqa: E731
    P, C, M, A, F = col("Produto", "Produto"), col("Canal de venda", "Canal de venda"), col("Calendário", "Mês"), col("Calendário", "Data"), col("Forma de pagamento", "Forma de pagamento")
    casos = [([], [], lambda k: {}), ([P], [], lambda k: {"produto": k[0]}), ([M], [], lambda k: mes(k[0])), ([A], [], lambda k: {"datas": {k[0]}}), ([C, M], [], lambda k: {"canal_venda": k[0], **mes(k[1])}),
             ([F], [], lambda k: {"forma": k[0]}),
             ([M], [{"cond": [["in", P, ["Vida Um"]]]}], lambda k: {"produto": "Vida Um", **mes(k[0])}),
             ([P], [{"cond": [["cmp", ">=", A, {"data": "2026-02-10"}]]}], lambda k: {"produto": k[0], "datas": {d for d in conta.cal if d >= D(2026, 2, 10)}})]
    n, dif = 0, []
    for grupos, filtros, ctx in casos:
        r = X.traduzir_visual(modelo, grupos, med, filtros)
        _, linhas = rodar(con, r["sql"])
        rot = "+".join(g["nome"] for g in grupos) or "total"
        for ln in linhas:
            k = ln[:len(grupos)]
            if None in k and rot != "Forma de pagamento":
                continue                                # linha em branco: só a forma tem órfãs nos dados fictícios
            certo = conta.tudo(ctx(k))
            for nome, v in zip(nomes, ln[len(grupos):]):
                n += 1
                if not iguais(v, certo[nome]):
                    dif.append(f"{rot} {tuple(map(str, k))} {nome}: SQL {v} × conta {certo[nome]}")
    # filtros da tela: calcular tudo de uma vez (HTML) tem de dar o mesmo que filtrar uma vez por valor
    for grupos in ([], [P], [M]):
        esc = [{"campo": P, "parametro": "produto"}, {"campo": C, "parametro": "canal"}]
        r = X.traduzir_visual(modelo, grupos, med, escolhas=esc, modo="html")
        _, linhas = rodar(con, r["sql"])
        for ln in linhas:
            f1, f2, k = ln[0], ln[1], ln[2:2 + len(grupos)]
            if None in k:
                continue
            c = {**({"produto": f1} if f1 != X.TODOS else {}), **({"canal_venda": f2} if f2 != X.TODOS else {})}
            if grupos:
                c = {**c, **({"produto": k[0]} if grupos == [P] else mes(k[0]))}
            certo = conta.tudo(c)
            for nome, v in zip(nomes, ln[2 + len(grupos):]):
                n += 1
                if not iguais(v, certo[nome]):
                    dif.append(f"tela {f1}/{f2} {tuple(map(str, k))} {nome}: SQL {v} × conta {certo[nome]}")
    return n, dif


if __name__ == "__main__":
    n, dif = provar()
    print(f"{n} contas comparadas, {len(dif)} diferença(s)")
    print("\n".join(dif[:40]))

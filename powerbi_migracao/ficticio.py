"""Dados fictícios a partir do modelo do Power BI, para quem tem o arquivo do relatório e não tem acesso à origem.

O motor lê tabelas, tipos, relações, formatos e os textos que as medidas e os filtros citam; escreve uma expressão SQL por
coluna e monta as tabelas no DuckDB, na própria máquina. As mesmas expressões vão para um notebook com o `dbldatagen`
(databrickslabs), que cria o mesmo dado no Databricks em volume grande. O número da linha decide tudo: rodar de novo dá o mesmo dado.

O que isto prova: as consultas rodam, os visuais aparecem com número e o custo cresce com o volume de um jeito que se pode ver.
O que não prova: que os números estão certos, nem o tempo que o Databricks leva. Por isso nada daqui homologa o relatório."""
from __future__ import annotations

import copy
import datetime as dt
import json
import pathlib
import re
import shutil
import statistics
import time

import desenho as Q
import dax as X
import escopo as S
import prova

P = 2_147_483_647                       # primo: a conta cabe em 64 bits no DuckDB e no Spark, e dá o mesmo resultado nos dois
LINHAS, MAX_VOLUME, ORFAS = 20_000, 5_000_000, 100          # 1 linha a cada ORFAS aponta para um cadastro que não existe
TIPOS = {"string": "STRING", "int64": "BIGINT", "double": "DOUBLE", "decimal": "DECIMAL(18,2)", "dateTime": "DATE", "boolean": "BOOLEAN"}
MESES = "jan fev mar abr mai jun jul ago set out nov dez".split()
MESES_LONGOS = "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split()
LISTAS = [(r"\b(uf|estado|state)\b", ["SP", "RJ", "MG", "RS", "PR", "BA"]), (r"regi(ao|on)", ["Sudeste", "Sul", "Nordeste", "Centro-Oeste", "Norte"]), (r"\b(pais|country)\b", ["Brasil", "Chile", "Peru"]),
          (r"cidade|municipio|city", ["São Paulo", "Rio de Janeiro", "Belo Horizonte", "Curitiba", "Salvador", "Porto Alegre"]), (r"sexo|genero|gender", ["F", "M"]), (r"status|situacao", ["Ativo", "Pendente", "Cancelado"]),
          (r"pagamento|payment", ["Boleto", "Pix", "Cartão", "Débito em conta"]), (r"canal|channel", ["Internet", "Loja", "Telefone", "Parceiro"]), (r"faixa|bucket", ["1 a 30", "31 a 60", "61 a 90", "Acima de 90"]),
          (r"\b(flag|ativo|possui|tem)\b", ["Sim", "Não"])]
PESSOA = re.compile(r"cliente|customer|pessoa|segurado|usuario|funcionario|vendedor|corretor|paciente|aluno")


def nome_simples(s) -> str:
    return re.sub(r"[^a-z0-9]+", " ", Q.apelido(str(s)).replace("_", " ")).strip()


def sorte(chave: str, i="_linha") -> str:
    """Número inteiro de 0 a P-1 para a linha i, diferente por coluna: só soma, produto e resto."""
    s = int.from_bytes(__import__("hashlib").sha256(chave.encode()).digest()[:12], "big")
    a, b, c = 1_000_003 + s % 1_000_000_007, (s >> 32) % P, 48_271 + (s >> 48) % 1_000_003
    x = f"((CAST({i} AS BIGINT) * {a} + {b}) % {P})"
    return f"((({x} * {x}) % {P} + CAST({i} AS BIGINT) * {c}) % {P})"


def fracao(chave) -> str:
    return f"({sorte(chave)} / {P}.0)"


def escolhe(valores, k) -> str:
    """O valor de posição k (de 0 em diante) numa lista de textos."""
    return f"split_part({X.lit('|'.join(str(v).replace('|', '/') for v in valores))}, '|', CAST({k} AS INT) + 1)"


def literais(inv) -> dict:
    """{(tabela, coluna): [valores]} que medidas, colunas calculadas e filtros citam: sem eles no dado, o filtro devolve vazio."""
    m, out = inv["modelo"], {}
    certo = {(t.lower(), c.lower()): (t, c) for t, x in m["tabelas"].items() for c in x["colunas"]}

    def poe(t, c, v):
        k = certo.get(((t or "").lower(), (c or "").lower()))
        if k and v is not None and v not in out.setdefault(k, []):
            out[k].append(v)
    txt, num = r'"((?:[^"]|"")*)"', r"(-?\d+(?:\.\d+)?)"
    for dono, x in m["tabelas"].items():
        for d in [y["dax"] for y in x["medidas"].values()] + [y["dax"] for y in x["colunas"].values() if y["dax"]]:
            d = re.sub(r"//[^\n]*|/\*.*?\*/", " ", d or "", flags=re.S)
            for t, c, resto in re.findall(r"(?:'([^']+)'|\b[\w]+)?\s*\[([^\]]+)\]((?:\s*(?:=|<>|<=|>=|<|>|\bIN\b)\s*(?:\{[^}]*\}|\"(?:[^\"]|\"\")*\"|-?\d+(?:\.\d+)?|DATE\s*\([^)]*\)))|\s*,\s*\"(?:[^\"]|\"\")*\")", d, flags=re.I):
                a = re.search(rf"(?:'([^']+)'|(\w+))\s*\[{re.escape(c)}\]", d)
                t = t or (a and (a[1] or a[2])) or dono
                for v in re.findall(txt, resto):
                    poe(t, c, v.replace('""', '"'))
                if e := re.search(r"DATE\s*\(\s*(\d{4})\s*,\s*(\d+)\s*,\s*(\d+)", resto, re.I):
                    poe(t, c, {"data": f"{int(e[1]):04}-{int(e[2]):02}-{int(e[3]):02}"})
                elif '"' not in resto:
                    for v in re.findall(num, resto):
                        poe(t, c, float(v) if "." in v else int(v))

    def cond(c):
        if not isinstance(c, (list, tuple)) or not c:
            return
        if c[0] in ("and", "or", "not"):
            for x in c[1:]:
                cond(x)
        elif c[0] == "in" and c[1]["t"] == "col":
            for v in c[2]:
                poe(c[1]["tabela"], c[1]["nome"], v)
        elif c[0] == "cmp" and c[2]["t"] == "col":
            poe(c[2]["tabela"], c[2]["nome"], c[3])
        elif c[0] in ("contem", "comeca") and c[1]["t"] == "col":
            poe(c[1]["tabela"], c[1]["nome"], c[2])
    rel = inv["relatorio"]
    for f in [*rel["filtros"], *(f for p in rel["paginas"] for f in p["filtros"]), *(f for p in rel["paginas"] for v in p["visuais"] for f in v.get("filtros", []))]:
        for c in f.get("cond") or []:
            cond(c)
    for p in rel["paginas"]:
        for v in p["visuais"]:
            for c in v.get("selecao") or []:
                cond(c)
    for t, x in m["tabelas"].items():                     # filtro da carga (Power Query): col op valor
        for c, op, v in (x.get("origem") or {}).get("filtros", []):
            if op in ("=", ">=", "<=") and v != "null":
                poe(t, c, v[1:-1] if v.startswith('"') else float(v) if re.fullmatch(r"-?\d+(\.\d+)?", v) else v)
    return out


class Motor:
    """Decide, para cada tabela do modelo, quantas linhas tem e como nasce cada coluna."""

    def __init__(self, inv: dict, hoje: dt.date, linhas=LINHAS):
        self.inv, self.m, self.hoje, self.n_fato = inv, inv["modelo"], hoje, linhas
        self.ts = {n: t for n, t in self.m["tabelas"].items() if any(not c["dax"] for c in t["colunas"].values())}
        self.lits = literais(inv)
        rs = [r for r in self.m["relacoes"] if r["de"][0] in self.ts and r["para"][0] in self.ts]
        self.mae = {}                                       # (tabela, coluna) → (tabela, coluna) do cadastro
        for r in sorted(rs, key=lambda r: not r["ativa"]):
            self.mae.setdefault(tuple(r["de"]), tuple(r["para"]))
        pares = [(de, para) for de, para in self.juncoes() if de not in self.mae]          # a junção do Power Query também liga: sem isso, ela tiraria todas as linhas
        self.mae.update(pares)
        for de, para in self.mae.items():                   # a fórmula cita o valor na coluna do fato, mas quem dá os valores é o cadastro
            if self._tipo(*de) == self._tipo(*para) == "string":
                vs = self.lits.setdefault(para, [])
                vs += [v for v in self.lits.get(de, []) if v not in vs]
        self.numericas = {m for (t, c), m in self.mae.items() if self._tipo(*m) == "string" and self._tipo(t, c) in ("int64", "double", "decimal")}
        self.chaves = {t: list(dict.fromkeys([r["para"][1] for r in rs if r["para"][0] == t] + [c for _, (x, c) in pares if x == t])) for t in self.ts}
        self.datas = {t for t in self.ts if self.m["tabelas"][t].get("data") or any(self._tipo(t, c) == "dateTime" for c in self.chaves[t])
                      or (self.chaves[t] and re.search(r"\b(calendario|calendar|datas?|dates?|tempo)\b", nome_simples(t)) and not any(de[0] == t for de in self.mae))}
        anos = [a for vs in self.lits.values() for v in vs for a in [self._ano(v)] if a]
        self.ini = dt.date(min([hoje.year - 1, *anos]), 1, 1)
        self.fim = dt.date(max([hoje.year, *anos]), 12, 31)
        self.dias, self.dias_fato = (self.fim - self.ini).days + 1, max((hoje - self.ini).days + 1, 1)
        self.n = {t: self.linhas(t) for t in self.ts}
        self.parte = self.partes()

    def juncoes(self) -> list:
        """[((tabela, coluna), (outra, coluna))] das junções do Power Query, com os nomes do modelo."""
        def nome(t, c):
            return next((k for k, x in self.ts.get(t, {"colunas": {}})["colunas"].items() if c in (x.get("fonte") or k, k) and not x["dax"]), None)
        return [((t, nome(t, a)), (j["outra"], nome(j["outra"], b))) for t, x in self.ts.items() for j in (x.get("origem") or {}).get("juncoes", [])
                for a, b in zip(j["minhas"], j["dela"]) if nome(t, a) and nome(j["outra"], b)]

    def _tipo(self, t, c):
        return self.m["tabelas"][t]["colunas"][c].get("tipo") or "string"

    def partes(self) -> dict:
        """{(tabela, coluna): coluna do todo}, lido das medidas em percentual: em DIVIDE([Barrados], [Recebidos]), os barrados são
        parte dos recebidos. Sem isso, a taxa inventada passaria de 100%."""
        out = {}

        def soma(e):
            """A única coluna numérica que a conta soma, ou None."""
            achadas = set()

            def anda(x):
                if isinstance(x, (list, tuple)):
                    if len(x) == 3 and x[0] == "fn" and x[1] == "CALCULATE":
                        return anda(x[2][0])
                    if len(x) == 3 and x[0] == "fn" and x[1] == "SUM" and x[2][0][0] == "col":
                        achadas.add((x[2][0][1], x[2][0][2]))
                    elif len(x) == 3 and x[0] == "col" and x[1] is None:
                        d = next((t["medidas"][n]["dax"] for t in self.m["tabelas"].values() for n in t["medidas"] if n.lower() == x[2].lower()), None)
                        if d and x[2] not in visto:
                            visto.add(x[2])
                            anda(X.ler(d))
                    elif len(x) == 3 and x[0] == "op" and x[1] == "-":
                        achadas.update({("?", 1), ("?", 2)})          # variação não é parte de um todo
                    else:
                        for y in x:
                            anda(y)
            visto = set()
            anda(e)
            return achadas.pop() if len(achadas) == 1 else None
        for t in self.m["tabelas"].values():
            for x in t["medidas"].values():
                if "%" not in (x.get("formato") or ""):
                    continue
                try:
                    e = X.ler(x["dax"])
                    a, b = e[2][:2] if e[:2] == ("fn", "DIVIDE") else e[2:4] if e[:2] == ("op", "/") else (None, None)
                    a, b = soma(a), soma(b)
                except (X.NaoTraduz, RecursionError, IndexError, TypeError, ValueError):
                    continue
                if a and b and a != b and a[0] == b[0] and a[0] in self.ts and {a[1], b[1]} <= set(self.ts[a[0]]["colunas"]):
                    y, k = b[1], 0
                    while (a[0], y) in out and k < 20:
                        y, k = out[(a[0], y)], k + 1
                    if y != a[1]:                                       # sem volta: A parte de B e B parte de A
                        out.setdefault(a, b[1])
        return out

    def _ano(self, v):
        s = str(v.get("data") if isinstance(v, dict) else v)
        a = re.fullmatch(r"(20\d\d)(?:-\d\d-\d\d.*)?", s)
        return int(a[1]) if a and self.hoje.year - 10 <= int(a[1]) <= self.hoje.year + 1 else None

    def linhas(self, t) -> int:
        if t in self.datas:
            return self.dias
        if self.chaves[t]:
            if PESSOA.search(nome_simples(t)):
                return 300
            listas = [len(self.valores(t, c)) for c in self.chaves[t] if self._tipo(t, c) == "string"]
            return max([listas[0] if listas and listas[0] >= 3 else 8] + [len(self.lits.get((t, c), [])) for c in self.ts[t]["colunas"]])
        if len(self.ts) > 1 and not any(de[0] == t for de in self.mae):          # tabela solta, sem relação: parâmetro ou apoio
            return max(12, *(len(self.lits.get((t, c), [])) for c in self.ts[t]["colunas"]))
        return self.n_fato

    # --- uma expressão por coluna, em Databricks SQL

    def do_dia(self, t, c, d) -> str:
        """Atributo de calendário: sai da data, para mês, ano e nome combinarem."""
        n, tipo = nome_simples(c), self._tipo(t, c)
        if tipo == "dateTime":
            return f"CAST(date_trunc('month', {d}) AS DATE)" if re.search(r"\bmes|\bmonth", n) else f"CAST(date_trunc('year', {d}) AS DATE)" if re.search(r"\bano\b|year", n) else d
        num = tipo != "string"
        mes, ano = f"month({d})", f"year({d})"
        tem_ano, tem_mes = re.search(r"\bano\b|year|yyyy", n), re.search(r"\bmes\b|month|\bmm\b", n)
        if tem_ano and tem_mes and not re.search(r"\bdo ano|\bof year", n):
            return f"{ano} * 100 + {mes}" if num else f"concat(CAST({ano} AS STRING), '-', lpad(CAST({mes} AS STRING), 2, '0'))"
        if re.search(r"trim|quarter", n):
            return f"quarter({d})" if num else f"concat('T', CAST(quarter({d}) AS STRING))"
        if re.search(r"semestre", n):
            e = f"CAST(FLOOR(({mes} - 1) / 6) AS INT) + 1"
            return e if num else f"concat('S', CAST({e} AS STRING))"
        if re.search(r"semana|week", n):
            e = f"(datediff({d}, DATE'2024-01-01') % 7)"                        # 2024-01-01 foi segunda-feira
            return f"{e} + 1" if num else escolhe(["seg", "ter", "qua", "qui", "sex", "sáb", "dom"], e)
        if tem_mes or not num and re.search(r"mes|month", n):
            return mes if num else escolhe(MESES_LONGOS if re.search(r"nome|longo|name", n) else MESES, f"{mes} - 1")
        if tem_ano:
            return ano if num else f"CAST({ano} AS STRING)"
        if re.search(r"\bdia\b|\bday\b", n):
            return f"day({d})" if num else f"lpad(CAST(day({d}) AS STRING), 2, '0')"
        if tipo == "boolean":
            return f"(datediff({d}, DATE'2024-01-01') % 7) < 5"
        if c in self.chaves[t]:
            return f"{ano} * 10000 + {mes} * 100 + day({d})" if num else f"CAST({d} AS STRING)"
        return mes if num else f"CAST({d} AS STRING)"           # atributo que não se reconhece pelo nome: o mês ou a data

    def chave_de(self, t, c, i) -> str:
        """Valor da chave do cadastro t na posição i: o filho usa a mesma conta para apontar para ela."""
        if t in self.datas:
            return self.do_dia(t, c, f"(DATE'{self.ini}' + CAST({i} AS INT))")
        tipo = self._tipo(t, c)
        if tipo in ("int64", "double", "decimal"):
            return f"{i} + 1"
        if tipo == "dateTime":
            return f"(DATE'{self.ini}' + CAST({i} AS INT))"
        if (t, c) in self.numericas:
            return f"CAST({i} + 1 AS STRING)"
        vs = self.valores(t, c)
        base = f"concat({X.lit(self.rotulo(t, c) + ' ')}, lpad(CAST({i} + 1 AS STRING), 4, '0'))"
        return f"CASE WHEN {i} < {len(vs)} THEN {escolhe(vs, f'least({i}, {len(vs) - 1})')} ELSE {base} END" if vs else base

    def rotulo(self, t, c) -> str:
        n = re.sub(r"^(id|cod|codigo|sk|nk|dim|fato|nome)\s+|\s+(id|cod|codigo|sk|nk|nome)$", "", nome_simples(c)) or nome_simples(t)
        return (n if n not in ("id", "nome", "codigo", "chave", "descricao") else re.sub(r"^(dim|d|fato|f)\s+", "", nome_simples(t))).capitalize()

    def valores(self, t, c) -> list[str]:
        """Os textos da coluna: os que o relatório cita vêm primeiro, e os de apoio completam."""
        citados = [str(v) for v in self.lits.get((t, c), []) if not isinstance(v, dict) and str(v).strip()]
        n = nome_simples(c)
        apoio = next((vs for pad, vs in LISTAS if re.search(pad, n)), None)
        if c in self.chaves[t]:
            return list(dict.fromkeys(citados + (apoio if apoio and not citados else [])))
        return list(dict.fromkeys(citados + (apoio or [f"{self.rotulo(t, c)} {x}" for x in "ABCD"])))[:max(8, len(citados) + 2)]

    def coluna(self, t, c) -> str:
        x, tipo, n, k = self.ts[t]["colunas"][c], self._tipo(t, c), nome_simples(c), f"{t}.{c}"
        if t in self.datas:
            return self.do_dia(t, c, f"(DATE'{self.ini}' + CAST(_linha AS INT))")
        if c in self.chaves[t]:
            return self.chave_de(t, c, "_linha")
        if (t, c) in self.mae:
            mt, mc = self.mae[(t, c)]
            if mt in self.datas:
                return self.do_dia(mt, mc, self.um_dia(t)) if tipo != "dateTime" else self.no_grao(x, self.um_dia(t if not self.outra_data(t, c) else k))
            i = f"CAST(FLOOR({self.n[mt]} * POWER({fracao(k)}, 1.6)) AS BIGINT)"        # poucos cadastros concentram a maior parte, como na vida real
            orfa = {"string": "'SEM CADASTRO'"}.get(tipo, str(self.n[mt] + 999)) if tipo != "dateTime" else None
            v = self.chave_de(mt, mc, i)
            if tipo == "string" != self._tipo(mt, mc):                       # o fato guarda como texto a chave que é número no cadastro
                v, orfa = f"CAST({v} AS STRING)", orfa and f"'{self.n[mt] + 999}'"      # a fórmula pode converter o código: o que não tem par também é número
            elif (mt, mc) in self.numericas and tipo != "string":            # e o contrário: número no fato, texto no cadastro
                v = f"{i} + 1"
            return f"CASE WHEN {sorte(k + '#orfa')} % {ORFAS} = 0 THEN {orfa} ELSE {v} END" if orfa and self.n[t] >= ORFAS else v
        if tipo == "dateTime":
            return self.no_grao(x, self.um_dia(k))
        if tipo == "boolean":
            return f"{sorte(k)} % 10 < 7"
        if tipo == "string":
            o = x.get("ordenar_por")
            if PESSOA.search(n) and not self.lits.get((t, c)) or re.search(r"\b(cpf|cnpj|e?mail|telefone|endereco|nome)\b", n) and not self.lits.get((t, c)):
                return f"concat({X.lit(self.rotulo(t, c) + ' fictício ')}, lpad(CAST(_linha + 1 AS STRING), 6, '0'))"
            vs = self.valores(t, c)
            passo = self.posicao(t, o or c, len(vs))
            return escolhe(vs, passo)
        return self.numero(t, c, x, tipo, n, k)

    def posicao(self, t, c, n) -> str:
        """Posição na lista. A coluna de texto e a que a ordena usam a mesma, para o "Classificar por coluna" valer."""
        return f"_linha % {n}" if self.n[t] <= 60 else f"CAST(FLOOR({n} * POWER({fracao(f'{t}.{c}')}, 1.3)) AS BIGINT)"

    def outra_data(self, t, c) -> bool:
        """Só a primeira data ligada ao calendário é a data do fato; as outras (entrega, baixa) têm o próprio dia."""
        return c != next(a for (b, a), m in self.mae.items() if b == t and m[0] in self.datas)

    def no_grao(self, x, d) -> str:
        """Data mostrada só como mês e ano ("mmm/yy") é o primeiro dia do mês."""
        f = re.sub(r'"[^"]*"', "", (x.get("formato") or "").lower())
        return f"CAST(date_trunc('month', {d}) AS DATE)" if "m" in f and "y" in f and "d" not in f and "h" not in f else d

    def um_dia(self, chave) -> str:
        return f"(DATE'{self.ini}' + CAST(FLOOR({self.dias_fato} * {fracao(str(chave) + '#dia')}) AS INT))"

    def numero(self, t, c, x, tipo, n, k) -> str:
        de = next((a for a, y in self.ts[t]["colunas"].items() if y.get("ordenar_por") == c and not y["dax"]), None)
        u, vs = fracao(k), [float(v) for v in self.lits.get((t, c), []) if isinstance(v, (int, float)) and not isinstance(v, bool)]
        if de:
            return f"{self.posicao(t, c, len(self.valores(t, de)))} + 1"
        if vs and tipo == "int64" and len(vs) <= 12 and max(vs) < 100:                       # código citado (status = 3)
            a, b = int(min([0, *vs])), int(max(vs)) + 2
            if self.n[t] <= 60:                                  # cadastro pequeno: o sorteio podia não dar o código citado, e o filtro deixava tudo vazio
                todos = list(dict.fromkeys([int(v) for v in vs] + list(range(a, b + 1))))
                return f"CAST({escolhe(todos, f'_linha % {len(todos)}')} AS BIGINT)"
            return f"{a} + {sorte(k)} % {b - a + 1}"
        if re.search(r"^(id|sk|cod|codigo|nr|numero)\b|\b(id|sk|codigo)$", n):
            return "_linha + 1"
        if re.search(r"\bano\b|year", n):
            return f"year({self.um_dia(t)})"
        if re.search(r"\bmes\b|month", n):
            return f"month({self.um_dia(t)})"
        if "%" in (x.get("formato") or "") or re.search(r"percentual|\bperc\b|\bpct\b|\btaxa\b|\brate\b", n):
            return f"ROUND(0.02 + 0.6 * {u}, 4)"
        if (t, c) in self.parte:
            y = self.parte[(t, c)]
            todo, f = self.numero(t, y, self.ts[t]["colunas"][y], self._tipo(t, y), nome_simples(y), f"{t}.{y}"), f"(0.05 + 0.5 * {u})"
            return f"CAST(FLOOR(({todo}) * {f} + 0.5) AS BIGINT)" if tipo == "int64" else f"ROUND(({todo}) * {f}, 2)"
        if tipo == "int64":
            a, b = (0, 120) if re.search(r"dias|prazo|idade|atraso", n) else (1, 10)
            b = max(b, int(2 * max(vs))) if vs else b
            return f"{a} + {sorte(k)} % {b - a + 1}"
        base = next((y for y in self.ts[t]["colunas"] if y != c and self._tipo(t, y) in ("double", "decimal") and re.search(r"valor|receita|venda|amount|sales|total|saldo", nome_simples(y)) and not self.ts[t]["colunas"][y]["dax"]), None)
        parte = re.search(r"custo|cost|desconto|discount|multa|juros|imposto|tax|margem|lucro|profit|comissao", n)
        topo = max([4000.0, *(2 * v for v in vs)])
        dinheiro = lambda z: f"20 + {topo:.0f} * POWER({fracao(z)}, 3)"                      # noqa: E731 — muitos valores pequenos e poucos grandes
        if base and parte:
            a, b = (.4, .4) if re.search(r"custo|cost", n) else (.02, .18)
            return f"ROUND(({dinheiro(f'{t}.{base}')}) * ({a} + {b} * {u}), 2)"
        return f"ROUND({dinheiro(k)}, 2)"

    def tabelas(self) -> dict:
        """{tabela do modelo: {linhas, fato, colunas: [(nome no modelo, tipo SQL, expressão)]}}"""
        return {t: {"linhas": self.n[t], "fato": self.n[t] == self.n_fato and t not in self.datas and not self.chaves[t],
                    "colunas": [(c, TIPOS.get(self._tipo(t, c), "STRING"), self.coluna(t, c)) for c, x in self.ts[t]["colunas"].items() if not x["dax"]]} for t in self.ts}


# ---------- o modelo apontado para o dado fictício ----------

def apontar(inv: dict, destino: str | None = None) -> tuple[dict, dict, list[str]]:
    """(inventário com origem fictícia, {tabela: (objeto, {coluna do modelo: coluna física})}, tabelas sem origem no Databricks).
    Tabela que já lê o Databricks fica com o nome e os renomes de verdade: assim a consulta que roda aqui é a que será entregue."""
    inv, onde, trocadas, vistos = copy.deepcopy(inv), {}, [], {}
    for t, x in inv["modelo"]["tabelas"].items():
        o = x.get("origem") or {}
        if not any(not c["dax"] for c in x["colunas"].values()):
            continue
        vistos[o.get("objeto")] = vistos.get(o.get("objeto"), 0) + 1
    for t, x in inv["modelo"]["tabelas"].items():
        o, cols = x.get("origem") or {}, [c for c, y in x["colunas"].items() if not y["dax"]]
        if not cols:
            continue
        real = o.get("objeto") and not o.get("pendencias") and not o.get("sql")
        if not real or o.get("conector") != "Databricks":
            trocadas.append(t)
        if real and not destino and vistos[o["objeto"]] == 1 and o["objeto"].count(".") == 2:
            ren = o.get("renomes", {})
            onde[t] = (o["objeto"], {c: ren.get(x["colunas"][c].get("fonte") or c, x["colunas"][c].get("fonte") or c) for c in cols})
            continue
        obj = f"{destino or 'ficticio.base'}.{Q.apelido(t)}"
        while obj in {a for a, _ in onde.values()}:
            obj += "_2"
        x["origem"] = {"conector": "dados fictícios", "objeto": obj, "sql": None, "renomes": {}, "filtros": [], "pendencias": []}
        for c in cols:
            x["colunas"][c]["fonte"] = c
        onde[t] = (obj, {c: c for c in cols})
    for x in inv["modelo"]["tabelas"].values():                  # a junção do Power Query lê a tabela inventada, se a outra consulta está no modelo
        o = x.get("origem") or {}
        if o.get("juncoes"):
            o["juncoes"] = [{**j, "origem": inv["modelo"]["tabelas"][j["outra"]]["origem"]} for j in o["juncoes"] if j["outra"] in onde]
    return inv, onde, trocadas


def ctas(motor: Motor, onde: dict, linhas=None) -> dict[str, str]:
    """{objeto: CREATE TABLE ... AS SELECT} em Databricks SQL. `linhas` troca o tamanho só das tabelas de fato."""
    out = {}
    for t, x in motor.tabelas().items():
        obj, fis = onde[t]
        feitas, cols = set(), []
        for c, tipo, e in x["colunas"]:
            if fis[c].lower() not in feitas:
                feitas.add(fis[c].lower())
                cols.append(f"CAST({e} AS {tipo}) AS {X.q(fis[c])}")
        out[obj] = f"CREATE TABLE {'.'.join(X.q(p) for p in obj.split('.'))} AS\nSELECT " + ",\n       ".join(cols) + f"\nFROM range({linhas if linhas and x['fato'] else x['linhas']}) AS t(_linha)"
    return out


def banco(sqls: dict):
    import duckdb
    con = duckdb.connect()
    con.execute(prova.MACROS)
    for obj, sql in sqls.items():
        p = [X.q(x).replace("`", '"') for x in obj.split(".")]
        con.execute(f"ATTACH IF NOT EXISTS ':memory:' AS {p[0]}")
        con.execute(f"CREATE SCHEMA IF NOT EXISTS {p[0]}.{p[1]}")
        con.execute(prova.para_duckdb(sql))
    return con


def executor(con):
    def rodar(sql):
        try:
            c, ls = prova.rodar(con, sql)
        except Exception as e:                       # noqa: BLE001 — a mensagem vai para a tela, como no warehouse
            return "FAILED", str(e).splitlines()[0], []
        return "SUCCEEDED", "", [dict(zip(c, (str(x) if isinstance(x, (dt.date, dt.datetime)) else x for x in ln))) for ln in ls]
    return rodar


# ---------- volume ----------

def simular(motor, onde, plano, volumes, vezes=3) -> dict:
    """Tempo de cada consulta, no DuckDB desta máquina, com a tabela de fato em cada volume. Compara consultas entre si; não é o tempo do Databricks."""
    usa = {}
    for pg in plano["paginas"]:
        for v in pg["visuais"]:
            for d in (v.get("dataset"), v.get("total")):
                if d:
                    usa.setdefault(d, f"{pg['titulo']} / {v.get('titulo') or v['tipo']}")
    tempos, agregadas = {}, []
    for n in volumes:
        con = banco(ctas(motor, onde, n))
        for d, x in plano["datasets"].items():
            tempos.setdefault(d, {})[n] = _cronometrar(con, x["sql_html"], vezes)[0]
        if n == max(volumes):
            agregadas = _agregar(con, motor, onde, plano, {d: t[n] for d, t in tempos.items()}, usa, vezes)
        con.close()
    return {"volumes": list(volumes), "consultas": [{"consulta": d, "visual": usa.get(d, d), "ms": t, "sinais": sinais(plano["datasets"][d]["sql_html"])} for d, t in tempos.items()], "agregadas": agregadas}


def _cronometrar(con, sql, vezes) -> tuple[float, list]:
    ms, ls = [], []
    for _ in range(vezes):
        t0 = time.perf_counter()
        ls = prova.rodar(con, sql)[1]
        ms.append((time.perf_counter() - t0) * 1000)
    return round(statistics.median(ms), 1), ls


def _mesmas(a, b) -> bool:
    """O mesmo resultado, sem olhar a ordem das linhas nem a última casa da soma de decimais."""
    num = lambda x: isinstance(x, (int, float)) or type(x).__name__ == "Decimal"         # noqa: E731
    chave = lambda ln: tuple(f"{float(x):.4g}" if num(x) else str(x) for x in ln)         # noqa: E731
    return len(a) == len(b) and all(len(p) == len(q) and all(abs(float(x) - float(y)) <= 1e-6 * max(1, abs(float(x))) if num(x) and num(y) else x == y for x, y in zip(p, q))
                                    for p, q in zip(sorted(a, key=chave), sorted(b, key=chave)))


def _agregar(con, motor, onde, plano, antes, usa, vezes) -> list[dict]:
    """Testa a melhoria de verdade: para cada consulta, troca a tabela de fato por uma já somada nas colunas que ela usa, roda e
    compara o resultado. Medida que não se soma (média, contagem) muda de valor, e a melhoria sai como não recomendada."""
    tabs, grupos, prontas = motor.tabelas(), {}, {}
    nome = lambda o: ".".join(X.q(p) if not re.fullmatch(r"[A-Za-z_]\w*", p) else p for p in o.split("."))      # noqa: E731
    for d, x in plano["datasets"].items():
        sql, chave, usadas = x["sql_html"], [], []
        for t, y in tabs.items():
            obj = onde[t][0]
            if not y["fato"] or not re.search(rf"\bFROM {re.escape(nome(obj))}(?![\w.])", sql):
                continue
            cols = [(onde[t][1][c], tipo in ("STRING", "DATE", "BOOLEAN") or (t, c) in motor.mae) for c, tipo, _ in y["colunas"]]
            cols = [(c, dim) for c, dim in dict(cols).items() if re.search(rf"(?<![\w`]){re.escape(c)}(?![\w`])|{re.escape(X.q(c))}", sql)]
            dims = tuple(c for c, dim in cols if dim)
            k = (t, dims, tuple(c for c, dim in cols if not dim))
            if k not in prontas:
                alvo = f"agregada_{len(prontas) + 1}"
                sel = ", ".join([X.q(c) for c in dims] + [f"SUM({X.q(c)}) AS {X.q(c)}" for c in k[2]]) or "1 AS um"
                con.execute(prova.para_duckdb(f"CREATE TABLE {alvo} AS SELECT {sel} FROM {nome(obj)}" + (f" GROUP BY {', '.join(X.q(c) for c in dims)}" if dims else "")))
                prontas[k] = (alvo, *(con.execute(f"SELECT COUNT(*) FROM {z}").fetchone()[0] for z in (prova.para_duckdb(nome(obj)), alvo)))
            sql = re.sub(rf"\bFROM {re.escape(nome(obj))}(?![\w.])", f"FROM {prontas[k][0]}", sql)
            chave.append((t, dims))
            usadas.append(prontas[k])
        if chave:
            certo = prova.rodar(con, x["sql_html"])[1]
            try:
                ms, veio = _cronometrar(con, sql, vezes)
                igual = _mesmas(certo, veio)
            except Exception:                        # noqa: BLE001 — a consulta usa uma coluna que a soma não guarda
                ms, igual = None, False
            de, para = (sum(v[i] for v in usadas) for i in (1, 2))
            grupos.setdefault(tuple(chave), []).append({"visual": usa.get(d, d), "consulta": d, "igual": igual, "antes": antes[d], "depois": ms, "de": de, "para": para})
    return [{"tabelas": [{"tabela": t, "por": list(dims)} for t, dims in k], "consultas": v} for k, v in grupos.items()]


def sinais(sql: str) -> list[str]:
    o = []
    if re.search(r"COUNT\(\s*DISTINCT\b", sql):
        o.append("contagem distinta: guarde-a pronta por dia, ou aceite a aproximada (`approx_count_distinct`)")
    if (n := len(re.findall(r"\bc\d+ AS \(", sql))) > 4:
        o.append(f"{n} etapas na mesma consulta: medidas com período ou filtro próprio leem a tabela várias vezes; materialize numa metric view")
    if re.search(r"\bOVER \(", sql):
        o.append("função de janela (ranking ou acumulado): ordena o conjunto inteiro")
    return o


def melhora(s) -> tuple[list[dict], list[str]]:
    """(uma linha por tabela já somada, com o veredito; os visuais em que ela mudaria o valor)"""
    ls, muda = [], []
    for g in s["agregadas"]:
        ok = [c for c in g["consultas"] if c["igual"]]
        muda += [c["visual"] for c in g["consultas"] if not c["igual"]]
        de, para = g["consultas"][0]["de"], max(c["para"] for c in g["consultas"])
        a, b = sum(c["antes"] for c in ok), sum(c["depois"] for c in ok)
        ls.append({"que": " e ".join(f"{t['tabela']} por {', '.join(t['por']) or 'nada (um total só)'}" for t in g["tabelas"]), "de": de, "para": para, "iguais": len(ok), "consultas": len(g["consultas"]), "antes": a, "depois": b,
                   "vale": "não: o valor muda" if not ok else "não: quase não reduz" if de < 5 * para else "sim" if b < a * .9 else "só com volume maior: o tempo aqui não mudou"})
    return ls, muda


def doc_simulacao(nome, s) -> str:
    n = lambda x: f"{x:,}".replace(",", ".")                 # noqa: E731
    vs = s["volumes"]
    ls = sorted(s["consultas"], key=lambda c: -c["ms"][vs[-1]])
    o = [f"# Simulação de volume · {nome}", "", "**Simulação, não medição.** São dados fictícios no DuckDB desta máquina. Serve para ver quais consultas pesam mais e quais crescem com o volume. "
         "O tempo no Databricks depende do warehouse e só se mede lá, com `consultar` e `desempenho`.", "",
         "## Consultas, da mais lenta para a mais rápida", "", "| Visual | " + " | ".join(f"{n(v)} linhas" for v in vs) + " | Cresceu | O que pesa |", "|---|" + "---:|" * (len(vs) + 1) + "---|"]
    for c in ls:
        a, b = c["ms"][vs[0]], c["ms"][vs[-1]]
        o.append(f"| {c['visual'].replace('|', '/')} (`{c['consulta']}`) | " + " | ".join(f"{c['ms'][v]:.1f} ms".replace(".", ",") for v in vs) + f" | {b / a:.1f}x".replace(".", ",") + f" | {'; '.join(c['sinais']) or 'leitura da tabela de fato'} |" if a else f"| {c['visual']} | — |")
    o += ["", "## O que melhora", ""]
    ms, muda = melhora(s)
    o += [f"Cada consulta rodou de novo com a tabela de fato trocada por uma já somada nas colunas que ela usa, no volume de {n(vs[-1])} linhas. O resultado foi comparado com o da tabela inteira.", "",
          "| Tabela agregada | Linhas lidas, antes e depois | Consultas com o mesmo resultado | Tempo somado | Vale? |", "|---|---:|---:|---:|---|"]
    o += [f"| {x['que'].replace('|', '/')} | {n(x['de'])} → {n(x['para'])} | {x['iguais']} de {x['consultas']} | " + (f"{x['antes']:.1f} → {x['depois']:.1f} ms".replace(".", ",") if x["iguais"] else "—") + f" | {x['vale']} |" for x in ms]
    if muda:
        o += ["", "Não use a tabela agregada nestes visuais, porque o valor muda (média ou contagem não se soma): " + "; ".join(muda) + "."]
    o += ["", "## Outras melhorias", ""]
    o += ["- **No Databricks:** faça `OPTIMIZE` com liquid clustering pelas colunas de data e de filtro da tabela de fato, e mantenha as estatísticas em dia.",
          "- **Se o relatório ficar no Power BI:** os exemplos de agregação, partição e Top N estão em [power-bi-on-databricks-quickstarts](https://github.com/databricks-solutions/power-bi-on-databricks-quickstarts).",
          "- **As melhorias que dependem do modelo, e não do volume,** estão no `ASSESSMENT.md`.", "",
          "A redução da tabela agregada saiu do dado fictício, que espalha os valores ao acaso. No dado de verdade ela costuma ser diferente: confira com uma contagem antes de criar."]
    return "\n".join(o) + "\n"


# ---------- saídas ----------

def pedir(inv, motor) -> list[list[str]]:
    """O que cada tabela precisa trazer para o dado de verdade entrar no lugar do fictício: tabela, coluna, tipo, uso e papel."""
    usadas = {c for p in inv["relatorio"]["paginas"] for v in p["visuais"] for cs in v["papeis"].values() for f in cs for c in
              (Q.dependencias(inv["modelo"], f["nome"])["colunas"] if f["t"] == "med" else [f"{f.get('tabela')}[{f.get('nome')}]"])}
    o = []
    for t, x in motor.tabelas().items():
        for c, tipo, _ in x["colunas"]:
            mae = motor.mae.get((t, c))
            o.append([t, c, tipo, "sim" if f"{t}[{c}]" in usadas else "só no modelo", "chave, sem repetição" if c in motor.chaves[t] else f"liga com {mae[0]}[{mae[1]}]" if mae else ""])
    return o


def doc(inv, motor, onde, trocadas, dados, so_aqui, linhas) -> str:
    n = lambda x: f"{x:,}".replace(",", ".")                 # noqa: E731
    o = [f"# Dados fictícios · {inv.get('nome') or 'Relatório'}", "", "**Todos os números desta pasta são inventados.** Servem para ver o relatório novo funcionando sem a origem. Não homologam nada e não vão para quem decide.", "",
         f"- Consultas que rodaram: {len(dados['datasets'])}. Que falharam ou ficaram de fora: {len(dados['bloqueados'])}.",
         f"- Período: de {motor.ini:%d/%m/%Y} a {motor.hoje:%d/%m/%Y}. O dado é o mesmo a cada rodada com a mesma data e o mesmo volume.",
         f"- De propósito, 1 em cada {ORFAS} linhas das tabelas de fato aponta para um cadastro que não existe, para o relatório mostrar como trata isso.", ""]
    o += [f"- **{k}** ficou de fora: {v}" for k, v in dados["bloqueados"].items()] + ([""] if dados["bloqueados"] else [])
    o += ["## O que foi criado", "", "| Tabela do modelo | Linhas | Nome no SQL |", "|---|---:|---|"] + [f"| {t} | {n(x['linhas'])} | `{onde[t][0]}` |" for t, x in motor.tabelas().items()]
    if so_aqui:
        o += ["", "## Só funciona aqui", "", f"{len(so_aqui)} visuais têm número nesta pasta e continuam pendentes na entrega, porque a origem deles ainda não está no Databricks:", ""] + [f"- {x}" for x in so_aqui]
    o += ["", "## O que pedir a quem tem o dado", "", "Para trocar o fictício pelo real, cada tabela precisa destas colunas. Com a tabela no Databricks, escreva em `decisoes.yml` (`fontes`) o `SELECT` que entrega as colunas com estes nomes e rode `tudo` de novo.", "",
          "| Tabela | Coluna | Tipo | Usada no relatório | Papel |", "|---|---|---|---|---|"]
    o += [f"| {' | '.join(x)} |" for x in pedir(inv, motor)]
    o += ["", "## Comparar com o Power BI sem a origem", "", "Os arquivos de `csv/` têm as mesmas linhas. No Power BI Desktop, numa cópia do relatório, troque a origem de cada tabela pelo CSV de mesmo nome e atualize. "
          "Os dois relatórios passam a ler o mesmo dado: anote os valores do Power BI em `CONFERENCIA.csv` e rode `migrar.py conferir <apelido> --ficticio`. Isso confere a tradução das fórmulas. Não confere o dado."]
    return "\n".join(o) + "\n"


def notebook(motor: Motor, nome) -> str:
    """Notebook do Databricks que cria as mesmas tabelas em volume grande, com o dbldatagen. Só é gerado: quem roda é a pessoa."""
    ts = {Q.apelido(t): {"linhas": x["linhas"], "fato": x["fato"], "colunas": [[c, tipo.lower(), e] for c, tipo, e in x["colunas"]]} for t, x in motor.tabelas().items()}
    corpo = json.dumps(ts, ensure_ascii=False, indent=1).replace("\\", "\\\\").replace("'''", "\\'\\'\\'")
    return f"""# Databricks notebook source
# GERADO por powerbi_migracao/ficticio.py: não edite, gere de novo.
# Dados FICTÍCIOS do relatório "{nome.replace(chr(34), "'").replace(chr(10), ' ')}", em volume grande. Usa a cota do workspace: rode só com o sim do dono.
# MAGIC %pip install dbldatagen==0.4.0.post1

# COMMAND ----------

import json

import dbldatagen as dg

dbutils.widgets.text("destino", "", "catalogo.schema só para dado fictício")
dbutils.widgets.text("linhas", "1000000", "linhas nas tabelas de fato")
destino, linhas = dbutils.widgets.get("destino").strip(), int(dbutils.widgets.get("linhas"))
assert destino.count(".") == 1, "informe catalogo.schema"

TABELAS = json.loads('''{corpo}''')

# COMMAND ----------

for nome, t in TABELAS.items():
    n = linhas if t["fato"] else t["linhas"]
    g = dg.DataGenerator(spark, name=nome, rows=n, partitions=max(1, min(64, n // 250000)), seedColumnName="_linha")
    for coluna, tipo, conta in t["colunas"]:
        g = g.withColumn(coluna, tipo, expr=conta)
    alvo = f"{{destino}}.{{nome}}"
    g.build().write.format("delta").option("delta.columnMapping.mode", "name").mode("errorifexists").saveAsTable(alvo)
    spark.sql(f"COMMENT ON TABLE {{alvo}} IS 'DADOS FICTÍCIOS, gerados do modelo do Power BI. Não use para decidir.'")
    print(alvo, n)
"""


def sem_valor(linhas, chaves: int) -> bool:
    """Consulta sem nada para mostrar. Uma tabela só de categorias não tem coluna de valor, e nem por isso está vazia."""
    return not linhas or len(linhas[0]) > chaves and all(x is None for ln in linhas for x in ln[chaves:])


def rodar(pasta: pathlib.Path, inv: dict, decisoes=None, hoje=None, linhas=LINHAS, volumes=(), destino=None) -> dict:
    """Gera tudo em <pasta>/ficticio/, separado da entrega de verdade."""
    import migrar as M
    if not inv["modelo"]["tabelas"]:
        raise SystemExit("este arquivo não traz o modelo, só os visuais: sem tabelas e fórmulas não dá para inventar o dado. Passe também o modelo (--modelo)")
    if not 100 <= linhas <= MAX_VOLUME or any(not 100 <= v <= MAX_VOLUME for v in volumes):
        raise SystemExit(f"use de 100 a {MAX_VOLUME} linhas")
    if destino and not re.fullmatch(r"[A-Za-z_]\w*\.[A-Za-z_]\w*", destino):
        raise SystemExit("--destino é catalogo.schema")
    hoje, alvo = hoje or dt.date.today(), pasta / "ficticio"
    csv_antes = (alvo / "CONFERENCIA.csv").read_bytes() if (alvo / "CONFERENCIA.csv").exists() else None
    shutil.rmtree(alvo, ignore_errors=True)
    inv = S.aplicar(inv, S.ler(pasta))
    dec = {k: v for k, v in (decisoes or {}).items() if k not in ("fontes", "aceites")}
    falso, onde, trocadas = apontar(inv, destino)
    motor = Motor(falso, hoje, linhas)
    plano, real = Q.Plano(falso, dec).dic(), Q.Plano(inv, decisoes).dic()
    plano["nome"] = f"{plano['nome']} · DADOS FICTÍCIOS"
    sqls = ctas(motor, onde)
    con = banco(sqls)
    M.grava(alvo / "plano.json", json.dumps(plano, ensure_ascii=False, indent=1) + "\n")
    if csv_antes:
        (alvo / "CONFERENCIA.csv").write_bytes(csv_antes)
    dados = M.consultar(alvo, executor(con), ficticio=True)
    pend = lambda p: {f"{f['pagina']}/{f['visual']}" for f in p["fidelidade"] if f["estado"] == Q.PENDENTE}        # noqa: E731
    so_aqui = sorted(pend(real) - pend(plano))
    for t, x in motor.tabelas().items():
        obj, fis = onde[t]
        f = alvo / "csv" / f"{Q.apelido(t)}.csv"
        f.parent.mkdir(parents=True, exist_ok=True)
        cols = ", ".join(f"{X.q(fis[c])} AS {X.q(c)}" for c, *_ in x["colunas"]).replace("`", '"')
        con.execute(f"COPY (SELECT {cols} FROM {'.'.join(X.q(p) for p in obj.split('.')).replace('`', chr(34))}) TO '{str(f).replace(chr(39), chr(39) * 2)}' (HEADER)")
    con.close()
    M.grava(alvo / "dados.sql", "-- Dados fictícios. As mesmas tabelas, em Databricks SQL.\n" + ";\n\n".join(sqls.values()) + ";\n")
    M.grava(alvo / "FICTICIO.md", doc(falso, motor, onde, trocadas, dados, so_aqui, linhas))
    M.grava(alvo / "volume_databricks.py", notebook(motor, inv.get("nome") or "Relatório"))
    if destino:                                          # com as tabelas fictícias no Databricks, o painel e o app também abrem
        M.grava(alvo / "aibi" / "painel.lvdash.json", json.dumps(Q.aibi(plano)[0], ensure_ascii=False, indent=2) + "\n")
        for k, t in Q.react(plano).items():
            M.grava(alvo / "react" / k, t)
    sim = None
    if volumes:
        bons = {**plano, "datasets": {k: v for k, v in plano["datasets"].items() if k in dados["datasets"]}}
        sim = simular(motor, onde, bons, sorted(set(volumes)))
        M.grava(alvo / "SIMULACAO.md", doc_simulacao(inv.get("nome") or "Relatório", sim))
    vazias = [n for n, d in dados["datasets"].items() if sem_valor(d["linhas"], len(d["filtros"]) + plano["datasets"][n]["chaves"])]
    M.grava(alvo / "resumo.json", json.dumps({"quando": dados["gerado_em"], "consultas": len(dados["datasets"]), "fora": [f"{k}: {v}" for k, v in dados["bloqueados"].items()], "periodo": [f"{motor.ini:%d/%m/%Y}", f"{motor.hoje:%d/%m/%Y}"],
                                              "tabelas": [[t, x["linhas"]] for t, x in motor.tabelas().items()], "so_aqui": so_aqui, "pedir": pedir(falso, motor),
                                              "simulacao": sim and {"volumes": sim["volumes"], "consultas": sorted(([c["visual"], [c["ms"][v] for v in sim["volumes"]], "; ".join(c["sinais"])] for c in sim["consultas"]), key=lambda c: -c[1][-1]),
                                                                    "melhora": melhora(sim)[0], "muda": melhora(sim)[1]}}, ensure_ascii=False, indent=1) + "\n")
    return {"pasta": alvo, "tabelas": len(onde), "trocadas": trocadas, "consultas": len(dados["datasets"]), "fora": dados["bloqueados"], "vazias": vazias, "so_aqui": so_aqui, "pendentes": sorted(pend(plano)), "simulacao": sim}


def casos() -> list[tuple[str, bool]]:
    import contextlib
    import io
    import tempfile

    import homologar as H
    import leitor as L
    import migrar as M
    import testes as T
    out, hoje = [], dt.date(2026, 12, 18)
    ok = lambda n, c: out.append((n, bool(c)))               # noqa: E731

    def ler(t, vis=None):
        inv = L.ler_zip(T.arquivo(T.layout(vis or T.visuais_teste()), t))
        inv["nome"] = "Teste"
        for n, o in L.linhagem(inv["modelo"]).items():
            inv["modelo"]["tabelas"][n]["origem"] = o
        return inv
    medidas = {"Barrado": 'CALCULATE([V], Lojas[uf] = "AC")', "Custo": "SUM(Vendas[custo])", "Parte pct": "DIVIDE([Custo], [V])", "Quem": 'CALCULATE([V], FILTER(Vendas, Vendas[qtd] >= 40))'}
    t = T.tmsl(medidas)
    v0 = next(x for x in t["model"]["tables"] if x["name"] == "Vendas")
    v0["measures"] = [{**x, "formatString": "0.0%"} if x["name"] == "Parte pct" else x for x in v0["measures"]]
    fora = json.loads(json.dumps(t))
    for x in fora["model"]["tables"]:
        x["partitions"][0]["source"]["expression"] = ["let", '    F = Sql.Database("servidor", "banco"),', f'    t = F{{[Schema="dbo",Item="{x["name"]}"]}}[Data]', "in", "    t"]
    inv, sem = ler(t), ler(fora)
    falso, onde, trocadas = apontar(sem)
    m = Motor(falso, hoje, 3000)
    ok("fictício: tabela fora do Databricks ganha origem fictícia; a que já lê o Databricks fica com o nome de verdade", set(trocadas) == set(onde) and all(o.startswith("ficticio.base.") for o, _ in onde.values())
       and apontar(inv)[2] == [] and {o for o, _ in apontar(inv)[1].values()} == {"c.s.vendas", "c.s.lojas", "c.s.cal"})
    ok("fictício: o valor citado na medida existe no dado, e a data nunca passa de hoje", "AC" in m.lits[("Lojas", "uf")] and m.fim >= hoje)
    import importlib.util
    if importlib.util.find_spec("duckdb"):
        con = banco(ctas(m, onde))
        um = lambda q: prova.rodar(con, q)[1][0][0]            # noqa: E731
        V, J, C = (onde[x][0] for x in ("Vendas", "Lojas", "Cal"))
        ok("fictício: chave do cadastro sem repetição", um(f"SELECT COUNT(*) - COUNT(DISTINCT id) FROM {J}") == 0 and um(f"SELECT COUNT(*) - COUNT(DISTINCT data) FROM {C}") == 0)
        orf = um(f"SELECT COUNT(*) FROM {V} v LEFT JOIN {J} j ON v.loja = j.id WHERE j.id IS NULL")
        ok("fictício: a venda aponta para loja que existe, fora as órfãs de propósito", 0 < orf < 90)
        ok("fictício: toda data do fato está no calendário e não passa de hoje", um(f"SELECT COUNT(*) FROM {V} v LEFT JOIN {C} c ON v.data = c.data WHERE c.data IS NULL OR v.data > DATE'{hoje}'") == 0)
        ok("fictício: mês, número do mês e ano combinam com a data", um(f"SELECT COUNT(*) FROM {C} WHERE n <> month(data) OR ano <> year(data)") == 0 and um(f"SELECT COUNT(DISTINCT mes) FROM {C}") == 12 == um(f"SELECT COUNT(DISTINCT concat(mes, n)) FROM {C}"))
        ok("fictício: a parte nunca passa do todo, e o limite citado no filtro tem linha dos dois lados", m.parte.get(("Vendas", "custo")) == "valor" and um(f"SELECT COUNT(*) FROM {V} WHERE custo > valor") == 0
           and 0 < um(f"SELECT COUNT(*) FROM {V} WHERE qtd >= 40") < 3000)
        ok("fictício: rodar de novo dá o mesmo dado", prova.rodar(con, f"SELECT SUM(valor), SUM(loja) FROM {V}")[1] == prova.rodar(banco(ctas(Motor(falso, hoje, 3000), onde)), f"SELECT SUM(valor), SUM(loja) FROM {V}")[1])
        ok("fictício: _mesmas aceita ordem trocada e recusa valor trocado", _mesmas([(1, "a"), (2, "b")], [(2, "b"), (1, "a")]) and not _mesmas([(1, "a")], [(1.1, "a")]) and not _mesmas([(1,)], []))
        con.close()
        antes = M.SAIDA
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            M.SAIDA = pathlib.Path(tmp)
            try:
                p = M.SAIDA / "x"
                M.grava(p / "inventario.json", json.dumps(sem, default=str))
                M.gerar(sem, p)
                r = rodar(p, sem, hoje=hoje, linhas=2000, volumes=(1000, 4000))
                pg = (p / "ficticio" / "html" / "relatorio.html").read_text(encoding="utf-8")
                ok("fictício: sem acesso à origem, as consultas rodam, o HTML diz que o dado é fictício, e a pendência real continua", r["consultas"] > 5 and not r["fora"] and "Dados fictícios" in pg and "DADOS FICTÍCIOS" in pg
                   and r["so_aqui"] and "não do Databricks" in (p / "PENDENCIAS.md").read_text(encoding="utf-8"))
                ok("fictício: nada vaza para a entrega", not (p / "dados.json").exists() and not (p / "tempos.json").exists() and not (p / "ficticio" / "tempos.json").exists() and not (p / "ficticio" / "eventos.jsonl").exists() and json.loads((p / "ficticio" / "dados.json").read_text())["ficticio"])
                ag = [c for g in r["simulacao"]["agregadas"] for c in g["consultas"]]
                ok("fictício: a tabela agregada só é indicada onde o resultado é o mesmo", any(c["igual"] for c in ag) and any(not c["igual"] for c in ag) and "Não use a tabela agregada" in (p / "ficticio" / "SIMULACAO.md").read_text(encoding="utf-8"))
                ok("fictício: a simulação conta cada tabela uma vez só", all(c["de"] == 4000 * len(g["tabelas"]) and c["para"] <= c["de"] for g in r["simulacao"]["agregadas"] for c in g["consultas"]))
                ok("fictício: o notebook de volume compila e exige o destino", compile((p / "ficticio" / "volume_databricks.py").read_text(encoding="utf-8"), "nb", "exec") and "informe catalogo.schema" in (p / "ficticio" / "volume_databricks.py").read_text(encoding="utf-8"))

                def para(f, *a, **k):
                    try:
                        f(*a, **k)
                    except SystemExit as e:
                        return str(e)
                    return ""
                (p / "dados.json").write_text((p / "ficticio" / "dados.json").read_text(encoding="utf-8"), encoding="utf-8")
                ok("fictício: dado inventado não homologa, nem copiado para a pasta da entrega", "não homologa" in para(H.homologar, p, [], []))
                (p / "dados.json").unlink()
                ok("fictício: sem modelo, volume absurdo ou destino inválido, para com a explicação", "não traz o modelo" in para(rodar, p, {**sem, "modelo": L.modelo_vazio()}) and para(rodar, p, sem, linhas=10**9) and "catalogo.schema" in para(rodar, p, sem, destino="x.y; DROP"))
                ok("fictício: o comando sai com 0 e o conferir à mão compara só as fórmulas", M.main(["ficticio", "x", "--linhas", "2.000"]) == 0 and "--ficticio" in M.__doc__ and M.main(["conferir", "x", "--ficticio"]) == 1)
                M.reescopo(p, "executivo")
                ok("escopo: trocar a escolha apaga os números da escolha anterior e vale no comando", not (p / "ficticio").exists() and json.loads((p / "plano.json").read_text(encoding="utf-8"))["paginas"][0]["titulo"] == "Vendas" and para(M.reescopo, p, "nada"))
            finally:
                M.SAIDA = antes
    return out


def testar() -> int:
    cs = casos()
    for n, c in cs:
        print(f"{'ok   ' if c else 'FALHA'} {n}")
    ruins = sum(not c for _, c in cs)
    print(f"{len(cs) - ruins} de {len(cs)} testes dos dados fictícios passaram")
    return 1 if ruins else 0


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    sys.exit(testar() if sys.argv[1:] == ["testar"] else (print("uso: ficticio.py testar (o comando é `migrar.py ficticio <apelido>`)") or 2))

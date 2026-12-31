"""Traduz DAX para SQL do Databricks respeitando o contexto de filtro de cada visual. Sem modelo de linguagem: o que o
tradutor não sabe fazer vira NaoTraduz, com o motivo, e vai para a lista do agente. Nunca devolve um SQL "parecido".

Como funciona: cada visual vira uma tabela de linhas possíveis (c0, as categorias do gráfico). Cada agregação do DAX vira
uma etapa que junta essas linhas com a tabela de fatos, pelos filtros que valem naquele ponto da fórmula. CALCULATE,
ALL, REMOVEFILTERS e as funções de data só mudam essa lista de filtros, como no Power BI.
"""
from __future__ import annotations

import contextlib
import re
from typing import NamedTuple


class NaoTraduz(Exception):
    """A fórmula tem algo que o tradutor não cobre. O texto diz o quê."""


# ---------- leitura da fórmula ----------

TOKEN = re.compile(r"""\s+|//[^\n]*|--[^\n]*|/\*.*?\*/
 |(?P<num>\d+(?:\.\d+)?(?:[eE][+-]?\d+)?|\.\d+)
 |(?P<txt>"(?:[^"]|"")*")
 |(?P<tab>'(?:[^']|'')*')
 |(?P<col>\[(?:[^\]]|\]\])*\])
 |(?P<nome>[^\W\d][\w.]*)
 |(?P<op><>|<=|>=|==|&&|\|\||[-+*/^&=<>(),{};])""", re.X | re.S)


def fichas(s: str) -> list[tuple[str, str]]:
    out, i = [], 0
    while i < len(s):
        m = TOKEN.match(s, i)
        if not m:
            raise NaoTraduz(f"símbolo não reconhecido: {s[i:i + 12]!r}")
        if m.lastgroup:
            out.append((m.lastgroup, m.group(m.lastgroup)))
        i = m.end()
    return out


PRECED = [("||", "OR"), ("&&", "AND"), ("=", "==", "<>", "<", ">", "<=", ">=", "IN"), ("&",), ("+", "-"), ("*", "/"), ("^",)]


class Leitor:
    """Fórmula DAX → árvore: ("num", v) ("txt", v) ("col", tabela|None, nome) ("tab", nome) ("fn", NOME, args) ("op", op, a, b)
    ("neg", a) ("not", a) ("lista", itens) ("var", [(nome, expr)], retorno) ("nome", n)"""

    def __init__(self, s):
        self.t, self.i = fichas(s), 0

    def olha(self, k=0):
        return self.t[self.i + k] if self.i + k < len(self.t) else ("fim", "")

    def pega(self, v=None):
        t = self.olha()
        if v and t[1].upper() != v:
            raise NaoTraduz(f"esperava {v} e veio {t[1] or 'o fim da fórmula'}")
        self.i += 1
        return t

    def tudo(self):
        e = self.expr()
        if self.olha()[0] != "fim":
            raise NaoTraduz(f"sobrou texto na fórmula a partir de {self.olha()[1]!r}")
        return e

    def expr(self):
        if self.olha() [0] == "nome" and self.olha()[1].upper() == "VAR":
            vs = []
            while self.olha()[1].upper() == "VAR" and self.olha()[0] == "nome":
                self.pega()
                n = self.pega()[1]
                self.pega("=")
                vs.append((n.upper(), self.expr()))
            self.pega("RETURN")
            return ("var", vs, self.expr())
        return self.nivel(0)

    def nivel(self, p):
        if p == len(PRECED):
            return self.unario()
        a = self.nivel(p + 1)
        while self.olha()[0] in ("op", "nome") and self.olha()[1].upper() in PRECED[p]:
            op = self.pega()[1].upper()
            b = self.nivel(p + 1)
            a = ("op", {"==": "=", "AND": "&&", "OR": "||"}.get(op, op), a, b)
        return a

    def unario(self):
        k, v = self.olha()
        if v == "-" and k == "op":
            self.pega()
            return ("neg", self.nivel(6))
        if v == "+" and k == "op":
            self.pega()
            return self.unario()
        if k == "nome" and v.upper() == "NOT":
            self.pega()
            return ("not", self.nivel(2))
        return self.primario()

    def args(self, fim=")"):
        out = []
        while self.olha()[1] != fim:
            out.append(("vazio",) if self.olha()[1] in (",", ";") else self.expr())
            if self.olha()[1] in (",", ";"):
                self.pega()
            elif self.olha()[1] != fim:
                raise NaoTraduz(f"esperava vírgula ou {fim} e veio {self.olha()[1] or 'o fim da fórmula'}")
        self.pega()
        return out

    def primario(self):
        k, v = self.pega()
        if k == "num":
            return ("num", v)
        if k == "txt":
            return ("txt", v[1:-1].replace('""', '"'))
        if k == "col":
            return ("col", None, v[1:-1].replace("]]", "]"))
        if k in ("tab", "nome"):
            n = v[1:-1].replace("''", "'") if k == "tab" else v
            if self.olha()[0] == "col":
                return ("col", n, self.pega()[1][1:-1].replace("]]", "]"))
            if k == "nome" and self.olha()[1] == "(":
                self.pega()
                return ("fn", v.upper(), self.args())
            return ("tab", n) if k == "tab" else ("nome", n)
        if v == "(":
            e = self.expr()
            if self.olha()[1] == ",":
                raise NaoTraduz("tupla de valores")
            self.pega(")")
            return e
        if v == "{":
            return ("lista", self.args("}"))
        raise NaoTraduz(f"não esperava {v or 'o fim da fórmula'}")


def ler(s: str):
    return Leitor(s).tudo()


# ---------- SQL ----------

def q(n: str) -> str:
    return "`" + n.replace("`", "``") + "`"


def lit(v) -> str:
    if v is None:
        return "NULL"
    if isinstance(v, bool):
        return "TRUE" if v else "FALSE"
    if isinstance(v, dict):
        return f"TIMESTAMP'{v['data']} {v['hora']}'" if v.get("hora") else f"DATE'{v['data']}'"
    if isinstance(v, (int, float)):
        return repr(v)
    return "'" + str(v).replace("\\", "\\\\").replace("'", "\\'" if "\\" in str(v) else "''") + "'"


def ficha(t, c):
    return f"⟦{t}¦{c}⟧"


FICHA = re.compile(r"⟦([^¦]+)¦([^⟧]+)⟧")


class V(NamedTuple):
    sql: str
    tipo: str = "?"          # num · txt · data · bool · ?


class Adia(NamedTuple):
    """Variável que não é um valor: guarda a expressão, com o contexto de onde foi escrita, para quem souber usar a tabela."""
    erro: Exception
    expr: tuple
    ctx: tuple
    var: dict
    ligacoes: tuple = ()     # relações trocadas por USERELATIONSHIP no ponto em que a variável foi escrita


class F(NamedTuple):
    """Um filtro do contexto."""
    tabela: str
    colunas: frozenset
    sql: str
    de: str = "filtro"       # grupo (categoria do visual) ou filtro (página, visual, segmentação)
    livre: str | None = None  # na escolha da tela: a condição de estar em "Todos", que é o mesmo que não ter filtro
    lista: tuple | None = None  # filtro que é uma lista de valores calculada antes: (SQL com a coluna chave_, colunas de s que ela traz)


class Valores(NamedTuple):
    """Tabela feita dos valores de uma ou mais colunas, com o que a fórmula acrescenta ou filtra em cada valor."""
    cols: tuple              # ((tabela, coluna), …), todas da mesma tabela
    ctx: tuple               # filtros que decidem quais valores aparecem
    passos: tuple = ()       # (nome da coluna nova ou None para filtro, expressão, contexto, variáveis)
    branco: bool = True      # VALUES mostra a linha em branco do fato sem cadastro; a tabela inteira, não
    inteira: str | None = None  # a tabela, quando se percorrem as linhas dela pela chave


class Linha(NamedTuple):
    """Contexto de linha sobre Valores: a medida chamada aqui é filtrada pelo valor da linha."""
    cols: dict               # (tabela, coluna) → V
    novas: dict              # nome da coluna nova → V
    filtros: tuple
    tabela: str | None = None  # quando a linha é de uma tabela inteira


TIPO = {"string": "txt", "int64": "num", "double": "num", "decimal": "num", "dateTime": "data", "boolean": "bool"}
NIVEIS = {"year": "ano", "ano": "ano", "quarter": "tri", "trimestre": "tri", "month": "mes", "mês": "mes", "mes": "mes", "day": "dia", "dia": "dia"}
MESES = {"pt": "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split(),
         "en": "January February March April May June July August September October November December".split()}
AGREGA = {"SUM": "SUM", "MIN": "MIN", "MAX": "MAX", "AVERAGE": "AVG", "COUNT": "COUNT", "COUNTA": "COUNT", "DISTINCTCOUNT": "DISTINCT", "DISTINCTCOUNTNOBLANK": "DISTINCTNB"}
SEM_ERRO = {"DIVIDE", "COUNTROWS", "COUNTBLANK", "CALCULATE", "FILTER", "ALL", "ALLSELECTED", "ALLEXCEPT", "REMOVEFILTERS", "KEEPFILTERS", "VALUES", "DISTINCT", "SUMX", "MINX", "MAXX", "AVERAGEX", "COUNTX", "IF",
            "COALESCE", "BLANK", "ISBLANK", "ABS", "ROUND", "INT", "TRUE", "FALSE", "AND", "OR", "NOT", "SAMEPERIODLASTYEAR", "DATEADD", "DATESYTD", "DATESMTD", "DATESQTD", "TOTALYTD", "TOTALMTD", "TOTALQTD", "PREVIOUSMONTH", "PREVIOUSYEAR", "TODAY"}
TABELAS = {"VALUES", "DISTINCT", "FILTER", "ADDCOLUMNS", "SUMMARIZE", "CALCULATETABLE", "ALL", "ALLSELECTED"}      # devolvem tabela: numa variável, só se calculam no uso
NA_CONDICAO = {"YEAR", "MONTH", "DAY", "QUARTER", "ISBLANK", "LEFT", "RIGHT", "UPPER", "LOWER", "NOT", "AND", "OR", "TRIM", "INT", "ABS", "ROUND", "LEN", "MID", "DATEDIFF", "CONTAINSSTRING", "COALESCE"}
ITERA = {"SUMX": "SUM", "AVERAGEX": "AVG", "MINX": "MIN", "MAXX": "MAX", "COUNTX": "COUNT"}
DATAS = {"DATEADD", "DATESYTD", "DATESMTD", "DATESQTD", "SAMEPERIODLASTYEAR", "PREVIOUSMONTH", "PREVIOUSYEAR", "PREVIOUSDAY", "PARALLELPERIOD", "DATESBETWEEN", "DATESINPERIOD"}


class Tradutor:
    """Traduz um conjunto de medidas num mesmo contexto (um visual)."""

    def __init__(self, modelo: dict, fontes: dict | None = None):
        self.m, self.fontes = modelo, fontes or {}
        self.etapas, self.cols, self.memo = [], [], {}     # etapas c1…cn; colunas de s
        self.topo, self.base = 0, []                       # a etapa de onde se lê agora; as colunas que dizem de que linha se trata
        self.ligacoes: tuple = ()                          # relações trocadas por USERELATIONSHIP
        self.usadas: dict[str, set] = {}                   # tabela → colunas físicas usadas
        self.trazidas: dict[tuple, tuple] = {}             # (tabela, coluna calculada) → (agregação, relação, coluna da outra tabela)
        self.pilha: list[str] = []
        self.medidas = {}
        for t, x in modelo["tabelas"].items():
            for n in x["medidas"]:
                self.medidas.setdefault(n.lower(), (t, n))
        self._relaciona([r for r in modelo["relacoes"] if r["ativa"]])
        self.alvo_data = {tuple(r["para"]) for r in modelo["relacoes"] if self._tipo(*r["para"]) == "data"}

    # --- modelo

    def _relaciona(self, relacoes):
        self.ativas, self.liga = relacoes, {}
        for r in relacoes:
            self.liga.setdefault(r["de"][0], []).append(r)
        # O filtro nos dois sentidos também vai do fato para o cadastro. Esse lado é lido como muitos para muitos: vale a lista das chaves que sobram.
        self.volta = {t: rs for t in self.m["tabelas"] if (rs := [{**r, "de": r["para"], "para": r["de"], "muitos_para_muitos": True} for r in relacoes
                                                                 if r["dois_lados"] and r["para"][0] == t])}

    @contextlib.contextmanager
    def _ligado(self, pares):
        """USERELATIONSHIP: enquanto a expressão é lida, a relação pedida vale no lugar da que liga as mesmas duas tabelas."""
        antes = self.ativas, self.ligacoes
        try:
            for a, b in pares:
                r = next((r for r in self.m["relacoes"] if {tuple(r["de"]), tuple(r["para"])} == {a, b}), None)
                if r is None:
                    raise NaoTraduz(f"USERELATIONSHIP sem relação no modelo entre {a[0]}[{a[1]}] e {b[0]}[{b[1]}]")
                resto = [x for x in self.ativas if {x["de"][0], x["para"][0]} != {a[0], b[0]}]
                self._relaciona(resto)
                if self.ida(r["de"][0], r["para"][0]) is not None:
                    raise NaoTraduz(f"USERELATIONSHIP com outro caminho ativo entre {a[0]} e {b[0]}")
                self._relaciona(resto + [r])
                self.ligacoes = tuple(sorted({*self.ligacoes, (tuple(r["de"]), tuple(r["para"]))}))
            yield
        finally:
            self._relaciona(antes[0])
            self.ligacoes = antes[1]

    def _ensaia(self, f):
        """Tenta um jeito de ler; se não der, desfaz as etapas que ele deixou e devolve o erro para quem chamou."""
        antes = len(self.etapas), list(self.cols), dict(self.memo), self.topo, list(self.base), {k: set(v) for k, v in self.usadas.items()}, list(self.pilha)
        try:
            return f()
        except NaoTraduz:
            n, self.cols, self.memo, self.topo, self.base, self.usadas, self.pilha = antes
            del self.etapas[n:]
            raise

    def _col(self, t, c):
        x = self.m["tabelas"].get(t) or next((v for k, v in self.m["tabelas"].items() if k.lower() == (t or "").lower()), None)
        return x["colunas"].get(c) or next((v for k, v in x["colunas"].items() if k.lower() == c.lower()), None) if x else None

    def _certo(self, t, c=None):
        """Nome como está no modelo (o DAX não diferencia maiúsculas)."""
        tt = next((k for k in self.m["tabelas"] if k.lower() == (t or "").lower()), None)
        if tt is None:
            raise NaoTraduz(f"a tabela {t} não existe no modelo")
        if c is None:
            return tt
        cc = next((k for k in self.m["tabelas"][tt]["colunas"] if k.lower() == c.lower()), None)
        if cc is None:
            raise NaoTraduz(f"a coluna {t}[{c}] não existe no modelo")
        return tt, cc

    def _tipo(self, t, c):
        x = self._col(t, c)
        return TIPO.get((x or {}).get("tipo") or "", "?")

    def caminho(self, de: str, ate: str):
        """Por onde o filtro de `ate` chega a `de`: primeiro pelas relações de sempre, como no Power BI; sem elas, pelas que filtram nos
        dois sentidos. None: o filtro não chega, e o Power BI também o ignora."""
        cam = self.ida(de, ate)
        if cam is not None or not self.volta:
            return cam
        achados = []

        def anda(t, feito, visto):
            for r in self.liga.get(t, []) + self.volta.get(t, []):
                p = r["para"][0]
                if p == ate:
                    achados.append(feito + [r])
                elif p not in visto:
                    anda(p, feito + [r], visto | {p})
        anda(de, [], {de})
        if len(achados) > 1:
            raise NaoTraduz(f"filtro nos dois sentidos com mais de um caminho entre {ate} e {de}")
        if achados and any(r.get("um_para_um") for r in achados[0]):
            raise NaoTraduz(f"filtro nos dois sentidos numa relação de um para um, entre {ate} e {de}")
        return achados[0] if achados else None

    def ida(self, de: str, ate: str):
        """Relações ativas do lado muitos para o lado um, de `de` até `ate`. None se não chega."""
        if de == ate:
            return []
        fila, visto = [(de, [])], {de}
        while fila:
            t, cam = fila.pop(0)
            for r in self.liga.get(t, []):
                p = r["para"][0]
                if p in visto:
                    continue
                if p == ate:
                    return cam + [r]
                visto.add(p)
                fila.append((p, cam + [r]))
        return None

    def expandida(self, t):
        """A tabela e as que ela alcança sem passar por muitos para muitos: no Power BI, ALL(fato) não limpa o filtro de quem está depois dessa relação."""
        return {x for x in self.m["tabelas"] if (c := self.ida(t, x)) is not None and not any(r["muitos_para_muitos"] for r in c)}

    @staticmethod
    def _citadas(textos) -> set:
        return set(re.findall(r"\bs\.(\w+)", re.sub(r"'(?:[^'\\]|\\.|'')*'", "''", " ".join(textos))))

    def ponte(self, r, filtros: dict) -> tuple[str, list[str]]:
        """Relação muitos para muitos: as chaves do cadastro que passam em todos os filtros dele, cada uma uma vez só, para o
        cadastro com chave repetida não somar o fato de novo. `filtros`: {sql: F}. Com tudo em Todos, valem todas as chaves do
        fato, até a que não tem cadastro. → (SQL com a coluna chave_, colunas de s que os filtros citam)"""
        d = r["para"][0]
        tabs, juncoes = {d: "d0"}, []

        def resolve(sql):
            def troca(m):
                t, c = m.groups()
                for x in self.caminho(d, t) or []:
                    p = x["para"][0]
                    if p not in tabs:
                        if x["muitos_para_muitos"]:
                            raise NaoTraduz(f"coluna lida através de uma relação muitos para muitos ou nos dois sentidos, até {p}")
                        tabs[p] = f"d{len(tabs)}"
                        juncoes.append(f"LEFT JOIN {self.cte(p)} {tabs[p]} ON {self._texto(x, self.fisica(x['de'][0], x['de'][1], tabs, resolve))} = {self._texto(x, self.fisica(p, x['para'][1], tabs, resolve))}")
                if t not in tabs:
                    raise NaoTraduz(f"{t}[{c}] não é alcançada a partir de {d}")
                return self.fisica(t, c, tabs, resolve)
            return FICHA.sub(troca, sql)
        chave, conds, listas, dentro = self._texto(r, resolve(ficha(*r["para"]))), [], [], {}
        for f in filtros.values():
            outra = next((x for x in self.caminho(d, f.tabela) or [] if x["muitos_para_muitos"]), None)
            if outra:                                    # mais uma relação assim no caminho: a lista de chaves dela filtra este cadastro
                dentro.setdefault((*outra["de"], *outra["para"]), (outra, {}))[1][f.sql] = f
            elif f.lista:
                listas.append((*f.lista, resolve(ficha(f.tabela, min(f.colunas)))))
            else:
                conds.append(resolve(f.sql))
        listas += [(*self.ponte(x, fs), self._texto(x, resolve(ficha(*x["de"])))) for x, fs in dentro.values()]
        for i, (sql, cols, alvo) in enumerate(listas):
            juncoes.append(f"JOIN ({sql}) e{i} ON e{i}.chave_ IS NOT DISTINCT FROM {alvo}")
            conds += [f"(e{i}.{c} IS NOT DISTINCT FROM s.{c})" for c in cols]
        sqls = {f.sql: f.livre for f in filtros.values()}
        citadas = self._citadas(conds + [x for x in sqls.values() if x])
        cols = [c for c in self.cols if c in citadas]
        de = f"(SELECT DISTINCT {', '.join(f's.{c}' for c in cols)} FROM c{self.topo} s) s CROSS JOIN " if cols else ""
        sai = "".join(f"s.{c} AS {c}, " for c in cols)
        sql = f"SELECT DISTINCT {sai}{chave} AS chave_ FROM {de}{self.cte(d)} d0{''.join(' ' + j for j in juncoes)} WHERE {' AND '.join([f'{chave} IS NOT NULL'] + conds)}"
        if all(sqls.values()):
            t, c = r["de"]

            def na_tabela(x):
                def troca(m):
                    if m.group(1) != t:
                        raise NaoTraduz(f"relação muitos para muitos por uma coluna calculada de {t} que lê outra tabela")
                    return self.fisica(*m.groups(), {t: "d0"}, na_tabela)
                return FICHA.sub(troca, x)
            livre = " AND ".join(filter(None, sqls.values()))
            sql += (f" UNION SELECT {sai}{self._texto(r, na_tabela(ficha(t, c)))} FROM {de}{self.cte(t)} d0 WHERE {livre}"
                    f" UNION SELECT {sai}NULL FROM {de or '(SELECT 1 AS um) u'}{'(SELECT 1 AS um) u' if de else ''} WHERE {livre}")
        return sql, cols

    # --- agregação: uma etapa

    def agrega(self, func: str, tabela: str, valor: str, ctx: tuple, tipo="num") -> V:
        """valor: expressão de linha com fichas ⟦T¦c⟧ da tabela (ou das que ela alcança)."""
        vale = [f for f in ctx if self.caminho(tabela, f.tabela) is not None]
        chave = (func, tabela, valor, self.ligacoes, tuple(sorted(set(f.sql for f in vale))))
        if chave in self.memo:
            return V(f"s.{self.memo[chave]}", tipo)
        dentro, base, conds, (v,) = self._fatia(tabela, vale, [valor])
        parc = {"SUM": f"SUM({v}) AS v", "MIN": f"MIN({v}) AS v", "MAX": f"MAX({v}) AS v", "COUNT": f"COUNT({v}) AS v",
                "AVG": f"SUM({v}) AS v, COUNT({v}) AS n", "DISTINCT": f"{v} AS v, 1 AS u", "DISTINCTNB": f"{v} AS v"}[func]
        fim = {"SUM": "SUM(j.v)", "MIN": "MIN(j.v)", "MAX": "MAX(j.v)", "COUNT": "NULLIF(SUM(j.v), 0)",
               "AVG": "CAST(SUM(j.v) AS DOUBLE) / NULLIF(SUM(j.n), 0)", "DISTINCTNB": "NULLIF(COUNT(DISTINCT j.v), 0)",
               "DISTINCT": "NULLIF(COUNT(DISTINCT j.v) + COALESCE(MAX(CASE WHEN j.u = 1 AND j.v IS NULL THEN 1 END), 0), 0)"}[func]
        n = self._etapa(fim, f"SELECT {', '.join(dentro + [parc])}\n      FROM {base}\n      GROUP BY ALL", conds)
        self.memo[chave] = n
        return V(f"s.{n}", tipo)

    def _etapa(self, fim, sub, conds) -> str:
        """Acrescenta a cada linha de agora um número que vem de `sub`. → o nome da coluna"""
        n = f"x{len(self.etapas) + 1}"
        s = ", ".join(f"s.{c}" for c in self.cols)
        self.etapas.append(f"SELECT {s}, {fim} AS {n}\n  FROM c{self.topo} s LEFT JOIN (\n      {sub}) j\n    ON {' AND '.join(conds) or 'TRUE'}\n  GROUP BY ALL")
        self.topo = len(self.etapas)
        self.cols.append(n)
        return n

    def _fatia(self, tabela, vale, valores) -> tuple[list, str, list, list]:
        """As linhas da tabela com os filtros: (colunas que os filtros usam, FROM, condições entre j e s, valores já em SQL)."""
        nomes, tabs, juncoes = {}, {tabela: "t0"}, []

        def apelido(t):
            for r in self.caminho(tabela, t) or []:
                p = r["para"][0]
                if p not in tabs:
                    if r["muitos_para_muitos"]:
                        raise NaoTraduz(f"relação muitos para muitos entre {r['de'][0]} e {p}")
                    tabs[p] = f"t{len(tabs)}"
                    juncoes.append(f"LEFT JOIN {self.cte(p)} {tabs[p]} ON {self._texto(r, self.fisica(r['de'][0], r['de'][1], tabs))} = {self._texto(r, self.fisica(p, r['para'][1], tabs))}")
            return tabs[t]

        def resolve(sql):
            def troca(m):
                t, c = m.groups()
                if self.caminho(tabela, t) is None:
                    raise NaoTraduz(f"{t}[{c}] não é alcançada a partir de {tabela}")
                apelido(t)
                return self.fisica(t, c, tabs, resolve)
            return FICHA.sub(troca, sql)

        conds, diretas, pontes, prontas = [], {}, {}, {}
        for f in vale:                                  # o filtro que passa por muitos para muitos vira uma lista de chaves do cadastro
            r = next((r for r in self.caminho(tabela, f.tabela) if r["muitos_para_muitos"]), None)
            if r:
                pontes.setdefault((*r["de"], *r["para"]), (r, {}))[1][f.sql] = f
            elif f.lista:
                prontas[f.sql] = f
            else:
                diretas[f.sql] = None
        for sql in diretas:
            def fora(m):
                return "j." + nomes.setdefault(m.groups(), f"k{len(nomes)}")
            conds.append(FICHA.sub(fora, sql))
        dentro = [f"{resolve(ficha(*k))} AS {n}" for k, n in nomes.items()]
        listas = []
        chaves = [(*self.ponte(r, fs), self._texto(r, resolve(ficha(*r["de"])))) for r, fs in pontes.values()] + [(*f.lista, resolve(ficha(f.tabela, min(f.colunas)))) for f in prontas.values()]
        for i, (sql, cols, alvo) in enumerate(chaves):
            listas.append(f"JOIN ({sql}) b{i} ON b{i}.chave_ IS NOT DISTINCT FROM {alvo}")
            dentro += [f"b{i}.{c} AS b{i}_{c}" for c in cols]
            conds += [f"(j.b{i}_{c} IS NOT DISTINCT FROM s.{c})" for c in cols]
        vs = [resolve(x) for x in valores]
        return dentro, f"{self.cte(tabela)} t0" + "".join(f"\n      {j}" for j in juncoes + listas), conds, vs

    # --- tabelas feitas de valores: VALUES, ADDCOLUMNS, FILTER com medida, TREATAS

    def valores(self, e, ctx, var) -> Valores | None:
        """A expressão como Valores, ou None se ela não é uma tabela que se percorre valor a valor."""
        if e[0] in ("tab", "nome"):
            x = var.get(e[1].upper()) if e[0] == "nome" else None
            if isinstance(x, Adia):
                if x.ligacoes != self.ligacoes:
                    raise NaoTraduz(f"a tabela {e[1]} foi guardada com outra relação ativa")
                return self.valores(x.expr, x.ctx, x.var)
            if x is not None:
                return None
            t = self._certo(e[1])
            k = next((c for c, x in self.m["tabelas"][t]["colunas"].items() if x["chave"]), None) or next((r["para"][1] for r in self.m["relacoes"] if r["para"][0] == t and not r["muitos_para_muitos"]), None)
            k = k or (self.m["tabelas"][t].get("origem") or {}).get("chave")
            return Valores(((t, k),), ctx, (), False, t) if k else None      # com chave, percorrer as linhas é percorrer as chaves
        if e[0] != "fn" or not e[2]:
            return None
        n, a = e[1], e[2]
        if n in ("VALUES", "DISTINCT", "ALL", "ALLSELECTED") and a[0][0] == "col" and a[0][1]:
            cs = tuple(self._certo(*x[1:]) for x in a if x[0] == "col")
            if len(cs) != len(a) or len({t for t, _ in cs}) != 1:
                raise NaoTraduz(f"{n} com colunas de tabelas diferentes")
            return Valores(cs, self._limpa(ctx, e) if n.startswith("ALL") else ctx, (), n != "DISTINCT")
        if n in ("ALL", "ALLSELECTED") and len(a) == 1 and a[0][0] in ("tab", "nome") and a[0][1].upper() not in var:
            v = self.valores(a[0], ctx, var)
            return v and v._replace(ctx=self._limpa(ctx, e))
        if n == "SUMMARIZE" and len(a) > 1 and all(x[0] == "col" and x[1] for x in a[1:]) and a[0][0] in ("tab", "nome") and a[0][1].upper() not in var:
            cs = tuple(self._certo(*x[1:]) for x in a[1:])
            if {t for t, _ in cs} != {self._certo(a[0][1])}:
                raise NaoTraduz("SUMMARIZE com colunas de outra tabela")
            return Valores(cs, ctx, (), False)
        if n == "FILTER":
            v = self.valores(a[0], ctx, var)
            return v and v._replace(passos=(*v.passos, (None, a[1], ctx, var)))
        if n == "ADDCOLUMNS":
            v = self.valores(a[0], ctx, var)
            return v and v._replace(passos=(*v.passos, *((x[1], y, ctx, var) for x, y in zip(a[1::2], a[2::2]))))
        if n == "CALCULATETABLE":
            return self.valores(a[0], self.calcula(a[1:], ctx, var), var)
        return None

    def _em_branco(self, t, ctx) -> str | None:
        """Quando VALUES mostra a linha em branco: há fato sem cadastro e nenhum filtro a exclui. None: ela nunca aparece."""
        chegam = [r for r in self.ativas if r["para"][0] == t and not r["muitos_para_muitos"]]
        if not chegam:
            return None
        conds = []
        for f in ctx:
            cam = self.caminho(t, f.tabela)
            if cam is None:
                continue
            if f.lista:
                return None
            if any(r["muitos_para_muitos"] for r in cam):
                raise NaoTraduz(f"valores de {t} com filtro que chega por uma relação nos dois sentidos")
            conds.append(FICHA.sub("NULL", f.sql))
        orfas = []
        for r in chegam:
            tabs = {r["de"][0]: "f0", t: "d0"}
            a, b = (self._texto(r, self.fisica(*r[k], tabs)) for k in ("de", "para"))
            orfas.append(f"EXISTS (SELECT 1 FROM {self.cte(r['de'][0])} f0 LEFT JOIN {self.cte(t)} d0 ON {a} = {b} WHERE {b} IS NULL)")
        return " AND ".join(conds + [f"({' OR '.join(orfas)})"])

    def _transicao(self, ctx, linha: Linha) -> tuple:
        """O valor da linha entra no contexto no lugar do filtro que havia nas mesmas colunas."""
        saem = self.expandida(linha.tabela) if linha.tabela else ()
        return tuple(f for f in ctx if f.tabela not in saem and not any(f.tabela == t and c in {x.split("§")[0] for x in f.colunas} for t, c in linha.cols)) + linha.filtros

    def _visiveis(self, v: Valores) -> tuple[str, list, str | None]:
        """(SELECT dos valores que os filtros deixam ver, condições entre j e s, condição da linha em branco)."""
        t = v.cols[0][0]
        dentro, base, conds, vs = self._fatia(t, [f for f in v.ctx if self.caminho(t, f.tabela) is not None], [ficha(*c) for c in v.cols])
        sub = f"SELECT DISTINCT {', '.join(dentro + [f'{x} AS v{i}' for i, x in enumerate(vs)])}\n      FROM {base}"
        return sub, conds, self._em_branco(t, v.ctx) if v.branco else None

    @contextlib.contextmanager
    def _percorre(self, v: Valores):
        """Abre uma linha por valor, a partir das de agora, e calcula nela o que a fórmula pede. → (Linha, condições dos filtros).
        Ao sair, volta às linhas de antes: quem chamou lê o resultado por `self.base`."""
        antes = self.topo, self.cols, self.memo, self.base
        try:
            sub, conds, branco = self._visiveis(v)
            novas = [f"v{len(self.etapas) + 1}_{i}" for i in range(len(v.cols))]
            s = ", ".join(f"s.{c}" for c in self.cols)
            sql = f"SELECT DISTINCT {s}, {', '.join(f'j.v{i} AS {n}' for i, n in enumerate(novas))}\n  FROM c{self.topo} s JOIN (\n      {sub}) j\n    ON {' AND '.join(conds) or 'TRUE'}"
            if branco:
                sql += f"\n  UNION SELECT {s}, {', '.join('NULL' for _ in novas)} FROM c{self.topo} s WHERE {branco}"
            self.etapas.append(sql)
            self.topo, self.cols, self.memo, self.base = len(self.etapas), self.cols + novas, dict(self.memo), self.base + novas
            linha = Linha({c: V(f"s.{n}", self._tipo(*c)) for c, n in zip(v.cols, novas)}, {},
                          tuple(F(t, frozenset({c}), f"({ficha(t, c)} IS NOT DISTINCT FROM s.{n})", "linha") for (t, c), n in zip(v.cols, novas)), None if v.branco else v.inteira)
            passam = []
            for nome, e, ctx, var in v.passos:
                x = self._sem_erro(self.valor(e, ctx, var, linha))
                if nome is None:
                    passam.append(x.sql)
                else:
                    linha.novas[nome.lower()] = x
            yield linha, passam
        finally:
            self.topo, self.cols, self.memo, self.base = antes

    def _por_valor(self, func, v: Valores, e, ctx, var) -> V:
        """COUNTROWS, SUMX e as outras sobre Valores."""
        with self._percorre(v) as (linha, passam):
            x = self._sem_erro(self.valor(e, ctx, var, linha)) if e else V("1", "num")
            sub = f"SELECT {', '.join(f's.{c}' for c in self.base)}, {x.sql} AS v FROM c{self.topo} s" + (f" WHERE {' AND '.join(passam)}" if passam else "")
        fim = {"SUM": "SUM(j.v)", "MIN": "MIN(j.v)", "MAX": "MAX(j.v)", "COUNT": "NULLIF(COUNT(j.v), 0)", "AVG": "AVG(CAST(j.v AS DOUBLE))"}[func]
        return V(f"s.{self._etapa(fim, sub, [f'(j.{c} IS NOT DISTINCT FROM s.{c})' for c in self.base])}", x.tipo if func in ("MIN", "MAX") else "num")

    def _lista(self, v: Valores, alvo) -> F:
        """Valores usados como filtro da coluna `alvo`: a lista de valores vale para cada linha do visual."""
        if len(v.cols) != 1:
            raise NaoTraduz("filtro por uma tabela de mais de uma coluna")
        if v.passos:
            base = list(self.base)
            with self._percorre(v) as (linha, passam):
                sai = "".join(f"s.{c} AS {c}, " for c in base)
                sql = f"SELECT DISTINCT {sai}{linha.cols[v.cols[0]].sql} AS chave_ FROM c{self.topo} s" + (f" WHERE {' AND '.join(passam)}" if passam else "")
            return F(alvo[0], frozenset({alvo[1]}), sql, lista=(sql, base))
        sub, conds, branco = self._visiveis(v)
        citadas = self._citadas(conds + [branco or ""])
        cols = [c for c in self.cols if c in citadas]
        de = f"(SELECT DISTINCT {', '.join(cols)} FROM c{0 if set(cols) <= set(self.cols0) else self.topo}) s" if cols else "(SELECT 1 AS um) s"
        sai = "".join(f"s.{c} AS {c}, " for c in cols)
        sql = f"SELECT DISTINCT {sai}j.v0 AS chave_ FROM {de} JOIN ({sub}) j ON {' AND '.join(conds) or 'TRUE'}" + (f" UNION SELECT {sai}NULL FROM {de} WHERE {branco}" if branco else "")
        return F(alvo[0], frozenset({alvo[1]}), sql, lista=(sql, cols))

    def cte(self, t):
        self.usadas.setdefault(t, set())
        return self.nome_cte(t)

    def nome_cte(self, t):
        import unicodedata
        s = re.sub(r"[^a-z0-9]+", "_", unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()).strip("_")
        return f"t_{s or 'tabela'}" + ("" if sum(1 for x in self.m["tabelas"] if self._igual(x, t)) == 1 else f"_{list(self.m['tabelas']).index(t)}")

    @staticmethod
    def _igual(a, b):
        return re.sub(r"\W+", "_", a.lower()) == re.sub(r"\W+", "_", b.lower())

    def fisica(self, t, c, tabs, resolve=None):
        if "§" in c:                                    # nível de data derivado de uma coluna
            b, nivel = c.split("§")
            x = self.fisica(t, b, tabs, resolve)
            return {"ano": f"YEAR({x})", "tri": f"QUARTER({x})", "mes": f"MONTH({x})", "dia": f"DAY({x})"}[nivel]
        x = self._col(t, c)
        if x is None:
            raise NaoTraduz(f"a coluna {t}[{c}] não existe no modelo")
        if x["dax"]:
            chave = f"{t}[{c}]"
            if chave in self.pilha:
                raise NaoTraduz(f"referência circular em {chave}")
            e = ler(x["dax"])
            if e[0] == "fn" and e[1] == "CALCULATE" and len(e[2]) == 1 and self._traz(t, c, e[2][0]):
                return f"{tabs[t]}.{q(c)}"
            self.pilha.append(chave)
            try:
                v = self.linha(e, t, (), {})
            finally:
                self.pilha.pop()
            if self.ligacoes and any(x != t for x, _ in FICHA.findall(v.sql)):      # a coluna foi calculada na carga, com as relações de sempre
                raise NaoTraduz(f"a coluna calculada {chave} lê outra tabela, dentro de USERELATIONSHIP")
            return "(" + (resolve or (lambda s: FICHA.sub(lambda m: self.fisica(m.group(1), m.group(2), tabs), s)))(v.sql) + ")"
        self.cte(t)
        self.usadas[t].add(c)
        return f"{tabs[t]}.{q(c)}"

    def _traz(self, t, c, e) -> bool:
        """Coluna calculada CALCULATE(MIN(Fato[x])): em cada linha do cadastro, a conta do fato com a mesma chave. Foi feita na carga:
        nenhum filtro da tela muda o valor. Sai pronta na própria tabela."""
        if e[0] != "fn" or e[1] not in ("MIN", "MAX", "SUM", "COUNT", "AVERAGE") or len(e[2]) != 1 or e[2][0][0] != "col" or not e[2][0][1]:
            return False
        f, x = self._certo(*e[2][0][1:])
        rs = [r for r in self.m["relacoes"] if r["ativa"] and r["de"][0] == f and r["para"][0] == t]
        if len(rs) != 1 or any(self._col(*k)["dax"] for k in ((f, x), rs[0]["de"], rs[0]["para"])):
            return False
        self.cte(f), self.cte(t)
        self.usadas[f] |= {x, rs[0]["de"][1]}
        self.usadas[t].add(rs[0]["para"][1])
        self.trazidas[t, c] = AGREGA[e[1]], rs[0], x
        return True

    @staticmethod
    def _lido_de(o) -> str:
        return f"({o['sql'].strip().rstrip(';')})" if o.get("sql") else ".".join(q(p) if not re.fullmatch(r"[A-Za-z_]\w*", p) else p for p in o["objeto"].split("."))

    @staticmethod
    def _filtros_da_carga(o, de="") -> list[str]:
        col = lambda c: de + q(o.get("renomes", {}).get(c, c))      # noqa: E731
        return [f"{col(c)} {op} {v if not v.startswith(chr(34)) else lit(v[1:-1])}" if v != "null" else f"{col(c)} IS {'NOT ' if op == '<>' else ''}NULL" for c, op, v in o.get("filtros", [])]

    def _texto(self, r, sql) -> str:
        """Chaves de tipos diferentes (texto de um lado, número do outro) se comparam como texto: converter para número para a consulta no primeiro 'N/A'."""
        a, b = self._tipo(*r["de"]), self._tipo(*r["para"])
        return f"CAST({sql} AS STRING)" if {a, b} == {"txt", "num"} else sql

    def sql_fontes(self) -> list[str]:
        out, depois, contas = [], [], []
        for t, cols in self.usadas.items():
            o, x = self.m["tabelas"][t].get("origem") or {}, self.m["tabelas"][t]
            ren = o.get("renomes", {})
            if t in self.fontes:
                base, ren = f"({self.fontes[t].strip().rstrip(';')})", {}
            elif o.get("pendencias"):
                raise NaoTraduz(f"origem da tabela {t}: " + "; ".join(o["pendencias"]))
            elif o.get("sql") or o.get("objeto"):
                base = self._lido_de(o)
            else:
                raise NaoTraduz(f"a tabela {t} não tem origem no Databricks ({o.get('conector', 'sem origem')})")

            def de(c):
                f = x["colunas"].get(c, {}).get("fonte") or c
                return ren.get(f, f)

            def lida(c):
                n = o.get("novas", {}).get(de(c)) if t not in self.fontes else None
                return n[0].format(q(ren.get(n[1], n[1]))) if n else q(de(c))
            onde = self._filtros_da_carga(o) if t not in self.fontes else []
            for j in o.get("juncoes", []) if t not in self.fontes else []:       # junção do Power Query que só filtra: fica a linha que tem par
                par, rx = j["origem"], j["origem"].get("renomes", {})
                pares = [f"x_.{q(rx.get(b, b))} IS NOT DISTINCT FROM o_.{q(ren.get(a, a))}" for a, b in zip(j["minhas"], j["dela"])]
                onde.append(f"EXISTS (SELECT 1 FROM {self._lido_de(par)} x_ WHERE {' AND '.join(pares + self._filtros_da_carga(par, 'x_.'))})")
                base = base if base.endswith(" o_") else base + " o_"
            corpo = ", ".join(q(c) if lida(c) == q(c) else f"{lida(c)} AS {q(c)}" for c in sorted(cols)) or "1 AS um"
            sel = f"SELECT {corpo} FROM {base}{' WHERE ' + ' AND '.join(onde) if onde else ''}"
            minhas = [(c, v) for (tt, c), v in self.trazidas.items() if tt == t]
            for i, (c, (func, r, y)) in enumerate(minhas):
                if any(tt == r["de"][0] for tt, _ in self.trazidas):
                    raise NaoTraduz(f"a coluna calculada {t}[{c}] agrega uma tabela que também tem coluna assim")
                n = f"{self.nome_cte(t)}_traz{i}"
                k = q(r["de"][1])
                contas.append(f"{n} AS (SELECT {self._texto(r, k)} AS k, {func}({q(y)}) AS v FROM {self.cte(r['de'][0])} WHERE {k} IS NOT NULL GROUP BY {self._texto(r, k)})")
            if minhas:
                juntas = " ".join(f"LEFT JOIN {self.nome_cte(t)}_traz{i} a{i} ON a{i}.k = {self._texto(r, 'o.' + q(r['para'][1]))}" for i, (_, (_, r, _)) in enumerate(minhas))
                depois.append(f"{self.nome_cte(t)} AS (SELECT o.*, {', '.join(f'a{i}.v AS {q(c)}' for i, (c, _) in enumerate(minhas))} FROM ({sel}) o {juntas})")
            else:
                out.append(f"{self.nome_cte(t)} AS ({sel})")
        return out + contas + depois

    # --- expressão de linha (colunas calculadas, SUMX, FILTER)

    def linha(self, e, t, ctx, var) -> V:
        return self.valor(e, ctx, var, t)

    # --- expressão escalar

    def valor(self, e, ctx, var, linha=None) -> V:
        """linha: tabela do contexto de linha; sem ela, coluna solta não tem valor."""
        k = e[0]
        rec = lambda x: self.valor(x, ctx, var, linha)           # noqa: E731
        if k == "num":
            return V(e[1], "num")
        if k == "txt":
            return V(lit(e[1]), "txt")
        if k == "nome":
            if e[1].upper() in var:
                x = var[e[1].upper()]
                if not isinstance(x, Adia):
                    return x
                if x.erro:
                    raise x.erro
                if x.ligacoes != self.ligacoes:
                    raise NaoTraduz(f"a variável {e[1]} foi guardada com outra relação ativa")
                return self.valor(x.expr, x.ctx, x.var)
            if e[1].upper() in ("TRUE", "FALSE"):
                return V(e[1].upper(), "bool")
            raise NaoTraduz(f"nome não reconhecido: {e[1]}")
        if k == "var":
            var = dict(var)
            for n, x in e[1]:
                if x[0] == "fn" and x[1] in TABELAS and not linha:
                    var[n] = Adia(None, x, ctx, dict(var), self.ligacoes)
                    continue
                try:
                    var[n] = self._ensaia(lambda x=x, var=var: self.valor(x, ctx, var, linha))
                except NaoTraduz as erro:                     # só falha se for usada
                    var[n] = Adia(erro, x, ctx, dict(var), self.ligacoes)
            return self._sem_erro(self.valor(e[2], ctx, var, linha))
        if k == "neg":
            return V(f"(-{rec(e[1]).sql})", "num")
        if k == "not":
            return V(f"(NOT {rec(e[1]).sql})", "bool")
        if k == "col":
            return self._coluna(e, ctx, var, linha)
        if k == "op":
            return self._op(e, rec)
        if k == "fn":
            return self._fn(e[1], e[2], ctx, var, linha, rec)
        raise NaoTraduz("tabela usada onde o DAX espera um valor" if k in ("tab", "lista") else f"trecho não reconhecido ({k})")

    @staticmethod
    def _sem_erro(v):
        if not isinstance(v, V):
            raise v.erro
        return v

    def _nao_da_erro(self, e, var, visto=()) -> bool:
        """Nada na conta pode dar erro no DAX: nem uma divisão com "/" lá dentro, nem dentro da medida que ela chama."""
        if isinstance(e, list):
            return all(self._nao_da_erro(x, var, visto) for x in e)
        if not isinstance(e, tuple) or not e or e[0] in ("num", "txt", "tab"):
            return True
        if e[0] == "nome":
            return e[1].upper() in ("TRUE", "FALSE") or isinstance(var.get(e[1].upper()), V) and "NULLIF" not in var[e[1].upper()].sql
        if e[0] == "op" and e[1] == "/" or e[0] == "fn" and e[1] not in SEM_ERRO and e[1] not in AGREGA:
            return False
        if e[0] == "col":
            n = e[2].lower()
            if n not in self.medidas or n in visto or e[1] is not None and self._col(e[1], e[2]) is not None:
                return True
            t, m = self.medidas[n]
            x = self.m["tabelas"][t]["medidas"][m]
            return self._nao_da_erro(ler(x.get("dax_trocado") or x["dax"]), {}, (*visto, n))
        return all(self._nao_da_erro(x, var, visto) for x in e[1:])

    def _coluna(self, e, ctx, var, linha) -> V:
        _, t, c = e
        achada = self.medidas.get(c.lower())
        if isinstance(linha, Linha):
            if t is None and c.lower() in linha.novas:
                return linha.novas[c.lower()]
            for (tt, cc), v in linha.cols.items():
                if cc.lower() == c.lower() and (t is None and not achada or (t or "").lower() == tt.lower()):
                    return v
            if achada and (t is None or self._col(t, c) is None):      # transição de contexto: a medida é filtrada pelo valor da linha
                return self.medida(*achada, self._transicao(ctx, linha))
            raise NaoTraduz(f"{t or ''}[{c}] não está na tabela que a fórmula percorre")
        if achada and (t is None or self._col(t, c) is None) and not (linha and t is None and self._col(linha, c)):
            if linha:
                raise NaoTraduz(f"a medida [{c}] calculada linha a linha (transição de contexto)")
            return self.medida(*achada, ctx)
        if linha:
            t, c = self._certo(t or linha, c)
            if t != linha and self.ida(linha, t) is None:
                raise NaoTraduz(f"{t}[{c}] não é alcançada a partir de {linha}")
            return V(ficha(t, c), self._tipo(t, c))
        raise NaoTraduz(f"{(t + '[' + c + ']') if t else '[' + c + ']'} sem agregação" if t else f"a medida [{c}] não existe no modelo")

    def medida(self, t, n, ctx) -> V:
        chave = f"{t}[{n}]"
        if chave in self.pilha:
            raise NaoTraduz(f"referência circular em {chave}")
        self.pilha.append(chave)
        try:
            return self.valor(ler(self.m["tabelas"][t]["medidas"][n]["dax"]), ctx, {})
        finally:
            self.pilha.pop()

    def _op(self, e, rec) -> V:
        _, op, ea, eb = e
        if op == "IN":
            if eb[0] != "lista":
                raise NaoTraduz("IN com uma tabela calculada")
            a = rec(ea)
            return V(f"({a.sql} IN ({', '.join(rec(x).sql for x in eb[1])}))", "bool")
        a, b = self._sem_erro(rec(ea)), self._sem_erro(rec(eb))
        if op in ("&&", "||"):
            return V(f"({a.sql} {'AND' if op == '&&' else 'OR'} {b.sql})", "bool")
        if op == "&":
            def t(v):
                return f"COALESCE({v.sql if v.tipo == 'txt' else f'CAST({v.sql} AS STRING)'}, '')" if not v.sql.startswith("'") else v.sql
            return V(f"concat({t(a)}, {t(b)})", "txt")
        if op in ("+", "-"):
            if "data" in (a.tipo, b.tipo):
                if a.tipo == b.tipo == "data":
                    return V(f"DATEDIFF({a.sql}, {b.sql})", "num") if op == "-" else (_ for _ in ()).throw(NaoTraduz("soma de duas datas"))
                return V(f"({a.sql} {op} CAST({b.sql} AS INT))" if a.tipo == "data" else f"({b.sql} + CAST({a.sql} AS INT))", "data")
            if b.sql.replace(".", "").isdigit() or a.sql.replace(".", "").isdigit():
                def z(v):
                    return v.sql if v.sql.replace(".", "").isdigit() else f"COALESCE({v.sql}, 0)"
                return V(f"({z(a)} {op} {z(b)})", "num")
            return V(f"(CASE WHEN {a.sql} IS NOT NULL OR {b.sql} IS NOT NULL THEN COALESCE({a.sql}, 0) {op} COALESCE({b.sql}, 0) END)", "num")
        if op == "*":
            return V(f"({a.sql} * {b.sql})", "num")
        if op == "/":
            return V(f"(CAST({a.sql} AS DOUBLE) / NULLIF({b.sql}, 0))", "num")
        if op == "^":
            return V(f"POWER({a.sql}, {b.sql})", "num")
        if "NULL" in (a.sql, b.sql) and op in ("=", "<>"):
            x = b if a.sql == "NULL" else a
            return V(f"({x.sql} IS {'NOT ' if op == '<>' else ''}NULL)", "bool")
        sa, sb = a.sql, b.sql
        if a.tipo == b.tipo == "num":                 # BLANK conta como zero na comparação
            sa, sb = (x if re.fullmatch(r"[\d.]+|\(-[\d.]+\)", x) or (FICHA.search(x) and op == "=" and y != "0") else f"COALESCE({x}, 0)" for x, y in ((sa, sb), (sb, sa)))
        elif a.tipo == b.tipo == "data" and op in ("<", "<=", ">", ">="):      # vazio vale zero, que no DAX é 30/12/1899: vem antes de qualquer data
            sa, sb = (x if x.startswith("DATE'") else f"COALESCE({x}, DATE'1899-12-30')" for x in (sa, sb))
        elif "''" in (sa, sb):
            sa, sb = (x if x == "''" else f"COALESCE({x}, '')" for x in (sa, sb))
        elif op == "<>":
            return V(f"({sa} IS DISTINCT FROM {sb})", "bool")
        return V(f"({sa} {op} {sb})", "bool")

    # --- funções

    def _fn(self, n, a, ctx, var, linha, rec) -> V:
        def arg(i):
            return self._sem_erro(rec(a[i]))
        por_dentro = self._transicao(ctx, linha) if isinstance(linha, Linha) else ctx      # de onde o CALCULATE parte quando está numa linha
        linha = None if isinstance(linha, Linha) else linha

        def percorre(func, jeito, e=None):
            """Primeiro como linhas de uma tabela; se a fórmula pede medida em cada linha, valor a valor."""
            try:
                return self._ensaia(jeito)
            except NaoTraduz as erro:
                v = self.valores(a[0], ctx, var)
                if v is None:
                    raise erro
                return self._por_valor(func, v, e, ctx, var)
        if n in AGREGA:
            if n in ("MIN", "MAX") and len(a) == 2:
                return V(f"{'LEAST' if n == 'MIN' else 'GREATEST'}({arg(0).sql}, {arg(1).sql})", arg(0).tipo)
            if a[0][0] != "col":
                raise NaoTraduz(f"{n} de uma expressão")
            if linha:
                raise NaoTraduz(f"{n} dentro de um cálculo linha a linha")
            if a[0][1] is None:
                raise NaoTraduz(f"{n} sem o nome da tabela")
            t, c = self._certo(a[0][1], a[0][2])
            tp = self._tipo(t, c) if n in ("MIN", "MAX") else "num"
            return self.agrega(AGREGA[n], t, ficha(t, c), ctx, tp)
        if n == "COUNTROWS":
            if linha:
                raise NaoTraduz("COUNTROWS dentro de um cálculo linha a linha")
            if not a:
                raise NaoTraduz("COUNTROWS sem tabela")
            if a[0][0] == "fn" and a[0][1] in ("VALUES", "DISTINCT") and a[0][2][0][0] == "col":
                t, c = self._certo(*a[0][2][0][1:])
                return self.agrega("DISTINCT", t, ficha(t, c), ctx)

            def linhas():
                t, ctx2 = self.tabela(a[0], ctx, var)
                return self.agrega("COUNT", t, "1", ctx2)
            return percorre("COUNT", linhas)
        if n in ITERA:
            if linha:
                raise NaoTraduz(f"{n} dentro de outro cálculo linha a linha")

            def linhas():
                t, ctx2 = self.tabela(a[0], ctx, var)
                v = self._sem_erro(self.valor(a[1], ctx2, var, t))
                return self.agrega(ITERA[n], t, v.sql, ctx2, v.tipo if n in ("MINX", "MAXX") else "num")
            return percorre(ITERA[n], linhas, a[1])
        if n in ("CALCULATE", "CALCULATETABLE"):
            if linha:
                raise NaoTraduz("CALCULATE dentro de um cálculo linha a linha (transição de contexto)")
            if n == "CALCULATETABLE":
                raise NaoTraduz("CALCULATETABLE como valor")
            pares = []
            dentro = self.calcula(a[1:], por_dentro, var, ctx, pares)
            with self._ligado(pares):
                return self.valor(a[0], dentro, var)
        if n in ("TOTALYTD", "TOTALMTD", "TOTALQTD"):
            if len(a) > 3 or (len(a) == 3 and a[2][0] == "txt"):
                raise NaoTraduz(f"{n} com ano fiscal")
            return self.valor(a[0], self.calcula([("fn", "DATES" + n[5:], [a[1]])] + a[2:], por_dentro, var, ctx), var)
        if n == "RELATED":
            if not linha:
                raise NaoTraduz("RELATED fora de um cálculo linha a linha")
            return rec(a[0])
        if n == "DIVIDE":
            x, y = arg(0), arg(1)
            base = f"(CAST({x.sql} AS DOUBLE) / NULLIF({y.sql}, 0))"
            return V(f"(CASE WHEN COALESCE({y.sql}, 0) = 0 THEN {arg(2).sql} ELSE {base} END)" if len(a) > 2 else base, "num")
        if n == "IF":
            s, f = arg(1), arg(2) if len(a) > 2 else None
            return V(f"(CASE WHEN {arg(0).sql} THEN {s.sql}" + (f" ELSE {f.sql}" if f else "") + " END)", s.tipo if s.sql != "NULL" else f.tipo if f else "?")
        if n == "IFERROR":
            e = a[0]                        # vazio não é erro: IFERROR(BLANK(), 0) continua vazio
            if e[0] == "op" and e[1] == "/":
                x, y, z = self._sem_erro(rec(e[2])), self._sem_erro(rec(e[3])), arg(1)
                if "NULLIF" not in x.sql + y.sql:
                    return V(f"(CASE WHEN {x.sql} IS NULL AND {y.sql} IS NULL THEN NULL WHEN COALESCE({y.sql}, 0) = 0 THEN {z.sql} ELSE CAST({x.sql} AS DOUBLE) / {y.sql} END)", "num")
            elif e[0] == "fn" and (e[1] == "DIVIDE" or e[1] in AGREGA or e[1] == "COUNTROWS") and self._nao_da_erro(e, var):
                return arg(0)               # nenhuma destas dá erro com número
            raise NaoTraduz("IFERROR em volta de uma conta em que não dá para separar erro de vazio: use DIVIDE em decisoes.yml/medidas")
        if n == "SWITCH":
            pares, resto = a[1:], None
            if len(pares) % 2:
                resto, pares = pares[-1], pares[:-1]
            livre = a[0] == ("fn", "TRUE", []) or (a[0][0] == "nome" and a[0][1].upper() == "TRUE")
            quando, tp = [], "?"
            for c, v in zip(pares[::2], pares[1::2]):
                cs = rec(c).sql if livre else self._op(("op", "=", a[0], c), rec).sql
                vv = self._sem_erro(rec(v))
                tp = vv.tipo if vv.sql != "NULL" else tp
                quando.append(f"WHEN {cs} THEN {vv.sql}")
            return V(f"(CASE {' '.join(quando)}{' ELSE ' + rec(resto).sql if resto else ''} END)", tp)
        if n == "BLANK":
            return V("NULL", "?")
        if n in ("TRUE", "FALSE"):
            return V(n, "bool")
        if n == "ISBLANK":
            return V(f"({arg(0).sql} IS NULL)", "bool")
        if n in ("AND", "OR"):
            return V(f"({arg(0).sql} {n} {arg(1).sql})", "bool")
        if n == "NOT":
            return V(f"(NOT {arg(0).sql})", "bool")
        if n == "COALESCE":
            return V(f"COALESCE({', '.join(rec(x).sql for x in a)})", arg(0).tipo)
        if n in ("SELECTEDVALUE", "HASONEVALUE", "VALUES") and a and a[0][0] == "col" and not linha:
            t, c = self._certo(*a[0][1:])
            tp = self._tipo(t, c)
            um, ma = self.agrega("DISTINCT", t, ficha(t, c), ctx), self.agrega("MAX", t, ficha(t, c), ctx, tp)      # DISTINCT conta o vazio como mais um valor
            if n == "HASONEVALUE":
                return V(f"COALESCE({um.sql} = 1, FALSE)", "bool")
            return V(f"(CASE WHEN {um.sql} = 1 THEN {ma.sql}" + (f" ELSE {arg(1).sql}" if len(a) > 1 else "") + " END)", tp)
        if n in ("ISFILTERED", "ISINSCOPE"):
            t, c = self._certo(*a[0][1:])
            fs = [f for f in ctx if f.tabela == t and c in f.colunas and (f.de == "grupo" or n == "ISFILTERED")]
            if any(f.de == "escolha" for f in fs):
                raise NaoTraduz("ISFILTERED sobre um campo que a pessoa filtra na tela")
            return V("TRUE" if fs else "FALSE", "bool")
        if n == "EOMONTH":
            d, k = arg(0), arg(1).sql
            return V(f"last_day({d.sql if k == '0' else f'add_months({d.sql}, {k})'})", "data")
        if n == "EDATE":
            return V(f"add_months({arg(0).sql}, {arg(1).sql})", "data")
        if n == "DATE":
            return V(f"make_date({arg(0).sql}, {arg(1).sql}, {arg(2).sql})", "data")
        if n in ("YEAR", "MONTH", "DAY", "QUARTER"):
            return V(f"{n}({arg(0).sql})", "num")
        if n == "WEEKDAY":
            tp = a[1][1] if len(a) > 1 else "1"
            if tp not in ("1", "2"):
                raise NaoTraduz(f"WEEKDAY com tipo {tp}")
            return V(f"dayofweek({arg(0).sql})" if tp == "1" else f"(weekday({arg(0).sql}) + 1)", "num")
        if n in ("TODAY", "UTCTODAY"):
            return V("current_date()", "data")
        if n == "DATEDIFF":
            u = a[2][1].upper() if a[2][0] == "nome" else ""
            x, y = arg(0).sql, arg(1).sql
            f = {"DAY": f"DATEDIFF({y}, {x})", "MONTH": f"((YEAR({y}) - YEAR({x})) * 12 + MONTH({y}) - MONTH({x}))", "YEAR": f"(YEAR({y}) - YEAR({x}))"}.get(u)
            if not f:
                raise NaoTraduz(f"DATEDIFF em {u or '?'}")
            return V(f, "num")
        simples = {"ABS": "ABS", "SQRT": "SQRT", "EXP": "EXP", "LN": "LN", "UPPER": "UPPER", "LOWER": "LOWER", "TRIM": "TRIM", "LEN": "LENGTH", "INT": "FLOOR",
                   "ROUND": "ROUND", "SIGN": "SIGN", "LEFT": "LEFT", "RIGHT": "RIGHT", "POWER": "POWER", "TRUNC": None, "MOD": None}
        if n == "INT" and arg(0).tipo == "txt":           # código guardado como texto: o DAX converte antes
            return V(f"FLOOR(CAST({arg(0).sql} AS DOUBLE))", "num")
        if simples.get(n):
            return V(f"{simples[n]}({', '.join(rec(x).sql for x in a)})", "txt" if n in ("UPPER", "LOWER", "TRIM", "LEFT", "RIGHT") else "num")
        if n == "MID":
            return V(f"SUBSTRING({arg(0).sql}, {arg(1).sql}, {arg(2).sql})", "txt")
        if n == "MOD":
            return V(f"({arg(0).sql} - {arg(1).sql} * FLOOR({arg(0).sql} / {arg(1).sql}))", "num")
        if n == "CONCATENATE":
            return self._op(("op", "&", a[0], a[1]), rec)
        if n in ("SEARCH", "FIND", "CONTAINSSTRING"):
            x, y = arg(1).sql, arg(0).sql
            if n == "CONTAINSSTRING":
                return V(f"(POSITION(LOWER({x}) IN LOWER({y})) > 0)", "bool")
            raise NaoTraduz(f"a função {n}")
        if n == "FORMAT":
            return self._formato(arg(0), a[1])
        raise NaoTraduz(f"a função {n}" + (" (calcula linha a linha sobre medidas)" if n in ("RANKX", "TOPN", "CONCATENATEX") else ""))

    def _formato(self, v: V, f) -> V:
        if f[0] != "txt":
            raise NaoTraduz("FORMAT com máscara calculada")
        m = f[1]
        if v.tipo == "data":
            p = re.sub(r"m", "M", m.lower()) if re.fullmatch(r"[dmy/\-. ]+", m.lower()) else None
            if not p or "ddd" in p:
                raise NaoTraduz(f"FORMAT de data com a máscara {m}")
            if "MMM" not in p:
                return V(f"date_format({v.sql}, '{p}')", "txt")
            meses = MESES.get(str(self.m.get("cultura") or "")[:2].lower())      # o date_format do Databricks escreve o mês em inglês
            if not meses or re.search(r"M{5}", p):
                raise NaoTraduz(f"FORMAT de data com a máscara {m}" + ("" if meses else " num modelo sem idioma conhecido"))
            nome = lambda curto: f"split_part('{'|'.join(x[:3] if curto else x for x in meses)}', '|', MONTH({v.sql}))"      # noqa: E731
            ps = [nome(len(x) == 3) if x.startswith("MMM") else f"date_format({v.sql}, '{x}')" for x in re.split(r"(M{3,4})", p) if x]
            return V(f"({' || '.join(ps)})", "txt")

        def parte(mask, x):
            g = re.fullmatch(r"([^0#,.%]*)([0#,.]+)(%?)(.*)", mask)
            if not g:
                raise NaoTraduz(f"FORMAT com a máscara {m}")
            pre, num, pct, pos = g.groups()
            casas = len(num.split(".")[1]) if "." in num else 0
            base = f"format_number({x}{' * 100' if pct else ''}, {casas})"
            base = f"translate({base}, ',.', '.,')" if "," in num else f"translate({base}, '.,', ',')"
            return "concat(" + ", ".join(filter(None, [lit(pre.replace("\\", "")) if pre else "", base, lit(pct + pos) if pct + pos else ""])) + ")"
        ps = m.split(";")
        pos = parte(ps[0], v.sql)
        sql = f"CASE WHEN {v.sql} < 0 THEN {parte(ps[1], f'ABS({v.sql})')} ELSE {pos} END" if len(ps) > 1 and ps[1] else pos
        return V(f"({sql})", "txt")

    # --- tabelas e CALCULATE

    def tabela(self, e, ctx, var) -> tuple[str, tuple]:
        """Tabela sobre a qual se itera → (nome, contexto com os filtros dela)."""
        if e[0] in ("tab", "nome"):
            x = var.get(e[1].upper()) if e[0] == "nome" else None
            if isinstance(x, Adia) and x.ctx == ctx and x.ligacoes == self.ligacoes:
                return self.tabela(x.expr, x.ctx, x.var)
            if x is not None:
                raise NaoTraduz(f"{e[1]} não é uma tabela que se leia linha a linha")
            return self._certo(e[1]), ctx
        if e[0] == "fn" and e[1] == "FILTER":
            t, ctx2 = self.tabela(e[2][0], ctx, var)
            return t, ctx2 + (self._filtro_linha(e[2][1], t, ctx, var),)
        if e[0] == "fn" and e[1] in ("ALL", "ALLSELECTED") and e[2] and e[2][0][0] in ("tab", "nome"):
            t = self._certo(e[2][0][1])
            return t, self._limpa(ctx, e)
        if e[0] == "fn" and e[1] == "CALCULATETABLE":
            t, _ = self.tabela(e[2][0], ctx, var)
            return t, self.calcula(e[2][1:], ctx, var)
        raise NaoTraduz(f"cálculo linha a linha sobre {e[1] if e[0] == 'fn' else 'uma tabela calculada'}")

    def _filtro_linha(self, cond, t, ctx, var) -> F:
        v = self._sem_erro(self.valor(cond, ctx, var, t))
        cs = frozenset(c for _, c in FICHA.findall(v.sql))
        return F(t, cs, v.sql)

    def _limpa(self, ctx, e):
        """ALL, REMOVEFILTERS, ALLSELECTED, ALLEXCEPT: tira filtros do contexto."""
        n, a = e[1], e[2]
        so_grupo = n == "ALLSELECTED"
        if so_grupo and any(f.de == "linha" for f in ctx):
            raise NaoTraduz("ALLSELECTED dentro de um cálculo valor a valor")

        def sai(f, tabelas, cols=None):
            return f.tabela in tabelas and (cols is None or f.colunas & cols) and (not so_grupo or f.de == "grupo")
        if not a:
            return tuple(f for f in ctx if so_grupo and f.de != "grupo")
        if n == "ALLEXCEPT":
            t = self._certo(a[0][1])
            ficam = {self._certo(*x[1:]) for x in a[1:]}
            return tuple(f for f in ctx if f.tabela not in self.expandida(t) or all((f.tabela, c) in ficam for c in f.colunas))
        for x in a:
            if x[0] in ("tab", "nome"):
                ctx = tuple(f for f in ctx if not sai(f, self.expandida(self._certo(x[1]))))
            elif x[0] == "col":
                t, c = self._certo(*x[1:])
                ctx = tuple(f for f in ctx if not sai(f, {t}, {c} | {f"{c}§{v}" for v in ("ano", "tri", "mes", "dia")}))
            else:
                raise NaoTraduz(f"{n} sobre uma expressão")
        return ctx

    def _condicao(self, e, ctx, var) -> F:
        """T[c] = valor, T[c] IN {…}, com && e || na mesma tabela. O valor é calculado no contexto de fora."""
        tabs = set()

        def anda(x):
            if x[0] == "col" and (self._col(x[1], x[2]) if x[1] else None):
                tabs.add(self._certo(x[1], x[2])[0])
            elif x[0] == "fn" and x[1] in AGREGA or x[0] == "fn" and x[1] in ("CALCULATE", "SELECTEDVALUE"):
                return
            elif x[0] in ("op", "neg", "not", "lista", "fn"):
                for y in (x[2:] if x[0] == "op" else x[1:] if x[0] != "lista" and x[0] != "fn" else x[1] if x[0] == "lista" else x[2]):
                    anda(y)
        anda(e)
        if len(tabs) != 1:
            raise NaoTraduz("condição do CALCULATE sobre mais de uma tabela" if tabs else "condição do CALCULATE sem coluna")
        t = tabs.pop()

        def val(x):                              # coluna da tabela é a linha; o resto é valor do contexto de fora
            if x[0] == "col" and x[1] and self._col(x[1], x[2]) is not None:
                tt, c = self._certo(x[1], x[2])
                return V(ficha(tt, c), self._tipo(tt, c))
            if x[0] == "op":
                return self._op(x, val)
            if x[0] == "not":
                return V(f"(NOT {val(x[1]).sql})", "bool")
            if x[0] == "fn" and x[1] in NA_CONDICAO:
                return self._fn(x[1], x[2], ctx, var, None, val)
            return self._sem_erro(self.valor(x, ctx, var))
        v = val(e)
        return F(t, frozenset(c for _, c in FICHA.findall(v.sql)), v.sql)

    def calcula(self, args, ctx, var, fora=None, pares=None) -> tuple:
        """Contexto novo do CALCULATE: primeiro saem os filtros (ALL…), depois entram os novos, lidos no contexto de fora.
        `fora`: o contexto sem a transição de linha. `pares`: recebe as colunas de USERELATIONSHIP."""
        novo, entram, fora = ctx, [], ctx if fora is None else fora
        for x in args:
            v = var.get(x[1].upper()) if x[0] == "nome" else None
            if v is not None:                            # filtro guardado em variável: vale como estava onde ela foi escrita
                if not isinstance(v, Adia) or v.expr[0] != "fn" or v.expr[1] not in ("FILTER", "VALUES", "DISTINCT"):
                    raise NaoTraduz("filtro guardado em variável")
                s = self.valores(x, fora, var)
                if s is None:
                    raise NaoTraduz("filtro guardado em variável")
                entram.append((self._lista(s, s.cols[0]), False))
            elif x[0] == "fn" and x[1] in ("ALL", "REMOVEFILTERS", "ALLSELECTED", "ALLEXCEPT", "ALLNOBLANKROW"):
                novo = self._limpa(novo, x)
            elif x[0] == "fn" and x[1] == "ALLCROSSFILTERED":
                t = self._certo(x[2][0][1])
                novo = tuple(f for f in novo if not self._chega(t, f.tabela))
            elif x[0] == "fn" and x[1] == "KEEPFILTERS":
                entram.append((self._condicao(x[2][0], fora, var), False))
            elif x[0] == "fn" and x[1] in ("VALUES", "DISTINCT") and x[2][0][0] == "col":
                t, c = self._certo(*x[2][0][1:])
                fs = [f for f in fora if f.tabela == t]
                if any(f.colunas != {c} for f in fs) and not (self._col(t, c)["chave"] or (t, c) in {tuple(r["para"]) for r in self.m["relacoes"]}):
                    raise NaoTraduz(f"VALUES({t}[{c}]) com filtro em outra coluna da tabela")
                entram += [(f, False) for f in fs]
            elif x[0] == "fn" and x[1] == "FILTER":
                f, solta = self._filtra(x, fora, var)
                novo = self._limpa(novo, solta) if solta else novo
                entram.append((f, False))
            elif x[0] == "fn" and x[1] == "TREATAS":
                entram.append((self._como(x[2], fora, var), True))
            elif x[0] == "fn" and x[1] in DATAS:
                entram.append((self._datas(x[1], x[2], fora, var), True))
            elif x[0] == "fn" and x[1] == "USERELATIONSHIP" and pares is not None:
                pares.append(tuple(self._certo(*c[1:]) for c in x[2]))
            elif x[0] == "fn" and x[1] in ("USERELATIONSHIP", "CROSSFILTER"):
                raise NaoTraduz(f"{x[1]} (relação trocada dentro da medida)")
            else:
                entram.append((self._condicao(x, fora, var), True))
        for f, troca in entram:
            if troca:
                data = any((f.tabela, c) in self.alvo_data for c in f.colunas) or (self.m["tabelas"][f.tabela]["data"] and any(self._tipo(f.tabela, c) == "data" for c in f.colunas))
                novo = tuple(g for g in novo if g.tabela != f.tabela or not (data or {c.split("§")[0] for c in g.colunas} & f.colunas))
        return novo + tuple(f for f, _ in entram if f not in novo)

    def _chega(self, t, de) -> bool:
        try:
            return self.caminho(t, de) is not None
        except NaoTraduz:                                # há mais de um caminho: o filtro chega por algum deles
            return True

    def _filtra(self, x, ctx, var) -> tuple[F, tuple | None]:
        """FILTER como filtro do CALCULATE → (filtro, o ALL que limpa a coluna antes, se houver)."""
        d, cond = x[2]
        solta = d if d[0] == "fn" and d[1] in ("ALL", "ALLSELECTED") else None

        def na_linha():
            if d[0] in ("tab", "nome"):
                t = self.tabela(d, ctx, var)[0] if d[1].upper() not in var else None
            else:
                t = self._certo(d[2][0][1]) if d[0] == "fn" and d[1] in ("ALL", "ALLSELECTED", "VALUES", "DISTINCT") and d[2] else None
            if t is None:
                raise NaoTraduz("FILTER sobre uma tabela calculada")
            return self._filtro_linha(cond, t, ctx, var)
        try:
            return self._ensaia(na_linha), solta
        except NaoTraduz as erro:                        # a condição pede uma medida em cada valor
            v = self.valores(x, ctx, var)
            if v is None:
                raise erro
            return self._lista(v, v.cols[0]), solta

    def _como(self, a, ctx, var) -> F:
        """TREATAS: os valores de uma tabela filtram a coluna de outra, sem relação entre as duas."""
        if len(a) != 2 or a[1][0] != "col":
            raise NaoTraduz("TREATAS com mais de uma coluna")
        t, c = self._certo(*a[1][1:])
        if a[0][0] == "lista":
            return self._condicao(("op", "IN", ("col", t, c), a[0]), ctx, var)
        v = self.valores(a[0], ctx, var)
        if v is None:
            raise NaoTraduz("TREATAS sobre uma tabela que não é uma lista de valores")
        return self._lista(v, (t, c))

    def _datas(self, n, a, ctx, var) -> F:
        if a[0][0] != "col":
            raise NaoTraduz(f"{n} sobre uma expressão")
        t, c = self._certo(*a[0][1:])
        col = ficha(t, c)

        def faixa(i, f):
            return F(t, frozenset({c}), f"({col} >= {i} AND {col} <= {f})")
        if n == "DATESBETWEEN":
            i, f = self._sem_erro(self.valor(a[1], ctx, var)), self._sem_erro(self.valor(a[2], ctx, var))
            return F(t, frozenset({c}), "(" + " AND ".join(x for x in ("" if i.sql == "NULL" else f"{col} >= {i.sql}", "" if f.sql == "NULL" else f"{col} <= {f.sql}") if x) + ")")
        if n == "DATESINPERIOD":
            f, k, u = self._sem_erro(self.valor(a[1], ctx, var)).sql, self.valor(a[2], ctx, var).sql.strip("()"), a[3][1].upper()
            if not k.startswith("-") or not k[1:].isdigit() or u not in ("DAY", "MONTH", "YEAR"):
                raise NaoTraduz("DATESINPERIOD para a frente ou com número calculado")
            i = f"({f} - {k[1:]} + 1)" if u == "DAY" else f"(add_months({f}, {int(k) * (12 if u == 'YEAR' else 1)}) + 1)"
            return faixa(i, f)
        mi, ma = self.agrega("MIN", t, col, ctx, "data").sql, self.agrega("MAX", t, col, ctx, "data").sql
        if n in ("DATESYTD", "DATESMTD", "DATESQTD"):
            if len(a) > 1:
                raise NaoTraduz(f"{n} com ano fiscal")
            return faixa(f"CAST(date_trunc('{ {'Y': 'YEAR', 'M': 'MONTH', 'Q': 'QUARTER'}[n[5]] }', {ma}) AS DATE)", ma)
        if n == "SAMEPERIODLASTYEAR":
            k, u = -1, "YEAR"
        elif n in ("DATEADD", "PARALLELPERIOD"):
            ks = self.valor(a[1], ctx, var).sql.strip("()")
            if not re.fullmatch(r"-?\d+", ks):
                raise NaoTraduz(f"{n} com número calculado")
            k, u = int(ks), a[2][1].upper()
        else:
            k, u = -1, n[8:]
        if u == "DAY":
            return faixa(f"({mi} + {k})", f"({ma} + {k})") if n != "PREVIOUSDAY" else faixa(f"({mi} - 1)", f"({mi} - 1)")
        meses = k * {"MONTH": 1, "QUARTER": 3, "YEAR": 12}.get(u, 0)
        if not meses:
            raise NaoTraduz(f"{n} em {u}")
        if n in ("PARALLELPERIOD", "PREVIOUSMONTH", "PREVIOUSYEAR"):      # período inteiro
            base = mi if n.startswith("PREV") else None
            return faixa(f"CAST(date_trunc('{u}', add_months({base or mi}, {meses})) AS DATE)",
                         f"last_day(add_months(CAST(date_trunc('{u}', {base or ma}) AS DATE), {meses + {'MONTH': 0, 'QUARTER': 2, 'YEAR': 11}[u]}))")
        fim = f"CASE WHEN {mi} < {ma} AND {ma} = last_day({ma}) THEN last_day(add_months({ma}, {meses})) ELSE add_months({ma}, {meses}) END"
        return faixa(f"add_months({mi}, {meses})", fim)


# ---------- um visual inteiro ----------

TODOS = "Todos"
COMBINACOES = "/*combinacoes*/"      # no modo "tela", a lista de combinações entra aqui na hora de consultar


def apelido_sql(s: str, usados: set) -> str:
    import unicodedata
    b = re.sub(r"[^a-z0-9]+", "_", unicodedata.normalize("NFKD", s.replace("%", " pct ")).encode("ascii", "ignore").decode().lower()).strip("_") or "coluna"
    b = ("c_" + b if b[0].isdigit() else b)[:60]
    n, i = b, 2
    while n in usados:
        n, i = f"{b}_{i}", i + 1
    usados.add(n)
    return n


def _coluna_de(tr: Tradutor, c: dict) -> tuple[str, str, str]:
    """(tabela, coluna ou nível de data, tipo)"""
    if c["t"] == "nivel":
        if not c.get("auto"):
            alvo = tr.m["tabelas"][tr._certo(c["tabela"])]["hierarquias"].get(c["nome"], {}).get(c["nivel"])
            if not alvo:
                raise NaoTraduz(f"hierarquia {c['nome']} sem o nível {c['nivel']}")
            t, n = tr._certo(c["tabela"], alvo)
            return t, n, tr._tipo(t, n)
        t, n = tr._certo(c["tabela"], c["nome"])
        nv = NIVEIS.get(c["nivel"].lower())
        if not nv:
            raise NaoTraduz(f"nível de data {c['nivel']}")
        return t, f"{n}§{nv}", "num"
    t, n = tr._certo(c["tabela"], c["nome"])
    return t, n, tr._tipo(t, n)


def _cond_sql(tr: Tradutor, c) -> tuple[str, set]:
    k = c[0]
    if k in ("and", "or"):
        a, b = _cond_sql(tr, c[1]), _cond_sql(tr, c[2])
        return f"({a[0]} {k.upper()} {b[0]})", a[1] | b[1]
    if k == "not":
        a = _cond_sql(tr, c[1])
        return f"(NOT COALESCE({a[0]}, FALSE))", a[1]
    cp = c[2] if k == "cmp" else c[1]
    if cp["t"] not in ("col", "nivel"):
        raise NaoTraduz("filtro do visual sobre o resultado de uma medida")
    t, n, _ = _coluna_de(tr, cp)
    f = ficha(t, n)
    if k == "in":
        vs = [v for v in c[2] if v is not None]
        ps = ([f"{f} IN ({', '.join(lit(v) for v in vs)})"] if vs else []) + ([f"{f} IS NULL"] if None in c[2] else [])
        return "(" + " OR ".join(ps or ["FALSE"]) + ")", {(t, n)}
    if k == "cmp":
        return (f"({f} IS NULL)" if c[3] is None else f"({f} {c[1]} {lit(c[3])})"), {(t, n)}
    v = lit(str(c[2]).lower())
    return f"({'POSITION' if k == 'contem' else 'startswith'}({v + ' IN LOWER(' + f + ')) > 0' if k == 'contem' else 'LOWER(' + f + '), ' + v + ')'})", {(t, n)}


def traduzir_visual(modelo: dict, grupos: list[dict], medidas: list[dict], filtros: list[dict] = (), escolhas: list[dict] = (), ordem: list[dict] = (),
                    fontes: dict | None = None, medidas_dax: dict | None = None, modo: str = "param", limite: int | None = None, empates: bool = False) -> dict:
    """SQL de um visual. escolhas: campos que a pessoa filtra na tela: [{campo, parametro}]. modo "param" usa :parametro
    (AI/BI e React); modo "html" calcula de uma vez "Todos" e cada valor de cada escolha, uma escolha por vez; modo "tela" calcula
    as combinações que vierem no lugar de COMBINACOES, com o período entre elas (`eixos` diz a ordem das colunas)."""
    tr = Tradutor(modelo, fontes)
    for n, d in (medidas_dax or {}).items():
        alvo = tr.medidas.get(n.lower())
        if alvo:
            modelo["tabelas"][alvo[0]]["medidas"][alvo[1]]["dax_trocado"] = d
    ctx, usados, saida, por_tab = [], set(), [], {}
    for i, g in enumerate(grupos):
        t, c, tp = _coluna_de(tr, g)
        por_tab.setdefault(t, []).append((c, f"g{i}"))
        ctx.append(F(t, frozenset({c}), f"({ficha(t, c)} IS NOT DISTINCT FROM s.g{i})", "grupo"))
        saida.append({"nome": apelido_sql(g.get("rotulo") or g.get("nivel") or g["nome"], usados), "rotulo": g.get("rotulo") or g.get("nivel") or g["nome"], "sql": f"s.g{i}",
                      "tipo": tp, "papel": "grupo", "formato": (tr._col(t, c.split("§")[0]) or {}).get("formato"), "campo": [t, c]})
    onde_tab: dict[str, list] = {}
    for f in filtros:
        for c in f["cond"] or []:
            if c[0] == "dax":                                  # filtro que o leitor não leu, escrito pelo agente em DAX
                x = tr._condicao(ler(c[1]), (), {})
                if "s.x" in x.sql:
                    raise NaoTraduz("filtro que depende do resultado de uma agregação")
                sql, alvo = x.sql, {(x.tabela, n) for n in x.colunas}
            else:
                sql, alvo = _cond_sql(tr, c)
            if len({t for t, _ in alvo}) != 1:
                raise NaoTraduz("filtro com colunas de tabelas diferentes")
            t = next(iter(alvo))[0]
            ctx.append(F(t, frozenset(n for _, n in alvo), sql))
            onde_tab.setdefault(t, []).append(sql)
    feitos, eixos, livres, tela = [], [], {}, modo == "tela"
    for i, e in enumerate(escolhas):
        t, c, _ = _coluna_de(tr, e["campo"])
        if e.get("periodo"):                                   # de/até: só quando a consulta roda na hora (React e AI/BI)
            if modo == "param":
                sql = f"({ficha(t, c)} >= CAST(:{e['parametro']}_de AS DATE) AND {ficha(t, c)} < CAST(:{e['parametro']}_ate AS DATE) + INTERVAL 1 DAY)"
                ctx.append(F(t, frozenset({c}), sql, "escolha"))
                onde_tab.setdefault(t, []).append(sql)
            elif tela:                                         # sem data no período aberto: vale tudo, também a linha sem data
                sql = f"(s.f{i}_de IS NULL OR ({ficha(t, c)} >= s.f{i}_de AND {ficha(t, c)} < s.f{i}_ate + INTERVAL 1 DAY))"
                ctx.append(F(t, frozenset({c}), sql, "escolha", f"s.f{i}_de IS NULL"))
                livres.setdefault(t, []).append((sql, f"s.f{i}_de IS NULL"))
                feitos.append((t, c, f"f{i}", e["parametro"]))
                eixos.append({"p": e["parametro"], "n": f"f{i}", "periodo": True})
            continue
        ref = f":{e['parametro']}" if modo == "param" else f"s.f{i}"
        sql = f"({ref} = '{TODOS}' OR CAST({ficha(t, c)} AS STRING) = {ref})"
        ctx.append(F(t, frozenset({c}), sql, "escolha", f"{ref} = '{TODOS}'"))
        feitos.append((t, c, f"f{i}", e["parametro"]))
        eixos.append({"p": e["parametro"], "n": f"f{i}", "periodo": False})
        livres.setdefault(t, []).append((sql, f"{ref} = '{TODOS}'"))
        if modo == "param":
            onde_tab.setdefault(t, []).append(sql)
    # c0: as linhas possíveis do visual
    tela = tela and bool(feitos)
    partes, ordem_extra, juntas = [], {}, []
    for t, cs in por_tab.items():
        tabs = {t: "t0"}

        def res(sql):
            def troca(m):
                if m.group(1) != t:
                    raise NaoTraduz("categoria calculada com coluna de outra tabela")
                return tr.fisica(t, m.group(2), tabs, res)
            return FICHA.sub(troca, sql)
        sel = [f"{res(ficha(t, c))} AS {n}" for c, n in cs]
        for c, n in cs:
            por = (tr._col(t, c) or {}).get("ordenar_por")
            if por:
                sel.append(f"{res(ficha(t, por))} AS o{n}")
                ordem_extra[n] = f"o{n}"
        onde = " AND ".join(res(x) for x in onde_tab.get(t, []))
        alvo = any(r["para"][0] == t and not r["muitos_para_muitos"] for r in modelo["relacoes"])
        if tela and t in livres:                              # a escolha é da mesma tabela da categoria: só aparece a categoria que existe com ela
            corpo = f"SELECT DISTINCT s.k AS k, {', '.join(sel)} FROM pf s JOIN {tr.cte(t)} t0 ON {' AND '.join(res(x) for x, _ in livres[t])}" + (f" WHERE {onde}" if onde else "")
            if alvo and not onde:
                corpo += f" UNION SELECT s.k, {', '.join(['NULL'] * len(sel))} FROM pf s WHERE {' AND '.join(x for _, x in livres[t])}"
            juntas.append(corpo)
            continue
        corpo = f"SELECT DISTINCT {', '.join(sel)} FROM {tr.cte(t)} t0" + (f" WHERE {onde}" if onde else "")
        soltas = [x for _, x in livres.get(t, [])] if modo == "param" else []
        if alvo and len(onde_tab.get(t, [])) == len(soltas):  # linha em branco do Power BI: fato sem par na dimensão, enquanto o filtro da tela está em Todos
            corpo += " UNION SELECT " + ", ".join(["NULL"] * len(sel)) + (f" WHERE {' AND '.join(soltas)}" if soltas else "")
        partes.append(f"({corpo}) p{len(partes)}")
    cols0 = [n for cs in por_tab.values() for _, n in cs] + list(ordem_extra.values())
    if modo == "html" and feitos:
        linhas = ["SELECT " + ", ".join(f"'{TODOS}' AS {n}" for *_, n, _ in feitos)]
        for t, c, n, _ in feitos:
            x = tr.fisica(t, c, {t: "t0"})
            linhas.append("SELECT DISTINCT " + ", ".join(f"CAST({x} AS STRING)" if n == m else f"'{TODOS}'" for *_, m, _ in feitos) + f" FROM {tr.cte(t)} t0 WHERE {x} IS NOT NULL")
        partes.append("(" + " UNION ALL ".join(linhas) + ") pf")
        cols0 += [n for *_, n, _ in feitos]
    if tela:
        dos_eixos = [x for e in eixos for x in ([e["n"], f"{e['n']}_de", f"{e['n']}_ate"] if e["periodo"] else [e["n"]])]
        partes.append("(SELECT * FROM pf) pf")
        cols0 += dos_eixos
    tr.cols = cols0 or ["um"]
    tr.cols0, tr.base = tuple(tr.cols), list(tr.cols)
    c0 = f"SELECT {', '.join(tr.cols)} FROM " + " CROSS JOIN ".join(partes) + "".join(f" JOIN ({x}) j{i} ON j{i}.k = pf.k" for i, x in enumerate(juntas)) if partes else "SELECT 1 AS um"
    if modo == "html" and feitos:
        cond = [f"({n} = '{TODOS}' OR CAST({g} AS STRING) = {n})" for t, c, n, _ in feitos for cc, g in por_tab.get(t, []) if cc == c]
        c0 += " WHERE " + " AND ".join(cond) if cond else ""
    for m in medidas:
        if m["t"] == "agg":
            t, c = tr._certo(m["tabela"], m["nome"])
            if m["func"] not in AGREGA:
                raise NaoTraduz(f"agregação {m['func']}")
            v = tr.agrega(AGREGA[m["func"]], t, ficha(t, c), tuple(ctx), tr._tipo(t, c) if m["func"] in ("MIN", "MAX") else "num")
            fm, rot = (tr._col(t, c) or {}).get("formato"), m.get("rotulo") or f"{m['nome']}"
        else:
            achada = tr.medidas.get(m["nome"].lower())
            if not achada:
                raise NaoTraduz(f"a medida [{m['nome']}] não existe no modelo")
            x = modelo["tabelas"][achada[0]]["medidas"][achada[1]]
            v = tr._sem_erro(tr.valor(ler(x["dax_trocado"]), tuple(ctx), {}) if x.get("dax_trocado") else tr.medida(*achada, tuple(ctx)))
            fm, rot = x["formato"], m.get("rotulo") or m["nome"]
        saida.append({"nome": apelido_sql(rot, usados), "rotulo": rot, "sql": v.sql, "tipo": v.tipo, "papel": "medida", "formato": fm, "campo": [m.get("tabela"), m["nome"]]})
    if not medidas and len(por_tab) > 1:
        raise NaoTraduz("tabela só com colunas de tabelas diferentes, sem medida")
    so_lista = next(iter(por_tab)) if por_tab and not medidas else None      # sem medida, nada tirava da lista o que o filtro de outra tabela exclui
    tem = tr.agrega("COUNT", so_lista, "1", tuple(ctx)).sql if so_lista and (modo != "param" and feitos or any(f.tabela != so_lista and tr.caminho(so_lista, f.tabela) is not None for f in ctx)) else ""
    med = [c for c in saida if c["papel"] == "medida"]
    escolhidas = [{"nome": f"filtro_{i + 1}", "sql": f"s.{n}"} for i, (*_, n, _) in enumerate(feitos)] if modo != "param" else []
    sel = ", ".join(f"{c['sql']} AS {c['nome']}" for c in escolhidas + saida)
    onde = " OR ".join(f"{c['sql']} IS NOT NULL" for c in med) if med and grupos else f"{tem} IS NOT NULL" if tem else ""
    ords = [c["nome"] for c in escolhidas]
    chave = {tuple(c["campo"]) + (c["papel"],): c for c in saida}
    for o in ordem or []:
        cp = o.get("campo") or {}
        if cp.get("t") in ("med", "agg"):
            c = next((x for x in med if x["campo"][1] == cp["nome"]), None)
        elif cp:
            c = chave.get((*_coluna_de(tr, cp)[:2], "grupo"))
        else:
            c = None
        if c:
            g = c["sql"][2:]
            ords.append((f"s.{ordem_extra[g]}" if g in ordem_extra else c["nome"]) + (" DESC" if o["desc"] else ""))
    for i, c in enumerate(x for x in saida if x["papel"] == "grupo"):
        o = f"s.{ordem_extra[f'g{i}']}" if f"g{i}" in ordem_extra else c["nome"]
        if o not in ords and o + " DESC" not in ords:
            ords.append(o)
    ctes = tr.sql_fontes() + ([f"pf AS (SELECT * FROM (VALUES {COMBINACOES}) AS v(k, {', '.join(dos_eixos)}))"] if tela else []) + [f"c0 AS ({c0})"] + [f"c{i + 1} AS ({e})" for i, e in enumerate(tr.etapas)]
    sql = ("WITH " + ",\n".join(ctes) + f"\nSELECT {sel}\nFROM c{tr.topo} s" + (f"\nWHERE {onde}" if onde else "")
           + (f"\nQUALIFY {'RANK' if empates else 'ROW_NUMBER'}() OVER ({'PARTITION BY ' + ', '.join(c['nome'] for c in escolhidas) + ' ' if escolhidas else ''}ORDER BY {med[0]['sql']} DESC NULLS LAST) <= {int(limite)}" if limite and med else "")
           + (f"\nORDER BY {', '.join(ords)}" if ords else ""))
    if "⟦" in sql:
        raise NaoTraduz("sobrou uma coluna sem tabela na tradução")
    return {"sql": sql, "colunas": [{k: c[k] for k in ("nome", "rotulo", "tipo", "papel", "formato")} for c in saida], "filtros": [p for *_, p in feitos], "periodos": [e["parametro"] for e in escolhas if e.get("periodo")] if modo == "param" else [],
            "tabelas": sorted(tr.usadas), "eixos": eixos}

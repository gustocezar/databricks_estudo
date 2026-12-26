#!/usr/bin/env python3
"""Muda um projeto do Power BI (.pbip) por código, sem abrir o Power BI: cria, altera ou renomeia medida e a põe na página,
em cartão, gráfico ou tabela.

  python3 powerbi_migracao/mudar.py ver      <projeto>                              tabelas, medidas e páginas do projeto
  python3 powerbi_migracao/mudar.py propor   <projeto> <pedido.yml> --nome <nome>   confere e escreve a proposta, sem tocar no projeto
  python3 powerbi_migracao/mudar.py conferir <nome ou pasta>                        a proposta é só o que o pedido manda?
  python3 powerbi_migracao/mudar.py regressao <nome ou pasta>                       o que muda nos números de todos os relatórios, com dado
                                                                                    fictício; com duas pastas de projeto, compara uma com a outra
  python3 powerbi_migracao/mudar.py aplicar  <nome ou pasta> --aprovado-por <quem>  refaz a regressão e leva a proposta aprovada ao projeto; se a
                                                                                    regressão não comparou tudo, só com --ciente
  python3 powerbi_migracao/mudar.py desfazer <nome ou pasta>                        devolve o projeto ao que era
  python3 powerbi_migracao/mudar.py exemplo                                         (re)gera powerbi_migracao/exemplo_mudanca/
  python3 powerbi_migracao/mudar.py testar                                          casos sem rede (CI)

A proposta fica em specs/.local/powerbi/mudancas/<nome>/, fora do Git, com antes/, depois/, MUDANCA.md, mudanca.diff e o
pedido. Tudo roda em arquivos: não há login, consulta nem publicação. O valor da medida não é calculado aqui: a
`regressao` usa dado fictício e mostra só o que a mudança alcança.
"""
from __future__ import annotations

import copy
import datetime
import difflib
import json
import pathlib
import re
import shutil
import sys
import tempfile
import uuid

import yaml

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path[:0] = [str(AQUI), str(RAIZ / "governanca")]
import aprovador  # noqa: E402
import dax as D  # noqa: E402
import leitor as L  # noqa: E402

FICHAS = RAIZ / "governanca" / "kpis" / "kpis.json"
PROPOSTAS = RAIZ / "specs" / ".local" / "powerbi" / "mudancas"
EXEMPLO = AQUI / "exemplo_mudanca"
PROJETO_EXEMPLO = RAIZ / "paineis_financeiros" / "powerbi" / "projeto"

REGRAS = {
    "M01": ("erro", "já existe medida ou coluna com esse nome"),
    "M02": ("erro", "o pedido aponta para algo que o projeto não tem"),
    "M03": ("erro", "a fórmula não pôde ser lida"),
    "M04": ("erro", "a fórmula usa tabela, coluna ou medida que não existe"),
    "M05": ("erro", "divisão com /: use DIVIDE, que não quebra quando o divisor é zero"),
    "M06": ("aviso", "FORMAT devolve texto: a medida não soma nem ordena"),
    "M07": ("aviso", "data fixa na fórmula: ela envelhece"),
    "M08": ("erro", "a medida depende dela mesma"),
    "M09": ("erro", "falta descrição, formato, dono ou motivo"),
    "M10": ("erro", "indicador sem ficha (governanca/kpis/FICHAS.md) e sem motivo em fora_das_fichas"),
    "M11": ("erro", "inteligência de tempo sem tabela de datas marcada no modelo"),
    "M12": ("erro", "o visual não cabe na página ou fica em cima de outro visual"),
    "M13": ("erro", "mudou algo além do pedido"),
    "M14": ("aviso", "saldo é semiaditivo: confira se a fórmula usa só o último dia"),
    "M15": ("erro", "campo desconhecido, faltando ou com quebra de linha no pedido"),
    "M16": ("aviso", "parte da fórmula precisa de revisão de uma pessoa"),
    "M17": ("aviso", "o relatório usa um modelo publicado: confira se é este, e publique o modelo antes do relatório"),
    "M18": ("erro", "o projeto tem mudanças pendentes, e o Power BI descarta fórmula editada por fora ao aplicá-las"),
    "M19": ("erro", "o visual não aceita a medida"),
    "M20": ("aviso", "a coluna não filtra a tabela da medida: o gráfico pode repetir o total em todas as linhas"),
    "M21": ("erro", "não dá para renomear com segurança"),
    "M22": ("aviso", "o nome antigo pode continuar em uso"),
    "M23": ("aviso", "unidades diferentes no mesmo eixo: a menor some"),
}
CAMPOS = {"acao", "tabela", "nome", "formula", "formato", "descricao", "pasta", "dono", "kpi", "fora_das_fichas", "cartao", "grafico", "incluir", "novo_nome"}
CAMPOS_CARTAO = {"pagina", "titulo", "posicao"}
CAMPOS_GRAFICO = {"pagina", "tipo", "por", "titulo", "posicao"}
CAMPOS_INCLUIR = {"pagina", "visual", "rotulo"}
NA_PAGINA = ("cartao", "grafico", "incluir")
ACOES = {"criar", "alterar", "renomear", *NA_PAGINA}
TIPOS = {"colunas": "clusteredColumnChart", "barras": "clusteredBarChart", "linha": "lineChart", "tabela": "tableEx"}
# onde cada visual guarda as medidas
PAPEL = {**dict.fromkeys(("clusteredColumnChart", "columnChart", "clusteredBarChart", "barChart", "lineChart", "areaChart"), "Y"), "tableEx": "Values", "pivotTable": "Values", "cardVisual": "Data"}
PALAVRAS = {"RETURN", "IN", "NOT", "VAR", "ASC", "DESC", "ORDER", "BY"}                 # antes de [x], não são tabela
SOLTAS = PALAVRAS | {"TRUE", "FALSE", "DAY", "MONTH", "QUARTER", "YEAR", "WEEK", "BOTH", "NONE", "ONEWAY", "SKIP", "DENSE", "INTEGER", "DOUBLE",
                     "STRING", "DATETIME", "CURRENCY", "BOOLEAN", "ALPHABETICAL", "KEEP", "SECOND", "MINUTE", "HOUR", "AND", "OR"}
TEMPO = {"DATEADD", "SAMEPERIODLASTYEAR", "TOTALYTD", "TOTALMTD", "TOTALQTD", "DATESYTD", "DATESMTD", "DATESQTD", "PARALLELPERIOD", "DATESINPERIOD",
         "PREVIOUSMONTH", "PREVIOUSYEAR", "PREVIOUSQUARTER", "PREVIOUSDAY", "NEXTMONTH", "NEXTYEAR", "NEXTQUARTER", "NEXTDAY"}
ULTIMO_DIA = {"LASTDATE", "LASTNONBLANK", "LASTNONBLANKVALUE", "CLOSINGBALANCEMONTH", "CLOSINGBALANCEYEAR", "CLOSINGBALANCEQUARTER", "MAX", "MAXX"}


class Erro(Exception):
    pass


class Barrado(Exception):
    """O pedido não passou nas regras; .achados diz por quê."""

    def __init__(self, achados):
        self.achados = achados
        super().__init__("\n".join(linha(a) for a in achados))


def achado(cod, onde, detalhe=""):
    return {"codigo": cod, "nivel": REGRAS[cod][0], "onde": onde, "detalhe": detalhe}


def linha(a):
    return f"{a['nivel'].upper()} {a['codigo']} · {a['onde']}: {REGRAS[a['codigo']][1]}" + (f" ({a['detalhe']})" if a["detalhe"] else "")


igual = lambda a, b: str(a).casefold() == str(b).casefold()      # noqa: E731 · o DAX não distingue maiúscula


# ---------- projeto em memória: {caminho: bytes} ----------

def carregar(pasta: pathlib.Path) -> dict[str, bytes]:
    pasta = pathlib.Path(pasta)
    if pasta.suffix.lower() == ".pbip":
        pasta = pasta.parent
    if pasta.suffix.lower() in (".pbix", ".pbit"):
        raise Erro(f"Este arquivo precisa virar projeto antes. Rode: python3 powerbi_migracao/converter.py \"{pasta}\" e aponte a pasta que ele mostrar.")
    if not pasta.is_dir():
        raise Erro(f"não achei a pasta do projeto: {pasta}")
    arq = {}
    for p in sorted(pasta.rglob("*")):
        r = p.relative_to(pasta)
        if p.is_file() and not p.is_symlink() and not {".pbi", ".git", "__pycache__"} & set(r.parts):      # .pbi é a cópia dos dados e o ajuste de cada pessoa
            arq[r.as_posix()] = p.read_bytes()
    if not any(".SemanticModel/" in k and k.endswith(".tmdl") for k in arq):
        raise Erro("A pasta não tem um modelo em TMDL (<nome>.SemanticModel/definition/*.tmdl). Salve o modelo como projeto (.pbip), em TMDL. "
                   "Se o relatório usa um modelo publicado, o modelo é outro arquivo: peça ao dono dele e ponha as duas pastas juntas.")
    return arq


def pendentes(pasta):
    """O arquivo fica em .pbi/, que o resto do código não lê."""
    return sorted(p.relative_to(pasta).as_posix() for p in pathlib.Path(pasta).rglob("unappliedChanges.json"))


def barrar_pendentes(pasta):
    if pendentes(pasta):
        raise Barrado([achado("M18", "projeto", "abra no Power BI Desktop, aplique ou descarte as mudanças e salve: " + ", ".join(pendentes(pasta)))])


def ler_json(dado: bytes):
    """Lê guardando cada número decimal como está escrito, para o arquivo voltar igual."""
    return json.loads(dado.decode("utf-8-sig"), parse_float=lambda s: f"\x01{s}\x01")


def gravar_json(dado: bytes, doc) -> bytes:
    """Escreve doc no jeito do arquivo original: marca, quebra de linha, fim e números."""
    texto = dado.decode("utf-8-sig")
    s = re.sub(r'"\\u0001([^"\\]+)\\u0001"', r"\1", json.dumps(doc, ensure_ascii=False, indent=2)) + ("\n" if texto.endswith("\n") else "")
    return (b"\xef\xbb\xbf" if dado.startswith(b"\xef\xbb\xbf") else b"") + (s.replace("\n", "\r\n") if "\r\n" in texto else s).encode("utf-8")


def modelos(arq):
    return sorted({k.split(".SemanticModel/")[0] + ".SemanticModel" for k in arq if ".SemanticModel/" in k and k.endswith(".tmdl")})


def relatorios(arq):
    return sorted({k.split(".Report/")[0] + ".Report" for k in arq if ".Report/definition/pages/" in k})


def antigos(arq):
    """Relatórios com as páginas no formato antigo (report.json), que este código lê e não escreve."""
    return sorted(k.removesuffix("/report.json") for k in arq if k.endswith(".Report/report.json") and k.removesuffix("/report.json") not in relatorios(arq))


def _um(lista, pedido, rotulo):
    if pedido:
        achou = [x for x in lista if igual(x.split("/")[-1].rsplit(".", 1)[0], pedido)]
        if not achou:
            raise Barrado([achado("M02", rotulo, f"{pedido}; há: {', '.join(x.split('/')[-1] for x in lista) or 'nenhum'}")])
        return achou[0]
    if len(lista) != 1:
        raise Barrado([achado("M02", rotulo, f"diga qual no pedido, em `{rotulo}`: {', '.join(x.split('/')[-1].rsplit('.', 1)[0] for x in lista) or 'nenhum'}")])
    return lista[0]


def ler_modelo(arq, mod):
    return L.ler_tmdl({k: v.decode("utf-8-sig") for k, v in arq.items() if k.startswith(mod + "/") and k.endswith(".tmdl")})


def paginas(arq, rel):
    """{id: página com os visuais em posição absoluta (o visual dentro de um grupo é relativo ao grupo)}"""
    base, out = f"{rel}/definition/pages/", {}
    for k in arq:
        m = re.fullmatch(re.escape(base) + r"([^/]+)/page\.json", k)
        if m:
            p = json.loads(arq[k].decode("utf-8-sig"))
            vs = {}
            for c in arq:
                if c.startswith(f"{base}{m[1]}/visuals/") and c.endswith("/visual.json"):
                    v = json.loads(arq[c].decode("utf-8-sig"))
                    vs[v["name"]] = v
            caixas = []
            for v in vs.values():
                x, y, pai, voltas = v.get("position", {}).get("x", 0), v.get("position", {}).get("y", 0), v.get("parentGroupName"), 0
                while pai in vs and voltas < 20:
                    x, y = x + vs[pai]["position"].get("x", 0), y + vs[pai]["position"].get("y", 0)
                    pai, voltas = vs[pai].get("parentGroupName"), voltas + 1
                if "visual" in v:
                    caixas.append((x, y, v["position"].get("width", 0), v["position"].get("height", 0), v["name"]))
            out[m[1]] = {"titulo": p.get("displayName", m[1]), "largura": p.get("width", 1280), "altura": p.get("height", 720), "visuais": vs, "caixas": caixas, "arquivo": k}
    return out


# ---------- fórmula ----------

def referencias(formula):
    """(colunas ou medidas citadas [(tabela|None, nome)], tabelas soltas, funções, nomes sem dono). Pelas fichas: vale mesmo sem a árvore."""
    fs = [f for f in D.fichas(formula)]
    citas, tabelas, funcoes, soltos, vars_, textos = [], [], set(), [], set(), set()
    for i, (t, v) in enumerate(fs):
        prox, ant = fs[i + 1] if i + 1 < len(fs) else ("fim", ""), fs[i - 1] if i else ("ini", "")
        if t == "txt":
            textos.add(v[1:-1].replace('""', '"').casefold())
        elif t == "tab":
            nome = v[1:-1].replace("''", "'")
            if prox[0] != "col":
                tabelas.append(nome)
        elif t == "col":
            dono = ant[1][1:-1].replace("''", "'") if ant[0] == "tab" else ant[1] if ant[0] == "nome" and ant[1].upper() not in PALAVRAS else None
            citas.append((dono, v[1:-1].replace("]]", "]")))
        elif t == "nome":
            if prox == ("op", "("):
                funcoes.add(v.upper())
            elif ant[0] == "nome" and ant[1].upper() == "VAR":
                vars_.add(v.casefold())
            elif prox[0] != "col" and v.upper() not in SOLTAS:
                soltos.append(v)
    soltos = [s for s in soltos if s.casefold() not in vars_]
    citas = [(t, n) for t, n in citas if not (t is None and n.casefold() in textos)]      # coluna criada na própria fórmula (ADDCOLUMNS e afins)
    citas = [(None if t and t.casefold() in vars_ else t, n) for t, n in citas]
    return citas, tabelas, funcoes, soltos


def medidas(m):
    return {n.casefold(): (t, n, x) for t, tb in m["tabelas"].items() for n, x in tb["medidas"].items()}


def depende(m, nome):
    """Medidas de que esta depende, direta ou indiretamente (a própria só entra se houver volta)."""
    med, vistos, fila = medidas(m), set(), [nome.casefold()]
    while fila:
        x = med.get(fila.pop())
        if not x:
            continue
        try:
            citas = referencias(x[2]["dax"])[0]
        except D.NaoTraduz:
            continue
        for _, n in citas:
            k = n.casefold()
            if k in med and k not in vistos:
                vistos.add(k)
                fila.append(k)
    return vistos


def conferir_formula(m, onde, formula):
    r, ts = [], {t.casefold(): (t, tb) for t, tb in m["tabelas"].items()}
    try:
        citas, tabelas, funcoes, soltos = referencias(formula)
        fs = D.fichas(formula)
    except D.NaoTraduz as e:
        return [achado("M03", onde, str(e))], set()
    fundo = []
    for t, v in fs:
        if t == "op" and v in "({":
            fundo.append(v)
        elif t == "op" and v in ")}" and (not fundo or fundo.pop() != {")": "(", "}": "{"}[v]):
            return [achado("M03", onde, f"{v} sobrando")], funcoes
    if fundo or not fs:
        return [achado("M03", onde, f"falta fechar {fundo[-1]}" if fundo else "fórmula vazia")], funcoes
    med = medidas(m)
    for t, n in citas:
        if t is None:
            if n.casefold() not in med:
                dona = next((x for x, tb in ts.values() if any(igual(c, n) for c in tb["colunas"])), None)
                r.append(achado("M04", onde, f"[{n}]" + (f" é coluna: escreva '{dona}'[{n}]" if dona else "")))
        elif t.casefold() not in ts:
            r.append(achado("M04", onde, f"tabela {t}"))
        elif not any(igual(n, c) for c in (*ts[t.casefold()][1]["colunas"], *ts[t.casefold()][1]["medidas"])):
            r.append(achado("M04", onde, f"'{t}'[{n}]"))
    r += [achado("M04", onde, f"tabela {t}") for t in tabelas if t.casefold() not in ts]
    soltos = sorted({s for s in soltos if s.casefold() not in ts})
    if soltos:
        r.append(achado("M16", onde, "não reconheci: " + ", ".join(soltos)))
    for i, (t, v) in enumerate(fs):
        if (t, v) == ("op", "/") and not (fs[i + 1][0] == "num" and float(fs[i + 1][1]) and (i + 2 == len(fs) or fs[i + 2][1] != "^")):
            r.append(achado("M05", onde))
            break
    if "FORMAT" in funcoes:
        r.append(achado("M06", onde))
    if any(t == "txt" and re.search(r"(19|20)\d\d-\d\d|\d\d/\d\d/(19|20)\d\d", v) for t, v in fs) or any(
            v.upper() == "DATE" and fs[i + 1:i + 2] == [("op", "(")] and fs[i + 2:i + 3] and fs[i + 2][0] == "num" for i, (t, v) in enumerate(fs) if t == "nome"):
        r.append(achado("M07", onde))
    if funcoes & TEMPO and not any(tb["data"] for tb in m["tabelas"].values()):
        r.append(achado("M11", onde, ", ".join(sorted(funcoes & TEMPO))))
    try:
        D.ler(formula)
    except D.NaoTraduz as e:
        r.append(achado("M16", onde, f"o leitor não entendeu a fórmula inteira: {e}"))
    return r, funcoes


# ---------- escrita do TMDL: mexe só no bloco da medida ----------

def nome_tmdl(n):
    return n if re.fullmatch(r"[A-Za-z_]\w*", n) else "'" + n.replace("'", "''") + "'"


class Tabela:
    """As linhas do arquivo da tabela, com a quebra e o recuo que ele já usa."""

    def __init__(self, dado: bytes, nome: str):
        self.bom = dado.startswith(b"\xef\xbb\xbf")
        texto = dado.decode("utf-8-sig")
        self.nl = "\r\n" if "\r\n" in texto else "\n"
        self.ls = texto.split(self.nl)
        self.rec = "    " if not any(x.startswith("\t") for x in self.ls) and any(x.startswith("    ") for x in self.ls) else "\t"
        self.niveis = self._niveis()
        self.ini = next(i for i, x in enumerate(self.ls) if self.niveis[i] == 0 and x.startswith("table ") and igual(L._nome(x[6:])[0], nome))
        self.fim = next((i for i in range(self.ini + 1, len(self.ls)) if self.niveis[i] == 0), len(self.ls))

    def _niveis(self):
        """Nível de cada linha; None na linha vazia e no que está entre ``` (lá o recuo não conta)."""
        out, cerca = [], False
        for x in self.ls:
            if cerca:
                cerca = x.strip() != "```"
                out.append(None)
                continue
            s = x.lstrip("\t") if self.rec == "\t" else x.lstrip(" ")
            out.append((len(x) - len(s)) // len(self.rec) if s.strip() else None)
            cerca = x.rstrip().endswith("```") and x.count("```") == 1
        return out

    def blocos(self):
        """[(início com a descrição, linha do objeto, fim)] dos filhos diretos da tabela, sem as linhas vazias do fim."""
        out, desc = [], None
        for i in range(self.ini + 1, self.fim):
            if self.niveis[i] == 1:
                if self.ls[i].strip().startswith("///"):
                    desc = i if desc is None else desc
                    continue
                f = i + 1
                while f < self.fim and (self.niveis[f] is None or self.niveis[f] > 1):
                    f += 1
                while f > i + 1 and not self.ls[f - 1].strip():
                    f -= 1
                out.append((i if desc is None else desc, i, f))
                desc = None
        return out

    def medida(self, nome):
        return next((b for b in self.blocos() if self.ls[b[1]].strip().startswith("measure ") and igual(L._nome(self.ls[b[1]].strip()[8:])[0], nome)), None)

    def bytes(self):
        return (b"\xef\xbb\xbf" if self.bom else b"") + self.nl.join(self.ls).encode("utf-8")

    def cabeca(self, nome, formula):
        r, linhas = self.rec, formula.strip().split("\n")
        if len(linhas) == 1:
            return [f"{r}measure {nome_tmdl(nome)} = {linhas[0].strip()}"]
        menor = min(len(x) - len(x.lstrip()) for x in linhas if x.strip())
        return [f"{r}measure {nome_tmdl(nome)} ="] + [(r * 3 + x[menor:].rstrip().replace("\t", "    ") if x.strip() else "") for x in linhas]

    def criar(self, nome, x):
        r = self.rec
        bloco = [f"{r}/// {x['descricao'].strip()}", *self.cabeca(nome, x["formula"]), f"{r * 2}formatString: {x['formato']}"]
        if x.get("pasta"):
            bloco.append(f"{r * 2}displayFolder: {x['pasta']}")
        bloco += [f"{r * 2}lineageTag: {uuid.uuid5(uuid.NAMESPACE_URL, 'mudar-powerbi/' + x['tabela'] + '/' + nome)}", "", f"{r * 2}annotation Dono = {x['dono']}"]
        bs = self.blocos()
        ms = [b for b in bs if self.ls[b[1]].strip().startswith("measure ")]
        if ms:
            onde, bloco = ms[-1][2], ["", *bloco]
        else:
            filho = next((b for b in bs if re.match(r"(column|partition|hierarchy|annotation|calculationGroup)\b", self.ls[b[1]].strip())), None)
            onde, bloco = (filho[0], [*bloco, ""]) if filho else (bs[-1][2] if bs else self.ini + 1, ["", *bloco])
        self.ls[onde:onde] = bloco

    def alterar(self, nome, x):
        """Troca só o que o pedido traz; o resto do bloco (identificador, pasta, anotações) fica como está."""
        a, i, f = self.medida(nome)
        r, bloco = self.rec, self.ls[i:f]
        corte = next((k for k in range(1, len(bloco)) if self.niveis[i + k] == 2 and re.match(L.PROPS, bloco[k].strip())), len(bloco))
        cab, resto, desc = bloco[:corte], bloco[corte:], self.ls[a:i]
        original = L._nome(self.ls[i].strip()[8:])[0]
        if x.get("formula"):
            cab = self.cabeca(original, x["formula"])

        def por(padrao, novo):
            k = next((k for k, y in enumerate(resto) if re.match(rf"{re.escape(r * 2)}{padrao}", y)), None)
            if k is None:
                resto.insert(0, novo) if padrao.startswith("format") else resto.extend(["", novo])
            else:
                resto[k] = novo
        if x.get("formato"):
            por(r"formatString\s*:", f"{r * 2}formatString: {x['formato']}")
        if x.get("dono"):
            por(r"annotation Dono\s*=", f"{r * 2}annotation Dono = {x['dono']}")
        if x.get("descricao"):
            desc = [f"{r}/// {x['descricao'].strip()}"]
        self.ls[a:f] = desc + cab + resto


def arquivo_da_tabela(arq, mod, tabela):
    for k, v in arq.items():
        if k.startswith(mod + "/") and k.endswith(".tmdl") and any(x.startswith("table ") and igual(L._nome(x[6:])[0], tabela) for x in v.decode("utf-8-sig").splitlines()):
            return k
    return None


# ---------- cartão na página (PBIR) ----------

def _lit(v):
    return {"expr": {"Literal": {"Value": v}}}


def _texto(s):
    return _lit("'" + s.replace("'", "''") + "'")


def _so_cartao(v):
    return "visual" in v and v["visual"].get("visualType") == "card" and not v.get("parentGroupName")


def _campo(tipo, tabela, nome):
    return {"field": {tipo: {"Expression": {"SourceRef": {"Entity": tabela}}, "Property": nome}}, "queryRef": f"{tabela}.{nome}", "nativeQueryRef": nome}


def coluna(m, texto):
    """'Tabela'[Coluna] do pedido, com o nome como está no modelo; None se não existe."""
    c = re.fullmatch(r"\s*'?([^'\[\]]+?)'?\s*\[([^\[\]]+)\]\s*", texto)
    return next(((t, n) for t, tb in m["tabelas"].items() for n in tb["colunas"] if c and igual(t, c[1]) and igual(n, c[2])), None)


def filtra(m, tabela):
    """Tabelas que um filtro nesta tabela alcança, seguindo as relações ativas."""
    vistas, fila = {tabela}, [tabela]
    while fila:
        x = fila.pop()
        for r in m["relacoes"]:
            de, para = r["de"][0], r["para"][0]
            for a, b in ((para, de), (de, para)) if r["dois_lados"] else ((para, de),):
                if r["ativa"] and a == x and b not in vistas:
                    vistas.add(b)
                    fila.append(b)
    return vistas


def tabelas_da_medida(m, nome):
    med, out = medidas(m), set()
    for k in {nome.casefold(), *depende(m, nome)}:
        try:
            citas, soltas, _, _ = referencias(med[k][2]["dax"])
        except D.NaoTraduz:
            continue
        nomes = {(t or "").casefold() for t, n in citas if n.casefold() not in med} | {t.casefold() for t in soltas}
        out |= {t for t in m["tabelas"] if t.casefold() in nomes}
    return out


def visual_novo(arq, rel, pid, pag, tabela, nome, c, tipo="card", por=()):
    """Novo visual.json, no jeito dos que a página (ou o relatório) já tem do mesmo tipo. Sem posição, entra numa linha nova, no fim da página."""
    cartao = tipo == "card"
    if cartao:
        modelo = next((v for _, v in sorted(pag["visuais"].items()) if _so_cartao(v)), None)
    else:
        todas = [pag, *(p for _, p in sorted(paginas(arq, rel).items()))]
        modelo = next((v for p in todas for _, v in sorted(p["visuais"].items()) if v.get("visual", {}).get("visualType") == tipo and not v.get("parentGroupName")), None)
    larg, alt = (modelo["position"]["width"], modelo["position"]["height"]) if modelo else (300, 112) if cartao else (1248, 272) if tipo == "tableEx" else (620, 232)
    margem = min((b[0] for b in pag["caixas"] if 0 <= b[0] < pag["largura"] / 4), default=16)      # há visual que começa fora da página
    larg = min(larg, pag["largura"] - margem)
    cresce = None
    if c.get("posicao"):
        p = c["posicao"]
        x, y, larg, alt = (float(p[k]) for k in ("x", "y", "largura", "altura"))
        x, y, larg, alt = (int(n) if n == int(n) else n for n in (x, y, larg, alt))
    else:
        x, y = margem, max((b[1] + b[3] for b in pag["caixas"]), default=8) + 8
        cresce = max(pag["altura"], y + alt + 16)
    onde = f"{pag['titulo']} › {c.get('titulo') or nome}"
    if larg <= 0 or alt <= 0 or x < 0 or y < 0 or x + larg > pag["largura"] or (not cresce and y + alt > pag["altura"]):
        raise Barrado([achado("M12", onde, f"a página tem {pag['largura']} × {pag['altura']}")])
    cima = [b[4] for b in pag["caixas"] if x < b[0] + b[2] and b[0] < x + larg and y < b[1] + b[3] and b[1] < y + alt]
    if cima:
        raise Barrado([achado("M12", onde, "em cima de " + ", ".join(cima))])
    chave = f"mudar-powerbi/{pid}/{tabela}/{nome}" + ("" if cartao else f"/{tipo}/{por}")
    vid = "m" + uuid.uuid5(uuid.NAMESPACE_URL, chave).hex[:19]
    if vid in pag["visuais"]:
        raise Barrado([achado("M12", onde, "este visual já existe na página")])
    limpa = lambda o: {k: s for k, v in (o or {}).items() if (s := [e for e in v if "selector" not in e])}      # noqa: E731 · o que é amarrado ao campo antigo não vem junto
    velho = copy.deepcopy(modelo["visual"]) if modelo else {"objects": {"categoryLabels": [{"properties": {"show": _lit("false")}}]} if cartao else {}}
    med, cols = _campo("Measure", tabela, nome), [_campo("Column", a, b) for a, b in por]
    estado = {"Values": {"projections": [*cols, med]}} if cartao or tipo == "tableEx" else {"Category": {"projections": cols}, "Y": {"projections": [med]}}
    visual = {**(velho if cartao else {}), "visualType": tipo, "query": {"queryState": estado}}
    if tipo == "lineChart":
        visual["query"]["sortDefinition"] = {"sort": [{"field": cols[0]["field"], "direction": "Ascending"}], "isDefaultSort": True}
    visual["objects"] = limpa(velho.get("objects"))
    fora = limpa(velho.get("visualContainerObjects"))
    fora.pop("subTitle", None)
    titulo = c.get("titulo") or (nome if cartao else f"{nome} por {por[0][1]}")
    fora["title"] = [{"properties": {"show": _lit("true"), "text": _texto(titulo)}}]
    visual["visualContainerObjects"] = fora
    visual.setdefault("drillFilterOtherVisuals", True)
    z = 1000 + max((v.get("position", {}).get("z", 0) for v in pag["visuais"].values()), default=0)
    esquema = next((v["$schema"] for v in pag["visuais"].values() if v.get("$schema")), "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.2.0/schema.json")
    doc = {"$schema": esquema, "name": vid, "position": {"x": x, "y": y, "width": larg, "height": alt, "z": z, "tabOrder": z}, "visual": visual}
    arq[f"{rel}/definition/pages/{pid}/visuals/{vid}/visual.json"] = (json.dumps(doc, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    if cresce and cresce != pag["altura"]:
        cresce = int(cresce) if cresce == int(cresce) else cresce
        texto = arq[pag["arquivo"]].decode("utf-8")
        novo, n = re.subn(r'("height"\s*:\s*)[\d.]+', rf"\g<1>{cresce}", texto)
        if n != 1:
            raise Barrado([achado("M12", onde, "não consegui aumentar a página; diga a `posicao` do visual")])
        arq[pag["arquivo"]] = novo.encode("utf-8")
    return vid


def titulo_do(v):
    """O título fixo de um visual, ou vazio."""
    for o in v.get("visual", {}).get("visualContainerObjects", {}).get("title", []):
        s = o.get("properties", {}).get("text", {}).get("expr", {}).get("Literal", {}).get("Value")
        if isinstance(s, str) and len(s) > 1 and s[0] == s[-1] == "'":
            return s[1:-1].replace("''", "'")
    return ""


def incluir(arq, rel, pid, pag, m, tabela, nome, c):
    """Põe a medida no fim de um gráfico ou tabela que já existe. Devolve (id do visual, avisos)."""
    onde = f"{pag['titulo']} › {c['visual']}"
    achou = [k for k, v in pag["visuais"].items() if k == c["visual"]] or [k for k, v in pag["visuais"].items() if igual(titulo_do(v), c["visual"])]
    if len(achou) != 1:
        ha = "; ".join(f"{titulo_do(v) or 'sem título'} ({k})" for k, v in sorted(pag["visuais"].items()) if v.get("visual", {}).get("visualType") in PAPEL)
        raise Barrado([achado("M02", onde, "há mais de um visual com esse título, use o id" if achou else f"visual não encontrado; há: {ha or 'nenhum que aceite medida'}")])
    vid = achou[0]
    cam = next(k for k in arq if k.startswith(f"{rel}/definition/pages/{pid}/visuals/") and k.endswith("/visual.json") and json.loads(arq[k].decode("utf-8-sig"))["name"] == vid)
    doc = ler_json(arq[cam])
    tipo, estado = doc["visual"].get("visualType") if "visual" in doc else "grupo", doc.get("visual", {}).get("query", {}).get("queryState", {})
    papel = PAPEL.get(tipo)
    if not papel or not estado.get(papel, {}).get("projections"):
        raise Barrado([achado("M19", onde, f"tipo {tipo}: use um gráfico de colunas, barras, linha ou área, uma tabela ou um cartão novo, já com campo")])
    if estado.get("Series", {}).get("projections"):
        raise Barrado([achado("M19", onde, "ele separa as cores por uma coluna (legenda), e aí só cabe uma medida")])
    lista = estado[papel]["projections"]
    med = [p["field"]["Measure"] for p in lista if "Measure" in p["field"]]
    if any(igual(x["Property"], nome) for x in med):
        raise Barrado([achado("M19", onde, "a medida já está nele")])
    lista.append({**_campo("Measure", tabela, nome), **({"displayName": c["rotulo"]} if c.get("rotulo") else {})})
    arq[cam] = gravar_json(arq[cam], doc)
    todas, pct = medidas(m), lambda n: "%" in str((todas.get(n.casefold()) or (0, 0, {}))[2].get("formato") or "")
    mistura = papel == "Y" and any(pct(x["Property"]) != pct(nome) for x in med)
    return vid, [achado("M23", onde, f"{nome} e {med[0]['Property']}")] if mistura else []


# ---------- renomear: a medida, quem a usa e todos os relatórios da pasta ----------

def trocar_no_dax(texto, tabela, velho, novo):
    """Troca [velho] e 'tabela'[velho], fora de texto e de comentário. 'Outra tabela'[velho] é coluna, e fica."""
    padrao = r"""(?s)"(?:[^"]|"")*"|//[^\n]*|--[^\n]*|/\*.*?\*/|(?P<t>'(?:[^']|'')*'|\w+)?(?P<e>\s*)\[(?P<n>[^\[\]]+)\]|'(?:[^']|'')*'"""

    def um(x):
        if x["n"] is None or not igual(x["n"], velho):
            return x[0]
        t = x["t"]
        dona = t[1:-1].replace("''", "'") if t and t[0] == "'" else t
        return x[0] if t and t.upper() not in PALAVRAS and not igual(dona, tabela) else f"{t or ''}{x['e']}[{novo}]"
    return re.sub(padrao, um, texto)


def renomear(arq, mod, tab, velho, novo):
    """Muda arq. Devolve (medidas que citavam o nome, avisos)."""
    velhos = [r for r in antigos(arq) if usa_o_modelo(arq, r, mod)]
    if velhos:
        raise Barrado([achado("M21", velho, f"as páginas de {velhos[0]} estão no formato antigo, em que não sei trocar o nome: abra e salve o projeto uma vez no Power BI Desktop, aceitando o formato novo")])
    m, usam, avisos = ler_modelo(arq, mod), [], []
    homonima = [t for t, tb in m["tabelas"].items() if any(igual(c, velho) for c in tb["colunas"])]
    if homonima:
        raise Barrado([achado("M21", velho, f"há coluna com o mesmo nome em {', '.join(homonima)}, e a fórmula não diz qual das duas é")])
    presos, textos = [], []
    for k in sorted(k for k in arq if k.startswith(mod + "/") and k.endswith(".tmdl")):
        texto, nl = arq[k].decode("utf-8-sig"), "\r\n" if b"\r\n" in arq[k] else "\n"
        ls = texto.split(nl)
        donas = [t for t in m["tabelas"] if any(x.startswith("table ") and igual(L._nome(x[6:])[0], t) for x in ls)]
        livres = set(range(len(ls)))
        for dona in donas:
            T = Tabela(arq[k], dona)
            for _, i, f in T.blocos():
                if not T.ls[i].strip().startswith("measure "):
                    continue
                livres -= set(range(i, f))
                n, resto = L._nome(ls[i].strip()[8:])
                eh = igual(n, velho) and igual(dona, tab)
                corpo = nl.join([resto, *ls[i + 1:f]])
                trocado = trocar_no_dax(corpo.replace(nl, "\n"), tab, velho, novo).split("\n")
                if trocado != corpo.split(nl) and not eh:
                    usam.append(n)
                cab = ls[i][:len(ls[i]) - len(resto)] if not eh else f"{T.rec}measure {nome_tmdl(novo)}" + re.search(r"\s*$", ls[i][:len(ls[i]) - len(resto)])[0]
                ls[i:f] = [cab + trocado[0], *trocado[1:]]
        # fora das medidas (coluna calculada, papel, grupo de cálculo, perspectiva, tradução) o código não mexe: ou está livre do nome, ou para
        for i in sorted(livres):
            x = ls[i].strip()
            if x.startswith("///") or velho.casefold() not in x.casefold():
                textos += [k] if x.startswith("///") and velho.casefold() in x.casefold() else []
                continue
            if trocar_no_dax(x, tab, velho, "\0") != x or re.match(rf"\w+\s+({re.escape(nome_tmdl(velho))}|{re.escape(velho)})\s*([:=]|$)", x, re.I):
                presos.append(f"{k.split('/')[-1]} linha {i + 1}")
        arq[k] = (b"\xef\xbb\xbf" if arq[k].startswith(b"\xef\xbb\xbf") else b"") + nl.join(ls).encode("utf-8")
    if presos:
        raise Barrado([achado("M21", velho, "o nome é usado fora das medidas, onde este código não mexe: " + ", ".join(presos[:6]))])
    qv, qn = f"{tab}.{velho}", f"{tab}.{novo}"
    for k in sorted(k for k in arq if ".Report/" in k and k.endswith(".json")):
        if not usa_o_modelo(arq, k.split(".Report/")[0] + ".Report", mod):
            continue
        try:
            doc = ler_json(arq[k])
        except ValueError:
            continue
        mexeu = _renomear_no_json(doc, {}, tab, velho, novo, qv, qn)
        sobra = _sobras(doc, tab, velho, qv)
        if sobra and not igual(velho, novo):
            raise Barrado([achado("M21", velho, f"não sei trocar o nome em {k}: {sobra[0]}")])
        if mexeu:
            arq[k] = gravar_json(arq[k], doc)
    alvo = velho.casefold()
    textos += [k for k in sorted(arq) if (k.startswith(mod + "/") or ".Report/" in k) and k.endswith((".tmdl", ".json", ".dax")) and k not in textos
               and _cita_solto(arq[k].decode("utf-8-sig", "replace").casefold(), alvo, novo.casefold())]
    if textos:
        avisos.append(achado("M22", velho, "em texto, título ou consulta salva, que o código não troca: " + ", ".join(sorted(set(textos))[:6])))
    avisos.append(achado("M22", velho, "relatório fora desta pasta que usa este modelo, painel ou Excel ligado a ele quebra: confira antes de publicar"))
    return sorted(usam), avisos


def _cita_solto(texto, velho, novo):
    texto = texto.replace(novo, "") if velho in novo else texto
    return re.search(rf"(?<!\w){re.escape(velho)}(?!\w)", texto) is not None


def usa_o_modelo(arq, rel, mod):
    ref = json.loads(arq.get(f"{rel}/definition.pbir", b"{}").decode("utf-8-sig")).get("datasetReference", {})
    return bool(ref.get("byConnection")) or (ref.get("byPath") or {}).get("path", "").rstrip("/").split("/")[-1] == mod.split("/")[-1]


def _e_a_medida(campo, apelidos, tab, velho):
    ref = (campo.get("Expression") or {}).get("SourceRef", {}) if isinstance(campo, dict) else {}
    return igual(ref.get("Entity") or apelidos.get(ref.get("Source")), tab) and igual(campo.get("Property"), velho)


def _renomear_no_json(n, apelidos, tab, velho, novo, qv, qn) -> int:
    """Troca o campo e as referências a ele (queryRef, nativeQueryRef, metadata e o rótulo igual ao nome). O apelido da tabela vem do From do filtro."""
    if isinstance(n, list):
        return sum(_renomear_no_json(x, apelidos, tab, velho, novo, qv, qn) for x in n)
    if not isinstance(n, dict):
        return 0
    if isinstance(n.get("From"), list):
        apelidos = {**apelidos, **{x.get("Name"): x.get("Entity") for x in n["From"] if isinstance(x, dict)}}
    c = 0
    if isinstance(n.get("field"), dict) and _e_a_medida(n["field"].get("Measure"), apelidos, tab, velho):
        for k in ("nativeQueryRef", "displayName"):
            if igual(n.get(k), velho):
                n[k], c = novo, c + 1
    if _e_a_medida(n.get("Measure"), apelidos, tab, velho):
        n["Measure"]["Property"], c = novo, c + 1
    for k, v in n.items():
        if k in ("queryRef", "metadata") and igual(v, qv):
            n[k], c = qn, c + 1
        else:
            c += _renomear_no_json(v, apelidos, tab, velho, novo, qv, qn)
    return c


def _sobras(n, tab, velho, qv, onde="") -> list[str]:
    """O que ainda aponta para o nome antigo num formato que a troca não conhece."""
    if isinstance(n, list):
        return [s for x in n for s in _sobras(x, tab, velho, qv, onde)]
    if isinstance(n, dict):
        med = n.get("Measure")
        # com outra tabela escrita, a referência já estava quebrada antes: fica como está e entra no aviso M22
        r = [onde or "campo"] if isinstance(med, dict) and igual(med.get("Property"), velho) and not (med.get("Expression") or {}).get("SourceRef", {}).get("Entity") else []
        return r + [s for k, v in n.items() for s in _sobras(v, tab, velho, qv, k)]
    if isinstance(n, str) and (re.search(re.escape(qv) + r"(?=$|[),\]])", n, re.I) and onde not in ("Value", "displayName") or onde == "expression" and trocar_no_dax(n, tab, velho, "\0") != n):
        return [onde]
    return []


# ---------- pedido ----------

def _posicao_ok(p):
    return p is None or isinstance(p, dict) and set(p) == {"x", "y", "largura", "altura"} and all(isinstance(n, (int, float)) and not isinstance(n, bool) for n in p.values())


def conferir_pedido(ped) -> list[dict]:
    if not isinstance(ped, dict) or not isinstance(ped.get("mudancas"), list) or not ped["mudancas"]:
        return [achado("M15", "pedido", "faltam as `mudancas`")]
    r = [achado("M15", "pedido", k) for k in ped if k not in ("motivo", "modelo", "relatorio", "mudancas")]
    if not str(ped.get("motivo") or "").strip():
        r.append(achado("M09", "pedido", "motivo"))
    for i, x in enumerate(ped["mudancas"], 1):
        if not isinstance(x, dict):
            r.append(achado("M15", f"mudança {i}", "não é um bloco de campos"))
            continue
        onde = str(x.get("nome") or f"mudança {i}")
        r += [achado("M15", onde, k) for k in x if k not in CAMPOS]
        if x.get("acao") not in ACOES:
            r.append(achado("M15", onde, f"acao: {x.get('acao')}; use {', '.join(sorted(ACOES))}"))
        if not x.get("nome"):
            r.append(achado("M15", onde, "nome"))
        c = x.get("cartao")
        if c is not None and (not isinstance(c, dict) or set(c) - CAMPOS_CARTAO or not c.get("pagina") or (
                not _posicao_ok(c.get("posicao")))):
            r.append(achado("M15", onde, "cartao: pagina, titulo e posicao (x, y, largura, altura)"))
            c = None
        g, inc = x.get("grafico"), x.get("incluir")
        por = g.get("por") if isinstance(g, dict) else None
        por = [por] if isinstance(por, str) else por
        if g is not None and (not isinstance(g, dict) or set(g) - CAMPOS_GRAFICO or not g.get("pagina") or g.get("tipo") not in TIPOS or not _posicao_ok(g.get("posicao"))
                              or not isinstance(por, list) or not por or not all(isinstance(k, str) for k in por) or (len(por) > 1 and g["tipo"] != "tabela")):
            r.append(achado("M15", onde, f"grafico: pagina, tipo ({', '.join(TIPOS)}), por (Tabela[Coluna]; mais de uma, só na tabela), titulo e posicao"))
            g = None
        if inc is not None and (not isinstance(inc, dict) or set(inc) - CAMPOS_INCLUIR or not inc.get("pagina") or not inc.get("visual")):
            r.append(achado("M15", onde, "incluir: pagina, visual (título ou id) e rotulo"))
            inc = None
        for k, v in [*((k, x.get(k)) for k in CAMPOS - {"formula", *NA_PAGINA}), *((f"{b}.{k}", v) for b, d in (("cartao", c), ("grafico", g), ("incluir", inc)) for k, v in (d or {}).items() if k not in ("posicao", "por"))]:
            if v is not None and (not isinstance(v, str) or re.search(r"[\x00-\x1f\x7f\u2028\u2029]", v)):      # uma quebra viraria outra linha do modelo
                r.append(achado("M15", onde, f"{k}: use um texto numa linha só"))
        if x.get("formula") is not None and (not isinstance(x["formula"], str) or "```" in x["formula"]):
            r.append(achado("M15", onde, "formula: use texto, sem ```"))
        if any(isinstance(x.get(k), str) and re.search(r"[\[\]]", x[k]) for k in ("nome", "novo_nome")):
            r.append(achado("M15", onde, "o nome não pode ter colchete"))
        if x.get("acao") == "criar":
            faltam = [k for k in ("tabela", "formula") if not x.get(k)]
            r += [achado("M15", onde, ", ".join(faltam))] if faltam else []
            faltam = [k for k in ("descricao", "formato", "dono") if not str(x.get(k) or "").strip()]
            r += [achado("M09", onde, ", ".join(faltam))] if faltam else []
            fic = {k["id"]: k for k in json.loads(FICHAS.read_text(encoding="utf-8"))}
            if x.get("kpi") not in fic and not str(x.get("fora_das_fichas") or "").strip():
                r.append(achado("M10", onde, str(x.get("kpi") or "")))
        if x.get("acao") == "alterar" and not any(x.get(k) for k in ("formula", "formato", "descricao", "dono")):
            r.append(achado("M15", onde, "alterar o quê? formula, formato, descricao ou dono"))
        if x.get("acao") in NA_PAGINA and not x.get(x["acao"]):
            r.append(achado("M15", onde, x["acao"]))
        if x.get("acao") == "renomear" and (not x.get("novo_nome") or x["novo_nome"] == x.get("nome")):
            r.append(achado("M15", onde, "novo_nome"))
        if x.get("acao") == "renomear" and len(ped["mudancas"]) > 1:
            r.append(achado("M15", onde, "renomear vai sozinho no pedido, para a revisão ver só isso"))
        if x.get("acao") == "criar" and x.get("novo_nome"):
            r.append(achado("M15", onde, "não vale em criar: novo_nome"))
        if x.get("acao") in ACOES - {"criar"}:
            valem = {"alterar": CAMPOS - {"pasta", "kpi", "fora_das_fichas", "novo_nome"}, "renomear": {"acao", "tabela", "nome", "novo_nome"}}
            sobra = [k for k in CAMPOS - valem.get(x["acao"], {"acao", "tabela", "nome", x["acao"]}) if x.get(k)]
            r += [achado("M15", onde, f"não vale em {x['acao']}: {', '.join(sorted(sobra))}")] if sobra else []
    return r


def montar(antes: dict[str, bytes], ped: dict) -> tuple[dict[str, bytes], list[dict], list[dict]]:
    """(depois, avisos, resumo). Levanta Barrado se alguma regra de erro pega."""
    r = conferir_pedido(ped)
    if r:
        raise Barrado(r)
    arq, avisos, resumo = dict(antes), [], []
    mod = _um(modelos(arq), ped.get("modelo"), "modelo")
    rel = _um(relatorios(arq), ped.get("relatorio"), "relatorio") if any(x.get(k) for x in ped["mudancas"] for k in NA_PAGINA) else None
    if rel:
        ref = json.loads(arq[f"{rel}/definition.pbir"].decode("utf-8-sig")).get("datasetReference", {})
        if ref.get("byConnection"):
            avisos.append(achado("M17", rel.split("/")[-1]))
        elif (ref.get("byPath") or {}).get("path", "").rstrip("/").split("/")[-1] != mod.split("/")[-1]:
            raise Barrado([achado("M02", "relatorio", f"{rel} não usa o modelo {mod}")])
    for x in ped["mudancas"]:
        x, m = dict(x), ler_modelo(arq, mod)
        nome, med, r, funcoes = x["nome"], medidas(m), [], set()
        atual = med.get(nome.casefold())
        if x["acao"] == "criar":
            tab = next((t for t in m["tabelas"] if igual(t, x["tabela"])), None)
            if not tab:
                raise Barrado([achado("M02", nome, f"tabela {x['tabela']}")])
            if atual or any(igual(c, nome) for c in m["tabelas"][tab]["colunas"]):
                raise Barrado([achado("M01", nome, f"na tabela {atual[0] if atual else tab}")])
            x["tabela"] = tab
        else:
            if not atual or (x.get("tabela") and not igual(x["tabela"], atual[0])):
                raise Barrado([achado("M02", nome, "medida não encontrada" + (f" em {x['tabela']}" if x.get("tabela") else ""))])
            tab, nome = atual[0], atual[1]
        if x["acao"] == "renomear":
            novo, outra = x["novo_nome"], med.get(x["novo_nome"].casefold())
            if (outra and outra != atual) or any(igual(c, novo) for c in m["tabelas"][tab]["colunas"]):
                raise Barrado([achado("M01", novo, f"na tabela {outra[0] if outra else tab}")])
            usam, r = renomear(arq, mod, tab, nome, novo)
            visuais = [f"{k.split('.Report/')[0]}: {k.split('/definition/')[-1]}" for k in sorted(arq) if ".Report/" in k and arq[k] != antes[k]]
            resumo.append({"acao": "renomear", "tabela": tab, "nome": nome, "pedido": x, "antes": atual[2], "usam": usam, "visuais": visuais, "novos": [], "paginas": []})
            avisos += r
            continue
        if x.get("formula"):
            r, funcoes = conferir_formula(m, nome, x["formula"])
            fic = {k["id"]: k for k in json.loads(FICHAS.read_text(encoding="utf-8"))}.get(x.get("kpi"))
            if fic and fic["aditividade"] == "semiaditivo" and not funcoes & ULTIMO_DIA:
                r.append(achado("M14", nome))
        erros = [a for a in r if a["nivel"] == "erro"]
        if erros:
            raise Barrado(erros)
        avisos += r
        usam = sorted(n for k, (_, n, _) in med.items() if k != nome.casefold() and nome.casefold() in depende(m, n)) if x["acao"] == "alterar" else []
        if x["acao"] in ("criar", "alterar"):
            cam = arquivo_da_tabela(arq, mod, tab)
            t = Tabela(arq[cam], tab)
            getattr(t, x["acao"])(nome, x)
            arq[cam] = t.bytes()
            m2 = ler_modelo(arq, mod)
            if nome.casefold() in depende(m2, nome):
                raise Barrado([achado("M08", nome)])
        novos, onde_entra = [], []
        for bloco in (b for b in NA_PAGINA if x.get(b)):
            c, ps, m2 = x[bloco], paginas(arq, rel), ler_modelo(arq, mod)
            ids = [k for k, p in ps.items() if igual(p["titulo"], c["pagina"]) or k == c["pagina"]]
            if len(ids) != 1:
                raise Barrado([achado("M02", nome, f"página {c['pagina']}: {'há mais de uma, use o id' if ids else 'há ' + ', '.join(p['titulo'] for p in ps.values())}")])
            pag, cols = ps[ids[0]], []
            if bloco == "incluir":
                vid, r = incluir(arq, rel, ids[0], pag, m2, tab, nome, c)
                avisos += r
            else:
                for txt in ([c["por"]] if isinstance(c.get("por"), str) else c.get("por") or []):
                    cols.append(coluna(m2, txt))
                    if not cols[-1]:
                        raise Barrado([achado("M02", nome, f"coluna {txt}")])
                    usa = tabelas_da_medida(m2, nome)
                    if usa and not usa & filtra(m2, cols[-1][0]):
                        avisos.append(achado("M20", nome, f"{cols[-1][0]}[{cols[-1][1]}] e {', '.join(sorted(usa))}"))
                vid = visual_novo(arq, rel, ids[0], pag, tab, nome, c, TIPOS[c["tipo"]] if bloco == "grafico" else "card", tuple(cols))
            novos.append({"bloco": bloco, "pagina": ids[0], "visual": vid, "colunas": cols})
            onde_entra.append(pag["titulo"])
        visuais = []
        if x["acao"] == "alterar":
            alvo = {nome.casefold(), *(u.casefold() for u in usam)}
            for rr in relatorios(antes):
                for p in paginas(antes, rr).values():
                    n = sum(any(f'"Property": {json.dumps(a, ensure_ascii=False)}'.casefold() in json.dumps(v, ensure_ascii=False).casefold() for a in alvo) for v in p["visuais"].values())
                    if n:
                        visuais.append(f"{rr.split('/')[-1].rsplit('.', 1)[0]} › {p['titulo']}: {n}")
            visuais += [f"{rr.split('/')[-1].rsplit('.', 1)[0]}: páginas no formato antigo, veja o efeito na regressão" for rr in antigos(antes)]
        resumo.append({"acao": x["acao"], "tabela": tab, "nome": nome, "pedido": x, "antes": atual[2] if atual else None, "usam": usam, "visuais": visuais, "novos": novos, "paginas": onde_entra})
    fora = alem_do_pedido(antes, arq, ped, resumo, mod, rel)
    if fora:
        raise Barrado([achado("M13", "projeto", x) for x in fora])
    return arq, avisos, resumo


def alem_do_pedido(antes, depois, ped, resumo, mod, rel) -> list[str]:
    """Lê os dois projetos de novo e aponta toda diferença que o pedido não explica. Não usa o que a escrita anotou sobre si mesma."""
    if ped["mudancas"][0]["acao"] == "renomear":
        return alem_do_renomear(antes, depois, mod, resumo[0]["tabela"], resumo[0]["nome"], ped["mudancas"][0]["novo_nome"])
    fora, a, d = [], ler_modelo(antes, mod), ler_modelo(depois, mod)
    pedidas = {x["nome"].casefold(): x for x in ped["mudancas"] if x["acao"] in ("criar", "alterar")}
    junta = lambda s: " ".join(str(s or "").split())      # noqa: E731
    for t in sorted({*a["tabelas"], *d["tabelas"]}):
        ta, td = a["tabelas"].get(t), d["tabelas"].get(t)
        if not ta or not td or {k: v for k, v in ta.items() if k != "medidas"} != {k: v for k, v in td.items() if k != "medidas"}:
            fora.append(f"tabela {t}")
            continue
        for n in sorted({*ta["medidas"], *td["medidas"]}):
            ma, md, x = ta["medidas"].get(n), td["medidas"].get(n), pedidas.get(n.casefold())
            if ma == md and not x:
                continue
            if not x or not md or (x["acao"] == "criar") != (ma is None):
                fora.append(f"medida {n}")
                continue
            quer = {"dax": x.get("formula"), "formato": x.get("formato"), "descricao": x.get("descricao")}
            for k, v in quer.items():
                certo = v if v is not None else (ma or {}).get(k)
                if junta(md[k]).strip('"') != junta(certo).strip('"'):
                    fora.append(f"medida {n}: {k}")
            if md["oculta"] != bool((ma or {}).get("oculta")):
                fora.append(f"medida {n}: visibilidade")
    if {k: v for k, v in a.items() if k != "tabelas"} != {k: v for k, v in d.items() if k != "tabelas"}:
        fora.append("relações, parâmetros ou papéis do modelo")
    fora += [f"medida {x['nome']} não entrou" for x in ped["mudancas"] if x["acao"] == "criar" and x["nome"].casefold() not in medidas(d)]
    podem = {arquivo_da_tabela(antes, mod, x["tabela"]) for x in resumo if x["acao"] in ("criar", "alterar")}
    novos, cresce, incluidos = set(), {}, {}
    for x in resumo:
        medida = {"Measure": {"Expression": {"SourceRef": {"Entity": x["tabela"]}}, "Property": x["nome"]}}
        for v in x["novos"]:
            base = f"{rel}/definition/pages/{v['pagina']}"
            if v["bloco"] == "incluir":
                incluidos.setdefault(next((k for k in antes if k.startswith(base + "/visuals/") and k.endswith("/visual.json") and json.loads(antes[k].decode("utf-8-sig"))["name"] == v["visual"]), ""), []).append(medida)
                continue
            k = f"{base}/visuals/{v['visual']}/visual.json"
            novos.add(k)
            cresce[base + "/page.json"] = 1
            vis = json.loads(depois.get(k, b"{}")).get("visual", {})
            campos = [p.get("field") for e in vis.get("query", {}).get("queryState", {}).values() for p in e.get("projections", [])]
            tipo = TIPOS[x["pedido"]["grafico"]["tipo"]] if v["bloco"] == "grafico" else "card"
            if campos != [*({"Column": {"Expression": {"SourceRef": {"Entity": a}}, "Property": b}} for a, b in v["colunas"]), medida] or vis.get("visualType") != tipo:
                fora.append(f"o visual novo de {x['nome']} mostra outro campo ou é de outro tipo")
    for k in sorted({*antes, *depois}):
        if antes.get(k) == depois.get(k) or k in podem or (k in novos and k not in antes):
            continue
        if k in cresce and k in antes and k in depois:
            ja, jd = json.loads(antes[k]), json.loads(depois[k])
            if {y: v for y, v in ja.items() if y != "height"} == {y: v for y, v in jd.items() if y != "height"} and jd["height"] > ja["height"]:
                continue
        if k in incluidos and k in depois and _so_incluiu(json.loads(antes[k].decode("utf-8-sig")), json.loads(depois[k].decode("utf-8-sig")), incluidos[k]):
            continue
        fora.append(f"arquivo {k}")
    fora += [f"a medida não entrou em {k}" for k in incluidos if antes.get(k) == depois.get(k)]
    # nos arquivos das tabelas, fora do bloco das medidas pedidas, nenhuma linha muda (o leitor não vê comentário nem propriedade que não conhece)
    for k in sorted(podem):
        if _sem_as_pedidas(antes[k], a, pedidas) != _sem_as_pedidas(depois[k], d, pedidas):
            fora.append(f"linhas de outro objeto em {k}")
    return fora


def _so_incluiu(a, d, medidas_novas) -> bool:
    """d é a, com as medidas pedidas no fim da lista de um papel, e mais nada."""
    ea, ed = a["visual"]["query"]["queryState"], d["visual"]["query"]["queryState"]
    papel = PAPEL.get(a["visual"].get("visualType"))
    if papel not in ea or papel not in ed:
        return False
    n = len(ea[papel]["projections"])
    entrou = ed[papel]["projections"][n:]
    ed[papel]["projections"] = ed[papel]["projections"][:n]
    return a == d and [p["field"] for p in entrou] == medidas_novas


def alem_do_renomear(antes, depois, mod, tab, velho, novo) -> list[str]:
    """Só o nome mudou? Compara as fórmulas ficha por ficha, os textos linha a linha e os JSON valor por valor."""
    fora, a, d = [], ler_modelo(antes, mod), ler_modelo(depois, mod)
    fichas = lambda s, t: [(k, v if k in ("txt", "num") else v.casefold()) for k, v in D.fichas(s)] if not t else [      # noqa: E731
        (k, f"[{novo}]".casefold() if k == "col" and igual(v, f"[{velho}]") else v if k in ("txt", "num") else v.casefold()) for k, v in D.fichas(s)]
    for t in sorted({*a["tabelas"], *d["tabelas"]}):
        ma, md = a["tabelas"].get(t, {}).get("medidas", {}), d["tabelas"].get(t, {}).get("medidas", {})
        quer = [novo if igual(n, velho) and igual(t, tab) else n for n in ma]
        if quer != list(md):
            fora.append(f"lista de medidas de {t}")
            continue
        for n, q in zip(ma, quer):
            if {k: v for k, v in ma[n].items() if k != "dax"} != {k: v for k, v in md[q].items() if k != "dax"}:
                fora.append(f"medida {q}")
            try:
                if fichas(ma[n]["dax"], True) != fichas(md[q]["dax"], False):
                    fora.append(f"fórmula de {q}")
            except D.NaoTraduz:
                if trocar_no_dax(ma[n]["dax"], tab, velho, novo) != md[q]["dax"]:
                    fora.append(f"fórmula de {q}")
    if {*antes} != {*depois}:
        fora.append("lista de arquivos")
    formas = sorted({velho, nome_tmdl(velho)}, key=len, reverse=True)
    corta = re.compile("|".join(map(re.escape, formas)), re.I)
    ou = "(?:" + "|".join(map(re.escape, sorted({*formas, novo, nome_tmdl(novo)}, key=len, reverse=True))) + ")"
    for k in sorted({*antes} & {*depois}):
        if antes[k] == depois[k]:
            continue
        la, ld = antes[k].decode("utf-8-sig").split("\n"), depois[k].decode("utf-8-sig").split("\n")
        if not k.endswith((".tmdl", ".json")) or len(la) != len(ld) or antes[k][:3] == b"\xef\xbb\xbf" != depois[k][:3]:
            fora.append(f"arquivo {k}")
            continue
        for x, y in zip(la, ld):
            if x != y and not re.fullmatch(ou.join(map(re.escape, corta.split(x))), y, re.I):
                fora.append(f"linha de outro assunto em {k}")
                break
        if k.endswith(".json"):
            fora += [f"{k}: {c}" for c in _trocas(json.loads(antes[k].decode("utf-8-sig")), json.loads(depois[k].decode("utf-8-sig"))) if c not in ("Property", "queryRef", "nativeQueryRef", "displayName", "metadata")]
    return fora


def _trocas(a, d, onde="raiz"):
    """Nome do campo de cada valor que difere."""
    if isinstance(a, dict) and isinstance(d, dict) and list(a) == list(d):
        return [s for k in a for s in _trocas(a[k], d[k], k)]
    if isinstance(a, list) and isinstance(d, list) and len(a) == len(d):
        return [s for x, y in zip(a, d) for s in _trocas(x, y, onde)]
    return [] if a == d else [onde]


def _sem_as_pedidas(dado, m, pedidas):
    texto = dado.decode("utf-8-sig")
    tabelas = [n for n in m["tabelas"] if any(x.startswith("table ") and igual(L._nome(x[6:])[0], n) for x in texto.splitlines())]
    tirar = set()
    for n in tabelas:
        t = Tabela(dado, n)
        for a, i, f in t.blocos():
            if t.ls[i].strip().startswith("measure ") and L._nome(t.ls[i].strip()[8:])[0].casefold() in pedidas:
                tirar |= set(range(a, f))
    return [x for i, x in enumerate(texto.splitlines()) if i not in tirar and x.strip()], b"\r\n" in dado, dado.startswith(b"\xef\xbb\xbf")


# ---------- documentos ----------

def _md(s):
    return str(s).replace("|", "\\|").replace("<", "&lt;").replace("\n", " ")


def diferenca(antes, depois) -> str:
    o = []
    for k in sorted({*antes, *depois}):
        if antes.get(k) != depois.get(k):
            a, d = (x.get(k, b"").decode("utf-8-sig").splitlines() for x in (antes, depois))
            o += list(difflib.unified_diff(a, d, f"antes/{k}" if k in antes else "/dev/null", f"depois/{k}", lineterm=""))
    return "\n".join(o) + "\n"


def documento(ped, avisos, resumo, antes, depois) -> str:
    o = ["# Mudança proposta no Power BI", "", f"**Motivo:** {_md(ped['motivo'])}", "", "| O que | Medida | Tabela | Dono | Página |", "|---|---|---|---|---|"]
    rot = {"criar": "medida nova", "alterar": "medida alterada", "cartao": "cartão novo", "grafico": "gráfico novo", "incluir": "medida em visual que já existe", "renomear": "medida renomeada"}
    for x in resumo:
        o.append(f"| {rot[x['acao']]} | {_md(x['nome'])} | {_md(x['tabela'])} | {_md(x['pedido'].get('dono') or '—')} | {_md(', '.join(dict.fromkeys(x['paginas'])) or '—')} |")
    for x in resumo:
        p = x["pedido"]
        o += ["", f"## {_md(x['nome'])}", ""]
        for k, rotulo, velho in (("descricao", "Descrição", "descricao"), ("formato", "Formato", "formato")):
            if p.get(k):
                o.append(f"- **{rotulo}:** {_md(p[k])}" + (f" (antes: {_md(x['antes'][velho] or 'vazio')})" if x["antes"] else ""))
        if x["acao"] == "criar":
            o.append(f"- **Ficha do KPI:** {_md(p.get('kpi') or 'fora das fichas: ' + p['fora_das_fichas'])}")
        if p.get("formula"):
            if x["antes"]:
                o += ["", "Antes:", "", "```dax", x["antes"]["dax"], "```", "", "Depois:"]
            o += ["", "```dax", p["formula"].strip(), "```"]
        for v in x["novos"]:
            c = p[v["bloco"]]
            if v["bloco"] == "incluir":
                o.append(f"- **Entra no visual:** {_md(c['visual'])}, na página {_md(c['pagina'])}")
            else:
                o.append(f"- **Visual novo:** {c.get('tipo', 'cartão')}, na página {_md(c['pagina'])}" + (f", por {_md(', '.join(b for _, b in v['colunas']))}" if v["colunas"] else ""))
        if x["acao"] == "renomear":
            o += [f"- **Novo nome:** {_md(p['novo_nome'])}", "", "**O valor não muda:** só o nome.", "", f"**Medidas que usam este nome, já corrigidas:** {', '.join(map(_md, x['usam'])) or 'nenhuma'}.", "",
                  f"**Arquivos de relatório corrigidos:** {len(x['visuais'])}."]
        if x["acao"] == "alterar":
            o += ["", f"**Também mudam de valor:** {', '.join(map(_md, x['usam'])) or 'nenhuma outra medida'}." if p.get("formula") else "**O valor não muda:** a fórmula é a mesma.", "",
                  "**Visuais que mostram estas medidas:** " + ("; ".join(map(_md, x["visuais"])) or "nenhum") + "."]
    o += ["", "## Para a revisão", ""] + ([f"- {_md(linha(a))}" for a in avisos] or ["- Nenhum aviso das regras."])
    o += ["", "## Arquivos", ""] + [f"- {'novo' if k not in antes else 'alterado'}: `{k}`" for k in sorted(depois) if antes.get(k) != depois[k]]
    o += ["", "## O que falta conferir", "", "- O valor: ele não é calculado aqui. Abra o projeto no Power BI, atualize e compare com a fonte.",
          "- A aparência dos visuais, pelo mesmo caminho.", "- A linha a linha está em `mudanca.diff`.", ""]
    return "\n".join(o)


# ---------- comandos ----------

def pasta_da(nome: str) -> pathlib.Path:
    p = pathlib.Path(nome)
    if p.is_dir() and (p / "pedido.yml").exists():
        return p
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", nome):
        raise Erro("use um nome simples, em minúsculas, como `taxa_recuperacao` (sem o nome real da base)")
    return PROPOSTAS / nome


def gravar(raiz, arq):
    for k, v in arq.items():
        p = raiz / k
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(v)


def propor(projeto, pedido, saida: pathlib.Path) -> dict:
    if saida.exists():
        raise Erro(f"já existe uma proposta em {saida}: use outro --nome")
    projeto = pathlib.Path(projeto).resolve()
    projeto = projeto.parent if projeto.suffix.lower() == ".pbip" else projeto
    barrar_pendentes(projeto)
    antes, texto = carregar(projeto), pathlib.Path(pedido).read_text(encoding="utf-8")
    ped = yaml.safe_load(texto)
    depois, avisos, resumo = montar(antes, ped)
    gravar(saida / "antes", antes)
    gravar(saida / "depois", depois)
    (saida / "pedido.yml").write_text(texto, encoding="utf-8")
    (saida / "MUDANCA.md").write_text(documento(ped, avisos, resumo, antes, depois), encoding="utf-8")
    (saida / "mudanca.diff").write_text(diferenca(antes, depois), encoding="utf-8")
    (saida / "projeto.json").write_text(json.dumps({"projeto": str(projeto)}, ensure_ascii=False) + "\n", encoding="utf-8")
    return {"avisos": avisos, "resumo": resumo}


def conferir(saida: pathlib.Path) -> list[str]:
    """Refaz a proposta a partir de antes/ e do pedido: depois/, o documento e a diferença têm de ser iguais."""
    if not (saida / "pedido.yml").exists():
        raise Erro(f"não achei a proposta em {saida}")
    antes, depois, ped = carregar(saida / "antes"), carregar(saida / "depois"), yaml.safe_load((saida / "pedido.yml").read_text(encoding="utf-8"))
    try:
        certo, avisos, resumo = montar(antes, ped)
    except Barrado as e:
        return [linha(a) for a in e.achados]
    ruins = [f"M13: {k} não é o que o pedido gera" for k in sorted({*certo, *depois}) if certo.get(k) != depois.get(k)]
    for nome, texto in (("MUDANCA.md", documento(ped, avisos, resumo, antes, certo)), ("mudanca.diff", diferenca(antes, certo))):
        if not (saida / nome).exists() or (saida / nome).read_text(encoding="utf-8") != texto:
            ruins.append(f"M13: {nome} não é o que o pedido gera")
    return ruins


def regressao(saida) -> dict:
    """Os números de antes/ e depois/ da proposta, com o mesmo dado fictício. Grava REGRESSAO.md na proposta."""
    import regressao as R
    ruins = conferir(saida)
    if ruins:
        raise Erro("a proposta não confere:\n" + "\n".join(ruins))
    r = R.comparar_pastas(carregar(saida / "antes"), carregar(saida / "depois"), yaml.safe_load((saida / "pedido.yml").read_text(encoding="utf-8")))
    (saida / "REGRESSAO.md").write_text(R.documento(r), encoding="utf-8")
    return r


def _projeto(saida):
    return pathlib.Path(json.loads((saida / "projeto.json").read_text(encoding="utf-8"))["projeto"])


def _trocar(saida, de, para):
    """Leva o projeto de `de` para `para`, só nos arquivos que diferem, e só se ele ainda está como `de`."""
    alvo, a, b = _projeto(saida), carregar(saida / de), carregar(saida / para)
    if carregar(alvo) != a:
        raise Erro(f"o projeto mudou e não está mais como em {de}/: faça uma proposta nova, para não perder o trabalho de ninguém")
    mudam = [k for k in sorted({*a, *b}) if a.get(k) != b.get(k)]
    try:
        _levar(alvo, mudam, b)
    except OSError as e:                                  # arquivo aberto no Power BI, disco cheio: ou entra tudo, ou nada
        presos = []
        for k in mudam:
            try:
                _levar(alvo, [k], a)
            except OSError:
                presos.append(k)
        volta = f"Não consegui devolver {', '.join(presos)}: copie de {saida / de}." if presos else "O projeto voltou ao que era."
        raise Erro(f"não consegui gravar ({type(e).__name__}: {e.strerror or e}). {volta} Feche o Power BI e tente de novo.") from None
    return mudam


def _levar(alvo, chaves, conteudo):
    """Deixa cada arquivo como em `conteudo`; o que não está lá sai, com a pasta que ficar vazia. O que já está certo não é tocado."""
    for k in chaves:
        f = alvo / k
        if k in conteudo:
            if not f.exists() or f.read_bytes() != conteudo[k]:
                gravar(alvo, {k: conteudo[k]})
        else:
            f.unlink(missing_ok=True)
            if f.parent.exists() and not any(f.parent.iterdir()):
                f.parent.rmdir()


def _parecer(saida) -> str:
    """A regressão refeita agora. Sem o DuckDB não há prova; qualquer outro erro impede."""
    import regressao as R
    try:
        return regressao(saida)["parecer"]
    except Erro as e:
        if "DuckDB" not in str(e):
            raise
        return R.SEM_PROVA


def aplicar(saida, quem, ciente=False, parecer=None) -> list[str]:
    """ciente: a pessoa leu o que a regressão não comparou. parecer: o da regressão que a tela acabou de refazer; sem ele, ela roda aqui."""
    import regressao as R
    if not aprovador.eh_pessoa(quem):
        raise Erro("diga em --aprovado-por o nome da pessoa que leu o MUDANCA.md e aprovou; o agente propõe, não aprova")
    ruins = conferir(saida)
    if ruins:
        raise Erro("a proposta não confere:\n" + "\n".join(ruins))
    barrar_pendentes(_projeto(saida))
    parecer = parecer or _parecer(saida)
    if parecer == R.REPROVADA:
        raise Erro("a regressão reprovou: um número mudou sem ninguém pedir. Leia o REGRESSAO.md e refaça o pedido")
    if parecer != R.OK and ciente is not True:
        raise Erro(f"a regressão saiu {parecer}: nem tudo foi comparado. Mostre à pessoa o que ficou de fora (REGRESSAO.md) e, se ela aceitar, repita com --ciente")
    mudam = _trocar(saida, "antes", "depois")
    (saida / "aprovacao.json").write_text(json.dumps({"aprovado_por": quem.strip(), "regressao": parecer, "ciente": ciente is True, "em": datetime.datetime.now().isoformat(timespec="seconds"), "arquivos": mudam}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return mudam


def desfazer(saida) -> list[str]:
    mudam = _trocar(saida, "depois", "antes")
    (saida / "aprovacao.json").unlink(missing_ok=True)
    return mudam


def ver(projeto) -> str:
    arq, o = carregar(pathlib.Path(projeto)), []
    for mod in modelos(arq):
        o.append(f"modelo {mod}")
        for t, tb in ler_modelo(arq, mod)["tabelas"].items():
            o.append(f"  {t}: {len(tb['colunas'])} colunas" + (" · tabela de datas" if tb["data"] else ""))
            o += [f"    [{n}] = {' '.join(x['dax'].split())[:110]}" for n, x in tb["medidas"].items()]
    for rel in relatorios(arq):
        o.append(f"relatório {rel}")
        for k, p in paginas(arq, rel).items():
            o.append(f"  {p['titulo']} ({k}): {len(p['caixas'])} visuais, {p['largura']} × {p['altura']}")
            o += [f"    aceita medida: {titulo_do(v) or 'sem título'} ({i}, {v['visual']['visualType']})" for i, v in sorted(p["visuais"].items()) if v.get("visual", {}).get("visualType") in PAPEL]
    return "\n".join(o)


def saidas_exemplo() -> dict[str, str]:
    ped = yaml.safe_load((EXEMPLO / "pedido.yml").read_text(encoding="utf-8"))
    antes = carregar(PROJETO_EXEMPLO)
    depois, avisos, resumo = montar(antes, ped)
    return {"MUDANCA.md": documento(ped, avisos, resumo, antes, depois), "mudanca.diff": diferenca(antes, depois)}


def exemplo():
    for k, v in saidas_exemplo().items():
        (EXEMPLO / k).write_text(v, encoding="utf-8")


def main(a) -> int:
    def op(nome):
        return a[a.index(nome) + 1] if nome in a and a.index(nome) + 1 < len(a) else None
    try:
        if a[:1] == ["testar"]:
            import testes_converter
            import testes_mudar
            import testes_regressao
            return 0 if testes_mudar.testar() & testes_regressao.testar() & testes_converter.testar() else 1
        if a[:1] == ["exemplo"]:
            exemplo()
            print(f"exemplo gerado em {EXEMPLO.relative_to(RAIZ)}")
        elif a[:1] == ["ver"] and len(a) == 2:
            print(ver(a[1]))
        elif a[:1] == ["propor"] and len(a) >= 3 and op("--nome"):
            s = PROPOSTAS / op("--nome") if re.fullmatch(r"[a-z0-9][a-z0-9_-]*", op("--nome")) else pasta_da(op("--nome"))
            r = propor(a[1], a[2], s)
            print("\n".join(linha(x) for x in r["avisos"]))
            print(f"proposta em {s}\nO projeto não foi tocado. Leia o MUDANCA.md; para levar ao projeto: mudar.py aplicar {op('--nome')} --aprovado-por <quem>")
        elif a[:1] == ["conferir"] and len(a) == 2:
            ruins = conferir(pasta_da(a[1]))
            print("\n".join(ruins) or "conferência ok: a proposta é só o que o pedido manda")
            return 1 if ruins else 0
        elif a[:1] == ["regressao"] and len(a) in (2, 3):
            import regressao as R
            if len(a) == 3:
                r = R.comparar_pastas(carregar(a[1]), carregar(a[2]))
                print(R.documento(r))
            else:
                r = regressao(pasta_da(a[1]))
                print(R.resumo(r) + f"\nleia {pasta_da(a[1]) / 'REGRESSAO.md'}")
            return R.codigo(r)
        elif a[:1] == ["aplicar"] and len(a) >= 2:
            print("aplicado:\n" + "\n".join("  " + x for x in aplicar(pasta_da(a[1]), op("--aprovado-por"), "--ciente" in a)))
        elif a[:1] == ["desfazer"] and len(a) == 2:
            print("desfeito:\n" + "\n".join("  " + x for x in desfazer(pasta_da(a[1]))))
        else:
            print(__doc__)
            return 2
    except Barrado as e:
        print(f"{e}\nNada foi escrito.")
        return 1
    except (Erro, OSError, yaml.YAMLError) as e:
        print(f"ERRO: {e}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

"""Origens do estúdio que não passam pela Genie: tabela, visão ou metric view do Databricks, e arquivo CSV.

Usado por estudio.py. Testes sem rede em `estudio.py testar`, com o catálogo e o warehouse simulados.

Cada origem existe para quando outra estiver bloqueada na empresa:
  - a lista de catálogos vem da API do Unity Catalog, sem warehouse e sem cota;
  - quem não pode listar digita o nome; se a API não descreve (hive_metastore, por exemplo), o warehouse descreve;
  - sem o Databricks CLI, sem login ou sem warehouse, serve o CSV: a conta é feita nesta máquina, com o sqlite do Python.

A pessoa escolhe o que medir e como separar; o SQL é montado aqui, só com colunas que existem na fonte. Nenhum texto da tela
entra no SQL, e nenhum modelo de IA participa. Coluna com cara de dado pessoal não aparece entre as opções.
"""
from __future__ import annotations

import csv
import datetime
import io
import json
import pathlib
import re
import sqlite3
import sys
import threading
import unicodedata
import urllib.parse

AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI.parent / "governanca"))
import conexao  # noqa: E402
import estudio_genie as G  # noqa: E402
import painel_html as P  # noqa: E402

MAX_ARQUIVO = 30_000_000
MAX_COLUNAS = 400
MAX_PAGINAS = 20                # páginas de uma lista do catálogo; acima disso, a tela pede o nome
CONTAS = {"soma": ("SUM", "Soma de"), "media": ("AVG", "Média de"), "maior": ("MAX", "Maior"), "menor": ("MIN", "Menor")}
TIPOS = {"METRIC_VIEW": "metric view", "VIEW": "visão", "MATERIALIZED_VIEW": "visão materializada", "STREAMING_TABLE": "tabela de streaming",
         "FOREIGN": "tabela de outro sistema", "EXTERNAL": "tabela externa"}
LINHAS = "Quantidade de linhas"
# nome de coluna que identifica alguém, em qualquer parte do nome (cliente_nome, ds_email); o P.PESSOAL só pega o nome inteiro
PARTE_PESSOAL = {"cpf", "cnpj", "rg", "email", "mail", "telefone", "celular", "fone", "phone", "nascimento", "birth", "endereco", "address", "cep",
                 "passaporte", "passport", "ssn", "senha", "password"}
PESSOA = {"cliente", "segurado", "titular", "beneficiario", "pessoa", "usuario", "funcionario", "customer", "user", "person", "employee"}
IDENTIFICA = {"nome", "name", "id", "codigo", "documento"}
# tabela que repete a mesma linha a cada dia: somar ou contar sem escolher um dia conta tudo várias vezes
DIARIA = re.compile(r"snapshot|semiaditiv|fotos? di[aá]ri|posi[cç][aã]o di[aá]ri", re.I)
DIA_DA_FOTO = re.compile(r"semiaditiv|\bfoto\b|snapshot", re.I)
SALDO = re.compile(r"saldo|estoque|carteira|posi[cç][aã]o|balance|inventory", re.I)


def _partes(nome: str) -> set:
    s = re.sub(r"([a-zà-ú])([A-Z])", r"\1_\2", nome)
    s = unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode().lower()
    return set(re.split(r"[^a-z0-9]+", s)) - {""}


def pessoal(nome: str) -> bool:
    p = _partes(nome)
    return bool(P.PESSOAL.search(nome) or p & PARTE_PESSOAL or (p & PESSOA and p & IDENTIFICA) or {"full", "name"} <= p)


def _data_em_numero(c: dict) -> bool:
    """20261218 guardado como número, comum em tabela fato. Vira data de verdade na consulta."""
    p = _partes(c["nome"])
    return c["classe"] == "numero" and not c["medida"] and bool("yyyymmdd" in c["nota"].lower() or (p & {"data", "date", "dt"} and p & {"sk", "key"}))


def _dia_da_foto(colunas: list[dict]) -> tuple[list[str], bool]:
    """(datas que servem para pegar um dia só, se há uma data de foto). A da foto, quando dá para saber; senão, todas, menos mês e técnica."""
    datas = [c for c in colunas if c["classe"] == "data" and not c["medida"] and not c["nome"].startswith("_") and "mes" not in _partes(c["nome"])]
    da_foto = [c for c in datas if DIA_DA_FOTO.search(c["nota"]) or _partes(c["nome"]) & {"referencia", "reference", "ref", "snapshot", "foto", "posicao"}]
    return [c["nome"] for c in da_foto or datas], bool(da_foto)


# ---------- o catálogo ----------

def partir(nome) -> tuple[str, str, str]:
    """catalogo.esquema.tabela, com ou sem crase."""
    m = re.fullmatch(r"\s*(?:`([^`]+)`|([^`.\s/]+))\.(?:`([^`]+)`|([^`.\s/]+))\.(?:`([^`]+)`|([^`.\s/]+))\s*", nome if isinstance(nome, str) else "")
    if not m or len(nome) > 600 or any(ord(c) < 32 for c in nome):
        raise G.Recusa("Escreva o nome completo, com três partes: catalogo.esquema.tabela.")
    a = m.groups()
    return a[0] or a[1], a[2] or a[3], a[4] or a[5]


def _paginas(chamar, caminho: str, chave: str, **filtros):
    itens, ficha = [], None
    for _ in range(MAX_PAGINAS):
        r = chamar(["api", "get", caminho + "?" + urllib.parse.urlencode({**filtros, **({"page_token": ficha} if ficha else {})})])
        itens += r.get(chave) or []
        ficha = r.get("next_page_token")
        if not ficha:
            return itens, True
    return itens, False


def listar(catalogo=None, esquema=None, chamar=conexao.cli) -> dict:
    """{itens: [{nome, tipo}], tudo}: catálogos, esquemas de um catálogo ou tabelas de um esquema. Só API, sem warehouse."""
    base = "/api/2.1/unity-catalog/"
    try:
        if esquema:
            r, tudo = _paginas(chamar, base + "tables", "tables", catalog_name=str(catalogo), schema_name=str(esquema), omit_columns="true", omit_properties="true")
            itens = [{"nome": t["name"], "tipo": TIPOS.get(t.get("table_type"), "tabela")} for t in r]
        elif catalogo:
            r, tudo = _paginas(chamar, base + "schemas", "schemas", catalog_name=str(catalogo))
            itens = [{"nome": s["name"], "tipo": ""} for s in r if s["name"] != "information_schema"]
        else:
            r, tudo = _paginas(chamar, base + "catalogs", "catalogs")
            itens = [{"nome": c["name"], "tipo": ""} for c in r]
    except conexao.Falha:
        raise
    except RuntimeError as e:
        raise G.Recusa("O Databricks não deixou ver esta lista com a sua conta. Digite o nome completo, ou peça o nome a quem cuida do dado.") from e
    return {"itens": sorted(itens, key=lambda i: i["nome"].lower()), "tudo": tudo}


def _classe(tipo: str) -> str | None:
    t = (tipo or "").lower()
    if re.match(r"(tinyint|smallint|int|integer|bigint|long|short|byte|float|double|decimal|numeric|real)\b", t):
        return "numero"
    if re.match(r"(date|timestamp)", t):
        return "data"
    if t.startswith("boolean"):
        return "sim_nao"
    if re.match(r"(string|varchar|char)", t):
        return "texto"
    return None                     # mapa, lista e estrutura não viram gráfico


def _tabela(nome: str, tipo: str, descricao: str, colunas: list[dict]) -> dict:
    uso = [{**c, "classe": "data", "em_numero": True} if _data_em_numero(c) else c for c in colunas[:MAX_COLUNAS] if c["classe"] and "`" not in c["nome"]]
    # chave substituta (produto_sk) é um número sem sentido para quem lê: nem soma, nem separa
    chaves = [c["nome"] for c in uso if c["classe"] != "data" and not c["medida"] and "sk" in _partes(c["nome"])]
    boas = [c for c in uso if c["nome"] not in chaves and (c["medida"] or not pessoal(c["nome"]))]
    dias, da_foto = _dia_da_foto(boas)                  # pelas colunas também: o DESCRIBE e muita tabela não trazem descrição
    return {"nome": nome, "tipo": tipo, "descricao": (descricao or "")[:400], "colunas": boas, "chaves": len(chaves),
            "pessoais": len(uso) - len(chaves) - len(boas), "arquivo": False, "diaria": da_foto or bool(DIARIA.search(descricao or "")), "dias": dias}


def descrever(nome, chamar=conexao.cli, executar=None) -> dict:
    """Tipo, descrição e colunas de uma fonte. Com executar, lê pelo warehouse (DESCRIBE), para o que a API não alcança."""
    partes = partir(nome)
    inteiro = ".".join(partes)
    try:
        if executar:
            estado, _, linhas = executar("DESCRIBE TABLE " + ".".join(f"`{p}`" for p in partes))
            if estado != "SUCCEEDED":
                raise RuntimeError(estado)
            cols = []
            for l in linhas:
                if not l.get("col_name") or l["col_name"].startswith("#"):      # daí em diante são partições e detalhes
                    break
                t = l.get("data_type") or ""
                cols.append({"nome": l["col_name"], "classe": _classe(t), "medida": t.lower().endswith(" measure"), "nota": l.get("comment") or ""})
            return _tabela(inteiro, "metric view" if any(c["medida"] for c in cols) else "tabela", "", cols)
        d = chamar(["api", "get", "/api/2.1/unity-catalog/tables/" + urllib.parse.quote(inteiro, safe="")])
    except conexao.Falha:
        raise
    except RuntimeError as e:
        raise G.Recusa(f"Não consegui abrir {inteiro}. Confira o nome e se a sua conta pode ler esta fonte.") from e
    cols = []
    for c in d.get("columns") or []:
        try:
            meta = json.loads(c.get("type_json") or "{}").get("metadata") or {}
        except (ValueError, AttributeError):
            meta = {}
        cols.append({"nome": c["name"], "classe": _classe(c.get("type_text")), "medida": meta.get("metric_view.type") == "measure",
                     "nota": c.get("comment") or meta.get("comment") or "", "janela": bool(meta.get("metric_view.window"))})
    return _tabela(inteiro, TIPOS.get(d.get("table_type"), "tabela"), d.get("comment"), cols)


# ---------- o arquivo ----------

NUM_BR, NUM_US = re.compile(r"-?(\d{1,3}(\.\d{3})+|\d+)(,\d+)?"), re.compile(r"-?(\d{1,3}(,\d{3})+|\d+)(\.\d+)?")
CODIGO = re.compile(r"0\d+")            # 007 é código, não é sete


def _data(v: str) -> str | None:
    m = re.fullmatch(r"(\d{4})-(\d\d)-(\d\d)([T ][\d:.]+(Z|[+-][\d:]+)?)?", v)
    a = m and (m[1], m[2], m[3])
    if not a:
        m = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})( [\d:]+)?", v)
        a = m and (m[3], m[2], m[1])
    try:
        return datetime.date(*map(int, a)).isoformat() if a else None
    except ValueError:
        return None


def _coluna(vals: list[str], brasil: bool) -> tuple[str, list]:
    """(classe, valores) de uma coluna: número ou data só quando TODO valor preenchido é; senão, texto como veio."""
    cheios = [v for v in vals if v]
    limpos = {v: re.sub(r"^(-?)\s*R\$\s*", r"\1", v) for v in cheios}
    if cheios and not any(CODIGO.fullmatch(x) for x in limpos.values()):
        for padrao, milhar, decimal in ((NUM_BR, ".", ","), (NUM_US, ",", "."))[::1 if brasil else -1]:
            if all(padrao.fullmatch(x) for x in limpos.values()):
                return "numero", [float(limpos[v].replace(milhar, "").replace(decimal, ".")) if v else None for v in vals]
    if cheios and all(_data(v) for v in set(cheios)):
        return "data", [_data(v) if v else None for v in vals]
    return "texto", [v or None for v in vals]


class Arquivo:
    """Um CSV na memória desta máquina. Nada é gravado em disco nem enviado a lugar nenhum."""

    def __init__(self, dados: bytes, nome: str):
        if len(dados) > MAX_ARQUIVO:
            raise G.Recusa("O arquivo passa de 30 MB. Exporte menos colunas ou um período menor.")
        if dados[:2] == b"PK":
            raise G.Recusa("Este arquivo é uma planilha do Excel. Salve como CSV e envie de novo.")
        try:
            texto = dados.decode("utf-8-sig")
        except UnicodeDecodeError:
            texto = dados.decode("cp1252", "replace")                           # o CSV do Excel no Windows
        topo = texto.split("\n", 1)[0]
        sep = max(";,\t|", key=topo.count)
        try:
            linhas = [l for l in csv.reader(io.StringIO(texto), delimiter=sep) if any(x.strip() for x in l)]
        except csv.Error as e:
            raise G.Recusa("Não consegui ler o arquivo como CSV.") from e
        if len(linhas) < 2 or len(linhas[0]) > MAX_COLUNAS:
            raise G.Recusa("O arquivo precisa ter uma linha com os nomes das colunas e pelo menos uma linha de dados.")
        tortas = sum(len(l) != len(linhas[0]) for l in linhas[1:])
        if tortas:
            raise G.Recusa(f"{tortas} linhas têm um número de colunas diferente do cabeçalho. Confira o separador e as aspas do arquivo.")
        nomes = []
        for i, n in enumerate(linhas[0]):
            n = re.sub(r"\s+", " ", n.replace("`", "")).strip()[:120] or f"coluna {i + 1}"
            while n.lower() in (x.lower() for x in nomes):
                n += " (outra)"
            nomes.append(n)
        cols = [_coluna([l[i].strip() for l in linhas[1:]], sep == ";") for i in range(len(nomes))]
        self.con, self.trava = sqlite3.connect(":memory:", check_same_thread=False), threading.Lock()
        self.con.execute("CREATE TABLE arquivo (" + ", ".join(f"`{n}`" for n in nomes) + ")")
        self.con.executemany(f"INSERT INTO arquivo VALUES ({', '.join('?' * len(nomes))})", zip(*(v for _, v in cols)))
        nome = re.sub(r"[^\w .()-]", "", pathlib.PurePath(str(nome)).name)[:80] or "arquivo.csv"
        self.tabela = {**_tabela(nome, "arquivo CSV", "", [{"nome": n, "classe": c, "medida": False, "nota": self._faixa(n, c)} for n, (c, _) in zip(nomes, cols)]),
                       "arquivo": True, "linhas": len(linhas) - 1}

    def _faixa(self, n, classe) -> str:
        """De quanto a quanto: é onde a pessoa vê se a vírgula ou a data foi lida errado."""
        if classe == "texto" or pessoal(n):
            return ""
        a, b = self.con.execute(f"SELECT min(`{n}`), max(`{n}`) FROM arquivo").fetchone()
        f = P.fmt if classe == "numero" else lambda v: "/".join(v.split("-")[::-1])
        return f"de {f(a)} a {f(b)}"

    def executar(self, sql: str):
        with self.trava:
            try:
                c = self.con.execute(sql)
                nomes = [d[0] for d in c.description]
                return "SUCCEEDED", "", [dict(zip(nomes, (v if v is None else str(v) for v in l))) for l in c.fetchall()]
            except sqlite3.Error as e:
                return "FAILED", str(e), []


# ---------- a escolha da pessoa -> SQL ----------

def montar(t: dict, escolha) -> dict:
    """{titulo, sql, foto, medidas, avisos}. Toda coluna é conferida na fonte; o que não existe é recusado."""
    e = escolha if isinstance(escolha, dict) else {}
    cols, local, mv = {c["nome"]: c for c in t["colunas"]}, t["arquivo"], t["tipo"] == "metric view"

    def coluna(nome, classes=None):
        c = cols.get(nome) if isinstance(nome, str) else None
        if not c or (classes and c["classe"] not in classes):
            raise G.Recusa("Esta coluna não existe na fonte, ou não serve para esta conta. Abra a fonte de novo.")
        return c

    def lida(c):
        """A coluna como entra no SQL. Data em número vira data; valor que não é data, como -1, fica vazio."""
        q = f"`{c['nome']}`"
        if not c.get("em_numero"):
            return q
        if local:
            q = f"CAST({q} AS INTEGER)"
            return f"CASE WHEN {q} BETWEEN 19000101 AND 99991231 THEN substr({q}, 1, 4) || '-' || substr({q}, 5, 2) || '-' || substr({q}, 7, 2) END"
        return f"CAST(try_to_timestamp(CAST({q} AS STRING), 'yyyyMMdd') AS DATE)"
    por = e.get("por") or []
    if not isinstance(por, list) or len(por) > 2:
        raise G.Recusa("Separe por até duas colunas em cada gráfico.")
    avisos, sel, rotulos = [], [], []
    for p in por:
        nome, grao = (p.get("coluna"), p.get("grao")) if isinstance(p, dict) else (None, None)
        c = coluna(nome)
        if c["medida"]:
            raise G.Recusa("Uma medida não serve para separar. Escolha uma dimensão.")
        q, rot = lida(c), nome
        if c["classe"] == "data":
            if grao not in ("dia", "mes"):
                raise G.Recusa("Diga se a data entra por dia ou por mês.")
            if grao == "mes":
                # a coluna que já é o mês continua com o nome dela; a outra vira "Mês de ..."
                rot = nome if re.match(r"m[eê]s\b", nome, re.I) else f"Mês de {nome}"
                q = f"substr({q}, 1, 7) || '-01'" if local else f"CAST(date_trunc('MONTH', {q}) AS DATE)"
            else:
                rot = nome if G.NOME_DE_TEMPO.match(nome) else f"Dia de {nome}"
                q = q if local else f"CAST({q} AS DATE)"
        elif c["classe"] == "sim_nao":
            q = f"CASE WHEN {q} THEN 'Sim' WHEN NOT {q} THEN 'Não' END"
        else:
            q = f"CAST({q} AS {'TEXT' if local else 'STRING'})"            # código numérico separa, não soma
        sel.append((q, rot))
        rotulos.append(rot[:1].lower() + rot[1:])
    if len({r.lower() for _, r in sel}) < len(sel):
        raise G.Recusa("As duas colunas de separação são a mesma. Escolha outra.")

    medida, conta, medidas, defs = e.get("medida") or "", e.get("conta"), {}, {}
    foto, todas = e.get("foto") or "", e.get("foto") == "todas"
    um_dia = foto in t["dias"] or any(p.get("grao") == "dia" and p["coluna"] in t["dias"] for p in por)
    escolha_o_dia = f'Escolha a data mais recente de {" ou ".join(t["dias"][:2])} em "Que datas entram"' if t["dias"] else "Escolha uma data"
    if mv or (medida and coluna(medida)["medida"]):
        c = coluna(medida, {"numero"})
        if not c["medida"]:
            raise G.Recusa("Numa metric view, o que se mede é uma das medidas dela.")
        valor, nome = f"MEASURE(`{medida}`)", medida
        medidas = {medida: medida}
        oficiais = G.medidas() if t["nome"].lower().startswith("pos_venda.ontologia.") else {}
        defs = {medida: oficiais.get(medida) or {"formato": None, "ficha": None, "semi": "semiaditiv" in c["nota"].lower() and not c.get("janela")}}
        if defs[medida]["semi"] and not um_dia:
            raise G.Recusa(f"Esta medida é um saldo, e somar saldos de dias diferentes infla o valor. {escolha_o_dia}, ou separe por dia.")
    elif medida:
        coluna(medida, {"numero"})
        if conta not in CONTAS:
            raise G.Recusa("Escolha a conta: soma, média, maior ou menor.")
        valor, nome = f"{CONTAS[conta][0]}(`{medida}`)", f"{CONTAS[conta][1]} {medida}"
    else:
        valor, nome = "COUNT(*)", LINHAS
    if not mv and not um_dia and (t["diaria"] and (conta == "soma" or not medida) or (medida and conta == "soma" and SALDO.search(medida))):
        if not t["dias"] or todas:
            avisos.append("Atenção: a conta junta todas as datas da fonte.")
        else:
            motivo = "Esta fonte repete as linhas a cada dia, e juntar dias diferentes" if t["diaria"] else "Esta coluna parece um saldo, e somar saldos de dias diferentes"
            raise G.Recusa(f'{motivo} infla o valor. {escolha_o_dia}, separe por dia, ou marque "Todas as datas" se cada linha aparece uma vez só.')
    while nome.lower() in {r.lower() for _, r in sel}:
        nome += " (valor)"
    if mv:
        medidas = {nome: medida}
    de = "arquivo" if local else ".".join(f"`{p}`" for p in partir(t["nome"]))
    onde = ""
    if foto and not todas:
        coluna(foto, {"data"})
        if cols[foto]["medida"]:
            raise G.Recusa("Escolha uma data que não seja medida.")
        # a data mais recente sai da própria fonte; numa metric view, dimensão não aceita MAX direto
        onde = f" WHERE `{foto}` = (SELECT `{foto}` FROM {de} WHERE {lida(cols[foto])} IS NOT NULL GROUP BY `{foto}` ORDER BY `{foto}` DESC LIMIT 1)"
        avisos.append(f"Só a data mais recente de {G.sem_numero(foto).lower()}.")
    sql = "SELECT " + ", ".join(f"{q} AS `{r}`" for q, r in [*sel, (valor, nome)]) + f" FROM {de}{onde}"
    if sel:
        sql += " GROUP BY " + ", ".join(str(i + 1) for i in range(len(sel)))
        tempo = cols[por[0]["coluna"]]["classe"] == "data"
        sql += " ORDER BY 1" if tempo else f" ORDER BY {len(sel) + 1} DESC"
    sql += f" LIMIT {P.MAX_LINHAS + 1}"                                         # uma a mais: o limite recusa, não corta calado
    titulo = nome + (" por " + " e ".join(rotulos) if rotulos else "")
    return {"titulo": titulo, "sql": sql, "foto": um_dia, "medidas": medidas, "defs": defs, "avisos": avisos,
            "chave": f"{titulo} · {t['nome']}" + (" · todas as datas" if todas else f" · data mais recente de {foto}" if foto else "")}


def buscar(t: dict, m: dict, executar) -> dict:
    """O mesmo formato de consulta que a Genie devolve, para os modelos e os gráficos servirem às duas."""
    try:
        c = G.rodar(m["sql"], t["nome"], executar)
    except conexao.Falha:
        raise
    except RuntimeError as e:
        raise G.Recusa("O Databricks não rodou esta consulta. Confira se a sua conta pode ler a fonte e usar o warehouse.") from e
    autor = "conta feita nesta máquina, a partir do arquivo" if t["arquivo"] else f'SQL montado pelo estúdio para "{m["titulo"]}"'
    return {**c, "pergunta": m["titulo"], "fonte": t["nome"], "medidas": m["medidas"], "defs": m["defs"], "foto": m["foto"], "avisos": m["avisos"],
            "autor": autor, "arquivo": t["arquivo"]}


# ---------- testes sem rede ----------

def _api_falsa(pedidos: list):
    """O Unity Catalog simulado, no formato que a API devolve (lido em 18/12/2026)."""
    def col(nome, tipo, **meta):
        return {"name": nome, "type_text": tipo, "type_json": json.dumps({"name": nome, "type": tipo, "metadata": meta})}
    vendas = [col("data_venda", "date"), col("regiao", "string"), col("cod_loja", "int"), col("valor", "decimal(10,2)"), col("saldo_dia", "double"),
              col("cliente_nome", "string"), col("itens", "array<string>"), col("ativa", "boolean")]
    # no formato da fato diária de verdade: data em número, chaves _sk e nenhum "saldo" no nome do valor
    foto = [col("data_referencia_sk", "int", comment="Dia da foto (yyyyMMdd). O saldo é semiaditivo."), col("data_vencimento_sk", "int", comment="yyyyMMdd"),
            col("produto_sk", "bigint"), col("canal", "string"), col("valor_total_pendente", "decimal(18,2)"), col("_carga_ts", "timestamp")]
    mv = [col("Data de referência", "date", **{"metric_view.type": "dimension"}), col("Mês de referência", "date", **{"metric_view.type": "dimension"}),
          col("Último dia", "date", **{"metric_view.type": "measure"}), col("Produto", "string", **{"metric_view.type": "dimension"}),
          col("Saldo em aberto", "decimal(24,2)", **{"metric_view.type": "measure"})]
    estoque = [col("Dia", "date", **{"metric_view.type": "dimension"}), col("Saldo em aberto", "bigint", **{"metric_view.type": "measure"}),
               col("Peças paradas", "bigint", **{"metric_view.type": "measure", "comment": "Semiaditivo: use com uma data."})]
    tabelas = {"loja.vendas.pedidos": ("MANAGED", vendas), "loja.vendas.foto": ("MANAGED", foto), "pos_venda.ontologia.mv_carteira_em_aberto": ("METRIC_VIEW", mv), "loja.vendas.mv_estoque": ("METRIC_VIEW", estoque)}

    def chamar(args, *a, **k):
        pedidos.append(args[2])
        c, _, q = args[2].partition("?")
        f = {k: v[0] for k, v in urllib.parse.parse_qs(q).items()}
        c = c.removeprefix("/api/2.1/unity-catalog/")
        if c == "catalogs":
            return {"catalogs": [{"name": "pos_venda"}], "next_page_token": "2"} if "page_token" not in f else {"catalogs": [{"name": "loja"}]}
        if c == "schemas":
            return {"schemas": [{"name": "vendas"}, {"name": "information_schema"}]}
        if c == "tables" and f["schema_name"] == "vendas":
            return {"tables": [{"name": n.split(".")[2], "table_type": t} for n, (t, _) in tabelas.items() if n.startswith("loja.")]}
        n = urllib.parse.unquote(c.removeprefix("tables/"))
        if n not in tabelas:
            raise RuntimeError("Table does not exist.")
        return {"table_type": tabelas[n][0], "columns": tabelas[n][1], "comment": "Snapshot diario" if n.endswith(".foto") else "Vendas do dia"}
    return chamar


CSV = ("data;regiao;codigo;valor;cliente_nome;cpf\n" + "".join(f"{d:02d}/{m:02d}/2026;{r};00{i};{1 if m == 9 else 2}.000,50;Fulano;1\n"
       for m in (9, 10) for d in (1, 2) for i, r in enumerate(("Sul", "Norte")))).encode("cp1252")


def testar(caso, estudio):
    """Casos do estúdio para estas origens; estudio é o módulo estudio.py (o servidor e o painel)."""
    import http.client

    def recusa(f, *a):
        try:
            f(*a)
        except G.Recusa as e:
            return str(e)
        return ""
    pedidos, rodadas = [], []
    api = _api_falsa(pedidos)

    def rodar(sql):
        rodadas.append(sql)
        if sql.startswith("DESCRIBE"):
            return "SUCCEEDED", "", [{"col_name": "regiao", "data_type": "string"}, {"col_name": "Total", "data_type": "bigint measure"},
                                     {"col_name": "# Detailed Table Information", "data_type": ""}, {"col_name": "Owner", "data_type": "string"}]
        cols = re.findall(r" AS `([^`]+)`", sql)
        tempo = [c for c in cols if re.match("Mês|Dia|Data", c)]
        n = 1 if " GROUP BY 1" not in sql else 3
        return "SUCCEEDED", "", [{c: f"2026-{9 + i:02d}-01" if c in tempo else f"{10 + i}.5" if c == cols[-1] else f"R{i}" for c in cols} for i in range(n)]
    dbx = estudio.Databricks(None, rodar, api)

    # o catálogo
    r = listar(chamar=api)
    caso("fontes: a lista junta as páginas, em ordem, sem warehouse", [i["nome"] for i in r["itens"]] == ["loja", "pos_venda"] and r["tudo"] and not rodadas)
    caso("fontes: esquema técnico fica fora, e a metric view aparece com o tipo", [i["nome"] for i in listar("loja", chamar=api)["itens"]] == ["vendas"]
         and {i["nome"]: i["tipo"] for i in listar("loja", "vendas", api)["itens"]} == {"pedidos": "tabela", "foto": "tabela", "mv_estoque": "metric view"})

    def negada(*a, **k):
        raise RuntimeError("PERMISSION_DENIED")

    def caiu(*a, **k):
        raise conexao.Falha()
    caso("fontes: lista negada manda digitar o nome", "Digite o nome" in recusa(listar, None, None, negada))
    try:
        ok = not recusa(listar, None, None, caiu) and False
    except conexao.Falha:
        ok = True
    caso("fontes: queda de conexão não vira 'sem permissão'", ok)
    caso("fontes: lista sem fim para e avisa", not listar(chamar=lambda a, **k: {"catalogs": [{"name": "x"}], "next_page_token": "y"})["tudo"])
    caso("fontes: o nome pede três partes e aceita crase", partir("`a b`.c.`d-e`") == ("a b", "c", "d-e") and all(recusa(partir, n) for n in ("a.b", "a.b.c; DROP", "", None, "a.b.c.d")))
    t = dbx.fonte({"nome": "loja.vendas.pedidos"})
    caso("fontes: coluna pessoal e coluna composta não viram opção", [c["nome"] for c in t["colunas"]] == ["data_venda", "regiao", "cod_loja", "valor", "saldo_dia", "ativa"] and t["pessoais"] == 1)
    caso("fontes: reconhece dado pessoal em qualquer parte do nome, sem barrar produto", all(map(pessoal, ("cliente_nome", "dsEmail", "NR_CPF", "nome", "customer_id", "Endereço")))
         and not any(map(pessoal, ("nome_produto", "regiao", "valor", "id_loja"))))
    caso("fontes: nome que não abre diz o que conferir", "Confira o nome" in recusa(descrever, "a.b.c", api))
    n = len(pedidos)
    w = dbx.fonte({"nome": "hive_metastore.x.y", "pelo_warehouse": True})
    caso("fontes: pelo warehouse, acha a medida e para antes dos detalhes", len(pedidos) == n and rodadas[-1] == "DESCRIBE TABLE `hive_metastore`.`x`.`y`"
         and w["tipo"] == "metric view" and [c["nome"] for c in w["colunas"]] == ["regiao", "Total"])

    # a escolha vira SQL
    dia, mes = {"coluna": "data_venda", "grao": "dia"}, {"coluna": "data_venda", "grao": "mes"}
    m = montar(t, {"medida": "valor", "conta": "soma", "por": [mes, {"coluna": "regiao"}]})
    caso("fontes: o SQL sai da escolha, com as colunas da fonte", m["sql"] == "SELECT CAST(date_trunc('MONTH', `data_venda`) AS DATE) AS `Mês de data_venda`, CAST(`regiao` AS STRING) AS `regiao`, "
         "SUM(`valor`) AS `Soma de valor` FROM `loja`.`vendas`.`pedidos` GROUP BY 1, 2 ORDER BY 1 LIMIT 2001")
    caso("fontes: código numérico separa, não vira medida", "CAST(`cod_loja` AS STRING)" in montar(t, {"por": [{"coluna": "cod_loja"}]})["sql"])
    ruins = [{"medida": "valor` FROM x --", "conta": "soma"}, {"medida": "cliente_nome", "conta": "soma"}, {"medida": "regiao", "conta": "soma"}, {"medida": "valor", "conta": "DROP"},
             {"por": [{"coluna": "cliente_nome"}]}, {"por": [dia, mes, {"coluna": "regiao"}]}, {"por": [{"coluna": "data_venda"}]}, {"por": ["regiao"]}, {"foto": "regiao"}, {"por": [{"coluna": "regiao"}] * 2}]
    caso("fontes: coluna, conta ou data que não existe na fonte é recusada", all(recusa(montar, t, e) for e in ruins))
    saldo = {"medida": "saldo_dia", "conta": "soma", "por": [{"coluna": "regiao"}]}
    caso("fontes: saldo somado entre dias é recusado, inclusive por mês", "saldos de dias diferentes" in recusa(montar, t, saldo) and recusa(montar, t, {**saldo, "por": [mes]}))
    m = montar(t, {**saldo, "foto": "data_venda"})
    caso("fontes: saldo entra com a data mais recente, por dia, ou com a pessoa dizendo que são todas", "WHERE `data_venda` = (SELECT" in m["sql"] and m["foto"]
         and montar(t, {**saldo, "por": [dia]}) and "todas as datas" in str(montar(t, {**saldo, "foto": "todas"})["avisos"]))
    d = dbx.fonte({"nome": "loja.vendas.foto"})
    total = {"medida": "valor_total_pendente", "conta": "soma"}
    caso("fontes: data em número vira data, e chave _sk não aparece", {c["nome"]: c["classe"] for c in d["colunas"]}["data_referencia_sk"] == "data"
         and "produto_sk" not in {c["nome"] for c in d["colunas"]} and d["chaves"] == 1 and d["dias"] == ["data_referencia_sk"])
    caso("fontes: em fonte diária, soma e contagem pedem um dia, com qualquer nome de coluna", all("repete as linhas" in recusa(montar, d, e) and "data_referencia_sk" in recusa(montar, d, e)
         for e in (total, {}, {**total, "por": [{"coluna": "data_referencia_sk", "grao": "mes"}]})))
    sem = _tabela("a.b.c", "tabela", "", [{"nome": "dt_referencia", "classe": "data", "medida": False, "nota": ""}, {"nome": "vl_total", "classe": "numero", "medida": False, "nota": ""}])
    caso("fontes: sem descrição nenhuma, a data de referência já mostra que a fonte é diária", "repete as linhas" in recusa(montar, sem, {"medida": "vl_total", "conta": "soma"}))
    caso("fontes: outra data, como o vencimento, não vale como o dia da foto", all(recusa(montar, d, e) for e in ({**total, "foto": "data_vencimento_sk"},
         {**total, "foto": "_carga_ts"}, {**total, "por": [{"coluna": "data_vencimento_sk", "grao": "dia"}]})))
    m = montar(d, {**total, "foto": "data_referencia_sk", "por": [{"coluna": "data_vencimento_sk", "grao": "mes"}]})
    caso("fontes: com o dia da foto, a conta sai, e a data em número é lida como data", m["foto"] and "WHERE `data_referencia_sk` = (SELECT" in m["sql"]
         and "date_trunc('MONTH', CAST(try_to_timestamp(CAST(`data_vencimento_sk` AS STRING), 'yyyyMMdd') AS DATE))" in m["sql"])
    caso("fontes: 'todas as datas' é escolha da pessoa, com aviso; média não pede dia", "todas as datas" in str(montar(d, {**total, "foto": "todas"})["avisos"])
         and montar(d, {**total, "conta": "media"}))
    nossa, outra = dbx.fonte({"nome": "pos_venda.ontologia.mv_carteira_em_aberto"}), dbx.fonte({"nome": "loja.vendas.mv_estoque"})
    caso("fontes: metric view usa a medida dela, e não aceita conta por cima", "MEASURE(`Saldo em aberto`) AS `Saldo em aberto`" in montar(nossa, {"medida": "Saldo em aberto", "conta": "media", "foto": "Data de referência"})["sql"]
         and recusa(montar, nossa, {}) and recusa(montar, nossa, {"medida": "Produto"}))

    def pedir_grafico(nome, escolha, lay="abas"):
        chave, c = dbx.escolher(nome, escolha)
        return estudio.painel("x", lay, None, dbx.conteudo("x", [chave])), c
    s = {"medida": "Saldo em aberto", "por": [{"coluna": "Produto"}]}
    n = len(rodadas)
    caso("fontes: medida semiaditiva da metric view pede uma data antes de gastar cota", "dias diferentes" in recusa(pedir_grafico, nossa["nome"], s) and len(rodadas) == n)
    caso("fontes: o mês, ou 'todas as datas', não vale como um dia para o saldo da metric view", all("dias diferentes" in recusa(montar, nossa, {**s, **e}) for e in (
         {"foto": "Mês de referência"}, {"foto": "todas"}, {"por": [{"coluna": "Mês de referência", "grao": "dia"}]})))
    caso("fontes: medida que é data não vira número", recusa(montar, nossa, {"medida": "Último dia", "foto": "Data de referência"}))
    r, _ = pedir_grafico(nossa["nome"], {**s, "foto": "Data de referência"})
    caso("fontes: a medida oficial leva o formato da camada semântica", "moeda" in json.dumps(r["spec"]) and "medidas oficiais" not in json.dumps(r["spec"], ensure_ascii=False))
    d = {} if recusa(montar, outra, {"medida": "Saldo em aberto"}) else montar(outra, {"medida": "Saldo em aberto"})["defs"]["Saldo em aberto"]
    caso("fontes: medida de mesmo nome em outra metric view não herda a nossa ficha", d and d["ficha"] is None and not d["semi"])
    caso("fontes: semiaditiva de outra metric view, dita na descrição, também pede uma data", "dias diferentes" in recusa(pedir_grafico, outra["nome"], {"medida": "Peças paradas"})
         and bool(pedir_grafico(outra["nome"], {"medida": "Peças paradas", "foto": "Dia"})))
    n = len(rodadas)
    for lay in estudio.LAYOUTS:
        r, _ = pedir_grafico("loja.vendas.pedidos", {"medida": "valor", "conta": "soma", "por": [mes]}, lay)
        caso(f"fontes: o painel sai no modelo {lay}, com a fonte e o SQL", r["visoes"][0]["forma"] == "linha" and "loja.vendas.pedidos · SQL montado pelo estúdio" in r["spec"]["datasets"]["g0"]["fonte"])
    caso("fontes: trocar o modelo não consulta de novo", len(rodadas) == n + 1)
    muitas = estudio.Databricks(None, lambda q: ("SUCCEEDED", "", [{"regiao": f"r{i}", LINHAS: "1"} for i in range(P.MAX_LINHAS + 1)]), api)
    muitas.fonte({"nome": "loja.vendas.pedidos"})
    caso("fontes: linhas demais são recusadas, não cortadas", "acima de" in recusa(muitas.escolher, "loja.vendas.pedidos", {"por": [{"coluna": "regiao"}]}))

    # o arquivo
    a = dbx.receber(CSV, "../pasta/vendas.csv")
    caso("arquivo: lê vírgula decimal, data do Brasil e código com zero", {c["nome"]: c["classe"] for c in a["colunas"]} == {"data": "data", "regiao": "texto", "codigo": "texto", "valor": "numero"}
         and a["nome"] == "vendas.csv" and a["linhas"] == 8 and a["pessoais"] == 2)
    n = len(rodadas)
    r, c = pedir_grafico(None, {"medida": "valor", "conta": "soma", "por": [{"coluna": "data", "grao": "mes"}]})
    caso("arquivo: a conta é feita aqui e bate", c["dataset"]["linhas"] == [["2026-09-01", 4002.0], ["2026-10-01", 8002.0]])
    caso("arquivo: nada vai ao Databricks", len(rodadas) == n)
    num = Arquivo(b"data_ref_sk,v\n20261217,1\n20261218,2\n-1,4\n", "x.csv")
    caso("arquivo: data em número também vira data, e -1 fica vazio", num.executar(montar(num.tabela, {"medida": "v", "conta": "soma", "por": [{"coluna": "data_ref_sk", "grao": "dia"}]})["sql"])[2]
         == [{"Dia de data_ref_sk": None, "Soma de v": "4.0"}, {"Dia de data_ref_sk": "2026-12-17", "Soma de v": "1.0"}, {"Dia de data_ref_sk": "2026-12-18", "Soma de v": "2.0"}])
    us = Arquivo(b'dia,valor,nota\n2026-01-31,"1,234.5",1.5\n2026-02-28,10,2\n', "x.csv")
    caso("arquivo: lê também ponto decimal e data ISO", us.executar("SELECT sum(`valor`) AS v, min(`dia`) AS d FROM arquivo")[2] == [{"v": "1244.5", "d": "2026-01-31"}])
    br = Arquivo(b"a;v\nx;1.234\ny;2.500\n", "x.csv")
    caso("arquivo: no separador do Brasil, 1.234 é mil e tanto", br.executar("SELECT sum(`v`) AS v FROM arquivo")[2] == [{"v": "3734.0"}] and br.tabela["colunas"][1]["nota"] != "")
    caso("arquivo: planilha, vazio e linha torta são recusados com o motivo", "Excel" in recusa(Arquivo, b"PK123", "x.xlsx") and recusa(Arquivo, b"", "x") and "separador" in recusa(Arquivo, b"a,b\n1,2,3\n", "x"))
    caso("arquivo: data impossível vira texto, não data errada", _data("31/02/2026") is None and _data("12/31/2026") is None and _data("5/3/2026") == "2026-03-05")

    # o servidor
    class LoginFora:
        perfil, ao_trocar = None, None

        def exigir(self):
            raise estudio.L.LoginInvalido("Entre no Databricks para buscar os dados.")
    ses = estudio.Sessao()
    ses.login = LoginFora()
    s = estudio.abrir_servidor(0, dbx, ses)
    threading.Thread(target=s.serve_forever, daemon=True).start()

    def pedir(caminho, corpo, **cab):
        c = http.client.HTTPConnection("127.0.0.1", s.server_address[1], timeout=10)
        c.request("POST", caminho, corpo if isinstance(corpo, bytes) else json.dumps({"genie": True, **corpo}), cab)
        x = c.getresponse()
        return x.status, json.loads(x.read() or b"{}")
    try:
        n = len(pedidos), len(rodadas)
        caso("fontes: sem entrar na conta, nada vai ao Databricks", all(pedir(c, b)[0] == 400 for c, b in (("/api/fontes/lista", {}), ("/api/fontes/abrir", {"nome": "loja.vendas.pedidos"}),
             ("/api/fontes/buscar", {"nome": "loja.vendas.pedidos", "escolha": {}}))) and (len(pedidos), len(rodadas)) == n)
        cod, t = pedir("/api/fontes/arquivo?nome=x.csv", CSV)
        c2, r = pedir("/api/fontes/buscar", {"nome": None, "escolha": {"por": [{"coluna": "regiao"}]}})
        caso("arquivo: funciona sem login nenhum", cod == 200 and c2 == 200 and r["linhas"] == 2)
        pede = {"texto": "x", "layout": "abas", "perguntas": [r["chave"]]}
        cod, b = pedir("/api/painel", pede)
        caso("arquivo: o painel diz de onde veio e não se chama fictício", cod == 200 and "vendas.csv" not in b["html"] and "x.csv" in b["html"] and "DADOS FICTÍCIOS" not in b["html"])
        caso("arquivo: app React e painel.yml são recusados, porque consultam o Databricks", pedir("/api/react", pede)[0] == pedir("/api/yml", pede)[0] == 400)
        caso("arquivo: outro site não envia arquivo", http_403(s.server_address[1]))
        pedir("/api/fontes/arquivo?nome=y.csv", CSV)
        caso("arquivo: trocar o arquivo descarta as contas do anterior", pedir("/api/painel", pede)[0] == 400)
    finally:
        s.shutdown()
        s.server_close()


def http_403(porta: int) -> bool:
    import http.client
    c = http.client.HTTPConnection("127.0.0.1", porta, timeout=10)
    c.request("POST", "/api/fontes/arquivo?nome=x.csv", CSV, {"Origin": "http://exemplo.test"})
    return c.getresponse().status == 403


if __name__ == "__main__":
    # python3 paineis_html/estudio_fontes.py testar : só estes casos (o estudio.py testar roda todos)
    if sys.argv[1:] != ["testar"]:
        sys.exit("uso: estudio_fontes.py testar")
    import estudio
    feitos = []

    def _caso(nome, ok):
        feitos.append(bool(ok))
        print(("ok    " if ok else "FALHA ") + nome)
    estudio.F.testar(_caso, estudio)
    print(f"{sum(feitos)}/{len(feitos)} casos")
    sys.exit(0 if feitos and all(feitos) else 1)

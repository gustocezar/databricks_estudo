"""A parte do estúdio que fala com o Databricks: pergunta em texto -> Genie -> SQL -> checagem -> warehouse -> visões.

Usado por estudio.py (`servir --genie`). Testes sem rede em `estudio.py testar`, com a Genie e o warehouse simulados.

O que a Genie faz e o que não faz aqui:
  - a Genie só traduz a pergunta em SQL. O texto que ela escreve, com números, nunca vai para o painel;
  - o SQL dela passa por checagens antes de rodar (só leitura, sem identificador pessoal, só fontes do pos_venda) e é
    rodado pelo warehouse do projeto, pelo `consultar` do painel_html.py, com a identidade de quem abriu o estúdio;
  - saldo somado entre dias diferentes é recusado (medida semiaditiva sem uma foto); medida fora das metric views entra
    com aviso;
  - o formato (R$, percentual) vem da definição da medida em governanca/ontologia.sql; o gráfico, do formato do dado.
"""
from __future__ import annotations

import functools
import json
import pathlib
import re
import sys
import tempfile

import yaml

AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI.parent / "governanca"))
import conexao  # noqa: E402
import painel_html as P  # noqa: E402

ESPACO = "analista"
MAX_PERGUNTAS = 4
MAX_PERGUNTA = 300
MAX_BARRAS = 25
FONTE = re.compile(r"\b(?:FROM|JOIN)\s+((?:`?\w+`?\.){1,2}`?\w+`?)", re.I)
# o que escapa da leitura de FROM e JOIN: lista separada por vírgula, arquivo, rede e função de IA
ESCAPA = re.compile(r"\bFROM\s+[\w.`]+(?:\s+(?:AS\s+)?\w+)?\s*,|\b(?:read_files|http_request|remote_query|ai_\w+|table)\s*\(|\b(?:delta|parquet|csv|json)\s*\.\s*`|/\*|--", re.I)
MEDIDA = re.compile(r"MEASURE\(\s*(?:`?\w+`?\.)*`([^`]+)`\s*\)(?:\s+AS\s+(?:`([^`]+)`|(\w+)))?", re.I)
DATA = re.compile(r"\d{4}-\d{2}-\d{2}")
NOME_DE_TEMPO = re.compile(r"^(ano|m[eê]s|dia|semana|trimestre|semestre)\b", re.I)
# a mesma grandeza com outro nome: a ficha do saldo vale para o saldo de fechamento
FICHA_DA_MEDIDA = {"Saldo de fechamento": "saldo_em_aberto", "Pendências em aberto no fechamento": "pendencias_em_aberto"}
# contagens e recortes do saldo que também não podem somar dias diferentes, além dos que dizem "semiaditivo" no comentário
SEMI_EXTRA = {"Saldo acima de 60 dias", "Saldo em cobrança externa", "Clientes com pendência", "Apólices com pendência"}
POR_EXTENSO = {"7": "sete", "30": "trinta", "60": "sessenta"}


def fontes_do_espaco() -> set:
    """As tabelas, visões e funções do espaço Genie do analista: só elas podem aparecer no SQL."""
    d = json.loads((P.RAIZ / "governanca" / "genie" / f"{ESPACO}.json").read_text(encoding="utf-8"))
    return {x["identifier"] for v in d["data_sources"].values() for x in v} | \
        {f["identifier"] for f in d["instructions"].get("sql_functions", [])}


class Recusa(ValueError):
    """Pergunta que não vira gráfico; a mensagem e as sugestões vão para a pessoa."""

    def __init__(self, msg, sugestoes=()):
        super().__init__(msg)
        self.sugestoes = list(sugestoes)[:3]


def medidas() -> dict:
    """{nome: {formato, semi, ficha}} das metric views (governanca/ontologia.sql) e das fichas de KPI."""
    fichas = {k["medida"][1]: k["id"] for k in P.fichas().values() if k.get("medida")} | FICHA_DA_MEDIDA
    s, out = (P.RAIZ / "governanca" / "ontologia.sql").read_text(encoding="utf-8"), {}
    for bloco in re.findall(r"VIEW pos_venda\.ontologia\.mv_\w+.*?AS \$\$(.*?)\$\$", s, re.S):
        for m in yaml.safe_load(bloco).get("measures", []):
            tipo = (m.get("format") or {}).get("type")
            out[m["name"]] = {"formato": {"currency": "moeda", "percentage": "percentual"}.get(tipo, "numero"),
                              "semi": not m.get("window") and ("semiaditiv" in m.get("comment", "").lower() or m["name"] in SEMI_EXTRA),
                              "ultimo_do_grupo": any(w.get("semiadditive") == "last" for w in m.get("window") or []),
                              "ficha": fichas.get(m["name"])}
    return out


@functools.lru_cache(1)
def sem_vazio() -> dict:
    """{metric view: dimensões que já trocam o vazio por um rótulo, como "Produto não identificado"}: ali o filtro não esconde nada."""
    s = (P.RAIZ / "governanca" / "ontologia.sql").read_text(encoding="utf-8")
    return {v: {d["name"].lower() for d in yaml.safe_load(b).get("dimensions", []) if re.fullmatch(r"COALESCE\(\w+, '[^']+'\)", str(d["expr"]))}
            for v, b in re.findall(r"VIEW (pos_venda\.ontologia\.mv_\w+).*?AS \$\$(.*?)\$\$", s, re.S)}


# ---------- pedido -> perguntas ----------

def separar(texto: str) -> list[str]:
    """Uma pergunta para cada assunto: a Genie junta numa consulta só o que vier na mesma frase. Separa por linha, ponto,
    ponto e vírgula, e por vírgula ou "e" quando o que segue começa um assunto novo (artigo ou palavra de pergunta)."""
    novo = r"(?=(?:o|a|os|as|quanto|quantos|quantas|qual|quais|como)\s)"
    partes = re.split(r"[\n;?]+|\.\s+|\.$|,\s*(?:e\s+)?" + novo + r"|\s+e\s+" + novo, (texto or "").strip(), flags=re.I)
    vistas = []
    for p in (re.sub(r"\s+", " ", p or "").strip(" ,.") for p in partes):
        if p and p.lower() not in (v.lower() for v in vistas):
            vistas.append(p)
    return vistas


# ---------- pergunta -> dado ----------

def checar_sql(sql: str):
    if not P.SO_LEITURA.match(sql) or P.ESCRITA.search(sql) or ";" in sql.strip().rstrip(";"):
        raise Recusa("A consulta que a Genie montou não é só de leitura. Não rodei.")
    if P.pessoais(sql, sql=True):
        raise Recusa("A consulta usa um dado pessoal, e o painel só mostra totais. Peça a mesma coisa por produto, regional ou mês.")
    ctes = {n.lower() for n in re.findall(r"(?:\bWITH|,)\s*(\w+)\s+AS\s*\(", sql, re.I)}
    fontes = {f.replace("`", "") for f in FONTE.findall(sql)} - ctes
    if not fontes or not fontes <= fontes_do_espaco() or ESCAPA.search(sql):
        raise Recusa("A consulta lê uma fonte fora da lista do pós-venda. Não rodei.")
    return sorted(fontes)


ACENTOS = {"cartao": "cartão", "credito": "crédito", "debito": "débito", "automatico": "automático", "cobranca": "cobrança",
           "negociacao": "negociação", "nao": "não"}


def rotulo(v):
    """Código vira texto legível: 03_31_A_60 -> 31 a 60 dias; CARTAO_CREDITO -> Cartão crédito. Data com hora vira data."""
    if not isinstance(v, str):
        return v
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}T[\d:.]+Z?", v):
        return v[:10]
    m = re.fullmatch(r"\d{2}_(\d+_A_\d+|ACIMA_\w+)", v)
    if m:
        return m[1].replace("_", " ").lower().removesuffix(" dias").capitalize() + " dias"
    if re.fullmatch(r"[A-ZÀ-Ú]{3,}([_ -][A-ZÀ-Ú]+)*", v):
        return " ".join(ACENTOS.get(p, p) for p in v.lower().replace("_", " ").split()).capitalize()
    return v


def arrumar(linhas: list[dict]) -> list[dict]:
    """Rótulos legíveis; tempo e faixa na ordem natural (a Genie costuma ordenar pelo valor). Nenhuma linha sai daqui."""
    cols = list(linhas[0]) if linhas else []
    cheios = {c: [l[c] for l in linhas if l[c] is not None] for c in cols}
    def todos(c, padrao):
        return cheios[c] and all(isinstance(v, str) and re.match(padrao, v) for v in cheios[c])
    chave = next((c for c in cols if todos(c, DATA.pattern + "(T|$)") and len(set(cheios[c])) > 1), None) \
        or next((c for c in cols if todos(c, r"\d{2}_(\d|ACIMA)")), None)
    ls = sorted(linhas, key=lambda l: (l[chave] is not None, l[chave] or "")) if chave else linhas
    return [{c: "Não informado" if v is None and cheios[c] and all(isinstance(x, str) and not numero(x) for x in cheios[c]) else rotulo(v)
             for c, v in l.items()} for l in ls]


def numero(v) -> bool:
    try:
        float(v)
        return True
    except ValueError:
        return False


def coluna_de_tempo_com_vazio(linhas: list[dict]) -> str | None:
    """Ponto sem data não tem lugar no eixo do tempo: quem chama roda de novo sem ele e avisa no painel."""
    for c in (linhas[0] if linhas else {}):
        vals = [l[c] for l in linhas]
        cheios = [v for v in vals if v is not None]
        if len(cheios) < len(vals) and cheios and all(isinstance(v, str) and DATA.match(v) for v in cheios):
            return c
    return None


POR_MES = "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split()


def contexto(coluna: str, v) -> str:
    """Coluna com um valor só não é eixo: vira contexto na nota, sem algarismo solto (H07): o dia exato fica na tabela."""
    if isinstance(v, str) and DATA.fullmatch(v):
        v = f"{POR_MES[int(v[5:7]) - 1]} de {v[:4]}"
    elif re.search(r"\d", str(v)):
        return ""
    return f"{humano(coluna)}: {v}."


def buscar(pergunta: str, perguntar, executar) -> dict:
    """{pergunta, sql, fonte, dataset, medidas}. perguntar(p) -> {sql, texto, sugestoes, linhas}; executar como o do sql_util."""
    pergunta = re.sub(r"\s+", " ", pergunta or "").strip()
    if not pergunta or len(pergunta) > MAX_PERGUNTA:
        raise Recusa("Escreva uma pergunta curta, de até trezentos caracteres.")
    r = perguntar(pergunta)
    sql = (r.get("sql") or "").strip().rstrip(";")
    if not sql:
        raise Recusa("A Genie não achou como responder com os dados do pós-venda.", r.get("sugestoes", []))
    fontes = checar_sql(sql)
    if (r.get("linhas") or 0) > P.MAX_LINHAS:
        raise Recusa("A resposta tem linhas demais para um painel. Peça por mês, produto ou regional.")
    c = rodar(sql, ", ".join(fontes), executar, r.get("sugestoes", []))
    apelidos = {}
    for nome, a, b in MEDIDA.findall(sql):
        apelidos[a or b or f"measure({nome})"] = nome
    return {**c, "pergunta": pergunta, "fonte": ", ".join(fontes), "medidas": apelidos}


def rodar(sql: str, fonte: str, executar, sugestoes=()) -> dict:
    """{sql, dataset, gerado_em} de um SQL já conferido, com as travas do painel_html.consultar (só leitura, sem dado pessoal, agregado)."""
    spec = {"titulo": "consulta", "datasets": {"q": {"fonte": fonte, "sql": sql}}, "paginas": []}

    def uma(s):
        estado, erro, linhas = executar(s)
        vazia = coluna_de_tempo_com_vazio(linhas) if estado == "SUCCEEDED" else None
        if vazia and "`" not in vazia:
            spec["datasets"]["q"]["sql"] = s = f"SELECT * FROM (\n{s}\n) WHERE `{vazia}` IS NOT NULL ORDER BY `{vazia}`"
            estado, erro, linhas = executar(s)
        return estado, erro, arrumar(linhas)
    with tempfile.TemporaryDirectory() as t:
        (pathlib.Path(t) / "painel.yml").write_text(yaml.safe_dump(spec, allow_unicode=True), encoding="utf-8")
        try:
            dados = P.consultar(pathlib.Path(t), uma)
        except SystemExit as e:
            raise Recusa(f"A consulta não pôde ser usada: {str(e)[:200]}") from e
    ds = dados["datasets"]["q"]
    if not ds["linhas"]:
        raise Recusa("A consulta rodou, mas não trouxe nenhuma linha. Confira o período ou o filtro.", sugestoes)
    return {"sql": spec["datasets"]["q"]["sql"], "dataset": ds, "gerado_em": dados["gerado_em"]}


# ---------- dado -> visões ----------

def sem_numero(s: str) -> str:
    """Título não leva algarismo (H07): número do nome da medida vai por extenso."""
    return re.sub(r"\s+", " ", re.sub(r"\d+", lambda m: POR_EXTENSO.get(m[0], ""), s)).strip()


def humano(coluna: str) -> str:
    s = coluna.replace("_", " ").strip()
    return s[:1].upper() + s[1:]


def visoes(i: int, c: dict, defs: dict) -> dict:
    """{nome, kpis, visoes} de uma consulta, pelo formato do resultado. Recusa saldo somado entre dias."""
    ds, n, defs = c["dataset"], f"g{i}", c.get("defs", defs)       # medida de outra metric view não herda a definição das nossas
    ls = [dict(zip(ds["colunas"], l)) for l in ds["linhas"]]
    por_caixa = {k.lower(): v for k, v in c["medidas"].items()}

    def eh_medida(col):
        vals = [l[col] for l in ls if l[col] is not None]
        return bool(vals) and all(isinstance(v, (int, float)) for v in vals) and not NOME_DE_TEMPO.match(col)
    meds = [col for col in ds["colunas"] if eh_medida(col)]
    dims = [col for col in ds["colunas"] if col not in meds]
    tempo = [d for d in dims if NOME_DE_TEMPO.match(d) or all(l[d] is None or isinstance(l[d], str) and DATA.fullmatch(l[d]) for l in ls)]

    semi = [m for m in por_caixa.values() if defs.get(m, {}).get("semi")]
    s = c["sql"]
    # um dia só; ou um dia por ponto do eixo: a própria data, ou o fim de cada mês. Filtrar um mês soma os dias dele.
    dia = {"data de referência"} | {(a or b).lower() for a, b in re.findall(r"`Data de referência`\s+AS\s+(?:`([^`]+)`|(\w+))", s, re.I)}
    uma_foto = (c.get("foto") or re.search(r"`Foto mais recente`(?!\s*=\s*false)", s, re.I) or re.search(r"`Data de referência`\s*=\s*", s)
                or any(t.lower() in dia for t in tempo) or (tempo and "`Fim de mês`" in s))
    if semi and not uma_foto:
        raise Recusa(f"A consulta somaria {semi[0].lower()} de dias diferentes, e isso infla o valor. "
                     "Peça o valor de hoje ou o do fechamento de cada mês.")

    # coluna com um valor só não é eixo: vira contexto escrito na nota ("Regional: Sul")
    unicos = {d: ls[0][d] for d in dims if len({l[d] for l in ls}) == 1 and ls[0][d] is not None}
    contextos = [x for x in (contexto(d, v) for d, v in unicos.items()) if x]
    todas_dims, dims = dims, [d for d in dims if d not in unicos]
    tempo = [d for d in tempo if d in dims]
    cats = [d for d in dims if d not in tempo]
    avisos = list(c.get("avisos", []))
    if re.search(r"\b(current_date|current_timestamp|now|getdate)\b", s, re.I):
        avisos.append("Atenção: o período foi contado pela data do relógio, que pode não ser a do dado mais recente.")
    # filtro de vazio, da Genie ou nosso, pode esconder dinheiro (L87): o painel sempre diz
    vazios = list(dict.fromkeys(x.lower() for x in re.findall(r"`([^`]+)`\s+IS\s+NOT\s+NULL", s, re.I)))
    vazios = [v for v in vazios if not all(v in sem_vazio().get(f.strip().lower(), ()) for f in c["fonte"].split(","))]
    if vazios:
        avisos.append(f"Registros sem {' ou sem '.join(vazios)} não entram.")

    def descrever(col):
        nome = por_caixa.get(col.lower())
        f = defs.get(nome, {}).get("formato")
        if not f:
            f = ("moeda" if re.search(r"valor|saldo|ticket", col, re.I) else "percentual" if re.search(r"pct|percentual|taxa", col, re.I)
                 else "numero")
        vals = [l[col] for l in ls if l[col] is not None]
        rot = nome or humano(col)
        if f == "percentual" and not all(0 <= v <= 1 for v in vals):      # variação negativa ou já multiplicada por cem
            f = "numero"
            rot += " (em fração)" if max(map(abs, vals)) <= 1 else ""
        if f == "numero" and all(float(v).is_integer() for v in vals):
            f = "quantidade"
        return {"medida": col, "rotulo": rot, "formato": f, "ficha": defs.get(nome, {}).get("ficha"),
                "semi": nome in semi or nome in FICHA_DA_MEDIDA}
    ms = [descrever(m) for m in meds]
    if cats and any(defs.get(m, {}).get("ultimo_do_grupo") for m in por_caixa.values()):
        # o último dia é o de cada grupo: um corte que zerou no meio do mês continua com o saldo do dia em que existiu
        avisos.append("Um corte que zerou antes do fechamento ainda aparece, com o valor do último dia em que existiu.")
    if not por_caixa and not c.get("arquivo"):
        avisos.append("Atenção: esta conta não usa as medidas oficiais da camada semântica.")
    nota = " ".join(contextos + avisos)
    cols = [{"coluna": d, "rotulo": humano(d), "formato": "texto"} for d in todas_dims] + \
        [{"coluna": m["medida"], "rotulo": m["rotulo"], "formato": m["formato"]} for m in ms]
    eixo, serie = (tempo or cats or [None])[0], None
    resto = [d for d in dims if d != eixo]
    if len(resto) == 1:
        serie = resto[0]
    chaves = [(l.get(eixo), l.get(serie)) for l in ls]
    so_tabela = (not ms or len(resto) > 1 or len(set(chaves)) < len(chaves) or any(l[d] is None for l in ls for d in dims)
                 or (serie and len({l[serie] for l in ls}) > P.MAX_CATEGORIAS) or (not tempo and len({l.get(eixo) for l in ls}) > MAX_BARRAS))
    nome_pag = c["pergunta"] if len(c["pergunta"]) <= 42 else c["pergunta"][:40].rsplit(" ", 1)[0] + "…"
    fora = "medida sem ficha de KPI"
    kpi = lambda m, **k: {"dataset": n, "coluna": m["medida"], "formato": m["formato"], **k,
                          **({"kpi": m["ficha"]} if m["ficha"] else {"fora_das_fichas": fora})}
    base = {"dataset": n, "colunas": cols, **({"nota": nota} if nota else {})}
    if not dims and len(ls) == 1 and ms:                                    # um número só: cartões
        return {"nome": nome_pag, "kpis": [kpi(m, titulo=sem_numero(m["rotulo"]), agregacao="unico") for m in ms],
                "visoes": [{**base, "id": f"{n}_0", "titulo": "Detalhe do número", "formato": "numero", "so_tabela": True}] if nota else []}
    if so_tabela:
        if len(resto) > 1:
            base["nota"] = (nota + " A pergunta misturou vários cortes; separe em perguntas menores para ver gráficos.").strip()
        tit = " e ".join(dict.fromkeys(sem_numero(m["rotulo"]) for m in ms[:2])) or "Resultado"
        return {"nome": nome_pag, "kpis": [], "visoes": [{**base, "id": f"{n}_0", "titulo": tit, "formato": "numero", "so_tabela": True}]}
    vs = []
    for j, m in enumerate(ms[:3]):
        por = [humano(d).lower() for d in (eixo, serie) if d]
        notas = [nota] if nota else []
        if tempo and "Mês" in eixo and not m["semi"]:
            notas.append("O mês mais recente pode estar incompleto.")
        elif tempo and "Mês" in eixo and "`Fim de mês`" not in s:     # saldo: o mês em curso traz a foto mais recente
            notas.append("O mês mais recente pode não ter fechado: nele, o valor é o da foto mais recente.")
        vs.append({**base, "id": f"{n}_{j}", "titulo": sem_numero(f"{m['rotulo']} por {' e '.join(por)}"), "eixo": eixo, "medida": m["medida"],
                   "rotulo": m["rotulo"], "formato": m["formato"], **({"nota": " ".join(notas)} if notas else {}),
                   **({"serie": serie, "rotulo_serie": humano(serie)} if serie else {}),
                   **({} if tempo else {"categoria": True}),
                   "soma": m["formato"] in ("moeda", "quantidade") and not re.search(r"m[eé]di|ticket|ranking|variação", m["rotulo"], re.I)})
    ks = [kpi(m, titulo=sem_numero(m["rotulo"]) + ": mais recente", agregacao="ultimo", comparacao="anterior",
              rotulo_comparacao="frente à data anterior") for m in ms[:2] if tempo and not serie and m["semi"]]
    return {"nome": nome_pag, "kpis": ks, "visoes": vs}


def conteudo(texto: str, consultas: list[dict], defs: dict) -> dict:
    """O que o estúdio precisa para montar os layouts, no mesmo formato do conteúdo fictício."""
    ass = [visoes(i, c, defs) for i, c in enumerate(consultas)]
    tits = list(dict.fromkeys(re.split(r" por |: ", (a["visoes"] or a["kpis"])[0]["titulo"])[0] for a in ass))
    return {"assuntos": ass, "titulo": ", ".join(tits[:3]), "fora": [], "entendido": [a["nome"] for a in ass],
            "spec": {f"g{i}": {"fonte": f'{c["fonte"]} · ' + (c.get("autor") or f'SQL montado pela Genie para "{c["pergunta"]}"'), "sql": c["sql"]}
                     for i, c in enumerate(consultas)},
            "dados": {"gerado_em": max(c["gerado_em"] for c in consultas), "origem": "Arquivo CSV enviado pela pessoa" if any(c.get("arquivo") for c in consultas) else "Databricks (consulta só leitura)", "ficticio": False,
                      "datasets": {f"g{i}": c["dataset"] for i, c in enumerate(consultas)}}}


# ---------- rede ----------

FASES = {"FETCHING_METADATA": "A Genie está lendo as tabelas", "FILTERING_CONTEXT": "A Genie está lendo as tabelas", "ASKING_AI": "A Genie está montando a consulta",
         "PENDING_WAREHOUSE": "Ligando o warehouse", "EXECUTING_QUERY": "Rodando a consulta da Genie"}


def perguntar_genie(pergunta: str, espera=240) -> dict:
    """Uma pergunta ao espaço do analista, pelo CLI e com o perfil em uso (estudio_login.py)."""
    import time
    sid = json.loads((P.RAIZ / "governanca" / "genie" / "espacos.json").read_text(encoding="utf-8"))[ESPACO]
    tarefa = conexao.atual()
    tarefa.passo(0, 0, "Mandando a pergunta à Genie")
    try:
        # a pergunta não é repetida: se a resposta se perdeu, a segunda gastaria a cota de novo
        conv = conexao.cli(["genie", "start-conversation", sid, pergunta, "--no-wait"], repetir=False)
        t0, msg = time.time(), {}
        while time.time() - t0 < espera:
            msg = conexao.cli(["genie", "get-message", sid, conv["conversation_id"], conv["message_id"]])
            tarefa.passo(0, 0, FASES.get(msg.get("status"), "A Genie está trabalhando"))
            if msg.get("status") in ("COMPLETED", "FAILED", "CANCELLED", "QUERY_RESULT_EXPIRED"):
                break
            tarefa.dormir(3)
    except conexao.Falha:
        raise
    except RuntimeError as e:
        limite = re.search(r"limit|quota|429", str(e), re.I)
        raise Recusa("O Databricks atingiu o limite de uso. Tente mais tarde." if limite
                     else "Não consegui falar com a Genie. Confira o acesso ao Databricks.") from e
    if msg.get("status") != "COMPLETED":
        raise Recusa("A Genie não terminou a resposta. Tente de novo ou escreva de outro jeito.")
    q = next((a["query"] for a in msg.get("attachments") or [] if a.get("query")), {})
    sug = next((a["suggested_questions"].get("questions") or [] for a in msg.get("attachments") or [] if a.get("suggested_questions")), [])
    return {"sql": q.get("query"), "linhas": (q.get("query_result_metadata") or {}).get("row_count"), "sugestoes": sug}


def executar_sql(sql: str):
    conexao.atual().passo(0, 0, "Rodando a consulta no warehouse")
    return conexao.executar(sql)

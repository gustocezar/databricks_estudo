"""Liga a origem do Power BI ao Unity Catalog: cada tabela do modelo que lê o Databricks é procurada no catálogo, e a
linhagem sobe dela até a base bruta. Só API (metadados): não usa warehouse, não lê linha de dado e não muda nada.

O que sai de cada objeto: existe? é tabela, view ou metric view? tem descrição, chave, tags e contrato? De onde ele vem?
As colunas que o Power BI lê existem lá? Já há metric view no caminho com uma medida de mesmo nome?

Honestidade (L41): a API não separa "não existe" de "sem permissão", então tabela não achada fica "não conferida". A
linhagem do Unity Catalog é a observada nas execuções: caminho vazio não prova que a tabela não tem origem."""
from __future__ import annotations

import concurrent.futures as cf
import datetime as dt
import json
import pathlib
import re
import sys
import unicodedata

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "governanca"))
import conexao  # noqa: E402

PROFUNDIDADE, MAX_NOS = 8, 150
BRUTA = re.compile(r"(bronze|raw|landing|stag|bruta|fonte|origem)", re.I)
NOME3 = r"`?([\w$-]+)`?\s*\.\s*`?([\w$-]+)`?\s*\.\s*`?([\w$-]+)`?"


CONTAGEM = re.compile(r"(_valid[oa]s?|_ausentes?|_invalid[oa]s?)$", re.I)      # cpf_invalido é contagem ou sinal, não o CPF


def pessoal(coluna) -> bool:
    import desenho as Q
    import migrar as M
    return M.pessoal(coluna) and not CONTAGEM.search(Q.apelido(coluna))


def _norma(s) -> str:
    s = unicodedata.normalize("NFD", str(s or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9%]", "", s)


def tabelas_do_sql(sql: str) -> list[str]:
    """Objetos de três partes lidos por um SQL escrito no Power BI. Nome mais curto depende do contexto: fica de fora."""
    s = re.sub(r"'(?:[^']|'')*'|--[^\n]*|/\*.*?\*/", " ", sql or "", flags=re.S)
    return list(dict.fromkeys(".".join(m) for m in re.findall(r"\b(?:FROM|JOIN)\s+" + NOME3, s, re.I)))


def fontes(modelo: dict) -> dict[str, dict]:
    """{tabela do modelo: {objetos, sql}} do que vem do Databricks."""
    out = {}
    for n, t in modelo["tabelas"].items():
        o = t.get("origem") or {}
        if o.get("conector") == "Databricks":
            out[n] = {"objetos": [o["objeto"]] if o.get("objeto") else tabelas_do_sql(o.get("sql")), "sql": bool(o.get("sql"))}
    return out


def colunas_ausentes(t: dict, colunas_uc: list[str]) -> list[str]:
    """Colunas que o Power BI lê e o objeto não tem. Coluna calculada em DAX não vem da origem; renome do Power Query volta."""
    ren = (t.get("origem") or {}).get("renomes") or {}
    tem = {c.lower() for c in colunas_uc}
    fs = [x.get("fonte") or c for c, x in t["colunas"].items() if not x.get("dax") and not c.startswith("RowNumber")]
    return sorted({ren.get(f, f) for f in fs if ren.get(f, f).lower() not in tem})


def _vizinhos(d: dict, lado: str) -> list[dict]:
    return [{"nome": ".".join((i["catalog_name"], i["schema_name"], i["name"])), "tipo": i.get("table_type") or ""}
            for i in (u.get("tableInfo") or {} for u in (d or {}).get(lado) or []) if i.get("name") and i.get("catalog_name") and i.get("schema_name")]


def _caiu(e):
    """Queda de conexão ou login vencido não é tabela que falta: para tudo, e o que estava gravado continua."""
    f = conexao.classificar(str(e))
    if f:
        raise f from None


def subir(objetos, ler_linhagem, profundidade=PROFUNDIDADE, limite=MAX_NOS) -> tuple[dict, dict, bool]:
    """Linhagem para cima, nível a nível, sem repetir nó. Devolve ({nó: {pais, tipo, erro}}, {metric views vistas}, cortou?)."""
    nos = {o: {"pais": [], "tipo": "", "erro": None} for o in objetos}
    mvs, fronteira, cortou = {}, list(objetos), False

    t = conexao.atual()

    def ler(n):
        t.checar()
        try:
            r = ler_linhagem(n)
            t.passo(t.feito + 1, 0, "Seguindo a linhagem até a base bruta")
            return r, None
        except (Exception, SystemExit) as e:          # noqa: BLE001 — sem permissão num nó não derruba os outros
            _caiu(e)
            return {}, str(e)[:160]
    for nivel in range(profundidade + 1):
        if not fronteira:
            break
        with cf.ThreadPoolExecutor(max_workers=3) as ex:      # a API limita a taxa (L110)
            rs = list(ex.map(ler, fronteira))
        prox = []
        for n, (d, erro) in zip(fronteira, rs):
            nos[n]["erro"] = erro
            cima = _vizinhos(d, "upstreams")
            for v in cima + _vizinhos(d, "downstreams"):
                if v["tipo"] == "METRIC_VIEW":
                    mvs[v["nome"]] = True
            for v in cima:
                if v["nome"] == n:
                    continue
                if v["nome"] not in nos:
                    if len(nos) >= limite or nivel == profundidade:
                        cortou = True
                        continue
                    nos[v["nome"]] = {"pais": [], "tipo": v["tipo"], "erro": None}
                    prox.append(v["nome"])
                if v["nome"] not in nos[n]["pais"]:
                    nos[n]["pais"].append(v["nome"])
        fronteira = prox
    return nos, mvs, cortou


def caminho(nos: dict, obj: str) -> list[list[str]]:
    """Níveis a partir do objeto: [[obj], [de onde ele lê], ...], cada nó só no primeiro nível em que aparece."""
    vistos, niveis, atual = {obj}, [[obj]], [obj]
    while True:
        prox = [p for n in atual for p in nos.get(n, {}).get("pais", []) if p not in vistos]
        prox = list(dict.fromkeys(prox))
        if not prox:
            return niveis
        vistos |= set(prox)
        niveis.append(prox)
        atual = prox


def medidas_mv(t: dict) -> list[str]:
    out = []
    for c in t.get("columns") or []:
        try:
            meta = (json.loads(c.get("type_json") or "{}").get("metadata") or {})
        except (ValueError, AttributeError):
            meta = {}
        if meta.get("metric_view.type") == "measure":
            out.append(c["name"])
    return out


def contratos(raiz: pathlib.Path) -> set[str]:
    """Tabelas com contrato de dados (ODCS) neste repositório."""
    import yaml
    out = set()
    for f in sorted((raiz / "contratos").glob("*.odcs.yaml")):
        for s in (yaml.safe_load(f.read_text(encoding="utf-8")) or {}).get("schema") or []:
            if s.get("physicalName"):
                out.add(s["physicalName"])
    return out


def ligar(inv: dict, ler_tabela, ler_linhagem, ler_tags=None, com_contrato=(), mesmo_workspace=None) -> dict:
    """Junta o inventário do Power BI com o Unity Catalog. Os leitores são funções, para testar sem rede."""
    m = inv["modelo"]
    fs = fontes(m)
    objs = list(dict.fromkeys(o for f in fs.values() for o in f["objetos"]))

    tarefa = conexao.atual()

    def ler(n):
        tarefa.checar()
        try:
            t = ler_tabela(n)
            tarefa.passo(tarefa.feito + 1, 0, "Lendo as tabelas do Unity Catalog")
            return (t, None) if t else ({}, "não existe ou sem permissão de leitura")
        except (Exception, SystemExit) as e:          # noqa: BLE001
            _caiu(e)
            return {}, str(e)[:160]
    with cf.ThreadPoolExecutor(max_workers=3) as ex:
        uc = dict(zip(objs, ex.map(ler, objs)))
    achados = [o for o in objs if not uc[o][1]]
    nos, vistas, cortou = subir(achados, ler_linhagem)

    def tags(tipo, nome):
        try:
            return ler_tags(tipo, nome) if ler_tags else None
        except (Exception, SystemExit):               # noqa: BLE001
            return None
    res = {}
    for o in objs:
        t, erro = uc[o]
        if erro:
            res[o] = {"achado": False, "erro": erro}
            continue
        cols = [c["name"] for c in t.get("columns") or []]
        pk = next((r["primary_key_constraint"].get("child_columns", []) for r in t.get("table_constraints") or [] if "primary_key_constraint" in r), [])
        nv = caminho(nos, o)
        acima = [n for x in nv[1:] for n in x]
        pess = [c for c in cols if pessoal(c)]
        sem_tag = [c for c in pess if (lambda g: g is not None and "dado_pessoal" not in g)(tags("columns", f"{o}.{c}"))]
        res[o] = {"achado": True, "tipo": t.get("table_type") or "", "descrito": bool(t.get("comment")), "colunas": cols,
                  "sem_descricao": sum(not c.get("comment") for c in t.get("columns") or []), "pk": pk, "tags": tags("tables", o),
                  "filtro_de_linha": bool((t.get("row_filter") or t.get("row_filters"))), "pessoal_sem_tag": sem_tag,
                  "contrato": sorted(n for n in [o, *acima] if n in com_contrato), "niveis": nv,
                  "linhagem_erro": nos[o]["erro"], "raizes": [n for n in acima if not nos[n]["pais"] and not nos[n]["erro"]],
                  "sem_acesso": [n for n in acima if nos[n]["erro"]]}
        if res[o]["tipo"] == "METRIC_VIEW":
            vistas[o] = True
    tabs = {}
    for n, f in fs.items():
        unico = f["objetos"][0] if len(f["objetos"]) == 1 and not f["sql"] else None
        falta = colunas_ausentes(m["tabelas"][n], res[unico]["colunas"]) if unico and res[unico]["achado"] else None
        # passo do Power Query que cria coluna: a ausência no catálogo pode ser só isso
        passo = any(p.startswith("passo do Power Query") for p in (m["tabelas"][n].get("origem") or {}).get("pendencias") or [])
        tabs[n] = {**f, "ausentes": falta, "ausencia_duvidosa": bool(falta and passo)}
    mvs = {}
    for v in sorted(vistas):
        t = ler(v)[0] if v not in uc else uc[v][0]
        mvs[v] = medidas_mv(t)
    usadas = {c["nome"] for p in inv["relatorio"]["paginas"] for v in p["visuais"] for cs in (v.get("papeis") or {}).values() for c in cs if c.get("t") == "med"}
    onde = {}
    for v, ms in mvs.items():
        for x in ms:
            onde.setdefault(_norma(x), []).append((v, x))
    inds = [{"indicador": n, "usado": n in usadas, "metric_view": v, "medida": x}
            for t in m["tabelas"].values() for n in t["medidas"] for v, x in onde.get(_norma(n), [])]
    return {"quando": dt.datetime.now().strftime("%d/%m/%Y %H:%M"), "mesmo_workspace": mesmo_workspace, "tabelas": tabs,
            "outras": {n: (t.get("origem") or {}).get("conector") for n, t in m["tabelas"].items() if n not in fs},
            "objetos": res, "metric_views": mvs, "indicadores": inds, "cortou": cortou}


def ler(pasta: pathlib.Path) -> dict | None:
    f = pasta / "catalogo_uc.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None


def completo(r: dict) -> bool:
    """Tudo o que o Power BI lê do Databricks foi achado, com as colunas e a linhagem lidas? Sem tabela não há o que dizer."""
    return bool(r["objetos"]) and all(o["achado"] and not o["linhagem_erro"] for o in r["objetos"].values()) and not any(t["ausentes"] or not t["objetos"] for t in r["tabelas"].values())


def _camadas(niveis) -> str:
    return " ← ".join(", ".join(dict.fromkeys(".".join(n.split(".")[:2]) for n in x)) for x in niveis)


def secao(r: dict) -> list[str]:
    """O trecho do LINHAGEM.md que continua do objeto do Databricks até a base bruta."""
    import migrar as M
    o = ["", "## Da tabela do Databricks até a base bruta (Unity Catalog)", "",
         f"Lido pela API em {r['quando']}, sem warehouse. A linhagem é a que o Unity Catalog observou nas execuções: caminho vazio não prova que não há origem."]
    if r["mesmo_workspace"] is False:
        o += ["", "**Atenção:** o Power BI aponta para outro workspace que não o do perfil usado aqui. O nome pode ser o mesmo e a tabela, outra."]
    o += ["", "| Tabela do modelo | Objeto | Tipo | Vem de | Colunas que faltam | Chave | Tags | Contrato no caminho |", "|---|---|---|---|---|---|---|---|"]
    for n, t in r["tabelas"].items():
        if not t["objetos"]:
            o.append(f"| {M.limpa(n)} | não reconheci a tabela | — | — | — | — | — | — |")
        for x in t["objetos"]:
            u = r["objetos"][x]
            if not u["achado"]:
                o.append(f"| {M.limpa(n)} | {x} | não achado: {M.limpa(u['erro'])} | — | — | — | — | — |")
                continue
            vem = f"linhagem não lida: {M.limpa(u['linhagem_erro'])}" if u["linhagem_erro"] else _camadas(u["niveis"][1:]) or "sem origem registrada"
            falta = "não conferido (SQL próprio)" if t["ausentes"] is None else (", ".join(t["ausentes"]) + (" (pode ser criada no Power Query)" if t["ausencia_duvidosa"] else "")) or "nenhuma"
            tg = "não lidas" if u["tags"] is None else ", ".join(sorted(u["tags"])) or "nenhuma"
            o.append(f"| {M.limpa(n)} | {x} | {u['tipo']} | {M.limpa(vem)} | {M.limpa(falta)} | {', '.join(u['pk']) or '—'} | {M.limpa(tg)} | {'sim' if u['contrato'] else 'não'} |")
    det = [(x, u) for x, u in r["objetos"].items() if u["achado"] and len(u["niveis"]) > 1]
    if det:
        o += ["", "### Caminho completo", ""]
        for x, u in det:
            o += [f"- `{x}`"] + [f"  - nível {k}: {', '.join(f'`{n}`' for n in ns)}" for k, ns in enumerate(u["niveis"]) if k]
            if u["sem_acesso"]:
                o.append(f"  - sem acesso à linhagem de: {', '.join(f'`{n}`' for n in u['sem_acesso'])}")
    if r["cortou"]:
        o += ["", f"A leitura parou no limite de {PROFUNDIDADE} níveis ou {MAX_NOS} objetos: há mais origem acima."]
    if r["indicadores"]:
        o += ["", "### Indicadores que já têm medida de mesmo nome numa metric view", "", "Mesmo nome não prova a mesma conta: compare as definições antes de trocar.", "",
              "| Indicador do Power BI | Usado no relatório | Metric view | Medida |", "|---|---|---|---|"]
        o += [f"| {M.limpa(i['indicador'])} | {'sim' if i['usado'] else 'não'} | {i['metric_view']} | {M.limpa(i['medida'])} |" for i in r["indicadores"]]
    return o


def resumo(r: dict) -> list[str]:
    """As linhas do assessment: quanto da origem está no Databricks e quanto foi ligado ao catálogo."""
    ac = [u for u in r["objetos"].values() if u["achado"]]
    falta = sum(len(t["ausentes"] or []) for t in r["tabelas"].values())
    return [f"{len(r['tabelas'])} de {len(r['tabelas']) + len(r['outras'])} tabelas do modelo leem o Databricks, de {len(r['objetos'])} objeto(s)",
            f"{len(ac)} de {len(r['objetos'])} objeto(s) achados no Unity Catalog; {falta} coluna(s) que o Power BI lê não estão lá",
            f"{sum(len(u['niveis']) > 1 for u in ac)} com a origem rastreada acima deles; {sum(bool(u['contrato']) for u in ac)} com contrato de dados no caminho",
            f"{len({i['indicador'] for i in r['indicadores'] if i['usado']})} indicador(es) do relatório já têm medida de mesmo nome em metric view"]


def melhorias(r: dict) -> list[tuple]:
    """(id, itens, área, prioridade, achado, recomendação, prática) que só o catálogo mostra."""
    from assessment import _ex
    o, ac = [], {x: u for x, u in r["objetos"].items() if u["achado"]}
    nao = [x for x, u in r["objetos"].items() if not u["achado"]]
    if nao:
        o.append(("uc-objeto-nao-achado", nao, "governança", "alta", f"{len(nao)} objeto(s) não achado(s) no Unity Catalog: {_ex(nao)}", "confirme o nome e peça USE CATALOG, USE SCHEMA e SELECT (ou BROWSE) antes de migrar", "P42"))
    falta = [f"{n}[{c}]" for n, t in r["tabelas"].items() if not t["ausencia_duvidosa"] for c in t["ausentes"] or []]
    if falta:
        o.append(("uc-coluna-ausente", falta, "governança", "alta", f"{len(falta)} coluna(s) que o Power BI lê não existem no objeto: {_ex(falta)}", "o layout mudou: acerte a origem antes de migrar, e acompanhe com a conferência de layout", "P42"))
    bruta = [x for x in ac if BRUTA.search(x.split(".")[1]) and ac[x]["tipo"] != "METRIC_VIEW"]
    if bruta:
        o.append(("uc-camada-bruta", bruta, "governança", "alta", f"{len(bruta)} tabela(s) lida(s) direto da camada bruta: {_ex(bruta)}", "leia da gold ou de uma metric view: a bruta não passou pela barreira de qualidade", "P05"))
    soltos = [x for x, u in ac.items() if not u["contrato"]]
    if soltos:
        o.append(("uc-sem-contrato", soltos, "governança", "baixa", f"{len(soltos)} objeto(s) sem contrato de dados no caminho: {_ex(soltos)}", "registre no contrato o que o relatório usa: colunas, chave, dono e prazo", "P42"))
    semd = [x for x, u in ac.items() if not u["descrito"] or u["sem_descricao"]]
    if semd:
        o.append(("uc-sem-descricao", semd, "governança", "média", f"{len(semd)} objeto(s) com descrição faltando no Unity Catalog: {_ex(semd)}", "descreva a tabela e cada coluna no catálogo; é de lá que a Genie e o relatório novo leem", "P13, P14"))
    us = sorted({i["indicador"] for i in r["indicadores"] if i["usado"]})
    if us:
        o.append(("uc-medida-pronta", us, "ontologia", "alta", f"{len(us)} indicador(es) do relatório já têm medida de mesmo nome em metric view: {_ex(us)}", "compare as definições e, se forem a mesma conta, leia da metric view em vez de refazer o DAX", "P18, P52"))
    ps = [f"{x}.{c}" for x, u in ac.items() for c in u["pessoal_sem_tag"]]
    if ps:
        o.append(("uc-pessoal-sem-tag", ps, "segurança", "alta", f"{len(ps)} coluna(s) com cara de dado pessoal sem a tag no catálogo: {_ex(ps)}", "marque com a tag `dado_pessoal`", "P15"))
    return o


def mesmo_host(inv: dict, perfil: str) -> bool | None:
    """O Power BI aponta para o workspace do perfil? None quando não dá para saber. Não grava nem mostra o endereço."""
    import subprocess
    hosts = {re.sub(r"^https?://|/.*$", "", (t.get("origem") or {}).get("host") or "").lower() for t in inv["modelo"]["tabelas"].values()} - {""}
    try:
        r = subprocess.run(["databricks", "auth", "profiles", "--skip-validate", "-o", "json"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        meu = next((p["host"] for p in json.loads(r.stdout)["profiles"] if p["name"] == perfil), None)
    except (OSError, ValueError, KeyError, subprocess.SubprocessError):
        return None
    if not hosts or not meu or not all("." in h for h in hosts):
        return None
    return hosts == {re.sub(r"^https?://|/.*$", "", meu).lower()}


def ligar_pasta(pasta: pathlib.Path, perfil=None) -> dict:
    """Lê o catálogo com a conta do perfil e regrava LINHAGEM.md e ASSESSMENT.md com o que achou."""
    import assessment as A
    import linhagem_base as LB
    import migrar as M
    LB.PERFIL = perfil or LB.PERFIL
    conexao.conferir()
    inv = json.loads((pasta / "inventario.json").read_text(encoding="utf-8"))
    r = ligar(inv, LB.ler_tabela, LB.ler_linhagem, LB.ler_tags, contratos(M.RAIZ), mesmo_host(inv, LB.PERFIL))
    aplicar(pasta, inv, r)
    A.evento(pasta, "catalogo", "ok" if completo(r) else "incompleto", objetos=len(r["objetos"]), achados=sum(u["achado"] for u in r["objetos"].values()))
    return r


def aplicar(pasta, inv, r):
    import assessment as A
    import escopo as S
    import migrar as M
    M.grava(pasta / "catalogo_uc.json", json.dumps(r, ensure_ascii=False, indent=1) + "\n")
    plano = json.loads((pasta / "plano.json").read_text(encoding="utf-8"))
    M.grava(pasta / "LINHAGEM.md", M.doc_linhagem(S.aplicar(inv, S.ler(pasta)), plano) + "\n".join(secao(r)) + "\n")
    A.gravar(pasta, inv, plano)


# ---------- testes sem rede ----------

def casos() -> list[tuple[str, bool]]:
    import copy
    import tempfile
    import assessment as A
    import homologar as HO
    import migrar as M
    import testes as T
    out = []

    def ok(n, c):
        out.append((n, bool(c)))
    inv = T.lido(T.arquivo(T.layout(T.visuais_teste()), T.tmsl()))
    ts = inv["modelo"]["tabelas"]
    fs = fontes(inv["modelo"])
    ok("catálogo: acha as tabelas do modelo que leem o Databricks", fs and all(f["objetos"] for f in fs.values()))
    ok("catálogo: SQL escrito no Power BI dá as tabelas lidas, sem comentário, texto ou nome curto",
       tabelas_do_sql("select 'from x.y.z' a from `c1`.`s`.`t1` t -- join c.s.nao\n JOIN c1.s.t2 u on 1=1 join curta") == ["c1.s.t1", "c1.s.t2"])
    nome, f0 = next(iter(fs.items()))
    alvo = f0["objetos"][0]

    def col(n, medida=False, **k):
        return {"name": n, "comment": "x", "type_json": json.dumps({"metadata": {"metric_view.type": "measure"} if medida else {}}), **k}

    def info(n, tipo="TABLE"):
        a, b, c = n.split(".")
        return {"tableInfo": {"catalog_name": a, "schema_name": b, "name": c, "table_type": tipo}}
    med = next(n for t in ts.values() for n in t["medidas"])
    usada = next(c["nome"] for p in inv["relatorio"]["paginas"] for v in p["visuais"] for cs in v["papeis"].values() for c in cs if c["t"] == "med")
    cat = {o: {"table_type": "TABLE", "comment": "x", "columns": [col(x.get("fonte") or c) for c, x in ts[n]["colunas"].items() if not x.get("dax")]} for n, f in fs.items() for o in f["objetos"]}
    cat["lago.onto.mv"] = {"table_type": "METRIC_VIEW", "columns": [col("Dia"), col(usada.upper(), True)]}
    lin = {alvo: {"upstreams": [info("lago.gold.fato"), info(alvo), {"jobInfos": [{}]}], "downstreams": [info("lago.onto.mv", "METRIC_VIEW")]},
           "lago.gold.fato": {"upstreams": [info("lago.bronze.ev"), info(alvo)]}, "lago.bronze.ev": {}}
    tag = lambda tipo, n: {}      # noqa: E731
    r = ligar(inv, lambda n: cat.get(n, {}), lambda n: lin.get(n, {}), tag, {"lago.gold.fato"})
    u = r["objetos"][alvo]
    ok("catálogo: a linhagem sobe até a base bruta, sem laço", u["niveis"] == [[alvo], ["lago.gold.fato"], ["lago.bronze.ev"]] and u["raizes"] == ["lago.bronze.ev"])
    ok("catálogo: o contrato de uma tabela do caminho conta", u["contrato"] == ["lago.gold.fato"])
    ok("catálogo: indicador com medida de mesmo nome em metric view vira candidato; dimensão não",
       [(i["indicador"], i["medida"]) for i in r["indicadores"]] == [(usada, usada.upper())] and r["metric_views"]["lago.onto.mv"] == [usada.upper()])
    ok("catálogo: tudo achado e com as colunas é completo", completo(r) and med)
    c2 = copy.deepcopy(cat)
    tirada = c2[alvo]["columns"].pop()["name"]
    r2 = ligar(inv, lambda n: c2.get(n, {}), lambda n: lin.get(n, {}), tag)
    ok("catálogo: coluna que o Power BI lê e sumiu do objeto aparece", r2["tabelas"][nome]["ausentes"] == [tirada] and not completo(r2))
    i2 = copy.deepcopy(inv)
    i2["modelo"]["tabelas"][nome]["origem"]["renomes"] = {tirada: "antiga"}
    c2[alvo]["columns"].append(col("ANTIGA"))
    ok("catálogo: coluna renomeada no Power Query é procurada pelo nome da origem", not ligar(i2, lambda n: c2.get(n, {}), lambda n: {}, tag)["tabelas"][nome]["ausentes"])
    r3 = ligar(inv, lambda n: {} if n == alvo else cat.get(n, {}), lambda n: lin.get(n, {}), tag)

    def nega(n):
        raise SystemExit("sem permissão")
    r4 = ligar(inv, lambda n: cat.get(n, {}), nega, tag)
    ok("catálogo: objeto não achado não passa por conferido", not r3["objetos"][alvo]["achado"] and not completo(r3))
    ok("catálogo: linhagem sem permissão não vira 'sem origem'", not completo(r4) and "linhagem não lida" in "\n".join(secao(r4)) and "sem origem registrada" not in "\n".join(secao(r4)))
    ok("catálogo: modelo sem tabela no Databricks não é completo", not completo({"objetos": {}, "tabelas": {}}))
    c5 = copy.deepcopy(cat)
    c5[alvo]["columns"] += [col("cpf_cliente"), col("cpf_invalido")]
    sem = ligar(inv, lambda n: c5.get(n, {}), lambda n: {}, tag)
    com = ligar(inv, lambda n: c5.get(n, {}), lambda n: {}, lambda t, n: {"dado_pessoal": "cpf"})
    nl = ligar(inv, lambda n: c5.get(n, {}), lambda n: {}, nega)
    ok("catálogo: dado pessoal sem a tag vira melhoria; contagem, com a tag, ou sem ler as tags, não",
       sem["objetos"][alvo]["pessoal_sem_tag"] == ["cpf_cliente"] and any(x[2] == "segurança" for x in melhorias(sem)) and not com["objetos"][alvo]["pessoal_sem_tag"] and not nl["objetos"][alvo]["pessoal_sem_tag"])
    ok("catálogo: outro workspace é avisado", "outro workspace" in "\n".join(secao({**r, "mesmo_workspace": False})) and "outro workspace" not in "\n".join(secao(r)))
    nos, _, cortou = subir(["a.b.n0"], lambda n: {"upstreams": [info(f"a.b.n{int(n[5:]) + 1}")]}, profundidade=3)
    ok("catálogo: linhagem funda para no limite e avisa", cortou and len(nos) == 4)

    def ao_ler(erro):
        def ler(n):
            raise SystemExit(erro)
        try:
            return subir(["a.b.n0"], ler)[0]["a.b.n0"]["erro"]
        except conexao.Falha as e:
            return e.tipo
    ok("catálogo: queda ou login vencido param a leitura; tabela sem permissão, não", [ao_ler("dial tcp: lookup x: no such host"), ao_ler('{"error":"invalid_grant"}'), ao_ler("PERMISSION_DENIED")] == ["conexao", "login", "PERMISSION_DENIED"])
    with tempfile.TemporaryDirectory() as tmp:
        pasta = pathlib.Path(tmp) / "saida" / "r1"
        salvo = (M.SAIDA, M.RAIZ)
        M.SAIDA, M.RAIZ = pasta.parent, pathlib.Path(tmp)
        try:
            M.gerar(copy.deepcopy(inv), pasta)
            ok("homologação: sem ler o catálogo, a ligação fica não conferida", [i["resultado"] for i in HO.ligacao(pasta, inv)] == [HO.NAO_CONFERIDO])
            aplicar(pasta, inv, r)
            lm, am = ((pasta / f).read_text(encoding="utf-8") for f in ("LINHAGEM.md", "ASSESSMENT.md"))
            ok("catálogo: a linhagem vai do visual à base bruta no mesmo documento", "## Do visual às colunas" in lm and "lago.bronze.ev" in lm)
            ok("catálogo: o assessment diz quantas tabelas leem o Databricks e o que foi ligado", "## Origem no Databricks" in am and "no Unity Catalog" in am and "leia da metric view" in am)
            ok("homologação: objeto achado com as colunas é aprovado", all(i["resultado"] == HO.APROVADO for i in HO.ligacao(pasta, inv) if i["id"].startswith(("L:", "C:"))))
            base = (pasta / "baseline.json").read_text(encoding="utf-8")
            aplicar(pasta, inv, r2)
            it = HO.ligacao(pasta, inv)
            ok("homologação: coluna que falta reprova sem bloquear, e a baseline não muda", any(i["resultado"] == HO.REPROVADO and not i["bloqueia"] for i in it) and (pasta / "baseline.json").read_text(encoding="utf-8") == base)
            aplicar(pasta, inv, r3)
            ok("homologação: objeto não achado fica não conferido", any(i["id"] == f"L:{alvo}" and i["resultado"] == HO.NAO_CONFERIDO for i in HO.ligacao(pasta, inv)))
            (pasta / "inventario.json").write_text(json.dumps(inv, default=str), encoding="utf-8")
            A.evento(pasta, "catalogo", "ok")
            ok("diário: ligar ao catálogo é uma etapa", A.situacao(pasta)["etapa"] == "catalogo")
        finally:
            M.SAIDA, M.RAIZ = salvo
    return out


def testar() -> int:
    cs = casos()
    for n, c in cs:
        print(f"{'ok   ' if c else 'FALHA'} {n}")
    ruins = sum(not c for _, c in cs)
    print(f"{len(cs) - ruins} de {len(cs)} testes da ligação com o Unity Catalog passaram")
    return 1 if ruins else 0


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    sys.exit(testar() if sys.argv[1:] == ["testar"] else (print("uso: catalogo_uc.py testar (o comando é `migrar.py linhagem <apelido>`)") or 2))

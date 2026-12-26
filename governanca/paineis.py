#!/usr/bin/env python3
"""Validação dos painéis AI/BI (Lakeview): boas práticas, publicação, dado e consulta (P46).

Um painel só conta como pronto quando passa por três portões, do mais barato ao que gasta cota:

  checar    sem rede (CI): estrutura que quebra o painel (versão do widget, campo sem par, dataset inexistente, linhas
            que se juntam, sobreposição, catálogo escrito na consulta) e boas práticas (tema e cores da fonte única,
            título, cabeçalho, KPI no topo, eixo único, dataset sem uso, lacuna na grade, Genie ligada).
  api       só API do Lakeview, sem warehouse: o painel do bundle existe, não está na lixeira, está publicado, com
            warehouse e credenciais embutidas, catálogo e schema em cada dataset, e o workspace igual ao repositório
            (deriva). Roda também o `checar` no JSON implantado. `--todos` valida todos os painéis do workspace.
  conferir  no warehouse (gasta cota: peça ao dono): cada dataset roda (`count(*)`), tem dado e devolve as colunas que
            os widgets usam (`DESCRIBE QUERY`); a consulta de cada widget compila (`EXPLAIN`, sem executar).
            `--executar-widgets` executa cada widget (até 1001 linhas) e confere widget vazio, percentual fora de 0 a
            1 e mais de 8 categorias na cor. `--api` confere o JSON implantado em vez do arquivo local.
  testar    sem rede: cada regra com um painel bom e um ruim, o SQL dos widgets, a deriva e o registro dos bundles.

Uso:
  python3 governanca/paineis.py checar [--arquivo x.lvdash.json] [--painel filtro] [--gravar] [--saida DIR]
  python3 governanca/paineis.py api [--todos] [--painel filtro] [--gravar] [--saida DIR]
  python3 governanca/paineis.py conferir [--api] [--executar-widgets] [--painel filtro] [--gravar] [--saida DIR]
           [--arquivo x.lvdash.json --catalogo c --schema s]
  python3 governanca/paineis.py testar

Os painéis vêm dos bundles do repositório (`resources.dashboards` em qualquer .yml: arquivo, display_name,
dataset_catalog, dataset_schema, warehouse e credenciais). O relatório (`--gravar`, padrão governanca/paineis/) tem só
nomes de painel, dataset, widget e coluna e contagens: nenhuma linha de dado, nenhum usuário (o prefixo "[dev <usuário>]"
dos bundles em modo development sai do nome) e nenhum nome de tabela. Sai com 1 se há erro e 2 se a cota acabou.
"""
import concurrent.futures as cf
import copy
import datetime
import json
import pathlib
import re
import subprocess
import sys

import yaml

RAIZ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "governanca"))
sys.path.insert(0, str(RAIZ / "docs" / "marca"))
import marca as M  # noqa: E402  fonte única das cores (docs/marca/marca.json)
from sql_util import PERFIL, CotaEsgotada, executar  # noqa: E402

SAIDA = RAIZ / "governanca" / "paineis"
# .claude: as worktrees de outras sessões (.claude/worktrees/, fora do Git) são cópias antigas, não painéis deste clone (N44)
# .local: specs/.local/ guarda as provas locais da migração do Power BI, fora do Git (em 20/12 barraram o push do loop)
IGNORAR = {".git", ".databricks", ".claude", ".local", ".venv", "node_modules", "referencias", "__pycache__"}

# versão de cada tipo de widget (skill databricks-aibi-dashboards, índice de widgets): versão errada quebra o widget.
# funnel, box e waterfall passaram de 1 para 3 no plugin 0.2.77 (24/12/2026); no 0.2.28, o instalado, ainda diziam 1
VERSOES = {"counter": 2, "table": 2, "bar": 3, "line": 3, "pie": 3, "area": 3, "scatter": 3, "heatmap": 3, "histogram": 3,
           "pivot": 3, "symbol-map": 2, "combo": 1, "choropleth-map": 1, "forecast-line": 1, "sankey": 1, "funnel": 3,
           "box": 3, "waterfall": 3, "gantt": 1, "path-map": 1, "custom-vega-viz": 1, "filter-single-select": 2,
           "filter-multi-select": 2, "filter-date-range-picker": 2, "filter-date-picker": 2, "filter-text-entry": 2,
           "range-slider": 2}
GRAFICOS = {"bar", "line", "pie", "area", "scatter", "heatmap", "histogram", "pivot", "combo", "symbol-map",
            "choropleth-map", "forecast-line", "sankey", "funnel", "box", "waterfall", "gantt", "path-map",
            "custom-vega-viz", "table"}
CAMADA_BRUTA = {"bronze", "silver", "landing", "raw", "staging", "stg", "quarentena"}
PODE_FICAR_VAZIO = {     # {("arquivo_sem_extensao", "dataset"): "motivo"}: dataset que pode voltar vazio sem ser erro
    ("pos_venda_sustentacao", "ds_alerta"): "o que o alerta avisaria agora: vazio é o dia bom (C21, 04/12)",
    ("piloto_credito_sustentacao", "ds_alerta"): "o mesmo alerta no piloto C08: vazio é o dia bom (15/12)",
    ("pos_venda_finops", "ds_regressao"): "consultas mais lentas que a própria linha de base: vazio é a semana boa (12/12)",
    ("pos_venda_finops", "ds_anomalias"): "dias anômalos de custo nos últimos 90 dias: vazio é o período sem anomalia (12/12)",
}

# código: (nível, o que a regra barra ou avisa, de onde vem)
REGRAS = {
    "E01": ("erro", "página sem pageType válido", "skill aibi-dashboards: estrutura"),
    "E02": ("erro", "linha de queryLines sem espaço ou quebra no fim (as linhas se juntam)", "skill aibi-dashboards"),
    "E03": ("erro", "versão do widget diferente da do tipo, ou tipo desconhecido", "skill aibi-dashboards: índice"),
    "E04": ("erro", "widget sem consulta ou apontando para dataset que não está no painel", "skill aibi-dashboards"),
    "E05": ("erro", "encoding sem o campo correspondente na consulta do widget", "skill aibi-dashboards"),
    "E06": ("erro", "filtro sem a consulta ou sem o campo", "skill aibi-dashboards: filtros"),
    "E07": ("erro", "nome de widget ou de dataset repetido", "skill aibi-dashboards"),
    "E08": ("erro", "widgets sobrepostos ou fora da grade (12 colunas; 6 nas páginas antigas)", "skill aibi-dashboards: grade"),
    "E09": ("erro", "catálogo.schema.tabela escrito na consulta (não segue dataset_catalog e dataset_schema; system.* pode)",
            "skill; P22"),
    "E10": ("erro", "mais de um comando SQL no dataset", "skill aibi-dashboards"),
    "A01": ("aviso", "painel sem tema (uiSettings.theme)", "skill; docs/marca"),
    "A02": ("aviso", "cor fora da fonte única ou paleta de séries fora de ordem", "docs/marca/marca.json; L97"),
    "A03": ("aviso", "widget sem título", "skill aibi-dashboards"),
    "A04": ("aviso", "página sem cabeçalho de texto no topo", "skill aibi-dashboards; P22"),
    "A05": ("aviso", "KPI abaixo dos gráficos ou com altura menor que 3", "skill aibi-dashboards"),
    "A06": ("aviso", "contador com cor (estado vai com rótulo, não com cor)", "skill dataviz"),
    "A07": ("aviso", "eixo duplo (combo)", "skill dataviz: um eixo só"),
    "A08": ("aviso", "dataset que nenhum widget usa", "skill aibi-dashboards"),
    "A09": ("aviso", "linha da página com lacuna (não ocupa a largura da grade)", "skill aibi-dashboards: grade"),
    "A10": ("aviso", "nome de widget com caractere fora de [A-Za-z0-9_-]", "skill aibi-dashboards"),
    "A11": ("aviso", "consulta ou schema do painel na camada bruta (bronze, silver, landing)", "P01, P22"),
    "A12": ("aviso", "formato compacto sem casas decimais", "skill aibi-dashboards"),
    "D01": ("dica", "sem espaço Genie ligado ao painel", "P21, P22"),
    "D02": ("dica", "SELECT * no dataset (coluna nova ou removida muda o painel sem aviso)", "P22"),
    "C01": ("erro", "consulta do dataset falha no warehouse", "P22; L41"),
    "C02": ("erro", "dataset sem dado (0 linhas)", "P22"),
    "C03": ("erro", "widget usa coluna que o dataset não devolve", "skill aibi-dashboards"),
    "C04": ("erro", "consulta do widget não compila (EXPLAIN)", "skill aibi-dashboards"),
    "C05": ("aviso", "dataset com parâmetro ou por asset_name: só os widgets foram conferidos", "P22"),
    "C06": ("aviso", "widget sem linhas (--executar-widgets)", "P22"),
    "C07": ("aviso", "formato de percentual com valor fora de 0 a 1 (--executar-widgets)", "skill aibi-dashboards"),
    "C08": ("aviso", "mais de 8 categorias na cor (--executar-widgets)", "skill dataviz"),
    "P01": ("erro", "painel do bundle não está no workspace", "R7; P22"),
    "P02": ("erro", "painel na lixeira", "P22"),
    "P03": ("erro", "painel não publicado", "P22"),
    "P04": ("erro", "dataset sem catálogo ou schema no workspace, ou diferente do bundle", "skill aibi-dashboards"),
    "P05": ("aviso", "publicado sem credenciais embutidas (cada leitor precisa de acesso às tabelas)", "P22"),
    "P06": ("aviso", "rascunho mais novo que a versão publicada", "P22"),
    "P07": ("aviso", "o painel do workspace difere do arquivo do repositório (deriva)", "AGENTS: fonte × gerado"),
    "P08": ("aviso", "warehouse do painel diferente do bundle", "P22"),
}


# ------------------------------------------------------------------------------------------------ apoio
# No painel do repositório o contrato da skill vale como erro. No painel de fora (api --todos), o workspace já aceitou o
# JSON e só a tela confirma se quebra: versão, campo sem par e nome de 3 partes saem como aviso "confirmar na tela".
REBAIXA_FORA = {"E03", "E05", "E09"}


def achado(codigo, onde, detalhe="", proprio=True):
    nivel = REGRAS[codigo][0]
    if not proprio and codigo in REBAIXA_FORA:
        nivel, detalhe = "aviso", "confirmar na tela" + (f": {detalhe}" if detalhe else "")
    return {"codigo": codigo, "nivel": nivel, "onde": onde, "detalhe": detalhe}


def nome_limpo(nome):
    """Tira o prefixo de modo development dos bundles ("[dev <usuário>] "), que traz o usuário."""
    return re.sub(r"^\s*\[[^\]]*\]\s*", "", nome or "")


def sem_literais(sql):
    sql = re.sub(r"/\*.*?\*/", " ", sql, flags=re.S)
    sql = re.sub(r"--[^\n]*", " ", sql)
    return re.sub(r"'(?:[^'\\]|\\.|'')*'", "''", sql)


IDENT = r"(?:`[^`]+`|[A-Za-z_][\w$]*)"
NOMES = re.compile(rf"\b(?:from|join)\s+({IDENT}(?:\s*\.\s*{IDENT}){{0,2}})(?![\w$])(?!\s*\()", re.I)
CTE = re.compile(rf"(?:\bwith\s+(?:recursive\s+)?|,\s*)({IDENT})\s+as\s*\(", re.I)


def nomes_de_tabela(sql):
    """Tabelas e views lidas pela consulta (sem funções de tabela e sem os nomes das CTEs)."""
    limpo = sem_literais(sql)
    ctes = {c.strip("`").lower() for c in CTE.findall(limpo)}
    nomes = [[p.strip("` ") for p in re.split(r"\s*\.\s*", m)] for m in NOMES.findall(limpo)]
    return [n for n in nomes if not (len(n) == 1 and n[0].lower() in ctes)]


def sql_dataset(ds):
    if "queryLines" in ds:
        return "".join(ds["queryLines"]).strip().rstrip(";").strip()
    if ds.get("asset_name"):
        return f"SELECT * FROM {ds['asset_name']}"
    return ""


def campos_encoding(enc):
    """Todos os fieldName das encodings (exceto anotações), em qualquer nível."""
    achados = []

    def andar(x):
        if isinstance(x, dict):
            if isinstance(x.get("fieldName"), str):
                achados.append(x["fieldName"])
            for k, v in x.items():
                if k not in ("annotations",):
                    andar(v)
        elif isinstance(x, list):
            for v in x:
                andar(v)
    andar(enc)
    return achados


def cores_hex(x):
    if isinstance(x, str):
        return [x.lower()] if re.fullmatch(r"#[0-9a-fA-F]{6}([0-9a-fA-F]{2})?", x) else []
    if isinstance(x, dict):
        return [c for v in x.values() for c in cores_hex(v)]
    if isinstance(x, list):
        return [c for v in x for c in cores_hex(v)]
    return []


CORES_MARCA = set(cores_hex(M.M))


def widgets(painel):
    for pg in painel.get("pages", []):
        for item in pg.get("layout", []):
            yield pg, item.get("widget", {}), item.get("position", {})


# ------------------------------------------------------------------------------------------------ checar (sem rede)
def colunas_grade(pg):
    """Largura da grade da página: 12 colunas em `GRID_V1`; as páginas sem `layoutVersion` podem ser da grade antiga, de
    6 colunas (painéis exportados antes da GRID_V1). Sem a marca, vale 12 se algum widget passa da coluna 6, e 6 se
    nenhum passa. Os arquivos deste repositório não trazem a marca (o workspace a acrescenta) e usam 12."""
    if pg.get("layoutVersion") == "GRID_V1":
        return 12
    fim = [int(i.get("position", {}).get("x", 0)) + int(i.get("position", {}).get("width", 0)) for i in pg.get("layout", [])]
    return 12 if any(f > 6 for f in fim) else 6


def checar(painel, proprio=True):
    """Estrutura e boas práticas de um painel (o JSON do arquivo ou o serializado do workspace). `proprio`: painel do
    repositório (contrato como erro e cores da fonte única); False para os painéis de fora (api --todos)."""
    r = []
    datasets = painel.get("datasets") or []
    nomes_ds = [d.get("name") for d in datasets]
    r += [achado("E07", f"dataset {n}", "nome repetido") for n in sorted({n for n in nomes_ds if nomes_ds.count(n) > 1})]
    for d in datasets:
        linhas = d.get("queryLines") or []
        for i, ln in enumerate(linhas[:-1]):
            if not ln.endswith((" ", "\n", "\t")):
                r.append(achado("E02", f"dataset {d['name']}", f"linha {i + 1}"))
        sql = sql_dataset(d)
        limpo = sem_literais(sql)
        if re.search(r";\s*\S", limpo):
            r.append(achado("E10", f"dataset {d['name']}"))
        nomes = nomes_de_tabela(sql)
        tres = sum(1 for n in nomes if len(n) == 3 and n[0].lower() != "system")
        if tres:
            r.append(achado("E09", f"dataset {d['name']}", f"{tres} nome(s) de 3 partes", proprio))
        brutos = sorted({n[-2].lower() for n in nomes if len(n) >= 2 and n[-2].lower() in CAMADA_BRUTA})
        if brutos:
            r.append(achado("A11", f"dataset {d['name']}", "lê " + ", ".join(brutos)))
        if re.search(r"\bselect\s+(distinct\s+)?\*", limpo, re.I):
            r.append(achado("D02", f"dataset {d['name']}"))
    pages = painel.get("pages") or []
    nomes_w = [w.get("name") for _, w, _ in widgets(painel)]
    r += [achado("E07", f"widget {n}", "nome repetido") for n in sorted({n for n in nomes_w if nomes_w.count(n) > 1})]
    usados = set()
    for pg in pages:
        tipo_pg = pg.get("pageType")
        if tipo_pg not in ("PAGE_TYPE_CANVAS", "PAGE_TYPE_GLOBAL_FILTERS"):
            r.append(achado("E01", f"página {pg.get('name')}", str(tipo_pg)))
        ocupado, kpis, graficos, textos = {}, [], [], []
        cols = colunas_grade(pg)
        for item in pg.get("layout", []):
            w, ps = item.get("widget", {}), item.get("position", {})
            nome = w.get("name", "?")
            if not re.fullmatch(r"[A-Za-z0-9_-]+", nome):
                r.append(achado("A10", f"widget {nome}"))
            x, y, lw, lh = (int(ps.get(k, 0)) for k in ("x", "y", "width", "height"))
            if tipo_pg == "PAGE_TYPE_CANVAS":
                if x < 0 or x + lw > cols:
                    r.append(achado("E08", f"widget {nome}", f"x={x} largura={lw} (grade de {cols})"))
                for yy in range(y, y + lh):
                    for xx in range(x, x + lw):
                        if (xx, yy) in ocupado and ocupado[(xx, yy)] != nome:
                            r.append(achado("E08", f"widget {nome}", f"sobrepõe {ocupado[(xx, yy)]}"))
                            break
                        ocupado[(xx, yy)] = nome
                    else:
                        continue
                    break
            for q in w.get("queries", []):
                usados.add(q.get("query", {}).get("datasetName"))
            if "spec" not in w:
                if "multilineTextboxSpec" in w:
                    textos.append(y)
                continue
            spec = w["spec"]
            tipo = spec.get("widgetType", "")
            if tipo in ("markdown", "text") and not w.get("queries"):
                textos.append(y)          # texto escrito como widget (sem consulta): conta como cabeçalho
                continue
            if tipo not in VERSOES or VERSOES[tipo] != spec.get("version"):
                r.append(achado("E03", f"widget {nome}", f"{tipo} versão {spec.get('version')} (esperada "
                                                         f"{VERSOES.get(tipo, '?')})", proprio))
            frame = spec.get("frame") or {}
            if not (frame.get("showTitle") and str(frame.get("title", "")).strip()):
                r.append(achado("A03", f"widget {nome}"))
            qs = {q.get("name"): q.get("query", {}) for q in w.get("queries", [])}
            if not qs:
                r.append(achado("E04", f"widget {nome}", "sem consulta"))
                continue
            for q in qs.values():
                if q.get("datasetName") not in nomes_ds:
                    r.append(achado("E04", f"widget {nome}", f"dataset {q.get('datasetName')}"))
            enc = spec.get("encodings") or {}
            if tipo.startswith("filter") or tipo == "range-slider":
                for f in enc.get("fields", []):
                    if "parameterName" in f:
                        continue
                    q = qs.get(f.get("queryName"))
                    if q is None or (tipo != "range-slider"
                                     and f.get("fieldName") not in {c.get("name") for c in q.get("fields", [])}):
                        r.append(achado("E06", f"widget {nome}", f"campo {f.get('fieldName')}"))
                continue
            nomes_campos = {c.get("name") for q in qs.values() for c in q.get("fields", [])}
            if not nomes_campos and campos_encoding(enc):
                r.append(achado("E05", f"widget {nome}", "consulta sem fields", proprio))
            else:
                for ref in campos_encoding(enc):
                    if ref not in nomes_campos:
                        r.append(achado("E05", f"widget {nome}", f"campo {ref}", proprio))
            for fmt in _formatos(enc):
                if fmt.get("abbreviation") == "compact" and "decimalPlaces" not in fmt:
                    r.append(achado("A12", f"widget {nome}"))
                    break
            if tipo == "counter":
                kpis.append((y, lh, nome))
                if "color" in (enc.get("value") or {}):
                    r.append(achado("A06", f"widget {nome}"))
            elif tipo in GRAFICOS:
                graficos.append(y)
            if tipo == "combo":
                r.append(achado("A07", f"widget {nome}"))
        if tipo_pg != "PAGE_TYPE_CANVAS" or not pg.get("layout"):
            continue
        topo = min(int(i.get("position", {}).get("y", 0)) for i in pg["layout"])
        if topo not in textos:
            r.append(achado("A04", f"página {pg.get('name')}"))
        if kpis and graficos and min(k[0] for k in kpis) > min(graficos):
            r.append(achado("A05", f"página {pg.get('name')}", "KPI abaixo do primeiro gráfico"))
        r += [achado("A05", f"widget {n}", f"altura {h}") for _, h, n in kpis if h < 3]
        linhas = {}
        for (xx, yy) in ocupado:
            linhas[yy] = linhas.get(yy, 0) + 1
        lacunas = sorted(yy for yy, n in linhas.items() if n < cols)
        if lacunas:
            r.append(achado("A09", f"página {pg.get('name')}", "y=" + ",".join(map(str, lacunas[:8]))
                            + ("…" if len(lacunas) > 8 else "")))
    r += [achado("A08", f"dataset {n}") for n in nomes_ds if n not in usados]
    ui = painel.get("uiSettings") or {}
    tema = ui.get("theme")
    if not tema:
        r.append(achado("A01", "painel"))
    if proprio:
        fora = sorted(set(cores_hex(ui)) | {c for _, w, _ in widgets(painel) for c in cores_hex(w.get("spec", {}))})
        fora = [c for c in fora if c not in CORES_MARCA]
        if fora:
            r.append(achado("A02", "painel", f"{len(fora)} cor(es): " + ", ".join(fora[:5])))
        if tema and [c.lower() for c in tema.get("visualizationColors", [])] != [c.lower() for c in M.SERIES]:
            r.append(achado("A02", "painel", "visualizationColors fora da ordem de marca.json"))
    genie = ui.get("genieSpace") or {}
    if not (genie.get("isEnabled") and genie.get("overrideId")):
        r.append(achado("D01", "painel"))
    return r


def _formatos(enc):
    out = []

    def andar(x):
        if isinstance(x, dict):
            if isinstance(x.get("format"), dict):
                out.append(x["format"])
            for v in x.values():
                andar(v)
        elif isinstance(x, list):
            for v in x:
                andar(v)
    andar(enc)
    return out


# ------------------------------------------------------------------------------------------------ registro dos bundles
def _raiz_bundle(yml, raiz):
    p = yml.parent
    while True:
        if (p / "databricks.yml").exists():
            return p
        if p == raiz or p.parent == p:
            return None
        p = p.parent


def _variaveis(raiz_bundle, alvo="dev"):
    if raiz_bundle is None:
        return {}
    doc = yaml.safe_load((raiz_bundle / "databricks.yml").read_text(encoding="utf-8")) or {}
    v = {k: (d or {}).get("default") for k, d in (doc.get("variables") or {}).items()}
    v.update(((doc.get("targets") or {}).get(alvo) or {}).get("variables") or {})
    return v


def _resolver(valor, variaveis):
    m = re.fullmatch(r"\$\{var\.([\w-]+)\}", str(valor)) if valor is not None else None
    return variaveis.get(m.group(1), valor) if m else valor


def registro(raiz=RAIZ):
    """Painéis declarados nos bundles do repositório (resources.dashboards)."""
    itens = []
    for yml in sorted([*raiz.rglob("*.yml"), *raiz.rglob("*.yaml")]):
        if IGNORAR & set(yml.relative_to(raiz).parts):
            continue
        try:
            doc = yaml.safe_load(yml.read_text(encoding="utf-8"))
        except (yaml.YAMLError, UnicodeDecodeError):
            continue
        painels = ((doc or {}).get("resources") or {}).get("dashboards") if isinstance(doc, dict) else None
        if not painels:
            continue
        var = _variaveis(_raiz_bundle(yml, raiz))
        for chave, d in painels.items():
            arq = (yml.parent / d["file_path"]).resolve()
            itens.append({"chave": chave, "nome": d.get("display_name", chave), "arquivo": arq,
                          "bundle": yml.relative_to(raiz).as_posix(),
                          "catalogo": _resolver(d.get("dataset_catalog"), var),
                          "schema": _resolver(d.get("dataset_schema"), var),
                          "warehouse": _resolver(d.get("warehouse_id"), var),
                          "credenciais": bool(d.get("embed_credentials", True))})
    return itens


def _filtrar(itens, filtro):
    if not filtro:
        return itens
    f = filtro.lower()
    return [i for i in itens if f in i["chave"].lower() or f in i["nome"].lower() or f in pathlib.Path(i["arquivo"]).stem.lower()]


def _rel(p):
    try:
        return pathlib.Path(p).resolve().relative_to(RAIZ).as_posix()
    except ValueError:
        return pathlib.Path(p).name


# ------------------------------------------------------------------------------------------------ API do Lakeview
def cli_json(*args):
    out = subprocess.run(["databricks", *args, "--profile", PERFIL, "-o", "json"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if out.returncode:
        return None, (out.stderr or out.stdout).strip().splitlines()[-1][:300] if (out.stderr or out.stdout).strip() else "falhou"
    return json.loads(out.stdout or "null"), ""


def normalizar(painel):
    """O workspace acrescenta catálogo e schema em cada dataset e layoutVersion em cada página, e junta as linhas de
    queryLines que não terminam em quebra: compara-se o SQL inteiro, sem esses acréscimos."""
    p = copy.deepcopy(painel)
    for d in p.get("datasets", []):
        d.pop("catalog", None)
        d.pop("schema", None)
        if "queryLines" in d:
            d["queryLines"] = "".join(d["queryLines"])
    for pg in p.get("pages", []):
        pg.pop("layoutVersion", None)
    return p


def diferencas(a, b, caminho="", limite=5):
    out = []
    if type(a) is not type(b):
        return [caminho or "/"]
    if isinstance(a, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                out.append(f"{caminho}/{k}")
            else:
                out += diferencas(a[k], b[k], f"{caminho}/{k}", limite)
            if len(out) >= limite:
                break
    elif isinstance(a, list):
        if len(a) != len(b):
            return [f"{caminho} ({len(a)}≠{len(b)})"]
        for i, (x, y) in enumerate(zip(a, b)):
            out += diferencas(x, y, f"{caminho}[{i}]", limite)
            if len(out) >= limite:
                break
    elif a != b:
        out.append(caminho or "/")
    return out[:limite]


def _data(s):
    try:
        return datetime.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except ValueError:
        return None


def avaliar_publicacao(info, publicado, erro_pub, esperado=None):
    """Achados de publicação de um painel do workspace (get e get-published); `esperado` vem do bundle."""
    r = []
    if info.get("lifecycle_state") == "TRASHED":
        r.append(achado("P02", "painel"))
    if publicado is None:
        r.append(achado("P03", "painel", erro_pub[:120]))
    else:
        if not publicado.get("embed_credentials"):
            r.append(achado("P05", "painel"))
        u, rv = _data(info.get("update_time")), _data(publicado.get("revision_create_time"))
        if u and rv and (u - rv).total_seconds() > 120:
            r.append(achado("P06", "painel", f"rascunho {info.get('update_time')[:16]}, publicado "
                                            f"{publicado.get('revision_create_time')[:16]}"))
    serial = json.loads(info.get("serialized_dashboard") or "{}")
    if esperado:
        if esperado.get("warehouse") and info.get("warehouse_id") != esperado["warehouse"]:
            r.append(achado("P08", "painel"))
        for d in serial.get("datasets", []):
            if d.get("asset_name"):
                continue
            catalogo = esperado.get("catalogo")
            # catálogo deixado para o deploy (variável sem valor padrão, passada por --var para o nome real ficar fora
            # do Git, R10): vale qualquer catálogo preenchido, com o schema do bundle
            if not catalogo and d.get("catalog") and d.get("schema") == esperado.get("schema"):
                continue
            if (d.get("catalog"), d.get("schema")) != (catalogo, esperado.get("schema")):
                r.append(achado("P04", f"dataset {d.get('name')}", f"{d.get('catalog')}.{d.get('schema')}"))
        local = json.loads(pathlib.Path(esperado["arquivo"]).read_text(encoding="utf-8"))
        dif = diferencas(normalizar(local), normalizar(serial))
        if dif:
            r.append(achado("P07", "painel", "; ".join(dif[:3]) + " (rode o bundle deploy)"))
    else:
        r += [achado("P04", f"dataset {d.get('name')}", "nome simples sem catálogo ou schema") for d in serial.get("datasets", [])
              if not d.get("asset_name") and not (d.get("catalog") and d.get("schema"))
              and any(len(n) < 3 for n in nomes_de_tabela(sql_dataset(d)))]
    return r, serial


def cmd_api(todos=False, filtro=None):
    lista, erro = cli_json("lakeview", "list")
    if lista is None:
        sys.exit(f"lakeview list falhou: {erro}")
    lista = lista if isinstance(lista, list) else lista.get("dashboards", [])
    por_nome = {}
    for d in lista:
        por_nome.setdefault(nome_limpo(d.get("display_name")), []).append(d)
    alvos = []
    for item in _filtrar(registro(), filtro):
        cands = por_nome.get(item["nome"], [])
        if not cands:
            alvos.append((item["nome"], None, item))
            continue
        cands.sort(key=lambda d: (d.get("lifecycle_state") == "ACTIVE", d.get("update_time", "")), reverse=True)
        alvos.append((item["nome"], cands[0]["dashboard_id"], item))
    if todos:
        nossos = {a[1] for a in alvos}
        alvos += [(nome_limpo(d.get("display_name")), d["dashboard_id"], None) for d in lista
                  if d["dashboard_id"] not in nossos and (not filtro or filtro.lower() in nome_limpo(d.get("display_name")).lower())]

    def um(alvo):
        nome, ident, esperado = alvo
        base = {"painel": nome, "id": ident, "origem": esperado["bundle"] if esperado else "workspace"}
        if ident is None:
            return {**base, "achados": [achado("P01", "painel", f"bundle {esperado['bundle']}")]}
        info, e1 = cli_json("lakeview", "get", ident)
        if info is None:
            return {**base, "achados": [achado("P01", "painel", e1)]}
        pub, e2 = cli_json("lakeview", "get-published", ident)
        r, serial = avaliar_publicacao(info, pub, e2, esperado)
        r += checar(serial, proprio=esperado is not None) if serial else []
        return {**base, "datasets": len(serial.get("datasets", [])), "widgets": sum(1 for _ in widgets(serial)),
                "achados": r}
    with cf.ThreadPoolExecutor(6) as ex:
        return list(ex.map(um, alvos))


# ------------------------------------------------------------------------------------------------ conferir (warehouse)
AGREGA = re.compile(r"\b(sum|avg|mean|count|count_if|min|max|median|any_value|first|last|stddev\w*|std|variance|var_\w+|"
                    r"percentile\w*|approx_\w+|collect_\w+|measure|bool_\w+|every|some|mode|array_agg|corr|covar_\w+|"
                    r"max_by|min_by|sum_distinct)\s*\(", re.I)


def expandir(expr, colunas):
    """Troca a medida ou coluna calculada do dataset (`columns`) pela expressão dela."""
    for c in colunas or []:
        nome = re.escape(c.get("displayName", ""))
        if not nome:
            continue
        expr = re.sub(rf"MEASURE\(\s*`{nome}`\s*\)", lambda _: f"({c['expression']})", expr, flags=re.I)
        expr = re.sub(rf"`{nome}`", lambda _: f"({c['expression']})", expr)
    return expr


def sql_widget(q, ds_sql, colunas=None):
    """A consulta que o painel roda para um widget: os campos sobre o dataset, agrupados pelas dimensões."""
    # COUNT(`*`) é como o AI/BI escreve "contar linhas"; no SQL que o EXPLAIN compila, vira COUNT(*) (C21, 04/12)
    campos = [(f["name"], expandir(f["expression"], colunas).replace("`*`", "*")) for f in q.get("fields", [])]
    sel = ", ".join(f"{e} AS `{n.replace('`', '')}`" for n, e in campos)
    sql = f"SELECT {sel} FROM ({ds_sql}) AS ds"
    if not q.get("disaggregated", False):
        grupo = [e for _, e in campos if not AGREGA.search(e)]
        if grupo:
            sql += " GROUP BY " + ", ".join(grupo)
    return sql


def colunas_usadas(expr, colunas=None):
    calculadas = {c.get("displayName", "").lower() for c in colunas or []}
    return [c for c in re.findall(r"`([^`]+)`", expr) if c.lower() not in calculadas and c != "*"]


def erro_explain(estado, erro, linhas):
    if estado != "SUCCEEDED":
        return erro or estado
    texto = " ".join(str(v) for ln in linhas for v in ln.values())
    m = re.search(r"(Error occurred during query planning|AnalysisException|\[[A-Z_]+\])[^\n]*", texto)
    return m.group(0)[:300] if m else ""


def conferir_painel(nome, painel, catalogo_padrao, schema_padrao, executar_widgets=False, paralelo=4):
    """Roda os datasets e compila os widgets de um painel. Levanta CotaEsgotada (o chamador interrompe)."""
    r, ds = [], {d["name"]: d for d in painel.get("datasets", [])}
    cols = {}

    def lugar(d):
        return d.get("catalog") or catalogo_padrao, d.get("schema") or schema_padrao

    def dataset(d):
        sql, (cat, sch) = sql_dataset(d), lugar(d)
        if d.get("parameters") or d.get("asset_name") or not sql:
            return d["name"], None, None, "C05"
        e1, m1, l1 = executar(f"DESCRIBE QUERY {sql}", cat, sch)
        if e1 != "SUCCEEDED":
            return d["name"], None, m1 or e1, None
        e2, m2, l2 = executar(f"SELECT count(*) AS linhas FROM ({sql}) AS ds", cat, sch)
        if e2 != "SUCCEEDED":
            return d["name"], None, m2 or e2, None
        return d["name"], ({x["col_name"].lower() for x in l1}, int(l2[0]["linhas"])), None, None
    with cf.ThreadPoolExecutor(paralelo) as ex:
        resultados = list(ex.map(dataset, ds.values()))
    linhas_ds = {}
    for n, ok, erro, aviso in resultados:
        if aviso:
            r.append(achado(aviso, f"dataset {n}"))
        elif erro:
            r.append(achado("C01", f"dataset {n}", erro[:200]))
        else:
            cols[n], linhas_ds[n] = ok
            if ok[1] == 0 and (pathlib.Path(nome).stem, n) not in PODE_FICAR_VAZIO:  # C02 e C06 seguem a mesma lista
                r.append(achado("C02", f"dataset {n}"))
    tarefas = []
    for _, w, _ in widgets(painel):
        spec = w.get("spec") or {}
        for q in w.get("queries", []):
            qq = q.get("query", {})
            d = ds.get(qq.get("datasetName"))
            if d is None or d["name"] not in cols:
                continue
            faltam = sorted({c for f in qq.get("fields", []) for c in colunas_usadas(f.get("expression", ""), d.get("columns"))
                             if c.lower() not in cols[d["name"]]})
            if faltam:
                r.append(achado("C03", f"widget {w.get('name')}", ", ".join(faltam[:5])))
                continue
            tipo = spec.get("widgetType", "")
            if tipo.startswith("filter") or tipo == "range-slider":
                continue
            tarefas.append((w, spec, d, sql_widget(qq, sql_dataset(d), d.get("columns"))))

    def widget(t):
        w, spec, d, sql = t
        cat, sch = lugar(d)
        erro = erro_explain(*executar(f"EXPLAIN {sql}", cat, sch))
        if erro or not executar_widgets:
            return w, spec, erro, None
        estado, msg, linhas = executar(f"SELECT * FROM ({sql}) AS w LIMIT 1001", cat, sch)
        return w, spec, (msg or estado) if estado != "SUCCEEDED" else "", linhas
    with cf.ThreadPoolExecutor(paralelo) as ex:
        for w, spec, erro, linhas in ex.map(widget, tarefas):
            nome_w = w.get("name")
            if erro:
                r.append(achado("C04", f"widget {nome_w}", erro[:200]))
                continue
            if linhas is None:
                continue
            ds_w = ((w.get("queries") or [{}])[0].get("query") or {}).get("datasetName")
            if not linhas and (pathlib.Path(nome).stem, ds_w) not in PODE_FICAR_VAZIO:
                r.append(achado("C06", f"widget {nome_w}"))
            enc = spec.get("encodings") or {}
            pct = [c.get("fieldName") for c in _com_formato(enc, "number-percent")]
            for f in pct:
                vals = [abs(float(x[f])) for x in linhas if x.get(f) not in (None, "")]
                if vals and max(vals) > 1.5:
                    r.append(achado("C07", f"widget {nome_w}", f"{f}: máximo {max(vals):.2f}"))
            cor = (enc.get("color") or {}).get("fieldName")
            if cor and (enc.get("color") or {}).get("scale", {}).get("type") == "categorical":
                n = len({x.get(cor) for x in linhas})
                if n > 8:
                    r.append(achado("C08", f"widget {nome_w}", f"{n} categorias"))
    return r, {"datasets": len(ds), "com_dado": sum(1 for v in linhas_ds.values() if v), "widgets_compilados": len(tarefas)}


def _com_formato(enc, tipo):
    out = []

    def andar(x):
        if isinstance(x, dict):
            if (x.get("format") or {}).get("type") == tipo and x.get("fieldName"):
                out.append(x)
            for v in x.values():
                andar(v)
        elif isinstance(x, list):
            for v in x:
                andar(v)
    andar(enc)
    return out


def cmd_conferir(usar_api=False, filtro=None, executar_widgets=False, arquivo=None, catalogo=None, schema=None):
    alvos = []
    if arquivo:
        alvos.append((pathlib.Path(arquivo).stem, json.loads(pathlib.Path(arquivo).read_text(encoding="utf-8")), catalogo, schema, arquivo))
    elif usar_api:
        lista, erro = cli_json("lakeview", "list")
        if lista is None:
            sys.exit(f"lakeview list falhou: {erro}")
        por_nome = {nome_limpo(d.get("display_name")): d["dashboard_id"] for d in lista if d.get("lifecycle_state", "ACTIVE") == "ACTIVE"}
        for item in _filtrar(registro(), filtro):
            if item["nome"] in por_nome:
                info, _ = cli_json("lakeview", "get", por_nome[item["nome"]])
                if info:
                    alvos.append((item["nome"], json.loads(info["serialized_dashboard"]), item["catalogo"], item["schema"], item["arquivo"]))
    else:
        for item in _filtrar(registro(), filtro):
            alvos.append((item["nome"], json.loads(pathlib.Path(item["arquivo"]).read_text(encoding="utf-8")),
                          item["catalogo"], item["schema"], item["arquivo"]))
    saida, interrompido = [], ""
    for nome, painel, cat, sch, arq in alvos:
        print(f"conferindo {nome} ...", flush=True)
        try:
            r, resumo = conferir_painel(pathlib.Path(arq).stem, painel, cat, sch, executar_widgets)
        except CotaEsgotada as e:
            interrompido = f"warehouse sem cota (Free Edition) em {nome}: {str(e)[:120]}"
            break
        saida.append({"painel": nome, "origem": "workspace" if usar_api else _rel(arq), **resumo, "achados": r})
    return saida, interrompido


# ------------------------------------------------------------------------------------------------ relatório
def resumo(itens):
    n = {"erro": 0, "aviso": 0, "dica": 0}
    for i in itens:
        for a in i["achados"]:
            n[a["nivel"]] += 1
    return n


def imprimir(itens, titulo):
    print(f"\n{titulo}")
    for i in itens:
        c = resumo([i])
        print(f"\n  {i['painel']}  [{i.get('origem', '')}]  erros {c['erro']} · avisos {c['aviso']} · dicas {c['dica']}")
        for a in sorted(i["achados"], key=lambda a: ("erro", "aviso", "dica").index(a["nivel"])):
            print(f"    {a['nivel']:<5} {a['codigo']} {a['onde']}: {REGRAS[a['codigo']][1]}"
                  + (f" ({a['detalhe']})" if a["detalhe"] else ""))
    t = resumo(itens)
    print(f"\n  total: {len(itens)} painel(is) · erros {t['erro']} · avisos {t['aviso']} · dicas {t['dica']}")


def gravar(itens, comando, saida, interrompido=""):
    saida = pathlib.Path(saida)
    saida.mkdir(parents=True, exist_ok=True)
    titulo = {"checar": "estrutura e boas práticas (sem rede)", "api": "publicação (API do Lakeview, sem warehouse)",
              "api_todos": "todos os painéis do workspace (API do Lakeview, sem warehouse)",
              "conferir": "dado e consulta (warehouse)"}[comando]
    hoje = datetime.date.today().isoformat()
    (saida / f"{comando}.json").write_text(json.dumps({"comando": comando, "data": hoje, "interrompido": interrompido,
                                                       "paineis": itens}, ensure_ascii=False, indent=1), encoding="utf-8")
    t = resumo(itens)
    md = [f"# Validação dos painéis: {titulo}", "",
          f"> Gerado por `governanca/paineis.py {comando.replace('_todos', ' --todos')}` em {hoje} (P46). Só metadados e contagens: nenhuma linha de "
          "dado, nenhum usuário. Erro quebra o painel ou a publicação; aviso é boa prática; dica é sugestão.", ""]
    if interrompido:
        md += [f"**Interrompido:** {interrompido}. Os painéis que faltam não foram conferidos.", ""]
    md += [f"**{len(itens)} painel(is): {t['erro']} erro(s), {t['aviso']} aviso(s), {t['dica']} dica(s).**", "",
           "| Painel | Origem | Erros | Avisos | Dicas |", "|---|---|---|---|---|"]
    for i in itens:
        c = resumo([i])
        md.append(f"| {i['painel']} | `{i.get('origem', '')}` | {c['erro']} | {c['aviso']} | {c['dica']} |")
    for i in itens:
        if not i["achados"]:
            continue
        md += ["", f"## {i['painel']}", ""]
        for a in sorted(i["achados"], key=lambda a: (("erro", "aviso", "dica").index(a["nivel"]), a["codigo"])):
            md.append(f"- **{a['codigo']}** ({a['nivel']}) {a['onde']}: {REGRAS[a['codigo']][1]}"
                      + (f" ({a['detalhe']})" if a["detalhe"] else ""))
    md += ["", "## Regras", "", "| Código | Nível | O que confere | De onde vem |", "|---|---|---|---|"]
    md += [f"| {k} | {v[0]} | {v[1]} | {v[2]} |" for k, v in REGRAS.items()]
    (saida / f"{comando.upper()}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"\ngravado em {_rel(saida)}/{comando.upper()}.md e {comando}.json")


# ------------------------------------------------------------------------------------------------ testes sem rede
def painel_bom():
    ds = [{"name": "ds_kpi", "displayName": "KPIs", "queryLines": ["SELECT dia, valor, taxa ", "FROM v_kpi"]}]

    def q(nome, campos, ds_nome="ds_kpi", desagregado=False):
        return [{"name": nome, "query": {"datasetName": ds_nome, "fields": campos, "disaggregated": desagregado}}]
    soma = {"name": "sum(valor)", "expression": "SUM(`valor`)"}
    dia = {"name": "daily(dia)", "expression": 'DATE_TRUNC("DAY", `dia`)'}
    fmt = {"type": "number", "abbreviation": "compact", "decimalPlaces": {"type": "max", "places": 1}}

    def kpi(n, x):
        return {"widget": {"name": n, "queries": q("main_query", [soma]), "spec": {
            "version": 2, "widgetType": "counter", "encodings": {"value": {"fieldName": "sum(valor)", "format": fmt}},
            "frame": {"showTitle": True, "title": n}}}, "position": {"x": x, "y": 1, "width": 4, "height": 3}}

    def grafico(n, tipo, x):
        return {"widget": {"name": n, "queries": q("main_query", [dia, soma]), "spec": {
            "version": 3, "widgetType": tipo, "encodings": {"x": {"fieldName": "daily(dia)"}, "y": {"fieldName": "sum(valor)"}},
            "frame": {"showTitle": True, "title": n}}}, "position": {"x": x, "y": 4, "width": 6, "height": 5}}
    filtro = {"widget": {"name": "f_dia", "queries": q("f_dia_ds_kpi", [{"name": "dia", "expression": "`dia`"}]), "spec": {
        "version": 2, "widgetType": "filter-date-range-picker", "encodings": {"fields": [
            {"fieldName": "dia", "queryName": "f_dia_ds_kpi"}]}, "frame": {"showTitle": True, "title": "Dia"}}},
        "position": {"x": 0, "y": 0, "width": 4, "height": 2}}
    return {"datasets": ds, "pages": [
        {"name": "visao", "displayName": "Visão", "pageType": "PAGE_TYPE_CANVAS", "layout": [
            {"widget": {"name": "cabecalho", "multilineTextboxSpec": {"lines": ["# Título\n"]}},
             "position": {"x": 0, "y": 0, "width": 12, "height": 1}},
            kpi("k1", 0), kpi("k2", 4), kpi("k3", 8), grafico("g1", "bar", 0), grafico("g2", "line", 6)]},
        {"name": "filtros", "displayName": "Filtros", "pageType": "PAGE_TYPE_GLOBAL_FILTERS", "layout": [filtro]}],
        "uiSettings": {"theme": M.tema_aibi(), "genieSpace": {"isEnabled": True, "overrideId": "x", "enablementMode": "ENABLED"}}}


def testar():
    casos = []

    def codigos(p, **kw):
        return {a["codigo"] for a in checar(p, **kw)}
    bom = painel_bom()
    casos.append(("painel bom: nenhum achado", codigos(bom) == set()))

    def caso(nome, mudar, esperado, **kw):
        p = copy.deepcopy(bom)
        mudar(p)
        got = codigos(p, **kw)
        casos.append((f"{esperado}: {nome}", esperado in got))
    pg, kp = (lambda p: p["pages"][0]), (lambda p: p["pages"][0]["layout"][1]["widget"])
    caso("página sem pageType", lambda p: pg(p).pop("pageType"), "E01")
    caso("linhas que se juntam", lambda p: p["datasets"][0].update(queryLines=["SELECT dia, valor, taxa", "FROM v_kpi"]), "E02")
    caso("versão errada", lambda p: kp(p)["spec"].update(version=3), "E03")
    e03 = lambda t, n: "E03" in codigos({**bom, "pages": [{**pg(bom), "layout": [{"widget": {**kp(bom), "spec": {**kp(bom)["spec"], "widgetType": t, "version": n}}, "position": pg(bom)["layout"][1]["position"]}]}]})  # noqa: E731
    casos.append(("E03: funil, box e cascata são da versão 3, e a 1 não passa", all(e03(t, 1) and not e03(t, 3) for t in ("funnel", "box", "waterfall"))))
    caso("dataset inexistente", lambda p: kp(p)["queries"][0]["query"].update(datasetName="ds_x"), "E04")
    caso("encoding sem campo", lambda p: kp(p)["spec"]["encodings"]["value"].update(fieldName="avg(x)"), "E05")
    caso("filtro sem consulta", lambda p: p["pages"][1]["layout"][0]["widget"]["spec"]["encodings"]["fields"][0].update(queryName="q"), "E06")
    caso("widget repetido", lambda p: kp(p).update(name="k2"), "E07")
    caso("sobreposição", lambda p: pg(p)["layout"][2]["position"].update(x=2), "E08")
    caso("fora da grade", lambda p: pg(p)["layout"][3]["position"].update(width=6), "E08")
    caso("3 partes", lambda p: p["datasets"][0].update(queryLines=["SELECT dia, valor, taxa ", "FROM pos_venda.gold.v_kpi"]), "E09")
    caso("dois comandos", lambda p: p["datasets"][0].update(queryLines=["SELECT 1; ", "SELECT 2"]), "E10")
    caso("sem tema", lambda p: p["uiSettings"].pop("theme"), "A01")
    caso("cor fora da marca", lambda p: kp(p)["spec"]["encodings"]["value"].update(color={"value": "#123456"}), "A02")
    caso("paleta fora de ordem", lambda p: p["uiSettings"]["theme"].update(visualizationColors=list(reversed(M.SERIES))), "A02")
    caso("sem título", lambda p: kp(p)["spec"].pop("frame"), "A03")
    caso("sem cabeçalho", lambda p: pg(p)["layout"].pop(0), "A04")
    caso("KPI baixo", lambda p: kp(p) and pg(p)["layout"][1]["position"].update(height=2), "A05")
    caso("contador com cor", lambda p: kp(p)["spec"]["encodings"]["value"].update(color={"fieldName": "sum(valor)"}), "A06")
    caso("combo", lambda p: pg(p)["layout"][4]["widget"]["spec"].update(widgetType="combo", version=1), "A07")
    caso("dataset sem uso", lambda p: p["datasets"].append({"name": "ds_sobra", "queryLines": ["SELECT 1"]}), "A08")
    caso("lacuna", lambda p: pg(p)["layout"].pop(5), "A09")
    caso("nome ruim", lambda p: pg(p)["layout"][4]["widget"].update(name="gráfico 1"), "A10")
    caso("camada bruta", lambda p: p["datasets"][0].update(queryLines=["SELECT dia, valor, taxa ", "FROM bronze.eventos"]), "A11")
    caso("compacto sem casas", lambda p: kp(p)["spec"]["encodings"]["value"].update(format={"type": "number", "abbreviation": "compact"}), "A12")
    caso("sem Genie", lambda p: p["uiSettings"].pop("genieSpace"), "D01")
    p = copy.deepcopy(bom)
    for item in pg(p)["layout"]:
        item["position"].update(x=item["position"]["x"] // 2, width=item["position"]["width"] // 2)
    casos.append(("grade antiga de 6 colunas: sem lacuna nem fora da grade", not {"A09", "E08"} & codigos(p)))
    pg(p)["layoutVersion"] = "GRID_V1"
    casos.append(("GRID_V1 ocupando só 6 colunas: lacuna", "A09" in codigos(p)))
    p = copy.deepcopy(bom)
    p["pages"][0]["layout"][0]["widget"] = {"name": "cabecalho", "spec": {"version": 1, "widgetType": "markdown"}}
    casos.append(("texto como widget markdown: sem achado", codigos(p) == set()))
    caso("SELECT *", lambda p: p["datasets"][0].update(queryLines=["SELECT * ", "FROM v_kpi"]), "D02")
    casos.append(("painel de fora: cor livre não é aviso", "A02" not in codigos(
        {**bom, "uiSettings": {**bom["uiSettings"], "theme": {**bom["uiSettings"]["theme"], "fontColor": {"light": "#123456"}}}},
        proprio=False)))
    p = copy.deepcopy(bom)
    p["pages"][0]["layout"][1]["widget"]["spec"]["version"] = 3
    p["datasets"][0]["queryLines"] = ["SELECT dia, valor, taxa ", "FROM main.x.v_kpi"]
    nv = {(a["codigo"], a["nivel"]) for a in checar(p, proprio=False)}
    casos.append(("painel de fora: versão e 3 partes viram aviso a confirmar", {("E03", "aviso"), ("E09", "aviso")} <= nv))
    casos.append(("system.* não é nome de 3 partes a corrigir", "E09" not in codigos(
        {**bom, "datasets": [{**bom["datasets"][0], "queryLines": ["SELECT dia, valor, taxa ", "FROM system.billing.usage"]}]})))
    p = copy.deepcopy(bom)
    p["pages"][0]["layout"][1]["widget"]["queries"][0]["query"].pop("fields")
    casos.append(("consulta sem fields", any(a["detalhe"] == "consulta sem fields" for a in checar(p))))
    casos.append(("3 partes dentro de texto não conta", nomes_de_tabela("SELECT 'from a.b.c' AS x FROM t -- join x.y.z\n") == [["t"]]))
    casos.append(("CTE e função de tabela não são tabela", nomes_de_tabela(
        "WITH base AS (SELECT * FROM c.s.t), b2 AS (SELECT 1) SELECT * FROM base JOIN b2 JOIN range(3)") == [["c", "s", "t"]]))
    # SQL dos widgets
    q = {"fields": [{"name": "daily(dia)", "expression": 'DATE_TRUNC("DAY", `dia`)'},
                    {"name": "sum(valor)", "expression": "SUM(`valor`)"}], "disaggregated": False}
    s = sql_widget(q, "SELECT * FROM v")
    casos.append(("widget agregado agrupa pela dimensão", s.endswith('GROUP BY DATE_TRUNC("DAY", `dia`)') and "FROM (SELECT * FROM v) AS ds" in s))
    casos.append(("widget desagregado não agrupa", "GROUP BY" not in sql_widget({**q, "disaggregated": True}, "SELECT 1")))
    casos.append(("só agregados: sem GROUP BY", "GROUP BY" not in sql_widget({"fields": [q["fields"][1]]}, "SELECT 1")))
    cols = [{"displayName": "Taxa de barrados", "expression": "SUM(`b`) * 1.0 / SUM(`r`)"}]
    e = sql_widget({"fields": [{"name": "t", "expression": "MEASURE(`Taxa de barrados`)"}]}, "SELECT 1", cols)
    casos.append(("medida do dataset expandida", "(SUM(`b`) * 1.0 / SUM(`r`))" in e and "GROUP BY" not in e))
    casos.append(("colunas usadas sem as calculadas", colunas_usadas("MEASURE(`Taxa de barrados`) + `x`", cols) == ["x"]))
    casos.append(("COUNT(`*`) não é coluna e compila como COUNT(*)", colunas_usadas("COUNT(`*`)") == []
                  and "COUNT(*) AS `count(*)`" in sql_widget({"fields": [{"name": "count(*)", "expression": "COUNT(`*`)"}]}, "SELECT 1")))
    casos.append(("EXPLAIN com erro de planejamento", erro_explain("SUCCEEDED", "", [{"plan": "Error occurred during query planning: \n[UNRESOLVED_COLUMN] x"}]) != ""))
    casos.append(("EXPLAIN bom", erro_explain("SUCCEEDED", "", [{"plan": "== Physical Plan ==\nAdaptiveSparkPlan"}]) == ""))
    casos.append(("EXPLAIN que falhou", erro_explain("FAILED", "TABLE_OR_VIEW_NOT_FOUND", []) == "TABLE_OR_VIEW_NOT_FOUND"))
    # conferir com warehouse simulado: colunas, dado, widget que não compila e cota
    global executar
    real = executar

    def falso(sql, cat=None, sch=None):
        if sql.startswith("DESCRIBE QUERY"):
            return "SUCCEEDED", "", [{"col_name": c, "data_type": "x"} for c in ("dia", "valor", "taxa")]
        if sql.startswith("SELECT count(*)"):
            return "SUCCEEDED", "", [{"linhas": "0" if "v_vazia" in sql else "7"}]
        if sql.startswith("EXPLAIN"):
            return "SUCCEEDED", "", [{"plan": "Error occurred during query planning: [X]" if "DATE_TRUNC" in sql else "== Physical Plan =="}]
        return "SUCCEEDED", "", []
    try:
        executar = falso
        p = copy.deepcopy(bom)
        p["datasets"].append({"name": "ds_vazio", "queryLines": ["SELECT dia FROM v_vazia"]})
        p["pages"][0]["layout"][2]["widget"]["queries"][0]["query"]["fields"] = [{"name": "sum(valor)", "expression": "SUM(`nao_ha`)"}]
        r, res = conferir_painel("teste", p, "c", "s")
        cods = {(a["codigo"], a["onde"]) for a in r}
        casos.append(("conferir: coluna inexistente, dataset vazio e widget que não compila",
                      ("C03", "widget k2") in cods and ("C02", "dataset ds_vazio") in cods and ("C04", "widget g1") in cods
                      and ("C04", "widget k1") not in cods and res["datasets"] == 2))

        PODE_FICAR_VAZIO[("teste", "ds_vazio")] = "caso de teste"
        r, _ = conferir_painel("teste", p, "c", "s")
        casos.append(("conferir: dataset que pode ficar vazio não é erro", ("C02", "dataset ds_vazio") not in
                      {(a["codigo"], a["onde"]) for a in r}))
        del PODE_FICAR_VAZIO[("teste", "ds_vazio")]

        r, _ = conferir_painel("teste", bom, "c", "s", executar_widgets=True)
        com_aviso = any(a["codigo"] == "C06" for a in r)
        PODE_FICAR_VAZIO[("teste", "ds_kpi")] = "caso de teste"
        r, _ = conferir_painel("teste", bom, "c", "s", executar_widgets=True)
        casos.append(("conferir: widget vazio avisa (C06), salvo se o dataset pode ficar vazio",
                      com_aviso and not any(a["codigo"] == "C06" for a in r)))
        del PODE_FICAR_VAZIO[("teste", "ds_kpi")]

        def sem_cota(*_a, **_k):
            raise CotaEsgotada("free daily limit")
        executar = sem_cota
        try:
            conferir_painel("teste", bom, "c", "s")
            casos.append(("conferir: cota esgotada interrompe", False))
        except CotaEsgotada:
            casos.append(("conferir: cota esgotada interrompe", True))
    finally:
        executar = real
    # publicação e deriva
    casos.append(("nome sem o usuário do modo development", nome_limpo("[dev fulano] pos_venda · X") == "pos_venda · X"))
    impl = copy.deepcopy(bom)
    for d in impl["datasets"]:
        d.update(catalog="c", schema="s")
    for p in impl["pages"]:
        p["layoutVersion"] = "GRID_V1"
    impl["datasets"][0]["queryLines"] = ["".join(impl["datasets"][0]["queryLines"])]
    casos.append(("deriva ignora catálogo, schema, layoutVersion e a divisão das linhas",
                  diferencas(normalizar(bom), normalizar(impl)) == []))
    impl["pages"][0]["layout"][1]["widget"]["spec"]["version"] = 9
    casos.append(("deriva acha o widget mudado", any("version" in d for d in diferencas(normalizar(bom), normalizar(impl)))))
    info = {"lifecycle_state": "ACTIVE", "update_time": "2026-12-01T10:30:00Z", "warehouse_id": "w",
            "serialized_dashboard": json.dumps({"datasets": [{"name": "a", "queryLines": ["SELECT 1"]}]})}
    info["serialized_dashboard"] = json.dumps({"datasets": [{"name": "a", "queryLines": ["SELECT 1 FROM v"]},
                                                             {"name": "b", "queryLines": ["SELECT 1 FROM c.s.v"]}]})
    pub = avaliar_publicacao(info, {"embed_credentials": False, "revision_create_time": "2026-12-01T10:00:00Z"}, "")[0]
    cods = {a["codigo"] for a in pub}
    casos.append(("P04 só no dataset de nome simples", [a["onde"] for a in pub if a["codigo"] == "P04"] == ["dataset a"]))
    casos.append(("publicação: credenciais, rascunho novo e dataset sem catálogo", {"P04", "P05", "P06"} <= cods))
    import tempfile as _tmp
    with _tmp.TemporaryDirectory() as t:
        arq = pathlib.Path(t) / "p.lvdash.json"
        serial = {"datasets": [{"name": "a", "catalog": "real", "schema": "dq", "queryLines": ["SELECT 1 FROM v"]},
                               {"name": "b", "catalog": "real", "schema": "outro", "queryLines": ["SELECT 1 FROM v"]}]}
        arq.write_text(json.dumps(serial), encoding="utf-8")
        pub_var = avaliar_publicacao({**info, "serialized_dashboard": json.dumps(serial)}, {"embed_credentials": True},
                                     "", {"catalogo": "", "schema": "dq", "arquivo": arq})[0]
    casos.append(("P04: catálogo deixado para o --var aceita qualquer catálogo, com o schema do bundle",
                  [a["onde"] for a in pub_var if a["codigo"] == "P04"] == ["dataset b"]))
    cods = {a["codigo"] for a in avaliar_publicacao({**info, "lifecycle_state": "TRASHED"}, None, "não publicado")[0]}
    casos.append(("lixeira e não publicado", {"P02", "P03"} <= cods))
    # registro dos bundles
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        t = pathlib.Path(t)
        (t / "b" / "resources").mkdir(parents=True)
        (t / "b" / "databricks.yml").write_text("bundle: {name: b}\nvariables:\n  wh: {default: abc}\n  cat: {default: c1}\n"
                                                "targets:\n  dev:\n    variables: {cat: c2}\n", encoding="utf-8")
        (t / "b" / "resources" / "p.yml").write_text("resources:\n  dashboards:\n    p:\n      display_name: P\n"
                                                     "      file_path: ../src/p.lvdash.json\n      warehouse_id: ${var.wh}\n"
                                                     "      dataset_catalog: ${var.cat}\n      dataset_schema: s\n", encoding="utf-8")
        reg = registro(t)
        casos.append(("registro lê o bundle e resolve variáveis do target dev",
                       len(reg) == 1 and reg[0]["warehouse"] == "abc" and reg[0]["catalogo"] == "c2" and reg[0]["schema"] == "s"
                       and reg[0]["arquivo"].name == "p.lvdash.json"))
        copia = t / ".claude" / "worktrees" / "w" / "b"          # N44: worktree de outra sessão, cópia do mesmo bundle
        (copia / "resources").mkdir(parents=True)
        for rel in ("databricks.yml", "resources/p.yml"):
            (copia / rel).write_text((t / "b" / rel).read_text(encoding="utf-8"), encoding="utf-8")
        casos.append(("registro ignora a cópia do bundle numa worktree em .claude/worktrees/ (N44)", len(registro(t)) == 1))
    with tempfile.TemporaryDirectory() as t:
        t = pathlib.Path(t)
        for rel in ("exemplo/painel.lvdash.json", "specs/.local/powerbi/r1/aibi/painel.lvdash.json"):
            (t / rel).parent.mkdir(parents=True)
            (t / rel).write_text("{}", encoding="utf-8")
        casos.append(("checar ignora o painel de specs/.local/, fora do Git, e mantém o do projeto",
                      [p.relative_to(t).as_posix() for p in paineis_soltos(t)] == ["exemplo/painel.lvdash.json"]))
    for n, ok in casos:
        print(f"{'ok   ' if ok else 'FALHA'} {n}")
    falhas = sum(not ok for _, ok in casos)
    print(f"{len(casos) - falhas}/{len(casos)} " + ("testes passaram" if not falhas else "— há falhas"))
    return 1 if falhas else 0


# ------------------------------------------------------------------------------------------------ linha de comando
def paineis_soltos(raiz):
    """Os .lvdash.json do clone, fora das pastas que não são do projeto."""
    return sorted(p for p in raiz.rglob("*.lvdash.json") if not IGNORAR & set(p.relative_to(raiz).parts))


def _opcao(nome, padrao=None):
    return sys.argv[sys.argv.index(nome) + 1] if nome in sys.argv and sys.argv.index(nome) + 1 < len(sys.argv) else padrao


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    filtro, saida = _opcao("--painel"), _opcao("--saida", str(SAIDA))
    if cmd == "testar":
        return testar()
    if cmd == "checar":
        if _opcao("--arquivo"):
            arqs = [(pathlib.Path(_opcao("--arquivo")).stem, pathlib.Path(_opcao("--arquivo")))]
        else:
            reg = _filtrar(registro(), filtro)
            vistos = {pathlib.Path(i["arquivo"]).resolve() for i in reg}
            soltos = [p for p in paineis_soltos(RAIZ) if p.resolve() not in vistos and not filtro]
            arqs = [(i["nome"], pathlib.Path(i["arquivo"])) for i in reg] + [(p.stem, p) for p in soltos]
        itens = [{"painel": n, "origem": _rel(a), "achados": checar(json.loads(a.read_text(encoding="utf-8")))} for n, a in arqs]
        imprimir(itens, "estrutura e boas práticas (sem rede)")
        if "--gravar" in sys.argv:
            gravar(itens, "checar", saida)
        return 1 if resumo(itens)["erro"] else 0
    if cmd == "api":
        itens = cmd_api("--todos" in sys.argv, filtro)
        imprimir(itens, "publicação (API do Lakeview, sem warehouse)")
        if "--gravar" in sys.argv:
            gravar(itens, "api_todos" if "--todos" in sys.argv else "api", saida)
        return 1 if resumo(itens)["erro"] else 0
    if cmd == "conferir":
        itens, interrompido = cmd_conferir("--api" in sys.argv, filtro, "--executar-widgets" in sys.argv,
                                           _opcao("--arquivo"), _opcao("--catalogo"), _opcao("--schema"))
        imprimir(itens, "dado e consulta (warehouse)")
        if interrompido:
            print(f"\nINTERROMPIDO: {interrompido}. Confira a cota com SELECT 1 (L125) e rode de novo.")
        if "--gravar" in sys.argv:
            gravar(itens, "conferir", saida, interrompido)
        return 2 if interrompido else (1 if resumo(itens)["erro"] else 0)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())

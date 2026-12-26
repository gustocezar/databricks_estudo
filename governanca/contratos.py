"""Contrato de dados ODCS v3.1.0 da gold do pos_venda (estrela: fatos, dimensões e ponte).

O contrato diz o que cada tabela da gold promete a quem consome: colunas e tipos, chave, relações, dado pessoal, dono,
prazo de entrega e as regras que provam a promessa. Nada aqui é escrito à mão: tudo vem do que o projeto já tem.
  - colunas, tipos, descrições, PK, FK e tags: Unity Catalog (`ler` grava contratos/metadados_gold.json, só metadados);
  - coerência das versões da fato (C19, L120): carga_diaria/coerencia_versoes.py, o mesmo SQL do portão do notebook 30;
  - vigência contínua das versões (a premissa do C19): VERSOES do mesmo módulo;
  - prazo: SLA de sustentacao/gerar_sustentacao.py e a agenda do bundle da carga;
  - dono: tag governada data_owner; dado pessoal: tag dado_pessoal (classe), sem máscara (decisão do dono);
  - significado: governanca/ontologia.py (Wiki da tabela, Pages dos conceitos com definição e sinônimos) e as entidades
    de governanca/gerar_ontologia_sql.py. Toda tabela da estrela precisa de Wiki, e todo conceito citado precisa existir.
A FK de forma de pagamento tem órfãs de propósito (NAO_CADASTRADA): vira regra de texto, não regra que reprova.

Uso:
    python3 governanca/contratos.py ler       # lê o Unity Catalog (gasta cota, só metadados) -> contratos/metadados_gold.json
    python3 governanca/contratos.py ler --api # o mesmo pela API REST do Unity Catalog, sem warehouse (cota esgotada, N0)
    python3 governanca/contratos.py gerar     # sem rede: metadados + fontes -> contratos/pos_venda_gold.odcs.yaml, e valida
    python3 governanca/contratos.py validar   # sem rede: confere o YAML (estrutura ODCS e coerência interna)
    python3 governanca/contratos.py testar    # sem rede: o validador reprova cada contraexemplo e aprova o contrato bom

Duas validações: o validador próprio (regras da v3.1.0 lidas na documentação e a coerência interna: relação que aponta
para coluna do contrato, posição da PK, regra com operador) e o esquema JSON oficial, numa cópia datada e fixa em
contratos/.esquema/ (Apache-2.0; baixada em 02/12/2026 com o sim do dono). As duas rodam no `validar` e no CI.
"""
import copy
import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "carga_diaria"))
sys.path.insert(0, str(RAIZ / "governanca"))
import coerencia_versoes as cv  # noqa: E402
import gerar_ontologia_sql as ont_sql  # noqa: E402  (só lê ENTIDADES; o módulo não grava nada ao ser importado)
import ontologia as ont  # noqa: E402

CAT, SCHEMA = "pos_venda", "gold"
PASTA = RAIZ / "contratos"
METADADOS = PASTA / "metadados_gold.json"
CONTRATO = PASTA / "pos_venda_gold.odcs.yaml"
ESQUEMA_OFICIAL = PASTA / ".esquema" / "odcs-json-schema-v3.1.0-20261117.json"
VERSAO_CONTRATO = "1.1.0"          # sobe quando a promessa muda (coluna, chave, regra ou prazo); registre no CHANGELOG
CRIADO_EM = "2026-12-02T00:00:00Z"
PREFIXOS = ("fact_", "dim_", "bridge_")   # a estrela; as tabelas dq_* da gold são saídas de qualidade, não produto
ORFAS_DE_PROPOSITO = {("fact_pagamento_pendente_snapshot", "forma_pagamento_sk"), ("fact_baixa", "forma_pagamento_sk")}
FATO_VERSOES = "fact_pagamento_pendente_snapshot"
REPO = "https://github.com/gustocezar/databricks_estudo/blob/main"
CATALOGO_REGRAS = RAIZ / "regras" / "catalogo" / "catalogo_regras.yml"

# Promessas da gold que vêm do catálogo de regras (N90, decisão do dono em 13/12: "Sim, leve ao contrato"). O catálogo
# julga o evento na entrada; aqui a gold promete o mesmo para quem a consome. Cada promessa foi medida na gold antes de
# entrar (CHANGELOG de 13/12). O domínio fechado é lido da versão vigente da regra, para não ter duas listas.
# Fora de propósito: a fact_movimento_financeiro, onde o estorno leva valor 0 ou negativo por desenho (N101), e o
# `tipo_evento`, a `data_extracao`, a `data_vencimento` e a `data_baixa`, que não chegam à gold com esse nome.
# O DQX 0.17.2 não lê `severity`: aviso aqui vira checagem com a criticidade padrão, e a severidade fica no metadado.
PROMESSAS_DO_CATALOGO = [
    # (tabela, coluna, regra do catálogo, promessa)
    ("fact_pagamento_pendente_snapshot", "valor_parcela", "valor_parcela_nao_positivo", {"minimo": 0.01}),
    ("fact_baixa", "valor_parcela", "valor_parcela_nao_positivo", {"minimo": 0.01}),
    ("fact_ciclo_pendencia", "valor_parcela", "valor_parcela_nao_positivo", {"minimo": 0.01}),
    ("fact_baixa", "valor_pago", "baixa_sem_data_ou_valor_pago", {"minimo": 0.01, "sem_nulo": "error"}),
    ("fact_ciclo_pendencia", "valor_pago", "baixa_sem_data_ou_valor_pago", {"minimo": 0.01}),
    ("fact_pagamento_pendente_snapshot", "dias_atraso", "atraso_nao_confere_com_as_datas", {"minimo": 0}),
    ("dim_status_cobranca", "status_cobranca", "status_cobranca_invalido", {"dominio": "error", "sem_nulo": "error"}),
    ("dim_cliente", "cliente_uf", "uf_invalida", {"dominio": "error"}),
    ("dim_cliente_versao", "cliente_uf", "uf_invalida", {"dominio": "error"}),
    ("dim_cliente", "cliente_idade", "cliente_menor_de_idade", {"minimo": 18}),
    ("dim_cliente", "cliente_email", "email_ausente", {"nulo_ate_pct": ("mustBeLessThan", "limite_taxa")}),
    ("dim_forma_pagamento", "forma_pagamento", "forma_pagamento_ausente", {"sem_nulo": "warning"}),
    ("dim_periodicidade", "periodicidade_pagamento", "periodicidade_fora_do_dominio", {"dominio": "warning"}),
    ("dim_ponto_venda", "ponto_venda_codigo", "ponto_venda_sem_codigo", {"nulo_ate_pct": ("mustBeLessOrEqualTo", 1)}),
]


def _regra_vigente(regra_id):
    import yaml
    cat = yaml.safe_load(CATALOGO_REGRAS.read_text(encoding="utf-8"))
    r = next(x for x in cat["regras"] if x["regra_id"] == regra_id)
    return r, r["versoes"][-1]


def _dominio(regra_id):
    """Os valores do `IN (...)` da versão vigente da regra."""
    _, v = _regra_vigente(regra_id)
    m = re.search(r"IN \(([^)]*)\)", v["check"]["arguments"]["expression"])
    return re.findall(r"'([^']*)'", m.group(1))


def promessas_do_catalogo(tabela, coluna):
    """(logicalTypeOptions, regras de qualidade, customProperties) que a coluna ganha do catálogo de regras."""
    opcoes, regras, custom = {}, [], []
    for t, c, regra_id, pr in PROMESSAS_DO_CATALOGO:
        if (t, c) != (tabela, coluna):
            continue
        r, v = _regra_vigente(regra_id)
        sev = "error" if r["tipo"] == "erro" else "warning"
        defs = [{"type": "implementation", "url": f"{REPO}/regras/catalogo/catalogo_regras.yml"}]
        custom.append({"property": "regra_catalogo", "value": f"{regra_id} v{v['versao']}",
                       "description": "Regra do catálogo (P41) que julga esta coluna na entrada; a promessa vem dela (N90)."})
        if "minimo" in pr:
            opcoes["minimum"] = pr["minimo"]
        if "sem_nulo" in pr:
            regras.append({"name": f"sem_nulo_{c}", "metric": "nullValues", "mustBe": 0, "dimension": "completeness",
                           "severity": pr["sem_nulo"], "authoritativeDefinitions": defs})
        if "dominio" in pr:
            regras.append({"name": f"dominio_{c}", "metric": "invalidValues", "arguments": {"validValues": _dominio(regra_id)},
                           "mustBe": 0, "dimension": "conformity", "severity": pr["dominio"],
                           "authoritativeDefinitions": defs})
        if "nulo_ate_pct" in pr:
            op, lim = pr["nulo_ate_pct"]
            pct = round(float(v[lim]) * 100, 2) if isinstance(lim, str) else lim
            regras.append({"name": f"nulo_ate_{c}", "metric": "nullValues", "unit": "percent", op: pct,
                           "dimension": "completeness", "severity": sev, "authoritativeDefinitions": defs})
    return opcoes, regras, custom

TIPOS = {"STRING": "string", "VARCHAR": "string", "CHAR": "string", "INT": "integer", "BIGINT": "integer",
         "SMALLINT": "integer", "TINYINT": "integer", "LONG": "integer", "SHORT": "integer", "BYTE": "integer",
         "DECIMAL": "number", "DOUBLE": "number", "FLOAT": "number", "DATE": "date", "TIMESTAMP": "timestamp",
         "TIMESTAMP_NTZ": "timestamp", "BOOLEAN": "boolean", "ARRAY": "array", "STRUCT": "object", "MAP": "object"}


# ------------------------------------------------------------------------------------------- ler (Unity Catalog)
def ler_metadados(q):
    """Metadados da estrela no Unity Catalog. `q(sql)` devolve uma lista de dicts. Só metadados, nenhuma linha de dado.
    O notebook da conferência diária (conformidade/src/contrato_diario.py) embute esta mesma função."""
    filtro = " OR ".join(f"table_name LIKE '{p}%'" for p in PREFIXOS)
    tabelas = q(f"""SELECT table_name t, table_type tipo, coalesce(comment, '') comentario FROM {CAT}.information_schema.tables
WHERE table_schema = '{SCHEMA}' AND ({filtro}) ORDER BY t""")
    colunas = q(f"""SELECT table_name t, column_name c, ordinal_position o, data_type d, full_data_type dc, is_nullable nulo,
  coalesce(comment, '') comentario FROM {CAT}.information_schema.columns
WHERE table_schema = '{SCHEMA}' AND ({filtro}) ORDER BY t, o""")
    pks = q(f"""SELECT k.table_name t, k.column_name c, k.ordinal_position o
FROM {CAT}.information_schema.table_constraints tc JOIN {CAT}.information_schema.key_column_usage k
  ON k.constraint_name = tc.constraint_name AND k.constraint_schema = tc.constraint_schema
WHERE tc.constraint_type = 'PRIMARY KEY' AND tc.table_schema = '{SCHEMA}' ORDER BY t, o""")
    fks = q(f"""SELECT k.table_name t, k.column_name c, pk.table_schema ps, pk.table_name pt, pk.column_name pc
FROM {CAT}.information_schema.referential_constraints rc
JOIN {CAT}.information_schema.key_column_usage k ON k.constraint_name = rc.constraint_name AND k.constraint_schema = rc.constraint_schema
JOIN {CAT}.information_schema.key_column_usage pk ON pk.constraint_name = rc.unique_constraint_name
  AND pk.constraint_schema = rc.unique_constraint_schema AND pk.ordinal_position = k.position_in_unique_constraint
WHERE k.table_schema = '{SCHEMA}' ORDER BY t, c""")
    ttags = q(f"""SELECT table_name t, tag_name n, coalesce(tag_value, '') v FROM system.information_schema.table_tags
WHERE catalog_name = '{CAT}' AND schema_name = '{SCHEMA}' ORDER BY t, n""")
    ctags = q(f"""SELECT table_name t, column_name c, tag_name n, coalesce(tag_value, '') v FROM system.information_schema.column_tags
WHERE catalog_name = '{CAT}' AND schema_name = '{SCHEMA}' ORDER BY t, c, n""")
    nomes = {x["t"] for x in tabelas}
    meta = {"catalogo": CAT, "schema": SCHEMA, "tabelas": {}}
    for x in tabelas:
        meta["tabelas"][x["t"]] = {"tipo": x["tipo"], "comentario": x["comentario"], "colunas": [], "pk": [], "fks": [],
                                  "tags": {}}
    for x in colunas:
        meta["tabelas"][x["t"]]["colunas"].append({"nome": x["c"], "tipo": x["d"], "tipo_completo": x["dc"],
                                                  "nulo": x["nulo"] == "YES", "comentario": x["comentario"], "tags": {}})
    for x in pks:
        if x["t"] in nomes:
            meta["tabelas"][x["t"]]["pk"].append(x["c"])
    for x in fks:
        if x["t"] in nomes:
            meta["tabelas"][x["t"]]["fks"].append({"coluna": x["c"], "schema": x["ps"], "tabela": x["pt"], "coluna_ref": x["pc"]})
    for x in ttags:
        if x["t"] in nomes:
            meta["tabelas"][x["t"]]["tags"][x["n"]] = x["v"]
    for x in ctags:
        if x["t"] in nomes:
            for c in meta["tabelas"][x["t"]]["colunas"]:
                if c["nome"] == x["c"]:
                    c["tags"][x["n"]] = x["v"]
    return meta


# A API do Unity Catalog (type_name) e o information_schema (data_type) dão o mesmo nome de tipo: LONG, não BIGINT. A
# leitura pelo warehouse de 04/12 (N33) mostrou isso, então nada é traduzido. O nome SQL fica em tipo_completo (bigint),
# que é o que o contrato promete (physicalType) e o que a conferência diária compara.
TIPO_API_PARA_SQL = {}


def ler_metadados_api(get):
    """Os mesmos metadados de ler_metadados, pela API REST do Unity Catalog, sem warehouse (P43, N0). `get(caminho)`
    devolve o JSON; o resultado é igual ao de ler_metadados (tipo como no information_schema, colunas na ordem, FKs por
    coluna). Nenhum usuário é guardado: a API traz quem mudou cada tag, e isso fica de fora."""
    def tags(tipo, nome):
        out, token = {}, ""
        while True:
            d = get(f"/api/2.1/unity-catalog/entity-tag-assignments/{tipo}/{nome}/tags" + (f"?page_token={token}" if token else ""))
            out.update({x["tag_key"]: x.get("tag_value") or "" for x in d.get("tag_assignments", [])})
            token = d.get("next_page_token")
            if not token:
                return out
    lista, token = [], ""
    while True:
        d = get(f"/api/2.1/unity-catalog/tables?catalog_name={CAT}&schema_name={SCHEMA}&omit_columns=true&max_results=200"
                + (f"&page_token={token}" if token else ""))
        lista += [t["name"] for t in d.get("tables", []) if t["name"].startswith(PREFIXOS)]
        token = d.get("next_page_token")
        if not token:
            break
    meta = {"catalogo": CAT, "schema": SCHEMA, "tabelas": {}}
    for nome in sorted(lista):
        t = get(f"/api/2.1/unity-catalog/tables/{CAT}.{SCHEMA}.{nome}")
        cols = sorted(t.get("columns", []), key=lambda c: c.get("position", 0))
        pk, fks = [], []
        for r in t.get("table_constraints", []) or []:
            if "primary_key_constraint" in r:
                pk = list(r["primary_key_constraint"]["child_columns"])
            if "foreign_key_constraint" in r:
                f = r["foreign_key_constraint"]
                _, ps, pt = f["parent_table"].split(".")
                fks += [{"coluna": c, "schema": ps, "tabela": pt, "coluna_ref": pc}
                        for c, pc in zip(f["child_columns"], f["parent_columns"])]
        meta["tabelas"][nome] = {
            "tipo": t.get("table_type", ""), "comentario": t.get("comment") or "", "pk": pk,
            "fks": sorted(fks, key=lambda x: x["coluna"]), "tags": tags("tables", f"{CAT}.{SCHEMA}.{nome}"),
            "colunas": [{"nome": c["name"], "tipo": TIPO_API_PARA_SQL.get(c["type_name"], c["type_name"]),
                         "tipo_completo": c["type_text"], "nulo": bool(c.get("nullable", True)),
                         "comentario": c.get("comment") or "", "tags": tags("columns", f"{CAT}.{SCHEMA}.{nome}.{c['name']}")}
                        for c in cols]}
    return meta


def get_api(caminho, tentativas=6):
    """GET na API REST com o perfil do projeto; espera e tenta de novo quando a taxa é limitada (L110)."""
    import subprocess
    import time
    for i in range(tentativas):
        r = subprocess.run(["databricks", "api", "get", caminho, "--profile", "dbx-workshop"], capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode == 0:
            return json.loads(r.stdout or "{}")
        if "429" in r.stderr or "rate" in r.stderr.lower() or "TEMPORARILY_UNAVAILABLE" in r.stderr:
            time.sleep(2 ** i)
            continue
        raise SystemExit(f"{caminho}: {r.stderr.strip()[:200]}")
    raise SystemExit(f"{caminho}: taxa limitada depois de {tentativas} tentativas")


def cmd_ler():
    if "--api" in sys.argv:
        meta = ler_metadados_api(get_api)
        return gravar_metadados(meta, "API REST do Unity Catalog")
    from sql_util import executar

    def q(sql):
        estado, erro, linhas = executar(sql)
        if estado != "SUCCEEDED":
            raise SystemExit(f"{estado}: {erro[:300]}\n{sql[:160]}")
        return linhas
    return gravar_metadados(ler_metadados(q), "information_schema")


def gravar_metadados(meta, fonte):
    PASTA.mkdir(exist_ok=True)
    METADADOS.write_text(json.dumps(meta, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    t = meta["tabelas"].values()
    print(f"{len(meta['tabelas'])} tabelas, {sum(len(x['colunas']) for x in t)} colunas, "
          f"{sum(len(x['pk']) for x in t)} colunas de PK, {sum(len(x['fks']) for x in t)} FKs -> {METADADOS.relative_to(RAIZ)} "
          f"(lido pelo {fonte})")
    return 0


# ------------------------------------------------------------------------------------------- montar o contrato
def agenda_da_carga():
    """Hora da agenda da carga, lida do bundle (quartz: s m h ...)."""
    txt = (RAIZ / "carga_diaria/resources/carga_diaria.job.yml").read_text(encoding="utf-8")
    m = re.search(r'quartz_cron_expression:\s*"(\S+) (\S+) (\S+) ', txt)
    tz = re.search(r"timezone_id:\s*(\S+)", txt)
    if not m or not tz:
        raise SystemExit("não achei a agenda da carga em carga_diaria/resources/carga_diaria.job.yml")
    return f"{int(m.group(3)):02d}:{int(m.group(2)):02d}", tz.group(1)


def sla_da_carga():
    import importlib.util
    spec = importlib.util.spec_from_file_location("gerar_sustentacao", RAIZ / "sustentacao/gerar_sustentacao.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    metas = [(h, motivo) for job, h, motivo in mod.SLA if job == mod.CARGA]
    if len(metas) != 1:
        raise SystemExit(f"esperava 1 meta da carga em sustentacao/gerar_sustentacao.py (SLA), achei {len(metas)}")
    return metas[0]


def tipo_logico(c):
    base = c["tipo"].upper().split("(")[0].strip()
    if base not in TIPOS:
        raise SystemExit(f"tipo sem tradução para o ODCS: {c['nome']} {c['tipo']} (acrescente em TIPOS)")
    return TIPOS[base]


def granularidade(nome, t):
    if t["pk"]:
        return "Chave primária no Unity Catalog: " + ", ".join(t["pk"]) + "."
    return "Sem chave primária declarada no Unity Catalog."


def secao_onde_esta(corpo):
    m = re.search(r"## Onde está nos dados\n(.*?)(?:\n## |\Z)", corpo, re.S)
    return set(re.findall(r"`([a-z_][a-z0-9_]*)`", m.group(1))) if m else set()


PAGINAS = {p["titulo"]: p for p in ont.PAGES}
CITADAS = {p["titulo"]: secao_onde_esta(p["corpo"]) for p in ont.PAGES}
ENTIDADE_DA_ORIGEM = {origem: nome for nome, _, _, _, origem in ont_sql.ENTIDADES}
URL_ONTOLOGIA = f"{REPO}/governanca/ontologia.py"


def significado(nome):
    """Nome de negócio, conceitos, sinônimos e uso da tabela, lidos da ontologia (Wiki + Pages + entidades)."""
    w = ont.W.get(f"{CAT}.{SCHEMA}.{nome}")
    if not w:
        raise SystemExit(f"{nome} não tem Wiki em governanca/ontologia.py: escreva a Wiki antes de pôr a tabela no contrato")
    faltam = [t for t in w["pages"] if t not in PAGINAS]
    if faltam:
        raise SystemExit(f"{nome}: a Wiki cita conceitos que não existem nas Pages: {faltam}")
    negocio = ENTIDADE_DA_ORIGEM.get(f"{SCHEMA}.{nome}")
    if not negocio and nome.endswith("_versao"):
        base = ENTIDADE_DA_ORIGEM.get(f"{SCHEMA}.{nome[:-len('_versao')]}")
        negocio = f"{base} (versões)" if base else None
    sinonimos = sorted({s for t in w["pages"] for s in PAGINAS[t]["sinonimos"]}, key=str.lower)
    return {
        "businessName": negocio,
        "grao": w["grao"],
        "conceitos": list(w["pages"]),
        "definicoes": [{"type": "businessDefinition", "url": URL_ONTOLOGIA,
                        "description": f"{t}: {PAGINAS[t]['descricao']}"} for t in w["pages"]],
        "custom": [
            {"property": "subdominio", "value": ont.SUB[w["sub"]]["nome"],
             "description": "Subdomínio do Discover (tag Pós-venda/<nome>)."},
            {"property": "conceitos", "value": list(w["pages"]),
             "description": "Pages do domínio (governanca/ontologia.py) que explicam a tabela."},
            {"property": "sinonimos", "value": sinonimos,
             "description": "Como as pessoas chamam esses conceitos; os mesmos sinônimos do glossário e da Genie."},
            {"property": "usoRecomendado", "value": w["pode"]},
            {"property": "usoProibido", "value": w["nao_pode"]},
            {"property": "exemploConsulta", "value": w["exemplo"]},
        ],
    }


def conceitos_da_coluna(coluna, conceitos_da_tabela):
    """Conceitos da tabela cuja Page cita a coluna em 'Onde está nos dados'."""
    return [t for t in conceitos_da_tabela if coluna in CITADAS[t]]


def regra_versoes_continuas(dim, dono):
    return {"name": f"vigencia_continua_{dim}", "type": "sql", "dimension": "consistency", "severity": "error",
            "description": "Cada versão termina onde a seguinte começa, e só a última fica aberta. A conferência das "
                           "versões da fato (C19) depende disso.",
            "query": (f"SELECT count(*) FROM (SELECT vigente_ate, lead(vigente_de) OVER (PARTITION BY {dono} "
                      f"ORDER BY vigente_de) AS proxima FROM {CAT}.{SCHEMA}.{dim}) WHERE NOT (vigente_ate <=> proxima)"),
            "mustBe": 0}


def montar(meta):
    hora, tz = agenda_da_carga()
    meta_sla, motivo_sla = sla_da_carga()
    nomes = sorted(meta["tabelas"])
    donos = {t["tags"].get("data_owner") for t in meta["tabelas"].values()}
    if len(donos) != 1 or None in donos or "" in donos:
        raise SystemExit(f"esperava um único data_owner nas tabelas da estrela, achei {sorted(map(str, donos))}")
    dono = donos.pop()
    versoes = {dim: dono_dim for _, dim, dono_dim, _ in cv.VERSOES}
    schema = []
    for nome in nomes:
        t = meta["tabelas"][nome]
        sig = significado(nome)
        props = []
        fks = {f["coluna"]: f for f in t["fks"]}
        for c in t["colunas"]:
            p = {"name": c["nome"], "physicalName": c["nome"], "logicalType": tipo_logico(c),
                 "physicalType": c["tipo_completo"] or c["tipo"]}
            if c["comentario"]:
                p["description"] = c["comentario"]
            p["required"] = not c["nulo"]
            if c["nome"] in t["pk"]:
                p["primaryKey"] = True
                p["primaryKeyPosition"] = t["pk"].index(c["nome"]) + 1
            classe = c["tags"].get("dado_pessoal")
            p["classification"] = "restricted" if classe else "internal"
            if classe:
                p["tags"] = [f"dado_pessoal:{classe}"]
            f = fks.get(c["nome"])
            if f and f["schema"] == SCHEMA and f["tabela"] in meta["tabelas"]:
                # as órfãs de propósito ficam documentadas na regra de texto da tabela: o esquema oficial não aceita
                # description numa relação
                p["relationships"] = [{"type": "foreignKey", "to": f"{f['tabela']}.{f['coluna_ref']}"}]
            ligados = conceitos_da_coluna(c["nome"], sig["conceitos"])
            if ligados:
                p["customProperties"] = [{"property": "conceitos", "value": ligados,
                                          "description": "Pages que citam esta coluna em 'Onde está nos dados'."}]
            if c["nome"] in t["pk"]:
                p["quality"] = [{"name": f"pk_sem_nulo_{c['nome']}", "metric": "nullValues", "mustBe": 0,
                                 "dimension": "completeness", "severity": "error"}]
            opcoes, regras_cat, custom_cat = promessas_do_catalogo(nome, c["nome"])
            if opcoes:
                p["logicalTypeOptions"] = opcoes
            if regras_cat:
                p["quality"] = p.get("quality", []) + regras_cat
            if custom_cat:
                p["customProperties"] = p.get("customProperties", []) + custom_cat
            props.append(p)
        quality = [{"name": f"tem_linhas_{nome}", "metric": "rowCount", "mustBeGreaterThan": 0,
                    "dimension": "completeness", "severity": "error"}]
        if t["pk"]:
            quality.append({"name": f"pk_unica_{nome}", "metric": "duplicateValues", "arguments": {"properties": list(t["pk"])},
                            "mustBe": 0, "dimension": "uniqueness", "severity": "error",
                            "description": "A PK é declarada com RELY no Unity Catalog; se repetir, o otimizador erra o "
                                           "número sem erro (L100). O teste diário grava conformidade.chaves_unicas."})
        for f in t["fks"]:
            if f["schema"] != SCHEMA or f["tabela"] not in meta["tabelas"]:
                continue
            if (nome, f["coluna"]) in ORFAS_DE_PROPOSITO:
                quality.append({"name": f"orfas_esperadas_{f['coluna']}", "type": "text", "dimension": "consistency",
                                "description": f"{f['coluna']} tem órfãs de propósito (NAO_CADASTRADA): a dimensão não "
                                               "recebe o valor, e o painel mostra a forma de pagamento como não cadastrada."})
                continue
            quality.append({"name": f"sem_orfas_{f['coluna']}", "type": "sql", "dimension": "consistency", "severity": "error",
                            "query": (f"SELECT count(*) FROM {CAT}.{SCHEMA}.{nome} f LEFT JOIN {CAT}.{SCHEMA}.{f['tabela']} d "
                                      f"ON d.{f['coluna_ref']} = f.{f['coluna']} WHERE f.{f['coluna']} IS NOT NULL "
                                      f"AND d.{f['coluna_ref']} IS NULL"),
                            "mustBe": 0})
        if nome == FATO_VERSOES:
            quality.append({"name": "versoes_coerentes", "type": "sql", "dimension": "consistency", "severity": "error",
                            "description": "A versão do cliente e da apólice gravada em cada foto existe, é do mesmo dono e "
                                           "cobre o dia; nula só antes da primeira versão. O notebook 30 corrige e falha "
                                           "se sobrar alguma (C19, L120).",
                            "query": cv.sql_contagem_incoerentes(f"{CAT}.{SCHEMA}.{nome}", f"{CAT}.{SCHEMA}"),
                            "mustBe": 0,
                            "authoritativeDefinitions": [{"type": "implementation",
                                                          "url": f"{REPO}/carga_diaria/coerencia_versoes.py"}]})
        if nome in versoes:
            quality.append(regra_versoes_continuas(nome, versoes[nome]))
        obj = {"name": nome, "physicalName": f"{CAT}.{SCHEMA}.{nome}", "physicalType": "table", "logicalType": "object"}
        if sig["businessName"]:
            obj["businessName"] = sig["businessName"]
        obj.update({"description": t["comentario"] or nome,
                    "dataGranularityDescription": f"{sig['grao']} {granularidade(nome, t)}",
                    "tags": sorted(f"{k}:{v}" if v else k for k, v in t["tags"].items()
                                   if k in ("domain", "subject_area", "atualizacao")),
                    "authoritativeDefinitions": sig["definicoes"], "customProperties": sig["custom"],
                    "properties": props, "quality": quality})
        schema.append(obj)
    return {
        "apiVersion": "v3.1.0",
        "kind": "DataContract",
        "id": "pos_venda-gold-estrela",
        "name": "pos_venda · gold · estrela de pendências de pagamento",
        "version": VERSAO_CONTRATO,
        "status": "active",
        "domain": "pos_venda",
        "tags": ["pos_venda", "gold", "seguro_de_vida", "dados_sinteticos"],
        "contractCreatedTs": CRIADO_EM,
        "description": {
            "purpose": "Estrela da gold do pós-venda de seguro de vida: a foto diária das parcelas pendentes de pagamento, "
                       "as baixas e as dimensões que as descrevem, para painéis, Genie e Power BI.",
            "limitations": "Dados sintéticos no Databricks Free Edition. Saldo é semiaditivo: nunca some saldos de dias "
                           "diferentes; vale o último dia do contexto. As FKs são informativas (sem RELY), e a de forma de "
                           "pagamento tem órfãs de propósito. Dado pessoal é marcado por tag, sem máscara.",
            "usage": "Junte as fatos às dimensões pelas chaves *_sk; para o perfil histórico, use *_versao_sk "
                     "(dimensões SCD2); para a carteira de um dia, filtre data_referencia_sk.",
        },
        "servers": [{"server": "pos_venda_free_edition", "type": "databricks", "environment": "dev",
                     "catalog": CAT, "schema": SCHEMA, "description": "Workspace do estudo (Databricks Free Edition)."}],
        "team": {"name": dono, "description": "Dono do dado: a tag governada data_owner das tabelas da estrela."},
        "slaProperties": [dict(s, **({"element": FATO_VERSOES} if FATO_VERSOES in meta["tabelas"] else {})) for s in [
            {"property": "frequency", "value": 1, "unit": "d", "driver": "operational",
             "description": f"Carga diária às {hora} ({tz}), pelo job pos_venda_carga_diaria."},
            {"property": "timeOfAvailability", "value": meta_sla, "driver": "operational",
             "description": f"Meta de término da carga ({tz}): {motivo_sla} O alerta de sustentação confere às 06:20."},
        ]],
        "schema": schema,
        "authoritativeDefinitions": [
            {"type": "businessDefinition", "url": f"{REPO}/docs/modelo_dados/gold.md"},
            {"type": "implementation", "url": f"{REPO}/carga_diaria/gerar_carga.py"},
        ],
        "customProperties": [{"property": "gerado_por", "value": "governanca/contratos.py",
                              "description": "Não edite o YAML: mude a fonte e gere de novo."}],
    }


# ------------------------------------------------------------------------------------------- validar
RAIZ_CHAVES = {"apiVersion", "kind", "id", "name", "version", "status", "tenant", "tags", "servers", "dataProduct",
               "description", "domain", "schema", "support", "price", "team", "roles", "slaDefaultElement",
               "slaProperties", "authoritativeDefinitions", "customProperties", "contractCreatedTs"}
OBJ_CHAVES = {"id", "name", "physicalName", "physicalType", "logicalType", "description", "businessName",
              "authoritativeDefinitions", "quality", "tags", "customProperties", "dataGranularityDescription",
              "properties", "relationships"}
PROP_CHAVES = {"id", "name", "physicalName", "physicalType", "description", "businessName", "authoritativeDefinitions",
               "quality", "tags", "customProperties", "primaryKey", "primaryKeyPosition", "logicalType",
               "logicalTypeOptions", "required", "unique", "partitioned", "partitionKeyPosition", "classification",
               "encryptedName", "transformSourceObjects", "transformLogic", "transformDescription", "examples",
               "criticalDataElement", "items", "relationships"}
REL_CHAVES = {"type", "from", "to", "customProperties"}
DEF_CHAVES = {"id", "url", "type", "description"}
CUSTOM_CHAVES = {"id", "property", "value", "description"}
TIPOS_LOGICOS = {"string", "date", "timestamp", "time", "number", "integer", "object", "array", "boolean"}
METRICAS = {"nullValues", "missingValues", "invalidValues", "duplicateValues", "rowCount"}
OPERADORES = {"mustBe", "mustNotBe", "mustBeGreaterThan", "mustBeGreaterOrEqualTo", "mustBeLessThan",
              "mustBeLessOrEqualTo", "mustBeBetween", "mustNotBeBetween"}
DIMENSOES = {"accuracy", "completeness", "conformity", "consistency", "coverage", "timeliness", "uniqueness"}
REGRA_CHAVES = {"id", "name", "description", "type", "metric", "arguments", "unit", "dimension", "method", "severity",
                "businessImpact", "customProperties", "tags", "authoritativeDefinitions", "scheduler", "schedule",
                "query", "engine", "implementation", *OPERADORES}


def validar_contrato(c):
    """Lista de problemas (vazia = válido) pelas regras da v3.1.0 que conferimos e pela coerência interna."""
    erros = []
    for k in ("apiVersion", "kind", "id", "version", "status"):
        if not c.get(k):
            erros.append(f"raiz: falta {k}")
    if c.get("apiVersion") not in (None, "v3.1.0"):
        erros.append(f"raiz: apiVersion {c.get('apiVersion')} (esperado v3.1.0)")
    if c.get("kind") not in (None, "DataContract"):
        erros.append("raiz: kind deve ser DataContract")
    erros += [f"raiz: chave desconhecida {k}" for k in sorted(set(c) - RAIZ_CHAVES)]
    if "dataProduct" in c:
        erros.append("raiz: dataProduct está obsoleto desde a v3.1.0")
    for s in c.get("servers", []):
        if not s.get("server") or not s.get("type"):
            erros.append("servers: server e type são obrigatórios")
        if s.get("type") == "databricks" and not (s.get("catalog") and s.get("schema")):
            erros.append("servers: databricks pede catalog e schema")
    def extras(onde, el):
        for d in el.get("authoritativeDefinitions", []):
            erros.extend(f"{onde}: definição com chave desconhecida {k}" for k in sorted(set(d) - DEF_CHAVES))
            if not d.get("url") or not d.get("type"):
                erros.append(f"{onde}: definição sem url ou type")
        for cp in el.get("customProperties", []):
            erros.extend(f"{onde}: customProperty com chave desconhecida {k}" for k in sorted(set(cp) - CUSTOM_CHAVES))
            if not cp.get("property") or "value" not in cp:
                erros.append(f"{onde}: customProperty sem property ou value")

    extras("raiz", c)
    objetos = {o.get("name"): o for o in c.get("schema", [])}
    if len(objetos) != len(c.get("schema", [])):
        erros.append("schema: nome de objeto repetido")
    alvos = {f"{o}.{p.get('name')}" for o, ob in objetos.items() for p in ob.get("properties", [])}

    def regras(lista, onde):
        for r in lista or []:
            erros.extend(f"{onde}: regra {r.get('name')}: chave desconhecida {k}" for k in sorted(set(r) - REGRA_CHAVES))
            if "rule" in r:
                erros.append(f"{onde}: regra {r.get('name')}: 'rule' é obsoleta, use metric")
            tipo = r.get("type", "library")
            ops = set(r) & OPERADORES
            if r.get("dimension") and r["dimension"] not in DIMENSOES:
                erros.append(f"{onde}: regra {r.get('name')}: dimension {r['dimension']} fora da lista")
            if tipo == "library":
                if r.get("metric") not in METRICAS:
                    erros.append(f"{onde}: regra {r.get('name')}: metric {r.get('metric')} fora da lista")
                if not ops:
                    erros.append(f"{onde}: regra {r.get('name')}: sem operador (mustBe...)")
            elif tipo == "sql":
                if not r.get("query") or not ops:
                    erros.append(f"{onde}: regra {r.get('name')}: sql pede query e operador")
            elif tipo == "text":
                if not r.get("description"):
                    erros.append(f"{onde}: regra {r.get('name')}: text pede description")
            elif tipo == "custom":
                if not r.get("engine") or not r.get("implementation"):
                    erros.append(f"{onde}: regra {r.get('name')}: custom pede engine e implementation")
            else:
                erros.append(f"{onde}: regra {r.get('name')}: type {tipo} desconhecido")
            for k in ("mustBeBetween", "mustNotBeBetween"):
                if k in r and not (isinstance(r[k], list) and len(r[k]) == 2):
                    erros.append(f"{onde}: regra {r.get('name')}: {k} pede dois números")
            if r.get("metric") == "duplicateValues" and onde.count(".") == 0:
                props = (r.get("arguments") or {}).get("properties")
                nomes = {p.get("name") for p in objetos.get(onde, {}).get("properties", [])}
                if not props or set(props) - nomes:
                    erros.append(f"{onde}: regra {r.get('name')}: arguments.properties com coluna que não existe")

    for nome, o in objetos.items():
        if not nome:
            erros.append("schema: objeto sem name")
            continue
        erros += [f"{nome}: chave desconhecida {k}" for k in sorted(set(o) - OBJ_CHAVES)]
        extras(nome, o)
        regras(o.get("quality"), nome)
        props = o.get("properties", [])
        if len({p.get("name") for p in props}) != len(props):
            erros.append(f"{nome}: coluna repetida")
        pos = sorted(p["primaryKeyPosition"] for p in props if p.get("primaryKey"))
        if pos != list(range(1, len(pos) + 1)):
            erros.append(f"{nome}: primaryKeyPosition deve ser 1..n sem buraco ({pos})")
        for p in props:
            onde = f"{nome}.{p.get('name')}"
            if not p.get("name"):
                erros.append(f"{nome}: coluna sem name")
            erros += [f"{onde}: chave desconhecida {k}" for k in sorted(set(p) - PROP_CHAVES)]
            extras(onde, p)
            if p.get("logicalType") and p["logicalType"] not in TIPOS_LOGICOS:
                erros.append(f"{onde}: logicalType {p['logicalType']} fora da lista")
            if p.get("primaryKey") and not p.get("required"):
                erros.append(f"{onde}: coluna de PK precisa de required: true")
            regras(p.get("quality"), onde)
            for r in p.get("relationships", []):
                erros.extend(f"{onde}: relação com chave desconhecida {k}" for k in sorted(set(r) - REL_CHAVES))
                if "from" in r:
                    erros.append(f"{onde}: relação no nível da coluna não leva from")
                if r.get("type", "foreignKey") != "foreignKey":
                    erros.append(f"{onde}: só foreignKey é suportado")
                if r.get("to") not in alvos:
                    erros.append(f"{onde}: relação aponta para {r.get('to')}, que não está no contrato")
        for r in o.get("relationships", []):
            erros.extend(f"{nome}: relação com chave desconhecida {k}" for k in sorted(set(r) - REL_CHAVES))
            de, para = r.get("from"), r.get("to")
            if de is None or para is None or type(de) is not type(para) or (
                    isinstance(de, list) and len(de) != len(para)):
                erros.append(f"{nome}: relação no nível da tabela pede from e to do mesmo tipo e tamanho")
            for alvo in (para if isinstance(para, list) else [para]):
                if alvo not in alvos:
                    erros.append(f"{nome}: relação aponta para {alvo}, que não está no contrato")
    for s in c.get("slaProperties", []):
        if "property" not in s or "value" not in s:
            erros.append("slaProperties: property e value são obrigatórios")
        for el in str(s.get("element", "")).split(","):
            if el.strip() and el.strip().split(".")[0] not in objetos:
                erros.append(f"slaProperties: element {el.strip()} não está no contrato")
    return erros


def validar_oficial(c):
    if not ESQUEMA_OFICIAL.exists():
        return None
    from jsonschema.validators import validator_for
    esquema = json.loads(ESQUEMA_OFICIAL.read_text(encoding="utf-8"))
    validador = validator_for(esquema)      # o arquivo declara o draft 2019-09 (unevaluatedProperties)
    validador.check_schema(esquema)
    return [f"{'/'.join(map(str, e.absolute_path))}: {e.message[:300]}"
            for e in validador(esquema).iter_errors(json.loads(json.dumps(c)))]


def ler_yaml(caminho):
    import yaml
    return yaml.safe_load(caminho.read_text(encoding="utf-8"))


def escrever_yaml(c):
    import yaml
    cab = ("# Contrato de dados ODCS v3.1.0 da gold do pos_venda. Gerado por governanca/contratos.py: não edite aqui.\n"
           "# Fontes: Unity Catalog (contratos/metadados_gold.json), carga_diaria/coerencia_versoes.py,\n"
           "# sustentacao/gerar_sustentacao.py (SLA) e a agenda do bundle da carga.\n")
    CONTRATO.write_text(cab + yaml.safe_dump(c, allow_unicode=True, sort_keys=False, width=120), encoding="utf-8")


def cmd_gerar():
    if not METADADOS.exists():
        raise SystemExit("rode antes: python3 governanca/contratos.py ler (gasta cota, só metadados)")
    c = montar(json.loads(METADADOS.read_text(encoding="utf-8")))
    erros = validar_contrato(c)
    if erros:
        raise SystemExit("contrato inválido:\n  " + "\n  ".join(erros))
    escrever_yaml(c)
    NOTEBOOK.write_text(notebook(c), encoding="utf-8")
    n_regras = sum(len(o.get("quality", [])) + sum(len(p.get("quality", [])) for p in o["properties"]) for o in c["schema"])
    print(f"{len(c['schema'])} tabelas, {sum(len(o['properties']) for o in c['schema'])} colunas, {n_regras} regras -> "
          f"{CONTRATO.relative_to(RAIZ)} e {NOTEBOOK.relative_to(RAIZ)}")
    return cmd_validar()


def cmd_validar():
    c = ler_yaml(CONTRATO)
    erros = validar_contrato(c)
    oficial = validar_oficial(c)
    if oficial:
        erros += [f"esquema oficial: {e}" for e in oficial]
    if not NOTEBOOK.exists() or NOTEBOOK.read_text(encoding="utf-8") != notebook(c):
        erros.append(f"{NOTEBOOK.relative_to(RAIZ)} fora de dia com o contrato: rode governanca/contratos.py gerar")
    print(("válido" if not erros else "INVÁLIDO") + f" ({CONTRATO.relative_to(RAIZ)}); esquema oficial: "
          + ("não baixado (contratos/.esquema/)" if oficial is None else ("aprovado" if not oficial else f"{len(oficial)} erro(s)")))
    for e in erros[:40]:
        print("  " + e)
    return 1 if erros else 0


# ------------------------------------------------------------------------------------------- conferência diária
NOTEBOOK = RAIZ / "conformidade" / "src" / "contrato_diario.py"
TABELA_CONFERENCIA = f"{CAT}.conformidade.contrato_conferencia"


def promessa(c):
    """O que o contrato promete e a sonda confere: tabelas, colunas, tipo, nulo, PK, FK, dado pessoal e dono."""
    tabelas = {}
    for o in c["schema"]:
        cols = {}
        for p in o["properties"]:
            classe = next((t.split(":", 1)[1] for t in p.get("tags", []) if t.startswith("dado_pessoal:")), None)
            cols[p["name"]] = {"tipo": p["physicalType"], "obrigatoria": bool(p.get("required")),
                               "pk": p.get("primaryKeyPosition") if p.get("primaryKey") else None,
                               "fk": sorted(r["to"] for r in p.get("relationships", [])), "dado_pessoal": classe}
        tabelas[o["name"]] = cols
    return {"versao": c["version"], "dono": c["team"]["name"], "tabelas": tabelas}


def comparar(prom, meta):
    """Divergências entre a promessa e o Unity Catalog: (tabela, coluna, item, prometido, encontrado, classe).
    quebra = quem consome sente (sumiu, mudou o tipo, a chave, a relação, a marcação de dado pessoal ou o dono);
    aviso = acréscimo que o contrato ainda não declara (gere o contrato de novo)."""
    div = []
    achadas = meta["tabelas"]
    for t, cols in sorted(prom["tabelas"].items()):
        if t not in achadas:
            div.append((t, None, "tabela", "existe", "sumiu", "quebra"))
            continue
        a = achadas[t]
        dono = a["tags"].get("data_owner")
        if dono != prom["dono"]:
            div.append((t, None, "data_owner", prom["dono"], str(dono), "quebra"))
        reais = {c["nome"]: c for c in a["colunas"]}
        pk = {c: i + 1 for i, c in enumerate(a["pk"])}
        fks = {}
        for f in a["fks"]:
            fks.setdefault(f["coluna"], []).append(f"{f['tabela']}.{f['coluna_ref']}")
        for nome, p in sorted(cols.items()):
            r = reais.get(nome)
            if r is None:
                div.append((t, nome, "coluna", "existe", "sumiu", "quebra"))
                continue
            tipo = r["tipo_completo"] or r["tipo"]
            if tipo != p["tipo"]:
                div.append((t, nome, "tipo", p["tipo"], tipo, "quebra"))
            if p["obrigatoria"] and r["nulo"]:
                div.append((t, nome, "nulo", "obrigatória", "aceita nulo", "quebra"))
            elif not p["obrigatoria"] and not r["nulo"]:
                div.append((t, nome, "nulo", "aceita nulo", "obrigatória", "aviso"))
            if pk.get(nome) != p["pk"]:
                div.append((t, nome, "pk", str(p["pk"]), str(pk.get(nome)), "quebra"))
            achou = sorted(x for x in fks.get(nome, []) if x.split(".")[0] in prom["tabelas"])
            for x in sorted(set(p["fk"]) - set(achou)):
                div.append((t, nome, "fk", x, "sumiu", "quebra"))
            for x in sorted(set(achou) - set(p["fk"])):
                div.append((t, nome, "fk", "não declarada", x, "aviso"))
            classe = r["tags"].get("dado_pessoal")
            if p["dado_pessoal"] and classe != p["dado_pessoal"]:
                div.append((t, nome, "dado_pessoal", p["dado_pessoal"], str(classe), "quebra"))
            elif classe and not p["dado_pessoal"]:
                div.append((t, nome, "dado_pessoal", "sem tag", classe, "aviso"))
        for nome in sorted(set(reais) - set(cols)):
            div.append((t, nome, "coluna", "não declarada", "nova", "aviso"))
    for t in sorted(set(achadas) - set(prom["tabelas"])):
        div.append((t, None, "tabela", "não declarada", "nova", "aviso"))
    return div


def notebook(c):
    import inspect
    prom = json.dumps(promessa(c), ensure_ascii=False, sort_keys=True, indent=1)
    fontes = "\n\n".join(inspect.getsource(f) for f in (ler_metadados, comparar))
    return f'''# Databricks notebook source
# MAGIC %md
# MAGIC # Conferência diária do contrato da gold (ODCS v3.1.0)
# MAGIC
# MAGIC Gerado por `governanca/contratos.py gerar`: não edite aqui. Confere a promessa do contrato
# MAGIC (`contratos/pos_venda_gold.odcs.yaml`, versão {c["version"]}) contra o Unity Catalog de hoje: tabelas, colunas, tipo,
# MAGIC nulo, PK, FK, tag `dado_pessoal` e `data_owner`. Só metadados, nenhuma linha de dado.
# MAGIC
# MAGIC - **quebra** (sumiu, mudou o tipo, a chave, a relação, a marcação de dado pessoal ou o dono): a tarefa falha.
# MAGIC - **aviso** (coluna, tabela, FK ou tag nova que o contrato não declara): fica registrado; gere o contrato de novo.
# MAGIC
# MAGIC O resultado vai para `{TABELA_CONFERENCIA}`, uma linha por divergência e uma de resumo por execução.

# COMMAND ----------

import datetime
import json

CAT, SCHEMA = {CAT!r}, {SCHEMA!r}
PREFIXOS = {PREFIXOS!r}
PROMESSA = json.loads(r\"\"\"{prom}\"\"\")


{fontes}

# COMMAND ----------

agora = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None, microsecond=0)
meta = ler_metadados(lambda sql: [r.asDict() for r in spark.sql(sql).collect()])
div = comparar(PROMESSA, meta)
quebras = [d for d in div if d[5] == "quebra"]
linhas = [(agora, PROMESSA["versao"]) + d for d in div]
linhas.append((agora, PROMESSA["versao"], "*", None, "resumo", str(len(PROMESSA["tabelas"])) + " tabelas prometidas",
               str(len(quebras)) + " quebras e " + str(len(div) - len(quebras)) + " avisos",
               "quebra" if quebras else ("aviso" if div else "ok")))

spark.sql("""CREATE TABLE IF NOT EXISTS {TABELA_CONFERENCIA} (
  verificado_em TIMESTAMP COMMENT 'Momento da conferência (UTC).',
  versao_contrato STRING COMMENT 'Versão do contrato conferida (version do YAML).',
  tabela STRING COMMENT 'Tabela da gold (* na linha de resumo).',
  coluna STRING COMMENT 'Coluna, quando a divergência é de coluna.',
  item STRING COMMENT 'O que divergiu: tabela, coluna, tipo, nulo, pk, fk, dado_pessoal, data_owner ou resumo.',
  prometido STRING COMMENT 'O que o contrato promete.',
  encontrado STRING COMMENT 'O que o Unity Catalog tem hoje.',
  classe STRING COMMENT 'quebra (a tarefa falha), aviso (gere o contrato de novo) ou ok (resumo sem divergência).'
) COMMENT 'Conferência diária do contrato ODCS da gold contra o Unity Catalog. Gravada pela tarefa contrato do job pos_venda_conformidade_sonda.'""")
esquema = ("verificado_em TIMESTAMP, versao_contrato STRING, tabela STRING, coluna STRING, item STRING, prometido STRING, "
           "encontrado STRING, classe STRING")
spark.createDataFrame(linhas, esquema).write.mode("append").saveAsTable("{TABELA_CONFERENCIA}")

print(linhas[-1][5], "|", linhas[-1][6])
for d in div[:50]:
    print(d)
if quebras:
    raise RuntimeError(str(len(quebras)) + " quebra(s) do contrato da gold: " + str(quebras[:10]))
'''


# ------------------------------------------------------------------------------------------- testar
def contrato_exemplo():
    meta = {"catalogo": CAT, "schema": SCHEMA, "tabelas": {
        "dim_cliente": {"tipo": "MANAGED", "comentario": "clientes", "pk": ["cliente_sk"], "fks": [],
                        "tags": {"data_owner": "financeiro_pos_venda", "domain": "pos_venda"},
                        "colunas": [{"nome": "cliente_sk", "tipo": "BIGINT", "tipo_completo": "bigint", "nulo": False,
                                     "comentario": "chave", "tags": {}},
                                    {"nome": "cliente_cidade", "tipo": "STRING", "tipo_completo": "string", "nulo": True,
                                     "comentario": "", "tags": {"dado_pessoal": "endereco"}}]},
        "fact_baixa": {"tipo": "MANAGED", "comentario": "baixas", "pk": ["pendencia_id"],
                       "fks": [{"coluna": "cliente_sk", "schema": SCHEMA, "tabela": "dim_cliente", "coluna_ref": "cliente_sk"},
                               {"coluna": "forma_pagamento_sk", "schema": SCHEMA, "tabela": "dim_cliente",
                                "coluna_ref": "cliente_sk"}],
                       "tags": {"data_owner": "financeiro_pos_venda"},
                       "colunas": [{"nome": "pendencia_id", "tipo": "STRING", "tipo_completo": "string", "nulo": False,
                                    "comentario": "", "tags": {}},
                                   {"nome": "cliente_sk", "tipo": "BIGINT", "tipo_completo": "bigint", "nulo": True,
                                    "comentario": "", "tags": {}},
                                   {"nome": "forma_pagamento_sk", "tipo": "BIGINT", "tipo_completo": "bigint", "nulo": True,
                                    "comentario": "", "tags": {}},
                                   {"nome": "valor_pago", "tipo": "DECIMAL", "tipo_completo": "decimal(14,2)", "nulo": True,
                                    "comentario": "", "tags": {}}]}}}
    return montar(meta)


def cmd_testar():
    falhas = []

    def caso(nome, ok):
        print(("ok    " if ok else "FALHA ") + nome)
        if not ok:
            falhas.append(nome)

    bom = contrato_exemplo()
    caso("contrato de exemplo é válido", validar_contrato(bom) == [])
    caso("coluna com dado_pessoal sai restricted, com a classe na tag",
         any(p.get("classification") == "restricted" and p.get("tags") == ["dado_pessoal:endereco"]
             for o in bom["schema"] for p in o["properties"]))
    caso("FK com órfãs de propósito vira regra de texto, não sql",
         any(r.get("type") == "text" and "forma_pagamento_sk" in r["name"] for o in bom["schema"] for r in o["quality"]))
    caso("FK comum vira regra sql com mustBe 0",
         any(r.get("type") == "sql" and r["name"] == "sem_orfas_cliente_sk" and r["mustBe"] == 0
             for o in bom["schema"] for r in o["quality"]))

    obj = {o["name"]: o for o in bom["schema"]}
    cp = {o: {x["property"]: x["value"] for x in obj[o]["customProperties"]} for o in obj}
    caso("tabela ganha o nome de negócio da entidade da ontologia (fact_baixa = Pagamento, dim_cliente = Cliente)",
         obj["fact_baixa"].get("businessName") == "Pagamento" and obj["dim_cliente"].get("businessName") == "Cliente")
    caso("conceitos, sinônimos e definições da ontologia entram na tabela",
         "Baixa (pagamento da pendência)" in cp["fact_baixa"]["conceitos"] and cp["fact_baixa"]["sinonimos"]
         and all(d["type"] == "businessDefinition" and ": " in d["description"]
                 for d in obj["fact_baixa"]["authoritativeDefinitions"]))
    caso("coluna citada na Page do conceito ganha o conceito (fact_baixa.valor_pago)",
         any(p["name"] == "valor_pago" and p.get("customProperties", [{}])[0].get("value") == ["Baixa (pagamento da pendência)"]
             for p in obj["fact_baixa"]["properties"]))

    def quebra(nome, mexer, trecho):
        c = copy.deepcopy(bom)
        mexer(c)
        erros = validar_contrato(c)
        caso(f"reprova: {nome}", any(trecho in e for e in erros))

    quebra("sem id", lambda c: c.pop("id"), "falta id")
    quebra("chave desconhecida na raiz", lambda c: c.update(contrato="x"), "chave desconhecida contrato")
    quebra("dataProduct obsoleto", lambda c: c.update(dataProduct="x"), "dataProduct")
    quebra("apiVersion errada", lambda c: c.update(apiVersion="v3.0.0"), "apiVersion")
    quebra("relação para coluna que não existe",
           lambda c: c["schema"][1]["properties"][1]["relationships"][0].update(to="dim_cliente.nao_existe"), "não está no contrato")
    quebra("from no nível da coluna",
           lambda c: c["schema"][1]["properties"][1]["relationships"][0].update({"from": "fact_baixa.cliente_sk"}), "não leva from")
    quebra("relação composta com tamanhos diferentes",
           lambda c: c["schema"][1].update(relationships=[{"from": ["fact_baixa.cliente_sk", "fact_baixa.pendencia_id"],
                                                           "to": ["dim_cliente.cliente_sk"]}]), "mesmo tipo e tamanho")
    quebra("PK com posição repetida", lambda c: c["schema"][0]["properties"][1].update(primaryKey=True, primaryKeyPosition=1,
                                                                                       required=True), "primaryKeyPosition")
    quebra("coluna de PK que aceita nulo", lambda c: c["schema"][0]["properties"][0].update(required=False), "required: true")
    quebra("regra library sem operador", lambda c: c["schema"][0]["quality"][0].pop("mustBeGreaterThan"), "sem operador")
    quebra("métrica inexistente", lambda c: c["schema"][0]["quality"][0].update(metric="nullCheck"), "fora da lista")
    quebra("chave 'rule' obsoleta", lambda c: c["schema"][0]["quality"][0].update(rule="nullCheck"), "obsoleta")
    quebra("unicidade sobre coluna que não existe",
           lambda c: c["schema"][0]["quality"][1]["arguments"].update(properties=["nao_existe"]), "não existe")
    quebra("regra sql sem query", lambda c: [o for o in c["schema"] if o["name"] == "fact_baixa"][0]["quality"][2].pop("query"),
           "pede query")
    quebra("tipo lógico fora da lista", lambda c: c["schema"][0]["properties"][0].update(logicalType="bigint"), "logicalType")
    quebra("SLA para tabela fora do contrato", lambda c: c["slaProperties"][0].update(element="tabela_x"), "element")
    quebra("coluna repetida", lambda c: c["schema"][0]["properties"].append(dict(c["schema"][0]["properties"][1])), "repetida")
    quebra("definição sem url", lambda c: c["schema"][0]["authoritativeDefinitions"][0].pop("url"), "sem url")
    quebra("customProperty sem value", lambda c: c["schema"][0]["customProperties"][0].pop("value"), "sem property ou value")
    quebra("relação com chave fora do padrão (description)",
           lambda c: c["schema"][1]["properties"][1]["relationships"][0].update(description="x"), "chave desconhecida description")
    if ESQUEMA_OFICIAL.exists():
        caso("esquema oficial aprova o contrato de exemplo", validar_oficial(bom) == [])
        ruim = copy.deepcopy(bom)
        ruim["schema"][1]["properties"][1]["relationships"][0]["description"] = "x"
        ruim["servers"][0].pop("catalog")
        oficial = validar_oficial(ruim)
        caso("esquema oficial reprova relação com description e servidor databricks sem catalog",
             any("description" in e for e in oficial) and any("catalog" in e for e in oficial))
    else:
        caso("esquema oficial presente em contratos/.esquema/ (sem ele, a validação oficial não roda)", False)
    meta_ok = {"tabelas": {
        "dim_cliente": {"tags": {"data_owner": "financeiro_pos_venda"}, "pk": ["cliente_sk"], "fks": [],
                        "colunas": [{"nome": "cliente_sk", "tipo": "BIGINT", "tipo_completo": "bigint", "nulo": False, "tags": {}},
                                    {"nome": "cliente_cidade", "tipo": "STRING", "tipo_completo": "string", "nulo": True,
                                     "tags": {"dado_pessoal": "endereco"}}]},
        "fact_baixa": {"tags": {"data_owner": "financeiro_pos_venda"}, "pk": ["pendencia_id"],
                       "fks": [{"coluna": "cliente_sk", "schema": SCHEMA, "tabela": "dim_cliente", "coluna_ref": "cliente_sk"},
                               {"coluna": "forma_pagamento_sk", "schema": SCHEMA, "tabela": "dim_cliente", "coluna_ref": "cliente_sk"}],
                       "colunas": [{"nome": "pendencia_id", "tipo": "STRING", "tipo_completo": "string", "nulo": False, "tags": {}},
                                   {"nome": "cliente_sk", "tipo": "BIGINT", "tipo_completo": "bigint", "nulo": True, "tags": {}},
                                   {"nome": "forma_pagamento_sk", "tipo": "BIGINT", "tipo_completo": "bigint", "nulo": True,
                                    "tags": {}},
                                   {"nome": "valor_pago", "tipo": "DECIMAL", "tipo_completo": "decimal(14,2)", "nulo": True,
                                    "tags": {}}]}}}
    prom = promessa(bom)
    caso("conferência: catálogo igual à promessa não diverge", comparar(prom, meta_ok) == [])

    def diverge(nome, mexer, esperado):
        m = copy.deepcopy(meta_ok)
        mexer(m)
        achou = {(d[0], d[1], d[2], d[5]) for d in comparar(prom, m)}
        caso(f"conferência: {nome}", esperado in achou)

    col = lambda m, t, c: [x for x in m["tabelas"][t]["colunas"] if x["nome"] == c][0]  # noqa: E731
    diverge("coluna que sumiu é quebra", lambda m: m["tabelas"]["fact_baixa"]["colunas"].pop(3),
            ("fact_baixa", "valor_pago", "coluna", "quebra"))
    diverge("coluna nova é aviso", lambda m: m["tabelas"]["fact_baixa"]["colunas"].append(
        {"nome": "nova", "tipo": "INT", "tipo_completo": "int", "nulo": True, "tags": {}}), ("fact_baixa", "nova", "coluna", "aviso"))
    diverge("tipo que mudou é quebra", lambda m: col(m, "fact_baixa", "valor_pago").update(tipo_completo="decimal(10,2)"),
            ("fact_baixa", "valor_pago", "tipo", "quebra"))
    diverge("coluna obrigatória que passou a aceitar nulo é quebra",
            lambda m: col(m, "fact_baixa", "pendencia_id").update(nulo=True), ("fact_baixa", "pendencia_id", "nulo", "quebra"))
    diverge("PK que mudou é quebra", lambda m: m["tabelas"]["dim_cliente"].update(pk=[]), ("dim_cliente", "cliente_sk", "pk", "quebra"))
    diverge("FK que sumiu é quebra", lambda m: m["tabelas"]["fact_baixa"]["fks"].pop(0), ("fact_baixa", "cliente_sk", "fk", "quebra"))
    diverge("tag dado_pessoal que sumiu é quebra", lambda m: col(m, "dim_cliente", "cliente_cidade").update(tags={}),
            ("dim_cliente", "cliente_cidade", "dado_pessoal", "quebra"))
    diverge("tag dado_pessoal nova é aviso", lambda m: col(m, "fact_baixa", "valor_pago").update(tags={"dado_pessoal": "perfil"}),
            ("fact_baixa", "valor_pago", "dado_pessoal", "aviso"))
    diverge("dono que mudou é quebra", lambda m: m["tabelas"]["dim_cliente"]["tags"].update(data_owner="outro"),
            ("dim_cliente", None, "data_owner", "quebra"))
    diverge("tabela que sumiu é quebra", lambda m: m["tabelas"].pop("dim_cliente"), ("dim_cliente", None, "tabela", "quebra"))
    diverge("tabela nova é aviso", lambda m: m["tabelas"].update(dim_nova={"tags": {}, "pk": [], "fks": [], "colunas": []}),
            ("dim_nova", None, "tabela", "aviso"))
    nb = notebook(bom)
    try:
        compile(nb, "contrato_diario.py", "exec")
        compila = True
    except SyntaxError:
        compila = False
    caso("notebook da conferência compila e embute a promessa e as duas funções",
         compila and f'"versao": "{VERSAO_CONTRATO}"' in nb and "def ler_metadados(q):" in nb and "def comparar(prom, meta):" in nb)

    def sai(nome, meta, trecho):
        try:
            montar(meta)
            caso(f"reprova: {nome}", False)
        except SystemExit as e:
            caso(f"reprova: {nome}", trecho in str(e))

    sai("tipo físico sem tradução",
        {"tabelas": {"dim_data": {"tipo": "MANAGED", "comentario": "", "pk": [], "fks": [], "tags": {"data_owner": "x"},
                                  "colunas": [{"nome": "c", "tipo": "INTERVAL", "tipo_completo": "", "nulo": True,
                                               "comentario": "", "tags": {}}]}}}, "sem tradução")
    sai("tabela sem data_owner",
        {"tabelas": {"dim_data": {"tipo": "MANAGED", "comentario": "", "pk": [], "fks": [], "tags": {}, "colunas": []}}},
        "data_owner")
    sai("tabela da estrela sem Wiki na ontologia",
        {"tabelas": {"dim_nova": {"tipo": "MANAGED", "comentario": "", "pk": [], "fks": [], "tags": {"data_owner": "x"},
                                  "colunas": []}}}, "não tem Wiki")
    respostas = {
        f"/api/2.1/unity-catalog/tables?catalog_name={CAT}&schema_name={SCHEMA}&omit_columns=true&max_results=200":
            {"tables": [{"name": "fact_x"}, {"name": "dq_x"}, {"name": "dim_y"}]},
        f"/api/2.1/unity-catalog/tables/{CAT}.{SCHEMA}.fact_x": {
            "table_type": "MANAGED", "comment": "fato",
            "columns": [{"name": "y_sk", "type_name": "LONG", "type_text": "bigint", "position": 1, "nullable": True},
                        {"name": "id", "type_name": "LONG", "type_text": "bigint", "position": 0, "nullable": False, "comment": "chave"}],
            "table_constraints": [{"primary_key_constraint": {"child_columns": ["id"]}},
                                  {"foreign_key_constraint": {"child_columns": ["y_sk"], "parent_table": f"{CAT}.{SCHEMA}.dim_y",
                                                              "parent_columns": ["y_sk"]}}]},
        f"/api/2.1/unity-catalog/tables/{CAT}.{SCHEMA}.dim_y": {
            "table_type": "MANAGED", "columns": [{"name": "y_sk", "type_name": "DECIMAL", "type_text": "decimal(18,2)", "position": 0}]},
        f"/api/2.1/unity-catalog/entity-tag-assignments/tables/{CAT}.{SCHEMA}.fact_x/tags":
            {"tag_assignments": [{"tag_key": "data_owner", "tag_value": "financeiro", "updated_by": "alguem"}],
             "next_page_token": "p2"},
        f"/api/2.1/unity-catalog/entity-tag-assignments/tables/{CAT}.{SCHEMA}.fact_x/tags?page_token=p2":
            {"tag_assignments": [{"tag_key": "Pós-venda"}]},
        f"/api/2.1/unity-catalog/entity-tag-assignments/columns/{CAT}.{SCHEMA}.fact_x.id/tags":
            {"tag_assignments": [{"tag_key": "dado_pessoal", "tag_value": "nenhum"}]},
    }
    m_api = ler_metadados_api(lambda c: respostas.get(c, {}))
    fx = m_api["tabelas"].get("fact_x", {})
    caso("leitura pela API: só a estrela (dq_ fica de fora), colunas na ordem, tipo igual ao do information_schema",
         sorted(m_api["tabelas"]) == ["dim_y", "fact_x"] and [c["nome"] for c in fx["colunas"]] == ["id", "y_sk"]
         and fx["colunas"][0]["tipo"] == "LONG" and fx["colunas"][0]["tipo_completo"] == "bigint"
         and m_api["tabelas"]["dim_y"]["colunas"][0]["tipo"] == "DECIMAL")
    caso("leitura pela API: PK, FK por coluna, nulo, comentário e tags com paginação, sem quem mudou",
         fx["pk"] == ["id"] and fx["fks"] == [{"coluna": "y_sk", "schema": SCHEMA, "tabela": "dim_y", "coluna_ref": "y_sk"}]
         and fx["colunas"][0]["nulo"] is False and fx["colunas"][1]["nulo"] is True and fx["colunas"][0]["comentario"] == "chave"
         and fx["tags"] == {"data_owner": "financeiro", "Pós-venda": ""} and fx["colunas"][0]["tags"] == {"dado_pessoal": "nenhum"}
         and "alguem" not in json.dumps(m_api))
    print(f"\n{'reprovado' if falhas else 'aprovado'}: {len(falhas)} falha(s)")
    return 1 if falhas else 0


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "validar"
    sys.exit({"ler": cmd_ler, "gerar": cmd_gerar, "validar": cmd_validar, "testar": cmd_testar}[cmd]())

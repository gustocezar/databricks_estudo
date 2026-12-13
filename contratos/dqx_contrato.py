"""Checagens do DQX geradas do contrato ODCS da gold, comparadas com o catálogo de regras (N90).

O contrato (`contratos/pos_venda_gold.odcs.yaml`, gerado por `governanca/contratos.py`) promete a forma da gold: o
schema, as colunas obrigatórias, as chaves, as relações e as regras em SQL. O catálogo de regras
(`regras/catalogo/catalogo_regras.yml`, P41) julga o conteúdo do evento na entrada (bronze e barreira). Este script
mostra o que cada lado cobre e o que fica sem dono:

  python3 contratos/dqx_contrato.py gerar --python <python com o DQX>   # roda o gerador do DQX, sem workspace
  python3 contratos/dqx_contrato.py comparar                            # sem rede: COMPARACAO.md e comparacao.json
  python3 contratos/dqx_contrato.py testar                              # sem rede, no CI
  python3 contratos/dqx_contrato.py executar [--profile dbx-workshop]   # uma execução avulsa no workspace (gasta cota)

`gerar` chama `DataContractRulesGenerator.generate_rules_from_contract` (databricks-labs-dqx 0.17.2, extra
`datacontract`) num Python separado, porque o DQX precisa de pyspark e pandas, que o projeto não instala. O cliente do
workspace é um substituto: a geração lê só o arquivo, sem rede e sem cota. A saída é `contratos/dqx/checks_contrato.yml`.

Nada daqui é aplicado no workspace: as checagens geradas são uma proposta. A conferência diária do contrato continua na
sonda (`conformidade/src/contrato_diario.py`). Aplicar as checagens do contrato pelo DQX pede o sim do dono.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent
CONTRATO = RAIZ / "contratos" / "pos_venda_gold.odcs.yaml"
CATALOGO = RAIZ / "regras" / "catalogo" / "catalogo_regras.yml"
SAIDA = RAIZ / "contratos" / "dqx"
CHECKS = SAIDA / "checks_contrato.yml"
GERACAO = SAIDA / "geracao.json"
COMPARACAO_MD = SAIDA / "COMPARACAO.md"
COMPARACAO_JSON = SAIDA / "comparacao.json"
VERSAO_DQX = "0.17.2"

# Colunas que existem nos dois lados com o mesmo nome, mas não são o mesmo dado: na entrada, `data_extracao` é a data
# do arquivo; não há coluna com esse nome na gold. Fica vazio até aparecer um caso.
HOMONIMOS: set[str] = set()

# Palavras do SQL e funções que aparecem nas expressões do catálogo e não são coluna.
_PALAVRAS = {
    "coalesce", "in", "and", "or", "not", "is", "null", "true", "false", "abs", "upper", "lower", "trim", "datediff",
    "date", "case", "when", "then", "else", "end", "between", "like", "cast", "as", "int", "decimal", "round", "pos_venda",
    "regras", "length", "regexp", "rlike", "current_date", "nvl", "if", "isnull", "isnotnull",
}

GERADOR = r'''
import json, sys
from unittest.mock import MagicMock
from databricks.labs.dqx.datacontract.contract_rules_generator import DataContractRulesGenerator
import logging
avisos = []
class _H(logging.Handler):
    def emit(self, rec):
        if rec.levelno >= logging.WARNING or "skipped" in rec.getMessage():
            avisos.append(rec.getMessage())
logging.getLogger("databricks.labs.dqx").addHandler(_H())
from importlib.metadata import version
g = DataContractRulesGenerator(workspace_client=MagicMock())
# strict compara a nulidade, e o DDL que o DQX 0.17.2 monta não leva NOT NULL: toda tabela com coluna obrigatória
# reprovaria (N90, 13/12). A obrigatória já vira is_not_null; o schema confere nome e tipo no modo permissivo.
regras = g.generate_rules_from_contract(contract_file=sys.argv[1], process_text_rules=False,
                                        strict_schema_validation=False)
json.dump({"versao_dqx": version("databricks-labs-dqx"), "regras": regras, "avisos": avisos},
          open(sys.argv[2], "w"), ensure_ascii=False, default=str)
'''


# ------------------------------------------------------------------------------------------------------- leitura
def ler_contrato(caminho: Path = CONTRATO) -> dict:
    return yaml.safe_load(caminho.read_text(encoding="utf-8"))


def promessas(contrato: dict) -> list[dict]:
    """Cada promessa do contrato numa linha: tabela, coluna (ou *), tipo e nome."""
    out = []
    for s in contrato.get("schema", []):
        t = s["name"]
        out.append({"tabela": t, "coluna": "*", "tipo": "schema", "nome": f"{t}_schema"})
        for p in s.get("properties", []):
            if p.get("required"):
                out.append({"tabela": t, "coluna": p["name"], "tipo": "obrigatoria", "nome": f"{p['name']}_obrigatoria"})
            if any(k in (p.get("logicalTypeOptions") or {}) for k in ("minimum", "maximum")):
                out.append({"tabela": t, "coluna": p["name"], "tipo": "intervalo", "nome": f"{p['name']}_intervalo"})
            for q in p.get("quality") or []:
                out.append({"tabela": t, "coluna": p["name"], "tipo": q.get("metric") or q.get("type") or "?",
                            "nome": q.get("name") or ""})
        for q in s.get("quality") or []:
            out.append({"tabela": t, "coluna": "*", "tipo": q.get("metric") or q.get("type") or "?",
                        "nome": q.get("name") or ""})
    return out


def colunas_gold(contrato: dict) -> dict[str, list[str]]:
    """coluna -> tabelas da gold que a têm."""
    m: dict[str, list[str]] = defaultdict(list)
    for s in contrato.get("schema", []):
        for p in s.get("properties", []):
            m[p["name"]].append(s["name"])
    return dict(m)


def colunas_da_checagem(check: dict) -> list[str]:
    """Colunas que uma checagem do DQX lê: argumento `column`/`columns` ou identificadores da expressão."""
    a = check.get("arguments", {})
    cols = []
    if "column" in a:
        cols.append(a["column"])
    cols += list(a.get("columns") or [])
    expr = a.get("expression") or ""
    expr = re.sub(r"'[^']*'", " ", expr)              # literais de texto não são coluna
    for tok in re.findall(r"[A-Za-z_][A-Za-z0-9_]*", expr):
        if tok.lower() not in _PALAVRAS and tok not in cols:
            cols.append(tok)
    return cols


def regras_catalogo(caminho: Path = CATALOGO) -> list[dict]:
    """Regras vigentes do catálogo (a última versão aprovada de cada uma), com as colunas que leem."""
    c = yaml.safe_load(caminho.read_text(encoding="utf-8"))
    out = []
    for r in c["regras"]:
        v = r["versoes"][-1]
        cols = colunas_da_checagem(v["check"])
        out.append({"regra_id": r["regra_id"], "tipo": r["tipo"], "dimensao": r["dimensao"],
                    "versao": str(v["versao"]), "colunas": cols})
    return out


# ------------------------------------------------------------------------------------------------------- gerar
def cmd_gerar(python: str) -> int:
    with tempfile.TemporaryDirectory() as tmp:
        script = Path(tmp) / "gerar.py"
        script.write_text(GERADOR, encoding="utf-8")
        saida = Path(tmp) / "saida.json"
        r = subprocess.run([python, "-I", str(script), str(CONTRATO), str(saida)], capture_output=True, text=True)
        if r.returncode != 0:
            print(r.stderr[-2000:], file=sys.stderr)
            print(f"o gerador do DQX falhou; instale databricks-labs-dqx[datacontract]=={VERSAO_DQX}, pyspark e pandas "
                  f"no Python indicado em --python", file=sys.stderr)
            return 2
        dados = json.loads(saida.read_text(encoding="utf-8"))
    regras = sorted(dados["regras"], key=lambda x: (x.get("user_metadata", {}).get("schema", ""), x["name"]))
    SAIDA.mkdir(exist_ok=True)
    cab = (f"# GERADO por contratos/dqx_contrato.py gerar, com o DQX {dados['versao_dqx']} "
           f"(generate_rules_from_contract), a partir de contratos/pos_venda_gold.odcs.yaml.\n"
           "# Não edite aqui: mude o contrato (governanca/contratos.py) e gere de novo.\n"
           "# Proposta: nada daqui roda no workspace sem o sim do dono (N90).\n")
    CHECKS.write_text(cab + yaml.safe_dump(regras, allow_unicode=True, sort_keys=False, width=120), encoding="utf-8")
    puladas = Counter()
    for a in dados["avisos"]:
        if "type: sql rules are not supported" in a:
            puladas["sql"] += 1
        elif "text quality entries" in a:
            m = re.search(r"entries: (\d+)", a)
            puladas["text"] += int(m.group(1)) if m else 1
        else:
            puladas["outro"] += 1
    GERACAO.write_text(json.dumps({
        "versao_dqx": dados["versao_dqx"], "regras": len(regras),
        "por_funcao": dict(sorted(Counter(r["check"]["function"] for r in regras).items())),
        "puladas": dict(puladas),
    }, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(regras)} checagens -> {CHECKS.relative_to(RAIZ)}; puladas: {dict(puladas)}")
    return 0


# ------------------------------------------------------------------------------------------------------- comparar
def comparar(contrato: dict, geradas: list[dict], catalogo: list[dict]) -> dict:
    proms = promessas(contrato)
    gold = colunas_gold(contrato)
    conhecidas = set(gold)

    # 1. contrato x DQX: que promessa virou checagem
    # funções do DQX que cumprem cada tipo de promessa; a da coluna precisa ser da mesma coluna
    funcoes_por_tipo = {"schema": {"has_valid_schema"}, "obrigatoria": {"is_not_null"},
                        "nullValues": {"is_not_null", "sql_query", "is_aggr_not_greater_than"},
                        "invalidValues": {"is_in_list"}, "duplicateValues": {"is_unique"}, "rowCount": {"sql_query"},
                        "intervalo": {"sql_expression", "is_aggr_not_less_than", "is_aggr_not_greater_than",
                                      "is_not_less_than", "is_not_greater_than", "is_in_range"}}
    geradas_por = Counter()
    for g in geradas:
        md = g.get("user_metadata", {})
        geradas_por[(md.get("schema"), md.get("field") or "*", g["check"]["function"])] += 1
    cobertura = Counter()
    sem_checagem = []
    for p in proms:
        fs = funcoes_por_tipo.get(p["tipo"], set())
        if any(geradas_por[(p["tabela"], p["coluna"], f)] for f in fs):
            cobertura[(p["tipo"], "gerada")] += 1
        else:
            cobertura[(p["tipo"], "fica na sonda")] += 1
            sem_checagem.append(p)

    # 2. catálogo x gold: a coluna que a regra julga chega à gold?
    regras = []
    for r in catalogo:
        na_gold = {c: sorted(gold[c]) for c in r["colunas"] if c in conhecidas and c not in HOMONIMOS}
        promete = sorted({f"{p['tabela']}.{p['coluna']} ({p['tipo']})" for p in proms
                          if p["coluna"] in na_gold and p["tipo"] != "schema"})
        if not na_gold:
            situacao = "só na entrada"
        elif promete:
            situacao = "coluna na gold, com promessa no contrato"
        else:
            situacao = "coluna na gold, sem promessa no contrato"
        regras.append({**r, "na_gold": na_gold, "promessas_na_gold": promete, "situacao": situacao})

    # 3. o contrato promete numa coluna que o catálogo também julga?
    julgadas = {c for r in catalogo for c in r["colunas"]}
    so_contrato = Counter(p["tipo"] for p in proms if p["coluna"] == "*" or p["coluna"] not in julgadas)
    return {
        "contrato": {"tabelas": len(contrato.get("schema", [])), "promessas": len(proms),
                     "por_tipo": dict(sorted(Counter(p["tipo"] for p in proms).items()))},
        "dqx": {"checagens": len(geradas),
                "por_funcao": dict(sorted(Counter(g["check"]["function"] for g in geradas).items()))},
        "cobertura": {f"{t} · {s}": n for (t, s), n in sorted(cobertura.items())},
        "fica_na_sonda": sorted({f"{p['tipo']}" for p in sem_checagem}),
        "catalogo": regras,
        "so_no_contrato_por_tipo": dict(sorted(so_contrato.items())),
    }


def markdown(res: dict, versao_dqx: str) -> str:
    L = ["# Contrato da gold × checagens do DQX × catálogo de regras (N90)", "",
         "> GERADO por `contratos/dqx_contrato.py comparar`. Não edite: mude o contrato ou o catálogo e gere de novo.",
         f"> Checagens de `checks_contrato.yml`, geradas pelo DQX {versao_dqx} (`generate_rules_from_contract`), sem "
         "rede. Nada foi aplicado no workspace.", "",
         "## 1 · O que o contrato promete e o que o DQX gera", "",
         f"O contrato tem {res['contrato']['tabelas']} tabelas e {res['contrato']['promessas']} promessas. O DQX gerou "
         f"{res['dqx']['checagens']} checagens: "
         + ", ".join(f"{n} `{f}`" for f, n in res["dqx"]["por_funcao"].items()) + ".", "",
         "| Promessa do contrato | Situação | Quantas |", "|---|---|---|"]
    for k, n in res["cobertura"].items():
        t, s = k.split(" · ")
        L.append(f"| `{t}` | {s} | {n} |")
    L += ["", "\"Fica na sonda\" é a promessa que o DQX desta versão não transforma em checagem (as regras `sql` e "
          "`text` do ODCS): ela continua conferida todo dia pela tarefa `contrato` da sonda "
          "(`conformidade/src/contrato_diario.py`). As relações (`relationships`) também ficam lá.", "",
          "## 2 · O que o catálogo julga e se a coluna chega à gold", "",
          "| Regra | Tipo | Dimensão | Colunas | Na gold | Situação | Promessa do contrato na coluna |",
          "|---|---|---|---|---|---|---|"]
    for r in res["catalogo"]:
        ng = "; ".join(f"`{c}` ({len(t)} tab.)" for c, t in r["na_gold"].items()) or "—"
        L.append(f"| `{r['regra_id']}` v{r['versao']} | {r['tipo']} | {r['dimensao']} | "
                 f"{', '.join(f'`{c}`' for c in r['colunas'])} | {ng} | {r['situacao']} | "
                 f"{'; '.join(r['promessas_na_gold']) or '—'} |")
    sit = Counter(r["situacao"] for r in res["catalogo"])
    L += ["", "Resumo: " + "; ".join(f"{n} {s}" for s, n in sorted(sit.items())) + ".", "",
          "## 3 · O que só o contrato promete", "",
          "Promessas em colunas que nenhuma regra do catálogo julga, ou na tabela inteira: "
          + ", ".join(f"{n} `{t}`" for t, n in res["so_no_contrato_por_tipo"].items()) + ". "
          "São a forma da gold (schema, chave, obrigatória, relação, linhas e a coerência das versões), que o catálogo "
          "não cobre por desenho: ele julga o evento na entrada.", "",
          "## 4 · Como ler", "",
          "- **Coluna na gold, sem promessa no contrato:** a regra barra ou avisa na entrada, mas a gold não promete nada "
          "sobre a coluna. Candidata a uma promessa nova no contrato (por exemplo `logicalTypeOptions.minimum`, que o "
          "DQX transforma em checagem de intervalo), com o sim do dono.",
          "- **Coluna na gold, com promessa no contrato:** os dois lados olham a mesma coluna, em camadas diferentes.",
          "- **Só na entrada:** a coluna não chega à gold com esse nome (fica na bronze e na silver).",
          "- O DQX 0.17.2 não lê `severity`: a promessa de aviso (`warning`) sai com a criticidade padrão (`error`) e a "
          "severidade fica em `user_metadata`. Ao aplicar, rebaixe essas para `warn`.",
          "- As checagens `is_in_list` saem com os valores entre aspas simples. Na 0.17.2, o `is_in_list` já leu valor de "
          "texto como coluna (L88): confira numa execução antes de confiar nelas.",
          "- Aplicar `checks_contrato.yml` pelo DQX, numa execução da trilha A, pede o sim do dono e gasta cota.", ""]
    return "\n".join(L)


def _carregar_geradas() -> tuple[list[dict], str]:
    if not CHECKS.exists():
        raise SystemExit(f"{CHECKS.relative_to(RAIZ)} não existe: rode `gerar --python <python com o DQX>` antes")
    geradas = yaml.safe_load(CHECKS.read_text(encoding="utf-8")) or []
    versao = json.loads(GERACAO.read_text(encoding="utf-8"))["versao_dqx"] if GERACAO.exists() else "?"
    return geradas, versao


def cmd_comparar() -> int:
    geradas, versao = _carregar_geradas()
    res = comparar(ler_contrato(), geradas, regras_catalogo())
    COMPARACAO_JSON.write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    COMPARACAO_MD.write_text(markdown(res, versao), encoding="utf-8")
    PACOTE.write_text(json.dumps(preparar(geradas, ler_contrato()), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    sit = Counter(r["situacao"] for r in res["catalogo"])
    print(f"{res['contrato']['promessas']} promessas, {res['dqx']['checagens']} checagens geradas; "
          f"catálogo: {dict(sit)} -> {COMPARACAO_MD.relative_to(RAIZ)}")
    return 0


# ------------------------------------------------------------------------------------------------------- executar
EXECUCAO_JSON = SAIDA / "execucao.json"
EXECUCAO_MD = SAIDA / "EXECUCAO.md"
NOTEBOOK = RAIZ / "conformidade" / "src" / "dqx_contrato_diario.py"   # tarefa dqx_contrato da sonda
PACOTE = RAIZ / "conformidade" / "src" / "dqx_contrato_checks.json"   # gerado por comparar: não edite
POLITICA_USO = "0436008d-bb82-4018-b8d5-75e712a4600f"   # pos-venda (C02; governanca/tags_obrigatorias.yml)
FUNCOES_AGREGADAS = {"is_aggr_not_less_than", "is_aggr_not_greater_than", "is_aggr_equal", "sql_query",
                     "is_unique", "has_valid_schema"}
TIPO_DA_FUNCAO = {"sql_expression": "minimo", "is_aggr_not_less_than": "minimo", "is_in_list": "dominio",
                  "is_not_null": "sem_nulo", "sql_query": "nulo_ate", "is_aggr_not_greater_than": "nulo_ate"}


def preparar(geradas: list[dict], contrato: dict) -> dict:
    """As checagens com a severidade do contrato (aviso vira `warn`) e as contagens diretas das promessas do catálogo."""
    checks = []
    for g in geradas:
        g = json.loads(json.dumps(g))
        if g.get("user_metadata", {}).get("severity") == "warning":
            g["criticality"] = "warn"
        checks.append(g)
    diretas = []
    for s in contrato["schema"]:
        for p in s["properties"]:
            col = p["name"]
            regra = next((cp["value"] for cp in p.get("customProperties", []) if cp["property"] == "regra_catalogo"), None)
            if not regra:
                continue
            mn = (p.get("logicalTypeOptions") or {}).get("minimum")
            if mn is not None:
                diretas.append({"tabela": s["name"], "coluna": col, "tipo": "minimo", "nome": regra,
                                "sql_ruins": f"{col} < {mn}"})
            for q in p.get("quality") or []:
                if q.get("metric") == "invalidValues":
                    vals = ", ".join("'" + v.replace("'", "''") + "'" for v in q["arguments"]["validValues"])
                    diretas.append({"tabela": s["name"], "coluna": col, "tipo": "dominio", "nome": regra,
                                    "sql_ruins": f"{col} IS NOT NULL AND {col} NOT IN ({vals})"})
                elif q.get("metric") == "nullValues" and q.get("unit") == "percent":
                    op = next(k for k in q if k.startswith("mustBe"))
                    diretas.append({"tabela": s["name"], "coluna": col, "tipo": "nulo_ate", "nome": regra,
                                    "limite": q[op], "operador": op, "sql_ruins": f"{col} IS NULL"})
                elif q.get("metric") == "nullValues" and not q["name"].startswith("pk_"):
                    diretas.append({"tabela": s["name"], "coluna": col, "tipo": "sem_nulo", "nome": regra,
                                    "sql_ruins": f"{col} IS NULL"})
    return {"versao_contrato": str(contrato.get("version")), "checks": checks, "diretas": diretas}


def confrontar(res: dict, diretas_prep: list[dict] | None = None) -> list[dict]:
    """DQX × contagem direta, por tabela, coluna e tipo de promessa. O limite do nulo vem do pacote preparado."""
    extra = {(d["tabela"], d["coluna"], d["tipo"]): d for d in (diretas_prep or [])}
    out = []
    for d in res["diretas"]:
        d = {**extra.get((d["tabela"], d["coluna"], d["tipo"]), {}), **d}
        t = res["tabelas"].get(d["tabela"], {})
        cands = [c for c in t.get("por_checagem", []) if c["coluna"] == d["coluna"]
                 and TIPO_DA_FUNCAO.get(c["funcao"]) == d["tipo"]]
        if d["tipo"] == "nulo_ate":
            pct = 100.0 * d["ruins"] / d["linhas"] if d["linhas"] else 0.0
            lim = d.get("limite")
            ok_promessa = pct < lim if d.get("operador") == "mustBeLessThan" else pct <= lim
            esperado = 0 if ok_promessa else d["linhas"]
        else:
            esperado = d["ruins"]
        for c in cands:
            if c["funcao"] in FUNCOES_AGREGADAS and d["tipo"] != "nulo_ate":
                esperado_c = d["linhas"] if d["ruins"] else 0
            else:
                esperado_c = esperado
            out.append({"tabela": d["tabela"], "coluna": d["coluna"], "tipo": d["tipo"], "funcao": c["funcao"],
                        "dqx": c["reprovadas"], "direta": d["ruins"], "esperado_no_dqx": esperado_c,
                        "bate": c["reprovadas"] == esperado_c})
        if not cands:
            out.append({"tabela": d["tabela"], "coluna": d["coluna"], "tipo": d["tipo"], "funcao": None,
                        "dqx": None, "direta": d["ruins"], "esperado_no_dqx": esperado, "bate": False})
    return out


def markdown_execucao(ex: dict) -> str:
    res, conf = ex["resultado"], ex["confronto"]
    L = ["# Execução das checagens do contrato pelo DQX (N90)", "",
         "> GERADO por `contratos/dqx_contrato.py executar` (uma execução avulsa no workspace, sem gravar tabela). "
         "Só contagens, sem dado de linha.", "",
         f"- Execução: run {ex['run_id']} em {ex['quando']}, DQX {res['versao_dqx']}, {res['checagens']} checagens; "
         f"validação das checagens: {len(res['validacao_erros'])} erro(s).",
         f"- A fato snapshot foi avaliada na última foto ({res['tabelas'].get('fact_pagamento_pendente_snapshot', {}).get('filtro', '—')}).",
         "", "## Por tabela", "", "| Tabela | Linhas | Checagens | Reprovadas (soma) | Checagens com reprovação |",
         "|---|---|---|---|---|"]
    for t, it in sorted(res["tabelas"].items()):
        if "erro" in it:
            L.append(f"| `{t}` | — | {it['checagens']} | erro: {it['erro'][:120]} | — |")
            continue
        com = [c for c in it["por_checagem"] if c["reprovadas"]]
        L.append(f"| `{t}` | {it['linhas']} | {it['checagens']} | {sum(c['reprovadas'] for c in it['por_checagem'])} | "
                 + (", ".join(f"`{c['nome']}` ({c['reprovadas']}, {c['criticidade']})" for c in com) or "nenhuma") + " |")
    L += ["", "## DQX × contagem direta nas promessas que vêm do catálogo", "",
          "Checagem agregada (`is_aggr_*`, `sql_query`) marca todas as linhas da tabela quando reprova; a linha a linha "
          "marca só as ruins. A coluna \"esperado no DQX\" já leva isso em conta.", "",
          "| Tabela | Coluna | Promessa | Função do DQX | DQX | Direta (linhas ruins) | Esperado no DQX | Bate |",
          "|---|---|---|---|---|---|---|---|"]
    for c in conf:
        L.append(f"| `{c['tabela']}` | `{c['coluna']}` | {c['tipo']} | `{c['funcao']}` | {c['dqx']} | {c['direta']} | "
                 f"{c['esperado_no_dqx']} | {'sim' if c['bate'] else '**não**'} |")
    L.append("")
    return "\n".join(L)


def cmd_executar(perfil: str, reusar: str = "") -> int:
    import datetime
    geradas, _ = _carregar_geradas()
    pacote = preparar(geradas, ler_contrato())
    def db(*a, entrada=None):
        r = subprocess.run(["databricks", *a, "--profile", perfil, "-o", "json"], capture_output=True, text=True,
                           input=entrada)
        if r.returncode != 0:
            raise SystemExit(f"databricks {' '.join(a[:2])} falhou: {r.stderr[-800:]}")
        return json.loads(r.stdout) if r.stdout.strip() else {}
    usuario = db("current-user", "me")["userName"]
    pasta = f"/Users/{usuario}/pos_venda_dqx_contrato"
    if not reusar:
        db("workspace", "mkdirs", pasta)
        with tempfile.TemporaryDirectory() as tmp:
            arq = Path(tmp) / "dqx_contrato_checks.json"
            arq.write_text(json.dumps(pacote, ensure_ascii=False), encoding="utf-8")
            db("workspace", "import", f"{pasta}/dqx_contrato_checks.json", "--file", str(arq), "--format", "AUTO",
               "--overwrite")
            db("workspace", "import", f"{pasta}/executar_dqx_contrato", "--file", str(NOTEBOOK), "--format", "SOURCE",
               "--language", "PYTHON", "--overwrite")
    corpo = {"run_name": "pos_venda_dqx_contrato (N90)", "budget_policy_id": POLITICA_USO, "timeout_seconds": 3600,
             "tasks": [{"task_key": "dqx_contrato", "notebook_task": {
                 "notebook_path": f"{pasta}/executar_dqx_contrato",
                 "base_parameters": {"arquivo_checks": "dqx_contrato_checks.json", "gold": "pos_venda.gold",
                                     "gravar": "nao"}}}]}
    if reusar:   # relê a saída de uma execução que já terminou, sem rodar de novo
        run = db("jobs", "get-run", reusar)
    else:
        run = db("jobs", "submit", "--json", json.dumps(corpo), "--timeout", "60m")
    tarefa = run["tasks"][0]
    estado = tarefa["state"].get("result_state")
    if estado != "SUCCESS":
        print(f"run {run['run_id']}: {estado} {tarefa['state'].get('state_message', '')[:400]}", file=sys.stderr)
        return 1
    saida = db("jobs", "get-run-output", str(tarefa["run_id"]))
    res = json.loads(saida["notebook_output"]["result"])
    ex = {"run_id": run["run_id"], "quando": datetime.date.today().isoformat(), "resultado": res,
          "confronto": confrontar(res, pacote["diretas"])}
    EXECUCAO_JSON.write_text(json.dumps(ex, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    EXECUCAO_MD.write_text(markdown_execucao(ex), encoding="utf-8")
    nao = [c for c in ex["confronto"] if not c["bate"]]
    print(f"run {run['run_id']}: {res['checagens']} checagens em {len(res['tabelas'])} tabelas; "
          f"confronto com a contagem direta: {len(ex['confronto']) - len(nao)} batem, {len(nao)} não")
    return 0


# ------------------------------------------------------------------------------------------------------- testar
def cmd_testar() -> int:
    ok = falhas = 0

    def caso(nome, cond):
        nonlocal ok, falhas
        print(("ok    " if cond else "FALHA ") + nome)
        ok += cond
        falhas += not cond

    contrato = {"schema": [
        {"name": "fato", "properties": [
            {"name": "id", "required": True, "quality": [{"metric": "nullValues", "name": "id_nulo"}]},
            {"name": "valor", "required": False},
            {"name": "status"}],
         "quality": [{"metric": "rowCount", "name": "tem_linhas"}, {"type": "sql", "name": "coerente"}]}]}
    geradas = [
        {"name": "fato_schema_validation", "check": {"function": "has_valid_schema", "arguments": {}},
         "user_metadata": {"schema": "fato"}},
        {"name": "id_is_null", "check": {"function": "is_not_null", "arguments": {"column": "id"}},
         "user_metadata": {"schema": "fato", "field": "id"}},
        {"name": "tem_linhas", "check": {"function": "sql_query", "arguments": {}}, "user_metadata": {"schema": "fato"}}]
    catalogo = [
        {"regra_id": "valor_nao_positivo", "tipo": "erro", "dimensao": "validade", "versao": "1",
         "colunas": colunas_da_checagem({"function": "sql_expression",
                                         "arguments": {"expression": "coalesce(valor > 0, false)"}})},
        {"regra_id": "id_nulo", "tipo": "erro", "dimensao": "completude", "versao": "1",
         "colunas": colunas_da_checagem({"function": "is_not_null", "arguments": {"column": "id"}})},
        {"regra_id": "uf", "tipo": "erro", "dimensao": "validade", "versao": "2",
         "colunas": colunas_da_checagem({"function": "sql_expression",
                                         "arguments": {"expression": "coalesce(upper(trim(cliente_uf)) IN ('SP'), false)"}})}]
    caso("a expressão só dá as colunas, sem função nem literal", catalogo[2]["colunas"] == ["cliente_uf"])
    caso("coalesce e false não viram coluna", catalogo[0]["colunas"] == ["valor"])
    res = comparar(contrato, geradas, catalogo)
    caso("promessas: schema, obrigatória, nullValues, rowCount e sql", res["contrato"]["promessas"] == 5)
    caso("a regra sql fica na sonda", res["cobertura"].get("sql · fica na sonda") == 1)
    caso("obrigatória e nullValues viraram is_not_null",
         res["cobertura"].get("obrigatoria · gerada") == 1 and res["cobertura"].get("nullValues · gerada") == 1)
    sit = {r["regra_id"]: r["situacao"] for r in res["catalogo"]}
    caso("valor chega à gold sem promessa", sit["valor_nao_positivo"] == "coluna na gold, sem promessa no contrato")
    caso("id chega à gold com promessa", sit["id_nulo"] == "coluna na gold, com promessa no contrato")
    caso("cliente_uf fica só na entrada", sit["uf"] == "só na entrada")
    md = markdown(res, "0.17.2")
    caso("o relatório cita a sonda e o sim do dono", "sonda" in md and "sim do dono" in md)
    # o arquivo gerado do repositório lê e bate com o contrato atual (sem rede)
    if CHECKS.exists():
        geradas_reais, _ = _carregar_geradas()
        esquemas = {g["user_metadata"]["schema"] for g in geradas_reais
                    if g["check"]["function"] == "has_valid_schema"}
        tabelas = {s["name"] for s in ler_contrato()["schema"]}
        caso("checks_contrato.yml tem uma validação de schema por tabela do contrato", esquemas == tabelas)
        caso("comparacao.json está em dia com o contrato e o catálogo",
             COMPARACAO_JSON.exists() and json.loads(COMPARACAO_JSON.read_text(encoding="utf-8"))
             == json.loads(json.dumps(comparar(ler_contrato(), geradas_reais, regras_catalogo()), ensure_ascii=False)))
        caso("o pacote da sonda (dqx_contrato_checks.json) está em dia",
             PACOTE.exists() and json.loads(PACOTE.read_text(encoding="utf-8"))
             == json.loads(json.dumps(preparar(geradas_reais, ler_contrato()), ensure_ascii=False)))
    print(f"{ok} ok, {falhas} falha(s)")
    return 1 if falhas else 0


if __name__ == "__main__":
    args = sys.argv[1:]
    cmd = args[0] if args else "comparar"
    if cmd == "gerar":
        if "--python" not in args:
            sys.exit("uso: dqx_contrato.py gerar --python <python com databricks-labs-dqx[datacontract], pyspark e pandas>")
        sys.exit(cmd_gerar(args[args.index("--python") + 1]))
    if cmd == "executar":
        perfil = args[args.index("--profile") + 1] if "--profile" in args else "dbx-workshop"
        sys.exit(cmd_executar(perfil, args[args.index("--run") + 1] if "--run" in args else ""))
    sys.exit({"comparar": cmd_comparar, "testar": cmd_testar}.get(cmd, lambda: sys.exit(__doc__))())

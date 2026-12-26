"""Detector de cenário: o que o seu acesso permite em cada bloco do framework, testado só com leitura (P43).

  python3 governanca/cenario.py testar
      # confere as regras de escolha com acessos de exemplo (tudo, N1, N0, só leitura), sem rede
  python3 governanca/cenario.py detectar --perfil <perfil> --destino <cat>[.<schema>] [--base <cat.schema.tabela>]
                                         [--warehouse <id>] [--limite-apps N] [--saida <pasta>]
                                         [--nivel-max N0|N1|N2] [--sem-app <bloco>]
      # testa cada capacidade no workspace e escolhe, por bloco, o caminho mais completo que cabe;
      # --nivel-max N0 simula tudo em código mesmo com mais acesso (para subir depois, sem refazer);
      # --sem-app registra a decisão do dono de não usar app num bloco
  python3 governanca/cenario.py provar --perfil <perfil> --destino <cat>.<schema> [as mesmas opções]
      # detectar + cria e apaga objetos de teste (tabela, função, metric view, job, pipeline e painel) no schema de
      # destino: o que era "provável" passa a "sim" ou "não". Escreve: só com aprovação (gates G5 e G6 do spec)

Três níveis, um em cima do outro:
  N0 · só código:  SELECT na base e um schema seu; tudo por notebooks, jobs, pipelines, SQL e painéis.
  N1 · plataforma: + tabelas de sistema, tags governadas e um service principal para os jobs.
  N2 · apps:       + vaga de app, Lakebase e privilégio para conceder no catálogo (o app roda como service principal).
Cada bloco lista os caminhos do mais completo para o mais simples. O detector escolhe o primeiro que cabe, diz o que
falta para o completo e a quem pedir. Rodado de novo depois de um acesso novo, mostra o que dá para subir.

O `detectar` não cria, não concede e não grava nada no workspace: consulta com `LIMIT 0`, lê o information_schema e
lista recursos pela API REST. Criar job, pipeline ou painel só se prova criando (`provar`); sem isso, essas capacidades
saem como "provável". A saída (`--saida`) não leva usuário, e-mail, host nem identificador: o repositório é público (L70).

Transporte: na sua máquina, a REST vai pelo Databricks CLI (`TransporteCLI`, com o perfil). Dentro do workspace, vai
pelo SDK (`TransporteSDK`), com a identidade que roda o job: é assim que `governanca/cenario_prova.py` avalia um service
principal de teste sem criar nem guardar segredo dele.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import datetime
import json
import os
import pathlib
import re
import subprocess
import sys

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parent

NIVEIS = ["N0", "N1", "N2"]
NOME_NIVEL = {"N0": "só código", "N1": "plataforma", "N2": "apps"}
DISPONIVEL = ("sim", "provavel")
ROTULO = {"sim": "sim", "provavel": "provável", "nao": "não", "nao_testado": "não testado"}

# id: (nível, o que é, se faltar, peça a)
CAPACIDADES = {
    "ler_base": ("N0", "SELECT na base bruta", "dono da base: SELECT na tabela, USE SCHEMA e USE CATALOG"),
    "criar_tabela": ("N0", "criar tabela e view no destino (CREATE TABLE, ou CREATE SCHEMA no catálogo)",
                     "dono do catálogo ou do schema de destino"),
    "criar_funcao": ("N0", "criar função no destino (CREATE FUNCTION)", "dono do catálogo ou do schema de destino"),
    "criar_mv": ("N0", "criar materialized view e streaming table no destino (CREATE MATERIALIZED VIEW)",
                 "dono do catálogo ou do schema de destino"),
    "jobs": ("N0", "criar e rodar jobs", "admin do workspace"),
    "serverless": ("N0", "computação serverless para jobs e pipelines", "admin do workspace"),
    "pipelines": ("N0", "pipelines Lakeflow (o serverless dispensa a permissão de criar cluster)", "admin do workspace"),
    "warehouse": ("N0", "um SQL warehouse que você pode usar (CAN USE)", "admin do workspace ou dono do warehouse"),
    "databricks_sql": ("N0", "Databricks SQL: painéis AI/BI e alertas", "admin do workspace (entitlement Databricks SQL)"),
    "genie": ("N0", "Genie ligada no workspace", "admin da conta (recursos de IA de parceiros) e admin do workspace"),
    "information_schema": ("N0", "system.information_schema (colunas, tags e chaves)", "admin do metastore"),
    "linhagem": ("N1", "linhagem do Unity Catalog (system.access.table_lineage)", "admin da conta ou do metastore"),
    "sistema_sustentacao": ("N1", "tabelas de sistema de jobs e pipelines (P40)", "admin da conta ou do metastore"),
    "sistema_finops": ("N1", "tabelas de sistema de custo e uso (P30)", "admin da conta ou do metastore"),
    "sistema_conformidade": ("N1", "tabelas de sistema da conformidade (P35)", "admin da conta ou do metastore"),
    "tags_governadas": ("N1", "criar e atribuir tags governadas (CREATE e ASSIGN)",
                        "admin da conta ou do workspace (CREATE); quem gerencia a tag (ASSIGN)"),
    "service_principal": ("N1", "um service principal com você no papel de usuário (servicePrincipal.user)",
                          "admin do workspace"),
    "conceder_catalogo": ("N2", "conceder privilégio no catálogo (dono, MANAGE ou admin do metastore)",
                          "dono do catálogo"),
    "app_vaga": ("N2", "criar app, com vaga livre", "admin do workspace (limite e permissão de apps)"),
    "lakebase": ("N2", "projeto Lakebase para o estado do app (reusar ou criar)", "admin do workspace"),
}

# bloco: (nome, [(caminho, requisitos, modelo no repositório)]), do caminho mais completo para o mais simples.
# Modelo que começa por "a construir" ou "a adaptar" ainda não existe no repositório.
BLOCOS = {
    "medalhao": ("Medalhão e barreira (E3)", [
        ("Pipeline Lakeflow com AUTO CDC e job diário", ["ler_base", "criar_tabela", "criar_mv", "pipelines", "jobs", "serverless"], "carga_diaria/"),
        ("Job de notebooks SQL", ["ler_base", "criar_tabela", "jobs", "serverless"], "medalhao/"),
        ("Notebooks rodados à mão", ["ler_base", "criar_tabela"], "medalhao/src/notebooks_sql/"),
    ]),
    "regras": ("Funções de regra e catálogo de regras (P20, P41)", [
        ("Funções de regra e catálogo com vigência", ["criar_tabela", "criar_funcao"], "regras/"),
    ]),
    "qualidade": ("Qualidade (E4, P38)", [
        ("Trilha B · DQX Studio como app", ["app_vaga", "lakebase", "conceder_catalogo", "service_principal", "warehouse", "jobs"], "dqx_studio/"),
        ("Trilha A · DQX como código", ["criar_tabela", "jobs", "serverless"], "dqx_codigo/"),
    ]),
    "semantica": ("Governança e semântica (E5)", [
        ("Metric views, tags governadas, Pages e Wikis", ["criar_tabela", "warehouse", "tags_governadas"], "governanca/aplicar_semantica.py"),
        ("Metric views e tags simples, sem domínio nem Pages", ["criar_tabela", "warehouse"], "governanca/aplicar_semantica.py --nivel N0"),
    ]),
    "modelo_dados": ("Modelo de dados e Wiki (P42)", [
        ("Modelo ER, chaves e linhagem do Unity Catalog", ["information_schema", "linhagem", "criar_tabela"], "governanca/modelo_dados.py"),
        ("Modelo ER, chaves e linhagem pela API do Unity Catalog", ["information_schema", "criar_tabela"], "governanca/modelo_dados.py --linhagem api"),
    ]),
    "genie": ("Genie (E6, P21)", [
        ("Espaço Genie com perguntas de avaliação", ["genie", "warehouse", "databricks_sql", "criar_tabela"], "governanca/genie.py"),
        ("Sem Genie: metric views e painéis", ["databricks_sql", "warehouse", "criar_tabela"], "paineis_financeiros/"),
    ]),
    "avaliacao_genie": ("Avaliação da Genie (P24, P26)", [
        ("Genie Workbench como app", ["app_vaga", "genie", "conceder_catalogo"], "a construir: adiado para não ocupar a última vaga de app"),
        ("genie-agent-scanner, sem app", ["genie"], "governanca/genie/scanner/"),
    ]),
    "prontidao": ("Prontidão da ontologia (P25)", [
        ("App genie-ontology-readiness, com histórico no Lakebase", ["app_vaga", "lakebase", "warehouse", "conceder_catalogo"], "governanca/ontologia_readiness/"),
        ("Conformidade como substituto parcial", ["criar_tabela", "information_schema", "jobs"], "conformidade/"),
    ]),
    "paineis": ("Painéis e alertas (E6, E8)", [
        ("Painéis AI/BI e alertas SQL", ["databricks_sql", "warehouse", "criar_tabela"], "paineis_financeiros/"),
    ]),
    "sustentacao": ("Sustentação (E8, P40)", [
        ("Tabelas de sistema de jobs e pipelines", ["sistema_sustentacao", "criar_tabela", "databricks_sql", "warehouse"], "sustentacao/"),
        ("Tempos pela API de jobs e de pipelines", ["jobs", "criar_tabela"], "sustentacao/gerar_sustentacao.py --nivel N0"),
    ]),
    "finops": ("Custo e uso (E7, P30)", [
        ("Custo no padrão FOCUS pelas tabelas de sistema", ["sistema_finops", "criar_tabela", "warehouse"], "finops/"),
    ]),
    "conformidade": ("Conformidade (E7, P35)", [
        ("Completa: tabelas de sistema e sonda diária", ["sistema_conformidade", "information_schema", "criar_tabela", "jobs"], "conformidade/"),
        ("Sem tabela de sistema: information_schema e API REST (USO02 e OTM01 sem dados)", ["information_schema", "criar_tabela"],
         "conformidade/gerar_conformidade.py --nivel N0"),
    ]),
    "execucao": ("Identidade dos jobs", [
        ("Jobs como service principal", ["service_principal", "jobs"], "dqx_studio/"),
        ("Jobs como o seu usuário", ["jobs"], "carga_diaria/"),
    ]),
}

# capacidade de tabela de sistema -> pasta cujo código define as tabelas (a lista acompanha o código)
SISTEMA = {"sistema_sustentacao": "sustentacao", "sistema_finops": "finops", "sistema_conformidade": "conformidade"}

# bloco com caminho de app -> como reconhecer o app já instalado (pelo nome). App instalado não ocupa vaga nova; os
# outros disputam as vagas livres na ordem de BLOCOS (a qualidade primeiro). Todo caminho de app pede conceder_catalogo:
# o app roda como service principal próprio, e alguém precisa dar a ele acesso aos dados (L108). Um app instalado por
# outra pessoa só dispensa a vaga; quem vai usar pede CAN_USE ao dono do app.
APPS = {"qualidade": r"dqx", "avaliacao_genie": r"workbench", "prontidao": r"readiness"}


# ---------------------------------------------------------------------------------------------------- regras de escolha
def nivel_de(reqs):
    return max((CAPACIDADES[r][0] for r in reqs), key=NIVEIS.index, default="N0")


def escolher(caps, apps=(), vagas=None, nivel_max="N2", sem_app=()):
    """caps: {capacidade: estado}; apps: nomes dos apps instalados; vagas: vagas livres (None = não se sabe);
    nivel_max: simula um nível mais baixo do que o acesso permite (ex.: tudo em código, N0, para subir depois);
    sem_app: blocos em que o dono decidiu não usar app.
    Devolve (nível que cabe inteiro, próximo nível, o que falta para ele, decisões por bloco)."""
    blocos = {}
    for bid, (nome, caminhos) in BLOCOS.items():
        completo = caminhos[0]
        instalado = next((a for a in apps if bid in APPS and re.search(APPS[bid], a)), None)
        local = dict(caps)
        notas = []
        if instalado:
            local["app_vaga"] = "sim"
        elif (vagas is not None and vagas <= 0 and caps.get("app_vaga") in DISPONIVEL
              and any("app_vaga" in c[1] for c in caminhos)):
            local["app_vaga"] = "nao"
            notas.append("sem vaga de app: as vagas livres ficaram com os blocos de cima")
        cabe = [c for c in caminhos if all(local.get(r) in DISPONIVEL for r in c[1])]
        escolhido = next((c for c in cabe if NIVEIS.index(nivel_de(c[1])) <= NIVEIS.index(nivel_max)
                          and not (bid in sem_app and "app_vaga" in c[1])), None)
        if cabe and escolhido is not cabe[0]:
            notas.append("sem app por decisão do dono" if bid in sem_app and "app_vaga" in cabe[0][1]
                         else f"limitado ao {nivel_max}; o acesso permite {cabe[0][0]}, no {nivel_de(cabe[0][1])}")
        if escolhido and "app_vaga" in escolhido[1]:
            if instalado:
                notas.append(f"app já instalado: {instalado}")
            elif vagas is not None:
                vagas -= 1
                notas.append(f"ocupa uma vaga de app; sobram {vagas}")
        nota = "; ".join(notas)
        blocos[bid] = {
            "bloco": nome,
            "escolhido": escolhido[0] if escolhido else None,
            "nivel": nivel_de(escolhido[1]) if escolhido else None,
            "modelo": escolhido[2] if escolhido else None,
            "completo": completo[0],
            "nivel_completo": nivel_de(completo[1]),
            "falta": [r for r in completo[1] if local.get(r) not in DISPONIVEL],
            "confirmar": [r for r in (escolhido[1] if escolhido else []) if local.get(r) == "provavel"],
            "nota": nota,
        }
    nivel, proximo = "abaixo do N0", "N0"
    for n in NIVEIS:
        if all(caps.get(c) in DISPONIVEL for c, v in CAPACIDADES.items() if NIVEIS.index(v[0]) <= NIVEIS.index(n)):
            nivel = n
            proximo = NIVEIS[NIVEIS.index(n) + 1] if n != NIVEIS[-1] else None
    falta = [c for c, v in CAPACIDADES.items() if proximo and v[0] in NIVEIS[:NIVEIS.index(proximo) + 1]
             and caps.get(c) not in DISPONIVEL]
    return nivel, proximo, falta, blocos


def tabelas_de(pasta):
    """Tabelas de sistema citadas no código da pasta (fora o information_schema, que tem capacidade própria)."""
    achadas = set()
    for p in (RAIZ / pasta).rglob("*.py"):
        if "__pycache__" not in p.parts:
            achadas |= set(re.findall(r"\bsystem\.[a-z_]+\.[a-z_]+\b", p.read_text(encoding="utf-8")))
    return sorted(t for t in achadas if not t.startswith("system.information_schema."))


# ---------------------------------------------------------------------------------------------------- sondas (só leitura)
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")
HOST = re.compile(r"https://[\w.-]+\.(cloud\.databricks\.com|azuredatabricks\.net|gcp\.databricks\.com|databricksapps\.com)\S*")
UUID = re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b")


def limpar(s, limite=240):
    """Tira e-mail, host e identificadores (UUID) da evidência, junta as linhas e corta o rodapé de configuração do SDK:
    a saída vai para o repositório público (L70)."""
    s = " ".join(str(s).split()).split(" Config: ")[0]
    s = UUID.sub("<id>", HOST.sub("<workspace>", EMAIL.sub("<usuário>", s))).strip()
    return s if len(s) <= limite else s[:limite - 1] + "…"


class CotaEsgotada(Exception):
    pass


class TransporteCLI:
    """REST pelo Databricks CLI, com o perfil de quem roda na própria máquina."""

    def __init__(self, perfil, prazo=None):
        self.perfil, self.prazo = perfil, prazo          # prazo em segundos, para quem tem uma pessoa esperando na tela

    def chamar(self, metodo, caminho, corpo=None):
        args = ["databricks", "api", metodo.lower(), caminho, "--profile", self.perfil]
        if corpo is not None:
            args += ["--json", json.dumps(corpo)]
        try:
            out = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=self.prazo)
        except subprocess.TimeoutExpired:
            return False, "i/o timeout"
        if out.returncode != 0:
            return False, limpar(out.stderr or out.stdout or "falhou")
        try:
            return True, json.loads(out.stdout or "null")
        except json.JSONDecodeError:
            return True, out.stdout


class TransporteSDK:
    """REST pelo SDK, dentro do workspace (job ou notebook), com a identidade que roda o job: assim um service principal
    de teste é avaliado sem ninguém criar nem guardar segredo dele."""

    def __init__(self):
        from databricks.sdk import WorkspaceClient
        self.w = WorkspaceClient()

    def chamar(self, metodo, caminho, corpo=None):
        try:
            return True, self.w.api_client.do(metodo, caminho, body=corpo)
        except Exception as e:  # noqa: BLE001 - a sonda registra o erro como evidência
            return False, limpar(str(e) or type(e).__name__)


def sql(T, warehouse, consulta, espera=300):
    """Statement Execution API pelo transporte. Devolve (ok, erro, linhas como dicts)."""
    import time
    ok, r = T.chamar("POST", "/api/2.0/sql/statements",
                     {"warehouse_id": warehouse, "statement": consulta, "wait_timeout": "30s", "on_wait_timeout": "CONTINUE"})
    if not ok:
        if "free daily limit" in r or "could not be processed by the warehouse" in r:
            raise CotaEsgotada(r[:200])
        return False, r, []
    t0 = time.time()
    while (r.get("status") or {}).get("state") in ("PENDING", "RUNNING") and time.time() - t0 < espera:
        time.sleep(2)
        ok, r2 = T.chamar("GET", f"/api/2.0/sql/statements/{r['statement_id']}")
        r = r2 if ok else r
    st = r.get("status") or {}
    erro = limpar((st.get("error") or {}).get("message") or "")
    if "free daily limit" in erro:
        raise CotaEsgotada(erro[:200])
    cols = [c["name"] for c in ((r.get("manifest") or {}).get("schema") or {}).get("columns", [])]
    linhas = [dict(zip(cols, x)) for x in ((r.get("result") or {}).get("data_array") or [])]
    return st.get("state") == "SUCCEEDED", erro, linhas


def ident(nome):
    if not re.fullmatch(r"[A-Za-z0-9_-]+(\.[A-Za-z0-9_-]+){0,2}", nome or ""):
        raise ValueError(f"nome inválido: {nome!r} (use catalogo, catalogo.schema ou catalogo.schema.tabela)")
    return ".".join(f"`{p}`" for p in nome.split("."))


def tabelas_sistema():
    """{capacidade: tabelas de sistema} lidas do código do repositório; o job da prova recebe isso pronto."""
    return {c: tabelas_de(p) for c, p in SISTEMA.items()}


def detectar(T, destino, base=None, warehouse=None, limite_apps=None, tabelas=None, conta=None):
    """Testa as capacidades só com leitura. T: transporte (CLI ou SDK). Devolve (caps, evid, meta)."""
    caps, evid = {}, {}
    tabelas = tabelas or tabelas_sistema()

    def marca(c, estado, texto):
        caps[c], evid[c] = estado, limpar(texto)

    ok, me = T.chamar("GET", "/api/2.0/preview/scim/v2/Me")
    if not ok:
        raise RuntimeError(f"a identidade não respondeu: {me}")
    usuario = me.get("userName", "")
    admin = "admins" in [g.get("display") for g in me.get("groups", [])]

    # warehouse: o informado, ou o primeiro que a identidade enxerga (serverless primeiro)
    ok, r = T.chamar("GET", "/api/2.0/sql/warehouses")
    whs = (r or {}).get("warehouses", []) if ok else []
    if not warehouse and whs:
        warehouse = sorted(whs, key=lambda w: not w.get("enable_serverless_compute"))[0]["id"]

    # consultas de SQL em paralelo: cada uma só analisa (LIMIT 0) ou lê o information_schema
    cat, _, sch = destino.partition(".")
    lit = lambda s: s.replace("'", "''")  # noqa: E731
    consultas = {
        "_priv": f"""
SELECT 'catalogo' AS onde, privilege_type AS p FROM {ident(cat)}.information_schema.catalog_privileges
 WHERE catalog_name = '{lit(cat)}' AND (grantee = current_user() OR is_account_group_member(grantee))
UNION ALL SELECT 'dono_catalogo', CAST(catalog_owner = current_user() OR is_account_group_member(catalog_owner) AS STRING)
 FROM {ident(cat)}.information_schema.catalogs WHERE catalog_name = '{lit(cat)}'
UNION ALL SELECT 'schema', privilege_type FROM {ident(cat)}.information_schema.schema_privileges
 WHERE schema_name = '{lit(sch)}' AND (grantee = current_user() OR is_account_group_member(grantee))
UNION ALL SELECT 'dono_schema', CAST(schema_owner = current_user() OR is_account_group_member(schema_owner) AS STRING)
 FROM {ident(cat)}.information_schema.schemata WHERE schema_name = '{lit(sch)}'""",
        "_admin_metastore": "SELECT CAST(metastore_owner = current_user() OR is_account_group_member(metastore_owner) AS STRING) AS a "
                            "FROM system.information_schema.metastores",
        "information_schema": "SELECT 1 FROM system.information_schema.tables LIMIT 0",
        "linhagem": "SELECT 1 FROM system.access.table_lineage LIMIT 0",
    }
    if base:
        consultas["ler_base"] = f"SELECT * FROM {ident(base)} LIMIT 0"
    por_tabela = {t: f"SELECT 1 FROM {t} LIMIT 0" for ts in tabelas.values() for t in ts}
    todas = {**consultas, **por_tabela}
    if warehouse:
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
            res = dict(zip(todas, ex.map(lambda s: sql(T, warehouse, s), todas.values())))
    else:
        res = {k: (False, "nenhum SQL warehouse visível para esta identidade", []) for k in todas}

    ok_priv, erro_priv, linhas = res["_priv"]
    priv = {"catalogo": set(), "schema": set()}
    dono_cat = dono_sch = False
    for ln in linhas:
        if ln["onde"] in priv:
            priv[ln["onde"]].add(ln["p"])
        dono_cat |= ln["onde"] == "dono_catalogo" and ln["p"] == "true"
        dono_sch |= ln["onde"] == "dono_schema" and ln["p"] == "true"
    schema_existe = bool(sch) and any(ln["onde"] == "dono_schema" for ln in linhas)
    # quem não é dono não vê os próprios grants no information_schema (prova de 28/11): as permissões efetivas da API
    # do Unity Catalog, filtradas pela identidade, completam a leitura, com o que vem herdado do catálogo
    import urllib.parse
    for tipo, nome, alvo in (("catalog", cat, "catalogo"), ("schema", destino, "schema")):
        if tipo == "schema" and not sch:
            continue
        ok_e, r_e = T.chamar("GET", f"/api/2.1/unity-catalog/effective-permissions/{tipo}/{urllib.parse.quote(nome)}"
                                    f"?principal={urllib.parse.quote(usuario)}")
        if ok_e:
            schema_existe |= tipo == "schema"
            for pa in (r_e or {}).get("privilege_assignments", []):
                priv[alvo] |= {pv["privilege"].replace("_", " ") for pv in pa.get("privileges", [])}
    admin_ms = res["_admin_metastore"][0] and any(v == "true" for ln in res["_admin_metastore"][2] for v in ln.values())
    tudo = dono_cat or admin_ms
    pc = priv["catalogo"]
    ps = priv["schema"] | pc            # privilégio no catálogo vale para os schemas
    todos = "ALL PRIVILEGES" in ps

    def pode(p):
        return tudo or dono_sch or todos or p in ps

    if not ok_priv:
        for c in ("criar_tabela", "criar_funcao", "criar_mv", "conceder_catalogo"):
            marca(c, "nao", f"o information_schema de {cat} não respondeu: {erro_priv}")
    else:
        usa = tudo or "USE CATALOG" in pc or "ALL PRIVILEGES" in pc
        if schema_existe:
            base_ok = usa and (dono_sch or tudo or todos or "USE SCHEMA" in ps)
            onde = f"schema {destino}"
            for c, p in (("criar_tabela", "CREATE TABLE"), ("criar_funcao", "CREATE FUNCTION"), ("criar_mv", "CREATE MATERIALIZED VIEW")):
                marca(c, "sim" if base_ok and pode(p) else "nao",
                      f"{p} no {onde}: {'sim' if pode(p) else 'não'}; USE CATALOG/USE SCHEMA: {'sim' if base_ok else 'não'}"
                      + ("; dono" if dono_sch or dono_cat else ""))
        else:
            cria = tudo or (usa and ("CREATE SCHEMA" in pc or "ALL PRIVILEGES" in pc))
            texto = (f"schema {destino} não existe ou não é visível; " if sch else "") + \
                f"CREATE SCHEMA no catálogo {cat}: {'sim' if cria else 'não'} (quem cria o schema é dono dele)"
            for c in ("criar_tabela", "criar_funcao", "criar_mv"):
                marca(c, "sim" if cria else "nao", texto)
        concede = tudo or "MANAGE" in pc or "ALL PRIVILEGES" in pc
        marca("conceder_catalogo", "sim" if concede else "nao",
              "dono do catálogo" if dono_cat else "admin do metastore" if admin_ms else
              f"MANAGE no catálogo {cat}: {'sim' if concede else 'não'}")

    for c in ("information_schema", "linhagem", "ler_base"):
        if c in res:
            ok, erro, _ = res[c]
            marca(c, "sim" if ok else "nao", "SELECT … LIMIT 0 respondeu" if ok else erro)
    if not base:
        marca("ler_base", "nao_testado", "base não informada: passe --base <cat.schema.tabela>")
    for c, tabs in tabelas.items():
        neg = [t for t in tabs if not res[t][0]]
        marca(c, "nao" if neg else "sim",
              f"sem acesso a {len(neg)} de {len(tabs)}: {', '.join(neg)}" if neg else f"{len(tabs)} tabelas lidas por {SISTEMA[c]}/ responderam")
    marca("warehouse", "sim" if any(v[0] for v in res.values()) else "nao",
          f"warehouse {warehouse} usado nas consultas" if warehouse else "nenhum SQL warehouse visível")

    # recursos pela API: listar prova o acesso; criar só se prova criando (provável; veja provar)
    ok, r = T.chamar("GET", "/api/2.2/jobs/list?limit=1")
    marca("jobs", "provavel" if ok else "nao", "a API de jobs respondeu; criar job é o padrão para todo usuário" if ok else r)
    marca("serverless", "provavel" if ok else "nao_testado",
          "padrão da documentação: todo usuário usa o serverless dos jobs, salvo restrição do admin")
    ok, r = T.chamar("GET", "/api/2.0/pipelines?max_results=1")
    marca("pipelines", "provavel" if ok else "nao", "a API de pipelines respondeu" if ok else r)
    ok, r = T.chamar("GET", "/api/2.0/lakeview/dashboards?page_size=1")
    marca("databricks_sql", "provavel" if ok else "nao", "a API de painéis respondeu" if ok else r)
    ok, r = T.chamar("GET", "/api/2.0/genie/spaces?page_size=1")
    marca("genie", "provavel" if ok else "nao", "a API da Genie respondeu" if ok else r)

    ok, r = T.chamar("GET", "/api/2.0/apps")
    nomes_apps, vagas = [], None
    if not ok:
        marca("app_vaga", "nao", f"apps indisponíveis: {r}")
    else:
        nomes_apps = sorted(x.get("name", "") for x in (r or {}).get("apps", []))
        n = len(nomes_apps)
        if limite_apps is None:
            marca("app_vaga", "provavel", f"{n} apps visíveis; limite não informado (--limite-apps; Free Edition: 3)")
        else:
            vagas = limite_apps - n
            marca("app_vaga", "provavel" if vagas > 0 else "nao", f"{n} de {limite_apps} apps visíveis")
    ok, r = T.chamar("GET", "/api/2.0/postgres/projects")
    marca("lakebase", "provavel" if ok else "nao",
          f"{len((r or {}).get('projects', []))} projeto(s) Lakebase visíveis; criar projeto é o padrão para todo usuário" if ok else r)

    ok, r = T.chamar("GET", "/api/2.1/tag-policies")
    if not ok:
        marca("tags_governadas", "nao", f"a API de tags governadas não respondeu: {r}")
    else:
        proprias = [t for t in (r or {}).get("tag_policies", []) if not str(t.get("tag_key", "")).startswith(("class.", "system."))]
        marca("tags_governadas", "provavel" if admin else "nao_testado",
              f"{len(proprias)} tags governadas do workspace; "
              + ("admin do workspace cria por padrão" if admin else "ASSIGN só se prova atribuindo: peça a quem gerencia a tag"))

    ok, r = T.chamar("GET", "/api/2.0/preview/scim/v2/ServicePrincipals")
    sps = (r or {}).get("Resources", []) if ok else []
    com_papel = 0
    if conta:
        for s in sps:
            ok_r, rs = T.chamar("GET", "/api/2.0/preview/accounts/access-control/rule-sets?name="
                                f"accounts/{conta}/servicePrincipals/{s.get('applicationId')}/ruleSets/default&etag=")
            if ok_r and any(g.get("role") == "roles/servicePrincipal.user" and f"users/{usuario}" in g.get("principals", [])
                            for g in (rs or {}).get("grant_rules", [])):
                com_papel += 1
    if com_papel:
        marca("service_principal", "sim", f"{com_papel} de {len(sps)} service principals com você no papel de usuário")
    elif admin:
        marca("service_principal", "provavel", "você é admin do workspace: cria o service principal e se dá o papel")
    else:
        marca("service_principal", "nao" if conta else "nao_testado",
              "nenhum service principal com você no papel de usuário" if conta else
              "sem account_id: papel não lido (peça ao admin um service principal com você no papel de usuário)")

    return caps, evid, {"warehouse": warehouse, "apps": nomes_apps, "vagas_app": vagas}


def provar(T, destino, base=None, warehouse=None):
    """Prova criando: cria e apaga objetos de teste (prefixo _cenario_prova) no schema de destino e no workspace.
    Escreve: rode só com aprovação (gates G5 e G6 do spec). Devolve {capacidade: (estado, evidência)}."""
    cat, _, sch = destino.partition(".")
    if not sch:
        raise ValueError("provar precisa de --destino catalogo.schema (um schema seu)")
    d = ident(destino)
    out = {}

    def q(s):
        if not warehouse:
            return False, "nenhum SQL warehouse visível", []
        return sql(T, warehouse, s)

    origem = f"SELECT * FROM {ident(base)} LIMIT 10" if base else "SELECT 1 AS x"
    ok, e, _ = q(f"CREATE OR REPLACE TABLE {d}._cenario_prova AS {origem}")
    out["criar_tabela"] = ("sim", f"criou {destino}._cenario_prova" + (" a partir da base" if base else "")) if ok else ("nao", e)
    if ok:
        mv = (f"CREATE OR REPLACE VIEW {d}._cenario_prova_mv WITH METRICS LANGUAGE YAML AS $$\nversion: 1.1\n"
              f"source: {destino}._cenario_prova\nmeasures:\n  - name: linhas\n    expr: COUNT(1)\n$$")
        ok2, e2, _ = q(mv)
        ok3, e3, ln = q(f"SELECT MEASURE(linhas) AS n FROM {d}._cenario_prova_mv") if ok2 else (False, e2, [])
        out["_metric_view"] = ("sim", f"metric view criada e consultada ({ln[0]['n'] if ln else '?'} linhas)") if ok3 else ("nao", e3)
        q(f"DROP VIEW IF EXISTS {d}._cenario_prova_mv")
        q(f"DROP TABLE IF EXISTS {d}._cenario_prova")
    ok, e, _ = q(f"CREATE OR REPLACE FUNCTION {d}._cenario_prova_f(x INT) RETURNS INT RETURN x + 1")
    ok2, e2, ln = q(f"SELECT {d}._cenario_prova_f(1) AS y") if ok else (False, e, [])
    out["criar_funcao"] = ("sim", f"criou e chamou {destino}._cenario_prova_f (deu {ln[0]['y'] if ln else '?'})") if ok2 else ("nao", e2)
    q(f"DROP FUNCTION IF EXISTS {d}._cenario_prova_f")

    ok, r = T.chamar("POST", "/api/2.2/jobs/create", {"name": "_cenario_prova_job"})
    if ok:
        T.chamar("POST", "/api/2.2/jobs/delete", {"job_id": r["job_id"]})
    out["jobs"] = ("sim", "criou e apagou um job vazio") if ok else ("nao", r)
    # o pipeline pede uma biblioteca; o caminho não existe e não precisa existir, porque o pipeline nunca roda
    ok, r = T.chamar("POST", "/api/2.0/pipelines", {"name": "_cenario_prova_pipeline", "serverless": True, "catalog": cat,
                                                   "schema": sch, "development": True,
                                                   "libraries": [{"notebook": {"path": "/Workspace/Shared/_cenario_prova_inexistente"}}]})
    if ok:
        T.chamar("DELETE", f"/api/2.0/pipelines/{r['pipeline_id']}")
    out["pipelines"] = ("sim", "criou e apagou um pipeline serverless, sem rodar") if ok else ("nao", r)
    painel = {"display_name": "_cenario_prova_painel", "warehouse_id": warehouse,
              "serialized_dashboard": json.dumps({"pages": [{"name": "p", "displayName": "p", "pageType": "PAGE_TYPE_CANVAS"}]})}
    ok, r = T.chamar("POST", "/api/2.0/lakeview/dashboards", painel)
    if ok:
        T.chamar("DELETE", f"/api/2.0/lakeview/dashboards/{r['dashboard_id']}")
    out["databricks_sql"] = ("sim", "criou um painel AI/BI e o mandou para a lixeira") if ok else ("nao", r)
    return {c: (est, limpar(ev)) for c, (est, ev) in out.items()}


def conta_id(perfil):
    out = subprocess.run(["databricks", "auth", "describe", "--profile", perfil, "-o", "json"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    try:
        return json.loads(out.stdout)["details"]["configuration"]["account_id"]["value"]
    except (KeyError, TypeError, json.JSONDecodeError):
        return None


# ---------------------------------------------------------------------------------------------------- saída
def rel(destino_pasta, alvo):
    try:
        return os.path.relpath(RAIZ / alvo, destino_pasta).replace(os.sep, "/")
    except ValueError:                      # no Windows, não há caminho relativo entre C: e D:
        return (RAIZ / alvo).as_posix()


def markdown(caps, evid, meta, nivel, proximo, falta, blocos, pasta):
    hoje = datetime.date.today().strftime("%d/%m/%Y")
    lin = [
        f"# Cenário do workspace · {hoje}", "",
        "> Gerado por `governanca/cenario.py detectar` (só leitura, P43). Não edite: rode de novo depois de ganhar um acesso.",
        f"> Destino: `{meta['destino']}` · base: `{meta.get('base') or 'não informada'}` · warehouse: `{meta['warehouse']}`.", "",
        f"**Nível que cabe inteiro: {nivel}**" + (f" ({NOME_NIVEL[nivel]})" if nivel in NOME_NIVEL else "")
        + ". Os níveis: N0 só código, N1 plataforma, N2 apps.", "",
    ]
    if meta.get("nivel_max", "N2") != "N2":
        lin += [f"**Simulação:** a escolha foi limitada ao {meta['nivel_max']} (`--nivel-max`), mesmo onde o acesso permite "
                "mais. A coluna de notas diz o que caberia.", ""]
    if meta.get("sem_app"):
        lin += [f"**Decisão do dono:** sem app em {', '.join(f'`{b}`' for b in meta['sem_app'])} (`--sem-app`).", ""]
    if proximo:
        lin += [f"Para o {proximo}, falta:", ""] + [f"- {CAPACIDADES[c][1]}: peça a {CAPACIDADES[c][2]}." for c in falta] + [""]
    lin += ["## Por bloco", "",
            "| Bloco | Caminho escolhido | Nível | Modelo no repositório | Para o caminho completo, falta | Confirmar ao criar |",
            "|---|---|---|---|---|---|"]
    for b in blocos.values():
        modelo = b["modelo"] or "—"
        if modelo != "—" and not modelo.startswith(("a construir", "a adaptar")):
            caminho, _, opcoes = modelo.partition(" ")
            modelo = f"[`{caminho}`]({rel(pasta, caminho)})" + (f" `{opcoes}`" if opcoes else "")
        falta_b = ", ".join(f"`{c}`" for c in b["falta"]) or "nada"
        if b["falta"]:
            falta_b = f"{falta_b} ({b['completo']}, {b['nivel_completo']})"
        escolhido = b["escolhido"] or "**nenhum cabe**"
        if b["nota"]:
            escolhido += f" ({b['nota']})"
        lin.append(f"| {b['bloco']} | {escolhido} | {b['nivel'] or '—'} | {modelo} | {falta_b} | "
                   f"{', '.join(f'`{c}`' for c in b['confirmar']) or '—'} |")
    if meta.get("prova"):
        lin += ["", "## Prova criando (`provar`)", "",
                "Objetos de teste criados e apagados na hora, com a mesma identidade:", "",
                "| Prova | Resultado | Evidência |", "|---|---|---|"]
        for c, (est, ev) in meta["prova"].items():
            lin.append(f"| `{c.lstrip('_')}` | {ROTULO.get(est, est)} | {ev} |")
    lin += ["", "## Capacidades", "", "| Capacidade | Nível | Estado | Como foi testado | Se faltar, peça a |", "|---|---|---|---|---|"]
    for c, (n, oque, quem) in CAPACIDADES.items():
        lin.append(f"| `{c}`: {oque} | {n} | {ROTULO[caps.get(c, 'nao_testado')]} | {evid.get(c, '—')} | {quem} |")
    lin += ["", "## Como ler", "",
            "- **sim:** provado por leitura (`SELECT … LIMIT 0`, privilégio no `information_schema` ou papel lido).",
            "- **provável:** a API respondeu e a documentação diz que todo usuário pode; só se prova criando o objeto, no gate "
            "do spec (G5, G6 e G8).",
            "- **não testado:** o detector não tem como ler sem gravar; vale como não até alguém confirmar.",
            "- **não:** a leitura foi recusada ou o recurso não existe.",
            "- **O detector diz o que cabe; quem decide é o dono:** `--sem-app` registra um bloco sem app, e `--nivel-max` "
            "simula um nível mais baixo (tudo em código no N0) para subir depois.",
            "- **Subir de nível não refaz nada:** as regras nascem no catálogo de regras, e os schemas e os nomes das regras são os "
            "mesmos nos três níveis (P38, P43).", ""]
    return "\n".join(lin)


def aplicar_prova(caps, evid, prova):
    """Junta o resultado do provar às capacidades: o que foi criado de verdade passa a "sim" (ou "não")."""
    for c, (est, ev) in prova.items():
        if c in CAPACIDADES:
            caps[c], evid[c] = est, ev


def relatar(caps, evid, meta, saida=None, nivel_max="N2", sem_app=()):
    """Escolhe, imprime e, com saida, grava CENARIO.md e cenario.json."""
    meta.update({"nivel_max": nivel_max, "sem_app": sorted(sem_app or [])})
    nivel, proximo, falta, blocos = escolher(caps, meta.get("apps", []), meta.get("vagas_app"), nivel_max, meta["sem_app"])
    print(f"\nnível que cabe inteiro: {nivel}" + (f" · para o {proximo}, falta: {', '.join(falta)}" if proximo else ""))
    print(f"\n{'capacidade':<22}{'nível':<6}{'estado':<13}evidência")
    for c in CAPACIDADES:
        print(f"{c:<22}{CAPACIDADES[c][0]:<6}{ROTULO[caps.get(c, 'nao_testado')]:<13}{evid.get(c, '')[:110]}")
    print(f"\n{'bloco':<17}{'nível':<6}caminho escolhido · para o completo, falta")
    for bid, b in blocos.items():
        print(f"{bid:<17}{b['nivel'] or '—':<6}{b['escolhido'] or 'NENHUM CABE'}"
              + (f" ({b['nota']})" if b["nota"] else "") + (f" · falta: {', '.join(b['falta'])}" if b["falta"] else ""))
    if saida:
        pasta = (RAIZ / saida) if not os.path.isabs(saida) else pathlib.Path(saida)
        pasta.mkdir(parents=True, exist_ok=True)
        (pasta / "CENARIO.md").write_text(markdown(caps, evid, meta, nivel, proximo, falta, blocos, pasta), encoding="utf-8")
        (pasta / "cenario.json").write_text(json.dumps({
            "data": datetime.date.today().isoformat(),
            **{k: meta.get(k) for k in ("identidade", "destino", "base", "warehouse", "apps", "vagas_app", "nivel_max", "sem_app", "prova")},
            "nivel": nivel, "proximo": proximo, "falta_para_o_proximo": falta,
            "capacidades": {c: {"nivel": CAPACIDADES[c][0], "estado": caps.get(c, "nao_testado"), "evidencia": evid.get(c, "")}
                            for c in CAPACIDADES},
            "blocos": blocos}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"\ngravado: {pasta.relative_to(RAIZ) if pasta.is_relative_to(RAIZ) else pasta}/CENARIO.md e cenario.json")
    return nivel


def cmd_detectar(a, provando=False):
    T = TransporteCLI(a.perfil)
    try:
        caps, evid, meta = detectar(T, a.destino, a.base, a.warehouse, a.limite_apps, conta=conta_id(a.perfil))
        if provando:
            meta["prova"] = provar(T, a.destino, a.base, meta["warehouse"])
            aplicar_prova(caps, evid, meta["prova"])
    except CotaEsgotada as e:
        sys.exit(f"warehouse indisponível (cota diária do Free Edition): {e}")
    except (ValueError, RuntimeError) as e:
        sys.exit(str(e))
    meta.update({"destino": a.destino, "base": a.base})
    relatar(caps, evid, meta, a.saida, a.nivel_max, a.sem_app)


def sql_dos_caminhos_n0():
    """Gera, sem rede, o SQL do N0 da conformidade e da sustentação (os geradores em modo N0)."""
    import importlib
    out = []
    for nome, mod in (("conformidade", "conformidade.gerar_conformidade"), ("sustentacao", "sustentacao.gerar_sustentacao")):
        sys.path.insert(0, str(RAIZ))
        sys.path.insert(0, str(RAIZ / nome))
        m = importlib.import_module(mod)
        nivel = m.NIVEL
        m.NIVEL = "N0"
        try:
            partes = [v[3] for v in m.visoes()]
            if nome == "sustentacao":
                partes += [m.ddl_api(n, c) for n, c in m.API_TABELAS]
        finally:
            m.NIVEL = nivel
        out.append((nome, "\n".join(partes)))
    return out


def cmd_reescrever(a):
    """Refaz CENARIO.md e cenario.json a partir do cenario.json gravado, sem sondar de novo (ex.: depois de mudar os
    blocos ou os caminhos). As capacidades e as evidências ficam as da sondagem original."""
    pasta = RAIZ / a.pasta
    d = json.loads((pasta / "cenario.json").read_text(encoding="utf-8"))
    caps = {c: v["estado"] for c, v in d["capacidades"].items()}
    evid = {c: v["evidencia"] for c, v in d["capacidades"].items()}
    meta = {k: d.get(k) for k in ("identidade", "destino", "base", "warehouse", "apps", "vagas_app", "prova")}
    meta["apps"] = meta["apps"] or []
    if meta.get("prova"):
        meta["prova"] = {c: tuple(v) for c, v in meta["prova"].items()}
    relatar(caps, evid, meta, a.pasta, d.get("nivel_max") or "N2", d.get("sem_app") or [])


# ---------------------------------------------------------------------------------------------------- testes sem rede
def cmd_testar(_=None):
    falhas = []

    def check(nome, cond, det=""):
        print(f"{'ok ' if cond else 'FALHA'} {nome}" + (f": {det}" if det and not cond else ""))
        if not cond:
            falhas.append(nome)

    usados = {r for _, cs in BLOCOS.values() for _, reqs, _ in cs for r in reqs}
    check("todo requisito é uma capacidade", usados <= set(CAPACIDADES), str(usados - set(CAPACIDADES)))
    check("toda capacidade é usada por algum bloco", set(CAPACIDADES) <= usados, str(set(CAPACIDADES) - usados))
    ausentes = [m for _, cs in BLOCOS.values() for _, _, m in cs
                if not m.startswith(("a construir", "a adaptar")) and not (RAIZ / m.split(" ")[0]).exists()]
    check("todo modelo citado existe no repositório", not ausentes, str(ausentes))
    fora = [b for b, (_, cs) in BLOCOS.items()
            if any(NIVEIS.index(nivel_de(cs[i][1])) < NIVEIS.index(nivel_de(cs[i + 1][1])) for i in range(len(cs) - 1))]
    check("caminhos do mais completo para o mais simples", not fora, str(fora))
    for c, pasta in SISTEMA.items():
        check(f"{c}: tabelas de sistema achadas em {pasta}/", bool(tabelas_de(pasta)))

    for nome, sql_n0 in sql_dos_caminhos_n0():
        achadas = sorted(set(re.findall(r"\bsystem\.(?!information_schema\.)[a-z_]+\.[a-z_]+|\bpos_venda\.finops\.[a-z_]+",
                                        re.sub(r"'(?:[^']|'')*'", "''", sql_n0))))
        check(f"N0 de {nome}: sem tabela de sistema nem FinOps (fora dos comentários)", not achadas, str(achadas))
    for arq, opcao in (("governanca/modelo_dados.py", "--linhagem"), ("governanca/aplicar_semantica.py", "--nivel")):
        check(f"{arq} aceita {opcao}", opcao in (RAIZ / arq).read_text(encoding="utf-8"))

    def acesso(*niveis, **extra):
        caps = {c: ("sim" if v[0] in niveis else "nao") for c, v in CAPACIDADES.items()}
        caps.update(extra)
        return caps

    nivel, proximo, _, bl = escolher(acesso("N0", "N1", "N2"))
    check("tudo: nível N2", nivel == "N2" and proximo is None, nivel)
    check("tudo: todo bloco no caminho completo", all(b["escolhido"] == b["completo"] for b in bl.values()))

    nivel, proximo, falta, bl = escolher(acesso("N0", "N1"))
    check("N1: nível N1, falta só o N2", nivel == "N1" and proximo == "N2" and all(CAPACIDADES[c][0] == "N2" for c in falta), nivel)
    check("N1: qualidade na trilha A", bl["qualidade"]["escolhido"].startswith("Trilha A"), bl["qualidade"]["escolhido"])
    check("N1: FinOps completo", bl["finops"]["escolhido"] is not None)
    check("N1: prontidão pela conformidade", bl["prontidao"]["escolhido"].startswith("Conformidade"), bl["prontidao"]["escolhido"])

    nivel, proximo, falta, bl = escolher(acesso("N0"))
    check("N0: nível N0", nivel == "N0" and proximo == "N1", nivel)
    check("N0: medalhão completo sem app nem admin", bl["medalhao"]["escolhido"] == bl["medalhao"]["completo"])
    check("N0: qualidade na trilha A", bl["qualidade"]["escolhido"].startswith("Trilha A"))
    check("N0: tags simples", bl["semantica"]["escolhido"].startswith("Metric views e tags simples"), bl["semantica"]["escolhido"])
    check("N0: sustentação pela API de jobs", bl["sustentacao"]["escolhido"].startswith("Tempos pela API de jobs"))
    check("N0: sem FinOps, com o que falta", bl["finops"]["escolhido"] is None and bl["finops"]["falta"] == ["sistema_finops"],
          str(bl["finops"]))
    check("N0: jobs com o seu usuário", bl["execucao"]["escolhido"] == "Jobs como o seu usuário")

    nivel, _, _, bl = escolher(acesso("N0", criar_mv="nao"))
    check("sem CREATE MATERIALIZED VIEW: medalhão por notebooks SQL", bl["medalhao"]["escolhido"] == "Job de notebooks SQL"
          and nivel == "abaixo do N0", bl["medalhao"]["escolhido"])

    _, _, _, bl = escolher(acesso("N0", "N1", "N2", app_vaga="provavel", jobs="provavel"))
    check("provável conta como disponível e vai para 'confirmar'", bl["qualidade"]["escolhido"].startswith("Trilha B")
          and set(bl["qualidade"]["confirmar"]) == {"app_vaga", "jobs"}, str(bl["qualidade"]["confirmar"]))

    _, _, _, bl = escolher(acesso("N0", "N1", "N2"), apps=[], vagas=1)
    check("uma vaga e nenhum app: a vaga fica com a qualidade", bl["qualidade"]["escolhido"].startswith("Trilha B")
          and bl["avaliacao_genie"]["escolhido"].startswith("genie-agent-scanner")
          and bl["prontidao"]["escolhido"].startswith("Conformidade") and "sem vaga" in bl["prontidao"]["nota"],
          f"{bl['avaliacao_genie']['escolhido']} / {bl['prontidao']['escolhido']}")
    _, _, _, bl = escolher(acesso("N0", "N1", "N2"), apps=["dqx-studio", "genie-ontology-readiness"], vagas=1)
    check("app instalado não ocupa vaga; a última vaga vai para o Workbench",
          "instalado" in bl["qualidade"]["nota"] and "instalado" in bl["prontidao"]["nota"]
          and bl["avaliacao_genie"]["nota"] == "ocupa uma vaga de app; sobram 0", str(bl["avaliacao_genie"]))
    _, _, _, bl = escolher(acesso("N0", "N1", "N2"), apps=["dqx-studio", "genie-ontology-readiness"], vagas=1,
                           sem_app=("avaliacao_genie",))
    check("decisão do dono: sem app na avaliação, pelo scanner", bl["avaliacao_genie"]["escolhido"].startswith("genie-agent-scanner")
          and "decisão do dono" in bl["avaliacao_genie"]["nota"], str(bl["avaliacao_genie"]))
    nivel, _, _, bl = escolher(acesso("N0", "N1", "N2"), nivel_max="N0")
    check("simular N0 com acesso N2: tudo em código, e o nível real continua N2",
          nivel == "N2" and bl["qualidade"]["escolhido"].startswith("Trilha A")
          and bl["finops"]["escolhido"] is None and "limitado ao N0" in bl["qualidade"]["nota"]
          and all(b["nivel"] in (None, "N0") for b in bl.values()), str({k: b["nivel"] for k, b in bl.items()}))
    _, _, _, bl = escolher(acesso("N0", "N1", "N2"), apps=["dqx-studio", "genie-ontology-readiness"], vagas=0)
    check("sem vaga, só os apps instalados ficam", bl["qualidade"]["escolhido"].startswith("Trilha B")
          and bl["avaliacao_genie"]["escolhido"].startswith("genie-agent-scanner"), bl["avaliacao_genie"]["escolhido"])
    sem_app = [b for b, (_, cs) in BLOCOS.items() if not any("app_vaga" in c[1] for c in cs) and bl[b]["nota"]]
    check("bloco sem caminho de app não ganha nota de vaga", not sem_app, str(sem_app))

    # o que a primeira prova com o service principal sem grants mostrou (28/11)
    sem_dados = {c: "nao" for c in CAPACIDADES} | {"jobs": "sim", "serverless": "sim", "warehouse": "sim", "databricks_sql": "sim",
                                                  "genie": "provavel", "information_schema": "sim", "app_vaga": "provavel",
                                                  "lakebase": "provavel"}
    _, _, _, bl = escolher(sem_dados, apps=["dqx-studio", "genie-ontology-readiness"], vagas=1)
    errados = [b for b in ("genie", "paineis", "sustentacao", "avaliacao_genie", "prontidao", "qualidade")
               if bl[b]["escolhido"] and "app_vaga" not in bl[b]["falta"] and b != "avaliacao_genie"]
    check("sem schema próprio: Genie, painéis e sustentação não cabem", not errados, str(errados))
    check("sem conceder no catálogo: nenhum caminho de app, nem com o app instalado",
          not any(b["escolhido"] and b["nivel"] == "N2" for b in bl.values()), str({k: b["escolhido"] for k, b in bl.items()}))
    check("sem schema próprio, a avaliação da Genie ainda cabe pelo scanner",
          bl["avaliacao_genie"]["escolhido"].startswith("genie-agent-scanner"), bl["avaliacao_genie"]["escolhido"])

    nivel, _, _, bl = escolher({c: "nao" for c in CAPACIDADES} | {"ler_base": "sim"})
    check("só leitura: medalhão não cabe e diz o que falta", bl["medalhao"]["escolhido"] is None
          and "criar_tabela" in bl["medalhao"]["falta"] and nivel == "abaixo do N0")

    check("a saída tira e-mail, host e identificador", "@" not in limpar("User a.b@empresa.com.br at https://dbc-1.cloud.databricks.com/x")
          and "databricks.com" not in limpar("https://dbc-1.cloud.databricks.com/x")
          and limpar("principal 0a1b2c3d-1111-2222-3333-444455556666 sem acesso") == "principal <id> sem acesso")

    caps, evid = {"jobs": "provavel", "pipelines": "provavel"}, {}
    aplicar_prova(caps, evid, {"jobs": ("sim", "criou"), "pipelines": ("nao", "negado"), "_metric_view": ("sim", "ok")})
    check("provar troca provável por sim ou não e ignora prova interna", caps == {"jobs": "sim", "pipelines": "nao"}, str(caps))

    print(f"\n{'todos os testes passaram' if not falhas else f'{len(falhas)} falha(s)'}")
    sys.exit(1 if falhas else 0)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Detector de cenário (P43), só leitura.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("testar")
    d = sub.add_parser("detectar")
    d.add_argument("--perfil", required=True, help="perfil do Databricks CLI")
    d.add_argument("--destino", required=True, help="catálogo de destino, ou catálogo.schema")
    d.add_argument("--base", help="tabela da base bruta (cat.schema.tabela)")
    d.add_argument("--warehouse", help="id do SQL warehouse (padrão: o primeiro visível, serverless primeiro)")
    d.add_argument("--limite-apps", type=int, help="limite de apps do workspace (Free Edition: 3)")
    d.add_argument("--saida", help="pasta onde gravar CENARIO.md e cenario.json (ex.: specs/<nome>)")
    d.add_argument("--nivel-max", choices=NIVEIS, default="N2",
                   help="simula um nível mais baixo do que o acesso permite (N0: tudo em código, para subir depois)")
    d.add_argument("--sem-app", action="append", choices=sorted(APPS),
                   help="bloco em que o dono decidiu não usar app (repita para mais de um)")
    pr = sub.add_parser("provar", parents=[], help="detectar + criar e apagar objetos de teste no schema de destino (escreve)")
    for acao in d._actions[1:]:
        pr._add_action(acao)
    rs = sub.add_parser("reescrever", help="refaz CENARIO.md a partir do cenario.json gravado, sem sondar")
    rs.add_argument("pasta", help="pasta com o cenario.json (ex.: governanca/cenario)")
    a = ap.parse_args()
    {"testar": cmd_testar, "detectar": cmd_detectar, "provar": lambda x: cmd_detectar(x, provando=True),
     "reescrever": cmd_reescrever}[a.cmd](a)

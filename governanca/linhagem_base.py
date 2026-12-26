"""Linhagem da base escolhida e o que já existe a partir dela, antes de construir (G0, SPEC § 14, P45).

Quando o dono aponta uma base, o framework não presume terreno vazio. Ele segue a linhagem da base para baixo, pela API
do Unity Catalog (sem warehouse, N0), e mostra o que a empresa já construiu a partir dela: tabelas e views, fatos,
dimensões e pontes, metric views, painéis, apps, jobs, pipelines e espaços Genie. Se já existem fatos ou dimensões, o
dono escolhe (D-007, G0); o agente nunca escolhe por ele (R9):

  A · avaliar o que existe (assessment): cada fato e dimensão contra as práticas do framework, com o que melhorar e o
      que o processo acrescentaria;
  B · gerar tudo novo e comparar: o framework constrói o seu modelo em schemas próprios e compara com o existente
      (estrutura, chaves, totais, métricas e Genie);
  C · seguir do zero sem olhar o existente, com o motivo registrado.

Comandos:
  verificar <catalogo.schema.tabela>... --saida specs/<apelido> [--profundidade 6] [--ensaio]
      API de linhagem (para baixo, em níveis) + Unity Catalog (chaves) + Genie (tabelas de cada espaço) ->
      LINHAGEM.md e linhagem.json, com as opções quando há fato ou dimensão.
  avaliar --saida specs/<apelido> [--schema catalogo.schema]
      só API: descrição, colunas descritas, PK, RELY, FKs, tags obrigatórias, dado pessoal, histórico (SCD2), metric
      view, processo agendado e certificação de cada fato e dimensão achado -> ASSESSMENT.md e assessment.json.
  comparar --saida specs/<apelido> --novo catalogo.schema [--existente catalogo.schema] [--executar]
           [--dia coluna_do_existente:coluna_do_novo]
      pares existente x novo pelo papel e pelas colunas; diferenças de colunas, tipos, PK e FK (API) e o SQL de
      paridade (linhas, chaves distintas, somas monetárias), que roda no warehouse com --executar -> COMPARACAO.md.
      Fato com data no grão (snapshot) compara por dia: saldo é semiaditivo e não se soma entre datas (P07, N41).
      Quando o dia da foto não tem o mesmo nome nos dois lados, o par fica pendente até o dono dizer as colunas com
      --dia (não se adivinha pela primeira coluna de data).
      Cada número diferente recebe uma classe (classes_diferenca.py). O código só sugere as que bloqueiam; o dono explica
      em <saida>/diferencas.yml: {"<tabela nova>:<campo>": {classe, motivo, aprovado_por}}.
  testar
      sem rede: linhagem em níveis com ciclo, papéis, Genie, apelidos, opções, assessment e pares.

Segurança: só metadados (nomes, tipos, chaves, tags e descrições); nenhuma linha de dado sai do Databricks, e o
`--executar` só devolve contagens e somas. Nome real não vai para o Git (R10): a base precisa estar no mapa local
(specs/.local/origens.yml); os ativos achados ganham apelido (`<apelido>_fato_1`...) num mapa local próprio
(specs/.local/ativos_<apelido>.yml), que `apelidos.py verificar` também lê. `--ensaio` mantém os nomes e só vale para o
domínio sintético deste projeto (pos_venda).
"""
import concurrent.futures as cf
import datetime
import json
import pathlib
import re
import subprocess
import sys
import time

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(AQUI))
import apelidos  # noqa: E402
import classes_diferenca as K  # noqa: E402
from sql_util import PERFIL  # noqa: E402

PROFUNDIDADE = 6
FATO = re.compile(r"^(fact|fato|fct|ft|f)_", re.I)
DIM = re.compile(r"^(dim|dimensao|dm|d)_", re.I)
PONTE = re.compile(r"^(bridge|ponte|brg)_", re.I)
# colunas técnicas de versão (SCD2); a vigência de negócio (data_inicio_vigencia da apólice) não conta
VIGENCIA = re.compile(r"(vigente_(de|ate)|valid[oa]_(de|ate)|valid_(from|to)|__start_at|__end_at|effective_(from|to)|"
                      r"is_current|versao_atual|registro_atual|^atual$)", re.I)
IRMA_VERSAO = ("_versao", "_hist", "_historico", "_scd2")      # tipo 7: a dimensão de hoje e a irmã com as versões
PESSOAL = re.compile(r"(cpf|cnpj|^rg$|_rg$|rg_|nome|e_?mail|telefone|celular|fone|endereco|logradouro|cep|bairro|"
                     r"nascimento|documento|passaporte|conta_corrente|agencia)", re.I)   # o mesmo de descobrir_base.py
NAO_PESSOAL = re.compile(r"((produto|cobertura|ponto_venda|plano|ramo|canal|filial|sucursal|campanha|regiao|municipio|"
                         r"cidade|banco|forma_pagamento)(_principal)?_nome|nome_(produto|cobertura|plano|ramo|canal|"
                         r"filial|sucursal|campanha|regiao|municipio|cidade|banco)|_valido$|_ausente$|_invalido$|"
                         r"nome_mes|nome_dia)", re.I)
MONETARIA = re.compile(r"(valor|vlr|^vl_|saldo|preco|premio|juros|multa|desconto|total|montante|amount|pago|tarifa)", re.I)
DATA_GRAO = re.compile(r"(^|_)(data|dt|date|dia)(_|$)", re.I)   # coluna de data que pode ser o dia da foto
SALDO = re.compile(r"(saldo|pendente|em_aberto)", re.I)          # medida de posição: semiaditiva entre datas
TABELA_FISICA = {"MANAGED", "EXTERNAL", "TABLE", "STREAMING_TABLE", "MATERIALIZED_VIEW"}
ENTIDADES = {"jobInfos": ("jobs", "job_id"), "pipelineInfos": ("pipelines", "pipeline_id"),
             "notebookInfos": ("notebooks", "notebook_id"), "dashboardV3Infos": ("paineis", "dashboard_id"),
             "dashboardInfos": ("paineis", "dashboard_id"), "appInfos": ("apps", "app_name")}
TAGS_TABELA = None   # lidas de governanca/tags_obrigatorias.yml (P44) na primeira avaliação


# ------------------------------------------------------------------------------------------- API
def get_api(caminho, corpo=None, tentativas=7):
    """GET com o perfil do projeto; espera e tenta de novo quando a taxa é limitada (L110)."""
    cmd = ["databricks", "api", "get", caminho, "--profile", PERFIL] + (["--json", json.dumps(corpo)] if corpo else [])
    for i in range(tentativas):
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
        except subprocess.TimeoutExpired:
            time.sleep(3 * 2 ** i)
            continue
        if r.returncode == 0:
            return json.loads(r.stdout or "{}")
        if "does not exist" in r.stderr or "not found" in r.stderr.lower():
            return {}
        if "Rate limit" in r.stderr or "429" in r.stderr or "TEMPORARILY_UNAVAILABLE" in r.stderr:
            time.sleep(3 * 2 ** i)
            continue
        raise SystemExit(f"{caminho}: {r.stderr.strip()[:200]}")
    raise SystemExit(f"{caminho}: sem resposta depois de {tentativas} tentativas")


def ler_linhagem(tabela):
    return get_api("/api/2.0/lineage-tracking/table-lineage", {"table_name": tabela, "include_entity_lineage": True})


def ler_tabela(tabela):
    return get_api(f"/api/2.1/unity-catalog/tables/{tabela}")


def ler_tags(tipo, nome):
    out, token = {}, ""
    while True:
        d = get_api(f"/api/2.1/unity-catalog/entity-tag-assignments/{tipo}/{nome}/tags" + (f"?page_token={token}" if token else ""))
        out.update({x["tag_key"]: x.get("tag_value") or "" for x in d.get("tag_assignments", [])})
        token = d.get("next_page_token")
        if not token:
            return out


def ler_genie():
    """[(id, título, tabelas, perguntas de avaliação, exemplos de SQL, instruções)] de todo espaço que a identidade vê."""
    espacos, token = [], ""
    while True:
        d = get_api("/api/2.0/genie/spaces" + (f"?page_token={token}" if token else ""))
        espacos += d.get("spaces", [])
        token = d.get("next_page_token")
        if not token:
            break
    out = []
    for e in espacos:
        g = get_api(f"/api/2.0/genie/spaces/{e['space_id']}?include_serialized_space=true")
        try:
            s = json.loads(g.get("serialized_space") or "{}")
        except json.JSONDecodeError:
            s = {}
        ds = s.get("data_sources") or {}
        ins = s.get("instructions") or {}
        out.append({"id": e["space_id"], "titulo": e.get("title", ""),
                    "tabelas": sorted({t.get("identifier", "") for v in ds.values() for t in (v or []) if t.get("identifier")}),
                    "avaliacao": len((s.get("benchmarks") or {}).get("questions", [])),
                    "exemplos": len(ins.get("example_question_sqls", [])), "instrucoes": len(ins.get("text_instructions", []))})
    return out


# ------------------------------------------------------------------------------------------- verificar
def descendentes(fontes, ler, profundidade=PROFUNDIDADE):
    """Linhagem para baixo, nível a nível, sem repetir nó (a linhagem pode ter ciclo: uma tabela que se lê e se grava).
    `ler(tabela)` devolve a resposta da API de linhagem. Devolve os nós e as entidades (job, pipeline, notebook, painel,
    app) ligadas a cada nó."""
    nos = {f: {"nivel": 0, "tipo": "", "pais": []} for f in fontes}
    entidades = {}
    fronteira = list(fontes)
    for nivel in range(1, profundidade + 1):
        if not fronteira:
            break
        with cf.ThreadPoolExecutor(max_workers=3) as ex:      # a API limita a taxa (L110)
            respostas = list(ex.map(ler, fronteira))
        prox = []
        for pai, d in zip(fronteira, respostas):
            for u in (d or {}).get("downstreams", []) or []:
                ti = u.get("tableInfo") or {}
                nome = ".".join(ti[k] for k in ("catalog_name", "schema_name", "name")) if ti.get("name") else None
                alvo = nome or pai
                for chave, (grupo, campo) in ENTIDADES.items():
                    for info in u.get(chave) or []:
                        eid = str(info.get(campo) or info.get("name") or "")
                        if eid:
                            entidades.setdefault(grupo, {}).setdefault(eid, set()).add(alvo)
                if not nome or nome == pai:
                    continue
                if nome not in nos:
                    nos[nome] = {"nivel": nivel, "tipo": ti.get("table_type", ""), "pais": [pai]}
                    prox.append(nome)
                elif pai not in nos[nome]["pais"] and nos[nome]["nivel"] > 0:
                    nos[nome]["pais"].append(pai)
        fronteira = prox
    return nos, {g: {k: sorted(v) for k, v in d.items()} for g, d in entidades.items()}


def restricoes(t):
    """PK, RELY e FKs de uma resposta de `tables get`."""
    pk, rely, fks = [], False, []
    for r in t.get("table_constraints") or []:
        if "primary_key_constraint" in r:
            pk = list(r["primary_key_constraint"].get("child_columns", []))
            rely = bool(r["primary_key_constraint"].get("rely"))
        if "foreign_key_constraint" in r:
            f = r["foreign_key_constraint"]
            fks.append({"colunas": f.get("child_columns", []), "referencia": f.get("parent_table", "")})
    return {"pk": pk, "rely": rely, "fks": fks}


def classificar(nos, chaves):
    """Papel de cada nó: fato, dimensão, ponte, metric view, view ou tabela. Selo [UC] quando as chaves declaradas
    confirmam; [hipótese] quando só o nome indica (P42, SPEC § 13)."""
    referenciadas = {f["referencia"] for c in chaves.values() for f in c["fks"]}
    for nome, n in nos.items():
        curto = nome.split(".")[-1]
        c = chaves.get(nome, {"pk": [], "fks": []})
        if n["tipo"] == "METRIC_VIEW":
            papel, selo = "metric_view", "[UC]"
        elif PONTE.match(curto):
            papel, selo = "ponte", "[UC]" if len(c["fks"]) >= 2 else "[hipótese]"
        elif FATO.match(curto) or len(c["fks"]) >= 2:
            papel, selo = "fato", "[UC]" if c["fks"] else "[hipótese]"
        elif DIM.match(curto) or (nome in referenciadas and c["pk"]):
            papel, selo = "dimensao", "[UC]" if nome in referenciadas or c["pk"] else "[hipótese]"
        elif "VIEW" in (n["tipo"] or ""):
            papel, selo = "view", "[UC]"
        else:
            papel, selo = "tabela", "[UC]"
        n["papel"], n["selo"] = ("fonte", "[UC]") if n["nivel"] == 0 else (papel, selo)
        n["pk"], n["fks"] = c.get("pk", []), len(c.get("fks", []))
    return nos


MODELO = ("fato", "dimensao", "ponte")


def opcoes(resumo):
    """As opções do G0 quando já há modelo a partir da base; o agente mostra e o dono escolhe (R9)."""
    if not any(resumo.get(p) for p in MODELO):
        return []
    return [
        {"id": "A", "nome": "Avaliar o que existe (assessment)",
         "faz": "compara cada fato e dimensão com as práticas do framework e lista o que melhorar, sem construir nada",
         "comando": "python3 governanca/linhagem_base.py avaliar --saida <pasta>",
         "custo": "só API; nenhum objeto novo"},
        {"id": "B", "nome": "Gerar tudo novo e comparar",
         "faz": "o framework constrói o modelo dele em schemas próprios (E1 a E6) e compara com o existente: estrutura, "
                "chaves, totais, métricas e Genie",
         "comando": "depois do E3: python3 governanca/linhagem_base.py comparar --saida <pasta> --novo <catalogo.schema> --executar",
         "custo": "o caminho inteiro do spec, mais a comparação no warehouse"},
        {"id": "C", "nome": "Seguir do zero, sem olhar o existente",
         "faz": "constrói o modelo do framework e não compara; registre em D-007 por que o existente não serve de régua",
         "comando": "seguir o spec a partir do G0", "custo": "o caminho inteiro do spec"},
    ]


def apelidar(nos, genie, entidades, apelido):
    """{real: apelido} de cada ativo achado, pelo papel (`<apelido>_fato_1`), para o relatório não levar nome real."""
    mapa, cont = {}, {}
    for nome in sorted(nos, key=lambda x: (nos[x]["nivel"], x)):
        if nos[nome]["nivel"] == 0:
            continue
        p = nos[nome]["papel"]
        cont[p] = cont.get(p, 0) + 1
        mapa[nome] = f"{apelido}_{p}_{cont[p]}"
    for i, g in enumerate(genie, 1):
        mapa[g["titulo"]] = f"{apelido}_genie_{i}"
    for i, eid in enumerate(sorted(e for e in entidades.get("apps", {}) if len(e) >= 4), 1):
        mapa[eid] = f"{apelido}_app_{i}"          # nome de app pode dizer o sistema; ID de painel e de job não
    return mapa


def relatorio_linhagem(dados):
    r = dados["resumo"]
    l = [f"# Linhagem da base e o que já existe a partir dela\n",
         f"> Gerado por `governanca/linhagem_base.py verificar` em {dados['gerado_em']}, pela API do Unity Catalog "
         f"(até {dados['profundidade']} níveis), sem warehouse e sem linha de dado. Papel com selo [UC] vem das chaves "
         "declaradas; [hipótese], só do nome. A linhagem só mostra o que o Unity Catalog registrou: ativo que ninguém "
         "leu nem escreveu no período que ele guarda, ou que copia a base por fora do Databricks, não aparece.\n",
         "## Fontes\n", *[f"- `{f}`" for f in dados["fontes"]], "",
         "## O que já existe\n", "| Papel | Quantos |", "|---|---|"]
    rotulos = {"fato": "fatos", "dimensao": "dimensões", "ponte": "pontes", "metric_view": "metric views", "view": "views",
               "tabela": "outras tabelas"}
    l += [f"| {rotulos[p]} | {r.get(p, 0)} |" for p in rotulos]
    l += [f"| espaços Genie que usam algum desses ativos | {len(dados['genie'])} |",
          *[f"| {g} | {len(v)} |" for g, v in sorted(dados["entidades"].items())], ""]
    modelo = [(n, x) for n, x in dados["nos"].items() if x["papel"] in MODELO + ("metric_view",)]
    if modelo:
        l += ["## Modelo dimensional achado\n", "| Ativo | Papel | Selo | Nível | PK | FKs | Vem de |", "|---|---|---|---|---|---|---|"]
        for n, x in sorted(modelo, key=lambda i: (i[1]["papel"], i[0])):
            l.append(f"| `{n}` | {rotulos[x['papel']]} | {x['selo']} | {x['nivel']} | {', '.join(x['pk']) or '—'} | "
                     f"{x['fks']} | {', '.join(f'`{p}`' for p in x['pais'][:3])}{' …' if len(x['pais']) > 3 else ''} |")
        l.append("")
    if dados["genie"]:
        l += ["## Espaços Genie\n", "| Espaço | Ativos da linhagem | Perguntas de avaliação | Exemplos de SQL |", "|---|---|---|---|"]
        l += [f"| {g['titulo']} | {len(g['ativos'])} | {g['avaliacao']} | {g['exemplos']} |" for g in dados["genie"]]
        l.append("")
    l.append("## Decisão do dono (D-007, G0)\n")
    if dados["opcoes"]:
        l.append("Já existe modelo dimensional a partir desta base. O agente não escolhe: o dono decide entre\n")
        for o in dados["opcoes"]:
            l += [f"- **{o['id']} · {o['nome']}:** {o['faz']}.", f"  - Como: `{o['comando']}`", f"  - Custo: {o['custo']}."]
    else:
        l.append("Nenhum fato, dimensão ou ponte nasce desta base hoje: o caminho é construir do zero (spec, E1 em diante).")
    return "\n".join(l) + "\n"


def cmd_verificar(fontes, saida, profundidade, ensaio, ler=None, ler_tab=None, genie=None, agora=None):
    for t in fontes:
        if not re.fullmatch(r"[A-Za-z0-9_]+\.[A-Za-z0-9_]+\.[A-Za-z0-9_]+", t):
            sys.exit(f"tabela inválida: {t} (use catalogo.schema.tabela)")
    mapa = apelidos.carregar_mapa()
    apelido = next((a for a, reais in mapa.items() if any(r.lower() == f.lower() for f in fontes for r in reais)), None)
    if not apelido and not ensaio:
        sys.exit("R10: registre a base em specs/.local/origens.yml (apelido -> tabela) antes de verificar, para o relatório "
                 "sair com apelidos; --ensaio só vale para o domínio sintético deste projeto.")
    nos, entidades = descendentes(fontes, ler or ler_linhagem, profundidade)
    fisicas = [n for n, x in nos.items() if x["nivel"] > 0 and (x["tipo"] or "") in TABELA_FISICA]
    with cf.ThreadPoolExecutor(max_workers=3) as ex:
        chaves = dict(zip(fisicas, (restricoes(t) for t in ex.map(ler_tab or ler_tabela, fisicas))))
    classificar(nos, chaves)
    nomes = set(nos)
    espacos = []
    for g in (genie if genie is not None else ler_genie()):
        ativos = sorted(set(g["tabelas"]) & nomes)
        if ativos:
            espacos.append(dict(g, ativos=ativos))
    resumo = {}
    for x in nos.values():
        if x["nivel"] > 0:
            resumo[x["papel"]] = resumo.get(x["papel"], 0) + 1
    dados = {"gerado_em": agora or datetime.date.today().isoformat(), "profundidade": profundidade, "fontes": fontes,
             "resumo": resumo, "nos": nos, "entidades": entidades, "genie": espacos, "opcoes": opcoes(resumo)}
    pasta = pathlib.Path(saida)
    pasta.mkdir(parents=True, exist_ok=True)
    texto_md, texto_json = relatorio_linhagem(dados), json.dumps(dados, ensure_ascii=False, indent=1)
    if apelido:
        ativos = apelidar(nos, espacos, entidades, apelido)
        local = apelidos.MAPA.parent / f"ativos_{apelido}.yml"
        local.parent.mkdir(parents=True, exist_ok=True)
        import yaml
        local.write_text("# NÃO vai para o Git (R10): apelido -> nome real dos ativos achados pela linhagem\n" +
                         yaml.safe_dump({a: {"tabela": r} for r, a in ativos.items()}, allow_unicode=True, sort_keys=True),
                         encoding="utf-8")
        tudo = dict(mapa)
        tudo.update({a: [r] for r, a in ativos.items() if len(r) >= 4})
        texto_md, texto_json = apelidos.anonimizar(texto_md, tudo), apelidos.anonimizar(texto_json, tudo)
    (pasta / "LINHAGEM.md").write_text(texto_md, encoding="utf-8")
    (pasta / "linhagem.json").write_text(texto_json + "\n", encoding="utf-8")
    print(f"{len(nos) - len(fontes)} ativos a jusante; " + ", ".join(f"{k}: {v}" for k, v in sorted(resumo.items())) +
          f"; Genie: {len(espacos)}; escrito em {pasta}")
    if dados["opcoes"]:
        print("Já existe modelo a partir desta base: o dono escolhe A (avaliar), B (gerar novo e comparar) ou C (do zero), D-007.")
    return dados


# ------------------------------------------------------------------------------------------- avaliar
def tags_de_tabela():
    global TAGS_TABELA
    if TAGS_TABELA is None:
        import yaml
        TAGS_TABELA = yaml.safe_load((AQUI / "tags_obrigatorias.yml").read_text(encoding="utf-8"))["tabelas"]["obrigatorias"]
    return TAGS_TABELA


def checagens(nome, papel, t, tags, tags_col, tem_mv, tem_processo, irmas=()):
    """[(prática, item, ok, detalhe, como)] de um fato, dimensão ou ponte. `t` é a resposta de `tables get`; `irmas`,
    os outros nós da linhagem (para achar a dimensão de versões do tipo 7)."""
    cols = t.get("columns") or []
    r = restricoes(t)
    descritas = sum(1 for c in cols if len((c.get("comment") or "").strip()) >= 15)
    pessoais = [c["name"] for c in cols if PESSOAL.search(c["name"]) and not NAO_PESSOAL.search(c["name"])]
    sem_tag = [c for c in pessoais if "dado_pessoal" not in tags_col.get(c, {})]
    faltam = [x for x in tags_de_tabela() if x not in tags]
    out = [
        ("P13", "descrição da tabela", len((t.get("comment") or "").strip()) >= 30,
         f"{len((t.get('comment') or '').strip())} caracteres", "COMMENT ON TABLE com grão, conteúdo e uso"),
        ("P13", "colunas descritas", bool(cols) and descritas == len(cols), f"{descritas} de {len(cols)}",
         "COMMENT em cada coluna: significado, unidade e origem"),
        ("P05", "chave primária declarada", bool(r["pk"]), ", ".join(r["pk"]) or "sem PK",
         "ALTER TABLE ... ADD CONSTRAINT ... PRIMARY KEY (chave substituta estável)"),
        ("P08", "RELY na chave primária", r["rely"], "RELY" if r["rely"] else "sem RELY",
         "PRIMARY KEY ... RELY, depois de provar a unicidade (P42)"),
        ("P14", "tags obrigatórias de tabela", not faltam, "faltam: " + ", ".join(faltam) if faltam else "todas",
         f"SET TAGS com {', '.join(tags_de_tabela())} (governanca/tags_obrigatorias.yml, P44)"),
        ("P15", "coluna de dado pessoal marcada [hipótese pelo nome]", not sem_tag,
         f"sem a tag: {', '.join(sem_tag)}" if sem_tag else f"{len(pessoais)} coluna(s) com nome de dado pessoal, todas marcadas",
         "SET TAGS ('dado_pessoal' = '<classe>') na coluna"),
        ("P35", "certificação", "system.certification_status" in tags, tags.get("system.certification_status") or "sem selo",
         "certificar no Catalog Explorer o que já passou nas checagens"),
        ("P02", "produzido por job ou pipeline agendável", tem_processo, "sim" if tem_processo else "nenhum na linhagem",
         "job ou pipeline num bundle, idempotente, com agenda"),
    ]
    if papel in ("fato", "ponte"):
        out.append(("P08", "FKs declaradas para as dimensões", bool(r["fks"]), f"{len(r['fks'])} FK(s)",
                    "FOREIGN KEY de cada _sk para a dimensão (sem RELY, P08)"))
    if papel == "fato":                     # a ponte resolve o muitos-para-muitos; a medida mora no fato
        out.append(("P18", "métricas numa metric view", tem_mv, "sim" if tem_mv else "nenhuma metric view a jusante",
                    "metric view com as medidas do fato (fonte única para painéis, Genie e BI)"))
    if papel == "dimensao":
        vig = [c["name"] for c in cols if VIGENCIA.search(c["name"])]
        irma = sorted(i for i in irmas if any(i.lower() == nome.lower() + suf for suf in IRMA_VERSAO))
        det = ", ".join(vig) or (f"tipo 7: versões em {irma[0]}" if irma else "sem coluna de versão nem dimensão irmã")
        out.append(("P06", "história das mudanças (SCD2) [hipótese]", bool(vig or irma), det,
                    "Auto CDC SCD2 na silver e dimensão de versão (P06, P07), se o negócio pergunta pelo atributo do dia"))
    return out


def jusante_mv(nome, nos):
    """há metric view abaixo deste nó (filhos, netos...)?"""
    filhos = {n: x for n, x in nos.items() if nome in x["pais"]}
    vistos = set()
    while filhos:
        if any(x["papel"] == "metric_view" for x in filhos.values()):
            return True
        vistos |= set(filhos)
        filhos = {n: x for n, x in nos.items() if set(x["pais"]) & set(filhos) and n not in vistos}
    return False


EXTRAS = [("P09", "barreira de qualidade antes da gold (erro barra, aviso entra com ressalva)"),
          ("P11", "monitoramento contínuo da qualidade (DQX), com histórico"),
          ("P41", "regras de qualidade com versão e vigência, aprovadas pelo negócio"),
          ("P20", "regras de cálculo (multa, juros, faixas) como funções testadas por cenários"),
          ("P21", "espaço Genie por público, com perguntas de avaliação e gabarito em SQL"),
          ("P40", "tempo de execução com linha de base, SLA e alerta de desvio"),
          ("P42", "modelo de entidade e relacionamento com unicidade das chaves testada todo dia")]


def relatorio_assessment(av, genie):
    l = ["# Assessment do modelo que já existe a partir da base\n",
         f"> Gerado por `governanca/linhagem_base.py avaliar` em {av['gerado_em']}, só com a API do Unity Catalog "
         "(metadados; nenhuma linha). Cada item cita a prática do framework (`P##`, docs/04_FRAMEWORK.md).\n",
         "## Nota por ativo\n", "| Ativo | Papel | Atende | Falta |", "|---|---|---|---|"]
    for a in av["ativos"]:
        ok = sum(1 for c in a["checagens"] if c["ok"])
        falta = [f"{c['item']} ({c['pratica']})" for c in a["checagens"] if not c["ok"]]
        l.append(f"| `{a['ativo']}` | {a['papel']} | {ok} de {len(a['checagens'])} | {'; '.join(falta) or '—'} |")
    l += ["", "## O que melhorar, por prática\n"]
    por = {}
    for a in av["ativos"]:
        for c in a["checagens"]:
            if not c["ok"]:
                por.setdefault((c["pratica"], c["item"], c["como"]), []).append(a["ativo"])
    if not por:
        l.append("Nada a melhorar nas checagens de metadados.")
    for (p, item, como), quem in sorted(por.items(), key=lambda i: (-len(i[1]), i[0])):
        l.append(f"- **{item} ({p}):** {len(quem)} ativo(s). Como: {como}. Ativos: "
                 + ", ".join(f"`{q}`" for q in quem[:8]) + (" …" if len(quem) > 8 else ""))
    l += ["", "## Consumo (Genie)\n"]
    if genie:
        for g in genie:
            l.append(f"- {g['titulo']}: {len(g['ativos'])} ativo(s) da linhagem; {g['avaliacao']} pergunta(s) de avaliação, "
                     f"{g['exemplos']} exemplo(s) de SQL" + (" — sem avaliação: P21 e P24 pedem perguntas com gabarito"
                                                             if g["avaliacao"] == 0 else ""))
    else:
        l.append("- Nenhum espaço Genie usa estes ativos.")
    l += ["", "## O que o processo do framework acrescenta (perguntar ao dono)\n",
          "Metadados não mostram estes pontos; confirme com o dono antes de dizer que faltam:\n"]
    l += [f"- **{p}:** {txt}?" for p, txt in EXTRAS]
    return "\n".join(l) + "\n"


def cmd_avaliar(saida, schema=None, ler_tab=None, tags=None, agora=None):
    pasta = pathlib.Path(saida)
    dados = json.loads((pasta / "linhagem.json").read_text(encoding="utf-8"))
    reais = carregar_reais(pasta, dados)
    nos = {reais.get(n, n): dict(x, pais=[reais.get(p, p) for p in x["pais"]]) for n, x in dados["nos"].items()}
    alvo = [n for n, x in nos.items() if x["papel"] in MODELO and (not schema or n.lower().startswith(schema.lower() + "."))]
    if not alvo:
        sys.exit("nenhum fato, dimensão ou ponte na linhagem" + (f" do schema {schema}" if schema else ""))
    produtores = {t for ts in (dados["entidades"].get("jobs", {}) | dados["entidades"].get("pipelines", {})).values() for t in ts}
    produtores = {reais.get(t, t) for t in produtores}
    ativos = []
    for nome in sorted(alvo):
        t = (ler_tab or ler_tabela)(nome)
        tg = (tags or ler_tags)("tables", nome)
        cols_pessoais = [c["name"] for c in t.get("columns") or [] if PESSOAL.search(c["name"]) and not NAO_PESSOAL.search(c["name"])]
        tcol = {c: (tags or ler_tags)("columns", f"{nome}.{c}") for c in cols_pessoais}
        cs = checagens(nome, nos[nome]["papel"], t, tg, tcol, jusante_mv(nome, nos), nome in produtores, nos)
        ativos.append({"ativo": nome, "papel": nos[nome]["papel"],
                       "checagens": [dict(zip(("pratica", "item", "ok", "detalhe", "como"), c)) for c in cs]})
    av = {"gerado_em": agora or datetime.date.today().isoformat(), "schema": schema, "ativos": ativos}
    genie = [dict(g, ativos=[reais.get(a, a) for a in g["ativos"]]) for g in dados["genie"]]
    escrever(pasta, "ASSESSMENT.md", relatorio_assessment(av, genie), "assessment.json", av, reais)
    total = sum(len(a["checagens"]) for a in ativos)
    ok = sum(1 for a in ativos for c in a["checagens"] if c["ok"])
    print(f"{len(ativos)} ativos avaliados; {ok} de {total} checagens atendem; escrito em {pasta / 'ASSESSMENT.md'}")
    return av


def carregar_reais(pasta, dados):
    """{apelido: real} do mapa local dos ativos, quando a verificação usou apelidos."""
    mapa = {}
    for arq in apelidos.MAPA.parent.glob("ativos_*.yml"):
        import yaml
        mapa.update({a: v["tabela"] for a, v in (yaml.safe_load(arq.read_text(encoding="utf-8")) or {}).items()})
    return mapa


def escrever(pasta, md_nome, md, json_nome, obj, reais):
    """grava com os apelidos de volta no lugar dos nomes reais (R10)."""
    mapa = apelidos.carregar_mapa()
    mapa.update({a: [r] for a, r in reais.items() if len(r) >= 4})
    (pasta / md_nome).write_text(apelidos.anonimizar(md, mapa), encoding="utf-8")
    (pasta / json_nome).write_text(apelidos.anonimizar(json.dumps(obj, ensure_ascii=False, indent=1), mapa) + "\n", encoding="utf-8")


# ------------------------------------------------------------------------------------------- comparar
def parear(existentes, novos):
    """Pares existente x novo: mesmo papel e a maior sobreposição de nomes de coluna (Jaccard), sem repetir o novo.
    Entradas: {nome: (papel, {coluna: tipo})}."""
    pares, usados = [], set()
    cand = []
    for e, (pe, ce) in existentes.items():
        for n, (pn, cn) in novos.items():
            if pe == pn:
                j = len(set(ce) & set(cn)) / max(1, len(set(ce) | set(cn)))
                cand.append((j, e, n))
    for j, e, n in sorted(cand, key=lambda x: (-x[0], x[1], x[2])):
        if e in {p["existente"] for p in pares} or n in usados or j < 0.2:
            continue
        pares.append({"existente": e, "novo": n, "papel": existentes[e][0], "sobreposicao": round(j, 2)})
        usados.add(n)
    sem_par = sorted(set(existentes) - {p["existente"] for p in pares})
    return pares, sem_par, sorted(set(novos) - usados)


def diferencas(ce, cn, re_, rn):
    so_e = sorted(set(ce) - set(cn))
    so_n = sorted(set(cn) - set(ce))
    tipo = sorted(c for c in set(ce) & set(cn) if ce[c].lower() != cn[c].lower())
    return {"so_existente": so_e, "so_novo": so_n, "tipo_diferente": tipo,
            "pk_existente": re_["pk"], "pk_novo": rn["pk"], "fks_existente": len(re_["fks"]), "fks_novo": len(rn["fks"])}


def dia_da_foto(comuns, pk_e, pk_n, dia=None):
    """(dia no existente, dia no novo, pendência) de uma fato. Snapshot é a fato com data na chave ou com medida de
    posição (saldo). O dia vem de --dia ("col_existente:col_novo"), da data em comum que está na chave, ou da única
    data em comum quando há saldo. Snapshot sem dia resolvido fica pendente: a soma do período não prova o saldo, e o
    dia não se adivinha pela primeira coluna de data (N41, L119)."""
    if dia:
        de, _, dn = dia.partition(":")
        return de, dn or de, None
    datas = [c for c in comuns if DATA_GRAO.search(c)]
    na_chave = [c for c in datas if c in pk_e or c in pk_n]
    if len(na_chave) == 1:
        return na_chave[0], na_chave[0], None
    if len(na_chave) > 1:   # N64: com duas datas na chave, a primeira pode ser a de vencimento, não a da posição
        return None, None, (f"fato com foto por dia, mas a chave tem {len(na_chave)} datas em comum "
                            f"({', '.join(na_chave)}) e o dia da posição não se escolhe sozinho; rode de novo com "
                            "--dia <coluna do existente>:<coluna do novo>")
    # a data da chave declara o dia da foto: se ela falta num lado, outra data em comum não a substitui
    chave_com_data = [c for c in dict.fromkeys(list(pk_e) + list(pk_n)) if DATA_GRAO.search(c)]
    saldo = [c for c in comuns if SALDO.search(c) and MONETARIA.search(c)]
    if saldo and len(datas) == 1 and not chave_com_data:
        return datas[0], datas[0], None
    if chave_com_data or saldo:
        motivo = (f"a chave tem a data {', '.join(chave_com_data)}, que não está nos dois lados" if chave_com_data else
                  f"há medida de saldo ({', '.join(saldo)}) e {len(datas)} colunas de data em comum")
        return None, None, (f"fato com foto por dia, mas o dia não se resolve: {motivo}. A soma do período não prova o "
                            "saldo (P07); rode de novo com --dia <coluna do existente>:<coluna do novo>")
    return None, None, None


def sql_paridade(e, n, comuns, pk_e, pk_n, papel="fato", dia=None):
    """SQL só com agregados: linhas, chaves distintas e somas das colunas monetárias em comum. Fato snapshot agrega
    por dia, porque saldo é semiaditivo: a soma de todos os dias empata modelos com saldos diferentes no último dia
    (reavaliação de 03/12, N41; P07). Dimensão e ponte seguem com a linha única de agregados."""
    mon = [c for c in comuns if MONETARIA.search(c)][:6]
    de, dn, _ = dia_da_foto(comuns, pk_e, pk_n, dia) if papel == "fato" else (None, None, None)

    def agg(t, pk, d):
        partes = ([f"{d} AS dia"] if d else []) + ["count(*) AS linhas"] + \
                 ([f"count(DISTINCT {', '.join(pk)}) AS chaves"] if pk else []) + \
                 [f"CAST(sum({c}) AS DECIMAL(38,2)) AS soma_{c}" for c in mon]
        return f"SELECT {', '.join(partes)} FROM {t}" + (f" GROUP BY {d} ORDER BY {d}" if d else "")
    return agg(e, pk_e, de), agg(n, pk_n, dn)


def comparar_paridade(le, ln):
    """Compara os agregados dos dois lados. Com a coluna dia, compara dia a dia: dias de um lado só, dias divergentes e
    o último dia em comum, que é o saldo que vale. Sem ela, compara a linha única de agregados."""
    if not (le and ln and "dia" in le[0] and "dia" in ln[0]):
        a, b = (le or [{}])[0], (ln or [{}])[0]
        return {"existente": a, "novo": b,
                "iguais": sorted(k for k in a if k in b and str(a[k]) == str(b[k])),
                "diferentes": sorted(k for k in a if k in b and str(a[k]) != str(b[k]))}
    de, dn = {str(r["dia"]): r for r in le}, {str(r["dia"]): r for r in ln}
    comuns = sorted(set(de) & set(dn))
    campos = [k for k in le[0] if k != "dia" and k in ln[0]]
    divergentes = {d: [k for k in campos if str(de[d][k]) != str(dn[d][k])] for d in comuns}
    divergentes = {d: ks for d, ks in divergentes.items() if ks}
    so_e, so_n = sorted(set(de) - set(dn)), sorted(set(dn) - set(de))
    ultimo = comuns[-1] if comuns else None
    diferentes = sorted({k for ks in divergentes.values() for k in ks})
    return {"por_dia": True, "dias_existente": len(de), "dias_novo": len(dn), "dias_em_comum": len(comuns),
            "so_existente": len(so_e), "so_novo": len(so_n), "primeiros_so_existente": so_e[:10],
            "primeiros_so_novo": so_n[:10], "dias_divergentes": len(divergentes),
            "primeiros_divergentes": sorted(divergentes)[:10],
            "ultimo_dia": ultimo and {"dia": ultimo, "existente": {k: de[ultimo][k] for k in campos},
                                      "novo": {k: dn[ultimo][k] for k in campos}},
            "iguais": [k for k in campos if k not in diferentes] if comuns else [], "diferentes": diferentes}


def cmd_comparar(saida, novo, existente=None, executar=False, ler_tab=None, listar=None, agora=None, dia=None):
    pasta = pathlib.Path(saida)
    dados = json.loads((pasta / "linhagem.json").read_text(encoding="utf-8"))
    reais = carregar_reais(pasta, dados)
    nos = {reais.get(n, n): x for n, x in dados["nos"].items()}
    ler_t = ler_tab or ler_tabela
    exist = {n: x["papel"] for n, x in nos.items() if x["papel"] in MODELO and not n.lower().startswith(novo.lower() + ".")
             and (not existente or n.lower().startswith(existente.lower() + "."))}
    listar = listar or (lambda c, s: [t["name"] for t in get_api(
        f"/api/2.1/unity-catalog/tables?catalog_name={c}&schema_name={s}&omit_columns=true&max_results=500").get("tables", [])])
    nomes_novos = listar(*novo.split("."))
    # com --existente, o schema inteiro entra: dimensões de outras fontes (calendário, tabelas de referência) não
    # aparecem na linhagem de uma base só e, sem isso, virariam "novas sem par"
    fora = [f"{existente}.{t}" for t in listar(*existente.split("."))] if existente and existente.count(".") == 1 else []
    fora = [n for n in fora if n not in exist]
    tabs = {n: ler_t(n) for n in list(exist) + fora + [f"{novo}.{t}" for t in nomes_novos]}
    cols = {n: {c["name"]: c.get("type_text", "") for c in (t.get("columns") or [])} for n, t in tabs.items()}

    def papel_pelo_nome(n):
        t, r = n.split(".")[-1], restricoes(tabs[n])
        return "ponte" if PONTE.match(t) else "fato" if FATO.match(t) or len(r["fks"]) >= 2 else "dimensao" if DIM.match(t) else None
    novos = {n: (papel_pelo_nome(n), cols[n]) for n in (f"{novo}.{t}" for t in nomes_novos) if papel_pelo_nome(n)}
    fora = [n for n in fora if papel_pelo_nome(n)]
    exist.update({n: papel_pelo_nome(n) for n in fora})
    pares, sem_par, so_novo = parear({n: (p, cols[n]) for n, p in exist.items()}, novos)
    for p in pares:
        re_, rn = restricoes(tabs[p["existente"]]), restricoes(tabs[p["novo"]])
        p["diferencas"] = diferencas(cols[p["existente"]], cols[p["novo"]], re_, rn)
        comuns = sorted(set(cols[p["existente"]]) & set(cols[p["novo"]]))
        # --dia vale para a fato cujo existente tem a coluna
        dia_par = dia if dia and p["papel"] == "fato" and dia.split(":")[0] in cols[p["existente"]] else None
        pendencia = dia_da_foto(comuns, re_["pk"], rn["pk"], dia_par)[2] if p["papel"] == "fato" else None
        if pendencia:  # sem SQL: a soma do período rodada à mão pareceria prova
            p["pendencia_paridade"], p["sql_existente"], p["sql_novo"] = pendencia, None, None
        else:
            p["sql_existente"], p["sql_novo"] = sql_paridade(p["existente"], p["novo"], comuns, re_["pk"], rn["pk"],
                                                             p["papel"], dia_par)
        if executar and not pendencia:
            p["resultado"] = rodar_paridade(p["sql_existente"], p["sql_novo"])
    explicadas = ler_diferencas(pasta)
    for p in pares:
        classificar_par(p, explicadas)
    cmp = {"gerado_em": agora or datetime.date.today().isoformat(), "novo": novo, "existente": existente, "pares": pares,
           "existentes_sem_par": sem_par, "novos_sem_par": so_novo, "fora_da_linhagem": sorted(fora),
           "genie": dados["genie"]}
    escrever(pasta, "COMPARACAO.md", relatorio_comparacao(cmp), "comparacao.json", cmp, reais)
    print(f"{len(pares)} pares; {len(sem_par)} existente(s) sem par; {len(so_novo)} novo(s) sem par"
          + ("" if executar else "; SQL de paridade gravado, sem rodar (use --executar com cota)") + f"; escrito em {pasta}")
    return cmp


def ler_diferencas(pasta):
    """O que o dono já explicou, em diferencas.yml. Classe que bloqueia, falta de motivo ou agente assinando param aqui."""
    arq = pathlib.Path(pasta) / "diferencas.yml"
    if not arq.exists():
        return {}
    import yaml
    d = yaml.safe_load(arq.read_text(encoding="utf-8")) or {}
    if not isinstance(d, dict):
        raise SystemExit("diferencas.yml: use {<tabela nova>:<campo>: {classe, motivo, aprovado_por}}")
    return {str(k).lower(): K.validar(f"diferencas.yml: {k}", a) for k, a in d.items()}


def classificar_par(p, explicadas):
    """Uma classe para cada número que difere, para os dias de um lado só e para a paridade que não saiu."""
    r, curto = p.get("resultado") or {}, p["novo"].split(".")[-1].lower()
    dif = {c: K.da_paridade(r, c) for c in r.get("diferentes") or []}
    if r.get("so_existente") or r.get("so_novo"):
        dif["dias"] = K.SEM
    if p.get("pendencia_paridade"):
        dif["paridade"] = K.AMBIGUO
    elif r.get("erro"):
        dif["paridade"] = K.SEM
    for c in dif:
        if c != "paridade" and f"{curto}:{c}" in explicadas:      # número que não foi comparado não se explica
            dif[c] = explicadas[f"{curto}:{c}"]["classe"]
    p["classes"] = dif


def rodar_paridade(sql_e, sql_n):
    from sql_util import executar
    lados, erros = {}, {}
    for lado, s in (("existente", sql_e), ("novo", sql_n)):
        estado, erro, linhas = executar(s)
        if estado == "SUCCEEDED":
            lados[lado] = linhas
        else:
            erros[lado] = f"{estado}: {erro[:160]}"
    if erros:   # sem os dois lados, não há paridade: nada sai igual (L119)
        return {"erro": erros, "iguais": [], "diferentes": []}
    return comparar_paridade(lados["existente"], lados["novo"])


def relatorio_comparacao(c):
    l = ["# Comparação: modelo existente x modelo novo do framework\n",
         f"> Gerado por `governanca/linhagem_base.py comparar` em {c['gerado_em']}. Estrutura pela API; paridade por SQL só "
         "com agregados (linhas, chaves distintas e somas), que roda no warehouse com `--executar`. Fato com data no "
         "grão compara por dia, porque saldo não se soma entre datas (P07).\n",
         f"Novo: `{c['novo']}`" + (f" · existente restrito a `{c['existente']}`" if c["existente"] else "") + "\n",
         "## Pares\n", "| Existente | Novo | Papel | Colunas em comum | Só no existente | Só no novo | Tipo diferente | PK (exist. → novo) | FKs |",
         "|---|---|---|---|---|---|---|---|---|"]
    for p in c["pares"]:
        d = p["diferencas"]
        l.append(f"| `{p['existente']}` | `{p['novo']}` | {p['papel']} | {p['sobreposicao']:.0%} | {len(d['so_existente'])} | "
                 f"{len(d['so_novo'])} | {len(d['tipo_diferente'])} | {', '.join(d['pk_existente']) or '—'} → "
                 f"{', '.join(d['pk_novo']) or '—'} | {d['fks_existente']} → {d['fks_novo']} |")
    l += ["", "## Paridade dos números\n"]
    for p in c["pares"]:
        r = p.get("resultado")
        if p.get("pendencia_paridade"):
            l.append(f"- `{p['existente']}` x `{p['novo']}`: **paridade pendente.** {p['pendencia_paridade']}.")
            continue
        if r and r.get("erro"):
            l.append(f"- `{p['existente']}` x `{p['novo']}`: sem paridade, a consulta falhou: {r['erro']}.")
        elif r and r.get("por_dia"):
            u = r["ultimo_dia"] or {}
            l.append(f"- `{p['existente']}` x `{p['novo']}`, por dia: {r['dias_em_comum']} dias em comum, "
                     f"{r['dias_divergentes']} divergentes ({', '.join(r['primeiros_divergentes']) or 'nenhum'}), "
                     f"{r['so_existente']} só no existente e {r['so_novo']} só no novo; diferentes em algum dia: "
                     f"{', '.join(r['diferentes']) or 'nenhum'}; último dia em comum {u.get('dia', '—')}: "
                     f"existente {u.get('existente', {})}, novo {u.get('novo', {})}.")
        elif r:
            l.append(f"- `{p['existente']}` x `{p['novo']}`: iguais {', '.join(r['iguais']) or 'nenhum'}; "
                     f"diferentes {', '.join(r['diferentes']) or 'nenhum'}.")
        else:
            l += [f"- `{p['existente']}` x `{p['novo']}` (rodar com `--executar`):", f"  - `{p['sql_existente']}`",
                  f"  - `{p['sql_novo']}`"]
    l += ["", "## De quem é cada diferença\n"]
    linhas = [(p, k, v) for p in c["pares"] for k, v in (p.get("classes") or {}).items()]
    if linhas:
        l += ["| Tabela nova | Campo | Classe | Bloqueia |", "|---|---|---|---|"]
        l += [f"| `{p['novo']}` | {k} | {v} | {'sim' if K.bloqueia(v) else 'não: explicada pelo dono'} |" for p, k, v in linhas]
        l.append(f"\n{sum(K.bloqueia(v) for _, _, v in linhas)} bloqueiam. A classe é sugestão do código; o dono explica em `diferencas.yml`, com "
                 f"`classe` ({', '.join(K.EXPLICADAS)}), `motivo` e `aprovado_por`.")
    else:
        l.append("Nenhum número diferente." if all(p.get("resultado") for p in c["pares"]) and c["pares"] else "Os números ainda não foram comparados.")
    l += ["", "## Sem par\n", f"- existentes: {', '.join(f'`{x}`' for x in c['existentes_sem_par']) or 'nenhum'}",
          f"- novos: {', '.join(f'`{x}`' for x in c['novos_sem_par']) or 'nenhum'}", "",
          *([f"Fora da linhagem desta base, mas no schema existente (vêm de outra fonte): "
             f"{', '.join(f'`{x}`' for x in c['fora_da_linhagem'])}. Rode `verificar` com essas fontes também, para o "
             f"assessment enxergá-las.", ""] if c.get("fora_da_linhagem") else []),
          "## Genie\n"]
    if c["genie"]:
        l += [f"- {g['titulo']}: {g['avaliacao']} pergunta(s) de avaliação." for g in c["genie"]]
        l.append("\nUse as perguntas de avaliação do espaço existente como régua comum: rode as mesmas perguntas no espaço "
                 "novo (`governanca/genie.py avaliar`, que compara linhas inteiras) e compare o acerto dos dois. Sem "
                 "perguntas de avaliação no existente, escreva-as com o dono antes (P21, P24).")
    else:
        l.append("- Nenhum espaço Genie existente sobre esta base: a comparação é só do modelo e dos números.")
    l += ["", "Diferença não é erro por si: decida com o dono, par a par, qual lado está certo e registre em D-007."]
    return "\n".join(l) + "\n"


# ------------------------------------------------------------------------------------------- testar
def cmd_testar():
    falhas = []

    def caso(nome, ok):
        print(("ok    " if ok else "FALHA ") + nome)
        if not ok:
            falhas.append(nome)

    T = lambda n, tipo="MANAGED": {"catalog_name": n.split(".")[0], "schema_name": n.split(".")[1],  # noqa: E731
                                   "name": n.split(".")[2], "table_type": tipo}
    grafo = {
        "c.b.eventos": [{"tableInfo": T("c.s.eventos"), "pipelineInfos": [{"pipeline_id": "p1"}]},
                        {"jobInfos": [{"job_id": 9}]}],
        "c.s.eventos": [{"tableInfo": T("c.g.fact_pendencia"), "jobInfos": [{"job_id": 1}]},
                        {"tableInfo": T("c.g.dim_cliente"), "jobInfos": [{"job_id": 1}]},
                        {"tableInfo": T("c.g.resumo")}, {"tableInfo": T("c.s.eventos")}],
        "c.g.fact_pendencia": [{"tableInfo": T("c.o.v_pend", "PERSISTED_VIEW"), "dashboardV3Infos": [{"dashboard_id": "d1"}]}],
        "c.g.dim_cliente": [],
        "c.g.resumo": [{"tableInfo": T("c.b.eventos")}],
        "c.o.v_pend": [{"tableInfo": T("c.o.mv_pend", "METRIC_VIEW")}],
        "c.o.mv_pend": [{"tableInfo": T("c.x.longe")}],
        "c.x.longe": [],
    }
    ler = lambda t: {"downstreams": grafo.get(t, [])}  # noqa: E731
    nos, ent = descendentes(["c.b.eventos"], ler, profundidade=6)
    caso("linhagem em níveis, com ciclo e sem repetir nó",
         nos["c.s.eventos"]["nivel"] == 1 and nos["c.g.fact_pendencia"]["nivel"] == 2 and nos["c.o.mv_pend"]["nivel"] == 4
         and nos["c.b.eventos"]["nivel"] == 0 and len(nos) == 8)
    nos4, _ = descendentes(["c.b.eventos"], ler, profundidade=4)
    caso("profundidade limita a busca", "c.x.longe" not in nos4 and "c.o.mv_pend" in nos4)
    caso("entidades ligadas aos nós (job, pipeline, painel, leitor sem tabela)",
         ent["jobs"]["1"] == ["c.g.dim_cliente", "c.g.fact_pendencia"] and ent["pipelines"]["p1"] == ["c.s.eventos"]
         and ent["paineis"]["d1"] == ["c.o.v_pend"] and ent["jobs"]["9"] == ["c.b.eventos"])
    tabelas = {
        "c.g.fact_pendencia": {"table_constraints": [{"primary_key_constraint": {"child_columns": ["pendencia_sk"], "rely": True}},
                                                     {"foreign_key_constraint": {"child_columns": ["cliente_sk"], "parent_table": "c.g.dim_cliente"}}]},
        "c.g.dim_cliente": {"table_constraints": [{"primary_key_constraint": {"child_columns": ["cliente_sk"]}}]},
        "c.g.resumo": {}, "c.s.eventos": {}, "c.x.longe": {},
    }
    genie = [{"id": "g1", "titulo": "Espaço da cobrança", "tabelas": ["c.o.mv_pend"], "avaliacao": 0, "exemplos": 3, "instrucoes": 1},
             {"id": "g2", "titulo": "Outro assunto", "tabelas": ["z.z.z"], "avaliacao": 5, "exemplos": 1, "instrucoes": 1}]
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        mapa_orig = apelidos.MAPA
        orig_carregar = apelidos.carregar_mapa
        try:
            apelidos.MAPA = pathlib.Path(tmp) / ".local" / "origens.yml"
            apelidos.MAPA.parent.mkdir()
            apelidos.carregar_mapa = lambda caminho=None: orig_carregar(apelidos.MAPA)
            try:
                cmd_verificar(["c.b.eventos"], tmp, 6, False, ler, lambda n: tabelas.get(n, {}), genie, "2026-12-02")
                caso("sem a base no mapa local e sem --ensaio, para (R10)", False)
            except SystemExit as e:
                caso("sem a base no mapa local e sem --ensaio, para (R10)", "R10" in str(e))
            apelidos.MAPA.write_text("origem_a:\n  tabela: c.b.eventos\n  outros_nomes: [c.b]\n", encoding="utf-8")
            d = cmd_verificar(["c.b.eventos"], tmp, 6, False, ler, lambda n: tabelas.get(n, {}), genie, "2026-12-02")
            md = (pathlib.Path(tmp) / "LINHAGEM.md").read_text(encoding="utf-8")
            js = (pathlib.Path(tmp) / "linhagem.json").read_text(encoding="utf-8")
            caso("papéis pelas chaves e pelo nome (fato [UC], dimensão [UC], metric view, view)",
                 d["nos"]["c.g.fact_pendencia"]["papel"] == "fato" and d["nos"]["c.g.fact_pendencia"]["selo"] == "[UC]"
                 and d["nos"]["c.g.dim_cliente"]["papel"] == "dimensao" and d["nos"]["c.o.mv_pend"]["papel"] == "metric_view"
                 and d["nos"]["c.o.v_pend"]["papel"] == "view" and d["nos"]["c.g.resumo"]["papel"] == "tabela")
            caso("Genie ligada só quando usa ativo da linhagem", [g["id"] for g in d["genie"]] == ["g1"])
            caso("com fato ou dimensão, as 3 opções para o dono (A, B, C)", [o["id"] for o in d["opcoes"]] == ["A", "B", "C"]
                 and "D-007" in md and "Avaliar o que existe" in md)
            caso("relatório sem nome real: fonte e ativos com apelido (R10)",
                 "c.g.fact_pendencia" not in md + js and "c.b.eventos" not in md + js and "origem_a_fato_1" in md
                 and "Espaço da cobrança" not in md and "origem_a_genie_1" in md)
            local = apelidos.MAPA.parent / "ativos_origem_a.yml"
            caso("mapa local dos ativos gravado fora do Git", local.exists() and "c.g.fact_pendencia" in local.read_text(encoding="utf-8"))
            caso("apelidos.py verificar passa a enxergar os ativos achados",
                 "c.g.fact_pendencia" in [r for v in orig_carregar(apelidos.MAPA).values() for r in v])
            sem_modelo = {"c.b.eventos": [{"tableInfo": T("c.s.eventos")}], "c.s.eventos": []}
            d2 = cmd_verificar(["c.b.eventos"], tmp, 6, False, lambda t: {"downstreams": sem_modelo.get(t, [])},
                               lambda n: {}, [], "2026-12-02")
            caso("sem fato nem dimensão, nenhuma opção: constrói do zero", d2["opcoes"] == []
                 and "construir do zero" in (pathlib.Path(tmp) / "LINHAGEM.md").read_text(encoding="utf-8"))
        finally:
            apelidos.MAPA = mapa_orig
            apelidos.carregar_mapa = orig_carregar
    # assessment
    global TAGS_TABELA
    TAGS_TABELA = ["domain", "data_owner", "subject_area"]
    t_ruim = {"comment": "curta", "columns": [{"name": "cliente_sk", "comment": ""}, {"name": "cpf"}, {"name": "valor_pago"}]}
    cs = {c[1]: c[2] for c in checagens("x", "fato", t_ruim, {}, {"cpf": {}}, False, False)}
    caso("assessment reprova o fato sem descrição, PK, tags, FK, metric view e com CPF sem tag",
         not any(cs.values()) and len(cs) == 10)
    ponte = {c[1] for c in checagens("p", "ponte", t_ruim, {}, {}, False, True)}
    caso("ponte: cobra FK, não cobra metric view", "FKs declaradas para as dimensões" in ponte
         and "métricas numa metric view" not in ponte)
    caso("nome de cobertura, plano ou produto não é dado pessoal; nome do cliente é",
         not any(PESSOAL.search(c) and not NAO_PESSOAL.search(c)
                 for c in ("cobertura_principal_nome", "nome_plano", "produto_nome", "ramo_nome"))
         and all(PESSOAL.search(c) and not NAO_PESSOAL.search(c) for c in ("nome_cliente", "cliente_nome", "nome")))
    t_bom = {"comment": "Fato diária das pendências, uma linha por parcela e dia.",
             "columns": [{"name": "pendencia_sk", "comment": "chave substituta da pendência"},
                         {"name": "cpf_cliente", "comment": "CPF do titular, marcado como dado pessoal"}],
             "table_constraints": [{"primary_key_constraint": {"child_columns": ["pendencia_sk"], "rely": True}},
                                   {"foreign_key_constraint": {"child_columns": ["cliente_sk"], "parent_table": "d"}}]}
    tg = {"domain": "a", "data_owner": "b", "subject_area": "c", "system.certification_status": "certified"}
    cs = {c[1]: c[2] for c in checagens("x", "fato", t_bom, tg, {"cpf_cliente": {"dado_pessoal": "cpf"}}, True, True)}
    caso("assessment aprova o fato que segue as práticas", all(cs.values()))
    dim = {c[1]: c[2] for c in checagens("d", "dimensao", {"columns": [{"name": "vigente_de"}]}, {}, {}, False, True)}
    caso("dimensão: SCD2 pela coluna de versão, sem checar FK nem metric view",
         dim["história das mudanças (SCD2) [hipótese]"] and "FKs declaradas para as dimensões" not in dim)
    scd = "história das mudanças (SCD2) [hipótese]"
    negocio = {c[1]: c[2] for c in checagens("c.s.dim_apolice", "dimensao",
                                             {"columns": [{"name": "data_inicio_vigencia"}]}, {}, {}, False, True)}
    tipo7 = {c[1]: c[2] for c in checagens("c.s.dim_cliente", "dimensao", {"columns": [{"name": "cliente_sk"}]}, {}, {},
                                           False, True, ["c.s.dim_cliente_versao", "c.s.fact_x"])}
    caso("vigência de negócio não prova SCD2; a dimensão irmã _versao prova (tipo 7)", not negocio[scd] and tipo7[scd])
    md = relatorio_assessment({"gerado_em": "x", "ativos": [{"ativo": "a", "papel": "fato", "checagens": [
        {"pratica": "P05", "item": "chave primária declarada", "ok": False, "detalhe": "", "como": "ADD CONSTRAINT"}]}]},
        [{"titulo": "g", "ativos": ["a"], "avaliacao": 0, "exemplos": 0}])
    caso("relatório do assessment: o que melhorar, Genie sem avaliação e o que perguntar ao dono",
         "chave primária declarada (P05)" in md and "sem avaliação" in md and "P41" in md)
    # comparação
    exist = {"v1.fato_pend": ("fato", {"pendencia_sk": "bigint", "valor": "decimal(18,2)", "dt": "date"}),
             "v1.dim_cli": ("dimensao", {"cliente_sk": "bigint", "nome": "string"}),
             "v1.dim_velha": ("dimensao", {"x": "int"})}
    novos = {"v2.fact_pend": ("fato", {"pendencia_sk": "bigint", "valor": "decimal(18,2)", "dt": "date", "faixa": "string"}),
             "v2.dim_cliente": ("dimensao", {"cliente_sk": "bigint", "nome": "string", "uf": "string"}),
             "v2.dim_produto": ("dimensao", {"produto_sk": "bigint"})}
    pares, sp, sn = parear(exist, novos)
    caso("pares pelo papel e pelas colunas; sem par dos dois lados",
         {(p["existente"], p["novo"]) for p in pares} == {("v1.fato_pend", "v2.fact_pend"), ("v1.dim_cli", "v2.dim_cliente")}
         and sp == ["v1.dim_velha"] and sn == ["v2.dim_produto"])
    d = diferencas(exist["v1.fato_pend"][1], dict(novos["v2.fact_pend"][1], valor="double"), {"pk": ["pendencia_sk"], "fks": []},
                   {"pk": [], "fks": [1]})
    caso("diferenças de coluna, tipo, PK e FK", d["so_novo"] == ["faixa"] and d["tipo_diferente"] == ["valor"]
         and d["pk_novo"] == [] and d["fks_novo"] == 1)
    se, sn_ = sql_paridade("v1.fato_pend", "v2.fact_pend", ["dt", "pendencia_sk", "valor"], ["pendencia_sk"], ["pendencia_sk"])
    caso("SQL de paridade só com agregados (sem linha crua)",
         "count(*)" in se and "sum(valor)" in se and "count(DISTINCT pendencia_sk)" in sn_ and "SELECT *" not in se + sn_)
    caso("fato sem data no grão nem saldo segue aditiva (soma do período)", "GROUP BY" not in se + sn_)
    # reavaliação de 03/12 (N41): um modelo com saldos 100 e 50, o outro com 50 e 100; a soma empata em 150
    import sqlite3
    se, sn_ = sql_paridade("existente", "novo", ["data_referencia_sk", "valor_total_pendente"], ["data_referencia_sk"],
                           ["data_referencia_sk"])
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    for tab, saldos in (("existente", [100, 50]), ("novo", [50, 100])):
        db.execute(f"CREATE TABLE {tab} (data_referencia_sk INTEGER, valor_total_pendente INTEGER)")
        db.executemany(f"INSERT INTO {tab} VALUES (?, ?)", enumerate(saldos, 1))
    cmp_ = comparar_paridade([dict(r) for r in db.execute(se)], [dict(r) for r in db.execute(sn_)])
    caso("fato com data no grão compara por dia: saldos trocados entre dias divergem, e o último dia aparece",
         "GROUP BY data_referencia_sk" in se and cmp_["dias_divergentes"] == 2
         and cmp_["diferentes"] == ["soma_valor_total_pendente"] and cmp_["ultimo_dia"]["dia"] == "2"
         and float(cmp_["ultimo_dia"]["existente"]["soma_valor_total_pendente"]) == 50
         and float(cmp_["ultimo_dia"]["novo"]["soma_valor_total_pendente"]) == 100)
    db.execute("DELETE FROM novo WHERE data_referencia_sk = 2")
    db.execute("INSERT INTO novo VALUES (2, 50)")
    db.execute("UPDATE novo SET valor_total_pendente = 100 WHERE data_referencia_sk = 1")
    igual = comparar_paridade([dict(r) for r in db.execute(se)], [dict(r) for r in db.execute(sn_)])
    caso("por dia: mesmos saldos em todos os dias saem iguais",
         igual["dias_divergentes"] == 0 and igual["diferentes"] == [] and "soma_valor_total_pendente" in igual["iguais"])
    caso("saldo sem data na chave e uma data só em comum: agrega por essa data",
         "GROUP BY dt" in sql_paridade("a", "b", ["dt", "saldo", "id"], ["id"], [])[0])
    caso("dimensão com data na chave não agrega por dia",
         "GROUP BY" not in sql_paridade("a", "b", ["data_sk", "ano"], ["data_sk"], [], papel="dimensao")[0])
    # N64: duas datas em comum na chave (vencimento e referência): sem --dia, pede a data; com --dia, usa a da posição
    comuns_2 = ["data_vencimento", "data_referencia", "contrato_id", "saldo_devedor"]
    pk_2 = ["data_vencimento", "data_referencia", "contrato_id"]
    de2, dn2, pend2 = dia_da_foto(comuns_2, pk_2, pk_2)
    caso("chave com duas datas: o dia não se escolhe sozinho e o comando pede --dia (N64)",
         de2 is None and dn2 is None and pend2 and "--dia" in pend2 and "2 datas" in pend2)
    caso("chave com duas datas e --dia data_referencia: agrega pela data da posição (N64)",
         dia_da_foto(comuns_2, pk_2, pk_2, dia="data_referencia:data_referencia")[:2] == ("data_referencia", "data_referencia")
         and "GROUP BY data_referencia" in " ".join(sql_paridade("e", "n", comuns_2, pk_2, pk_2, dia="data_referencia:data_referencia")))
    # o caso do pos_venda: o existente tem data_referencia_sk na chave, o novo não tem a coluna
    comuns_pv = ["data_emissao_apolice_sk", "data_vencimento_sk", "pendencia_id", "valor_total_pendente"]
    _, _, pend = dia_da_foto(comuns_pv, ["data_referencia_sk", "pendencia_id"], [])
    se_pv, sn_pv = sql_paridade("e", "n", comuns_pv, ["data_referencia_sk", "pendencia_id"], [])
    caso("dia da foto com nome diferente nos dois lados: pendente, sem adivinhar a primeira data",
         pend and "--dia" in pend and "data_referencia_sk" in pend and "data_emissao" not in se_pv + sn_pv)
    se_pv, sn_pv = sql_paridade("e", "n", comuns_pv, ["data_referencia_sk", "pendencia_id"], [],
                                dia="data_referencia_sk:data_extracao_sk")
    caso("--dia diz a coluna de cada lado",
         "GROUP BY data_referencia_sk" in se_pv and "GROUP BY data_extracao_sk" in sn_pv)
    import sql_util
    from unittest import mock
    with mock.patch.object(sql_util, "executar", lambda s: ("FAILED", "tabela não existe", [])):
        falhou = rodar_paridade("SELECT 1", "SELECT 1")
    caso("consulta que falha nos dois lados não sai igual (antes, o mesmo erro virava 'iguais: erro')",
         falhou["iguais"] == [] and set(falhou["erro"]) == {"existente", "novo"})
    caso("dia de um lado só aparece",
         comparar_paridade([{"dia": 1, "linhas": 1}, {"dia": 2, "linhas": 1}], [{"dia": 1, "linhas": 1}])["so_existente"] == 1)
    with tempfile.TemporaryDirectory() as tmp:
        pasta = pathlib.Path(tmp)
        (pasta / "linhagem.json").write_text(json.dumps({"nos": {"c.v1.fact_pend": {"papel": "fato", "pais": []}},
                                                         "entidades": {}, "genie": []}), encoding="utf-8")
        esquema = {"c.v1": ["fact_pend", "dim_data", "log_carga"], "c.v2": ["fact_pend", "dim_data"]}
        colunas = {"fact_pend": [{"name": "pendencia_sk", "type_text": "bigint"}, {"name": "valor", "type_text": "decimal(18,2)"}],
                   "dim_data": [{"name": "data_sk", "type_text": "int"}], "log_carga": [{"name": "x", "type_text": "int"}]}
        mapa_orig, carregar_orig = apelidos.MAPA, apelidos.carregar_mapa
        try:
            apelidos.MAPA = pasta / ".local" / "origens.yml"
            apelidos.carregar_mapa = lambda caminho=None: {}
            cmd_comparar(tmp, "c.v2", "c.v1", ler_tab=lambda n: {"columns": colunas[n.split(".")[-1]]},
                         listar=lambda c, s_: esquema[f"{c}.{s_}"], agora="x")
        finally:
            apelidos.MAPA, apelidos.carregar_mapa = mapa_orig, carregar_orig
        c = json.loads((pasta / "comparacao.json").read_text(encoding="utf-8"))
        caso("com --existente, a dimensão de outra fonte entra no par e fica marcada fora da linhagem",
             {(x["existente"], x["novo"]) for x in c["pares"]} == {("c.v1.fact_pend", "c.v2.fact_pend"),
                                                                   ("c.v1.dim_data", "c.v2.dim_data")}
             and c["fora_da_linhagem"] == ["c.v1.dim_data"] and c["novos_sem_par"] == []
             and "Fora da linhagem" in (pasta / "COMPARACAO.md").read_text(encoding="utf-8"))
    # ponta a ponta do caso do pos_venda: o dia da foto está na chave do existente e não existe no novo
    with tempfile.TemporaryDirectory() as tmp:
        pasta = pathlib.Path(tmp)
        (pasta / "linhagem.json").write_text(json.dumps({"nos": {"c.v1.fact_snap": {"papel": "fato", "pais": []},
                                                                 "c.v1.dim_data": {"papel": "dimensao", "pais": []}},
                                                         "entidades": {}, "genie": []}), encoding="utf-8")
        esquema = {"c.v1": ["fact_snap", "dim_data"], "c.v2": ["fact_snap", "dim_data"]}
        col = lambda *ns: [{"name": n, "type_text": "int"} for n in ns]
        tabelas = {"c.v1.fact_snap": {"columns": col("data_referencia_sk", "data_emissao_sk", "pendencia_id",
                                                     "valor_total_pendente"),
                                      "table_constraints": [{"primary_key_constraint": {
                                          "child_columns": ["data_referencia_sk", "pendencia_id"]}}]},
                   "c.v2.fact_snap": {"columns": col("data_extracao_sk", "data_emissao_sk", "pendencia_id",
                                                     "valor_total_pendente")},
                   "c.v1.dim_data": {"columns": col("data_sk", "ano"),
                                     "table_constraints": [{"primary_key_constraint": {"child_columns": ["data_sk"]}}]},
                   "c.v2.dim_data": {"columns": col("data_sk", "ano")}}
        mapa_orig, carregar_orig = apelidos.MAPA, apelidos.carregar_mapa
        try:
            apelidos.MAPA = pasta / ".local" / "origens.yml"
            apelidos.carregar_mapa = lambda caminho=None: {}
            cmd_comparar(tmp, "c.v2", "c.v1", ler_tab=tabelas.get, listar=lambda c, s_: esquema[f"{c}.{s_}"], agora="x")
            sem_dia = {x["novo"]: x for x in json.loads((pasta / "comparacao.json").read_text(encoding="utf-8"))["pares"]}
            md = (pasta / "COMPARACAO.md").read_text(encoding="utf-8")
            cmd_comparar(tmp, "c.v2", "c.v1", ler_tab=tabelas.get, listar=lambda c, s_: esquema[f"{c}.{s_}"], agora="x",
                         dia="data_referencia_sk:data_extracao_sk")
            com_dia = {x["novo"]: x for x in json.loads((pasta / "comparacao.json").read_text(encoding="utf-8"))["pares"]}
        finally:
            apelidos.MAPA, apelidos.carregar_mapa = mapa_orig, carregar_orig
        f, d = sem_dia["c.v2.fact_snap"], sem_dia["c.v2.dim_data"]
        caso("comparar: fato com o dia só num lado fica pendente, sem SQL de soma do período e sem a data de emissão",
             f.get("pendencia_paridade") and f["sql_existente"] is None and f["sql_novo"] is None
             and "paridade pendente" in md and "data_emissao_sk AS dia" not in md)
        caso("comparar: dimensão de datas não agrega por dia",
             "GROUP BY" not in d["sql_existente"] + d["sql_novo"] and not d.get("pendencia_paridade"))
        f = com_dia["c.v2.fact_snap"]
        caso("comparar --dia: a fato agrega pela coluna de cada lado e a dimensão segue sem dia",
             not f.get("pendencia_paridade") and "GROUP BY data_referencia_sk" in f["sql_existente"]
             and "GROUP BY data_extracao_sk" in f["sql_novo"]
             and "GROUP BY" not in com_dia["c.v2.dim_data"]["sql_existente"])
    par = lambda r, **k: {"existente": "c.v1.f", "novo": "c.v2.Fact_x", "papel": "fato", "sobreposicao": 1, "diferencas": diferencas({}, {}, {"pk": [], "fks": []}, {"pk": [], "fks": []}), "resultado": r, **k}      # noqa: E731

    def classes(p, exp=None):
        classificar_par(p, exp or {})
        return p["classes"]
    um = {"existente": {"linhas": 5, "chaves": 5, "soma_v": 9}, "novo": {"linhas": 5, "chaves": 5, "soma_v": 8}, "iguais": ["linhas", "chaves"], "diferentes": ["soma_v"]}
    dobro = {**um, "novo": {"linhas": 10, "chaves": 5, "soma_v": 18}, "diferentes": ["linhas", "soma_v"]}
    caso("comparar: diferença sem padrão é sem explicação; linha repetida é defeito nosso; dia pendente é contrato ambíguo",
         classes(par(um)) == {"soma_v": K.SEM} and set(classes(par(dobro)).values()) == {K.NOSSO}
         and classes(par(None, pendencia_paridade="x")) == {"paridade": K.AMBIGUO})
    caso("comparar: consulta que falhou e dia de um lado só também têm classe; número igual não",
         classes(par({"erro": {"novo": "x"}, "iguais": [], "diferentes": []})) == {"paridade": K.SEM}
         and classes(par({**um, "diferentes": [], "so_novo": 2})) == {"dias": K.SEM} and classes(par({**um, "diferentes": []})) == {})
    with tempfile.TemporaryDirectory() as tmp:
        arq = pathlib.Path(tmp) / "diferencas.yml"

        def lido(classe, quem="Ana"):
            arq.write_text(json.dumps({"fact_x:soma_v": {"classe": classe, "motivo": "m", "aprovado_por": quem}, "fact_x:paridade": {"classe": K.ORIGEM, "motivo": "m", "aprovado_por": "Ana"}}), encoding="utf-8")
            try:
                return ler_diferencas(tmp)
            except SystemExit:
                return None
        caso("comparar: o dono explica com cada uma das 3 classes, e as que bloqueiam são recusadas",
             all(classes(par(um), lido(c)) == {"soma_v": c} for c in K.EXPLICADAS) and not any(lido(c) for c in K.BLOQUEIAM) and lido(K.ANTIGO, "agente") is None)
        caso("comparar: número que não foi comparado não se explica", classes(par({"erro": {"novo": "x"}}), lido(K.ORIGEM)) == {"paridade": K.SEM})
        p1, p2 = par(um), par(dobro)
        classes(p1, lido(K.ANTIGO)), classes(p2)
        md = relatorio_comparacao({"gerado_em": "x", "novo": "c.v2", "existente": None, "pares": [p1, p2], "existentes_sem_par": [], "novos_sem_par": [], "genie": []})
        caso("comparar: o relatório diz a classe e quantas bloqueiam", "| soma_v | defeito no antigo | não: explicada pelo dono |" in md and "2 bloqueiam" in md)
    print(f"\n{'reprovado' if falhas else 'aprovado'}: {len(falhas)} falha(s)")
    return 1 if falhas else 0


def _opcao(nome, padrao=None):
    return sys.argv[sys.argv.index(nome) + 1] if nome in sys.argv else padrao


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "testar":
        sys.exit(cmd_testar())
    if cmd == "verificar":
        fontes = [a for a in sys.argv[2:] if re.fullmatch(r"[A-Za-z0-9_]+\.[A-Za-z0-9_]+\.[A-Za-z0-9_]+", a)]
        if not fontes or not _opcao("--saida"):
            sys.exit(__doc__)
        cmd_verificar(fontes, _opcao("--saida"), int(_opcao("--profundidade", PROFUNDIDADE)), "--ensaio" in sys.argv)
    elif cmd == "avaliar" and _opcao("--saida"):
        cmd_avaliar(_opcao("--saida"), _opcao("--schema"))
    elif cmd == "comparar" and _opcao("--saida") and _opcao("--novo"):
        cmd_comparar(_opcao("--saida"), _opcao("--novo"), _opcao("--existente"), "--executar" in sys.argv,
                     dia=_opcao("--dia"))
    else:
        sys.exit(__doc__)

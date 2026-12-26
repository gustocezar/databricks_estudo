#!/usr/bin/env python3
"""Aplica a camada semântica do domínio Pós-venda no Unity Catalog (Discover), a partir de ontologia.py.

  python3 aplicar_semantica.py            governed tags, domínio + subdomínios, tags, certificação, Pages e Wikis
  python3 aplicar_semantica.py --so-tags  só as tags (schemas, tabelas, colunas e certificação)
  python3 aplicar_semantica.py --nivel N0 sem privilégio de plataforma (P43): não cria tags governadas, domínio nem Pages;
                                          as chaves entram como tags simples (basta APPLY TAG ou ser dono), e as Wikis
                                          seguem; o glossário fica em ontologia.glossario
  python3 aplicar_semantica.py --simular  não grava nada: mostra o plano (tags, Wikis) e quais chaves são governadas aqui

Usa só APIs REST de metadados (sem warehouse). Idempotente: procura antes de criar e atualiza o que já existe.
Lê a lista de tabelas/colunas de auditoria_metadados.json (rode auditar_metadados.py antes).
"""
import concurrent.futures as cf
import json
import pathlib
import ssl
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

import dominios

AQUI = pathlib.Path(__file__).resolve().parent
DOMINIO = dominios.escolher()           # --dominio <nome> (padrão pos_venda); D-011 do piloto C08
O = dominios.conteudo(DOMINIO)
PERFIL, HOST = "dbx-workshop", "https://dbc-15c48c79-7aa2.cloud.databricks.com"
CTX = ssl.create_default_context(cafile="/etc/ssl/cert.pem" if pathlib.Path("/etc/ssl/cert.pem").exists() else None)
PRINCIPAIS, LEGADO = DOMINIO["principais"], DOMINIO["legado"]   # legado: medalhão antigo, dado pessoal e deprecated
# Dado pessoal fora do catálogo do domínio (L55: a marcação segue o dado). A quarentena do DQX Studio guarda a linha
# inteira de cada evento reprovado, com CPF e e-mail, na row_data. Decisão do dono em 02/12/2026 (item C16): só a tag,
# sem máscara. A tabela é do app; se o app recriar a tabela, esta lista devolve a tag na próxima rodada.
DADO_PESSOAL_FORA_DO_DOMINIO = getattr(O, "DADO_PESSOAL_EXTRA",
                                       [("main.dqx_studio.dq_quarantine_records", "row_data", "identificacao")])
_TOKEN = [None]
N0 = "--nivel" in sys.argv and sys.argv[sys.argv.index("--nivel") + 1] == "N0"      # P43
SIMULAR = "--simular" in sys.argv
NOME = getattr(O, "NOME", "Pós-venda")   # nome do domínio no texto das Wikis


def token(renovar=False):
    if renovar or not _TOKEN[0]:
        _TOKEN[0] = json.loads(subprocess.check_output(["databricks", "auth", "token", "--profile", PERFIL, "-o", "json"]))["access_token"]
    return _TOKEN[0]


def api(metodo, caminho, corpo=None, params=None, tentativas=6):
    url = HOST + caminho + ("?" + urllib.parse.urlencode(params, safe=",") if params else "")
    for i in range(tentativas):
        req = urllib.request.Request(url, method=metodo, data=None if corpo is None else json.dumps(corpo).encode(),
                                     headers={"Authorization": f"Bearer {token()}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=60, context=CTX) as r:
                txt = r.read().decode()
                return r.status, json.loads(txt) if txt else {}
        except urllib.error.HTTPError as e:
            txt = e.read().decode(errors="ignore")
            if e.code == 401 and i < tentativas - 1:
                token(renovar=True)
                continue
            if e.code in (429, 500, 502, 503, 504) and i < tentativas - 1:
                time.sleep(2 * (i + 1))
                continue
            try:
                return e.code, json.loads(txt)
            except Exception:
                return e.code, {"message": txt[:300]}
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            time.sleep(3 * (i + 1))
    return 0, {"message": "rede indisponível"}


def paginar(caminho, chave, params=None):
    out, tok = [], None
    while True:
        p = dict(params or {})
        if tok:
            p["page_token"] = tok
        st, r = api("GET", caminho, params=p)
        if st != 200:
            raise RuntimeError(f"GET {caminho}: {st} {r}")
        out += r.get(chave, [])
        tok = r.get("next_page_token")
        if not tok:
            return out


# ---------------------------------------------------------------------------------------------------- governed tags
def garantir_tag_policy(tag_key, descricao):
    r = subprocess.run(["databricks", "tag-policies", "get-tag-policy", tag_key, "--profile", PERFIL, "-o", "json"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode == 0:
        return "existente"
    r = subprocess.run(["databricks", "tag-policies", "create-tag-policy", tag_key, "--description", descricao,
                        "--profile", PERFIL, "-o", "json"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise RuntimeError(f"tag policy {tag_key}: {r.stderr.strip()[:300]}")
    return "criada"


def garantir_valores_tag(tag_key, valores):
    """Governed tag sem lista de valores recusa qualquer valor: garante os valores permitidos.

    Só acrescenta: a mesma tag (domain, data_owner...) serve a vários domínios, e um domínio não apaga o valor do outro."""
    r = subprocess.run(["databricks", "tag-policies", "get-tag-policy", tag_key, "--profile", PERFIL, "-o", "json"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    atuais = {v.get("name") for v in json.loads(r.stdout or "{}").get("values", [])}
    if set(valores) <= atuais:
        return "valores ok"
    corpo = {"tag_key": tag_key, "values": [{"name": v} for v in sorted(atuais | set(valores))]}
    r = subprocess.run(["databricks", "tag-policies", "update-tag-policy", tag_key, "values", "--json", json.dumps(corpo),
                        "--profile", PERFIL, "-o", "json"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise RuntimeError(f"valores da tag {tag_key}: {r.stderr.strip()[:300]}")
    return f"valores definidos {sorted(valores)}"


# ---------------------------------------------------------------------------------------------------- domínios
def garantir_dominio(tag_key, subtitle, description, uid, pai=None, icon=None):
    params = {"parent_domain_id": pai} if pai else None
    existente = next((d for d in paginar("/api/2.0/domains", "domains", params) if d.get("tag_key") == tag_key), None)
    corpo = {"subtitle": subtitle, "description": description, "business_owner_ids": [uid], "technical_owner_ids": [uid]}
    if icon:
        corpo["icon"] = icon
    if existente:
        mask = ",".join(corpo)
        st, r = api("PATCH", f"/api/2.0/{existente['name']}", corpo, {"update_mask": mask})
        if st != 200:
            raise RuntimeError(f"atualizar domínio {tag_key}: {st} {r}")
        return r, "atualizado"
    corpo["tag_key"] = tag_key
    if pai:
        corpo["parent_domain_id"] = pai
    st, r = api("POST", "/api/2.0/domains", corpo)
    if st != 200:
        raise RuntimeError(f"criar domínio {tag_key}: {st} {r}")
    return r, "criado"


# ---------------------------------------------------------------------------------------------------- tags em entidades
def aplicar_tag(tipo, nome, chave, valor=None):
    corpo = {"entity_type": tipo, "entity_name": nome, "tag_key": chave}
    if valor is not None:
        corpo["tag_value"] = valor
    for tentativa in range(4):
        st, r = api("POST", "/api/2.1/unity-catalog/entity-tag-assignments", corpo)
        msg = json.dumps(r)
        # valor recém-incluído na governed tag leva alguns segundos para valer (L47): espera e repete
        if not (st == 400 and "is not an allowed value" in msg):
            break
        time.sleep(5 * (tentativa + 1))
    if st == 200:
        return "criada"
    if st in (400, 409) and ("ALREADY_EXISTS" in msg or "already exists" in msg.lower() or "already assigned" in msg.lower()):
        if valor is None:
            return "existente"
        caminho = (f"/api/2.1/unity-catalog/entity-tag-assignments/{tipo}/{urllib.parse.quote(nome, safe='.')}"
                   f"/tags/{urllib.parse.quote(chave, safe='')}")
        st2, r2 = api("PATCH", caminho, {"tag_value": valor}, {"update_mask": "tag_value"})
        return "atualizada" if st2 == 200 else f"erro {st2} {json.dumps(r2)[:160]}"
    return f"erro {st} {msg[:160]}"


def tags_dado_pessoal(tab):
    """Classe técnica (class.*) e marcação legível de dado pessoal (LGPD) das colunas, e o resumo na tabela."""
    t, cats = [], set()
    for c in tab["colunas"]:
        for classe in O.CLASSIFICACAO.get(c["nome"], []):
            t.append(("columns", f"{tab['nome']}.{c['nome']}", classe, None))
        cat = O.categoria_dado_pessoal(c["nome"])
        if cat:
            t.append(("columns", f"{tab['nome']}.{c['nome']}", "dado_pessoal", cat))
            cats.add(cat)
    if cats:
        t.append(("tables", tab["nome"], "contem_dado_pessoal", "sim"))
    if "sensivel" in cats:
        t.append(("tables", tab["nome"], "contem_dado_sensivel", "sim"))
    return t


def plano_de_tags(audit, sub_tag):
    """Lista de (tipo, nome, chave, valor) para schemas, tabelas, colunas e certificação.

    Schemas legados (*_sql, *_ldp) recebem as tags de dado pessoal e, desde 02/12/2026 (decisão do dono, item C04), a
    certificação deprecated: continuam fora da ontologia (sem domínio nem camada), quem os consulta vê onde há dado
    pessoal, e o Catalog Explorer e a Genie mostram que não são mais mantidos. Nada é apagado; o medalhão segue pausado.
    """
    t = []
    for s in audit["schemas"]:
        if s["nome"] in LEGADO:
            for tab in s["tabelas"]:
                t += tags_dado_pessoal(tab)
                if not tab["nome"].split(".")[-1].startswith(("__", "event_log_")):   # tabela interna do Lakeflow fica de fora
                    t.append(("tables", tab["nome"], "system.certification_status", "deprecated"))
            continue
        if s["nome"] not in PRINCIPAIS:
            continue
        fq_s = f"{O.CAT}.{s['nome']}"
        t.append(("schemas", fq_s, O.DOMINIO["tag_key"], None))                  # domínio (herdado pelas tabelas)
        t.append(("schemas", fq_s, "camada", O.CAMADA_SCHEMA[s["nome"]]))
        t.append(("schemas", fq_s, "domain", O.DOMINIO_PADRAO))                    # domínio, chave padrão sem acento
        for tab in s["tabelas"]:
            t.append(("tables", tab["nome"], "domain", O.DOMINIO_PADRAO))
            t.append(("tables", tab["nome"], "data_owner", O.RESPONSAVEL))
            w = O.W.get(tab["nome"])
            if not w or not w["sub"]:   # sem Wiki ou sem subdomínio nela: pelo schema ou pela tabela (O.SUB_SEM_WIKI)
                curto = tab["nome"].split(".", 1)[1]
                sub = O.SUB_SEM_WIKI_TABELA.get(curto) or O.SUB_SEM_WIKI.get(s["nome"])
                if sub:
                    t.append(("tables", tab["nome"], sub_tag[sub], None))
                    t.append(("tables", tab["nome"], "subject_area", sub))
            if w:
                if w["sub"]:
                    t.append(("tables", tab["nome"], sub_tag[w["sub"]], None))   # subdomínio
                    t.append(("tables", tab["nome"], "subject_area", w["sub"]))  # subdomínio, chave padrão sem acento
                t.append(("tables", tab["nome"], "tipo_ativo", w["tipo"]))
                if w.get("entidade"):
                    t.append(("tables", tab["nome"], "entidade", w["entidade"]))
            freq = O.ATUALIZACAO_TABELA.get(tab["nome"].split(".", 1)[1])   # sob_demanda: ontologia e catálogo de regras
            padrao = getattr(O, "ATUALIZACAO_PADRAO", None) or ("diaria" if s["nome"] not in ("landing", "fonte") else "carga_unica")
            t.append(("tables", tab["nome"], "atualizacao", freq or padrao))
            if tab["nome"] in O.CERTIFICADAS:
                t.append(("tables", tab["nome"], "system.certification_status", "certified"))
            t += tags_dado_pessoal(tab)
    for tabela, coluna, categoria in DADO_PESSOAL_FORA_DO_DOMINIO:
        t.append(("columns", f"{tabela}.{coluna}", "dado_pessoal", categoria))
        t.append(("tables", tabela, "contem_dado_pessoal", "sim"))
    return t


# ---------------------------------------------------------------------------------------------------- Pages e Wikis
def aplicar_pages(dominio_por_sub):
    existentes = {p["display_name"]: p for p in paginar("/api/2.0/knowledge/pages", "pages")}
    res = []
    for p in O.PAGES:
        corpo = {"display_name": p["titulo"], "body": p["corpo"].strip(), "synonyms": p["sinonimos"],
                 "description": p["descricao"], "state": "PUBLISHED"}
        atual = existentes.get(p["titulo"])
        if atual:
            st, r = api("PATCH", f"/api/2.0/knowledge/{atual['name']}", corpo,
                        {"update_mask": "body,description,synonyms,state"})
            res.append((p["titulo"], "atualizada" if st == 200 else f"erro {st} {json.dumps(r)[:200]}"))
        else:
            corpo["domain"] = dominio_por_sub[p["sub"]]
            st, r = api("POST", "/api/2.0/knowledge/pages", corpo)
            res.append((p["titulo"], "criada" if st == 200 else f"erro {st} {json.dumps(r)[:200]}"))
    return res


def corpo_wiki(nome, w, colunas_pii):
    pages = "\n".join(f"- **{p}** (Page do domínio {NOME})" for p in w["pages"])
    pii = ""
    if colunas_pii:
        pii = (f"\n## Dados pessoais (LGPD)\n{len(colunas_pii)} colunas têm tag de classificação `class.*` "
               f"({', '.join(sorted(colunas_pii)[:8])}{'...' if len(colunas_pii) > 8 else ''}). "
               "Use em análises agregadas; não liste esses valores em respostas ou relatórios.\n")
    return f"""## Para que serve
{w['proposito']}

## Grão e chave
{w['grao']}

## Atualização e linhagem
{w['atualizacao']}

## Qualidade
{w['qualidade']}
{pii}
## Pode
- {w['pode']}

## Não pode
- {w['nao_pode']}

## Exemplo de consulta
```sql
{w['exemplo']}
```

## Conceitos relacionados
{pages}

Domínio **{NOME}**{(' · subdomínio **' + O.SUB[w['sub']]['nome'] + '**') if w['sub'] else ''} · dados sintéticos para demonstração."""


# pasta dos documentos do modelo de dados do domínio (no pos_venda, docs/modelo_dados)
PASTA_MODELO = (DOMINIO["modelo_docs"].relative_to(dominios.RAIZ).as_posix() if "modelo_docs" in DOMINIO
                else "docs/modelo_dados")


def secao_modelo(nome, modelo):
    """Chave, relacionamentos e linhagem do ativo, de governanca/modelo_dados.json (gerado por modelo_dados.py)."""
    m = modelo.get(nome)
    if not m:
        return ""
    curto = lambda t: t if not t.startswith(f"{O.CAT}.") else t[len(O.CAT) + 1:]
    eu = curto(nome)
    if m["chave"]:
        chave = ", ".join(f"`{c}`" for c in m["chave"]) + f" ({m['chave_origem']}{'; ' + m['chave_nota'] if m.get('chave_nota') else ''})"
    else:
        chave = "sem chave única: visão agregada ou métrica"
    rel = []
    for r in m["relacoes"]:
        outro, sentido = (r["para"], "→") if r["de"] == eu else (r["de"], "←")
        rel.append(f"- {sentido} `{outro}` por {', '.join(r['colunas_de'] if sentido == '→' else r['colunas_para'])} "
                   f"({r['card']}, {r['tipo']}): {r['frase']}")
    vem = ", ".join(f"`{x}`" for x in m["vem_de"]) or (f"gerada no código ({m['gerada_por']})" if m.get("gerada_por") else "—")
    vai = ", ".join(f"`{x}`" for x in m["alimenta"][:10]) or "—"
    return (f"\n\n## Chave e relacionamentos\nChave: {chave}.\n" + ("\n".join(rel) + "\n" if rel else "Sem relacionamento declarado.\n")
            + f"Modelo completo da base **{m['base']}**: `{PASTA_MODELO}/{m['base']}.md` no repositório.\n"
            + f"\n## Linhagem (Unity Catalog)\n- **Vem de:** {vem}\n- **Alimenta:** {vai}{' …' if len(m['alimenta']) > 10 else ''}\n")


def wiki_auto(t, modelo):
    """Wiki para o ativo sem Wiki escrita à mão: modelo do schema (O.WIKI_BASE) + descrição do Unity Catalog + grão."""
    schema = t["nome"].split(".")[1]
    base = O.WIKI_BASE.get(schema, O.WIKI_BASE_PADRAO)
    m = modelo.get(t["nome"], {})
    grao = (f"Uma linha por {', '.join(m['chave'])}." if m.get("chave") else "Visão agregada ou métrica, sem chave única.")
    ordem = f" ORDER BY {', '.join(m['chave'])}" if m.get("chave") else ""
    descr = (t.get("comentario") or base["proposito"]).strip()
    return dict(sub=base["sub"], descricao=descr, proposito=f"{descr} {base['proposito']}", grao=grao,
                atualizacao=base["atualizacao"], qualidade=base["qualidade"], pode=base["pode"], nao_pode=base["nao_pode"],
                exemplo=f"SELECT * FROM {t['nome']}{ordem} LIMIT 20", pages=[], tipo=None)


def aplicar_wikis(audit, simular=False):
    pii = {t["nome"]: [c["nome"] for c in t["colunas"] if c["nome"] in O.CLASSIFICACAO]
           for s in audit["schemas"] for t in s["tabelas"]}
    arq = DOMINIO["modelo"]
    modelo = ({f"{O.CAT}.{k}": v for k, v in json.loads(DOMINIO["real"](arq.read_text(encoding="utf-8"))).items()}
              if arq.exists() else {})
    alvos = {}
    for s in audit["schemas"]:
        for t in s["tabelas"]:
            curto = t["nome"].split(".")[-1]
            if curto.startswith("__materialization_") or curto.startswith("event_log_"):
                continue      # tabelas internas do Lakeflow (L80)
            alvos[t["nome"]] = O.W.get(t["nome"]) or wiki_auto(t, modelo)

    def um(nome, w):
        corpo = {"body": corpo_wiki(nome, w, pii.get(nome, [])) + secao_modelo(nome, modelo),
                 "description": w["descricao"][:1000], "state": "PUBLISHED"}
        st, r = api("PATCH", f"/api/2.0/knowledge/tables/{nome}/page", corpo, {"update_mask": "body,description,state"})
        return nome, "publicada" if st == 200 else f"erro {st} {json.dumps(r)[:200]}"

    if simular:
        return [(n, "a publicar") for n in alvos]
    with cf.ThreadPoolExecutor(6) as ex:
        return list(ex.map(lambda kv: um(*kv), alvos.items()))


# ---------------------------------------------------------------------------------------------------- principal
def fora_da_auditoria(vivas, audit):
    """N78: tabelas e schemas que existem no catálogo e não estão na auditoria. A lista das Wikis e das tags vem da
    auditoria; sem esta barreira, a tabela nova fica sem Wiki em silêncio (a tuning.publicacoes, do N68 até 08/12)."""
    conhecidas = {t["nome"] for s in audit["schemas"] for t in s["tabelas"]}
    schemas = {s["nome"] for s in audit["schemas"]}
    return sorted({f"{s}.*" for s in vivas if s not in schemas} |
                  {t for s, ts in vivas.items() if s in schemas for t in ts if t not in conhecidas})


def checar_auditoria(audit):
    cat = audit["catalogo"]["nome"]
    nomes = [x["name"] for x in paginar("/api/2.1/unity-catalog/schemas", "schemas", {"catalog_name": cat})
             if x["name"] not in ("information_schema", "default")]
    alvo = {s["nome"] for s in audit["schemas"]}
    vivas = {s: [t["full_name"] for t in paginar("/api/2.1/unity-catalog/tables", "tables",
                                                 {"catalog_name": cat, "schema_name": s, "max_results": 50})]
             for s in nomes if s in alvo or not DOMINIO["apelido"]}
    faltam = fora_da_auditoria(vivas, audit)
    if faltam:
        sys.exit(f"auditoria atrasada (N78): {len(faltam)} ativo(s) do catálogo fora de auditoria_metadados.json "
                 f"({', '.join(faltam[:5])}). Rode governanca/auditar_metadados.py e aplique de novo.")
    print(f"== auditoria em dia (N78): {sum(len(v) for v in vivas.values())} tabelas e visões em {len(vivas)} schemas")


def testar():
    audit = {"schemas": [{"nome": "a", "tabelas": [{"nome": "c.a.t1"}]}]}
    casos = [("auditoria em dia passa", fora_da_auditoria({"a": ["c.a.t1"]}, audit) == []),
             ("tabela nova fora da auditoria é achada", fora_da_auditoria({"a": ["c.a.t1", "c.a.t2"]}, audit) == ["c.a.t2"]),
             ("schema novo fora da auditoria é achado", fora_da_auditoria({"a": ["c.a.t1"], "b": ["c.b.x"]}, audit) == ["b.*"])]
    for n, ok in casos:
        print(("ok    " if ok else "FALHA ") + n)
    sys.exit(0 if all(ok for _, ok in casos) else 1)


def main():
    audit = json.loads(DOMINIO["real"](DOMINIO["auditoria"].read_text(encoding="utf-8")))
    if not SIMULAR:
        checar_auditoria(audit)
    sub_tag = {k: f"{O.DOMINIO['tag_key']}/{v['nome']}" for k, v in O.SUB.items()}
    relatorio = {}

    dominio_por_sub = {}
    if N0:
        print("== N0 (P43): sem tags governadas, domínio e Pages; as chaves entram como tags simples; o glossário fica em "
              "ontologia.glossario")
    if "--so-tags" not in sys.argv and not N0 and not SIMULAR:
        uid = int(json.loads(subprocess.check_output(["databricks", "current-user", "me", "--profile", PERFIL, "-o", "json"]))["id"])
        print("== governed tags do domínio")
        print("  ", O.DOMINIO["tag_key"], garantir_tag_policy(O.DOMINIO["tag_key"], O.DOMINIO["description"][:250]))
        for k, tg in sub_tag.items():
            print("  ", tg, garantir_tag_policy(tg, O.SUB[k]["description"][:250]))
        print("== domínio e subdomínios")
        dom, acao = garantir_dominio(O.DOMINIO["tag_key"], O.DOMINIO["subtitle"], O.DOMINIO["description"], uid, icon=O.DOMINIO["icon"])
        print("  ", O.DOMINIO["tag_key"], acao, dom["name"])
        dominio_por_sub, relatorio["dominio"] = {}, dom["name"]
        for k, v in O.SUB.items():
            sd, acao = garantir_dominio(sub_tag[k], v["subtitle"], v["description"], uid, pai=dom["domain_id"])
            dominio_por_sub[k] = sd["name"]
            print("  ", sub_tag[k], acao, sd["name"])
        relatorio["subdominios"] = dominio_por_sub

    if not N0 and not SIMULAR:
        print("== governed tags de dado pessoal (LGPD) e de domínio/responsável (chaves padrão)")
        valores = {**O.VALORES_DADO_PESSOAL, **O.VALORES_DOMINIO_PADRAO}
        for chave, descricao in {**O.TAG_DADO_PESSOAL, **O.TAG_DOMINIO_PADRAO}.items():
            print("  ", chave, garantir_tag_policy(chave, descricao[:250]), "|", garantir_valores_tag(chave, valores[chave]))
    print("== tags (domínio nos schemas, camada, subdomínio, tipo, entidade, certificação, classificação LGPD, dado pessoal)")
    plano = plano_de_tags(audit, sub_tag)
    if N0:   # as tags do domínio e dos subdomínios só existem como tags governadas ligadas ao domínio do Discover
        so_dominio = {O.DOMINIO["tag_key"], *sub_tag.values()}
        fora = [x for x in plano if x[2] in so_dominio]
        plano = [x for x in plano if x[2] not in so_dominio]
        print(f"   N0: {len(fora)} tags de domínio e subdomínio ficam de fora (pedem o domínio do Discover)")
    if SIMULAR:
        st, r = api("GET", "/api/2.1/tag-policies")
        governadas = {x["tag_key"] for x in (r or {}).get("tag_policies", [])} if st == 200 else set()
        por_chave = {}
        for _, _, chave, _ in plano:
            por_chave[chave] = por_chave.get(chave, 0) + 1
        gov = sum(n for k, n in por_chave.items() if k in governadas or k.startswith(("class.", "system.")))
        print(f"   simulação: {len(plano)} tags em {len(por_chave)} chaves; {gov} usam chave governada neste workspace "
              f"(no N0, atribuir pede ASSIGN na tag) e {len(plano) - gov} são tags simples")
        for k, n in sorted(por_chave.items(), key=lambda kv: -kv[1]):
            print(f"     {n:>5}  {k}{'  (governada aqui)' if k in governadas or k.startswith(('class.', 'system.')) else ''}")
        w = aplicar_wikis(audit, simular=True)
        print(f"   simulação: {len(w)} Wikis a publicar; Pages: {'nenhuma (N0)' if N0 else len(O.PAGES)}")
        sys.exit(0)
    with cf.ThreadPoolExecutor(12) as ex:
        resultados = list(ex.map(lambda t: (t, aplicar_tag(*t)), plano))
    resumo = {}
    for (tipo, _, chave, _), res in resultados:
        k = (tipo, "erro" if res.startswith("erro") else res)
        resumo[k] = resumo.get(k, 0) + 1
    for k, n in sorted(resumo.items()):
        print(f"   {k[0]:<8} {k[1]:<11} {n}")
    erros = [(t, r) for t, r in resultados if r.startswith("erro")]
    for t, r in erros[:10]:
        print("   ERRO", t, r)
    relatorio["tags"] = {f"{a}|{b}": n for (a, b), n in resumo.items()}

    if "--so-tags" not in sys.argv and not N0:
        print("== Pages")
        relatorio["pages"] = aplicar_pages(dominio_por_sub)
        for t, r in relatorio["pages"]:
            print(f"   {r:<11} {t}")
    if "--so-tags" not in sys.argv:
        print("== Wikis")
        relatorio["wikis"] = aplicar_wikis(audit)
        ok = sum(1 for _, r in relatorio["wikis"] if r == "publicada")
        print(f"   publicadas: {ok}/{len(relatorio['wikis'])}")
        for n, r in relatorio["wikis"]:
            if r != "publicada":
                print("  ", r, n)
    if "--so-tags" in sys.argv:
        # o registro descreve a aplicação inteira (domínio, Pages e Wikis): uma rodada só de tags não o regrava (L138)
        print(f"   --so-tags: {DOMINIO['semantica_aplicada'].name} mantido (registro da aplicação completa)")
    else:
        DOMINIO["semantica_aplicada"].write_text(
            DOMINIO["anon"](json.dumps(relatorio, indent=2, ensure_ascii=False, default=str)), encoding="utf-8")
    sys.exit(1 if erros else 0)


if __name__ == "__main__":
    if "testar" in sys.argv[1:2]:
        testar()
    main()

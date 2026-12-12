"""Acesso mínimo à Genie por permissões, sem máscara (C01, caminho A, decisão do dono em 05/12/2026).

O acesso é por grupo: quem vai usar a Genie entra no grupo `GRUPO`, e só isso. O grupo é a única fonte de quem tem
acesso, e recebe só o que os 2 espaços leem:
- no workspace, direto no grupo: `CAN_USE` no warehouse e `CAN_RUN` nos 2 espaços;
- no Unity Catalog: `USE CATALOG` no pos_venda, `USE SCHEMA` nos schemas das fontes (sem SELECT no schema), `SELECT`
  em cada fonte dos espaços (metric views, a view `ontologia.pendencia` e a tabela de barrados) e `EXECUTE` em cada
  função.

O Unity Catalog só aceita grupo da CONTA, e o Free Edition só cria grupo do workspace (L133). Enquanto for assim, o
`aplicar` lê os membros do grupo e repassa a cada um as permissões do Unity Catalog; rode-o depois de pôr alguém no
grupo. Ele só adiciona: quem sai do grupo perde o warehouse e os espaços na hora, e o `conferir` aponta quem ficou com
permissão no Unity Catalog sem estar no grupo, para revogar. Quando houver grupo da conta, as permissões vão direto
para ele e o repasse sai.

As fontes saem de `governanca/genie/analista.json` e `diretor.json` (gerados por `genie.py`), então um espaço com fonte
nova muda o plano sozinho. O espaço da descoberta (`descoberta.json`, C29 opção A, 12/12/2026) lê a bronze e o cadastro
e fica FORA do grupo: ele não está em `ESPACOS`, e o `testar` prova que nenhuma fonte dele entra no plano, mesmo com o
id dele no `espacos.json`. A proteção é pelo caminho de acesso: o grupo não recebe nada nas tabelas da bronze, da
silver e da gold que têm CPF, nome e contato. Por isso `conferir` recusa o plano se alguma fonte tiver coluna marcada
com `dado_pessoal` ou `class.*`, ou tabela marcada com `contem_dado_pessoal`.

Tudo é pela API (Unity Catalog, permissões e SCIM): não usa o warehouse nem a cota.

Uso:
    python3 governanca/acesso_genie.py gerar      # grava governanca/acesso_genie.json (sem rede)
    python3 governanca/acesso_genie.py conferir   # tags das fontes e o que cada membro do grupo já tem (só leitura)
    python3 governanca/acesso_genie.py aplicar    # permissões do grupo e repasse aos membros (muda o workspace)
    python3 governanca/acesso_genie.py testar     # testes sem rede
"""
import json
import pathlib
import subprocess
import sys

RAIZ = pathlib.Path(__file__).resolve().parent
GENIE = RAIZ / "genie"
SAIDA = RAIZ / "acesso_genie.json"
PERFIL = "dbx-workshop"
# grupo do workspace (criado em 05/12): vale direto no warehouse e nos espaços; no Unity Catalog, por repasse (L133)
GRUPO = "genie_pos_venda_leitores"
WAREHOUSE = "5f010b8396e591fb"
ESPACOS = ("analista", "diretor")   # só estes vão para o grupo; o da descoberta (C29) nunca entra
TAGS_COLUNA_PROIBIDAS = ("dado_pessoal",)
PREFIXOS_COLUNA_PROIBIDOS = ("class.",)
TAGS_TABELA_PROIBIDAS = ("contem_dado_pessoal", "contem_dado_sensivel")


def ler_espaco(dados):
    """Fontes (tabelas, views, metric views) e funções de um espaço gerado por genie.py."""
    s = dados.get("serialized_space", dados)
    if isinstance(s, str):
        s = json.loads(s)
    fontes = []
    for lista in s.get("data_sources", {}).values():
        if isinstance(lista, list):
            fontes += [x["identifier"] for x in lista if x.get("identifier")]
    funcoes = [f.get("identifier") or f.get("name") for f in s.get("instructions", {}).get("sql_functions", [])]
    return sorted(set(fontes)), sorted({f for f in funcoes if f})


def montar_plano(espacos, ids):
    """espacos: {nome: (fontes, funcoes)}; ids: {nome: space_id}."""
    fontes = sorted({f for fs, _ in espacos.values() for f in fs})
    funcoes = sorted({f for _, fn in espacos.values() for f in fn})
    nomes = fontes + funcoes
    catalogos = sorted({n.split(".")[0] for n in nomes})
    schemas = sorted({".".join(n.split(".")[:2]) for n in nomes})
    grants = [("catalog", c, ["USE_CATALOG"]) for c in catalogos]
    grants += [("schema", s, ["USE_SCHEMA"]) for s in schemas]
    grants += [("table", f, ["SELECT"]) for f in fontes]
    grants += [("function", f, ["EXECUTE"]) for f in funcoes]
    return {
        "grupo": GRUPO,
        "decisao": "C01, caminho A (permissões, sem máscara), 05/12/2026",
        "grants": [{"tipo": t, "nome": n, "privilegios": p} for t, n, p in grants],
        "warehouse": {"id": WAREHOUSE, "permissao": "CAN_USE"},
        "espacos": [{"nome": e, "id": ids[e], "permissao": "CAN_RUN"} for e in sorted(espacos)],
        "fontes": fontes,
        "funcoes": funcoes,
    }


def carregar_plano(ids=None):
    ids = ids if ids is not None else json.loads((GENIE / "espacos.json").read_text())
    espacos = {e: ler_espaco(json.loads((GENIE / f"{e}.json").read_text())) for e in ESPACOS}
    return montar_plano(espacos, ids)


def cli(*args, ok_vazio=False):
    r = subprocess.run(["databricks", *args, "--profile", PERFIL, "-o", "json"], capture_output=True, text=True)
    if r.returncode:
        if ok_vazio:
            return None
        raise RuntimeError(f"databricks {' '.join(args[:3])}: {r.stderr.strip()[:300]}")
    return json.loads(r.stdout) if r.stdout.strip() else None


def tags(tipo, nome):
    d = cli("entity-tag-assignments", "list", tipo, nome) or []
    d = d if isinstance(d, list) else d.get("tag_assignments", [])
    return {x["tag_key"]: x.get("tag_value") for x in d}


def proibidas(tags_coluna):
    return sorted(k for k in tags_coluna
                  if k in TAGS_COLUNA_PROIBIDAS or k.startswith(PREFIXOS_COLUNA_PROIBIDOS))


def achados_fonte(nome, tags_tabela, colunas):
    """colunas: {coluna: tags}. Devolve a lista de achados que barram o plano."""
    achados = [f"{nome}: tabela com {k}" for k in sorted(tags_tabela) if k in TAGS_TABELA_PROIBIDAS]
    for c, t in sorted(colunas.items()):
        if proibidas(t):
            achados.append(f"{nome}.{c}: {', '.join(proibidas(t))}")
    return achados


def membros_usuarios(grupo, usuarios):
    """userName (minúsculo) de cada membro do grupo que é usuário; ignora grupos e service principals aninhados."""
    por_id = {u["id"]: u.get("userName", "").lower() for u in usuarios}
    return sorted({por_id[m["value"]] for m in (grupo.get("members") or []) if m.get("value") in por_id})


def pessoas(grupo=None):
    grupo = grupo or grupo_existente()
    return membros_usuarios(grupo, cli("users", "list") or []) if grupo else []


def privilegios_de(tipo, nome):
    d = cli("grants", "get", tipo, nome, ok_vazio=True) or {}
    return {a.get("principal", "").lower(): set(a.get("privileges", [])) for a in d.get("privilege_assignments", [])}


def faltas(plano, lista, lidos):
    """lidos: {(tipo, nome): {principal: privilégios}}. Devolve {pessoa: [(tipo, nome, faltando)]}."""
    r = {}
    for p in lista:
        for g in plano["grants"]:
            falta = sorted(set(g["privilegios"]) - lidos[(g["tipo"], g["nome"])].get(p, set()))
            if falta:
                r.setdefault(p, []).append((g["tipo"], g["nome"], falta))
    return r


def conferir(plano):
    achados = []
    for f in plano["fontes"]:
        info = cli("tables", "get", f)
        colunas = {c["name"]: tags("columns", f"{f}.{c['name']}") for c in info.get("columns", [])}
        a = achados_fonte(f, tags("tables", f), colunas)
        print(f"  {f}: {info.get('table_type')}, {len(colunas)} colunas, {'ok' if not a else 'BARRA'}")
        achados += a
    grupo = grupo_existente()
    print(f"  grupo {GRUPO}: {'existe, ' + str(len(grupo.get('members') or [])) + ' membro(s)' if grupo else 'não existe'}")
    lista = pessoas(grupo)
    lidos = {(g["tipo"], g["nome"]): privilegios_de(g["tipo"], g["nome"]) for g in plano["grants"]}
    f = faltas(plano, lista, lidos)
    # sem e-mail na saída: só contagens (a saída pode ir para relatório ou CHANGELOG)
    print(f"  membros do grupo: {len(lista)}; com tudo no Unity Catalog: {len(lista) - len(f)}; com falta: {len(f)}")
    fontes = {(g["tipo"], g["nome"]) for g in plano["grants"] if g["tipo"] in ("table", "function")}
    fora = {p for k, v in lidos.items() if k in fontes for p in v} - set(lista)
    print(f"  principais com permissão nas fontes e fora do grupo (o dono das fontes incluído): {len(fora)}")
    return achados


def grupo_existente():
    # lista tudo e compara aqui: o --filter do SCIM devolveu [] com o grupo existente (05/12), e o aplicar criaria outro
    r = [g for g in (cli("groups", "list") or []) if g.get("displayName") == GRUPO]
    return r[0] if r else None


def aplicar(plano):
    achados = conferir(plano)
    if achados:
        raise SystemExit("recusado: fonte com dado pessoal\n  " + "\n  ".join(achados))
    grupo = grupo_existente()
    if not grupo:
        raise SystemExit(f"recusado: o grupo local {GRUPO} não existe no workspace")
    for i, p in enumerate(pessoas(grupo), 1):
        for g in plano["grants"]:
            corpo = {"changes": [{"principal": p, "add": g["privilegios"]}]}
            cli("grants", "update", g["tipo"], g["nome"], "--json", json.dumps(corpo))
        print(f"  membro {i}: {len(plano['grants'])} permissões repassadas no Unity Catalog")
    acl = lambda p: json.dumps({"access_control_list": [{"group_name": GRUPO, "permission_level": p}]})
    cli("permissions", "update", "warehouses", plano["warehouse"]["id"], "--json", acl("CAN_USE"))
    print(f"  warehouse {plano['warehouse']['id']}: CAN_USE")
    for e in plano["espacos"]:
        cli("permissions", "update", "genie", e["id"], "--json", acl(e["permissao"]))
        print(f"  espaço {e['nome']}: {e['permissao']}")


def testar():
    espaco = {"serialized_space": json.dumps({
        "data_sources": {"metric_views": [{"identifier": "c.o.mv"}], "tables": [{"identifier": "c.g.t"}]},
        "instructions": {"sql_functions": [{"identifier": "c.r.f"}]}})}
    fontes, funcoes = ler_espaco(espaco)
    assert fontes == ["c.g.t", "c.o.mv"] and funcoes == ["c.r.f"], (fontes, funcoes)
    p = montar_plano({"a": (fontes, funcoes), "b": (["c.o.mv"], [])}, {"a": "1", "b": "2"})
    tipos = [(g["tipo"], g["nome"]) for g in p["grants"]]
    assert tipos == [("catalog", "c"), ("schema", "c.g"), ("schema", "c.o"), ("schema", "c.r"),
                     ("table", "c.g.t"), ("table", "c.o.mv"), ("function", "c.r.f")], tipos
    # nenhum SELECT em schema ou catálogo: o grupo só lê as fontes nomeadas
    assert all("SELECT" not in g["privilegios"] for g in p["grants"] if g["tipo"] in ("catalog", "schema"))
    assert [e["id"] for e in p["espacos"]] == ["1", "2"]
    assert achados_fonte("t", {"domain": "x"}, {"a": {}, "b": {"comment": "x"}}) == []
    assert achados_fonte("t", {}, {"cpf": {"dado_pessoal": "identificacao"}}) == ["t.cpf: dado_pessoal"]
    assert achados_fonte("t", {}, {"cpf": {"class.br_cpf": ""}}) == ["t.cpf: class.br_cpf"]
    assert achados_fonte("t", {"contem_dado_pessoal": "sim"}, {}) == ["t: tabela com contem_dado_pessoal"]
    # o plano real sai dos espaços gerados e não inclui nenhuma tabela da bronze nem da silver
    real = carregar_plano()
    assert real["fontes"] and all(".bronze." not in f and ".silver." not in f for f in real["fontes"]), real["fontes"]
    # C29, opção A: o espaço da descoberta (bronze e cadastro) fica fora do grupo, mesmo com o id no espacos.json
    sys.path.insert(0, str(RAIZ))
    import genie
    assert set(genie.FORA_DO_GRUPO) == {"descoberta"} and not set(genie.FORA_DO_GRUPO) & set(ESPACOS)
    desc_fontes, _ = ler_espaco(json.loads((GENIE / "descoberta.json").read_text()))
    assert any(".bronze." in f for f in desc_fontes), desc_fontes
    com_desc = carregar_plano({"analista": "1", "diretor": "2", "descoberta": "3"})
    assert not set(desc_fontes) & set(com_desc["fontes"]), desc_fontes
    assert [e["nome"] for e in com_desc["espacos"]] == ["analista", "diretor"]
    assert all(".bronze." not in g["nome"] and ".fonte." not in g["nome"] for g in com_desc["grants"])
    if SAIDA.exists():   # o plano gravado (o que o aplicar usa) também
        gravado = json.loads(SAIDA.read_text())
        assert not set(desc_fontes) & set(gravado["fontes"]) and "descoberta" not in {e["nome"] for e in gravado["espacos"]}
    grupo = {"members": [{"value": "1"}, {"value": "9"}, {"value": "2"}]}  # 9: grupo ou service principal aninhado
    assert membros_usuarios(grupo, [{"id": "1", "userName": "B@x.com"}, {"id": "2", "userName": "a@x.com"}]) == \
        ["a@x.com", "b@x.com"]
    lidos = {(g["tipo"], g["nome"]): {} for g in p["grants"]}
    lidos[("catalog", "c")] = {"a@x.com": {"USE_CATALOG"}}
    f = faltas(p, ["a@x.com"], lidos)
    assert len(f["a@x.com"]) == len(p["grants"]) - 1 and ("catalog", "c", ["USE_CATALOG"]) not in f["a@x.com"]
    assert faltas(p, [], lidos) == {}
    print("testar ok: 13 casos")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "testar":
        testar()
    elif cmd == "gerar":
        SAIDA.write_text(json.dumps(carregar_plano(), ensure_ascii=False, indent=2) + "\n")
        print(f"gravado {SAIDA.relative_to(RAIZ.parent)}")
    elif cmd == "conferir":
        a = conferir(carregar_plano())
        print("conferência: " + ("ok, nenhuma fonte com dado pessoal" if not a else "BARRA\n  " + "\n  ".join(a)))
        sys.exit(1 if a else 0)
    elif cmd == "aplicar":
        aplicar(carregar_plano())
    else:
        print(__doc__)
        sys.exit(2)

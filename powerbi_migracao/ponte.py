"""Do relatório migrado à apresentação: põe os números do HTML da migração no formato que paineis_html/apresentacao.py lê. Não consulta nada.

  python3 powerbi_migracao/migrar.py apresentar <apelido> [--ficticio] [--subir "A,B"] [--descer "C"]
  python3 powerbi_migracao/ponte.py testar      casos sem rede (também dentro de `migrar.py testar`)

Grava <apelido>/apresentacao/ (painel.yml e dados.json); daí em diante, `apresentacao.py sugerir|gerar|conferir` nessa pasta.

O que a ponte garante:
- vale o relatório sem filtro de tela, e o rodapé de cada slide diz isso, com o período e o filtro que o Power BI tinha salvo; homologação reprovada não vira apresentação, e sem homologação o rodapé de cada slide diz isso;
- as fichas de indicador deste projeto não entram: o indicador de mesmo nome noutra empresa pode ter outra conta. A definição é a do Power BI;
- quem diz se é bom subir ou descer é a pessoa (--subir e --descer, pelo nome do indicador); sem isso, não há conquista nem alerta;
- mês, ano ou dia em andamento aparece no gráfico e fica fora da comparação;
- visual que a apresentação não sabe mostrar, ou que falha nas regras do painel, fica de fora com o motivo."""
from __future__ import annotations

import datetime as dt
import json
import pathlib
import re
import sys
import tempfile

import yaml

AQUI = pathlib.Path(__file__).resolve().parent
for p in (AQUI, AQUI.parent / "governanca", AQUI.parent / "paineis_html"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
import dax  # noqa: E402
import homologar as H  # noqa: E402
import migrar as M  # noqa: E402
import desenho as Q  # noqa: E402
import painel_html as P  # noqa: E402

PASTA = "apresentacao"
FORMAS = {"linha": "linha", "area": "linha", "barra": "barra", "barra_h": "barra_h", "pizza": "barra_h", "cascata": "cascata", "calor": "calor", "meta": "meta",
          "multiplos": "multiplos", "tendencia": "tendencia"}
EM_BRANCO = "(Em branco)"
MAX_CORTES = 12            # tabela com mais itens por período que isso não vira lista de indicadores
DIA = re.compile(r"\d{4}-\d{2}-\d{2}")


def formato(c: dict) -> str:
    f = c.get("f") or {}
    if f.get("t") == "percentual":
        return "percentual"
    if f.get("t") != "numero":
        return "texto"
    return "moeda" if (f.get("pre") or "").strip() == "R$" else "quantidade" if f.get("casas") == 0 else "numero"


def rotulo(c: dict) -> str:
    """Moeda que não é o real, e unidade depois do número, vão no nome: a apresentação só escreve R$."""
    f = c.get("f") or {}
    un = " ".join(x for x in ((f.get("pre") or "").strip(), (f.get("suf") or "").strip()) if x and x != "R$") if f.get("t") == "numero" else ""
    return c["rotulo"] + (f" ({un})" if un else "")


def em_andamento(datas: list[str], hoje: dt.date) -> str | None:
    """O começo do período que ainda não acabou (ano, mês ou dia, pelo passo das datas). Dali em diante, nada se compara."""
    ds = sorted({x[:10] for x in datas})
    ini = hoje if any(not x.endswith("-01") for x in ds) else hoje.replace(day=1)
    if len(ds) > 1 and all(x.endswith("-01-01") for x in ds):
        ini = hoje.replace(month=1, day=1)
    return ini.isoformat() if ds and ds[-1] >= ini.isoformat() else None


def quando(texto: str) -> dt.date:
    """O dia em que o dado foi lido: 'dd/mm/aaaa hh:mm' na migração."""
    d, m, a = texto[:10].split("/")
    return dt.date(int(a), int(m), int(d))


def widget(v: dict) -> dict:
    """O visual da migração como widget do painel. ValueError com o motivo quando não dá."""
    papel = {}
    for c in v["colunas"]:
        if c["papel"] != "dica":      # num slide ninguém passa o mouse
            papel.setdefault(c["papel"], []).append(c)
    vals = papel.get("valor", [])
    w = {"tipo": v["tipo"], "dataset": v["dataset"], "fora_das_fichas": True}
    if not vals:
        raise ValueError("sem valor para mostrar")
    w["formato"] = formato(vals[0])
    w["rotulos"] = {c["nome"]: rotulo(c) for c in v["colunas"]}
    if v["tipo"] == "kpi":
        if w["formato"] == "texto":
            raise ValueError("cartão de texto")
        w.update(coluna=vals[0]["nome"], agregacao="unico")
        nome = rotulo(vals[0])
        w["titulo"] = v.get("titulo") or nome
    elif v["tipo"] == "tabela":
        w["colunas"] = [{"coluna": c["nome"], "rotulo": rotulo(c), "formato": formato(c)} for c in v["colunas"]]
        nome = "Detalhe"
    elif v["tipo"] in FORMAS:
        sobra = set(papel) - {"eixo", "serie", "valor", "meta"}
        if sobra or any(len(papel.get(p, [])) > 1 for p in ("eixo", "serie", "meta")) or not papel.get("eixo") or v.get("pct100"):
            raise ValueError("forma que a apresentação não desenha")
        if len({formato(c) for c in vals}) > 1:
            raise ValueError("valores de unidades diferentes no mesmo gráfico")
        ys = [c["nome"] for c in vals]
        w.update(tipo=FORMAS[v["tipo"]], x=papel["eixo"][0]["nome"], y=ys[0] if len(ys) == 1 else ys, empilhada=bool(v.get("empilhada")))
        for p in ("serie", "meta"):
            if papel.get(p):
                w[p] = papel[p][0]["nome"]
        nome = " e ".join(rotulo(c) for c in vals) + f" por {papel['eixo'][0]['rotulo']}"
    else:
        raise ValueError("forma que a apresentação não desenha")
    tit = v.get("titulo")          # título com número pode ter ficado velho no original; o nome do indicador ("acima de 60 dias") não
    w["titulo"] = tit if tit and not P.NUMERO_SOLTO.search(tit) else nome
    return w


def direcoes(widgets: list[dict], subir: str | None, descer: str | None, antes: dict) -> dict:
    """{coluna: 1 ou -1}, do que a pessoa disse pelo nome do indicador. O que ela já tinha dito continua."""
    nomes = {}
    for w in widgets:
        for c in P.colunas_do_widget(w):
            for n in {c, w["rotulos"].get(c, c)}:
                nomes.setdefault(n.strip().lower(), set()).add(c)
    out = {c: s for c, s in antes.items() if any(c in x for x in nomes.values())}
    ditos = {}
    for texto, s in ((subir, 1), (descer, -1)):
        for n in filter(None, (x.strip() for x in (texto or "").split(","))):
            if n.lower() not in nomes:
                raise ValueError(f"não achei o indicador {n}; use o nome que aparece no relatório")
            for c in nomes[n.lower()]:
                if ditos.get(c, s) != s:
                    raise ValueError(f"{n} está em --subir e em --descer")
                ditos[c] = s
    return {**out, **ditos}


def situacao(pasta: pathlib.Path, ficticio: bool) -> str:
    """O que se pode dizer dos números. Reprovado não vira apresentação."""
    if ficticio:
        return "Relatório migrado do Power BI, com dado inventado"
    arq = pasta / "homologacao.json"
    p = json.loads(arq.read_text(encoding="utf-8"))["resumo"]["parecer"] if arq.exists() else None
    if p == H.REPROVADO_P:
        raise ValueError("a homologação reprovou os números deste relatório: corrija e rode `refazer` antes de apresentar")
    return "Relatório migrado do Power BI · " + {H.HOMOLOGADO: "números homologados", H.RESSALVAS: "números homologados com ressalvas"}.get(p, "NÚMEROS AINDA NÃO HOMOLOGADOS")


def fonte(plano: dict, n: str) -> str:
    """As tabelas do Power BI, até três pelo nome (a lista inteira não cabe no slide), e o período da consulta."""
    ts = plano["datasets"][n].get("tabelas") or ["modelo"]
    es = [e for p in plano["datasets"][n].get("periodos", []) if (e := (plano.get("escolhas") or {}).get(p)) and (e.get("de") or e.get("ate"))]
    return "Power BI: " + ", ".join(ts[:3]) + (f" e mais {len(ts) - 3}" if len(ts) > 3 else "") + "".join(f" · {e['rotulo']}: {Q.periodo_texto(e)}" for e in es)


def recorte(plano: dict, datasets: set) -> str:
    """O que muda o número frente à tela do Power BI: o período usado e o filtro salvo, que o relatório aplica ao abrir e o slide não."""
    usadas = {p for n in datasets for p in [*plano["datasets"][n].get("periodos", []), *plano["datasets"][n].get("filtros", [])]}
    es = [(Q._escolha_magra(e), e) for k, e in (plano.get("escolhas") or {}).items() if k in usadas]
    periodos = [f"{e['rotulo']}: {Q.periodo_texto(e)}" for e, _ in es if e["periodo"] and (e.get("de") or e.get("ate"))]
    salvos = [e["rotulo"] + (f" = {e['padrao']}" if e["padrao"] != dax.TODOS else " filtrado") for e, cheia in es      # o valor de um filtro de CPF não sai
              if not e["periodo"] and cheia.get("padrao", dax.TODOS) != dax.TODOS]
    return "".join(f" · {x}" for x in periodos) + " · sem filtro de tela" + (f" (o Power BI abre com {', '.join(salvos)})" if salvos else "")


def montar(inv: dict, plano: dict, dados: dict, origem: str, subir=None, descer=None, antes=None) -> tuple[dict, dict, list[str]]:
    """(painel.yml, dados.json, o que ficou de fora e por quê)."""
    hoje, fora, paginas, ds_spec, ds_dados, abertos, so_tabela, medidas = quando(dados["gerado_em"]), [], [], {}, {}, {}, [], {}
    lidos, vistos = set(), set()          # o mesmo cartão ou gráfico em várias páginas do relatório vira um slide só
    for pg in plano["paginas"]:
        ws = []
        for v in pg["visuais"]:
            n = v.get("dataset")
            if not n or pg.get("oculta"):
                continue
            onde = f"{pg['titulo']} › {v.get('titulo') or v['tipo']}"
            if n not in dados["datasets"]:
                fora.append(f"{onde}: {dados.get('bloqueados', {}).get(n) or 'sem dado'}")
                continue
            try:
                w = widget(v)
            except ValueError as e:
                fora.append(f"{onde}: {e}")
                continue
            bruto = dados["datasets"][n]
            linhas, cols = M._todos(bruto), list(bruto["colunas"])
            usadas = P.colunas_do_widget(w)
            datas = [c["nome"] for c in v["colunas"] if c["papel"] in ("eixo", "linha") and any(DIA.match(str(l[cols.index(c["nome"])])) for l in linhas)]
            if datas:      # texto calculado (mês completo, situação) não é um corte: partiria a série
                usadas = [c for c in usadas if not any(x["nome"] == c and x["papel"] == "valor" and formato(x) == "texto" for x in v["colunas"])]
                if w["tipo"] == "tabela":
                    w["colunas"] = [c for c in w["colunas"] if c["coluna"] in usadas]
            igual = (w["tipo"], w["titulo"], json.dumps([[l[cols.index(c)] for c in usadas] for l in linhas], default=str))
            if igual in vistos:
                continue
            chave = f"{n}_{v['id']}" if n in ds_dados and w["tipo"] != "kpi" else n
            w["dataset"] = chave
            if w["tipo"] == "kpi" and n in ds_dados:
                usadas = list(dict.fromkeys(ds_dados[n]["colunas"] + usadas))
            pos = [cols.index(c) for c in usadas]
            ls = [[l[i] for i in pos] for l in linhas]
            if len(datas) == 1:
                k = usadas.index(datas[0])
                ls = sorted((l for l in ls if l[k] is not None), key=lambda l: str(l[k]))
            cortes = [usadas.index(c["nome"]) for c in v["colunas"] if c["papel"] != "valor" and c["nome"] in usadas and c["nome"] not in datas]
            ls = [[EM_BRANCO if x is None and i in cortes else x for i, x in enumerate(l)] for l in ls]      # o mesmo rótulo do HTML
            d = {"colunas": usadas, "linhas": ls, "hash": P.hash_linhas(ls), "executado_em": dados["gerado_em"]}
            s = {"fonte": fonte(plano, n), "sql": plano["datasets"][n].get("sql_html") or plano["datasets"][n]["sql"]}
            erros = [a for a in P.checar({"titulo": "x", "sem_fichas": True, "datasets": {chave: s}, "paginas": [{"nome": pg["titulo"], "widgets": [w]}]}, {"datasets": {chave: d}}, {}) if a["nivel"] == "erro"]
            if erros:
                fora.append(f"{onde}: {erros[0]['texto']}" + (f" ({erros[0]['detalhe']})" if erros[0]["detalhe"] else ""))
                continue
            ds_spec[chave], ds_dados[chave] = s, d
            vistos.add(igual)
            lidos.add(n)
            ws.append(w)
            if len(datas) == 1:
                x = [l[k] for l in ls]
                if (ini := em_andamento(x, hoje)):
                    abertos[chave] = ini
                    w["nota"] = "O último período está em andamento e fica fora das comparações."
                if ls and len(ls) / len(set(x)) > MAX_CORTES:
                    so_tabela.append(chave)
            elif datas:
                so_tabela.append(chave)
            for c in v["colunas"]:
                o = c.get("origem") or {}
                if o.get("t") == "med" and c["nome"] in usadas:
                    med = inv["modelo"]["tabelas"].get(o["tabela"], {}).get("medidas", {}).get(o["nome"], {})
                    medidas[o["nome"]] = {"nome": o["nome"], "definicao": med.get("descricao") or c.get("descricao") or "sem descrição no Power BI",
                                          "formula": (t if len(t := " ".join((med.get("dax") or "—").split())) <= 220 else t[:219] + "…")}
        if ws:
            paginas.append({"nome": pg["titulo"], "widgets": ws})
    todos = [w for p in paginas for w in p["widgets"]]
    if not todos:
        raise ValueError("nenhum visual deste relatório serve para uma apresentação" + "".join(f"\n- {x}" for x in fora))
    spec = {"titulo": plano["nome"], "descricao": "Os números do relatório, sem filtro de tela", "sem_fichas": True, "cores": plano["cores"], "datasets": ds_spec, "paginas": paginas,
            "direcoes": direcoes(todos, subir, descer, antes or {}), "em_andamento": abertos, "so_tabela": so_tabela, "calculos": list(medidas.values())}
    origem += recorte(plano, lidos)
    if plano.get("por_pessoa"):
        origem += " · no Power BI, cada pessoa via só a sua parte; aqui, quem abre vê tudo"
    return spec, {"gerado_em": dados["gerado_em"], "origem": origem, "ficticio": bool(dados.get("ficticio")), "datasets": ds_dados}, fora


def gravar(pasta: pathlib.Path, ficticio=False, subir=None, descer=None) -> tuple[pathlib.Path, list[str], dict]:
    base = pasta / "ficticio" if ficticio else pasta
    if not (base / "dados.json").exists():
        raise ValueError("rode `ficticio` antes" if ficticio else "rode `consultar` antes (usa o warehouse: peça o sim do dono)")
    le = lambda f: json.loads(f.read_text(encoding="utf-8"))      # noqa: E731
    dest = base / PASTA
    antes = (yaml.safe_load((dest / "painel.yml").read_text(encoding="utf-8")) or {}).get("direcoes", {}) if (dest / "painel.yml").exists() else {}
    spec, dados, fora = montar(le(pasta / "inventario.json"), le(base / "plano.json"), le(base / "dados.json"), situacao(pasta, ficticio), subir, descer, antes)
    M.grava(dest / "painel.yml", "# GERADO por powerbi_migracao/ponte.py: não edite; rode `migrar.py apresentar` de novo.\n" + yaml.safe_dump(spec, allow_unicode=True, sort_keys=False, width=200))
    M.grava(dest / "dados.json", json.dumps(dados, ensure_ascii=False, indent=1) + "\n")
    return dest, fora, spec


def testar() -> list[str]:
    import copy

    import apresentacao as A
    falhas, feitos = [], []

    def ok(nome, x):
        feitos.append(nome)
        print(("ok   " if x else "FALHA") + " ponte: " + nome)
        if not x:
            falhas.append(nome)

    def recusa(f, *a, **k):
        try:
            f(*a, **k)
        except (ValueError, A.Recusa) as e:
            return str(e)
        return ""
    R, PC, Q0, T = ({"t": "numero", "casas": 2, "pre": "R$ ", "suf": ""}, {"t": "percentual", "casas": 1}, {"t": "numero", "casas": 0, "pre": "", "suf": ""}, {"t": "texto"})
    col = lambda n, p, f=T, med=None, r=None: {"nome": n, "rotulo": r or n.replace("_", " ").capitalize(), "papel": p, "f": f, "origem": {"t": "med", "tabela": "V", "nome": med} if med else {"t": "col"}}      # noqa: E731
    vis = lambda i, t, d, *c, titulo=None, **k: {"id": i, "tipo": t, "dataset": d, "titulo": titulo, "colunas": list(c), **k}      # noqa: E731
    meses = [f"2026-{m:02d}-01" for m in range(1, 13)]
    serie = [["Todos", m, 100.0 + k] for k, m in enumerate(meses)]
    serie[-1][2] = 5.0                                        # dezembro mal começou
    sal = col("saldo_em_aberto", "valor", R, "Saldo em aberto")
    inv = {"modelo": {"tabelas": {"V": {"medidas": {"Saldo em aberto": {"dax": "SUM ( V[x] )", "descricao": "a conta da outra empresa"}}}}}}
    plano = {"nome": "Relatório X", "cores": ["#112233", "#445566"], "datasets": {n: {"sql": "SELECT 1", "tabelas": ["V"]} for n in "abcdefg"}, "paginas": [{"titulo": "P", "visuais": [
        vis("k", "kpi", "a", sal), vis("s", "linha", "b", col("mes", "eixo", {"t": "data"}), sal, titulo="Saldo por mês"),
        vis("t", "tabela", "c", col("mes", "linha", {"t": "data"}), col("completo", "valor"), sal), vis("d", "dispersao", "d", col("x", "x", R), sal),
        vis("p", "barra", "e", col("uf", "eixo"), col("cresce", "valor", PC)), vis("n", "barra", "f", col("cliente_nome", "eixo"), sal), vis("g", "barra", "g", col("uf", "eixo"), sal, titulo="Os 10 maiores")]}]}
    dados = {"gerado_em": "26/12/2026 09:00", "bloqueados": {}, "datasets": {
        "a": {"filtros": ["uf"], "colunas": ["saldo_em_aberto"], "linhas": [["SP", 1.0], ["Todos", 9.0]]}, "b": {"filtros": ["uf"], "colunas": ["mes", "saldo_em_aberto"], "linhas": serie[::-1] + [["SP", meses[0], 1.0]]},
        "c": {"filtros": [], "colunas": ["mes", "completo", "saldo_em_aberto"], "linhas": [[m, "Não" if m == meses[-1] else "Sim", v] for _, m, v in serie]},
        "d": {"filtros": [], "colunas": ["x", "saldo_em_aberto"], "linhas": [[1.0, 2.0]]}, "e": {"filtros": [], "colunas": ["uf", "cresce"], "linhas": [["SP", 1.8], ["RJ", -0.2]]},
        "f": {"filtros": [], "colunas": ["cliente_nome", "saldo_em_aberto"], "linhas": [["Fulana", 2.0]]}, "g": {"filtros": [], "colunas": ["uf", "saldo_em_aberto"], "linhas": [["SP", 2.0], [None, 1.0]]}}}
    s, d, fora = montar(inv, plano, dados, "o")
    ids = lambda s, d: {i["id"]: i for i in A.indicadores(s, d)}      # noqa: E731
    ok("vale a linha sem filtro de tela", d["datasets"]["a"]["linhas"] == [[9.0]] and len(d["datasets"]["b"]["linhas"]) == 12)
    ok("a série sai em ordem de data", [l[0] for l in d["datasets"]["b"]["linhas"]] == meses)
    i = ids(s, d)["saldo_em_aberto"]
    ok("o mês em andamento não vira queda", i["xs"][-1] == "2026-11-01" and i["d"] == 1.0)
    ok("a ficha e a direção deste projeto não entram pelo nome igual", i["sentido"] is None and i["kpi"] is None and i["nome"] == "Saldo em aberto")
    ok("texto calculado não parte a série da tabela", d["datasets"]["c"]["colunas"] == ["mes", "saldo_em_aberto"] and ids(s, d)["c.saldo_em_aberto"]["d"] == 1.0)
    ok("nome de cliente fica de fora, com o motivo", any("P › barra" in x and "cliente_nome" in x for x in fora) and "Fulana" not in json.dumps(d, ensure_ascii=False))
    ok("forma sem desenho fica de fora, com o motivo", len(fora) == 2 and any("não desenha" in x for x in fora))
    ok("variação negativa ou acima de cem por cento é número do relatório, e entra", "e" in s["datasets"])
    ok("título com número escrito dá lugar ao nome dos campos", [w["titulo"] for _, w in P.widgets(s) if w["dataset"] == "g"] == ["Saldo em aberto por Uf"])
    ok("item sem nome sai como no HTML, e não como None", ["(Em branco)", 1.0] in d["datasets"]["g"]["linhas"])
    ok("nada do que passa tem erro nas regras do painel", A.sem_erro(s, d) is None)
    ok("sem a pessoa dizer, não há conquista nem alerta", recusa(A.montar, s, d, "conquista").startswith("A01") and recusa(A.montar, s, d, "alerta").startswith("A01"))
    ok("o slide diz que falta a direção, em vez de dizer que nada mudou", "bom subir ou descer" in A.montar(s, d, "executiva"))
    s2, d2, _ = montar(inv, plano, dados, "o", descer="saldo em aberto")
    ok("com a direção dita pelo nome, subir é piora", ids(s2, d2)["saldo_em_aberto"]["favor"] is False and "piora" in A.montar(s2, d2, "alerta"))
    ok("a direção dita antes continua, e nome errado ou nos dois lados é recusado", montar(inv, plano, dados, "o", antes=s2["direcoes"])[0]["direcoes"] == s2["direcoes"]
       and "não achei" in recusa(montar, inv, plano, dados, "o", "Lucro") and "--descer" in recusa(montar, inv, plano, dados, "o", "Saldo em aberto", "Saldo em aberto"))
    h = A.montar(s, d, "mista")
    ok("a definição e a fórmula são as do Power BI, e as cores, as do relatório", "a conta da outra empresa" in h and "SUM ( V[x] )" in h and "#112233" in h)
    ok("quem via só a sua parte: o rodapé avisa", "quem abre vê tudo" in montar(inv, {**plano, "por_pessoa": True}, dados, "o")[1]["origem"])
    ok("ano, mês e dia em andamento; período fechado não", [em_andamento(x, dt.date(2026, 12, 26)) for x in (["2025-01-01", "2026-01-01"], ["2026-11-01", "2026-12-01"], ["2026-12-25", "2026-12-26"], ["2026-10-01", "2026-11-01"])]
       == ["2026-01-01", "2026-12-01", "2026-12-26", None])
    ok("moeda estrangeira vai no nome, e não como R$", formato(col("x", "valor", {**R, "pre": "US$ "})) == "numero" and rotulo(col("x", "valor", {**R, "pre": "US$ "})) == "X (US$)" and formato(col("x", "valor", Q0)) == "quantidade")
    salvo = copy.deepcopy(plano)
    salvo["escolhas"] = {"uf": {"rotulo": "UF", "periodo": False, "padrao": "SP", "campos": ["uf"]}, "doc": {"rotulo": "Titular", "periodo": False, "padrao": "111.222.333-44", "campos": ["cpf"]},
                         "dt": {"rotulo": "Data", "periodo": True, "padrao": "Todos", "de": "2026-01-01", "ate": "2026-12-31"}, "x": {"rotulo": "Fora", "periodo": False, "padrao": "Y"}}
    salvo["datasets"]["b"].update(filtros=["uf", "doc"], periodos=["dt"])
    sf, df, _ = montar(inv, salvo, dados, "o", descer="Saldo em aberto")
    ok("todo slide diz o período e o filtro que o Power BI tinha salvo", all((h := A.montar(sf, df, x)).count("Data: 01/01/2026 a 31/12/2026 · sem filtro de tela (o Power BI abre com UF = SP, Titular filtrado)") >= h.count('<section class="s')
       for x in A.MODELOS if x != "conquista"))
    ok("a fonte diz o período da consulta e não lista tabelas sem fim", sf["datasets"]["b"]["fonte"] == "Power BI: V · Data: 01/01/2026 a 31/12/2026"
       and fonte({"datasets": {"a": {"tabelas": list("ABCDE")}}}, "a") == "Power BI: A, B, C e mais 2")
    cheio = {**sf, "datasets": {f"d{x}": sf["datasets"]["b"] for x in range(12)}}, {**df, "datasets": {f"d{x}": df["datasets"]["b"] for x in range(12)}}
    bar = A.Baralho(*cheio)
    A.fontes(bar)
    ok("a lista de fontes se divide para caber no slide", len(bar.slides) == 3)
    ok("o valor de um filtro salvo de CPF não sai, nem filtro que nenhum número usa", "111.222" not in json.dumps([sf, df]) and "Fora" not in df["origem"])
    ok("sem filtro salvo, o rodapé diz só que não há filtro", d["origem"] == "o · sem filtro de tela")
    muitos = copy.deepcopy((plano, dados))
    muitos[0]["paginas"][0]["visuais"] = [vis("t", "tabela", "c", col("mes", "linha", {"t": "data"}), col("loja", "linha"), sal)]
    muitos[1]["datasets"]["c"] = {"filtros": [], "colunas": ["mes", "loja", "saldo_em_aberto"], "linhas": [[m, f"L{x}", 1.0 + x] for m in meses for x in range(20)]}
    ok("tabela com muitos itens aparece e não vira dezenas de indicadores", (r := montar(inv, *muitos, "o"))[0]["so_tabela"] == ["c"] and A.indicadores(*r[:2]) == [])
    rep = copy.deepcopy(plano)
    rep["paginas"].append({"titulo": "Q", "visuais": [copy.deepcopy(plano["paginas"][0]["visuais"][0]), vis("z", "kpi", "a", col("saldo_em_aberto", "valor", R, r="Saldo acima de 60 dias"))]})
    ts = [w["titulo"] for _, w in P.widgets(montar(inv, rep, dados, "o")[0]) if w["tipo"] == "kpi"]
    ok("cartão repetido noutra página sai uma vez, e o nome com número fica", ts == ["Saldo em aberto", "Saldo acima de 60 dias"])
    with tempfile.TemporaryDirectory() as t:
        b = pathlib.Path(t)
        ok("sem consulta, diz o que rodar", "consultar" in recusa(gravar, b))
        for f, x in (("inventario", inv), ("plano", plano), ("dados", dados)):
            M.grava(b / f"{f}.json", json.dumps(x))
        par = lambda p: M.grava(b / "homologacao.json", json.dumps({"resumo": {"parecer": p}}))      # noqa: E731
        gravar(b)
        ok("sem homologação, cada slide diz", "NÚMEROS AINDA NÃO HOMOLOGADOS" in A.montar(*P.ler(b / PASTA), "executiva"))
        par(H.REPROVADO_P)
        ok("homologação reprovada não vira apresentação", "reprovou" in recusa(gravar, b))
        par(H.HOMOLOGADO)
        dest, _, _ = gravar(b, descer="Saldo em aberto")
        A.gerar(dest)
        ok("da migração ao arquivo conferido", A.conferir(dest) == [] and (dest / "apresentacoes" / "alerta.html").exists() and not (dest / "apresentacoes" / "conquista.html").exists())
        novo = copy.deepcopy(dados)
        novo["datasets"]["b"]["linhas"][1][2] = 500.0
        M.grava(b / "dados.json", json.dumps(novo))
        gravar(b)
        ok("número novo reprova a apresentação velha", any("diferente" in x for x in A.conferir(dest)) and P.ler(dest)[0]["direcoes"] == {"saldo_em_aberto": -1})
    print(f"ponte: {len(feitos) - len(falhas)}/{len(feitos)}")
    return falhas


if __name__ == "__main__":
    sys.exit(1 if testar() else 0)

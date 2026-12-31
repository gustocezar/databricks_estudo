"""O que migrar e como: o relatório inteiro (as-is) ou só o que a pessoa marcar, num modelo pronto de página, com
indicadores e visuais novos. Tudo fica em `escopo.yml`, na pasta do relatório; quem escreve é a pessoa ou o agente.

O que fica de fora aparece na FIDELIDADE como "fora por escolha", e o que é novo, como "novo": nenhum dos dois conta como
migrado, e o novo não entra na homologação, porque o Power BI de origem não tem com que comparar."""
from __future__ import annotations

import copy
import json
import pathlib
import re

import yaml

import dax as X

ARQUIVO = "escopo.yml"
MODELOS = {
    "original": "a mesma página, com posição e tamanho do Power BI",
    "organizado": "cada página numa grade: cartões em cima, gráficos em duas colunas, tabelas embaixo",
    "executivo": "uma página de resumo na frente, com os cartões e o primeiro gráfico de cada página; as outras seguem organizadas",
    "detalhado": "um gráfico por linha, na largura toda, com as tabelas logo depois",
}
TIPOS = {"cartao": "card", "linha": "lineChart", "area": "areaChart", "barra": "clusteredColumnChart", "barra_h": "clusteredBarChart",
         "pizza": "donutChart", "tabela": "tableEx", "tendencia": "kpi", "cascata": "waterfallChart", "calor": "calor", "meta": "barraMeta", "multiplos": "multiplos"}
PEDE = {"tendencia": (1, 2, False), "cascata": (1, 1, False), "calor": (1, 1, True), "meta": (2, 2, False), "multiplos": (1, 1, True)}      # valores (de, até) e se precisa de serie
GRUPOS = ("paginas", "visuais", "indicadores")
CARTOES, TABELAS = ("card", "cardVisual", "multiRowCard", "gauge", "kpi"), ("tableEx", "table", "pivotTable", "matrix")
FILTROS = ("slicer", "advancedSlicerVisual", "listSlicer")
MARGEM, LARGURA = 12, 1280


class Invalido(SystemExit):
    """Mensagem para quem escreveu o escopo.yml."""


def _visuais(inv):
    """(página, nome do visual, visual) do que mostra dado e aparece na tela."""
    for pg in inv["relatorio"]["paginas"]:
        if pg.get("dica"):
            continue
        vistos = {}
        for v in sorted(pg["visuais"], key=lambda v: (v.get("y", 0), v.get("x", 0))):
            if v.get("oculto") or v["tipo"] in FILTROS or not any(v["papeis"].values()):
                continue
            t = v["titulo"] if isinstance(v.get("titulo"), str) and v["titulo"] else " e ".join(c.get("rotulo") or c.get("nome") or "?" for cs in v["papeis"].values() for c in cs)[:60] or v["tipo"]
            n = f"{pg['titulo']}/{t}"
            vistos[n] = vistos.get(n, 0) + 1
            yield pg, n if vistos[n] == 1 else f"{n} ({vistos[n]})", v


def _medidas(inv) -> list[str]:
    return sorted({c["nome"] for _, _, v in _visuais(inv) for cs in v["papeis"].values() for c in cs if c["t"] == "med"})


def menu(inv) -> dict:
    return {"paginas": [p["titulo"] for p in inv["relatorio"]["paginas"] if not p.get("dica")], "visuais": [n for _, n, _ in _visuais(inv)], "indicadores": _medidas(inv)}


def modelo_yml(inv, e=None) -> str:
    """O arquivo que a pessoa recebe, na ordem do relatório: tudo marcado ou, quando a escolha vem da tela, como ela marcou."""
    e = e or {}
    nv = {"indicadores": (e.get("novos") or {}).get("indicadores") or {}, "visuais": (e.get("novos") or {}).get("visuais") or []}
    q = lambda s: json.dumps(s, ensure_ascii=False)          # noqa: E731
    o = ["# O que migrar. modo: as-is leva tudo e ignora as marcas abaixo; parcial leva só o que está em sim.", f"modo: {e.get('modo', 'as-is')}",
         "# Modelo de página: " + " · ".join(f"{k} ({v})" for k, v in MODELOS.items()), f"modelo: {e.get('modelo', 'original')}", ""]
    for g, itens in menu(inv).items():
        o += [f"{g}:"] + [f"  {q(i)}: {'sim' if _sim((e.get(g) or {}).get(i, 'sim'), i) else 'nao'}" for i in itens] + ([] if itens else ["  {}"]) + [""]
    o += ["# O que acrescentar. Vale nos dois modos. Exemplo:", "# novos:", "#   indicadores:", '#     "Ticket médio novo": {dax: "DIVIDE([Valor], [Quantidade])", formato: "R$ #,0.00", descricao: "Valor por unidade"}',
          "#   visuais:", f'#     - {{pagina: "...", titulo: "Ticket por mês", tipo: linha, eixo: "Calendário[Mês]", valores: ["Ticket médio novo"]}}', f"#   tipos: {', '.join(TIPOS)}; serie: \"Tabela[Coluna]\" é opcional, e obrigatória em calor e multiplos; em meta e tendencia, o segundo valor é a meta",
          "novos: {indicadores: {}, visuais: []}" if not nv["indicadores"] and not nv["visuais"] else "novos: " + json.dumps(nv, ensure_ascii=False, indent=2).replace("\n", "\n  "), ""]
    return "\n".join(o)


def _sim(v, onde) -> bool:
    s = str(v).strip().lower()
    if s in ("sim", "s", "true", "x"):
        return True
    if s in ("nao", "não", "n", "false", "none", ""):
        return False
    raise Invalido(f"escopo.yml: {onde} precisa de sim ou nao, e veio '{v}'")


def validar(e, inv) -> dict:
    """Um "nao" com nome que não existe no relatório é erro: senão a pessoa pensa que tirou, e nada acontece. Um "sim" que sumiu da
    origem passa, para a releitura não parar quando o relatório muda."""
    if not isinstance(e, dict):
        raise Invalido("escopo.yml: o arquivo está vazio ou fora do formato")
    if fora := set(e) - {"modo", "modelo", "novos", *GRUPOS}:
        raise Invalido(f"escopo.yml: não conheço {', '.join(sorted(map(str, fora)))}")
    if e.get("modo", "as-is") not in ("as-is", "parcial"):
        raise Invalido("escopo.yml: modo é as-is ou parcial")
    if e.get("modelo", "original") not in MODELOS:
        raise Invalido(f"escopo.yml: modelo é um de {', '.join(MODELOS)}")
    tem = menu(inv)
    for g in GRUPOS:
        if not isinstance(e.get(g) or {}, dict):
            raise Invalido(f"escopo.yml: {g} é uma lista de nome: sim ou nao")
        for n, v in (e.get(g) or {}).items():
            if not _sim(v, f"{g}/{n}") and n not in tem[g]:
                raise Invalido(f"escopo.yml: {g} não tem '{n}' neste relatório")
    nv = e.get("novos") or {}
    if not isinstance(nv, dict) or set(nv) - {"indicadores", "visuais"} or not isinstance(nv.get("indicadores") or {}, dict) or not isinstance(nv.get("visuais") or [], list):
        raise Invalido("escopo.yml: novos leva indicadores (nome: {dax, formato, descricao}) e visuais (lista)")
    return e


def _achar_medida(m, nome):
    return next(((t, n) for t, x in m["tabelas"].items() for n in x["medidas"] if n.lower() == nome.lower()), None)


def _campo(m, s) -> dict:
    """"Tabela[Coluna]" ou o nome de um indicador."""
    if not isinstance(s, str):
        raise Invalido(f"escopo.yml: campo inválido em novos: {s}")
    if a := re.fullmatch(r"\s*'?([^'\[\]]+?)'?\s*\[([^\]]+)\]\s*", s):
        t = next((k for k in m["tabelas"] if k.lower() == a[1].lower()), None)
        c = next((k for k in m["tabelas"][t]["colunas"] if k.lower() == a[2].lower()), None) if t else None
        if c:
            return {"t": "col", "tabela": t, "nome": c}
    if x := _achar_medida(m, s.strip().strip("[]")):
        return {"t": "med", "tabela": x[0], "nome": x[1]}
    raise Invalido(f"escopo.yml: '{s}' não é coluna (Tabela[Coluna]) nem indicador do modelo")


def novos_indicadores(m, nv) -> None:
    for n, d in (nv.get("indicadores") or {}).items():
        if not isinstance(d, dict) or not isinstance(d.get("dax"), str) or not d["dax"].strip():
            raise Invalido(f"escopo.yml: o indicador novo '{n}' precisa de dax")
        if _achar_medida(m, n):
            raise Invalido(f"escopo.yml: já existe um indicador '{n}' no relatório; dê outro nome ao novo")
        try:
            X.ler(d["dax"])
        except X.NaoTraduz as e:
            raise Invalido(f"escopo.yml: o dax de '{n}' não foi entendido: {e}")
        t = d.get("tabela") or next((x[0] for r in re.findall(r"(?<![\w'\]])\[([^\]]+)\]", d["dax"]) if (x := _achar_medida(m, r))), None) \
            or next((k for k in m["tabelas"] if re.search(rf"(?<!\w)'?{re.escape(k)}'?\s*\[", d["dax"], re.I)), None)
        if t not in m["tabelas"]:
            raise Invalido(f"escopo.yml: diga em 'tabela' onde fica o indicador novo '{n}'")
        m["tabelas"][t]["medidas"][n] = {"dax": d["dax"], "formato": d.get("formato"), "descricao": d.get("descricao") or "", "oculta": False, "novo": True}


def novo_visual(m, d, k) -> dict:
    if not isinstance(d, dict) or d.get("tipo") not in TIPOS or not d.get("titulo") or not isinstance(d.get("valores"), list) or not d["valores"]:
        raise Invalido(f"escopo.yml: cada visual novo precisa de pagina, titulo, valores (lista) e tipo ({', '.join(TIPOS)})")
    vs, tipo = [_campo(m, x) for x in d["valores"]], d["tipo"]
    if tipo not in ("cartao", "tabela") and not d.get("eixo"):
        raise Invalido(f"escopo.yml: o visual novo '{d['titulo']}' precisa de eixo")
    eixo, serie = ([_campo(m, d[x])] if d.get(x) else [] for x in ("eixo", "serie"))
    if tipo in PEDE:
        a, b, cor = PEDE[tipo]
        if not a <= len(vs) <= b or bool(serie) != cor:
            raise Invalido(f"escopo.yml: o visual novo '{d['titulo']}' ({tipo}) pede {a if a == b else f'{a} ou {b}'} em valores" + (" e uma serie" if cor else ", sem serie") + ("; o segundo é a meta" if b == 2 else ""))
    papeis = {"Indicator": vs[:1], "Goal": vs[1:], "TrendLine": eixo} if tipo == "tendencia" else {"Category": eixo, "Y": vs[:1], "TargetValue": vs[1:]} if tipo == "meta" else {"Values": eixo + vs} if tipo in ("cartao", "tabela") else {"Category": eixo, "Series": serie, "Y": vs}
    return {"id": f"novo{k}", "tipo": TIPOS[tipo], "x": 0, "y": 0, "w": 400, "h": 130 if tipo == "cartao" else 300, "z": 0, "papeis": {a: b for a, b in papeis.items() if b},
            "titulo": str(d["titulo"]), "subtitulo": None, "texto": [], "filtros": [], "oculto": False, "selecao": None, "acao": None, "novo": True,
            "ordem": [{"campo": eixo[0], "desc": False}] if eixo and tipo in ("linha", "area", "tendencia", "cascata", "calor", "multiplos") else []}


def _grade(vs, largura, colunas) -> float:
    """Cartões em cima, gráficos em `colunas`, tabelas na largura toda. Devolve a altura da página."""
    ordem = sorted(vs, key=lambda v: (v["y"], v["x"]))
    y = MARGEM
    for grupo, n, h in (([v for v in ordem if v["tipo"] == "textbox"], 1, 48), ([v for v in ordem if v["tipo"] in CARTOES], 5, 120),
                        ([v for v in ordem if v["tipo"] not in CARTOES + TABELAS + ("textbox",)], colunas, 320), ([v for v in ordem if v["tipo"] in TABELAS], 1, 340)):
        n = -(-len(grupo) // -(-len(grupo) // n)) if grupo else n             # 6 cartões viram 3 + 3, e não 5 + 1
        for i in range(0, len(grupo), n):
            linha = grupo[i:i + n]
            w = (largura - MARGEM * (len(linha) + 1)) / len(linha)
            alto = h if linha[0]["tipo"] != "textbox" else max(h, 20 + sum(22 * (1 + len(str(t)) // 170) for t in linha[0]["texto"]))
            for j, v in enumerate(linha):
                v.update(x=MARGEM + j * (w + MARGEM), y=y, w=w, h=alto)
            y += alto + MARGEM
    return y


def arrumar(rel, modelo) -> None:
    if modelo == "original":
        return
    pags = [p for p in rel["paginas"] if not p.get("dica")]
    if modelo == "executivo" and len(pags) > 1:
        vs, ja = [], set()
        for p in pags:
            uteis = [v for v in sorted(p["visuais"], key=lambda v: (v["y"], v["x"])) if not v["oculto"] and any(v["papeis"].values()) and v["tipo"] not in FILTROS and not p["oculta"]]
            for v in [v for v in uteis if v["tipo"] in CARTOES][:3] + [v for v in uteis if v["tipo"] not in CARTOES + TABELAS][:1]:
                igual = json.dumps([v["tipo"], v["papeis"], p["filtros"], v["filtros"]], sort_keys=True, default=str)
                if igual in ja:                          # o mesmo cartão em duas páginas entra uma vez só
                    continue
                ja.add(igual)
                vs.append({**copy.deepcopy(v), "id": f"resumo_{p['id']}_{v['id']}", "filtros": copy.deepcopy(p["filtros"]) + copy.deepcopy(v["filtros"]), "novo": True})
        rel["paginas"].insert(0, {"id": "resumo", "titulo": "Resumo", "largura": LARGURA, "altura": 720, "oculta": False, "visuais": vs, "dica": False, "filtros": [], "novo": True})
    for p in rel["paginas"]:
        if p.get("dica"):
            continue
        mostra = [v for v in p["visuais"] if not v["oculto"] and v["tipo"] not in FILTROS and (any(v["papeis"].values()) or v["tipo"] == "textbox" and v["texto"])]
        p["arrumada"] = True                              # a grade é nossa: as formas, o lugar dos filtros e as letras do original não valem mais
        p["largura"] = LARGURA
        p["altura"] = max(200, _grade(mostra, LARGURA, 1 if modelo == "detalhado" else 2))


def aplicar(inv: dict, e: dict | None, com_novos=True) -> dict:
    """O inventário que vira plano. O original não muda: o assessment e a baseline continuam falando do Power BI inteiro."""
    if e is None:
        return inv
    validar(e, inv)
    inv = copy.deepcopy(inv)
    rel, m, fora = inv["relatorio"], inv["modelo"], []
    if e.get("modo") == "parcial":
        nao = {g: {n for n, v in (e.get(g) or {}).items() if not _sim(v, n)} for g in GRUPOS}
        nome = {id(v): n for _, n, v in _visuais(inv)}
        tira = lambda p, v, porque: fora.append({"pagina": p["titulo"], "visual": nome[id(v)].split("/", 1)[1], "de": v["tipo"], "nota": porque})       # noqa: E731
        for p in rel["paginas"]:
            ficam = []
            for v in p["visuais"]:
                if id(v) not in nome or p["titulo"] in nao["paginas"]:
                    if id(v) in nome:
                        tira(p, v, "página fora da migração por escolha")
                    elif p["titulo"] not in nao["paginas"]:
                        ficam.append(v)
                    continue
                if nome[id(v)] in nao["visuais"]:
                    tira(p, v, "visual fora da migração por escolha")
                    continue
                antes = [c["nome"] for cs in v["papeis"].values() for c in cs if c["t"] == "med"]
                saem = [n for n in antes if n in nao["indicadores"]]
                if saem and not any(c["t"] in ("med", "agg") and c["nome"] not in saem for cs in v["papeis"].values() for c in cs):
                    tira(p, v, f"só mostrava indicador fora da migração por escolha: {', '.join(saem)}")
                    continue
                if saem:
                    v["papeis"] = {k: [c for c in cs if not (c["t"] == "med" and c["nome"] in saem)] for k, cs in v["papeis"].items()}
                    v["ordem"] = [o for o in v["ordem"] if not (o.get("campo") and o["campo"].get("nome") in saem)]
                    fora.append({"pagina": p["titulo"], "visual": nome[id(v)].split("/", 1)[1], "de": v["tipo"], "nota": f"o visual fica, sem {', '.join(saem)}, por escolha"})
                if isinstance(v["subtitulo"], dict) and v["subtitulo"].get("nome") in nao["indicadores"]:
                    v["subtitulo"] = None
                ficam.append(v)
            p["visuais"] = ficam
        rel["paginas"] = [p for p in rel["paginas"] if p["titulo"] not in nao["paginas"]]
        if not any(True for _ in _visuais(inv)):
            raise Invalido("escopo.yml: com estas marcas não sobra nenhum visual para migrar")
    inv["fora_por_escolha"] = fora
    nv = e.get("novos") or {}
    if com_novos:
        novos_indicadores(m, nv)
        for k, d in enumerate(nv.get("visuais") or [], 1):
            v, t = novo_visual(m, d, k), d.get("pagina")
            p = next((p for p in rel["paginas"] if p["titulo"] == t and not p.get("dica")), None)
            if not t:
                raise Invalido(f"escopo.yml: diga em que página entra o visual novo '{d['titulo']}'")
            if p is None:
                p = {"id": f"nova{k}", "titulo": t, "largura": LARGURA, "altura": 0, "oculta": False, "visuais": [], "dica": False, "filtros": [], "novo": True}
                rel["paginas"].append(p)
            fim = max([x["y"] + x["h"] for x in p["visuais"]] + [0])
            lado = next((x for x in reversed(p["visuais"]) if x.get("novo") and x["h"] == v["h"] and x["x"] + x["w"] + MARGEM + v["w"] <= p["largura"]), None)
            v.update(x=lado["x"] + lado["w"] + MARGEM, y=lado["y"]) if lado else v.update(x=MARGEM, y=fim + MARGEM)
            p["visuais"].append(v)
            p["altura"] = max(p["altura"], v["y"] + v["h"] + MARGEM)
        arrumar(rel, e.get("modelo", "original"))
    return inv


def intocado(e) -> bool:
    """Ninguém escolheu nada: o arquivo pode ser refeito com a lista da leitura de agora."""
    nv = (e or {}).get("novos") or {}
    return not e or (e.get("modo", "as-is") == "as-is" and e.get("modelo", "original") == "original" and not nv.get("indicadores") and not nv.get("visuais")
                     and all(_sim(v, n) for g in GRUPOS for n, v in (e.get(g) or {}).items()))


def ler(pasta: pathlib.Path) -> dict | None:
    f = pasta / ARQUIVO
    if not f.exists():
        return None
    try:
        return yaml.safe_load(f.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as e:
        raise Invalido(f"escopo.yml: não consegui ler o arquivo ({str(e).splitlines()[0]})")


def so_migrado(plano: dict) -> dict:
    """O plano sem o que é novo: só isto se compara com o Power BI de origem."""
    if not any(v.get("novo") for p in plano["paginas"] for v in p["visuais"]) and not any(p.get("novo") for p in plano["paginas"]):
        return plano
    pags = [{**p, "visuais": [v for v in p["visuais"] if not v.get("novo")]} for p in plano["paginas"] if not p.get("novo")]
    import desenho as Q
    usa = {n for p in pags for v in p["visuais"] for n in Q.consultas_de(v)}
    return {**plano, "paginas": pags, "datasets": {n: d for n, d in plano["datasets"].items() if n in usa}, "fidelidade": [f for f in plano["fidelidade"] if not f.get("novo")]}


def casos() -> list[tuple[str, bool]]:
    import desenho as Q
    import leitor as L
    import testes as T
    out = []
    inv = L.ler_zip(T.arquivo(T.layout(T.visuais_teste()), T.tmsl()))
    for n, o in L.linhagem(inv["modelo"]).items():
        inv["modelo"]["tabelas"][n]["origem"] = o
    antes = json.dumps(inv, sort_keys=True, default=str)

    def erro(e):
        try:
            aplicar(inv, e)
        except Invalido as x:
            return str(x)
        return ""
    e0 = yaml.safe_load(modelo_yml(inv))
    fid = lambda e: Q.Plano(aplicar(inv, e)).dic()       # noqa: E731
    base = Q.Plano(inv).dic()
    out.append(("escopo: o arquivo inicial leva tudo e dá o mesmo plano", {**fid(e0)} == base))
    vis, ind = list(e0["visuais"]), list(e0["indicadores"])
    e9 = {"modo": "parcial", "modelo": "executivo", "paginas": {}, "visuais": {vis[0]: "nao"}, "indicadores": {}, "novos": {"indicadores": {'A "b": c': {"dax": '[V] & "x"', "formato": "0", "descricao": "linha 1\nlinha 2 # não é comentário"}}, "visuais": []}}
    lido = yaml.safe_load(modelo_yml(inv, e9))
    out.append(("escopo: a escolha gravada volta igual, com aspas, quebra de linha e cerquilha", all(lido[k] == e9[k] for k in ("modo", "modelo", "novos")) and [n for n, v in lido["visuais"].items() if v == "nao"] == [vis[0]] and set(lido["visuais"]) == set(vis)))
    out.append(("escopo: as-is ignora a marca nao", fid({**e0, "visuais": {vis[0]: "nao"}}) == base))
    p1 = fid({**e0, "modo": "parcial", "visuais": {vis[0]: "nao"}})
    out.append(("escopo: o visual marcado nao sai da tela e aparece como fora por escolha", sum(len(p["visuais"]) for p in p1["paginas"]) == sum(len(p["visuais"]) for p in base["paginas"]) - 1
                and [f["estado"] for f in p1["fidelidade"]].count(Q.ESCOLHA) == 1))
    p2 = fid({**e0, "modo": "parcial", "indicadores": {i: "nao" for i in ind if i != "V"}})
    nomes = {c["origem"]["nome"] for p in p2["paginas"] for v in p["visuais"] for c in v.get("colunas", []) if c["origem"]["t"] == "med"}
    out.append(("escopo: só o indicador escolhido chega ao relatório novo", nomes == {"V"}))
    out.append(("escopo: nome errado, marca errada, modelo, modo e chave desconhecida param com erro", all((erro({"visuais": {"nada": "nao"}}), not erro({"visuais": {"sumiu": "sim"}}), erro({"indicadores": {"V": "talvez"}}), erro({"modelo": "x"}), erro({"modo": "x"}), erro({"paginass": {}}), erro([])))))
    out.append(("escopo: marcar tudo como nao para com erro", "não sobra" in erro({"modo": "parcial", "visuais": {v: "nao" for v in vis}})))
    pg = e0 and list(e0["paginas"])[0]
    nv = {"indicadores": {"Novo": {"dax": "DIVIDE([V], SUM(Vendas[qtd]))", "formato": "R$ #,0.00", "descricao": "d"}}, "visuais": [{"pagina": pg, "titulo": "N1", "tipo": "cartao", "valores": ["Novo"]}, {"pagina": "Outra", "titulo": "N2", "tipo": "linha", "eixo": "Cal[ano]", "valores": ["Novo", "V"]}]}
    p3 = fid({**e0, "novos": nv})
    novos = [f for f in p3["fidelidade"] if f["estado"] == Q.NOVO]
    out.append(("escopo: indicador e visuais novos entram, marcados como novos e em página nova", len(novos) == 2 and p3["paginas"][-1]["titulo"] == "Outra" and all(not v.get("pendente") for v in p3["paginas"][-1]["visuais"])))
    out.append(("escopo: o que é novo não entra no que se compara com o Power BI", {k: so_migrado(p3)[k] for k in ("datasets", "fidelidade")} == {k: base[k] for k in ("datasets", "fidelidade")} and len(so_migrado(p3)["paginas"]) == len(base["paginas"])))
    out.append(("escopo: indicador novo sem dax, com nome repetido ou dax que não se lê é recusado", all(erro({"novos": {"indicadores": x}}) for x in ({"A": {}}, {"V": {"dax": "1"}}, {"A": {"dax": "SUM(("}}))
                and erro({"novos": {"visuais": [{"pagina": pg, "titulo": "t", "tipo": "linha", "valores": ["V"]}]}}) and erro({"novos": {"visuais": [{"pagina": pg, "titulo": "t", "tipo": "cartao", "valores": ["nada"]}]}})))
    for md in list(MODELOS)[1:]:
        pl = fid({**e0, "modelo": md})
        livres = all(v["x"] >= 0 and v["x"] + v["w"] <= p["largura"] + 1 and v["y"] + v["h"] <= p["altura"] + 1 for p in pl["paginas"] for v in p["visuais"])
        junto = any(a["x"] < b["x"] + b["w"] and b["x"] < a["x"] + a["w"] and a["y"] < b["y"] + b["h"] and b["y"] < a["y"] + a["h"] for p in pl["paginas"] for i, a in enumerate(p["visuais"]) for b in p["visuais"][i + 1:])
        out.append((f"escopo: o modelo {md} não sobrepõe nem corta visual, e migra os mesmos", livres and not junto and {f["visual"] for f in so_migrado(pl)["fidelidade"]} == {f["visual"] for f in base["fidelidade"]}))
    out.append(("escopo: o inventário original não muda", json.dumps(inv, sort_keys=True, default=str) == antes))
    return out


def testar() -> int:
    cs = casos()
    for n, c in cs:
        print(f"{'ok   ' if c else 'FALHA'} {n}")
    ruins = sum(not c for _, c in cs)
    print(f"{len(cs) - ruins} de {len(cs)} testes do escopo da migração passaram")
    return 1 if ruins else 0


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    sys.exit(testar() if sys.argv[1:] == ["testar"] else (print("uso: escopo.py testar (o comando é `migrar.py escopo <apelido>`)") or 2))

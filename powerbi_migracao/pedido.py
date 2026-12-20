"""Relatório que chega sem o modelo semântico: em vez de só dizer "não migrado", diz o que pedir, a quem e por quê.

O arquivo ligado a um modelo publicado traz as páginas e os visuais, e cada visual cita os campos que usa. Daqui sai o `O_QUE_PEDIR.md`: o
modelo, o workspace, os indicadores e as colunas que o relatório usa, do mais para o menos usado. Quando o modelo chega, `faltam` confere se ele
tem tudo o que o relatório cita: o modelo errado, ou de outra versão, aparece antes de alguém homologar."""
from __future__ import annotations

import re

GUID = re.compile(r"^(?:sobe_\w+-)?[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.I)
PARTE = re.compile(r"\s*([^=;]+?)\s*=\s*(\"[^\"]*\"|'[^']*'|[^;]*)")


def conexao(texto: str) -> dict:
    """{modelo, workspace} de uma cadeia de conexão. Só estes dois: o resto (usuário, senha, servidor) não sai daqui."""
    p = {k.lower(): v.strip().strip("\"'") for k, v in PARTE.findall(texto or "")}
    m = re.match(r"powerbi://[^/]+/v1\.0/[^/]+/(.+)$", p.get("data source", ""), re.I)
    nome = p.get("initial catalog", "")
    return {k: v for k, v in (("modelo", "" if GUID.match(nome) else nome), ("workspace", m.group(1) if m else "")) if v}


def campos(x):
    """Todo campo citado, em qualquer lugar do relatório: papéis, filtros, ordem, seleção, rótulo de apoio e cor por regra."""
    if isinstance(x, dict):
        if x.get("t") in ("col", "med", "agg", "nivel") and x.get("nome"):
            yield x
        else:
            for v in x.values():
                yield from campos(v)
    elif isinstance(x, (list, tuple)):
        for v in x:
            yield from campos(v)


def usados(inv: dict) -> dict:
    """{indicadores: {(tabela, nome): {visuais, paginas}}, colunas: idem, nao_lidos: n}."""
    out = {"indicadores": {}, "colunas": {}, "nao_lidos": 0}

    def soma(onde, pagina, visual):
        for c in {(c["t"] == "med", c.get("tabela") or "", c["nome"]) for c in campos(onde)}:
            u = out["indicadores" if c[0] else "colunas"].setdefault(c[1:], {"visuais": 0, "paginas": []})
            u["visuais"] += visual
            if pagina and pagina not in u["paginas"]:
                u["paginas"].append(pagina)
    rel = inv["relatorio"]
    soma(rel.get("filtros"), None, 0)
    for pg in rel["paginas"]:
        soma(pg.get("filtros"), pg["titulo"], 0)
        for v in pg["visuais"]:
            soma(v, pg["titulo"], 1)
            out["nao_lidos"] += sum(c.get("t") == "?" for cs in v["papeis"].values() for c in cs)
    return out


def faltam(inv: dict) -> list[str]:
    """Campos que o relatório usa e o modelo entregue não tem. Vazio também quando não há modelo: aí o pedido é o modelo inteiro."""
    ts = {n.lower(): {"med": {m.lower() for m in t["medidas"]}, "col": {c.lower() for c in [*t["colunas"], *t["hierarquias"]]}} for n, t in inv["modelo"]["tabelas"].items()}
    if not ts:
        return []
    medidas = set().union(*(t["med"] for t in ts.values()))              # a medida pode mudar de tabela sem mudar o relatório
    u = usados(inv)
    return ([f"[{n}]" for _, n in sorted(u["indicadores"]) if n.lower() not in medidas]
            + [f"{t}[{n}]" for t, n in sorted(u["colunas"]) if n.lower() not in ts.get(t.lower(), {"col": ()})["col"]])


def _lista(itens: dict, limpa) -> list[str]:
    def onde(ps):
        return ", ".join(ps[:3]) + (f" e mais {len(ps) - 3}" if len(ps) > 3 else "")
    return [f"| {limpa(n)} | {limpa(t)} | {u['visuais']} | {limpa(onde(u['paginas']))} |" for (t, n), u in sorted(itens.items(), key=lambda kv: (-kv[1]["visuais"], kv[0]))]


def documento(titulo: str, itens: list[dict]) -> str:
    """itens: [{nome, inv, comando}]. Relatórios do mesmo modelo ficam juntos: o pedido é um só."""
    from migrar import limpa
    grupos: dict[tuple, list[dict]] = {}
    for i in itens:
        c = i["inv"].get("conexao") or {}
        grupos.setdefault((c.get("modelo", ""), c.get("workspace", "")) if c.get("modelo") else ("", "", i["nome"]), []).append(i)
    o = [f"# O que pedir · {limpa(titulo)}", "",
         f"{len(itens)} relatório(s) sem o modelo semântico, em {len(grupos)} pedido(s). As páginas e os visuais já foram lidos; as fórmulas, as relações e a origem dos dados só estão no modelo.", "",
         "**Peça uma destas, da melhor para a pior:**", "",
         "1. o modelo em `.pbit` ou em projeto (`.pbip`): no Power BI Desktop, com o arquivo **do modelo** aberto, Arquivo > Exportar > Modelo do Power BI. Vai sem os dados;",
         "2. a permissão de Colaborador no workspace do modelo, para ler pelo link;",
         "3. o `.pbix` do modelo, que leva os dados junto: confirme antes se ele pode sair de onde está.", "",
         "Baixar de novo o relatório não resolve: o arquivo dele continua só com a conexão.", "",
         "Os campos que só aparecem em indicadores (bookmarks) ficam fora das listas, porque os bookmarks não são migrados."]
    for k, g in sorted(grupos.items()):
        o += ["", f"## Modelo: {limpa(k[0]) or 'nome não informado no arquivo'}", ""]
        o += [f"- Workspace: {limpa(k[1]) or 'não informado no arquivo'}", f"- Relatório(s): {', '.join(limpa(i['nome']) for i in g)}"]
        ind, col, nao = {}, {}, 0
        for i in g:
            u = usados(i["inv"])
            nao += u["nao_lidos"]
            for de, para in ((u["indicadores"], ind), (u["colunas"], col)):
                for c, x in de.items():
                    y = para.setdefault(c, {"visuais": 0, "paginas": []})
                    y["visuais"] += x["visuais"]
                    y["paginas"] += [p for p in x["paginas"] if p not in y["paginas"]]
        o += [f"- O relatório usa {len(ind)} indicador(es) e {len(col)} coluna(s) de {len({t for t, _ in col})} tabela(s)" + (f"; {nao} campo(s) não foram reconhecidos e não estão nas listas" if nao else "")]
        for nome, itens_ in (("Indicadores usados", ind), ("Colunas usadas", col)):
            if itens_:
                o += ["", f"### {nome}", "", "| Nome | Tabela | Visuais | Páginas |", "|---|---|---:|---|", *_lista(itens_, limpa)]
        o += ["", "Quando o modelo chegar:", "", "```bash", *[i["comando"] for i in g], "```"]
    return "\n".join(o) + "\n"


def testes(ok) -> None:
    import contextlib
    import io
    import json
    import pathlib
    import tempfile

    import leitor as L
    import lote
    import migrar as M
    import testes as T
    cadeia = 'Data Source="powerbi://api.powerbi.com/v1.0/myorg/Vendas - Diretoria";Initial Catalog=Modelo Vendas;User ID=ana;Password=segredo;Integrated Security=ClaimsToken'
    c = conexao(cadeia)
    ok("pedido: da conexão só saem o modelo e o workspace, nunca usuário ou senha", c == {"modelo": "Modelo Vendas", "workspace": "Vendas - Diretoria"})
    ok("pedido: identificador no lugar do nome não vira nome de modelo", conexao("Data Source=pbiazure://x;Initial Catalog=sobe_wowvirtualserver-12345678-1234-1234-1234-123456789012") == {} == conexao(""))
    con = {"Connections": json.dumps({"Version": 1, "Connections": [{"Name": "x", "ConnectionString": cadeia}]})}
    meta = {"referenceLabel": [{"properties": {"value": {"expr": {"Measure": {"Expression": {"SourceRef": {"Entity": "Vendas"}}, "Property": "Meta"}}}}}]}
    lay = T.layout(T.visuais_teste() + [T.visual_antigo("cardVisual", {"Data": [T.V]}, "Com apoio", 0, 900, objs=meta)], [T.filtro_in("Lojas", "regiao", ["Sul"])])
    with tempfile.TemporaryDirectory() as t:
        raiz = pathlib.Path(t)
        src = raiz / "entrada"
        src.mkdir()
        (src / "Painel A.pbix").write_bytes(T.arquivo(lay, extra=con))
        (src / "Painel B.pbix").write_bytes(T.arquivo(lay, extra=con))
        (src / "Outro.pbix").write_bytes(T.arquivo(lay, extra={"Connections": "{quebrado"}))
        (src / "Modelo.pbit").write_bytes(T.arquivo({"sections": []}, T.tmsl()))
        inv = L.ler(str(src / "Painel A.pbix"))
        u = usados(inv)
        ok("pedido: acha indicador, coluna de visual e coluna só de filtro", u["indicadores"][("Vendas", "V")]["visuais"] > 3 and ("Lojas", "uf") in u["colunas"] and u["colunas"].get(("Lojas", "regiao"), {}).get("visuais") == 0)
        ok("pedido: acha o indicador que só aparece no rótulo de apoio do cartão", u["indicadores"].get(("Vendas", "Meta"), {}).get("visuais") == 1)
        ok("pedido: conexão quebrada não derruba a leitura", "conexao" not in L.ler(str(src / "Outro.pbix")))
        ok("pedido: sem modelo, não acusa campo a campo", faltam(inv) == [])
        certo = L.ler(str(src / "Painel A.pbix"), str(src / "Modelo.pbit"))
        sem_v = T.tmsl()
        for tb in sem_v["model"]["tables"]:
            tb["measures"] = [m for m in tb.get("measures", []) if m["name"] != "V"]
        (src / "Modelo.pbit").write_bytes(T.arquivo({"sections": []}, sem_v))
        errado = L.ler(str(src / "Painel A.pbix"), str(src / "Modelo.pbit"))
        ok("pedido: modelo que não tem o que o relatório usa é apontado; o que tem, não", "[V]" in faltam(errado) and "[V]" not in faltam(certo) and "Lojas[uf]" not in faltam(certo))
        pj = raiz / "P.Report"
        pj.mkdir()
        (pj / "definition.pbir").write_text(json.dumps({"datasetReference": {"byConnection": {"connectionString": cadeia}}}), encoding="utf-8")
        ok("pedido: projeto ligado a modelo publicado também diz qual", L.ler_pbip(pj).get("conexao") == c)
        salvo = M.SAIDA, M.RAIZ
        M.SAIDA = M.RAIZ = raiz / "saida"
        try:
            (src / "Modelo.pbit").unlink()
            with contextlib.redirect_stdout(io.StringIO()) as s:
                r = lote.rodar(str(src), "t")
            md = (M.SAIDA / "lote_t" / "O_QUE_PEDIR.md").read_text(encoding="utf-8")
            ok("pedido: o lote sem modelo sai com 1, grava a lista e manda pedir", r == 1 and "NEXT=peça" in s.getvalue() and "O_QUE_PEDIR.md" in s.getvalue())
            ok("pedido: dois relatórios do mesmo modelo são um pedido só", md.count("## Modelo: Modelo Vendas") == 1 and "Painel A.pbix, Painel B.pbix" in md and "em 2 pedido(s)" in md)
            ok("pedido: a lista não leva usuário nem senha", "segredo" not in md and "ana" not in re.findall(r"\w+", md))
            with contextlib.redirect_stdout(io.StringIO()) as s:
                M.main(["tudo", str(src / "Painel A.pbix"), "--nome", "um"])
            ok("pedido: um relatório só também ganha a lista", (M.SAIDA / "um" / "O_QUE_PEDIR.md").exists() and "O_QUE_PEDIR.md" in s.getvalue())
            (src / "Modelo.pbit").write_bytes(T.arquivo({"sections": []}, sem_v))
            with contextlib.redirect_stdout(io.StringIO()) as s:
                M.main(["tudo", str(src / "Painel A.pbix"), "--nome", "um", "--modelo", str(src / "Modelo.pbit")])
            fid = (M.SAIDA / "um" / "FIDELIDADE.md").read_text(encoding="utf-8")
            ok("fidelidade: o valor de apoio que não é migrado é dito, e só ele", "Com apoio: Meta\n" in fid and fid.count("- Vendas/") == 1)
            ok("pedido: com o modelo, a lista velha some, e o que falta nele vira aviso", not (M.SAIDA / "um" / "O_QUE_PEDIR.md").exists() and "[V]" in s.getvalue() and "modelo certo" in s.getvalue())
        finally:
            M.SAIDA, M.RAIZ = salvo


def testar() -> int:
    cs = []
    testes(lambda n, c: cs.append(bool(c)) or print(f"{'ok   ' if c else 'FALHA'} {n}"))
    print(f"{sum(cs)} de {len(cs)} testes do pedido passaram")
    return 0 if all(cs) else 1


if __name__ == "__main__":
    import sys
    sys.exit(testar() if sys.argv[1:] == ["testar"] else (print("uso: pedido.py testar (o comando é `migrar.py tudo` ou `migrar.py lote`)") or 2))

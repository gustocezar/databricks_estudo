"""Os botões que trocam o que a página mostra (bookmarks), dentro da própria página, no HTML e no React. Tudo fictício, sem rede.

Uso: python3 powerbi_migracao/testes_botoes.py   (também roda dentro de `migrar.py testar`)
"""
from __future__ import annotations

import json
import os
import pathlib
import shutil
import subprocess
import sys

AQUI = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI), str(AQUI.parent / "governanca")]
import desenho as Q  # noqa: E402
import dax as X  # noqa: E402
import visoes  # noqa: E402

LIT = lambda s: {"expr": {"Literal": {"Value": s}}}      # noqa: E731
# cada passo é [id do botão, de quem é]; null volta ao começo. Devolve o que aparece depois de cada um
TELA = """
const nome = (xs) => xs.map((x) => x.o).sort();
console.log(JSON.stringify(casos.map(({ paginas, passos }) => { try { const js = M.juntar(paginas), p = js[0]; let est; const foto = (ligados) => { const v = M.vista(p, est), alvo = new E('div'), bar = new E('div'); M.pagina(alvo, v, () => 0); M.botoes(bar, p, est, () => 0, ligados);
    return { visuais: nome(v.visuais), lugares: Object.keys(v.lugares || {}), filtros: v.filtros, ligado: bar.f.filter((b) => b.a.role === 'status').map((b) => b.textContent).join(), clica: alvo.f.filter((e) => e.a.role === 'button').map((e) => e.a['aria-label']), navega: alvo.f.filter((e) => e.a.role === 'group').map((e) => e.f.map((b) => [b.textContent, b.a['aria-pressed']])), barra: bar.f.filter((b) => b.a.class !== 'pm-celular').map((b) => b.textContent) }; };
  const fotos = [foto()], com = foto(['UF = SP']).ligado; for (const [id, dono] of passos) { est = id === null ? undefined : M.apertar(p, est, id, dono); fotos.push(foto()); } return { abas: js.map((q) => q.titulo), fotos, com }; } catch (x) { return { erro: String(x.stack) }; } })));
"""


def na_tela(casos):
    import testes_formas as F
    r = subprocess.run(["node", "-e", F.PAGINA[:F.PAGINA.index("const acha")] + TELA, str(AQUI / "motor.js")], input=json.dumps(casos), capture_output=True, text=True, encoding="utf-8")
    return json.loads(r.stdout) if r.returncode == 0 else [{"erro": r.stderr[-400:]}] * len(casos)


def layout(sem_navegador=False):
    """Uma página com troca de gráfico por navegador, painel de filtro que abre e fecha, um botão que filtra e um bookmark sem botão."""
    import testes as T
    MES = ("Cal", "mes", False)

    def vis(tipo, nome, papeis, y, oculto=False, liga=None, objs=None, x=0):
        v = T.visual_antigo(tipo, papeis, nome, x, y, 300, 60, objs=objs)
        c = json.loads(v["config"])
        if oculto:
            c["singleVisual"]["display"] = {"mode": "hidden"}
        if liga:
            c["singleVisual"]["vcObjects"]["visualLink"] = [{"properties": {"show": LIT("true"), "type": LIT("'Bookmark'"), "bookmark": LIT(f"'{liga}'")}}]
        v["config"] = json.dumps(c)
        return v

    def marca(id_, nome, mostra, *, escolha=None, **op):
        vc = {k: {"singleVisual": {"display": {"mode": "hidden"}} if not x else {}} for k, x in mostra.items()}
        if escolha is not None:
            vc["UF"] = {"singleVisual": {"objects": {"general": [{"properties": {"filter": {"filter": T.filtro_in("Lojas", "uf", escolha)["filter"]}}}] if escolha else []}}}
        alvo = list(vc)
        if id_ == "alheio":
            alvo = ["A"]
        return {"name": id_, "displayName": nome, "options": {"suppressData": escolha is None, "applyOnlyToTargetVisuals": True, "targetVisualNames": alvo, **op}, "explorationState": {"sections": {"s1": {"visualContainers": vc}}}}
    vs = [vis("barChart", "A", {"Category": [T.UF], "Y": [T.V]}, 100), vis("barChart", "B", {"Category": [MES], "Y": [T.V]}, 100, True), vis("barChart", "C", {"Category": [("Cal", "ano", False)], "Y": [T.V]}, 300, True),
          vis("slicer", "UF", {"Values": [T.UF]}, 400, True), vis("shape", "Abrir", {}, 500, liga="abre"), vis("shape", "Fechar", {}, 500, True, liga="fecha", x=320), vis("shape", "SoSP", {}, 600, liga="sp"), vis("shape", "Limpa", {}, 600, liga="todos", x=320), vis("shape", "Varios", {}, 700, liga="dois"), vis("shape", "Outro", {}, 700, liga="alheio", x=320)]
    if not sem_navegador:
        vs.append(vis("bookmarkNavigator", "Nav", {}, 0, objs={"bookmarks": [{"properties": {"bookmarkGroup": LIT("'g'"), "selectedBookmark": LIT("'uf'")}}]}))
    lay = T.layout(vs)
    lay["config"] = json.dumps({"bookmarks": [
        {"name": "g", "displayName": "Troca", "children": [marca("uf", "Por UF", {"A": True, "B": False}), marca("mes", "Por mês", {"A": False, "B": True})]},
        marca("abre", "Abrir filtro", {"UF": True, "Fechar": True, "Abrir": False}), marca("fecha", "Fechar filtro", {"UF": False, "Fechar": False, "Abrir": True}),
        marca("sp", "Só SP", {}, escolha=["SP"], suppressDisplay=True), marca("todos", "Todas", {}, escolha=[], suppressDisplay=True), marca("dois", "SP e RJ", {}, escolha=["SP", "RJ"], suppressDisplay=True), marca("solta", "Por ano", {"C": True}), marca("alheio", "Outro", {"A": True}, escolha=["RJ"])]})
    return lay


def testar() -> list[str]:
    import testes as T
    falhas, feitos = [], []

    def ok(nome, x):
        feitos.append(nome)
        if not x:
            falhas.append("botões: " + nome)

    inv = T.lido(T.arquivo(layout(), T.tmsl()))
    plano = Q.Plano(inv).dic()
    pgs = plano["paginas"]
    mae = pgs[0]
    ok("a página de origem guarda os botões, e as criadas dizem de quem são", [b["id"] for b in mae.get("botoes", [])] == ["uf", "mes", "abre", "fecha", "sp", "todos", "dois", "solta", "alheio"] and len(pgs) > 1 and all(p.get("mae") == mae["id"] for p in pgs[1:]))
    if falhas:
        return falhas
    por = {b["id"]: b for b in mae["botoes"]}
    ok("o botão que filtra leva o valor, e o de limpar volta a Todos", por["sp"].get("filtros") == {"uf": "SP"} and por["todos"].get("filtros") == {"uf": X.TODOS} and "filtros" not in por["mes"])
    ok("filtro de quem não é alvo do botão não vale", "filtros" not in por["alheio"] and "nao" not in por["alheio"])
    ok("mais de um valor não cabe no filtro: o botão avisa em vez de filtrar errado", por["dois"].get("nao") is True and "filtros" not in por["dois"])
    ok("só o que nenhum botão da página alcança vai para a barra de cima", mae["barra"] == ["solta"])
    ds = lambda o: {v["dataset"] for p in pgs for v in p["visuais"] if v.get("o") == o}      # noqa: E731
    ok("o filtro do painel escondido vale em todos os gráficos, e a consulta não se repete", all(plano["datasets"][n]["filtros"] == ["uf"] for o in "ABC" for n in ds(o)) and all(len(ds(o)) == 1 for o in "ABC"))
    fid = [(f["visual"], f["estado"]) for f in plano["fidelidade"]]
    ok("o navegador conta como igual, e o filtro escondido, uma vez só", ("Nav", Q.IGUAL) in fid and sum(n == "UF" for n, _ in fid) == 1)
    ok("o aviso diz que o HTML e o React juntam as páginas", any("dentro da página de origem" in a for a in visoes.avisos(inv["relatorio"]["paginas"])))
    sem = Q.Plano(T.lido(T.arquivo(layout(True), T.tmsl()))).dic()["paginas"]
    ok("sem o navegador, o que ele mostrava vai para a barra", sorted(sem[0]["barra"]) == ["mes", "solta"])

    if not shutil.which("node"):
        ok("o Node precisa estar instalado no CI", not os.environ.get("GITHUB_ACTIONS"))
        return falhas
    r = na_tela([{"paginas": pgs, "passos": [["mes", "Nav"], ["abre", "Abrir"], ["solta", "barra"], ["fecha", "Fechar"], [None, None]]}, {"paginas": pgs[1:], "passos": []}, {"paginas": pgs, "passos": [["mes", "barra"]]}])
    for x in r:
        if x.get("erro"):
            falhas.append("botões: a tela quebrou: " + x["erro"])
    if falhas:
        return falhas
    f = r[0]["fotos"]
    ok("uma aba só, que abre como o original", r[0]["abas"] == ["Vendas"] and f[0]["visuais"] == ["A"] and f[0]["filtros"] == [] and f[0]["barra"] == ["Por ano", "Como a página abre"])
    ok("o navegador fica na página, com o botão do momento marcado", f[0]["navega"] == [[["Por UF", "true"], ["Por mês", "false"]]] and f[1]["navega"] == [[["Por UF", "false"], ["Por mês", "true"]]])
    ok("o navegador marca o botão mesmo quando o clique veio de outro lugar", r[2]["fotos"][1]["navega"] == [[["Por UF", "false"], ["Por mês", "true"]]])
    ok("cada clique muda só o que o botão guarda: os efeitos se somam", [x["visuais"] for x in f[1:4]] == [["B"], ["B"], ["B", "C"]])
    ok("o painel abre com o filtro e o botão de fechar, e fecha", f[2]["filtros"] == ["uf"] and f[2]["lugares"] == ["uf"] and "Fechar filtro" in f[2]["clica"] and "Abrir filtro" not in f[2]["clica"] and f[4]["filtros"] == [] and "Abrir filtro" in f[4]["clica"])
    ok("voltar ao começo desfaz tudo", f[5] == f[0])
    ok("o filtro que vale com o painel fechado aparece escrito", r[0]["com"].endswith("UF = SP") and not f[0]["ligado"] and "toda.filtros.filter((k) => !p.filtros.includes(k) && filtros[k] !== undefined)" in Q.PAGINA_JS)
    ok("se só a página criada foi escolhida, ela continua como aba", r[1]["abas"] == [p["titulo"] for p in pgs[1:]])
    print(f"botões: {len(feitos) - len(falhas)}/{len(feitos)}")
    return falhas


if __name__ == "__main__":
    ruins = testar()
    print("\n".join(f"FALHA {x}" for x in ruins))
    sys.exit(bool(ruins))

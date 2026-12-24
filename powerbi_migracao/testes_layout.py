"""Casos fictícios da aparência e da conferência de layout, sem rede: python3 powerbi_migracao/conferir_layout.py"""
from __future__ import annotations
import base64
import copy
import json
import pathlib
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile
import zlib

AQUI = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI), str(AQUI.parent / "governanca")]
import aparencia as A  # noqa: E402
import conferir_layout as C  # noqa: E402
import desenho as Q  # noqa: E402
import leitor as L  # noqa: E402

lit = lambda v: {"expr": {"Literal": {"Value": v}}}                                                  # noqa: E731
tom = lambda c: {"solid": {"color": lit(f"'{c}'") if isinstance(c, str) else {"expr": {"ThemeDataColor": {"ColorId": c[0], "Percent": c[1]}}}}}      # noqa: E731
g = lambda sel=None, **p: [{"properties": p, **({"selector": sel} if sel else {})}]                  # noqa: E731
BASE = {"name": "b", "dataColors": ["#112233", "#445566"], "background": "#FFFFFF", "foreground": "#000000", "cinza": "#777777", "textClasses": {"title": {"fontSize": 12, "color": "#242424"}, "label": {"fontSize": 9}, "callout": {"fontSize": 30}},
        "visualStyles": {"*": {"*": {"border": [{"show": False}], "categoryAxis": [{"labelColor": {"solid": {"color": "cinza"}}}]}}, "textbox": {"*": {"background": [{"show": False}]}}}}
DO_REL = {"name": "r", "dataColors": ["#AA0000", "#00AA00"], "visualStyles": {"*": {"*": {"border": [{"show": True, "radius": 6}]}}}}


def png(w, h, ponto, tipo=2, filtro=0) -> bytes:
    """PNG pequeno, com o filtro pedido, para o leitor desfazer."""
    n = {2: 3, 6: 4, 0: 1}[tipo]
    linhas, antes = [], bytes(w * n)
    for y in range(h):
        l = b"".join(bytes(ponto(x, y))[:3][:n] + (b"\xff" if n == 4 else b"") for x in range(w))
        cod = bytearray()
        for i, v in enumerate(l):
            a, b, c = l[i - n] if i >= n else 0, antes[i], antes[i - n] if i >= n else 0
            p = a + b - c
            pre = [0, a, b, (a + b) // 2, min((a, b, c), key=lambda q: (abs(p - q), (a, b, c).index(q)))][filtro]
            cod.append((v - pre) & 255)
        linhas.append(bytes([filtro]) + bytes(cod))
        antes = l
    ped = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))      # noqa: E731
    return b"\x89PNG\r\n\x1a\n" + ped(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, tipo, 0, 0, 0)) + ped(b"IDAT", zlib.compress(b"".join(linhas))) + ped(b"IEND", b"")


def testar() -> list[str]:
    import testes as T
    falhas, feitos = [], []

    def ok(nome, x):
        feitos.append(nome)
        print(("ok   " if x else "FALHA") + " layout: " + nome)
        if not x:
            falhas.append("layout: " + nome)

    # tema e cor
    tm = A.temas({"StaticResources/RegisteredResources/r.json": json.dumps(DO_REL), "StaticResources/SharedResources/BaseThemes/b.json": json.dumps(BASE)})
    ok("o tema do relatório vale mais que o tema-base, e o que ele não diz vem do base", tm["cores"][0] == "#AA0000" and tm["padrao"]["*"]["borda"] == {"mostra": True, "raio": 6} and tm["nomes"]["cinza"] == "#777777")
    ok("cor do tema: 0 é o fundo, 1 é o texto, 2 é a primeira série", [A.cor(f"tema:{i}:0", tm) for i in (0, 1, 2, 3)] == ["#ffffff", "#000000", "#aa0000", "#00aa00"])
    ok("percentual positivo clareia, negativo escurece", (A.cor("tema:1:0.6", tm), A.cor("tema:0:-0.3", tm)) == ("#999999", "#b2b2b2"))
    ok("cor que não existe no tema não é inventada", A.cor("tema:9:0", tm) is None and A.cor("vermelho", tm) is None)

    # o que o visual diz
    objs = {"dataPoint": [{"properties": {"fill": tom("#0000FF")}, "selector": {"metadata": "Vendas.V"}}, {"properties": {"fill": tom((3, 0))}, "selector": {"data": [{"scopeId": {"Comparison": {"Right": {"Literal": {"Value": "'SP'"}}}}}]}}],
            "categoryAxis": g(fontSize=lit("15D")), "labels": g(show=lit("true"), labelDisplayUnits=lit("1000D")), "legend": g(position=lit("'Bottom'")), "plotArea": g(transparency=lit("5D"))}
    caixa = {"background": g(color=tom("#EEEEEE"), transparency=lit("50D")), "border": g(show=lit("true"), color=tom((1, 0)), width=lit("2D")), "title": g(fontColor=tom("#123456"), fontSize=lit("18D"), bold=lit("true"))}
    d = A.ler("columnChart", objs, caixa)
    e = A.estilo("columnChart", d, tm)
    ok("título: cor, negrito e tamanho em pixels", e["titulo"]["cor"] == "#123456" and e["titulo"]["tam"] == 24 and e["titulo"]["negrito"] is True)
    ok("caixa: fundo com transparência, borda com largura e canto do tema", e["caixa"]["fundo"] == "rgba(238, 238, 238, 0.50)" and e["caixa"]["borda"] == "2px solid #000000" and e["caixa"]["raio"] == 6)
    ok("eixo, legenda e unidade do rótulo", e["eixo_cat"]["tam"] == 20 and e["eixo_cat"]["cor"] == "#777777" and e["legenda"]["pos"] == "Bottom" and e["rotulos"]["unidade"] == 1000)
    ok("cor por série e por valor", e["cores"] == {"campo:V": "#0000ff", "valor:SP": "#00aa00"})
    ok("o que o painel não desenha fica escrito", d.get("fora") == ["plotArea.transparency"])
    regra = A.ler("columnChart", {"dataPoint": g(fill={"solid": {"color": {"expr": {"FillRule": {}}}}})}, {})
    ok("cor por regra não vira cor fixa: fica escrita", regra == {"fora": ["cor por regra"]})
    ok("sem tema e sem formatação, nada muda", A.estilo("columnChart", {}, {}) == {})
    ok("com tema, o rótulo do gráfico nasce desligado, como no Power BI", A.estilo("columnChart", {}, tm)["rotulos"]["mostra"] is False)
    ruim = A.estilo("card", A.ler("card", {}, {"title": g(fontFamily=lit("'x;background:url(http://a.b)'"), fontColor=tom("red;}"))}), {})
    ok("fonte ou cor maliciosa não passa", not re.search(r"[;:()]", json.dumps(ruim.get("titulo", {}).get("fonte", ""))) and "cor" not in ruim.get("titulo", {}))
    par = A.ler("textbox", {"general": [{"properties": {"paragraphs": [{"textRuns": [{"value": " "}]}, {"horizontalTextAlignment": "center", "textRuns": [{"value": "Oi", "textStyle": {"fontSize": "18pt", "fontWeight": "bold", "color": "#ABCDEF"}}]}]}}]}, {})
    ok("texto solto: letra do parágrafo escrito", A.estilo("textbox", par, tm)["paragrafos"] == [{"cor": "#abcdef", "tam": 24, "alinha": "center", "negrito": True}])

    # página inteira: leitura, plano e HTML
    px = png(4, 4, lambda x, y: (200, 30, 30))
    forma = T.visual_antigo("shape", {}, None, 0, 0, 1280, 60, objs={"shape": g(tileShape=lit("'rectangleRounded'"), rectangleRoundedCurve=lit("12L")), "fill": g({"id": "default"}, fillColor=tom("#101010")), "outline": g(show=lit("false"))})
    estrela = T.visual_antigo("shape", {}, "estrela", 900, 80, 50, 50, objs={"shape": g(tileShape=lit("'star5'"))})
    foto = T.visual_antigo("image", {}, "logo", 10, 5, 50, 50, objs={"general": [{"properties": {"imageUrl": {"expr": {"ResourcePackageItem": {"PackageName": "RegisteredResources", "PackageType": 1, "ItemName": "logo.png"}}}}}]})
    barra = T.visual_antigo("clusteredColumnChart", {"Category": [T.UF], "Y": [T.V]}, "Por UF", 0, 200, 600, 400, objs=objs)
    slicer = T.visual_antigo("slicer", {"Values": [T.UF]}, "UF", 640, 80, 200, 80)
    lay = T.layout([forma, estrela, foto, barra, slicer])
    lay["sections"][0]["config"] = json.dumps({"objects": {"background": g(color=tom("#0000FF"), transparency=lit("50D"))}})
    b = T.arquivo(lay, T.tmsl())
    with tempfile.TemporaryDirectory() as t:
        f = pathlib.Path(t) / "x.pbit"
        f.write_bytes(b if isinstance(b, bytes) else pathlib.Path(b).read_bytes())
        with zipfile.ZipFile(f, "a") as z:
            z.writestr("Report/StaticResources/RegisteredResources/logo.png", px)
            z.writestr("Report/StaticResources/RegisteredResources/r.json", json.dumps(DO_REL))
            z.writestr("Report/StaticResources/SharedResources/BaseThemes/b.json", json.dumps(BASE))
        inv = L.ler(str(f))
        plano = Q.Plano(inv).dic()
        pg = plano["paginas"][0]
        v = pg["visuais"][0]
        ok("a página traz a cor de fundo já misturada com o papel de parede", pg["fundo"] == "#8080ff")
        ok("a forma e a imagem são desenhadas; a estrela não, e fica escrito", len(pg["enfeites"]) == 2 and pg["enfeites"][0]["fundo"] == "#101010" and pg["enfeites"][0]["raio"] == "12px" and any("star5" in x["nota"] and x["para"] == "—" for x in plano["fidelidade"]))
        ok("a imagem vai dentro do arquivo", any(x.get("imagem") == "data:image/png;base64," + base64.b64encode(px).decode() for x in pg["enfeites"]))
        ok("o filtro fica no lugar do original", list(pg["lugares"].values())[0]["x"] == 640 and list(pg["lugares"]) == ["uf"])
        ok("a cor da série chega pelo rótulo que aparece na tela", v["estilo"]["cores"] == {v["colunas"][1]["rotulo"]: "#0000ff", "SP": "#00aa00"})
        arrumada = copy.deepcopy(inv)
        import escopo
        escopo.arrumar(arrumada["relatorio"], "organizado")
        pa = Q.Plano(arrumada).dic()["paginas"][0]
        ok("página reorganizada não carrega forma, lugar de filtro nem letra do original", not any(k in pa for k in ("enfeites", "lugares", "fundo")) and "estilo" not in pa["visuais"][0])
        nomes = [c["nome"] for c in v["colunas"]]
        dados = {"datasets": {v["dataset"]: {"colunas": nomes, "filtros": ["uf"], "linhas": [["Todos", "SP", 5000], ["Todos", "RJ", 3000]]}}, "escolhas": {"uf": ["Todos", "SP"]}, "gerado_em": "01/01/2026"}
        pasta = pathlib.Path(t) / "saida"
        (pasta / "html").mkdir(parents=True)
        (pasta / "html" / "relatorio.html").write_text(Q.html(plano, dados), encoding="utf-8")

        # pelo arquivo
        r = {x["visual"]: x for x in C.pelo_arquivo(inv, plano)}
        ok("pelo arquivo: no lugar certo com ajuste fino de fora é detalhe, e a forma sem desenho é para olhar", r["Por UF"]["situacao"] == C.DETALHE and r["estrela"]["situacao"] == C.OLHAR and r["UF"]["situacao"] == C.IGUAL)
        torto = copy.deepcopy(plano)
        torto["paginas"][0]["visuais"][0]["x"] += 5
        ok("pelo arquivo: visual fora do lugar é achado", {x["visual"]: x for x in C.pelo_arquivo(inv, torto)}["Por UF"]["situacao"] == C.OLHAR)
        torto["paginas"][0]["enfeites"] = []
        ok("pelo arquivo: imagem que sumiu é achada", {x["visual"]: x for x in C.pelo_arquivo(inv, torto)}["logo"]["situacao"] == C.OLHAR)

        # pela imagem
        for fl in range(5):
            for ti in (2, 6):
                p = png(7, 5, lambda x, y: (x * 30, y * 50, (x * y) % 256), ti, fl)
                w, h, q = C.ler_png(p)
                if (w, h, q) != (7, 5, b"".join(bytes((x * 30, y * 50, (x * y) % 256)) for y in range(5) for x in range(7))):
                    ok(f"PNG com filtro {fl} e tipo {ti}", False)
        for nome, x in (("que não é PNG", b"GIF89a"), ("cortado", png(7, 5, lambda x, y: (1, 2, 3))[:45])):
            try:
                C.ler_png(x)
                ok(f"arquivo {nome} é recusado", False)
            except (C.Erro, zlib.error, struct.error):
                ok(f"arquivo {nome} é recusado", True)
        tela = lambda fundo, cor, x0=20: png(160, 90, lambda x, y: cor if x0 <= x < x0 + 40 and 20 <= y < 80 else fundo)       # noqa: E731
        pag = [{"titulo": "P", "largura": 1280, "altura": 720, "oculta": False, "visuais": [{"titulo": "G", "tipo": "barra", "x": 80, "y": 80, "w": 800, "h": 600}]}]
        base = tela((255, 255, 255), (20, 60, 200))
        faz = lambda o: C.pela_imagem(pag, {"P": base}, {"P": o})[1]                    # noqa: E731
        ok("a mesma imagem é parecida", faz(base)["situacao"] == C.IGUAL)
        ok("fundo de outra cor é achado", "fundo #ffffff no original e #c8c8c8 aqui" in faz(tela((200, 200, 200), (20, 60, 200)))["nota"])
        ok("série de outra cor é achada", "cor do desenho" in faz(tela((255, 255, 255), (200, 60, 20)))["nota"])
        ok("desenho em outro lugar é achado", "outro lugar" in faz(tela((255, 255, 255), (20, 60, 200), 65))["nota"])
        ok("visual sem desenho nenhum é achado", faz(png(160, 90, lambda x, y: (255, 255, 255)))["situacao"] == C.OLHAR)
        ok("foto com menus ou margens não conta como conferida", C.pela_imagem(pag, {"P": png(100, 90, lambda x, y: (0, 0, 0))}, {"P": base})[0]["situacao"] == C.SEM)
        pendente = [{**pag[0], "visuais": [{**pag[0]["visuais"][0], "pendente": "x"}]}]
        ok("visual não convertido não passa por parecido", C.pela_imagem(pendente, {"P": base}, {"P": base})[1]["situacao"] == C.OLHAR)

        pp = pathlib.Path(t) / "e.pptx"
        with zipfile.ZipFile(pp, "w") as z:
            for n in (1, 2, 10):
                z.writestr(f"ppt/slides/slide{n}.xml", "<a/>")
                z.writestr(f"ppt/slides/_rels/slide{n}.xml.rels", f'<R xmlns="u"><Relationship Target="../media/i{n}.png"/><Relationship Target="../media/icone.png"/></R>')
                z.writestr(f"ppt/media/i{n}.png", b"x" * 50 + str(n).encode())
            z.writestr("ppt/media/icone.png", b"y")
        ok("do .pptx sai uma imagem por página, na ordem do relatório", [x[50:] for x in C.originais(pp, ["a", "b", "c"]).values()] == [b"1", b"2", b"10"])
        try:
            C.originais(pp, ["a", "b"])
            ok("número de imagens diferente do de páginas é recusado", False)
        except C.Erro as x:
            ok("número de imagens diferente do de páginas é recusado", "3 imagens" in str(x))

        r = C.conferir(pasta, inv, plano)
        ok("sem a foto do original, a imagem fica como não conferida", r["imagem"] is None and "**Não conferida**" in (pasta / "LAYOUT.md").read_text(encoding="utf-8"))
        orig = pathlib.Path(t) / "o.png"
        orig.write_bytes(png(128, 72, lambda x, y: (255, 0, 0)))
        r = C.conferir(pasta, inv, plano, orig, fotos=lambda *a: {"Vendas": png(128, 72, lambda x, y: (128, 128, 255))})
        ok("com a foto, a diferença vai ao LAYOUT.md e as duas ao LAYOUT.html", any(i["situacao"] == C.OLHAR for i in r["imagem"]) and "#ff0000" in (pasta / "LAYOUT.md").read_text(encoding="utf-8") and (pasta / "LAYOUT.html").read_text(encoding="utf-8").count("data:image/png") == 4)

        if C.navegador():      # o desenho de verdade: as cores do arquivo chegam à tela
            fotos = C.fotografar(pasta / "html" / "relatorio.html", [pg], pasta / "layout")
            w, h, q = C.ler_png(fotos["Vendas"])
            em = lambda x, y: tuple(q[(y * w + x) * 3:(y * w + x) * 3 + 3])             # noqa: E731
            perto = lambda a, b: max(abs(i - j) for i, j in zip(a, b)) <= 12            # noqa: E731
            ok("no navegador: página, faixa e imagem com a cor do original", (w, h) == (1280, 720) and perto(em(1000, 650), (128, 128, 255)) and perto(em(700, 30), (16, 16, 16)) and perto(em(35, 30), (200, 30, 30)))
            tons = {(q[i] >> 5, q[i + 1] >> 5, q[i + 2] >> 5) for i in range(0, len(q), 3)}
            ok("no navegador: as barras com a cor da série e a do valor", (0, 0, 7) in tons and (0, 5, 0) in tons)
        else:
            print("pulado layout: sem Chrome nem Edge, o desenho na tela não foi conferido")

    if shutil.which("node"):
        r = subprocess.run(["node", "-e", "const fs=require('fs');const M=new Function(fs.readFileSync(process.argv[1],'utf8')+';return Motor')();const f={t:'numero',casas:0};"
                            "console.log(JSON.stringify([M.fmt(5000,{...f,unidade:1000,dec:1},true),M.fmt(5000,{...f,unidade:1},true),M.fmt(5000,f,true)]))", str(AQUI / "motor.js")], capture_output=True, text=True, encoding="utf-8")
        ok("a unidade do original vale no número: mil, inteiro e automática", r.returncode == 0 and json.loads(r.stdout) == ["5,0 mil", "5.000", "5,00 mil"])
    print(f"layout: {len(feitos) - len(falhas)}/{len(feitos)}")
    return falhas


if __name__ == "__main__":
    sys.exit(1 if testar() else 0)

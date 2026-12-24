"""Testes das provas da homologação: a formatação lida do arquivo (estilo.py), as três provas do layout (layout.py) e os números
por outros caminhos (provas.py). O relatório é inventado, e cada prova é testada com o defeito que ela existe para pegar.

A parte do navegador precisa de Chrome, Edge ou Chromium; sem ele, é pulada com aviso, e no GitHub reprova (--exigir-contas).

  python3 powerbi_migracao/testes_layout.py [estilo|layout|provas]
  python3 powerbi_migracao/layout.py testar      (o mesmo vale para estilo.py e provas.py)"""
from __future__ import annotations

import base64
import contextlib
import copy
import io
import json
import os
import pathlib
import struct
import sys
import tempfile
import zipfile
import zlib

import desenho as Q
import estilo as E
import homologar as H
import layout as Y
import migrar as M
import provas as N
import testes as T
import testes_periodo as TP

lit = lambda x: {"expr": {"Literal": {"Value": x}}}          # noqa: E731
da_cor = lambda x: {"solid": {"color": lit(f"'{x}'")}}       # noqa: E731
do_tema = lambda i, p=0: {"solid": {"color": {"expr": {"ThemeDataColor": {"ColorId": i, "Percent": p}}}}}      # noqa: E731
props = lambda **k: [{"properties": k}]                      # noqa: E731
TEMA = {"name": "t", "dataColors": ["#0B6E4F", "#E07A1F", "#3D5A80"], "background": "#FFFFFF", "foreground": "#222222",
        "visualStyles": {"*": {"*": {"border": [{"show": True, "color": {"solid": {"color": "#C0C0C0"}}}]}}}, "textClasses": {"title": {"fontSize": 13, "color": "#0B6E4F"}}}
BASE = {"name": "base", "dataColors": ["#118DFF"], "visualStyles": {"*": {"*": {"dropShadow": [{"show": True}]}}}, "textClasses": {"title": {"fontFace": "Segoe UI"}}}


def png(w, h, cor=(200, 30, 30)) -> bytes:
    p = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))        # noqa: E731
    return b"\x89PNG\r\n\x1a\n" + p(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + p(b"IDAT", zlib.compress((b"\0" + bytes(cor) * w) * h)) + p(b"IEND", b"")


def vis(tipo, papeis, x, y, w, h, nome, titulo=None, objs=None, caixa=None, z=0) -> dict:
    v = T.visual_antigo(tipo, papeis, titulo, x, y, w, h, objs=objs)
    c = json.loads(v["config"])
    c["name"] = nome
    c["singleVisual"]["vcObjects"] = {**c["singleVisual"].get("vcObjects", {}), **(caixa or {})}
    if titulo and (caixa or {}).get("title"):
        c["singleVisual"]["vcObjects"]["title"] = [{"properties": {**caixa["title"][0]["properties"], "text": lit(f"'{titulo}'")}}]
    return {**v, "z": z, "config": json.dumps(c)}


def relatorio() -> bytes:
    """Duas páginas, com tema, fundo, imagem, forma, botão, filtro, cartão, barras com cor própria e tabela com total."""
    rec = {"expr": {"ResourcePackageItem": {"PackageName": "RegisteredResources", "PackageType": 1, "ItemName": "logo.png"}}}
    p1 = [vis("image", {}, 20, 16, 120, 60, "logo", objs={"general": props(imageUrl=rec)}, z=3),
          vis("basicShape", {}, 0, 0, 1280, 90, "faixa", objs={"general": props(shapeType=lit("'rectangle'")), "fill": props(fillColor=do_tema(4))}, z=1),
          vis("textbox", {}, 160, 20, 500, 50, "tt", objs={"general": [{"properties": {"paragraphs": [{"textRuns": [{"value": "Vendas do ano", "textStyle": {"fontSize": "20pt", "color": "#FFFFFF", "fontWeight": "bold"}}]}]}}]}, z=2),
          vis("slicer", {"Values": [T.UF]}, 980, 110, 280, 80, "seg", objs={"data": props(mode=lit("'Dropdown'"))}),
          vis("card", {"Values": [T.V]}, 20, 110, 300, 130, "cartao", "Receita", {"labels": props(color=da_cor("#B3261E"), labelDisplayUnits=lit("1D"), labelPrecision=lit("2L"))}),
          vis("clusteredBarChart", {"Category": [T.UF], "Y": [T.V]}, 20, 260, 600, 420, "barras", "Por estado", {"dataPoint": props(fill=da_cor("#7A1FA2")), "labels": props(show=lit("true"))},
              {"background": props(color=da_cor("#F1ECFA")), "title": props(fontColor=da_cor("#7A1FA2"), fontSize=lit("16D"))}),
          vis("tableEx", {"Values": [T.UF, T.V]}, 660, 260, 600, 420, "tab", "Tabela", {"columnHeaders": props(backColor=da_cor("#0B6E4F"), fontColor=da_cor("#FFFFFF"))})]
    p2 = [vis("actionButton", {}, 20, 20, 160, 44, "voltar", objs={"text": props(text=lit("'Voltar'"), show=lit("true")), "fill": props(fillColor=da_cor("#E07A1F"))},
              caixa={"visualLink": props(show=lit("true"), type=lit("'PageNavigation'"), navigationSection=lit("'s1'"))}),
          vis("columnChart", {"Category": [T.UF], "Y": [T.V]}, 20, 90, 800, 420, "col", "Colunas"),
          vis("slicer", {"Values": [("Cal", "data", False)]}, 640, 14, 200, 66, "per", "Período", objs=TP.JAN_FEV)]
    lay = {"sections": [{"name": "s1", "displayName": "Resumo", "width": 1280, "height": 720, "filters": "[]", "visualContainers": p1,
                         "config": json.dumps({"objects": {"background": props(color=da_cor("#E8EEF4"), transparency=lit("0D"))}})},
                        {"name": "s2", "displayName": "Detalhe", "width": 960, "height": 540, "filters": "[]", "config": "{}", "visualContainers": p2}], "filters": "[]"}
    r = "Report/StaticResources/"
    return T.arquivo(lay, T.tmsl(), {r + "RegisteredResources/logo.png": png(120, 60), r + "RegisteredResources/tema.json": json.dumps(TEMA), r + "SharedResources/BaseThemes/base.json": json.dumps(BASE)})


def montar(pasta: pathlib.Path) -> tuple[dict, dict, dict]:
    """Gera a pasta da migração e põe os números. Sem DuckDB, os números são os da mesma conta feita à mão."""
    inv = T.lido(relatorio())
    with contextlib.redirect_stdout(io.StringIO()):
        M.gerar(copy.deepcopy(inv), pasta, {})
        (pasta / "inventario.json").write_text(json.dumps(inv, default=str), encoding="utf-8")
        M.consultar(pasta, T.executor_de(T.banco()))
    plano, dados = (json.loads((pasta / f).read_text(encoding="utf-8")) for f in ("plano.json", "dados.json"))
    return json.loads((pasta / "inventario.json").read_text(encoding="utf-8")), plano, dados


def por(achados, prova) -> dict:
    return {(a["pagina"], a["visual"]): a for a in achados if a["prova"] == prova}


# ---------- estilo ----------

def casos_estilo(ok):
    t = {"cores": ["#112233", "#445566"], "texto": "#010203", "cartao": "#FAFAFA"}
    ok("cor do tema: 0 é o fundo, 1 é o texto, 2 é a primeira cor", [E.cor(do_tema(i), t) for i in (0, 1, 2, 3)] == ["#FAFAFA", "#010203", "#112233", "#445566"])
    ok("cor do tema: o tom clareia e escurece", (E.cor(do_tema(2, 0.5), t), E.cor(do_tema(2, -0.5), t)) == ("#889099", "#08111A"))
    ok("cor por regra ou por medida não vira cor inventada", E.cor({"solid": {"color": {"expr": {"Measure": {}}}}}, t) is None and E.cor("red;x:url(1)", t) is None)
    ok("tamanho em pontos vira pixels", (E.px("12"), E.px(9), E.px("16px"), E.px("x")) == (16.0, 12.0, 16.0, None))
    est = T.lido(relatorio())["relatorio"]
    v = {x["id"]: x["estilo"] for p in est["paginas"] for x in p["visuais"]}
    ok("o que está no visual vale mais que o tema", v["barras"]["caixa"]["fundo"] == "#F1ECFA" and v["barras"]["titulo"]["cor"] == "#7A1FA2" and v["barras"]["titulo"]["tam"] == 21.3)
    ok("o que está no tema vale mais que o padrão", v["tab"]["titulo"].get("cor") == "#0B6E4F" and v["tab"]["caixa"].get("borda") == "#C0C0C0")
    ok("o tema próprio soma ao de fábrica, sem apagar", v["tab"]["caixa"].get("sombra") is True and v["tab"]["titulo"].get("fonte") == "Segoe UI")
    ok("a cor da faixa vem do tema, e o fundo da página, dela", v["faixa"]["forma"]["fundo"] == "#3D5A80" and est["paginas"][0]["estilo"]["fundo"] == "#E8EEF4")
    ok("a imagem vem junto do relatório", v["logo"]["imagem"]["recurso"] == "logo.png" and est["recursos"]["logo.png"].startswith("data:image/png;base64,"))
    ok("fundo de página sem transparência escrita fica branco, como no Power BI", E.pagina({"background": props(color=da_cor("#FF0000"))})["fundo"] == "#FFFFFF")
    ok("formatação que o motor não desenha aparece", E.ler("clusteredBarChart", {"plotArea": props(transparency=lit("10D"))}, {}).get("ficou") == ["plotArea.transparency"])
    ok("ajuste de estilo: soma só o que mudou", E.ajustar(v["barras"], {"titulo": {"cor": "#000000"}, "motivo": "m"})["titulo"] == {**v["barras"]["titulo"], "cor": "#000000"})
    ok("ajuste de estilo: cor inválida é recusada", "cor" in T.erro(E.ajustar, {}, {"titulo": {"cor": "red;}"}}))
    ok("ajuste de estilo: posição não se ajusta", "Posição" in T.erro(E.ajustar, {}, {"x": {"a": 1}}))
    inv = T.lido(relatorio())
    ok("ajuste para um visual que não existe para com erro", "não está no relatório" in T.erro(lambda: Q.Plano(inv, {"estilos": {"Resumo/Nada": {"titulo": {"tam": 9}, "motivo": "m"}}}).dic()))


# ---------- layout ----------

def _mexer(pasta, foto: pathlib.Path, w, h, js, escala=1.5) -> bytes:
    """A foto com um defeito plantado, em outro tamanho e em JPEG, como sairia de outra máquina."""
    f = pasta / "mexer.html"
    f.write_text(f"""<body><script>const i=new Image();i.onload=()=>{{const c=document.createElement('canvas');c.width={w};c.height={h};const x=c.getContext('2d');x.drawImage(i,0,0,{w},{h},0,0,{w},{h});{js};
      const d=document.createElement('canvas');d.width={w}*{escala};d.height={h}*{escala};d.getContext('2d').drawImage(c,0,0,d.width,d.height);const s=document.createElement('script');s.type='application/json';s.id='foto';s.textContent=JSON.stringify(d.toDataURL('image/jpeg',0.85));document.body.appendChild(s)}};i.src="{Y._uri(foto)}"</script></body>""", encoding="utf-8")
    return base64.b64decode(Y._json_da_pagina(Y.abrir(f, "", "--dump-dom"), "foto").split(",")[1])


def casos_layout(ok):
    with tempfile.TemporaryDirectory() as tmp:
        pasta = pathlib.Path(tmp)
        inv, plano, dados = montar(pasta)
        ruim = lambda f, **k: [(a["visual"], a["motivos"]) for a in Y.no_arquivo(inv, f(copy.deepcopy(plano)) if f else plano, **k) if not a["ok"]]      # noqa: E731
        ok("arquivo: relatório migrado inteiro passa", not ruim(None))

        def muda(id_, **k):
            def f(p):
                next(v for g in p["paginas"] for v in g["visuais"] + g["enfeites"] if v["origem"] == id_).update(k)
                return p
            return f

        def tira(p):
            p["paginas"][0]["enfeites"] = [e for e in p["paginas"][0]["enfeites"] if e["origem"] != "logo"]
            return p
        ok("arquivo: visual fora do lugar aparece", [m for _, m in ruim(muda("tab", x=690))] == [["esquerda 690, e no original 660"]])
        ok("arquivo: visual que sumiu aparece", len(ruim(tira)) == 1)
        ok("arquivo: página que sumiu aparece", ruim(lambda p: {**p, "paginas": p["paginas"][:1]}) == [("página", ["a página não foi migrada"])])
        ok("arquivo: formatação perdida aparece, e a ajustada pelo dono, não", len(ruim(muda("tab", estilo={}))) == 1 and not ruim(muda("tab", estilo={}), ajustes=["Resumo/Tabela"]))
        ok("arquivo: camada invertida aparece", any("camadas" in m[0] for _, m in ruim(muda("faixa", z=9))))
        ok("arquivo: página de outro tamanho aparece", any("tamanho" in m[0] for _, m in ruim(lambda p: (p["paginas"][0].update(altura=900), p)[1])))

        its = Y.itens([Y._achado(q, "P", "V", False, ["x"]) for q in Y.PROVAS], {})
        ok("diferença de layout reprova nas três provas, e só a da foto não bloqueia", [(i["resultado"], i["bloqueia"]) for i in its] == [(H.REPROVADO, True), (H.REPROVADO, True), (H.REPROVADO, False)])
        moeda = {"t": "moeda", "pre": "R$ ", "casas": 2}
        ok("tela: o número é escrito por uma conta à parte", [Y.escrito(*x).replace("\xa0", " ") for x in ((1234567.891, moeda), (1234567, moeda, True), (0.4333, {"t": "percentual", "casas": 1}), (None, moeda, True), ("2026-01-07", {"t": "data"}))] ==
           ["R$ 1.234.567,89", "R$ 1,23 mi", "43,3%", "(Em branco)", "07/01/2026"])

        # importar a foto do original
        (pasta / "f").mkdir()
        grava = lambda n, b: ((pasta / "f" / n).write_bytes(b), pasta / "f" / n)[1]       # noqa: E731
        a, b = png(1280, 720), png(1920, 1080, (1, 2, 3))
        ok("foto: pelo nome da página, em qualquer tamanho com a mesma proporção", Y.importar(pasta, [grava("Resumo.png", b)])["faltam"] == ["Detalhe"] and Y._indice(pasta)["p1"]["titulo"] == "Resumo")
        ok("foto: sem saber de que página é, recusa", "não sei de que página" in T.erro(Y.importar, pasta, [grava("captura de tela.png", a)]))
        ok("foto: com o menu junto, recusa", "recorte só a página" in T.erro(Y.importar, pasta, [grava("Detalhe.png", png(1280, 900))]))
        ok("foto: o que não é imagem, recusa", "não é um PNG" in T.erro(Y.importar, pasta, [grava("Detalhe.png", b"%PDF")]))
        z = io.BytesIO()
        with zipfile.ZipFile(z, "w") as k:
            k.writestr("x/Resumo.png", a)
            k.writestr("x/Detalhe.png", png(960, 540))
        ok("foto: .zip com uma por página", Y.importar(pasta, [grava("e.zip", z.getvalue())])["faltam"] == [])

        def pptx(fotos):
            z = io.BytesIO()
            with zipfile.ZipFile(z, "w") as k:
                n = len(fotos)
                k.writestr("ppt/presentation.xml", "<p:sldIdLst>" + "".join(f'<p:sldId id="{256 + i}" r:id="r{i}"/>' for i in range(n)) + "</p:sldIdLst>")
                k.writestr("ppt/_rels/presentation.xml.rels", "".join(f'<Relationship Id="r{i}" Type="s" Target="slides/slide{n - i}.xml"/>' for i in range(n)))
                for i, f in enumerate(fotos):
                    k.writestr(f"ppt/slides/_rels/slide{n - i}.xml.rels", f'<Relationship Id="a" Target="../media/i{i}.png"/>' if f else "")
                    if f:
                        k.writestr(f"ppt/media/i{i}.png", f)
            return z.getvalue()
        um, dois = png(1280, 720, (9, 9, 9)), png(960, 540, (7, 7, 7))
        Y.importar(pasta, [grava("r.pptx", pptx([None, um, dois]))])
        ok("foto: .pptx na ordem dos slides, sem contar a capa", (pasta / "original/p1.png").read_bytes() == um and (pasta / "original/p2.png").read_bytes() == dois)
        ok("foto: .pptx com menos páginas que o relatório, recusa", "exporte de novo" in T.erro(Y.importar, pasta, [grava("r.pptx", pptx([um]))]))

        # o pedido ao Power BI
        pedidos = []

        def http(met, url, tk, corpo=None):
            pedidos.append((met, url.split("/reports/")[1], corpo))
            if met == "POST":
                return (403 if corpo["format"] == "PNG" else 202), {}, b'{"id":"e1"}'
            return 200, {}, pptx([um, dois]) if url.endswith("/file") else b'{"status":"Succeeded"}'
        api = {"relatorio": {"grupo": "/groups/g", "id": "r1"}}
        Y.do_link(pasta, api, lambda _: "t", http, lambda _: None)
        ok("link: sem PNG liberado, tenta PPTX, e pede as páginas pelo nome interno", Y._indice(pasta)["p1"]["fonte"] == "link" and [p["pageName"] for p in pedidos[0][2]["powerBIReportConfiguration"]["pages"]] == ["s1", "s2"])
        ok("link: sem capacidade, diz o que falta", "capacidade" in T.erro(Y.do_link, pasta, api, lambda _: "t", lambda *a: (403, {}, b"{}"), lambda _: None, tipo=Y.SemProva))

        antes = os.environ.get("PBI_NAVEGADOR")
        os.environ["PBI_NAVEGADOR"] = ""
        its = Y.provar(pasta, inv, plano, dados)
        os.environ.pop("PBI_NAVEGADOR") if antes is None else os.environ.update(PBI_NAVEGADOR=antes)
        ok("sem navegador, tela e imagem ficam como não conferidas, nunca como aprovadas", {i["id"] for i in its if i["resultado"] == H.NAO_CONFERIDO} == {"Y:tela", "Y:imagem"} and not any(i["id"].startswith(("Y:tela:", "Y:imagem:")) for i in its))
        ok("página arrumada por escolha não se compara", Y.provar(pasta, {"relatorio": {"arrumado": "x"}}, plano, dados)[0]["resultado"] == H.INFO)
        if not Y.navegador():
            return False

        # tela: o defeito é plantado no HTML pronto ou no dado, e o plano continua certo
        html = pasta / "html" / "relatorio.html"
        bom = html.read_text(encoding="utf-8")

        def tela(de="", para="", d=dados):
            if de not in bom:
                raise AssertionError(de)
            html.write_text(bom.replace(de, para) if de else bom, encoding="utf-8")
            m = Y._json_da_pagina(Y.abrir(html, "#medir", "--dump-dom", "--window-size=1600,1200"), "medida")
            html.write_text(bom, encoding="utf-8")
            return {a["visual"]: " ".join(a["motivos"]) for a in Y.na_tela(plano, m, d) if not a["ok"]}
        r = tela()
        ok(f"tela: página certa passa {r or ''}", not r)
        r = tela("</style>", '[data-id="p1_7"]{margin-left:30px}[data-id="p1_6"]{background:#fff!important}[data-id="p1_4"]{display:none!important}</style>')
        ok(f"tela: visual deslocado, com outro fundo ou que não abriu {r}", "apareceu em" in r.get("Tabela", "") and "fundo" in r.get("Por estado", "") and "Receita" in r)
        r = tela("e.de && e.ate ?", "false ?")
        ok(f"tela: o filtro de datas mostra o período do original {r}", "período" in r.get("Período", "") and len(r) == 1)
        d2 = json.loads(json.dumps(dados))
        for ln in d2["datasets"]["p1_tabela"]["linhas"]:
            ln[-1] = 999.0
        r = tela(d=d2)
        ok(f"tela: número diferente do dado aparece {r}", "a tabela mostra" in r.get("Tabela", "") and len(r) == 1)

        # imagem: a foto de hoje, com um defeito por vez, faz o papel do original
        import shutil
        shutil.rmtree(pasta / "original")
        caps = Y.fotografar(pasta, plano)
        ok("foto: a do relatório novo não serve de original", "relatório novo" in T.erro(Y.importar, pasta, [grava("Resumo.png", caps["p1"].read_bytes())]))
        cor2 = f"const q=[...x.getImageData(4,4,1,1).data].slice(0,3).join();x.fillStyle=q==='{{}}'?'#0f0':'#f00';x.fillRect(0,0,{{}},{{}})"
        verde = lambda k, w, h, rgb: _mexer(pasta, caps[k], w, h, cor2.format(rgb, w, h), 1) == _mexer(pasta, caps[k], w, h, f"x.fillStyle='#0f0';x.fillRect(0,0,{w},{h})", 1)      # noqa: E731
        ok("foto: cada página sai na foto dela, no tamanho do original", verde("p1", 1280, 720, "61,90,128") and verde("p2", 960, 540, "255,255,255"))
        guarda = {k: f.read_bytes() for k, f in caps.items()}

        def imagem(js="", p2=None):
            (pasta / "b1.png").write_bytes(guarda["p1"])
            (pasta / "b2.png").write_bytes(guarda["p2"])
            Y.guardar(pasta, plano, {"p1": _mexer(pasta, pasta / "b1.png", 1280, 720, js), **({"p2": _mexer(pasta, pasta / "b2.png", 960, 540, p2)} if p2 is not None else {})}, "teste")
            a, sem = Y.na_imagem(pasta, plano)
            return {x["visual"]: " ".join(x["motivos"]) for x in a if not x["ok"]}, sem, a
        r, sem, a = imagem()
        ok(f"imagem: a mesma página, em outro tamanho e em JPEG, passa {r or ''}", not r and sem == ["Detalhe"] and len(a) == 8 and (pasta / "LAYOUT.html").exists())
        pedaco = "const q=(x0,y0,w,h)=>{const k=document.createElement('canvas');k.width=w;k.height=h;k.getContext('2d').drawImage(c,x0,y0,w,h,0,0,w,h);return k};"
        r, sem, _ = imagem(pedaco + "const k=q(20,260,600,420);x.fillStyle='#E8EEF4';x.fillRect(20,260,600,420);x.drawImage(k,20+60,260);x.fillStyle='#fff';x.fillRect(661,261,598,418);", "")
        ok(f"imagem: gráfico deslocado e tabela vazia aparecem {r}", "Por estado" in r and "Tabela" in r and "Receita" not in r and not sem)
        r, _, _ = imagem("const m=x.getImageData(22,300,596,378),z=m.data;for(let i=0;i<z.length;i+=4)if(z[i]-z[i+1]>60&&z[i+2]-z[i+1]>60){z[i]=20;z[i+1]=150;z[i+2]=60}x.putImageData(m,22,300)", "")
        ok(f"imagem: barra de outra cor aparece {r}", "cor do original" in r.get("Por estado", "") and len(r) == 1)
        r, _, _ = imagem("x.fillStyle='#333';x.globalCompositeOperation='multiply';x.fillRect(0,90,1280,630)")
        ok("imagem: fundo da página de outra cor aparece", "fundo" in r.get("página", "") + r.get("Tabela", ""))
        r, _, _ = imagem("x.fillStyle='#fff';x.fillRect(0,0,1280,720);x.fillStyle='#225';for(let i=0;i<9;i++)x.fillRect(100+i*130,600-i*50,70,i*50+60)")
        ok("imagem: a foto de outra página reprova quase tudo", len(r) >= 5 and "página" in r)
        velho = html.read_text(encoding="utf-8")
        html.write_text(velho.replace("</style>", "*{font-family:serif!important}</style>"), encoding="utf-8")
        com = Y.LIMITES["semelhanca"]
        Y.LIMITES["semelhanca"] = 0.5                   # a fonte muda de máquina para máquina: a mesma troca deu 26% aqui e 19% no GitHub
        r, _, _ = imagem("", "")
        Y.LIMITES["semelhanca"] = com
        html.write_text(velho, encoding="utf-8")
        ok(f"imagem: outra letra não vira diferença de layout {r or ''}", not r)
        its = Y.provar(pasta, inv, plano, dados)
        ok("as três provas juntas: tudo conferido, e só arquivo e tela bloqueiam", {i["resultado"] for i in its} == {H.APROVADO} and {i["id"].split(":")[1] for i in its if i["bloqueia"]} == {"arquivo", "tela"} and any(i["id"].startswith("Y:imagem:") for i in its))
        t = (pasta / "LAYOUT.html").read_text(encoding="utf-8")
        ok("LAYOUT.html não busca nada fora da máquina e avisa que tem dado", "default-src 'none'" in t and "http://" not in t and "https://" not in t and "não envie" in t)
    return True


# ---------- provas dos números ----------

def pbix(tabelas=None):
    """O que a biblioteca do .pbix devolve, com as linhas do banco de teste."""
    con = T.banco()
    def tabela(t, cs):
        if tabelas and t in tabelas:
            return tabelas[t](cs)
        return [[list(x) for x in con.execute(f"SELECT {', '.join(cs)} FROM c.s.{t.lower()}").fetchall()]]
    return tabela


def casos_provas(ok):
    with tempfile.TemporaryDirectory() as tmp:
        pasta = pathlib.Path(tmp)
        inv, plano, dados = montar(pasta)
        mapa = H.mapa_colunas(plano)
        arq, fora = N.recontar(pasta, inv, {}, pbix())
        its = N.itens_pbix(pasta, arq, fora, mapa)
        ok("dados do .pbix: a mesma consulta dá o mesmo número em todas as linhas", its and not fora and all(i["resultado"] == H.APROVADO and not i["bloqueia"] for i in its))

        def dobro(cs):
            return [[[x * 2 if c == "valor" else x for c, x in zip(cs, ln)] for ln in p] for p in pbix()("Vendas", cs)]
        outro, _ = N.recontar(pasta, inv, {}, pbix({"Vendas": dobro}))
        ok("dados do .pbix: dado diferente aparece", any(i["resultado"] == H.REPROVADO for i in N.itens_pbix(pasta, outro, {}, mapa)))
        a2, f2 = N.recontar(pasta, inv, {}, pbix({"Lojas": lambda cs: []}))
        ok("dados do .pbix: tabela sem dado fica fora, e não vira zero", f2 and all("sem dado no arquivo" in x for x in f2.values()) and not set(a2) & set(f2) and all(i["resultado"] == H.NAO_CONFERIDO for i in N.itens_pbix(pasta, {}, f2, mapa)))
        vazio = lambda cs: []          # noqa: E731
        ok("dados do .pbix: DirectQuery não vira aprovação", "não guarda dados" in T.erro(N.recontar, pasta, inv, {}, pbix(dict.fromkeys(T.COLS, vazio)), tipo=N.SemProva))
        ok("dados do .pbix: sem arquivo, diz como apontar", "--dados" in T.erro(N.arquivo_pbix, pasta, tipo=N.SemProva))

        def tri(pb, arquivo):
            cs = [{"dataset": n, "coluna": c, "chave": list(k), "rotulo": c, "databricks": ln[c], "power_bi": pb(ln[c]), "igual": M._bate(ln[c], pb(ln[c]))} for n, d in arq.items() for k, ln in d.items() for c in ln if (n, c) in mapa]
            N.triangular(cs, arquivo)
            p, it = H.homologar(pasta, cs, [])
            return p, {(i["diagnostico"]["causa"], i["diagnostico"]["quem"], i.get("classe")) for i in it if i.get("diagnostico") and i["resultado"] == H.REPROVADO and i["categoria"] == "valor"}
        p, c = tri(lambda x: x * 2, outro)
        ok(f"triângulo: arquivo igual ao Power BI diz que o dado do Databricks é outro {c}", p == H.REPROVADO_P and {x[:2] for x in c} == {("dado diferente na origem", "dono")})
        p, c = tri(lambda x: x * 3.7 + 11, arq)
        ok(f"triângulo: arquivo igual ao Databricks diz que a fórmula está errada {c}", p == H.REPROVADO_P and {x[:2] for x in c} == {("fórmula traduzida", "agente")})
        p, c = tri(lambda x: x * 3.7 + 11, {})
        ok("triângulo: sem o arquivo, não inventa a causa", not {x[0] for x in c} & {"fórmula traduzida", "dado diferente na origem"})

        misto = {n: {k: (outro if i == 0 else arq)[n][k] for i, k in enumerate(d)} for n, d in arq.items()}
        ok("triângulo: só uma parte igual não basta para apontar o dado", {x[0] for x in tri(lambda x: x * 2, misto)[1]} - {"dado diferente na origem"})

        # Power BI Desktop aberto
        raiz = pasta / "ws"
        for i, porta in enumerate((50001, 50002)):
            (raiz / f"w{i}" / "Data").mkdir(parents=True)
            (raiz / f"w{i}" / "Data" / "msmdsrv.port.txt").write_bytes(str(porta).encode("utf-16-le"))
        ok("Desktop: acha a porta de cada relatório aberto", N.portas([raiz]) == [50001, 50002] and N.portas([pasta / "nada"]) == [])

        def so(*bons):
            def f(porta, dll, dax):
                if porta not in bons:
                    raise T.L.Erro("não tem a tabela")
                return [{"c0": porta}]
            return f
        certo = []
        T.erro(lambda: certo.extend(N.do_desktop(inv["modelo"], [raiz], "x.dll", so(50002))("EVALUATE")), tipo=N.SemProva)
        ok("Desktop: pergunta ao relatório que tem as mesmas tabelas", certo == [{"c0": 50002}])
        fala = lambda f: T.erro(N.do_desktop, inv["modelo"], [raiz], "x.dll", f, tipo=N.SemProva)          # noqa: E731
        ok("Desktop: com dois iguais abertos, ou nenhum, não escolhe", "deixe só o certo" in fala(so(50001, 50002)) and "nenhum dos relatórios" in fala(so()))
        ok("Desktop: fechado, diz isso", "nenhum relatório aberto" in T.erro(N.do_desktop, inv["modelo"], [pasta / "nada"], tipo=N.SemProva))

        # tudo junto, pelo comando de homologar
        antes = os.environ.get("PBI_NAVEGADOR")
        os.environ["PBI_NAVEGADOR"] = ""
        p, it = M.homologar_pasta(pasta, None, lambda o: {"comentario": "", "colunas": {}}, fonte="planilha")
        os.environ.pop("PBI_NAVEGADOR") if antes is None else os.environ.update(PBI_NAVEGADOR=antes)
        doc = (pasta / "HOMOLOGACAO.md").read_text(encoding="utf-8")
        ok("homologação: a tabela das provas mostra o que rodou e o que falta", "## Provas independentes" in doc and all(f"| {n}" in doc for n in ("números: Power BI (planilha)", "números: dados do .pbix", "layout: arquivo", "layout: tela", "layout: imagem")) and "--dados" in doc and "PBI_NAVEGADOR" in doc)
        ok("homologação: sem o Power BI, não conclui, mesmo com o layout conferido", p == H.NAO_CONCLUSIVO)


def casos(quais=("estilo", "layout", "provas")) -> tuple[list, bool]:
    """(casos, o navegador rodou)."""
    out, nav = [], True
    ok = lambda n, c: out.append((n, bool(c)))          # noqa: E731
    try:
        import duckdb                                    # noqa: F401
    except ImportError:
        quais = [q for q in quais if q == "estilo"]
        nav = False
    if "estilo" in quais:
        casos_estilo(ok)
    if "layout" in quais:
        nav = casos_layout(ok)
    if "provas" in quais:
        casos_provas(ok)
    return out, nav


def testar(*quais, exigir=False) -> int:
    cs, nav = casos(quais or ("estilo", "layout", "provas"))
    for n, c in cs:
        print(f"{'ok   ' if c else 'FALHA'}  {n}")
    print(f"{sum(c for _, c in cs)} de {len(cs)} testes do layout e das provas passaram" + ("" if nav else " · SEM navegador ou SEM DuckDB: parte das provas NÃO foi testada"))
    return 0 if cs and all(c for _, c in cs) and (nav or not exigir) else 1


if __name__ == "__main__":
    sys.exit(testar(*[a for a in sys.argv[1:] if not a.startswith("--")], exigir="--exigir-contas" in sys.argv or os.environ.get("GITHUB_ACTIONS") == "true"))

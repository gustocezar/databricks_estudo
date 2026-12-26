"""Confere o layout de dois jeitos independentes, para um pegar o que o outro deixa passar:

1. pelo arquivo: cada visual que aparece no original está no painel, no mesmo lugar e tamanho, e o que o arquivo pede e o painel não desenha
   sai escrito (não precisa de imagem);
2. pela imagem: a foto da página original contra a foto da nossa, visual por visual: a cor do fundo, a cor do desenho e onde há desenho.

A foto do original vem de Exportar > PowerPoint (um .pptx com uma imagem por página) ou de uma pasta com um .png por página. A nossa sai do
Chrome ou do Edge que já está na máquina, sem janela e sem rede. Nada aqui muda o parecer dos números: layout e valor são conferidos à parte."""
from __future__ import annotations
import base64
import collections
import concurrent.futures
import html as H
import os
import pathlib
import re
import shutil
import struct
import subprocess
import tempfile
import zipfile
import zlib
import xml.etree.ElementTree as ET

import desenho as Q

IGUAL, DETALHE, OLHAR, SEM = "parecido", "detalhe", "olhar", "não conferido"
COR_LIMITE, TINTA_LIMITE, FOLGA = 28, 0.16, 1.0        # diferença por canal (0 a 255); parte da área com desenho diferente; pixels
TINTA_MINIMA, VAZIO = 0.005, 0.05                      # parte da área que já é conteúdo; quanto do outro lado ainda conta como vazio
SOBRA, PERDA = 0.25, 0.5                               # da faixa que sumiu: quanto ainda pode haver em volta; quanto o total tem de cair
MAX_PNG = 60_000_000                                   # pontos: acima disso não é foto de tela


class Erro(Exception):
    pass


# ---------- 1. pelo arquivo ----------

def pelo_arquivo(inv: dict, plano: dict) -> list[dict]:
    """Uma linha por visual do original: {pagina, visual, situacao, nota}. Lê o inventário outra vez, sem confiar no que o desenho anotou."""
    out, nossas = [], {p["titulo"]: p for p in plano["paginas"]}
    for pg in inv["relatorio"]["paginas"]:
        if pg.get("dica"):
            continue
        nossa = nossas.get(pg["titulo"])
        if not nossa:
            out.append({"pagina": pg["titulo"], "visual": "página inteira", "situacao": OLHAR, "nota": "a página não está no painel"})
            continue
        if (nossa["largura"], nossa["altura"]) != (pg["largura"], pg["altura"]):
            out.append({"pagina": pg["titulo"], "visual": "página inteira", "situacao": OLHAR, "nota": f"tamanho {nossa['largura']}×{nossa['altura']}, e o original tem {pg['largura']}×{pg['altura']}"})
        caixas = [(b, k) for k, bs in (("visual", nossa["visuais"]), ("enfeite", nossa.get("enfeites") or []), ("filtro", list((nossa.get("lugares") or {}).values()))) for b in bs]
        for v in pg["visuais"]:
            if v["oculto"] or v["tipo"] in ("actionButton", "pageNavigator", "bookmarkNavigator") or v["tipo"] == "textbox" and not v["texto"]:
                continue
            nome = v["titulo"] if isinstance(v.get("titulo"), str) and v["titulo"] else (v.get("texto") or [v["tipo"]])[0][:60]
            tipo = "enfeite" if v["tipo"] in Q.ENFEITE else "filtro" if Q.TIPOS.get(v["tipo"], ("",))[0] == "filtro" else "visual"
            perto = [b for b, k in caixas if k == tipo and all(abs(b[c] - v[c]) <= FOLGA for c in "xywh")]
            sem = tipo == "visual" and any(b.get("pendente") for b in perto)
            notas = ["o visual não foi convertido"] if sem else [] if perto else ["não está no mesmo lugar e tamanho" if tipo != "enfeite" else "a imagem ou a forma não foi desenhada"]
            notas += [f"não desenhado: {', '.join(f)}"] if (f := (v.get("estilo") or {}).get("fora")) and perto else []
            out.append({"pagina": pg["titulo"], "visual": nome, "situacao": OLHAR if not perto or sem else DETALHE if notas else IGUAL, "nota": "; ".join(notas)})
    return out


# ---------- 2. pela imagem ----------

def ler_png(b: bytes) -> tuple[int, int, bytes]:
    """(largura, altura, RGB). Só a biblioteca padrão: PNG de 8 bits, sem entrelaçamento, que é o que o navegador e o Power BI gravam."""
    if b[:8] != b"\x89PNG\r\n\x1a\n":
        raise Erro("a imagem não é PNG: salve a página como .png")
    i, dados, paleta, cab = 8, [], b"", None
    while i + 8 <= len(b):
        n, t = struct.unpack(">I4s", b[i:i + 8])
        corpo = b[i + 8:i + 8 + n]
        if t == b"IHDR":
            cab = struct.unpack(">IIBBBBB", corpo)
        elif t == b"PLTE":
            paleta = corpo
        elif t == b"IDAT":
            dados.append(corpo)
        i += 12 + n
    if not cab:
        raise Erro("o PNG está incompleto")
    w, h, bits, tipo, _, _, entrelaca = cab
    canais = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}.get(tipo)
    if bits != 8 or entrelaca or not canais or w * h > MAX_PNG:
        raise Erro("este PNG não dá para ler (8 bits por cor, sem entrelaçamento): salve de novo pela captura de tela")
    passo = w * canais
    d = zlib.decompressobj()
    bruto = d.decompress(b"".join(dados), (passo + 1) * h)
    if len(bruto) != (passo + 1) * h:
        raise Erro("o PNG está incompleto")
    out, antes = bytearray(w * h * 3), bytearray(passo)
    for y in range(h):
        f, l = bruto[y * (passo + 1)], bytearray(bruto[y * (passo + 1) + 1:(y + 1) * (passo + 1)])
        if f == 1:
            for x in range(canais, passo):
                l[x] = (l[x] + l[x - canais]) & 255
        elif f == 2:
            l = bytearray((p + q) & 255 for p, q in zip(l, antes))
        elif f == 3:
            for x in range(passo):
                l[x] = (l[x] + ((l[x - canais] if x >= canais else 0) + antes[x]) // 2) & 255
        elif f == 4:
            for x in range(passo):
                a, c = (l[x - canais], antes[x - canais]) if x >= canais else (0, 0)
                p = antes[x]
                pa, pb, pc = abs(p - c), abs(a - c), abs(a + p - 2 * c)
                l[x] = (l[x] + (a if pa <= pb and pa <= pc else p if pb <= pc else c)) & 255
        ini = y * w * 3
        for k in range(3):
            if tipo == 3:
                out[ini + k:ini + w * 3:3] = bytes(paleta[q * 3 + k] if q * 3 + k < len(paleta) else 0 for q in l)
            else:
                out[ini + k:ini + w * 3:3] = l[(k if canais >= 3 else 0)::canais]
        antes = l
    return w, h, bytes(out)


def _amostra(img, caixa, lado, nx=96, ny=64) -> list[list[tuple]]:
    """Pontos de uma área, dita em unidades da página, numa grade igual para as duas fotos."""
    w, h, px = img
    ex, ey = w / lado[0], h / lado[1]
    x0, y0, cw, ch = caixa
    nx, ny = min(nx, max(8, int(cw))), min(ny, max(8, int(ch)))
    out = []
    for j in range(ny):
        y = min(h - 1, max(0, int((y0 + (j + 0.5) * ch / ny) * ey)))
        linha = []
        for i in range(nx):
            q = (y * w + min(w - 1, max(0, int((x0 + (i + 0.5) * cw / nx) * ex)))) * 3
            linha.append((px[q], px[q + 1], px[q + 2]))
        out.append(linha)
    return out


def _longe(a, b) -> int:
    return max(abs(x - y) for x, y in zip(a, b))


def _moda(pontos) -> tuple | None:
    """A cor que mais aparece, com tons vizinhos somados."""
    c = collections.defaultdict(list)
    for p in pontos:
        c[tuple(x >> 4 for x in p)].append(p)
    if not c:
        return None
    g = max(c.values(), key=len)
    return tuple(sorted(x[k] for x in g)[len(g) // 2] for k in range(3))


def _hex(c) -> str:
    return "#%02x%02x%02x" % c


def _sumiu(tem, falta) -> bool:
    """Uma faixa inteira de desenho de `tem` não existe em `falta`, nem ali nem em outro lugar: o que só mudou de posição mantém a quantidade
    de desenho. A moldura, que passa por todas as linhas, não conta."""
    n, area = len(tem), len(tem) * len(tem[0])
    ha, hb = ([sum(l) for l in t] for t in (tem, falta))
    ha, hb = ([x - min(h) for x in h] for h in (ha, hb))
    i = 0
    while i < n:
        j = i
        while j < n and ha[j]:
            j += 1
        if j > i:
            q, f = sum(ha[i:j]), max(1, n // 10)
            if q >= TINTA_MINIMA * area and sum(hb[max(0, i):j]) <= VAZIO * q and sum(hb[max(0, i - f):j + f]) <= SOBRA * q and sum(ha) - sum(hb) >= PERDA * q:
                return True
        i = j + 1
    return False


def comparar_area(original, nossa, caixa, lado) -> list[str]:
    """O que muda numa área: a cor do fundo, a cor do desenho e onde há desenho. Lista vazia = parecido."""
    a, b = _amostra(original, caixa, lado), _amostra(nossa, caixa, lado)
    fa, fb = (_moda([p for l in m for p in l]) for m in (a, b))
    out = [f"fundo {_hex(fa)} no original e {_hex(fb)} aqui"] if _longe(fa, fb) > COR_LIMITE else []
    tinta = [[[_longe(p, f) > COR_LIMITE for p in l] for l in m] for m, f in ((a, fa), (b, fb))]
    # letra e traço nunca caem no mesmo ponto: o que se compara é quanto há de desenho em cada pedaço, e não ponto a ponto
    blocos, soma, pesa = 8, 0.0, 0
    ny, nx = len(a), len(a[0])
    for j in range(blocos):
        for i in range(blocos):
            ys, xs = range(j * ny // blocos, max(j * ny // blocos + 1, (j + 1) * ny // blocos)), range(i * nx // blocos, max(i * nx // blocos + 1, (i + 1) * nx // blocos))
            qa, qb = (sum(t[y][x] for y in ys for x in xs) / (len(ys) * len(xs)) for t in tinta)
            soma, pesa = soma + abs(qa - qb), pesa + 1
    if soma / pesa > TINTA_LIMITE:
        out.append(f"o desenho ocupa outro lugar ou outro tamanho ({soma / pesa:.0%} da área)")
    qa, qb = (sum(map(sum, t)) / (nx * ny) for t in tinta)
    if max(qa, qb) >= TINTA_MINIMA and min(qa, qb) <= VAZIO * max(qa, qb):       # texto fino ocupa pouco, mas sumir não é detalhe
        out.append("tem conteúdo no original e está vazio aqui" if qa > qb else "está vazio no original e tem conteúdo aqui")
    for eixo in ("faixa", "coluna") if not out else ():      # o título continua lá e o número sumiu: a área não está vazia, mas uma parte dela está
        ta, tb = tinta if eixo == "faixa" else [list(zip(*t)) for t in tinta]
        if _sumiu(ta, tb) or _sumiu(tb, ta):
            out.append(f"uma {eixo} com conteúdo {'no original' if qa > qb else 'aqui'} está vazia {'aqui' if qa > qb else 'no original'}")
            break
    ca, cb = (_moda([p for l, tl in zip(m, t) for p, q in zip(l, tl) if q and max(p) - min(p) > 40]) for m, t in zip((a, b), tinta))
    if ca and cb and _longe(ca, cb) > COR_LIMITE * 2:
        out.append(f"cor do desenho {_hex(ca)} no original e {_hex(cb)} aqui")
    elif (ca is None) != (cb is None) and sum(q and max(p) - min(p) > 40 for m, t in zip((a, b), tinta) for l, tl in zip(m, t) for p, q in zip(l, tl)) > 0.02 * nx * ny:
        out.append(f"cor do desenho {_hex(ca) if ca else 'nenhuma'} no original e {_hex(cb) if cb else 'nenhuma'} aqui")
    return out


def originais(caminho: pathlib.Path, titulos: list[str]) -> dict[str, bytes]:
    """{página: PNG}. Uma imagem por página, na ordem do relatório; numa pasta, o nome do arquivo igual ao da página vale mais que a ordem."""
    if caminho.suffix.lower() == ".pptx":
        with zipfile.ZipFile(caminho) as z:
            nomes, fotos = set(z.namelist()), []
            slides = sorted((n for n in nomes if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)), key=lambda n: int(re.search(r"\d+", n.split("/")[-1])[0]))
            for s in slides:
                rel = f"ppt/slides/_rels/{s.split('/')[-1]}.rels"
                alvos = [x.get("Target", "").replace("../", "ppt/") for x in ET.fromstring(z.read(rel))] if rel in nomes else []
                figs = [a for a in alvos if a in nomes and a.lower().endswith(".png") and z.getinfo(a).file_size <= MAX_PNG]
                if figs:                                                  # a maior é a página; as outras são ícones
                    fotos.append(z.read(max(figs, key=lambda a: z.getinfo(a).file_size)))
    elif caminho.is_dir():
        arqs = sorted(caminho.glob("*.png"))
        por = {Q.apelido(a.stem): a for a in arqs}
        if all(Q.apelido(t) in por for t in titulos):
            return {t: por[Q.apelido(t)].read_bytes() for t in titulos}
        fotos = [a.read_bytes() for a in arqs]
    elif caminho.suffix.lower() == ".png":
        fotos = [caminho.read_bytes()]
    else:
        raise Erro("a foto do original vem num .pptx (Exportar > PowerPoint), num .png ou numa pasta com um .png por página")
    if len(fotos) != len(titulos):
        raise Erro(f"achei {len(fotos)} imagens e o relatório tem {len(titulos)} páginas visíveis ({', '.join(titulos)}). Ponha numa pasta um .png por página, com o nome da página.")
    return dict(zip(titulos, fotos))


def navegador() -> str | None:
    """O Chrome ou o Edge desta máquina. PBI_NAVEGADOR aponta outro."""
    pf = [os.environ.get(x) for x in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA")]
    fixos = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"]
    fixos += [os.path.join(p, *x) for p in pf if p for x in (("Microsoft", "Edge", "Application", "msedge.exe"), ("Google", "Chrome", "Application", "chrome.exe"))]
    dito = os.environ.get("PBI_NAVEGADOR")
    return dito if dito else next((x for x in fixos if os.path.exists(x)), None) or next((p for n in ("google-chrome", "chromium", "microsoft-edge") if (p := shutil.which(n))), None)


def fotografar(pagina: pathlib.Path, paginas: list[dict], destino: pathlib.Path, rodar=subprocess.run) -> dict[str, bytes]:
    """{página: PNG} do nosso painel, cada página no tamanho do original. Perfil vazio e descartado: não toca no navegador da pessoa."""
    exe = navegador()
    if not exe:
        raise Erro("não achei o Chrome nem o Edge para fotografar o painel: aponte um em PBI_NAVEGADOR")
    destino.mkdir(parents=True, exist_ok=True)

    def uma(par):
        i, p = par
        f = destino / f"{i + 1:02d}_{Q.apelido(p['titulo'], 30)}.png"
        f.unlink(missing_ok=True)
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as perfil:
            try:
                rodar([exe, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run", "--disable-extensions", "--force-device-scale-factor=1", f"--user-data-dir={perfil}",
                       f"--window-size={round(p['largura'])},{round(p['altura'])}", f"--screenshot={f}", pagina.resolve().as_uri() + f"#foto={i}"], capture_output=True, timeout=60)
            except (OSError, subprocess.TimeoutExpired) as e:
                if not f.exists():
                    raise Erro(f"o navegador não fotografou a página {p['titulo']} ({type(e).__name__})") from None
        if not f.exists():
            raise Erro(f"o navegador não fotografou a página {p['titulo']}")
        return p["titulo"], f.read_bytes()
    with concurrent.futures.ThreadPoolExecutor(4) as fila:
        return dict(fila.map(uma, enumerate(paginas)))


def pela_imagem(paginas: list[dict], orig: dict[str, bytes], nossas: dict[str, bytes]) -> list[dict]:
    """Uma página por processo, no máximo 4: abrir a foto é a parte demorada."""
    if len(paginas) < 2:
        return [x for p in paginas for x in _uma_pagina([p], orig, nossas)]
    with concurrent.futures.ProcessPoolExecutor(min(4, len(paginas), os.cpu_count() or 1)) as fila:
        feitas = [fila.submit(_uma_pagina, [p], {p["titulo"]: orig[p["titulo"]]}, {p["titulo"]: nossas[p["titulo"]]}) for p in paginas]
        return [x for f in feitas for x in f.result()]


def _uma_pagina(paginas, orig, nossas) -> list[dict]:
    out = []
    for p in paginas:
        lado = (p["largura"], p["altura"])
        try:
            a, b = ler_png(orig[p["titulo"]]), ler_png(nossas[p["titulo"]])
        except (Erro, zlib.error, struct.error) as e:
            out.append({"pagina": p["titulo"], "visual": "página inteira", "situacao": SEM, "nota": str(e)})
            continue
        if abs(a[0] / a[1] / (lado[0] / lado[1]) - 1) > 0.03:
            out.append({"pagina": p["titulo"], "visual": "página inteira", "situacao": SEM, "nota": "a foto do original tem outra proporção: recorte só a página, sem menus nem margens"})
            continue
        areas = [(v.get("titulo") or (v.get("texto") or [v["tipo"]])[0][:60], v) for v in p["visuais"]] + [("imagem ou forma", e) for e in p.get("enfeites") or []]
        for nome, v in [("página inteira", {"x": 0, "y": 0, "w": lado[0], "h": lado[1]}), *areas]:
            if v["w"] < 8 or v["h"] < 8:
                continue
            difs = ["o visual não foi convertido"] if v.get("pendente") else comparar_area(a, b, (v["x"], v["y"], v["w"], v["h"]), lado)
            out.append({"pagina": p["titulo"], "visual": nome, "situacao": OLHAR if difs else IGUAL, "nota": "; ".join(difs)})
    return out


# ---------- relatório ----------

def _tabela(itens) -> list[str]:
    limpa = lambda s: str(s).replace("|", "\\|").replace("\n", " ")                    # noqa: E731
    return ["| Página | Visual | Situação | O que olhar |", "|---|---|---|---|"] + [f"| {limpa(i['pagina'])} | {limpa(i['visual'])} | {i['situacao']} | {limpa(i['nota'])} |" for i in itens]


def doc(nome: str, arq: list[dict], img: list[dict] | None, motivo: str = "") -> str:
    conta = lambda xs: f"{sum(i['situacao'] == IGUAL for i in xs)} de {len(xs)}"        # noqa: E731
    o = [f"# Layout: {nome}", "", "Duas conferências independentes. Nenhuma muda o parecer dos números, que está no HOMOLOGACAO.md.", "", "## Pelo arquivo", "",
         f"{conta(arq)} visuais iguais em tudo o que o arquivo diz; {sum(i['situacao'] == DETALHE for i in arq)} no lugar certo, com algum ajuste fino que o painel não desenha.", "", *_tabela([i for i in arq if i["situacao"] != IGUAL] or [{"pagina": "—", "visual": "—", "situacao": IGUAL, "nota": ""}]), "", "## Pela imagem", ""]
    if img is None:
        o += [f"**Não conferida**: {motivo or 'falta a foto do original'}.", ""]
    else:
        o += [f"{conta(img)} áreas parecidas. Abra o LAYOUT.html para ver as duas lado a lado.", "", *_tabela([i for i in img if i["situacao"] != IGUAL] or [{"pagina": "—", "visual": "—", "situacao": IGUAL, "nota": ""}]), "",
              "A comparação olha a cor do fundo, a cor do desenho e quanto há de desenho em cada pedaço. Letra um pouco diferente não aparece aqui: olhe o lado a lado.", ""]
    return "\n".join(o)


def lado_a_lado(nome, paginas, orig, nossas, itens) -> str:
    img = lambda b: f"<img src='data:image/png;base64,{base64.b64encode(b).decode()}' alt=''>"        # noqa: E731
    blocos = ""
    for i, p in enumerate(paginas):
        t = p["titulo"]
        ruins = "".join(f"<li><b>{H.escape(x['visual'])}</b>: {H.escape(x['nota'])}</li>" for x in itens if x["pagina"] == t and x["situacao"] != IGUAL)
        blocos += (f"<h2>{H.escape(t)}</h2><div class='par'><figure><figcaption>Original</figcaption>{img(orig[t])}</figure><figure><figcaption>Nosso</figcaption>{img(nossas[t])}</figure></div>"
                   f"<details><summary>Uma por cima da outra</summary><label>Nosso <input type='range' min='0' max='100' value='50' oninput=\"document.getElementById('c{i}').style.opacity=this.value/100\"></label>"
                   f"<div class='pilha'>{img(orig[t])}<div id='c{i}' style='opacity:.5'>{img(nossas[t])}</div></div></details><ul>{ruins or '<li>Nada a olhar.</li>'}</ul>")
    return ("<!doctype html><html lang='pt-BR'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
            "<meta http-equiv='Content-Security-Policy' content=\"default-src 'none'; img-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'\">"
            f"<title>Layout: {H.escape(nome)}</title><style>body{{font:14px/1.5 system-ui,sans-serif;margin:24px;max-width:1700px}}.par{{display:grid;grid-template-columns:repeat(auto-fit,minmax(420px,1fr));gap:16px}}"
            "figure{margin:0}img{width:100%;display:block;border:1px solid #8886}.pilha{position:relative}.pilha>div{position:absolute;inset:0}</style></head><body>"
            f"<h1>Layout: {H.escape(nome)}</h1><p>À esquerda o Power BI, à direita o painel.</p>{blocos}</body></html>\n")


def conferir(pasta: pathlib.Path, inv: dict, plano: dict, original: pathlib.Path | None = None, ficticio=False, fotos=fotografar) -> dict:
    """Grava LAYOUT.md (e LAYOUT.html, com a foto do original) na pasta do relatório."""
    nome, arq = plano.get("nome") or pasta.name, pelo_arquivo(inv, plano)
    img, motivo = None, ""
    if original:
        visoes = {p["titulo"] for p in inv["relatorio"]["paginas"] if p.get("visao")}
        visiveis = [p for p in plano["paginas"] if not p["oculta"]]
        paginas = [p for p in visiveis if p["titulo"] not in visoes]                 # o que só abre por botão não sai na exportação
        orig = originais(original, [p["titulo"] for p in paginas])
        nossas = fotos((pasta / "ficticio" if ficticio else pasta) / "html" / "relatorio.html", visiveis, pasta / "layout")
        img = pela_imagem(paginas, orig, nossas)
        (pasta / "LAYOUT.html").write_text(lado_a_lado(nome, paginas, orig, nossas, img), encoding="utf-8")
    texto = doc(nome, arq, img, motivo)
    if ficticio and img is not None:
        texto += "\nOs números do nosso lado são fictícios: diferença no tamanho das barras é esperada. Cor, fundo e posição valem.\n"
    (pasta / "LAYOUT.md").write_text(texto, encoding="utf-8")
    return {"arquivo": arq, "imagem": img}


if __name__ == "__main__":
    import sys
    import testes_layout
    sys.exit(1 if testes_layout.testar() else 0)

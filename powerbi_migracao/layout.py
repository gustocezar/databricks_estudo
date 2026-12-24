"""O layout do relatório novo é o do Power BI? Três provas que não dependem uma da outra, por visual:

  arquivo  o plano da migração tem todo visual do arquivo do Power BI, na mesma posição, tamanho, camada e formatação
  tela     o navegador abre o HTML pronto e mede o que apareceu: posição, cores, título, números escritos, texto cortado
  imagem   a foto da página no Power BI ao lado da foto da mesma página aqui: fundo, cores, área ocupada e desenho

A primeira pega o que a tradução perdeu; a segunda, o que o desenho errou; a terceira, o que a leitura do arquivo não viu.
Prova que não rodou sai como não conferida, com o que falta, e nunca como aprovada (L41).

A foto do original vem de três formas: do link, sozinha (API ExportTo, que pede capacidade dedicada); do arquivo que o Power BI
exporta (.pptx ou .pdf); ou de um .png de cada página. Fica em <pasta>/original/, fora do Git. As fotos têm os dados do relatório.

  python3 powerbi_migracao/layout.py testar"""
from __future__ import annotations

import base64
import datetime as dt
import hashlib
import io
import json
import os
import pathlib
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile
from decimal import ROUND_HALF_UP, Decimal

import desenho as Q
import homologar as H

FOLGA_PX = 1.5                    # arredondamento de meio pixel, dos dois lados
PROVAS = ("arquivo", "tela", "imagem")
# Limites da prova da imagem. São um ponto de partida, calibrado com defeitos plantados e não com relatórios reais: ajuste com o primeiro relatório de verdade.
LIMITES = {"fundo": 26, "cor": 60, "desloca": 14, "semelhanca": 0.25, "pagina": 0.6}
BEIRA = 3                         # a borda do visual não entra na comparação da foto: meio pixel de diferença traria a cor do vizinho
MAX_FOTO = 40 * 1024 ** 2
ESPERA = 60


class SemProva(Exception):
    """A prova não rodou. A mensagem diz o que falta."""


# ---------- o navegador ----------

def navegador() -> str | None:
    """Chrome, Edge ou Chromium já instalado: não instala nada. PBI_NAVEGADOR aponta outro; vazio, desliga."""
    if "PBI_NAVEGADOR" in os.environ:
        return os.environ["PBI_NAVEGADOR"] or None
    for n in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge", "msedge", "chrome"):
        if x := shutil.which(n):
            return x
    casa = [os.environ.get(k) for k in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA")]
    fixos = [pathlib.Path(c) / r for c in casa if c for r in ("Google/Chrome/Application/chrome.exe", "Microsoft/Edge/Application/msedge.exe")]
    fixos += [pathlib.Path("/Applications") / r for r in ("Google Chrome.app/Contents/MacOS/Google Chrome", "Microsoft Edge.app/Contents/MacOS/Microsoft Edge")]
    return next((str(f) for f in fixos if f.exists()), None)


def abrir(html: pathlib.Path, marca: str, *opcoes: str) -> str:
    """Abre um arquivo desta máquina no navegador, sem janela e com um perfil temporário, e devolve a página pronta."""
    n = navegador()
    if not n:
        raise SemProva("não achei Chrome, Edge nem Chromium nesta máquina; aponte o programa em PBI_NAVEGADOR")
    raiz = ["--no-sandbox"] if hasattr(os, "geteuid") and os.geteuid() == 0 else []
    with tempfile.TemporaryDirectory(prefix="pbi_nav_", ignore_cleanup_errors=True) as perfil:
        try:
            r = subprocess.run([n, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check", "--disable-extensions", "--disable-background-networking", "--disable-component-update", "--disable-sync", "--hide-scrollbars", "--force-device-scale-factor=1",
                                *raiz, f"--user-data-dir={perfil}", "--virtual-time-budget=8000", *opcoes, html.resolve().as_uri() + marca], capture_output=True, timeout=ESPERA)
        except subprocess.TimeoutExpired:
            raise SemProva(f"o navegador não respondeu em {ESPERA} segundos")
        except OSError as e:
            raise SemProva(f"o navegador não abriu ({type(e).__name__})")
    return r.stdout.decode("utf-8", "replace")


def _json_da_pagina(dom: str, id_: str) -> dict:
    m = re.search(rf'<script[^>]*\bid="{id_}"[^>]*>(.*?)</script>', dom, re.S)
    try:
        return json.loads(m[1])
    except (TypeError, ValueError):
        raise SemProva("o navegador abriu a página, mas não devolveu a medida (uma política da empresa pode bloquear o modo sem janela)")


# ---------- prova 1: o arquivo do Power BI contra o plano ----------

def _achado(prova, pagina, visual, ok, motivos=(), info=()):
    return {"prova": prova, "pagina": pagina, "visual": visual, "ok": ok, "motivos": list(motivos), "info": list(info)}


def _nome(v) -> str:
    t = v.get("titulo")
    return t if isinstance(t, str) and t else (v.get("texto") or [""])[0][:60] or v.get("nome_tipo") or v["tipo"]


def _pares(inv, plano):
    """(página do original, página do plano), pela identidade da página, e não pela ordem."""
    feitas = {p.get("origem"): p for p in plano["paginas"]}
    return [(p, feitas.get(p["id"])) for p in inv["relatorio"]["paginas"] if not p.get("dica") and not p.get("oculta") and not p.get("novo")]


def _cobrem(a, b) -> bool:
    return min(a["x"] + a["w"], b["x"] + b["w"]) - max(a["x"], b["x"]) > 1 and min(a["y"] + a["h"], b["y"] + b["h"]) - max(a["y"], b["y"]) > 1


def no_arquivo(inv: dict, plano: dict, ajustes=()) -> list[dict]:
    """Todo visual que aparece no original está no plano, no mesmo lugar e com a mesma formatação? ajustes: chaves de decisoes.yml/estilos."""
    out = []
    for o, p in _pares(inv, plano):
        if p is None:
            out.append(_achado("arquivo", o["titulo"], "página", False, ["a página não foi migrada"]))
            continue
        tam = [f"tamanho {p['largura']}×{p['altura']}, e no original {o['largura']}×{o['altura']}"] if (p["largura"], p["altura"]) != (o["largura"], o["altura"]) else []
        fundo = ["o fundo da página mudou"] if (p.get("estilo") or {}) != (o.get("estilo") or {}) else []
        out.append(_achado("arquivo", o["titulo"], "página", not (tam or fundo), tam + fundo))
        tem = {v.get("origem"): v for v in p["visuais"] + p.get("enfeites", [])}
        fid = {(f["pagina"], f["visual"]): f for f in plano["fidelidade"]}
        ligados = []
        for v in o["visuais"]:
            if v["oculto"] or v.get("novo"):
                continue
            q, est, m, info = tem.get(v["id"]), v.get("estilo") or {}, [], []
            if q is None:
                if v["tipo"] == "textbox" and not v["texto"]:
                    continue
                f = fid.get((o["titulo"], _nome(v))) or fid.get((o["titulo"], v["tipo"])) or {}
                out.append(_achado("arquivo", o["titulo"], _nome(v), False, [f.get("nota") or "está no original e não foi desenhado"]))
                continue
            ligados.append((v, q))
            for k, n in (("x", "esquerda"), ("y", "topo"), ("w", "largura"), ("h", "altura")):
                if abs(q[k] - v[k]) > FOLGA_PX:
                    m.append(f"{n} {q[k]}, e no original {round(v[k], 1)}")
            if q.get("pendente"):
                m.append("não convertido: " + q["pendente"])
            chave = {f"{o['titulo']}/{q.get('titulo')}", f"{o['titulo']}/{_nome(v)}", v["id"]}
            if chave & set(ajustes):
                info.append("formatação ajustada em decisoes.yml")
            elif (q.get("estilo") or {}) != est:
                m.append("a formatação do arquivo não chegou ao desenho")
            if est.get("ficou"):
                info.append("o arquivo formata e o desenho não usa: " + ", ".join(est["ficou"][:12]) + (f" e mais {len(est['ficou']) - 12}" if len(est["ficou"]) > 12 else ""))
            out.append(_achado("arquivo", o["titulo"], _nome(v), not m, m, info))
        for i, (a, qa) in enumerate(ligados):                                         # quem fica por cima, só onde há sobreposição
            for b, qb in ligados[i + 1:]:
                if _cobrem(a, b) and (a.get("z") or 0) != (b.get("z") or 0) and ((a.get("z") or 0) - (b.get("z") or 0)) * ((qa.get("z") or 0) - (qb.get("z") or 0)) <= 0:
                    out.append(_achado("arquivo", o["titulo"], _nome(a), False, [f"a ordem das camadas com {_nome(b)} inverteu"]))
    return out


# ---------- prova 2: o que o navegador mostrou ----------

def _br(x, casas) -> str:
    q = Decimal(repr(float(x))).quantize(Decimal(1).scaleb(-casas), rounding=ROUND_HALF_UP)
    s = f"{q:,.{casas}f}".replace(",", "¦").replace(".", ",").replace("¦", ".")
    return s


def escrito(v, f: dict, curto=False, d: dict | None = None) -> str:
    """O número como a tela deve mostrar, por uma conta à parte da do motor.js."""
    if v is None or v == "":
        return "(Em branco)" if curto else ""
    if f.get("t") == "data":
        m = re.match(r"(\d{4})-(\d\d)-(\d\d)", str(v))
        return str(v) if not m else f"{'jan fev mar abr mai jun jul ago set out nov dez'.split()[int(m[2]) - 1]}/{m[1][2:]}" if f.get("mes") else f"{m[3]}/{m[2]}/{m[1]}"
    if isinstance(v, bool):
        return "Sim" if v else "Não"
    n = H._num(v)
    if n is None or f.get("t") == "texto":
        return str(v)
    pre, suf, d = f.get("pre", ""), f.get("suf", ""), d or {}
    casas = d.get("casas") if isinstance(d.get("casas"), (int, float)) and 0 <= d["casas"] <= 10 else None
    if f.get("t") == "percentual":
        return pre + _br(n * 100, int(f.get("casas", 1) if casas is None or not curto else casas)) + "%"
    if f.get("t") == "ano":
        return str(int(n)) if n == int(n) else str(n)
    a, nomes = abs(n), {1: "", 1e3: " mil", 1e6: " mi", 1e9: " bi", 1e12: " tri"}
    if curto and (d.get("unidade") or casas is not None):
        u = d.get("unidade") or next((k for k in (1e9, 1e6, 1e3) if a >= k), 1)
        return pre + _br(n / u, int(casas if casas is not None else f.get("casas", 0) if u == 1 else 2)) + nomes[u] + suf
    if curto and a >= 1000:
        u = next(k for k in (1e9, 1e6, 1e3) if a >= k)
        return pre + _br(n / u, 0 if a / u >= 100 else 1 if a / u >= 10 else 2) + nomes[u] + suf
    return pre + _br(n, f.get("casas", 0 if n == int(n) else 2)) + suf


def _rgb(c: str | None):
    """"rgb(1, 2, 3)", "rgba(...)" ou "#RRGGBB[AA]" → (r, g, b, a de 0 a 1)."""
    if not c or c in ("transparent", "none"):
        return (0, 0, 0, 0.0)
    if c.startswith("#"):
        return (*(int(c[i:i + 2], 16) for i in (1, 3, 5)), int(c[7:9], 16) / 255 if len(c) == 9 else 1.0)
    n = [float(x) for x in re.findall(r"[\d.]+", c)]
    return (*n[:3], n[3] if len(n) > 3 else 1.0) if len(n) >= 3 else (0, 0, 0, 0.0)


def _mesma_cor(a, b) -> bool:
    x, y = _rgb(a), _rgb(b)
    return abs(x[3] - y[3]) < 0.02 and (x[3] < 0.01 or all(abs(p - q) <= 1.5 for p, q in zip(x[:3], y[:3])))


def _linhas(dados, nome, filtro) -> list[dict]:
    d = (dados.get("datasets") or {}).get(nome)
    if not d:
        return []
    n = len(d["filtros"])
    i = d["filtros"].index(filtro[0]) if filtro and filtro[0] in d["filtros"] else -1
    return [dict(zip(d["colunas"], ln[n:])) for ln in d["linhas"] if all(ln[k] == (filtro[1] if k == i else "Todos") for k in range(n))]


SEM_ESPACO = lambda s: re.sub(r"[\s\u00a0\u202f]+", " ", str(s)).strip()          # noqa: E731


def _numeros(v, m, dados, filtro) -> list[str]:
    """O texto dos cartões e das tabelas, na tela, contra o dado consultado."""
    ls, out = _linhas(dados, v.get("dataset"), filtro), []
    if not ls or v.get("pendente"):
        return out
    vals = [c for c in v["colunas"] if c["papel"] == "valor"]
    if v["tipo"] == "kpi":
        quer = [escrito(ls[0].get(c["nome"]), c["f"], True, (v.get("estilo") or {}).get("valor")) for c in vals]
        if [SEM_ESPACO(x) for x in m["kpis"]] != [SEM_ESPACO(x) for x in quer]:
            out.append(f"o cartão mostra {', '.join(m['kpis']) or 'nada'}, e o dado dá {', '.join(quer)}")
    if v["tipo"] == "tabela":
        cs = [c for c in v["colunas"] if c["papel"] != "coluna"]
        ve = lambda q, c: escrito(q.get(c["nome"]), c["f"]) or ("" if c["papel"] == "valor" else "(Em branco)")       # noqa: E731
        quer = [[SEM_ESPACO(ve(ln, c)) for c in cs] for ln in ls[:200]]
        tela = [[SEM_ESPACO(x) for x in ln] for ln in m["linhas"]]
        if tela != quer:
            k = next((i for i, (a, b) in enumerate(zip(tela, quer)) if a != b), min(len(tela), len(quer)))
            out.append(f"a tabela mostra {len(tela)} linha(s) de {len(quer)}; a primeira diferente é a {k + 1}ª")
        t = _linhas(dados, v.get("total"), filtro)
        if t and ((v.get("estilo") or {}).get("total") or {}).get("mostra") is not False:
            quer = ["Total" if i == 0 else "" for i in range(len(cs))]
            quer = [SEM_ESPACO(escrito(t[0].get(c["nome"]), c["f"])) if c["papel"] == "valor" else quer[i] for i, c in enumerate(cs)]
            if [SEM_ESPACO(x) for x in m["total"]] != quer:
                out.append("a linha de total mostra outro número")
    if v["tipo"] not in ("kpi", "tabela", "matriz", "tendencia") and not m["marcas"]:
        out.append("o gráfico saiu vazio, e há dado")
    return out


def na_tela(plano: dict, medida: dict, dados: dict) -> list[dict]:
    """O que o navegador mediu contra o plano e contra o dado: aqui aparece o erro do desenho, que o plano não tem."""
    out, telas = [], {p["id"]: p for p in medida["paginas"]}
    for p in plano["paginas"]:
        if p["oculta"]:
            continue
        t = telas.get(p["id"])
        if not t:
            out.append(_achado("tela", p["titulo"], "página", False, ["a página não abriu"]))
            continue
        m = [f"a página abriu com {t['largura']}×{t['altura']}, e deveria ter {p['largura']}×{p['altura']}"] if abs(t["largura"] - p["largura"]) > 1 or abs(t["altura"] - p["altura"]) > 1 else []
        if (f := (p.get("estilo") or {}).get("fundo")) and not _mesma_cor(f, t["fundo"]):
            m.append(f"fundo {t['fundo']}, e deveria ser {f}")
        out.append(_achado("tela", p["titulo"], "página", not m, m))
        vis = {v["id"]: v for v in t["visuais"]}
        for v in p["visuais"] + p.get("enfeites", []):
            s, est, m, info = vis.get(v["id"]), v.get("estilo") or {}, [], []
            if v.get("novo") or p.get("novo"):
                continue
            if not s:
                out.append(_achado("tela", p["titulo"], _nome(v), False, ["não apareceu na tela"]))
                continue
            if any(abs(a - v[k]) > FOLGA_PX for a, k in zip(s["caixa"], "xywh")):
                m.append(f"apareceu em {s['caixa']}, e deveria estar em {[v[k] for k in 'xywh']}")
            if v["x"] < -1 or v["y"] < -1 or v["x"] + v["w"] > p["largura"] + 1 or v["y"] + v["h"] > p["altura"] + 1:
                info.append("sai da página, como no original")
            if est and v["tipo"] not in ("imagem", "forma"):
                if not _mesma_cor((est.get("caixa") or {}).get("fundo"), s["fundo"]):
                    m.append(f"fundo {s['fundo']}, e deveria ser {(est.get('caixa') or {}).get('fundo') or 'transparente'}")
                if bool((est.get("caixa") or {}).get("borda")) != bool(s["borda"]):
                    m.append("a borda não é a do original")
            ti = est.get("titulo") or {}
            if est and v["tipo"] not in ("texto", "filtro", "imagem", "forma"):
                quer = v.get("titulo") if ti.get("mostra") is not False else None
                tem = (s["titulo"] or {}).get("texto")
                if (quer or None) != (tem or None):
                    m.append(f"título '{tem or ''}', e deveria ser '{quer or ''}'")
                elif tem:
                    if ti.get("cor") and not _mesma_cor(ti["cor"], s["titulo"]["cor"]):
                        m.append(f"a cor do título é {s['titulo']['cor']}, e deveria ser {ti['cor']}")
                    if ti.get("tam") and abs(ti["tam"] - s["titulo"]["tam"]) > 0.6:
                        m.append(f"a letra do título tem {s['titulo']['tam']} px, e deveria ter {ti['tam']}")
                    if s["titulo"]["cortado"]:
                        info.append("o título não cabe na largura")
            if v["tipo"] == "texto" and "".join(s["texto"]).split() != "".join(v["texto"]).split():
                m.append("o texto não é o do original")
            if v["tipo"] == "imagem" and not s["imagem"]:
                m.append("a imagem não carregou")
            if v["tipo"] == "forma" and not s["forma"] or v["tipo"] == "filtro" and not s["filtro"]:
                m.append("ficou vazio")
            e = (plano.get("escolhas") or {}).get(v.get("parametro")) or {}
            if v["tipo"] == "filtro" and e.get("periodo") and s["periodo"] != Q.periodo_texto(e):
                m.append(f"o período mostra '{s['periodo'] or ''}', e deveria ser '{Q.periodo_texto(e)}'")
            if s["cortado"]:
                m.append("o número do cartão não cabe no quadro")
            if v.get("dataset"):
                m += _numeros(v, s, dados, medida.get("filtro"))
            out.append(_achado("tela", p["titulo"], _nome(v), not m, m, info))
    return out


# ---------- a foto do original ----------

def _tipo(b: bytes) -> str | None:
    return ".png" if b[:8] == b"\x89PNG\r\n\x1a\n" else ".jpg" if b[:3] == b"\xff\xd8\xff" else None


def tamanho(b: bytes) -> tuple[int, int] | None:
    """Largura e altura de um PNG ou JPEG, sem biblioteca."""
    if _tipo(b) == ".png":
        return struct.unpack(">II", b[16:24])
    i = 2
    while _tipo(b) == ".jpg" and i + 9 < len(b):
        if b[i] != 0xFF:
            i += 1
            continue
        if 0xC0 <= b[i + 1] <= 0xCF and b[i + 1] not in (0xC4, 0xC8, 0xCC):
            h, w = struct.unpack(">HH", b[i + 5:i + 9])
            return w, h
        i += 2 if b[i + 1] in (0xFF, 0x01) or 0xD0 <= b[i + 1] <= 0xD9 else 2 + struct.unpack(">H", b[i + 2:i + 4])[0]
    return None


def _do_pptx(b: bytes) -> list[bytes]:
    """A maior imagem de cada slide, na ordem: o Power BI exporta cada página como uma imagem."""
    out = []
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        nomes = {i.filename: i for i in z.infolist()}
        rels = {m[1]: m[2] for m in re.finditer(r'<Relationship\b(?=[^>]*\bId="([^"]+)")(?=[^>]*\bTarget="([^"]+)")[^>]*>', z.read("ppt/_rels/presentation.xml.rels").decode("utf-8"))} if "ppt/_rels/presentation.xml.rels" in nomes else {}
        ordem = [rels.get(i) for i in re.findall(r'<p:sldId\b[^>]*\br:id="([^"]+)"', z.read("ppt/presentation.xml").decode("utf-8"))]
        for s in ordem:
            r = f"ppt/slides/_rels/{str(s).split('/')[-1]}.rels"
            alvos = re.findall(r'Target="\.\./media/([^"/]+)"', z.read(r).decode("utf-8")) if r in nomes else []
            fs = [z.read(f"ppt/media/{a}") for a in alvos if f"ppt/media/{a}" in nomes and nomes[f"ppt/media/{a}"].file_size <= MAX_FOTO]
            fs = [(t[0] * t[1], f) for f in fs if (t := tamanho(f)) and t[0] >= 600]
            out.append(max(fs, key=lambda x: x[0])[1] if fs else None)
    while out and out[0] is None:           # capa do relatório, sem a foto de nenhuma página
        out.pop(0)
    return out


def _do_pdf(b: bytes) -> list[bytes]:
    try:
        import pypdfium2
    except ImportError:
        raise SemProva("para ler o .pdf falta a biblioteca pypdfium2 (`uv run --with pypdfium2 --with pillow …`); sem ela, exporte em .pptx ou salve um .png de cada página")
    out = []
    for p in pypdfium2.PdfDocument(b):
        f = io.BytesIO()
        p.render(scale=max(1.0, 1600 / p.get_width())).to_pil().save(f, "PNG")
        out.append(f.getvalue())
    return out


def _chave(s) -> str:
    return Q.apelido(str(s), 80)


def importar(pasta: pathlib.Path, arquivos: list, fonte="arquivo") -> dict:
    """Guarda a foto de cada página do original. Aceita .pptx, .pdf, .zip de imagens, uma pasta, ou .png/.jpg com o nome (ou o número) da página.
    Quando não dá para saber de que página é a foto, recusa: comparar com a página errada seria pior que não comparar."""
    plano = json.loads((pasta / "plano.json").read_text(encoding="utf-8"))
    pgs = [p for p in plano["paginas"] if not p["oculta"] and not p.get("novo")]
    inteiras = [p for p in pgs if "~" not in str(p.get("origem"))]                 # a página de bookmark não sai na exportação
    soltas, fotos = [], {}
    for a in arquivos:
        a = pathlib.Path(a).expanduser()
        if a.is_dir():
            soltas += [(f.name, f.read_bytes()) for f in sorted(a.iterdir()) if f.suffix.lower() in (".png", ".jpg", ".jpeg")]
            continue
        if not a.exists():
            raise SystemExit(f"não achei {a}")
        b, ext = a.read_bytes(), a.suffix.lower()
        if ext in (".pptx", ".pdf"):
            fs = _do_pptx(b) if ext == ".pptx" else _do_pdf(b)
            if len(fs) != len(inteiras) or None in fs:
                raise SystemExit(f"{a.name} tem {sum(f is not None for f in fs)} página(s) com imagem, e o relatório tem {len(inteiras)}: exporte de novo com todas as páginas visíveis, ou passe um .png por página, com o nome dela")
            fotos.update({p["id"]: f for p, f in zip(inteiras, fs)})
        elif ext == ".zip":
            with zipfile.ZipFile(io.BytesIO(b)) as z:
                soltas += [(i.filename.split("/")[-1], z.read(i)) for i in z.infolist() if i.filename.lower().endswith((".png", ".jpg", ".jpeg")) and i.file_size <= MAX_FOTO]
        else:
            soltas.append((a.name, b))
    por_nome = {}
    for i, p in enumerate(pgs, 1):
        for k in (p["titulo"], p.get("origem"), p["id"], f"pagina {i}", f"page {i}", str(i)):
            por_nome.setdefault(_chave(k), []).append(p["id"])
    for nome, b in soltas:
        ids = por_nome.get(_chave(pathlib.PurePath(nome).stem), []) or ([pgs[0]["id"]] if len(pgs) == 1 and len(soltas) == 1 else [])
        if len(set(ids)) != 1:
            raise SystemExit(f"não sei de que página é {nome}: dê ao arquivo o nome da página ({', '.join(p['titulo'] for p in pgs[:8])}) ou o número dela")
        fotos[ids[0]] = b
    guardar(pasta, plano, fotos, fonte)
    return {"guardadas": len(fotos), "paginas": len(pgs), "faltam": [p["titulo"] for p in pgs if p["id"] not in _indice(pasta)]}


def _indice(pasta) -> dict:
    f = pasta / "original" / "indice.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def guardar(pasta, plano, fotos: dict, fonte: str):
    pgs, idx = {p["id"]: p for p in plano["paginas"]}, _indice(pasta)
    for pid, b in fotos.items():
        p, ext, t = pgs[pid], _tipo(b), tamanho(b)
        if not ext or not t or len(b) > MAX_FOTO:
            raise SystemExit(f"a foto de {p['titulo']} não é um PNG nem um JPEG que eu abra")
        sha = hashlib.sha256(b).hexdigest()
        cap = pasta / "captura" / f"{pid}.png"
        if cap.exists() and hashlib.sha256(cap.read_bytes()).hexdigest() == sha:
            raise SystemExit(f"a foto de {p['titulo']} é a do relatório novo, e não a do Power BI")
        if abs(t[0] / t[1] / (p["largura"] / p["altura"]) - 1) > 0.02:
            raise SystemExit(f"a foto de {p['titulo']} tem {t[0]}×{t[1]}, e a página é {p['largura']}×{p['altura']}: recorte só a página, sem o menu e sem o painel de filtros")
        (pasta / "original").mkdir(parents=True, exist_ok=True)
        (pasta / "original" / f"{pid}{ext}").write_bytes(b)
        idx[pid] = {"arquivo": f"{pid}{ext}", "origem": p.get("origem"), "titulo": p["titulo"], "sha256": sha, "fonte": fonte, "quando": dt.datetime.now().isoformat(timespec="seconds")}
    (pasta / "original").mkdir(parents=True, exist_ok=True)
    (pasta / "original" / "indice.json").write_text(json.dumps(idx, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def do_link(pasta, api: dict, token, http, esperar) -> None:
    """Pede ao Power BI a foto de cada página (API ExportTo). Precisa de capacidade Fabric, Premium ou Embedded; PNG depende do administrador."""
    import leitor as L
    r = (api or {}).get("relatorio")
    if not r:
        raise SemProva("o relatório foi lido de um arquivo")
    plano = json.loads((pasta / "plano.json").read_text(encoding="utf-8"))
    pgs = [p for p in plano["paginas"] if not p["oculta"] and not p.get("novo") and "~" not in str(p.get("origem"))]
    base, tk, motivo = f"{L.PBI}/v1.0/myorg{r['grupo']}/reports/{r['id']}", token("https://analysis.windows.net/powerbi/api"), ""
    for formato in ("PNG", "PPTX"):
        st, _, corpo = http("POST", base + "/ExportTo", tk, {"format": formato, "powerBIReportConfiguration": {"settings": {"locale": "pt-BR"}, "pages": [{"pageName": p["origem"]} for p in pgs]}})
        if st not in (200, 202):
            motivo = f"o Power BI respondeu {st} ao pedido de exportação" + (" (precisa de capacidade Fabric, Premium ou Embedded, e da exportação liberada pelo administrador)" if st in (400, 401, 403, 404) else "")
            continue
        eid, estado = json.loads(corpo)["id"], ""
        for _ in range(60):
            st, _, corpo = http("GET", f"{base}/exports/{eid}", tk)
            estado = json.loads(corpo or b"{}").get("status") if st in (200, 202) else "Failed"
            if estado in ("Succeeded", "Failed"):
                break
            esperar(5)
        if estado != "Succeeded":
            motivo = "o Power BI não terminou a exportação"
            continue
        st, _, corpo = http("GET", f"{base}/exports/{eid}/file", tk)
        if st != 200:
            motivo = f"o Power BI respondeu {st} ao entregar a exportação"
            continue
        with tempfile.TemporaryDirectory() as tmp:
            ext = _tipo(corpo) or (".pptx" if formato == "PPTX" else ".zip")
            f = pathlib.Path(tmp) / (f"{_chave(pgs[0]['titulo'])}{ext}" if _tipo(corpo) else "exportado" + ext)
            f.write_bytes(corpo)
            try:
                importar(pasta, [f], "link")
                return
            except (SystemExit, zipfile.BadZipFile, KeyError) as e:
                motivo = f"a exportação veio num formato que não reconheci ({e})"
    raise SemProva(motivo)


# ---------- prova 3: a foto do original ao lado da nossa ----------

def fotografar(pasta, plano) -> dict[str, pathlib.Path]:
    """Uma foto de cada página do relatório novo, no tamanho do original."""
    out, d = {}, pasta / "captura"
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    for i, p in enumerate(x for x in plano["paginas"] if not x["oculta"]):
        f = d / f"{p['id']}.png"
        abrir(pasta / "html" / "relatorio.html", f"#pagina={i}", f"--window-size={int(p['largura']) + 40},{int(p['altura']) + 200}", f"--screenshot={f.resolve()}")
        if not f.exists():
            raise SemProva("o navegador não gravou a foto da página")
        out[p["id"]] = f
    return out


COMPARADOR = r"""
const J = JSON.parse(document.getElementById('pares').textContent), L = J.limites, C = 4, out = [];
const foto = (src) => new Promise((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = no; i.src = src; });
function pontos(img, w, h, recorte) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; const x = c.getContext('2d', { willReadFrequently: true }); x.fillStyle = '#fff'; x.fillRect(0, 0, w, h); x.imageSmoothingQuality = 'high';
  if (recorte) x.drawImage(img, 0, 0, w, h, 0, 0, w, h); else x.drawImage(img, 0, 0, w, h);
  return x.getImageData(0, 0, w, h).data;
}
/** A região em células de 4×4 pixels: cor média de cada uma, a cor de fundo e onde há tinta. */
function regiao(d, W, H, r) {
  const x0 = Math.max(0, r.x), y0 = Math.max(0, r.y), x1 = Math.min(W, r.x + r.w), y1 = Math.min(H, r.y + r.h), nx = Math.floor((x1 - x0) / C), ny = Math.floor((y1 - y0) / C), cel = [], conta = new Map();
  if (nx < 2 || ny < 2) return null;
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
    let R = 0, G = 0, B = 0;
    for (let b = 0; b < C; b++) for (let a = 0; a < C; a++) { const k = ((y0 + j * C + b) * W + x0 + i * C + a) * 4; R += d[k]; G += d[k + 1]; B += d[k + 2]; const q = (d[k] >> 3 << 10) | (d[k + 1] >> 3 << 5) | (d[k + 2] >> 3); const z = conta.get(q) || [0, 0, 0, 0]; z[0]++; z[1] += d[k]; z[2] += d[k + 1]; z[3] += d[k + 2]; conta.set(q, z); }
    cel.push([R / 16, G / 16, B / 16]);
  }
  const cores = [...conta.values()].sort((a, b) => b[0] - a[0]).map((z) => ({ n: z[0] / (nx * ny * 16), c: [z[1] / z[0], z[2] / z[0], z[3] / z[0]] })), fundo = cores[0].c;
  const tinta = cel.map((c) => dist(c, fundo) > 14); let a = nx, b = ny, e = -1, f = -1, n = 0;
  tinta.forEach((t, k) => { if (!t) return; n++; const i = k % nx, j = Math.floor(k / nx); a = Math.min(a, i); e = Math.max(e, i); b = Math.min(b, j); f = Math.max(f, j); });
  return { nx, ny, cel, cores, fundo, tinta: n / tinta.length, area: n ? [a * C, b * C, (e + 1) * C, (f + 1) * C] : null };
}
const dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]), luz = (c) => 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2], viva = (c) => Math.max(...c) - Math.min(...c) > 60;
/** Semelhança estrutural (SSIM) em janelas de 32 pixels, só onde um dos dois lados tem desenho. */
function semelhanca(a, b) {
  const J2 = 8, vs = [];
  for (let y = 0; y < a.ny; y += 4) for (let x = 0; x < a.nx; x += 4) {
    const p = [], q = [];
    for (let j = y; j < Math.min(a.ny, y + J2); j++) for (let i = x; i < Math.min(a.nx, x + J2); i++) { p.push(luz(a.cel[j * a.nx + i])); q.push(luz(b.cel[j * a.nx + i])); }
    const m = (v) => v.reduce((s, k) => s + k, 0) / v.length, mp = m(p), mq = m(q), vp = m(p.map((k) => (k - mp) ** 2)), vq = m(q.map((k) => (k - mq) ** 2));
    if (vp < 4 && vq < 4 && Math.abs(mp - mq) < 6) continue;
    const cv = m(p.map((k, i) => (k - mp) * (q[i] - mq)));
    vs.push(((2 * mp * mq + 6.5) * (2 * cv + 58.5)) / ((mp * mp + mq * mq + 6.5) * (vp + vq + 58.5)));
  }
  return vs.length ? vs.reduce((s, k) => s + k, 0) / vs.length : 1;
}
const hex = (c) => '#' + c.map((x) => Math.round(x).toString(16).padStart(2, '0')).join('');
/** letra: visual só de texto, em que a largura do desenho muda com a fonte da máquina. */
function comparar(a, b, pagina, letra) {
  const m = []; if (!a || !b) return { m, s: null };
  const s = semelhanca(a, b);
  if (dist(a.fundo, b.fundo) > L.fundo) m.push(`fundo ${hex(b.fundo)}, e no original ${hex(a.fundo)}`);
  if (a.tinta > 0.01 && b.tinta < 0.002) m.push('o original tem desenho aqui, e o novo está vazio');
  if (b.tinta > 0.01 && a.tinta < 0.002) m.push('o original está vazio aqui, e o novo tem desenho');
  if (pagina) { if (s < L.pagina) m.push(`a página se parece ${Math.round(s * 100)}% com a original (limite ${Math.round(L.pagina * 100)}%)`); return { m, s }; }
  const falta = (x, y) => x.cores.filter((c) => c.n > 0.01 && viva(c.c) && !y.cores.some((k) => k.n > 0.002 && dist(k.c, c.c) < L.cor)).slice(0, 2).map((c) => hex(c.c));
  const f1 = falta(a, b), f2 = falta(b, a);
  if (f1.length) m.push(`cor do original que não aparece no novo: ${f1.join(', ')}`);
  if (f2.length) m.push(`cor do novo que não existe no original: ${f2.join(', ')}`);
  if (a.area && b.area && !m.length) { const n = ['esquerda', 'topo', 'direita', 'base'], d = a.area.map((x, i) => b.area[i] - x), lim = [a.nx, a.ny, a.nx, a.ny].map((k, i) => Math.max(L.desloca, k * C * (letra && i % 2 === 0 ? 0.25 : 0.08))); d.forEach((x, i) => { if (Math.abs(x) > lim[i]) m.push(`o desenho começa ou termina ${Math.abs(Math.round(x))} px fora do lugar (${n[i]})`); }); }
  // só texto: outra fonte muda o traço inteiro, e o que está escrito é conferido na prova da tela
  if (!letra && s < L.semelhanca) m.push(`o desenho se parece ${Math.round(s * 100)}% com o original (limite ${Math.round(L.semelhanca * 100)}%)`);
  return { m, s };
}
(async () => {
  const cx = document.getElementById('paginas');
  for (const p of J.paginas) {
    const r = { id: p.id, regioes: [] };
    try {
      const [o, n] = await Promise.all([foto(p.original), foto(p.novo)]), A = pontos(o, p.w, p.h, false), B = pontos(n, p.w, p.h, true), tudo = { x: 0, y: 0, w: p.w, h: p.h };
      const T = comparar(regiao(A, p.w, p.h, tudo), regiao(B, p.w, p.h, tudo), true); r.motivos = T.m; r.s = T.s;
      for (const v of p.regioes) { const c = comparar(regiao(A, p.w, p.h, v), regiao(B, p.w, p.h, v), false, v.letra); r.regioes.push({ id: v.id, motivos: c.m, s: c.s }); }
      const mapa = document.createElement('canvas'); mapa.width = p.w; mapa.height = p.h; const x = mapa.getContext('2d'), im = x.createImageData(p.w, p.h);
      for (let k = 0; k < A.length; k += 4) { const d = dist([A[k], A[k + 1], A[k + 2]], [B[k], B[k + 1], B[k + 2]]), l = 235 + luz([B[k], B[k + 1], B[k + 2]]) * 0.08; im.data[k] = d > 40 ? 214 : l; im.data[k + 1] = d > 40 ? 60 : l; im.data[k + 2] = d > 40 ? 40 : l; im.data[k + 3] = 255; }
      x.putImageData(im, 0, 0); r.regioes.forEach((q, i) => { const v = p.regioes[i]; x.lineWidth = 2; x.strokeStyle = q.motivos.length ? '#b3261e' : '#2e7d32'; x.strokeRect(v.x + 1, v.y + 1, v.w - 2, v.h - 2); });
      const s = document.createElement('section'); s.innerHTML = '<h2></h2><div class="tres"><figure><figcaption>Power BI</figcaption></figure><figure><figcaption>Relatório novo</figcaption></figure><figure><figcaption>Diferenças em vermelho</figcaption></figure></div><ul></ul>';
      s.querySelector('h2').textContent = `${p.titulo} · ${r.s === null ? '' : Math.round(r.s * 100) + '% de semelhança'}`; const fs = s.querySelectorAll('figure'), q = document.createElement('div'); q.className = 'corte'; q.style.aspectRatio = `${p.w}/${p.h}`; n.style.width = `${(n.naturalWidth / p.w) * 100}%`; q.appendChild(n); fs[0].appendChild(o); fs[1].appendChild(q); fs[2].appendChild(mapa);
      const ul = s.querySelector('ul'); for (const m of r.motivos) { const li = document.createElement('li'); li.textContent = 'Página: ' + m; ul.appendChild(li); } r.regioes.forEach((g, i) => g.motivos.forEach((m) => { const li = document.createElement('li'); li.textContent = `${p.regioes[i].nome}: ${m}`; ul.appendChild(li); })); if (!ul.children.length) ul.remove();
      cx.appendChild(s);
    } catch (e) { r.erro = 'uma das fotos não abriu'; }
    out.push(r);
  }
  const m = document.createElement('script'); m.type = 'application/json'; m.id = 'resultado'; m.textContent = JSON.stringify(out).replace(/</g, '\\u003c'); document.body.appendChild(m);
})();
"""


def _uri(f: pathlib.Path) -> str:
    return f"data:image/{'png' if f.suffix == '.png' else 'jpeg'};base64,{base64.b64encode(f.read_bytes()).decode()}"


def na_imagem(pasta, plano) -> tuple[list[dict], list[str]]:
    """(achados, páginas sem foto do original). Escreve o LAYOUT.html, com as duas fotos e o mapa das diferenças."""
    idx = _indice(pasta)
    pgs = [p for p in plano["paginas"] if not p["oculta"] and not p.get("novo")]
    com = [p for p in pgs if (i := idx.get(p["id"])) and i["origem"] == p.get("origem") and (pasta / "original" / i["arquivo"]).exists()]
    sem = [p["titulo"] for p in pgs if p not in com]
    (pasta / "LAYOUT.html").unlink(missing_ok=True)
    if not com:
        raise SemProva("falta a foto das páginas no Power BI: exporte o relatório em .pptx ou .pdf e rode `migrar.py original <apelido> <arquivo>`")
    caps, pares = fotografar(pasta, plano), []
    for p in com:
        vs = [v for v in p["visuais"] + p.get("enfeites", []) if not v.get("novo")]
        pares.append({"id": p["id"], "titulo": p["titulo"], "w": int(p["largura"]), "h": int(p["altura"]), "original": _uri(pasta / "original" / idx[p["id"]]["arquivo"]), "novo": _uri(caps[p["id"]]),
                      "regioes": [{"id": v["id"], "nome": _nome(v), "x": int(v["x"]) + BEIRA, "y": int(v["y"]) + BEIRA, "w": int(v["w"]) - 2 * BEIRA, "h": int(v["h"]) - 2 * BEIRA, "letra": v["tipo"] in ("kpi", "texto", "filtro")} for v in vs]})
    css = "body{font:14px/1.5 system-ui,sans-serif;margin:24px;color:#1b2129;background:#f6f7f9}h1{font-size:22px}h2{font-size:17px;margin:28px 0 8px}.tres{display:grid;grid-template-columns:repeat(auto-fit,minmax(360px,1fr));gap:14px}figure{margin:0}figcaption{font-weight:600;margin-bottom:4px}figure>img,canvas{width:100%;display:block;border:1px solid #d5d9df}.corte{overflow:hidden;border:1px solid #d5d9df}.corte img{display:block}"
    (pasta / "LAYOUT.html").write_text(f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data:"><title>Layout · {Q._esc(plano['nome'])}</title><style>{css}</style></head>
<body><h1>Layout · {Q._esc(plano['nome'])}</h1><p>As fotos mostram os dados do relatório: não envie este arquivo a quem não pode vê-los.</p><main id="paginas"></main>
<script type="application/json" id="pares">{Q._json({"limites": LIMITES, "paginas": pares})}</script><script>{COMPARADOR}</script></body></html>
""", encoding="utf-8")
    res = {r["id"]: r for r in _json_da_pagina(abrir(pasta / "LAYOUT.html", "", "--dump-dom", "--window-size=1400,1000"), "resultado")}
    out = []
    for p in pares:
        r = res.get(p["id"]) or {"erro": "sem resultado"}
        if r.get("erro"):
            sem.append(p["titulo"])
            continue
        out.append(_achado("imagem", p["titulo"], "página", not r["motivos"], r["motivos"], [f"semelhança de {round(r['s'] * 100)}%"]))
        for v, g in zip(p["regioes"], r["regioes"]):
            if g["s"] is not None:
                out.append(_achado("imagem", p["titulo"], v["nome"], not g["motivos"], g["motivos"], [f"semelhança de {round(g['s'] * 100)}%"]))
    return out, sem


# ---------- as três juntas ----------

def itens(achados: list[dict], faltou: dict[str, str]) -> list[dict]:
    """Para a matriz da homologação. Arquivo e tela bloqueiam; a imagem aponta, porque letra e navegador mudam sem o layout mudar."""
    out, vistos = [], {}
    for a in achados:
        k = f"Y:{a['prova']}:{a['pagina']}/{a['visual']}"
        vistos[k] = vistos.get(k, 0) + 1
        out.append(H._item(k if vistos[k] == 1 else f"{k} ({vistos[k]})", "layout", f"{a['pagina']} / {a['visual']} ({a['prova']})", "", "", H.APROVADO if a["ok"] else H.REPROVADO, a["prova"] != "imagem", "; ".join(a["motivos"] + a["info"])))
    for p, porque in faltou.items():
        out.append(H._item(f"Y:{p}", "layout", f"prova do layout: {p}", None, None, H.NAO_CONFERIDO, False, porque))
    return out


def documento(nome, achados, faltou, tem_foto) -> str:
    limpa = lambda s: str(s).replace("|", "\\|").replace("\n", " ")        # noqa: E731
    o = [f"# Layout · {nome}", "", "Três provas, uma sem depender da outra: o **arquivo** do Power BI contra o plano, a **tela** medida no navegador e a **imagem** do original ao lado da nossa.", "",
         "| Prova | Conferidos | Iguais | Diferentes | Situação |", "|---|---|---|---|---|"]
    for p in PROVAS:
        a = [x for x in achados if x["prova"] == p]
        o.append(f"| {p} | {len(a)} | {sum(x['ok'] for x in a)} | {sum(not x['ok'] for x in a)} | {limpa(faltou.get(p, 'rodou'))} |")
    ruins = [x for x in achados if not x["ok"]]
    o += ["", "## O que está diferente", ""] + (["| Página | Visual | Prova | O quê |", "|---|---|---|---|"] + [f"| {limpa(x['pagina'])} | {limpa(x['visual'])} | {x['prova']} | {limpa('; '.join(x['motivos']))} |" for x in ruins] if ruins else ["Nada, no que foi conferido."])
    if tem_foto:
        o += ["", "Abra o `LAYOUT.html` para ver as duas fotos e o mapa das diferenças."]
    o += ["", "Corrija a formatação em `decisoes.yml` → `estilos` e rode `migrar.py refazer`. Posição e tamanho vêm do arquivo: se estão errados, é defeito da ferramenta.", ""]
    fic = [x for x in achados if x["prova"] == "arquivo" and any("o desenho não usa" in i for i in x["info"])]
    if fic:
        o += ["## Formatação que o arquivo tem e o desenho não usa", "", "Nem toda muda o que se vê. A prova da imagem diz se faz diferença.", "", "| Página | Visual | Propriedades |", "|---|---|---|"]
        o += [f"| {limpa(x['pagina'])} | {limpa(x['visual'])} | {limpa(next(i for i in x['info'] if 'o desenho não usa' in i).split(': ', 1)[1])} |" for x in fic]
    return "\n".join(o) + "\n"


def provar(pasta: pathlib.Path, inv: dict, plano: dict, dados: dict, ajustes=(), buscar_fotos=None) -> list[dict]:
    """Roda as três provas, grava LAYOUT.md e devolve os itens da matriz. buscar_fotos() pede as fotos ao Power BI, quando há link."""
    if inv["relatorio"].get("arrumado"):
        return [H._item("Y:escolha", "layout", "layout", "", "", H.INFO, False, f"a página foi rearrumada por escolha (escopo.yml, modelo {inv['relatorio']['arrumado']}): não se compara com o original")]
    achados, faltou = no_arquivo(inv, plano, ajustes), {}
    html = pasta / "html" / "relatorio.html"
    try:
        achados += na_tela(plano, _json_da_pagina(abrir(html, "#medir", "--dump-dom", "--window-size=1600,1200"), "medida"), dados)
    except SemProva as e:
        faltou["tela"] = str(e)
    porque = ""
    if buscar_fotos and not _indice(pasta):
        try:
            buscar_fotos()
        except SemProva as e:
            porque = f"{e}; "
        except Exception as e:              # noqa: BLE001  rede, login ou permissão: a prova fica sem rodar, e a homologação segue
            porque = f"não consegui pedir a foto ao Power BI ({type(e).__name__}); "
    try:
        im, sem = na_imagem(pasta, plano)
        achados += im
        if sem:
            faltou["imagem"] = "sem a foto do original de: " + ", ".join(sem[:8])
    except SemProva as e:
        faltou["imagem"] = porque + str(e)
    (pasta / "LAYOUT.md").write_text(documento(plano["nome"], achados, faltou, (pasta / "LAYOUT.html").exists()), encoding="utf-8")
    return itens(achados, faltou)


if __name__ == "__main__":
    import testes_layout
    sys.exit(testes_layout.testar("layout") if sys.argv[1:] == ["testar"] else __doc__)

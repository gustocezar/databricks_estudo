"""Marca da empresa no estúdio: logo, cores, fontes e regras que a pessoa envia para a sessão.

Fica só na memória do servidor: nada vai para o disco nem para o Git. Para valer no projeto inteiro (painéis AI/BI,
Power BI, apresentações), a marca entra em docs/marca/marca.json, pelo caminho do README daquela pasta.

As cores entram como a pessoa mandou. O que é derivado (o tom do modo escuro) ou completado (séries que faltam) é dito
na tela, e cor difícil de ler gera aviso, não troca: quem decide a marca é a empresa.
"""
from __future__ import annotations

import base64
import binascii
import contextlib
import html
import re
import threading

import painel_html as P

MAX_LOGO = 300_000
MAX_SERIES = 8
HEX = re.compile(r"#[0-9a-f]{6}")
TIPOS_LOGO = {"image/png": "png", "image/jpeg": "jpg", "image/svg+xml": "svg"}
# SVG em <img> não roda script; mesmo assim, o arquivo sai no zip do React e pode ser aberto direto
SVG_PERIGOSO = re.compile(r"<\s*script|\bon[a-z]+\s*=|<\s*foreignobject|javascript:|<!entity|(?:href|src)\s*=\s*[\"']?\s*(?!#|data:image/(?:png|jpeg)|[\"'])|url\(\s*[\"']?\s*(?!#|[\"'])|@import", re.I)
TRAVA = threading.RLock()


class MarcaInvalida(ValueError):
    """A mensagem é mostrada à pessoa."""


# ---------- cor ----------

def _linear(cor: str) -> list[float]:
    v = [int(cor[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in v]


def contraste(a: str, b: str) -> float:
    la, lb = (sum(k * c for k, c in zip((0.2126, 0.7152, 0.0722), _linear(x))) for x in (a, b))
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


# simulação de daltonismo (Machado et al., 2009, severidade total), em RGB linear
VISAO = {"visão comum": ((1, 0, 0), (0, 1, 0), (0, 0, 1)),
         "protanopia": ((0.152286, 1.052583, -0.204868), (0.114503, 0.786281, 0.099216), (-0.003882, -0.048116, 1.051998)),
         "deuteranopia": ((0.367322, 0.860646, -0.227968), (0.280085, 0.672501, 0.047413), (-0.01182, 0.04294, 0.968881))}


def _oklab(rgb) -> list[float]:
    r, g, b = (min(1, max(0, c)) for c in rgb)
    raiz = [c ** (1 / 3) for c in (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b,
                                   0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b,
                                   0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b)]
    return [sum(k * c for k, c in zip(m, raiz)) for m in ((0.2104542553, 0.7936177850, -0.0040720468),
                                                        (1.9779984951, -2.4285922050, 0.4505937099),
                                                        (0.0259040371, 0.7827717662, -0.8086757660))]


def distancia(a: str, b: str) -> float:
    """A menor diferença (OKLab × 100) entre as duas cores na visão comum e nos dois daltonismos mais frequentes."""
    def ver(cor, m):
        x = _linear(cor)
        return _oklab([sum(k * c for k, c in zip(linha, x)) for linha in m])
    return min(100 * sum((p - q) ** 2 for p, q in zip(ver(a, m), ver(b, m))) ** 0.5 for m in VISAO.values())


MINIMO = 8          # entre cores vizinhas na ordem, como na L97


def para_escuro(cor: str, fundo: str) -> str:
    """Clareia a cor até ler bem no fundo escuro (3:1); se já lê, devolve a própria."""
    c = [int(cor[i:i + 2], 16) for i in (1, 3, 5)]
    for n in range(0, 21):
        x = "#" + "".join(f"{round(v + (255 - v) * n / 20):02x}" for v in c)
        if contraste(x, fundo) >= 3:
            return x
    return "#ffffff"


# ---------- leitura ----------

def _cores(v, nome: str, limite: int) -> list[str]:
    itens = [x.lower() for x in re.split(r"[\s,;]+", v if isinstance(v, str) else "") if x]
    itens = list(dict.fromkeys(x if x.startswith("#") else "#" + x for x in itens))
    ruim = [x for x in itens if not HEX.fullmatch(x)]
    if ruim:
        raise MarcaInvalida(f"Não entendi {ruim[0][:20]} em {nome}. Escreva no formato #1A2B3C, com seis dígitos.")
    if len(itens) > limite:
        raise MarcaInvalida(f"São até {limite} cores em {nome}.")
    return itens


def _linha(v, limite: int) -> str:
    return re.sub(r"\s+", " ", v if isinstance(v, str) else "").strip()[:limite]


def _logo(v) -> tuple[str, bytes] | None:
    if not v:
        return None
    m = re.fullmatch(r"data:([a-z+/]+);base64,([A-Za-z0-9+/=]+)", v if isinstance(v, str) else "")
    if not m or m[1] not in TIPOS_LOGO:
        raise MarcaInvalida("O logo precisa ser um arquivo PNG, JPG ou SVG.")
    try:
        b = base64.b64decode(m[2], validate=True)
    except binascii.Error:
        raise MarcaInvalida("O arquivo do logo chegou incompleto. Envie de novo.") from None
    if len(b) > MAX_LOGO:
        raise MarcaInvalida("O logo passa de 300 kB. Envie uma versão menor.")
    ext = TIPOS_LOGO[m[1]]
    if ext == "svg":
        try:
            txt = b.decode("utf-8")
        except UnicodeDecodeError:
            raise MarcaInvalida("Não consegui ler este SVG. Envie o logo em PNG.") from None
        if not re.search(r"<svg[\s>]", txt, re.I):
            raise MarcaInvalida("Este arquivo não é um SVG.")
        if SVG_PERIGOSO.search(txt):
            raise MarcaInvalida("Este SVG tem script ou endereço externo. Envie o logo em PNG.")
    elif not b.startswith({"png": b"\x89PNG\r\n\x1a\n", "jpg": b"\xff\xd8\xff"}[ext]):
        raise MarcaInvalida("O conteúdo do arquivo não é o de uma imagem PNG ou JPG.")
    return ext, b


def ler(c: dict) -> dict:
    """Valida o que a tela mandou e devolve a marca pronta para vestir, com os avisos."""
    nome = _linha(c.get("nome"), 60)
    cores = _cores(c.get("cores"), "cores", MAX_SERIES)
    proibidas = _cores(c.get("proibidas"), "cores proibidas", 20)
    logo, fontes = _logo(c.get("logo")), {k: _linha(c.get(k), 40) for k in ("fonte_titulo", "fonte_texto")}
    regras = (c.get("regras") if isinstance(c.get("regras"), str) else "").strip()[:2000]
    if not nome:
        raise MarcaInvalida("Diga o nome da empresa ou da marca.")
    if not cores and not logo:
        raise MarcaInvalida("Envie pelo menos o logo ou uma cor.")
    if logo and c.get("autorizado") is not True:
        raise MarcaInvalida("Para usar o logo, confirme que o arquivo é o oficial e que você pode usá-lo.")
    for f in fontes.values():
        if f and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 \-]*", f):
            raise MarcaInvalida("O nome da fonte só pode ter letras sem acento, números, espaço e hífen.")
    if set(cores) & set(proibidas):
        raise MarcaInvalida(f"A cor {sorted(set(cores) & set(proibidas))[0]} está nas cores da marca e nas proibidas.")

    cartao = P.marca.M["painel"]["cartao"]
    series, avisos = list(cores), []
    # completa até oito: primeiro as cores longe de todas as outras, depois as que pelo menos se separam da vizinha
    for serve in (lambda x: all(distancia(x, y) >= MINIMO for y in series), lambda x: distancia(x, series[-1]) >= MINIMO, lambda x: True):
        for x in P.marca.SERIES if cores else []:
            if len(series) < MAX_SERIES and x not in series and x not in proibidas and serve(x):
                series.append(x)
    if cores and len(series) > len(cores):
        avisos.append(f"Gráfico com mais de {len(cores)} {'série' if len(cores) == 1 else 'séries'} completa com cores do projeto, que não são da marca.")
    for x in cores:
        if contraste(x, cartao["light"]) < 3:
            avisos.append(f"{x} tem pouco contraste no fundo branco. O painel mostra legenda e tabela, mas prefira um tom mais escuro.")
    for x, y in zip(cores, cores[1:]):
        if distancia(x, y) < MINIMO:
            avisos.append(f"{x} e {y} são parecidas demais para quem tem daltonismo. Mude a ordem ou troque uma delas.")
    if cores:
        avisos.append("No modo escuro, uso um tom mais claro das suas cores quando a original não se lê.")
    if any(fontes.values()):
        avisos.append("A fonte só aparece no computador que já a tem instalada. O arquivo não leva a fonte dentro.")
    if regras:
        avisos.append("As regras escritas acompanham o painel baixado para uma pessoa conferir. Aplico sozinho só as cores, as cores proibidas, as fontes e o logo.")
    return {"nome": nome, "cores": cores, "proibidas": proibidas, "logo": logo, "fontes": fontes, "regras": regras, "avisos": avisos,
            "claro": series if cores else P.marca.SERIES,
            "escuro": [para_escuro(x, cartao["dark"]) if x in cores else P.marca.SERIES_ESCURO[P.marca.SERIES.index(x)] for x in series]
            if cores else P.marca.SERIES_ESCURO}


# ---------- aplicação ----------

@contextlib.contextmanager
def vestir(m: dict | None):
    """Troca as cores que o painel_html lê de docs/marca, só enquanto desenha. Todo desenho do servidor passa por aqui,
    com a trava: senão, dois pedidos ao mesmo tempo misturariam as paletas."""
    with TRAVA:
        velho = (P.marca.M, P.marca.SERIES, P.marca.SERIES_ESCURO)
        if m:
            painel, tipo = dict(velho[0]["painel"]), dict(velho[0]["tipografia"])
            if m["cores"]:
                painel["selecao"] = {"light": m["claro"][0], "dark": m["escuro"][0]}
            tipo.update({a: m["fontes"][b] for a, b in (("titulo", "fonte_titulo"), ("corpo", "fonte_texto")) if m["fontes"][b]})
            P.marca.M = {**velho[0], "painel": painel, "tipografia": tipo}
            P.marca.SERIES, P.marca.SERIES_ESCURO = m["claro"], m["escuro"]
        try:
            yield
        finally:
            P.marca.M, P.marca.SERIES, P.marca.SERIES_ESCURO = velho


def _trocar(texto: str, de: str, para: str) -> str:
    if de not in texto:
        raise RuntimeError("o painel_html.py mudou o trecho em que a marca entra: " + de[:60])
    return texto.replace(de, para, 1)


ORIGEM = " · cores de docs/marca/marca.json (paleta do projeto, não é a marca da empresa)</div>\n</header>"


def desenhar(spec: dict, dados: dict, m: dict | None = None) -> str:
    with vestir(None):
        origem_padrao = ORIGEM if not P.marca.M.get("eh_marca_da_empresa") else ORIGEM.replace(" (paleta do projeto, não é a marca da empresa)", "")
    with vestir(m):
        h = P.desenhar(spec, dados)
    if not dados.get("ficticio"):                   # é o dia da consulta, e o dado pode ser de outro dia
        dia = html.escape(str(dados.get("gerado_em", "—")))
        h = _trocar(h, f">Dados de {dia} · ", f">Consultado em {'/'.join(reversed(dia[:10].split('-')))} · ")
    if not m:
        return h
    nome = html.escape(m["nome"], quote=True)
    partes = [p for p, ok in (("cores", m["cores"]), ("logo", m["logo"]), ("fontes", any(m["fontes"].values()))) if ok]
    origem = f" · {' e '.join(partes)} da marca {nome}, conforme informado por quem montou o painel"
    if not m["cores"]:
        origem += "; cores de docs/marca/marca.json, do projeto"
    h = _trocar(h, origem_padrao, origem + "</div>\n</header>")
    if m["logo"]:
        ext, b = m["logo"]
        mime = next(k for k, v in TIPOS_LOGO.items() if v == ext)
        # fundo branco sob o logo: a versão para fundo claro é a mais comum, e assim ela também se lê no modo escuro
        h = _trocar(h, "<body>\n<header>", f'<body>\n<header><img alt="{nome}" src="data:{mime};base64,{base64.b64encode(b).decode()}" '
                    'style="display:block;max-height:48px;max-width:240px;margin:0 0 14px;background:#fff;border-radius:6px;padding:4px 8px">')
    return h


def arquivos_react(m: dict) -> dict[str, bytes]:
    """O que vai a mais no zip do React. As cores já vão no spec.ts; o logo e as regras, nesta pasta."""
    linhas = [f"# Marca {m['nome']}", "", "Informada na tela do estúdio por quem baixou este app.", "",
              "- Cores, na ordem: " + (", ".join(m["cores"]) or "não informadas") + ". As séries do app já as usam (`spec.ts`).",
              "- Cores proibidas: " + (", ".join(m["proibidas"]) or "nenhuma") + ".",
              "- Fonte do título: " + (m["fontes"]["fonte_titulo"] or "não informada") + "; do texto: " + (m["fontes"]["fonte_texto"] or "não informada") + "."]
    if m["logo"]:
        linhas.append(f"- Logo: `logo.{m['logo'][0]}`. Copie para `client/public/` e ponha no cabeçalho do app: a página gerada ainda não o mostra.")
    if m["regras"]:
        linhas += ["", "## Regras para uma pessoa conferir", "", m["regras"]]
    saida = {"marca/MARCA.md": ("\n".join(linhas) + "\n").encode()}
    if m["logo"]:
        saida[f"marca/logo.{m['logo'][0]}"] = m["logo"][1]
    return saida


def resumo(m: dict | None) -> dict:
    return {"nome": m["nome"], "cores": m["cores"], "logo": bool(m["logo"]), "avisos": m["avisos"], "regras": m["regras"]} if m else {}

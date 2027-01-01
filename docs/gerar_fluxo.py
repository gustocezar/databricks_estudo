"""Desenha os dois fluxos animados do README, com as cores de docs/marca/marca.json. Sem rede.

  docs/fluxo_macro.svg      do pedido ao uso
  docs/fluxo_agentico.svg   como os agentes andam, de portão em portão

  python3 docs/gerar_fluxo.py          escreve os dois SVG
  python3 docs/gerar_fluxo.py checar   sai com 1 se um SVG guardado não for o que este código gera

O GitHub mostra o SVG como imagem: a animação funciona, mas não há clique nem fonte externa. Quem pede menos movimento
no sistema vê o desenho parado.
"""
from __future__ import annotations

import json
import pathlib
import sys

AQUI = pathlib.Path(__file__).resolve().parent
C = json.loads((AQUI / "marca/marca.json").read_text(encoding="utf-8"))["apresentacao"]
L, CICLO = 205, 12          # largura da caixa; segundos para a luz passar pelas 7 etapas
X = [30, 275, 520, 765]


def caixa(x, y, h, titulo, linhas, tipo, etapa=None, w=L):
    """tipo: codigo (azul), voce (laranja) ou ponta (claro). A etapa dá o número e a hora de acender."""
    cor = {"codigo": C["blue"], "voce": C["accent"], "ponta": C["light2"]}[tipo]
    tinta, fina = (C["ink"], C["body"]) if tipo == "ponta" else (C["card"], C["light"])
    acende = f' class="luz" style="animation-delay:{(etapa - 1) * CICLO / 7:.2f}s"' if etapa else ""
    n = f"{etapa} · " if etapa else ""
    topo = y + h / 2 - (len(linhas) * 20) / 2 + 6
    t = f'<text x="{x + w / 2}" y="{topo:.0f}" class="t" fill="{tinta}">{n}{titulo}</text>'
    t += "".join(f'<text x="{x + w / 2}" y="{topo + 21 * (k + 1):.0f}" class="d" fill="{fina}">{s}</text>' for k, s in enumerate(linhas))
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="{cor}" stroke="{C["accent-d"]}" stroke-width="0"{acende}/>{t}'


def fio(d, inicio=0.0, seta=None, pontilhado=False, dur=2.4):
    """A linha, a ponta da seta e o ponto que corre por ela."""
    cor = C["neutral"] if pontilhado else C["accent-d"]
    traco = ' stroke-dasharray="5 6"' if pontilhado else ""
    s = f'<path d="{d}" fill="none" stroke="{cor}" stroke-width="2.5" stroke-opacity=".7"{traco}/>'
    if seta:
        x, y, lado = seta
        s += f'<path d="M0 0l-11 -6v12z" transform="translate({x} {y}) rotate({dict(d=0, b=90, e=180, c=270)[lado]})" fill="{cor}"/>'
    return s + f'<circle class="pt" r="{4 if pontilhado else 5.5}" fill="{cor}"><animateMotion dur="{dur}s" begin="{inicio}s" repeatCount="indefinite" path="{d}"/></circle>'


ESTILO = f'''<style>
text{{font-family:"Space Grotesk",Inter,"Segoe UI",Helvetica,Arial,sans-serif;text-anchor:middle}}
.t{{font-size:19px;font-weight:700}} .d{{font-size:15.5px}} .l{{font-size:15px;text-anchor:start}} .h{{font-size:24px;font-weight:700;text-anchor:start}}
.luz{{animation:luz {CICLO}s linear infinite}}
@keyframes luz{{0%{{stroke-width:0}}3%{{stroke-width:5}}12%{{stroke-width:5}}17%{{stroke-width:0}}100%{{stroke-width:0}}}}
@media (prefers-reduced-motion:reduce){{.luz{{animation:none}}.pt{{display:none}}}}
</style>'''


def legenda() -> str:
    return "".join(f'<rect x="{x}" y="34" width="16" height="16" rx="4" fill="{C[k]}"/><text x="{x + 24}" y="47" class="l" fill="{C["body-d"]}">{t}</text>'
                   for x, k, t in ((600, "blue", "o código trabalha"), (790, "accent", "você decide")))


def macro() -> str:
    a, b, c, d = X
    f, m = [], 220                                                   # m: o meio da primeira fileira
    for k, y in enumerate((130, 220, 310)):
        f.append(fio(f"M{a + L} {y} C{a + L + 24} {y} {b - 24} {m} {b - 4} {m}", k * .5, (b - 2, m, "d") if k == 1 else None))
    f.append(fio(f"M{b + L} {m} H{c - 4}", .4, (c - 2, m, "d")))
    for k, y in enumerate((121, 187, 253, 319)):
        f.append(fio(f"M{c + L} {m} C{c + L + 20} {m} {d - 24} {y} {d - 4} {y}", .3 * k, (d - 2, y, "d")))
    f.append(fio(f"M{d + L / 2} 345 V416", .2, (d + L / 2, 418, "b"), dur=1.8))
    for k, (de, para) in enumerate(((d, c), (c, b), (b, a))):
        f.append(fio(f"M{de} 475 H{para + L + 4}", .5 * k, (para + L + 2, 475, "e")))
    f.append(fio(f"M{d + L} 475 C993 475 993 {m} {d + L + 3} 253", 1, (d + L + 2, 253, "e"), True, 3.2))
    for k, x in enumerate((a, b, d)):
        f.append(fio(f"M{x + L / 2} 596 V534", .6 * k, (x + L / 2, 532, "c"), True))
    cx = [caixa(a, y, 70, t, [s], "ponta") for y, t, s in ((95, "Base de dados", "no Databricks"), (185, "Relatório", "do Power BI"), (275, "Pedido", "em português"))]
    cx += [caixa(b, 160, 120, "Entender", ["o que existe, de onde", "vem e o que é risco"], "codigo", 1), caixa(c, 160, 120, "Você decide", ["o que continua, o que", "sai e o que melhora"], "voce", 2)]
    for k, t in enumerate(("Modelo de dados", "Migrar Power BI", "Mudar Power BI", "Criar painel")):
        cx.append(caixa(d, 95 + 66 * k, 52, t, [], "codigo", 3))
    cx += [caixa(d, 420, 110, "Conferir", ["número por número", "com a origem"], "codigo", 4), caixa(c, 420, 110, "Você aprova", ["com nome, data", "e volta atrás"], "voce", 5),
           caixa(b, 420, 110, "Usar", ["painéis, Power BI,", "Genie e apps"], "ponta", 6), caixa(a, 420, 110, "Vigiar", ["atraso, qualidade e", "indicador, todo dia"], "codigo", 7)]
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 690" role="img" aria-labelledby="t d">
<title id="t">O fluxo do projeto, do pedido ao uso</title>
<desc id="d">Entra uma base, um relatório do Power BI ou um pedido. O código entende; você decide; o código constrói o modelo de dados, migra ou muda o Power BI, ou cria o painel; confere com a origem e refaz se não bater; você aprova; as pessoas usam; e o projeto vigia todo dia. A ontologia dá o indicador oficial à conferência, ao uso e à vigilância.</desc>
{ESTILO}
<rect width="1000" height="690" rx="24" fill="{C["dark"]}"/>
<text x="30" y="50" class="h" fill="{C["ink-d"]}">Do pedido ao uso, com prova</text>{legenda()}
{"".join(f)}
<text x="{d + L + 12}" y="376" class="l" style="text-anchor:end" fill="{C["body-d"]}">não bateu:</text><text x="{d + L + 12}" y="396" class="l" style="text-anchor:end" fill="{C["body-d"]}">refaz</text>
{"".join(cx)}
<rect x="30" y="598" width="940" height="62" rx="14" fill="none" stroke="{C["accent-d"]}" stroke-width="2"/>
<text x="500" y="624" class="t" fill="{C["ink-d"]}">Ontologia</text><text x="500" y="646" class="d" fill="{C["body-d"]}">cada indicador com uma definição, um dono e uma versão</text>
</svg>
'''


def agentico() -> str:
    a, b, c, d = X
    f = [fio(f"M{x + L} 140 H{y - 4}", .4 * k, (y - 2, 140, "d")) for k, (x, y) in enumerate(((a, b), (b, c), (c, d)))]
    f += [fio(f"M{d + 130} 190 V296", .3, (d + 130, 298, "b"), dur=1.8)]
    f += [fio(f"M{x} 350 H{y + L + 4}", .4 * k, (y + L + 2, 350, "e")) for k, (x, y) in enumerate(((d, c), (c, b), (b, a)))]
    f += [fio(f"M{b + L / 2} 300 V245 H{d + 50} V194", .6, (d + 50, 192, "c"), dur=3.6)]
    f += [fio(f"M{c + L / 2} 400 V430 H{d + 50} V404", .2, (d + 50, 402, "c"), True, 3)]
    f += [fio(f"M{d + 150} 400 V472", .8, (d + 150, 474, "b"), dur=1.8), fio("M500 628 V664", 0, (500, 666, "b"), True, 1.8)]
    cx = [caixa(a, 90, 100, "Você pede", ["base, relatório", "ou pergunta"], "voce", 1), caixa(b, 90, 100, "Skill", ["o passo a passo", "certo para o pedido"], "codigo", 2),
          caixa(c, 90, 100, "Agente", ["Copilot, Codex", "ou Claude Code"], "codigo", 3), caixa(d, 90, 100, "Próximo passo", ["um só, lido do que", "já foi provado"], "codigo", 4),
          caixa(d, 300, 100, "Executa", ["uma tarefa", "de um módulo"], "codigo", 5), caixa(c, 300, 100, "Prova", ["o comando diz se", "passou, não o agente"], "codigo", 6),
          caixa(b, 300, 100, "Portão", ["você vê a prova", "e diz sim ou não"], "voce", 7), caixa(a, 300, 100, "Entrega", ["com registro", "e volta atrás"], "ponta")]
    for k, (t, l1, l2) in enumerate((("Núcleo", "o que existe", "e o que é risco"), ("Dados", "carga, regras", "e qualidade"), ("Significado", "indicador com", "conta e dono"),
                                     ("Consumo", "painel, Genie", "e Power BI"), ("Operação", "prazo, custo", "e alerta"))):
        cx.append(caixa(48 + k * 183, 514, 96, t, [l1, l2], "codigo", w=172))
    nota = lambda x, y, t: f'<text x="{x}" y="{y}" class="l" fill="{C["body-d"]}">{t}</text>'
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 740" role="img" aria-labelledby="t d">
<title id="t">Como os agentes trabalham, de portão em portão</title>
<desc id="d">Você pede; uma skill dá o passo a passo; o agente lê qual é o único próximo passo, executa uma tarefa de um módulo e roda a prova. Se falhou, corrige. Se é hora de um portão, você decide. Com o sim, segue para o próximo passo, até a entrega. Os módulos são núcleo, dados, significado, consumo e operação, sobre o Databricks, o Power BI e o GitHub.</desc>
{ESTILO}
<rect width="1000" height="740" rx="24" fill="{C["dark"]}"/>
<text x="30" y="50" class="h" fill="{C["ink-d"]}">Agentes, de portão em portão</text>{legenda()}
<rect x="30" y="476" width="940" height="152" rx="14" fill="none" stroke="{C["neutral"]}" stroke-opacity=".6" stroke-width="2"/>
{"".join(f)}
{nota(b + L / 2 + 14, 236, "sim: segue para o próximo")}{nota(c + L / 2 + 14, 450, "falhou: corrige")}{nota(48, 502, "Módulos: leve só os que precisa")}
{"".join(cx)}
<rect x="30" y="668" width="940" height="46" rx="14" fill="none" stroke="{C["accent-d"]}" stroke-width="2"/>
<text x="500" y="697" class="t" fill="{C["ink-d"]}">Databricks · Power BI · GitHub</text>
</svg>
'''


DESENHOS = {"fluxo_macro.svg": macro, "fluxo_agentico.svg": agentico}


if __name__ == "__main__":
    if sys.argv[1:] == ["checar"]:
        fora = [n for n, f in DESENHOS.items() if not (AQUI / n).exists() or (AQUI / n).read_text(encoding="utf-8") != f()]
        print(f"FALHA docs/{', docs/'.join(fora)} não é o que o gerador faz: rode python3 docs/gerar_fluxo.py" if fora else "fluxos ok")
        sys.exit(bool(fora))
    for nome, faz in DESENHOS.items():
        (AQUI / nome).write_text(faz(), encoding="utf-8", newline="\n")
        print(f"docs/{nome} gerado")

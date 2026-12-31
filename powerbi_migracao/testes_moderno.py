"""O estilo moderno, claro e escuro: muda a roupa e nunca o número. O fiel continua sendo o padrão. Tudo fictício, sem rede.

Uso: python3 powerbi_migracao/testes_moderno.py   (também roda dentro de `migrar.py testar`)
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
import testes_formas as F  # noqa: E402

# o relógio é de mentira: a animação anda quando o teste manda
TELA = """
const tudo = (e, o = []) => { o.push(e); e.f.forEach((x) => tudo(x, o)); return o; }, tem = (r, c) => tudo(r).filter((e) => (e.a.class || '').split(' ').includes(c));
const forma = (r) => tudo(r).filter((e) => ['rect', 'path', 'circle'].includes(e.tag)).map((e) => [e.tag, e.a.x, e.a.y, e.a.width, e.a.height, e.a.d]);
let fila = [], seg = []; const anda = (t) => { const f = fila; fila = []; f.forEach((x) => x(t)); };
const pinta = (r, v, ls, m) => { M.modo(m); M.visual(r, { w: 600, h: 300, titulo: 'T', ...v }, ls, null, ['#123456', '#abcdef', '#333333']); return r; };
const { barra, linha, kpi, alta, linhas, pagina } = casos, R = {}; const N = () => new E('div');
R.fiel = tudo(pinta(N(), barra, linhas, {})).filter((e) => e.tag === 'button' || /pm-area/.test(e.a.class || '')).length;
const ligado = pinta(N(), linha, linhas, { moderno: true });
R.parado = forma(ligado); R.texto = ligado.textContent; R.texto_fiel = pinta(N(), linha, linhas, {}).textContent;
R.area = [linha, alta].map((v) => tem(pinta(N(), v, linhas.map((l) => ({ ...l, A: v === alta ? l.A + 1000 : l.A })), { moderno: true }), 'pm-area').length);
globalThis.requestAnimationFrame = (f) => fila.push(f); globalThis.setTimeout = (f) => seg.push(f);
const vivo = pinta(N(), { ...linha, id: 'novo' }, linhas, { moderno: true }), k = pinta(N(), kpi, [{ A: 1234.56 }], { moderno: true });
R.comeca = JSON.stringify(forma(vivo)) !== JSON.stringify(R.parado); R.kpi0 = tem(k, 'pm-kpi')[0].textContent; anda(0); anda(200); R.nan = tudo(vivo).filter((e) => Object.values(e.a).some((x) => /NaN|undefined|Infinity/.test(x))).length; anda(5000);
R.termina = JSON.stringify(forma(vivo)) === JSON.stringify(R.parado).replaceAll('pm-g-l-', 'pm-g-novo-'); R.kpi1 = tem(k, 'pm-kpi')[0].textContent;
fila = []; seg = []; const aba = pinta(N(), { ...linha, id: 'aba' }, linhas, { moderno: true }); seg.forEach((f) => f()); R.sem_quadro = JSON.stringify(forma(aba)) === JSON.stringify(R.parado);
delete globalThis.requestAnimationFrame;
const b = N(); pinta(b, linha, linhas, { moderno: true }); const leg = () => tudo(b).filter((e) => e.tag === 'button' && e.a['data-s']);
R.legenda = [leg().map((x) => x.a['aria-pressed'])]; leg()[0].onclick(); R.legenda.push(leg().map((x) => x.a['aria-pressed'])); R.tracos = tudo(b).filter((e) => e.tag === 'path' && e.a.stroke).length; leg()[1].onclick(); R.legenda.push(leg().map((x) => x.a['aria-pressed'])); leg()[0].onclick();
const svg = tudo(b).find((e) => e.tag === 'svg'); svg.getBoundingClientRect = () => ({ left: 0, top: 0, width: 572, height: 200 }); const alvo = svg.f.filter((e) => e.tag === 'rect' && e.ouve.pointerdown)[0];
alvo.ouve.pointerdown({ clientX: 200 }); alvo.ouve.pointerup({ clientX: 400 }); R.corte = tem(b, 'pm-tudo').map((e) => e.textContent); R.perto = tudo(b).filter((e) => (e.a.class || '').includes('pm-ec')).map((e) => e.textContent); tem(b, 'pm-tudo')[0].onclick(); R.volta = tem(b, 'pm-tudo').length;
const est = (p) => ({ fundo: p.fundo, visuais: p.visuais.map((v) => [v.o, v.estilo, !!v.chato]), enfeites: p.enfeites.map((g) => [g.o, g.fundo, !!g.cartao]) });
R.pagina = est(M.moderno(pagina)); R.escura = est(M.moderno(pagina, '#11171C')); R.intacta = JSON.stringify(pagina) === JSON.stringify(casos.pagina0);
R.legivel = [M.legivel('#1b3157', '#11171C'), M.legivel('#ffffff', '#11171C')];
const dentro = (cor) => { M.modo({ moderno: true }); const r = N(); M.visual(r, { w: 600, h: 300, titulo: 'T', ...casos.pilha }, linhas, null, [cor, cor]); return tem(r, 'pm-er').map((e) => e.a.style); };
R.dentro = [dentro('#1b3157')[0], dentro('#e8ecf0')[0]];
let quais = []; const e = N(); M.estilos(e, 'fiel', (x) => quais.push(x)); e.f[2].onclick(); R.estilos = [e.f.map((x) => x.a['aria-pressed']), quais, M.lembrado()];
console.log(JSON.stringify(R));
"""


def testar():
    feitos, falhas = [], []

    def ok(nome, cond):
        feitos.append(nome)
        if not cond:
            falhas.append(f"estilo moderno: {nome}")

    if not shutil.which("node"):
        ok("o Node precisa estar instalado no CI", not os.environ.get("GITHUB_ACTIONS"))
        return falhas
    mes, a, b = F.col("mes", "eixo", {"t": "texto"}), F.col("A", "valor"), F.col("B", "valor")
    linhas = [{"mes": f"m{i}", "A": 10 + i * 3, "B": 40 - i} for i in range(9)]
    preto = {"cor": "#101010", "tam": 14, "mostra": True}
    pagina = {"fundo": "#eeeeee", "imagem": "x", "largura": 1000, "altura": 800, "visuais": [
        {"o": "grafico", "tipo": "barra", "x": 500, "y": 300, "w": 300, "h": 200, "z": 5, "estilo": {"titulo": preto, "rotulos": {"unidade": 1000, "casas": 1, "cor": "#101010", "mostra": True}, "caixa": {"fundo": "#ffffff", "margem": [1, 2, 3, 4], "borda": "1px solid red"}, "cores": {"A": "#1b3157"}}},
        {"o": "disfarce", "tipo": "kpi", "x": 0, "y": 300, "w": 200, "h": 100, "z": 5, "estilo": {"titulo": {"cor": "#FFFFFF"}, "caixa": {"fundo": "#ffffff"}}},
        {"o": "escondido", "tipo": "texto", "texto": ["X"], "x": 20, "y": 20, "w": 100, "h": 30, "z": 0},
        {"o": "a vista", "tipo": "texto", "texto": ["Y"], "x": 20, "y": 20, "w": 100, "h": 30, "z": 9}],
        "enfeites": [{"o": "barra", "x": 0, "y": 0, "w": 600, "h": 90, "z": 3, "fundo": "#1b3157"}, {"o": "faixa do logo", "x": 700, "y": 0, "w": 200, "h": 80, "z": 1, "fundo": "#1b3157"},
                     {"o": "logo", "x": 720, "y": 10, "w": 100, "h": 50, "z": 2, "imagem": "data:x"}, {"o": "solta", "x": 0, "y": 600, "w": 300, "h": 100, "z": 1, "fundo": "#cccccc"}]}
    casos = {"linhas": linhas, "pagina": pagina, "pagina0": pagina, "barra": {"id": "b", "tipo": "barra", "colunas": [mes, a, b]}, "linha": {"id": "l", "tipo": "linha", "colunas": [mes, a, b]}, "alta": {"id": "h", "tipo": "linha", "colunas": [mes, a]},
             "pilha": {"id": "p", "tipo": "barra_h", "empilhada": True, "estilo": {"rotulos": {"mostra": True}}, "colunas": [mes, a, b]}, "kpi": {"id": "k", "tipo": "kpi", "colunas": [F.col("A", "valor", {"t": "numero", "casas": 2})]}}
    p = subprocess.run(["node", "-e", F.PAGINA[:F.PAGINA.index("const acha")] + TELA, str(AQUI / "motor.js")], input=json.dumps(casos), capture_output=True, text=True, encoding="utf-8")
    if p.returncode:
        return ["estilo moderno: a tela quebrou: " + p.stderr[-500:]]
    r = json.loads(p.stdout)
    ok("sem pedir o moderno, o desenho é o fiel: sem botão nem área a mais", r["fiel"] == 0)
    ok("os mesmos números nos dois estilos", r["texto"] == r["texto_fiel"])
    ok("a área em degradê só aparece quando o eixo começa no zero", r["area"] == [2, 0])
    ok("a animação sai de outro lugar, sem conta quebrada, e termina no valor exato", r["comeca"] and r["nan"] == 0 and r["termina"])
    ok("o cartão termina no texto exato", r["kpi0"] != r["kpi1"] and r["kpi1"] == "1,23 mil")
    ok("com a página parada, sem quadros, o desenho também chega ao fim", r["sem_quadro"])
    ok("a legenda desliga uma série, e a última fica sempre", r["legenda"] == [["true", "true"], ["false", "true"], ["false", "true"]] and r["tracos"] == 1)
    ok("arrastar aproxima, com o trecho escrito, e o botão volta a tudo", len(r["corte"]) == 1 and r["corte"][0].endswith("✕") and 1 < len(r["perto"]) < 9 and r["volta"] == 0)
    vs, es = {x[0]: x[1:] for x in r["pagina"]["visuais"]}, {x[0]: x[1:] for x in r["pagina"]["enfeites"]}
    g = vs["grafico"][0]
    ok("sai a roupa do original; ficam unidade, casas, tamanho e margem", r["pagina"].get("fundo") is None and g["titulo"] == {"tam": 14, "mostra": True} and g["rotulos"] == {"unidade": 1000, "casas": 1, "mostra": True} and g["caixa"] == {"margem": [1, 2, 3, 4]})
    ok("a cor de cada item da legenda continua a do original", g["cores"] == {"A": "#1b3157"})
    ok("o que o original escondia continua escondido", "escondido" not in vs and "a vista" in vs and vs["disfarce"][0]["titulo"].get("cor") == "transparent")
    ok("forma com conteúdo vira cartão; a do logo fica; a solta sai", es["barra"] == ["var(--pm-cartao)", True] and es["faixa do logo"][0] == "#1b3157" and "logo" in es and "solta" not in es and vs["a vista"][1])
    ok("no escuro, a cor que sumiria no cartão é clareada; a que se lê fica igual", r["escura"]["visuais"][0][1]["cores"]["A"] == r["legivel"][0] != "#1b3157" and r["legivel"][1] == "#ffffff")
    ok("o número dentro da barra se lê em cor clara e em cor escura", r["dentro"] == ["fill:#ffffff", "fill:#11171c"])
    ok("a página do plano não é alterada", r["intacta"])
    ok("três estilos, e a primeira vez abre no fiel", r["estilos"] == [["true", "false", "false"], ["escuro"], "fiel"])
    ok("a foto da conferência de layout é sempre a fiel", "let estilo = foto ? 'fiel' : Motor.lembrado()" in Q.PAGINA_JS)
    print(f"estilo moderno: {len(feitos) - len(falhas)}/{len(feitos)}")
    return falhas


if __name__ == "__main__":
    ruins = testar()
    print("\n".join(f"FALHA {x}" for x in ruins))
    sys.exit(bool(ruins))

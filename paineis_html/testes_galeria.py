"""A galeria de modelos: contas, sugestão e página. Tudo fictício, sem rede.

Uso: python3 paineis_html/testes_galeria.py   (o mesmo que `galeria.py testar`)
"""
from __future__ import annotations

import copy
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys

AQUI = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI)]
import galeria as G  # noqa: E402

P = G.P
# A página de verdade, com uma tela e um ECharts de mentira que guardam o que foi pedido para desenhar.
TELA = r"""
class E { constructor(t) { this.tag = t; this.f = []; this.a = {}; this.t = ''; this.style = { setProperty() {} }; this.hidden = false; }
  setAttribute(k, v) { this.a[k] = String(v); if (k === 'value') this.value = v; } getAttribute(k) { return this.a[k] ?? null; } appendChild(x) { this.f.push(x); return x; }
  set textContent(v) { this.t = String(v); this.f = []; } get textContent() { return this.t + this.f.map((x) => x.textContent).join(''); } get children() { return this.f; } focus() {}
  querySelectorAll(t) { return tudo(this).filter((e) => e.tag === t); } }
const tudo = (e, o = []) => { o.push(e); e.f.forEach((x) => tudo(x, o)); return o; }, fixos = {}, relogios = [];
for (const [k, v] of Object.entries(casos.json)) { fixos[k] = new E('script'); fixos[k].t = JSON.stringify(v); }
for (const k of ['tela', 'voltar', 'tema']) fixos[k] = new E('div');
const document = { getElementById: (k) => fixos[k] || tudo(fixos.tela).find((e) => e.a.id === k) || new E('x'), createElement: (t) => new E(t), body: new E('body'), documentElement: new E('html'), hidden: true };
const location = { hash: '' }, ouve = {}, getComputedStyle = () => ({ fontFamily: 'x' }), addEventListener = (k, f) => { ouve[k] = f; }, scrollTo = () => {}, setTimeout = () => 0, clearTimeout = () => {}, setInterval = (f) => { relogios.push(f); return relogios.length; }, clearInterval = () => {}, requestAnimationFrame = () => {};
let feitos = []; const echarts = { init: () => { const g = { op: null, mais: [], setOption(o) { if (g.op) g.mais.push(o); else g.op = o; }, on() {}, dispatchAction() {}, resize() {}, dispose() {}, clear() {} }; feitos.push(g); return g; }, graphic: { LinearGradient: class {} } };
"""
FIM = r"""
const R = {}, abreEm = (h) => { feitos = []; location.hash = h; ouve.hashchange(); return feitos; };
R.capa = tudo(fixos.tela).find((e) => e.tag === 'h2').textContent; R.cartoes = tudo(fixos.tela).filter((e) => e.a['data-modelo']).map((e) => [e.a['data-modelo'], !!e.disabled, e.textContent]);
R.ordens = casos.pedidos.map((p) => ordem(p)); R.fmt = casos.valores.map(([v, f]) => fmt(v, f));
R.exec = abreEm('#executivo').map((g) => g.op.series[0].type); R.texto_exec = fixos.tela.textContent;
const at = abreEm('#atraso'), filme = at[0], ult = filme.op.series[0].data.map((d) => d.value); R.teto = filme.op.yAxis.max; R.ultimo = ult; R.quando = () => tudo(fixos.tela).find((e) => e.a.class === 'quando').textContent;
const play = tudo(fixos.tela).find((e) => e.a.class === 'play'); play.onclick(); R.filme = [R.quando(), filme.mais.at(-1).series[0].data.map((d) => d.value)]; for (let i = 0; i < casos.meses - 1; i++) relogios.at(-1)(); R.fim = [R.quando(), play.textContent]; delete R.quando;
R.calor = at[2].op.series[0].data.map((d) => d.label.color); R.sobre = ['#ffffff', '#000000', '#cde2fb', '#104281'].map(sobre);
abreEm('#fila'); R.fila = tudo(fixos.tela).filter((e) => e.a['aria-pressed']).map((e) => e.f[1].textContent); R.texto_fila = fixos.tela.textContent;
R.sem = casos.sem ? (abreEm('#' + casos.sem), tudo(fixos.tela).some((e) => e.a.class === 'pergunta')) : null;
console.log(JSON.stringify(R));
"""


def roda(g: dict, pedidos=(), valores=(), sem=None) -> dict:
    c = next((m["dados"]["composicao"] for m in g["modelos"].values() if m["dados"] and m["dados"].get("composicao")), None)
    casos = {"json": {"galeria": g, "cores": G.cores()}, "pedidos": list(pedidos), "valores": list(valores), "sem": sem, "meses": len(c["x"]) if c else 1}
    js = f"const casos = {json.dumps(casos, ensure_ascii=False)};\n{TELA}\n{(G.WEB / 'galeria.js').read_text(encoding='utf-8')}\n{FIM}"
    r = subprocess.run([shutil.which("node"), "-"], input=js, capture_output=True, text=True, encoding="utf-8")
    return json.loads(r.stdout) if r.returncode == 0 else {"erro": r.stderr[-600:]}


def rodar() -> int:
    ruins, n = 0, 0

    def ok(nome, passou, extra=""):
        nonlocal ruins, n
        n += 1
        ruins += not passou
        print(("ok    " if passou else "FALHA ") + nome + ("" if passou else f"  {str(extra)[:400]}"))

    spec, dados = P.ler(P.EXEMPLO)
    muda = lambda: copy.deepcopy(dados)      # noqa: E731
    g = G.montar(spec, dados)
    ms = {k: m["dados"] for k, m in g["modelos"].items()}
    ok("os três modelos cabem no exemplo", all(ms.values()), {k: m["falta"] for k, m in g["modelos"].items()})
    c = ms["atraso"]["composicao"]
    ok("as faixas saem da mais nova para a mais velha", c["itens"][0].startswith("1 a 30") and c["itens"][-1].startswith("acima"), c["itens"])
    ok("a soma é de cada mês, nunca de meses juntos", all(abs(s - sum(l[k] for l in c["valores"])) < 0.01 for k, s in enumerate(c["somas"])), c["somas"])
    ev = P.linhas_dict(dados["datasets"]["ds_evolucao"])
    pr = P.linhas_dict(dados["datasets"]["ds_produto"])
    ok("no exemplo, faixas, produtos e cartão contam o mesmo saldo", abs(c["somas"][-1] - ev[-1]["saldo_em_aberto"]) < 0.02 and abs(sum(x["saldo_em_aberto"] for x in pr) - ev[-1]["saldo_em_aberto"]) < 0.02)
    ok("no exemplo, o percentual acima de 60 dias é o das faixas", all(abs(ev[-len(c["x"]) + k]["pct_saldo_acima_60_dias"] - sum(l[k] for l in c["partes"][2:])) < 0.0002 for k in range(len(c["x"]))))
    ok("no exemplo fechado, não há aviso", not any("⚠" in f for m in ms.values() for f in m["frases"]))
    d = muda()
    for l in d["datasets"]["ds_faixa"]["linhas"][-5:]:
        l[2] *= 0.95
    m2 = G.montar(spec, d)["modelos"]
    ok("números que não fecham viram aviso no resumo e no atraso", all(any("não fecham" in f for f in m2[k]["dados"]["frases"]) for k in ("executivo", "atraso")), m2["atraso"]["dados"]["frases"])
    d = muda()
    d["datasets"]["ds_faixa"]["linhas"][-1][2] = None
    a = G.montar(spec, d)["modelos"]["atraso"]["dados"]
    ok("faixa sem valor: a parte do mês não é calculada, e a tela diz", a["composicao"]["somas"][-1] is None and all(l[-1] is None for l in a["composicao"]["partes"]) and "Falta o valor" in a["frases"][0], a["frases"])
    r = ms["fila"]["grupos"]["linhas"]
    ok("a fila vai do maior para o menor e fecha em cem por cento", [x["valor"] for x in r] == sorted((x["valor"] for x in r), reverse=True) and abs(r[-1]["acumulado"] - 1) < 1e-9 and abs(sum(x["parte"] for x in r) - 1) < 1e-9)
    ok("a frase da fila cita os grupos que juntam a metade", all(x["nome"] in ms["fila"]["frases"][0] for x in r[:2]) and r[2]["nome"] not in ms["fila"]["frases"][0], ms["fila"]["frases"])
    d = muda()
    d["datasets"]["ds_produto"]["linhas"][0][1] = -5.0
    f = G.montar(spec, d)["modelos"]["fila"]["dados"]
    ok("valor negativo fica fora da ordem, e a tela conta", f["grupos"]["fora"] == 1 and "ficaram fora" in f["frases"][-1], f["frases"])
    d = muda()
    fx = d["datasets"]["ds_faixa"]
    fx["linhas"] = [x for x in fx["linhas"] if x[0] == fx["linhas"][-1][0]]
    m3 = G.montar(spec, d)["modelos"]["atraso"]
    ok("com um mês só, o modelo de atraso não é oferecido e diz o que falta", m3["dados"] is None and "dois meses" in m3["falta"][0], m3["falta"])
    d = muda()
    for x in d["datasets"]["ds_faixa"]["linhas"]:
        x[1] = {"1 a 30 dias": "boleto"}.get(x[1], x[1])
    ok("sem faixa de atraso em dias, não vira modelo de atraso", G.montar(spec, d)["modelos"]["atraso"]["dados"] is None)
    ordem = lambda t: [x["modelo"] for x in G.ordem(t, list(G.MODELOS))]      # noqa: E731
    ok("o pedido escolhe o modelo", ordem("resumo para a diretoria")[0] == "executivo" and ordem("inadimplência por faixa de atraso")[0] == "atraso" and ordem("por onde a equipe começa a agir?")[0] == "fila")
    ok("sem palavra conhecida, vale a ordem do catálogo", ordem("xyz") == list(G.MODELOS))
    ok("só sugere o que a base permite", [x["modelo"] for x in G.ordem("atraso", ["executivo"])] == ["executivo"])
    pag = G.pagina(spec, dados)
    ok("a página não busca nada fora e diz que o dado é fictício", "default-src 'none'" in pag and not re.search(r"<(script|link|img)[^>]+(src|href)=", pag.replace(G.biblioteca(), "")) and "Dados fictícios" in pag)
    fixo = [h for h in re.findall(r"#[0-9a-fA-F]{6}", (G.WEB / "galeria.js").read_text(encoding="utf-8") + (G.WEB / "galeria.css").read_text(encoding="utf-8")) if h not in ("#ffffff", "#000000")]
    ok("nenhuma cor escrita à mão: só as de marca.json, além de preto e branco", not fixo, fixo)
    s0 = G.ECHARTS["sha256"]
    try:
        G.ECHARTS["sha256"] = "0" * 64
        G.biblioteca()
        barrou = False
    except SystemExit:
        barrou = True
    finally:
        G.ECHARTS["sha256"] = s0
    ok("biblioteca trocada é recusada", barrou)
    ok("a licença da biblioteca acompanha o arquivo", all((G.WEB / x).exists() for x in ("LICENSE-echarts.txt", "NOTICE-echarts.txt")))

    guardada = lambda: ok("a galeria guardada é a do dado de agora", G.conferir(P.EXEMPLO) == [], G.conferir(P.EXEMPLO))      # noqa: E731  por último: muda com qualquer troca no arquivo, e esconderia quem pegou o mutante
    if not shutil.which("node"):
        if os.environ.get("CI"):
            ok("node existe no CI", False)
        guardada()
        print(f"{n - ruins}/{n} testes passaram (sem node: a tela não foi testada)")
        return bool(ruins)
    pedidos = ["resumo para a diretoria", "Inadimplência por FAIXA de atraso", "por onde a equipe começa a agir?", "xyz", ""]
    valores = [(None, "moeda"), (41253000.4, "moeda"), (862100, "moeda"), (-105700.0, "moeda"), (0.2913, "percentual"), (19048, "quantidade")]
    t = roda(g, pedidos, valores)
    ok("a página abre os três modelos sem erro", "erro" not in t, t.get("erro"))
    if "erro" not in t:
        ok("a tela sugere na mesma ordem que o comando", t["ordens"] == [G.ordem(p, list(G.MODELOS)) for p in pedidos], t["ordens"])
        ok("a tela escreve o número como o painel", t["fmt"] == [P.fmt(v, f) for v, f in valores], (t["fmt"], [P.fmt(v, f) for v, f in valores]))
        ok("a capa é o modelo que mais combina com o pedido", t["capa"] == G.MODELOS[G.ordem(g["pedido"], list(G.MODELOS))[0]["modelo"]][1], t["capa"])
        ok("o resumo mostra os cartões e as frases prontas", all(k["texto"] in t["texto_exec"] for k in ms["executivo"]["cartoes"]) and all(f in t["texto_exec"] for f in ms["executivo"]["frases"]))
        ok("o filme abre no último mês, vai ao primeiro e para no fim", t["ultimo"] == [l[-1] for l in c["valores"]] and t["filme"] == [c["x"][0], [l[0] for l in c["valores"]]] and t["fim"] == [c["x"][-1], "▶ Play"], (t["filme"], t["fim"]))
        ok("o eixo do filme é o mesmo em todos os meses", t["teto"] >= max(v for l in c["valores"] for v in l), t["teto"])
        ok("o número sobre a cor usa o tom que se lê", t["sobre"] == ["#000000", "#ffffff", "#000000", "#ffffff"], t["sobre"])
        ok("a fila da tela segue a ordem calculada", t["fila"] == [x["nome"] for x in r], t["fila"])
    sg = copy.deepcopy(g)
    sg["modelos"]["atraso"].update(dados=None, falta=["dois meses"])
    u = subprocess_sem(sg)
    ok("modelo sem dado aparece apagado, diz o que falta e não abre", u, u)
    guardada()
    print(f"{n - ruins}/{n} testes passaram")
    return bool(ruins)


def subprocess_sem(g) -> bool:
    """Abre a vitrine com o modelo de atraso sem dado."""
    casos = {"json": {"galeria": g, "cores": G.cores()}}
    fim = "const cs = tudo(fixos.tela).filter((e) => e.a['data-modelo']); location.hash = '#atraso'; ouve.hashchange(); console.log(JSON.stringify([cs.map((e) => [e.a['data-modelo'], !!e.disabled, e.textContent.includes('Falta dois meses')]), tudo(fixos.tela).some((e) => e.a.class === 'pergunta')]));"
    js = f"const casos = {json.dumps(casos, ensure_ascii=False)};\n{TELA}\n{(G.WEB / 'galeria.js').read_text(encoding='utf-8')}\n{fim}"
    r = subprocess.run([shutil.which("node"), "-"], input=js, capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        return False
    cs, vitrine = json.loads(r.stdout)
    return vitrine and cs[-1] == ["atraso", True, True] and not any(x[1] for x in cs[:-1])


if __name__ == "__main__":
    sys.exit(rodar())

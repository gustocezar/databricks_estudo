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
const location = { hash: '' }, innerWidth = casos.largura || 1280, ouve = {}, getComputedStyle = () => ({ fontFamily: 'x' }), addEventListener = (k, f) => { ouve[k] = f; }, scrollTo = () => {}, setTimeout = () => 0, clearTimeout = () => {}, setInterval = (f) => { relogios.push(f); return relogios.length; }, clearInterval = () => {}, requestAnimationFrame = () => {};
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
for (const n of casos.novos || []) { const gs = abreEm('#' + n); R[n] = { texto: fixos.tela.textContent, ops: gs.map((g) => g.op), h: gs[0].mais }; }
if (R.variacao) { const gs = abreEm('#variacao'); const v = tudo(fixos.tela).find((e) => e.a.type === 'range'); v.value = 0; v.oninput(); R.variacao.primeiro = [tudo(fixos.tela).find((e) => e.a.class === 'frase').textContent, gs[0].mais.at(-1).series.map((x) => x.data.map((d) => d.value ?? d))]; }
if (R.safra) { const gs = abreEm('#safra'); const b = tudo(fixos.tela).filter((e) => e.a['aria-pressed']); b[1].onclick(); const f = (i) => gs[0].mais.at(-1).series[0].label.formatter({ dataIndex: i }); R.safra.contra = [f(0), f(1)]; b[1].onclick(); R.safra.solta = f(0); }
if (R.corrida) { const gs = abreEm('#corrida'); const v = tudo(fixos.tela).find((e) => e.a.type === 'range'); v.value = 0; v.oninput(); R.corrida.primeiro = gs[0].mais.at(-1).series[0].data.map((d) => d.value); }
R.sem = casos.sem ? (abreEm('#' + casos.sem), tudo(fixos.tela).some((e) => e.a.class === 'pergunta')) : null;
console.log(JSON.stringify(R));
"""


def co_mes(dados) -> str:
    """O último mês da recuperação."""
    return max(l[0] for l in dados["datasets"]["ds_recuperacao"]["linhas"])


def roda(g: dict, pedidos=(), valores=(), sem=None, novos=(), largura=1280) -> dict:
    c = next((m["dados"]["composicao"] for m in g["modelos"].values() if m["dados"] and m["dados"].get("composicao")), None)
    casos = {"json": {"galeria": g, "cores": G.cores()}, "pedidos": list(pedidos), "valores": list(valores), "sem": sem, "novos": novos, "largura": largura, "meses": len(c["x"]) if c else 1}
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
    ok("na carteira cabem todos, menos o da meta, que diz o que falta", [k for k, m in ms.items() if not m] == ["meta"] and "previsto" in g["modelos"]["meta"]["falta"][0], {k: m["falta"] for k, m in g["modelos"].items()})
    c = ms["atraso"]["composicao"]
    ok("as faixas saem da mais nova para a mais velha", c["itens"][0].startswith("1 a 30") and c["itens"][-1].startswith("acima"), c["itens"])
    ok("a soma é de cada mês, nunca de meses juntos", all(abs(s - sum(l[k] for l in c["valores"])) < 0.01 for k, s in enumerate(c["somas"])), c["somas"])
    ev = P.linhas_dict(dados["datasets"]["ds_evolucao"])
    pr = P.linhas_dict(dados["datasets"]["ds_produto"])
    ok("no exemplo, faixas, produtos e cartão contam o mesmo saldo", abs(c["somas"][-1] - ev[-1]["saldo_em_aberto"]) < 0.02 and abs(sum(x["saldo_em_aberto"] for x in pr) - ev[-1]["saldo_em_aberto"]) < 0.02)
    ok("no exemplo, o percentual acima de 60 dias é o das faixas", all(abs(ev[-len(c["x"]) + k]["pct_saldo_acima_60_dias"] - sum(l[k] for l in c["partes"][2:])) < 0.0002 for k in range(len(c["x"]))))
    ok("no exemplo fechado, não há aviso", not any("⚠" in f for m in ms.values() if m for f in m["frases"]))
    d = muda()
    for l in d["datasets"]["ds_faixa"]["linhas"][-5:]:
        l[2] *= 0.95
    m2 = G.montar(spec, d)["modelos"]
    ok("números que não fecham viram aviso no resumo e no atraso", all(any("não fecham" in f for f in m2[k]["dados"]["frases"]) for k in ("executivo", "atraso", "variacao")), m2["atraso"]["dados"]["frases"])
    d = muda()
    d["datasets"]["ds_faixa"]["linhas"][-1][2] = None
    try:
        sete = G.montar(spec, d)["modelos"]
    except TypeError as x:
        ok("mês com buraco não derruba a galeria", False, x)
        return True
    a = sete["atraso"]["dados"]
    ok("faixa sem valor: a parte do mês não é calculada, e a tela diz", a["composicao"]["somas"][-1] is None and all(l[-1] is None for l in a["composicao"]["partes"]) and "Falta o valor" in a["frases"][0], a["frases"])
    d = muda()
    for ds in d["datasets"].values():
        ds["linhas"].reverse()
    mi = {k: m["dados"] for k, m in G.montar(spec, d)["modelos"].items()}
    ok("com o ORDER BY invertido, tendência, cartões e frases são os mesmos", mi["executivo"]["tendencia"] == ms["executivo"]["tendencia"] and mi["executivo"]["cartoes"] == ms["executivo"]["cartoes"] and all(mi[k]["frases"] == ms[k]["frases"] for k in ms if ms[k]), mi["executivo"]["frases"])
    s5 = copy.deepcopy(spec)
    for _, w in P.widgets(s5):
        if w["tipo"] == "tabela":
            w["colunas"] = [x for x in w["colunas"] if x["coluna"] != "saldo_em_aberto"]
    f5 = G.montar(s5, dados)["modelos"]["fila"]["dados"]
    ok("média não vira total nem ordem: a fila usa a quantidade, que se soma", f5["grupos"]["nome"] == "Pendências" and f5["grupos"]["formato"] == "quantidade", f5["grupos"]["nome"])
    s6, d6 = copy.deepcopy(spec), muda()
    for _, w in P.widgets(s6):
        if w.get("serie"):
            w["y"] = "ticket_medio_pendencia"
        if w.get("coluna") == "valor_recuperado":
            w["coluna"] = "ticket_medio_pendencia"
    for nd in ("ds_faixa", "ds_recuperacao"):
        d6["datasets"][nd]["colunas"][2] = "ticket_medio_pendencia"
    m6 = G.montar(s6, d6)["modelos"]
    ok("média por faixa não vira parte do total em nenhum modelo", not any(m6[k]["dados"] for k in ("atraso", "variacao", "corrida")) and m6["executivo"]["dados"]["composicao"] is None, [k for k in m6 if m6[k]["dados"]])
    s7 = copy.deepcopy(s5)
    for _, w in P.widgets(s7):
        if w["tipo"] == "tabela":
            for x in w["colunas"]:
                if x["coluna"] == "pendencias_em_aberto":
                    x["coluna"] = "clientes_com_pendencia"
    d7 = muda()
    d7["datasets"]["ds_produto"]["colunas"][2] = "clientes_com_pendencia"
    ok("contagem distinta também fica fora da fila", G.montar(s7, d7)["modelos"]["fila"]["dados"] is None)
    r = ms["fila"]["grupos"]["linhas"]
    ok("mês com buraco não vira variação", sete["variacao"]["dados"] is None or not sete["variacao"]["dados"]["faixas"], sete["variacao"]["dados"] and sete["variacao"]["dados"]["titulo"])
    v = ms["variacao"]
    ok("em cada passo, começo mais as partes dá o fim", len(v["passos"]) == len(c["x"]) and all(abs(p["inicio"] + sum(q["valor"] for q in p["partes"]) - p["fim"]) < 0.01 for p in v["passos"]))
    ok("cada passo é de um mês ao seguinte, e o último é o período inteiro", all(p["inicio"] == c["somas"][k] and p["fim"] == c["somas"][k + 1] for k, p in enumerate(v["passos"][:-1])) and v["passos"][-1]["rotulo"] == f"{c['x'][0]} → {c['x'][-1]}" and abs(v["passos"][-1]["fim"] - c["somas"][-1]) < 0.01)
    maior = max(v["passos"][-1]["partes"], key=lambda q: abs(q["valor"]))
    ok("a frase da variação cita quem mais mudou, para cima ou para baixo", f"“{maior['item']}”" in v["passos"][-1]["frase"] and ("subiu" if maior["valor"] > 0 else "caiu") in v["passos"][-1]["frase"].split("“")[1], v["passos"][-1]["frase"])
    sf = ms["safra"]
    ok("a safra sai na ordem do tempo, com o aviso de idade", sf["x"] == [G.periodo(x) for x in sorted(l[0] for l in dados["datasets"]["ds_safra"]["linhas"])] and "menos tempo" in sf["frases"][1], sf["x"])
    d2 = muda()
    d2["datasets"]["ds_safra"]["linhas"] = d2["datasets"]["ds_safra"]["linhas"][:2]
    ok("com duas safras, o modelo não é oferecido", G.montar(spec, d2)["modelos"]["safra"]["dados"] is None)
    co = ms["corrida"]["composicao"]
    lid = [max(co["itens"], key=lambda i: co["valores"][co["itens"].index(i)][k]) for k in range(len(co["x"]))]
    ok("a corrida é por item, não por faixa, e a frase cita quem lidera no último mês", not co["faixas"] and f"“{lid[-1]}”" in ms["corrida"]["frases"][0], ms["corrida"]["frases"])
    d3 = muda()
    for l in d3["datasets"]["ds_recuperacao"]["linhas"]:
        if l[0] == co_mes(dados) and l[1] == co["itens"][1]:
            l[2] = 9e9
    ok("troca de liderança é contada", "1 vez" in G.montar(spec, d3)["modelos"]["corrida"]["dados"]["frases"][1], G.montar(spec, d3)["modelos"]["corrida"]["dados"]["frases"])
    sm, dm = P.ler(G.EXEMPLO_META)
    gm = G.montar(sm, dm)
    me, lm = gm["modelos"]["meta"]["dados"], dm["datasets"]["ds_recebimento"]["linhas"]
    ok("o desvio é o realizado menos a meta, e o acumulado soma os dois", all(abs(x - (l[1] - l[2])) < 0.01 for x, l in zip(me["desvio"], lm)) and abs(me["acumulado"][0][-1] - sum(l[1] for l in lm)) < 0.01 and abs(me["acumulado"][1][-1] - sum(l[2] for l in lm)) < 0.01)
    ok("a frase conta os meses que alcançaram e diz o lado do desvio", f"em {sum(l[1] >= l[2] for l in lm)} de {len(lm)} meses" in me["frases"][1] and ("acima" if lm[-1][1] > lm[-1][2] else "abaixo") in me["frases"][0], me["frases"])
    sm2, dm2 = copy.deepcopy(sm), copy.deepcopy(dm)
    sm2["paginas"][0]["widgets"][2]["kpi"] = "saldo_em_aberto"
    ok("saldo não se soma entre meses: sem acumulado", G.montar(sm2, dm)["modelos"]["meta"]["dados"]["acumulado"] is None)
    dm2["datasets"]["ds_recebimento"]["linhas"][3][2] = None
    mb = G.montar(sm, dm2)["modelos"]["meta"]["dados"]
    ok("mês sem meta fica sem desvio, sem acumulado, e a tela conta", mb["desvio"][3] is None and mb["acumulado"] is None and "Falta um dos dois" in mb["frases"][-1], mb["frases"])
    ok("o exemplo da meta passa nas regras do painel", not [a for a in P.checar(sm, dm) if a["nivel"] == "erro"], P.checar(sm, dm))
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
    ok("o pedido escolhe o modelo", ordem("resumo para a diretoria")[0] == "executivo" and ordem("inadimplência por faixa de atraso")[0] == "atraso" and ordem("por onde a equipe começa a agir?")[0] == "fila"
       and ordem("por que o saldo mudou? qual a causa?")[0] == "variacao" and ordem("previsto x recebido")[0] == "meta" and ordem("compara as safras")[0] == "safra" and ordem("quem lidera entre os canais")[0] == "corrida")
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

    ok("a entrada não esconde o conteúdo: em segundo plano, a animação para no começo", "opacity:0" not in (G.WEB / "galeria.css").read_text(encoding="utf-8").replace(" ", ""))
    guardada = lambda: ok("a galeria guardada é a do dado de agora", G.conferir(P.EXEMPLO) + G.conferir(G.EXEMPLO_META) == [], G.conferir(P.EXEMPLO) + G.conferir(G.EXEMPLO_META))      # noqa: E731  por último: muda com qualquer troca no arquivo, e esconderia quem pegou o mutante
    if not shutil.which("node"):
        if os.environ.get("CI"):
            ok("node existe no CI", False)
        guardada()
        print(f"{n - ruins}/{n} testes passaram (sem node: a tela não foi testada)")
        return bool(ruins)
    pedidos = ["resumo para a diretoria", "Inadimplência por FAIXA de atraso", "por onde a equipe começa a agir?", "por que mudou?", "previsto x recebido", "xyz", ""]
    valores = [(None, "moeda"), (41253000.4, "moeda"), (862100, "moeda"), (-105700.0, "moeda"), (0.2913, "percentual"), (19048, "quantidade")]
    nv = ["variacao", "safra", "corrida"]
    t = roda(g, pedidos, valores, novos=nv)
    ok("a página abre os modelos sem erro", "erro" not in t, t.get("erro"))
    if "erro" not in t:
        ok("a tela sugere na mesma ordem que o comando", t["ordens"] == [G.ordem(p, [k for k in G.MODELOS if ms[k]]) for p in pedidos], t["ordens"])
        ok("a tela escreve o número como o painel", t["fmt"] == [P.fmt(v, f) for v, f in valores], (t["fmt"], [P.fmt(v, f) for v, f in valores]))
        ok("a capa é o modelo que mais combina com o pedido", t["capa"] == G.MODELOS[G.ordem(g["pedido"], [k for k in G.MODELOS if ms[k]])[0]["modelo"]][1], t["capa"])
        ok("o resumo mostra os cartões e as frases prontas", all(k["texto"] in t["texto_exec"] for k in ms["executivo"]["cartoes"]) and all(f in t["texto_exec"] for f in ms["executivo"]["frases"]))
        ok("o filme abre no último mês, vai ao primeiro e para no fim", t["ultimo"] == [l[-1] for l in c["valores"]] and t["filme"] == [c["x"][0], [l[0] for l in c["valores"]]] and t["fim"] == [c["x"][-1], "▶ Play"], (t["filme"], t["fim"]))
        ok("o eixo do filme é o mesmo em todos os meses", t["teto"] >= max(v for l in c["valores"] for v in l), t["teto"])
        ok("o número sobre a cor usa o tom que se lê", t["sobre"] == ["#000000", "#ffffff", "#000000", "#ffffff"], t["sobre"])
        ok("a fila da tela segue a ordem calculada", t["fila"] == [x["nome"] for x in r], t["fila"])
        p0, (fr, (chao, barra)) = v["passos"][0], t["variacao"]["primeiro"]
        ac, altos = p0["inicio"], [True]
        for q, b0, b1 in zip(p0["partes"], chao[1:], barra[1:]):
            altos.append(abs(b0 - min(ac, ac + q["valor"])) < 0.01 and abs(b1 - abs(q["valor"])) < 0.01)
            ac += q["valor"]
        ok("a cascata desenha cada parte onde a anterior parou", all(altos) and abs(barra[-1] - p0["fim"]) < 0.01 and fr == p0["frase"], (chao, barra))
        ok("clicar numa safra compara com as outras, e clicar de novo desfaz", t["safra"]["contra"] == [sf["textos"][0] + "\n" + sf["contra"][1][0], sf["textos"][1]] and t["safra"]["solta"] == sf["textos"][0], t["safra"]["contra"])
        ok("a corrida vai ao primeiro mês, com a régua fixa no maior valor", t["corrida"]["primeiro"] == [l[0] for l in co["valores"]] and t["corrida"]["ops"][0]["xAxis"].get("max") == max(x for l in co["valores"] for x in l), t["corrida"]["primeiro"])
        est = roda(g, novos=["variacao"], largura=375)
        ok("na tela estreita, a cascata deita", est.get("variacao", {}).get("ops", [{}])[0].get("yAxis", {}).get("type") == "category" and t["variacao"]["ops"][0]["xAxis"]["type"] == "category", est.get("erro"))
        tm = tela_meta(gm)
        ok("a tela da meta mostra as frases, a barra, o traço e os desvios", all(f in tm["texto"] for f in me["frases"]) and tm["ops"][0]["series"][0]["data"] == me["real"] and tm["ops"][0]["series"][1]["data"] == me["meta"] and [x["value"] for x in tm["ops"][1]["series"][0]["data"]] == me["desvio"] and len(tm["ops"]) == 3 and tm["ops"][2]["series"][0]["data"] == me["somado"] and abs(me["somado"][-1] - sum(me["desvio"])) < 0.01, tm)
    ok("nas dicas, nome do banco com marcação entra como texto", not (dx := dicas(g, gm)), dx)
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
    return vitrine and ["atraso", True, True] in cs and [x[0] for x in cs if x[1]] == ["atraso", "meta"]


def dicas(g, gm) -> list[str]:
    """As dicas que escrevem HTML, com nome malicioso em todo item, mês e título. Devolve as que deixam a marcação passar."""
    mau = "<img src=x onerror=alert(1)>"

    def suja(o):
        return {k: (v if k in ("formato", "frases", "textos", "contra") else suja(v)) for k, v in o.items()} if isinstance(o, dict) else [suja(x) for x in o] if isinstance(o, list) else mau if isinstance(o, str) else o
    ruim = copy.deepcopy(g)
    for k, m in ruim["modelos"].items():
        m["dados"] = suja(copy.deepcopy((gm if k == "meta" else g)["modelos"][k]["dados"]))
    casos = {"json": {"galeria": ruim, "cores": G.cores()}}
    fim = """const r = []; let n = 0; for (const h of ['executivo', 'atraso', 'fila', 'variacao', 'meta', 'safra', 'corrida']) { feitos = []; location.hash = '#' + h; ouve.hashchange(); const M = '<img src=x onerror=alert(1)>';
      for (const g of feitos) for (const o of [g.op, ...g.mais]) { const f = o.tooltip && o.tooltip.formatter; if (!f) continue; n++; const t = f({ name: M, dataIndex: 1, marker: '', value: [0, 0, 1] }); if (t.includes('<img') || !t.includes('&#60;img')) r.push(h + ': ' + t); } }
      if (n < 5) r.push('só ' + n + ' dicas conferidas'); console.log(JSON.stringify(r));"""
    js = f"const casos = {json.dumps(casos, ensure_ascii=False)};\n{TELA}\n{(G.WEB / 'galeria.js').read_text(encoding='utf-8')}\n{fim}"
    r = subprocess.run([shutil.which("node"), "-"], input=js, capture_output=True, text=True, encoding="utf-8")
    return json.loads(r.stdout) if r.returncode == 0 else [r.stderr[-400:]]


def tela_meta(g) -> dict:
    """Abre o modelo da meta no segundo exemplo."""
    casos = {"json": {"galeria": g, "cores": G.cores()}}
    fim = "feitos = []; location.hash = '#meta'; ouve.hashchange(); console.log(JSON.stringify({ texto: fixos.tela.textContent, ops: feitos.map((g) => g.op) }));"
    js = f"const casos = {json.dumps(casos, ensure_ascii=False)};\n{TELA}\n{(G.WEB / 'galeria.js').read_text(encoding='utf-8')}\n{fim}"
    r = subprocess.run([shutil.which("node"), "-"], input=js, capture_output=True, text=True, encoding="utf-8")
    return json.loads(r.stdout) if r.returncode == 0 else {"texto": r.stderr[-400:], "ops": []}


if __name__ == "__main__":
    sys.exit(rodar())

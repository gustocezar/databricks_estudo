"""O JS do painel HTML numa tela de mentira: nome que vem do banco é texto, e o tempo vai do mais antigo para o mais novo. Sem rede.

Roda dentro de `painel_html.py testar`. Sem node, a parte da tela fica de fora (no CI, isso reprova).
"""
from __future__ import annotations

import copy
import json
import os
import shutil
import subprocess

import painel_html as P

MAU = "<img src=x onerror=alert(1)>"
TELA = r"""
class E { constructor() { this.f = []; this.a = {}; this.ouve = {}; this.h = ''; this.t = ''; this.style = {}; this.dataset = {}; this.clientWidth = 600; }
  setAttribute(k, v) { this.a[k] = v; } appendChild(x) { this.f.push(x); return x; } replaceChildren(...x) { this.f = x; } addEventListener(k, f) { this.ouve[k] = f; } getBoundingClientRect() { return { left: 0, top: 0, width: 600, height: 260 }; }
  set innerHTML(v) { this.h = v; htmls.push(v); } get innerHTML() { return this.h; } set textContent(v) { this.t = String(v); } get textContent() { return this.t; } }
const htmls = [], dicaDe = new E(), caixas = Object.keys(casos.spec.widgets).map((k) => { const b = new E(), g = new E(), l = new E(); b.dataset = { widget: k, modo: casos.modo }; b.g = g; b.querySelector = (s) => (s === '.grafico' ? g : l); return b; });
const document = { documentElement: { dataset: {} }, getElementById: (k) => ({ textContent: JSON.stringify(casos[k]) }), createElementNS: () => new E(), createElement: () => new E(), querySelector: (s) => (s === '.dica' ? dicaDe : new E()), querySelectorAll: (s) => (s === '[data-widget]' ? caixas : []) };
const matchMedia = () => ({ matches: false, addEventListener() {} }), addEventListener = () => {}, location = { hash: '' }, innerWidth = 1200, innerHeight = 800;
"""
FIM = r"""
const tudo = (e, o = []) => { o.push(e); e.f.forEach((x) => tudo(x, o)); return o; };
const textos = caixas.map((b) => tudo(b.g).map((e) => e.t).filter(Boolean)); for (const b of caixas) for (const e of tudo(b.g)) if (e.ouve.mousemove) e.ouve.mousemove({ clientX: 300, clientY: 10 });
console.log(JSON.stringify({ htmls, textos }));
"""


def tela(widgets: list[dict], dados: dict, modo="grafico") -> dict:
    casos = {"spec": {"widgets": {f"w{k}": w for k, w in enumerate(widgets)}}, "dados": dados, "paleta": {"claro": ["#000000"] * 8, "escuro": ["#000000"] * 8}, "modo": modo}
    r = subprocess.run([shutil.which("node"), "-"], input=f"const casos = {json.dumps(casos, ensure_ascii=False)};\n{TELA}\n{P.JS}\n{FIM}", capture_output=True, text=True, encoding="utf-8")
    return json.loads(r.stdout) if r.returncode == 0 else {"htmls": [MAU], "textos": [[r.stderr[-300:]]]}


def casos(spec: dict, dados: dict) -> list[tuple[str, bool]]:
    fic, out = P.fichas(), []
    kpi = next(w for _, w in P.widgets(spec) if w["tipo"] == "kpi" and w.get("comparacao") == "anterior")
    inv = copy.deepcopy(dados)
    for ds in inv["datasets"].values():
        ds["linhas"].reverse()
    a, b = dados["datasets"][kpi["dataset"]], inv["datasets"][kpi["dataset"]]
    out.append(("ORDER BY do mais novo para o mais antigo dá o mesmo cartão", P.valor_kpi(kpi, b) == P.valor_kpi(kpi, a) == (a["linhas"][-1][1], a["linhas"][-2][1])))
    vazio = {"colunas": ["mes", "v"], "linhas": [["2026-03", None], ["2026-02", 2], ["2026-01", 1]]}
    out.append(("o aviso do cartão olha o mês mais novo, não a última linha", P.aviso_kpi({"coluna": "v"}, vazio) == "A última linha veio sem valor." and P.valor_kpi({"coluna": "v"}, vazio)[0] is None))
    out.append(("sem período, a ordem do SQL fica", [l["c"] for l in P.no_tempo([{"c": "b", "v": 2026.5}, {"c": "a", "v": 3}])] == ["b", "a"]))
    pilha = {"titulo": "t", "descricao": "d", "datasets": {"d": {"fonte": "f", "sql": "SELECT 1"}}, "paginas": [{"nome": "p", "widgets": [{"tipo": "barra", "titulo": "t", "dataset": "d", "x": "mes", "y": "ticket_medio_pendencia", "serie": "produto", "empilhada": True, "formato": "moeda"}]}]}
    cods = lambda s: [x["codigo"] for x in P.checar(s)]      # noqa: E731
    solta = copy.deepcopy(pilha)
    solta["paginas"][0]["widgets"][0]["empilhada"] = False
    saldo = copy.deepcopy(pilha)
    saldo["paginas"][0]["widgets"][0]["y"] = "saldo_em_aberto"
    out.append(("H05 pilha de média, que não se soma; lado a lado e saldo passam", "H05" in cods(pilha) and "H05" not in cods(solta) + cods(saldo)))
    out.append(("só se soma o que a ficha diz, e sem ficha só o declarado", P.soma_itens({}, "saldo_em_aberto", fic) and not P.soma_itens({}, "ticket_medio_pendencia", fic, True) and not P.soma_itens({"kpi": "saldo_em_aberto"}, "clientes_com_pendencia", fic) and not P.soma_itens({}, "coluna_x", fic) and P.soma_itens({}, "coluna_x", fic, True)))
    if not shutil.which("node"):
        return out + ([("node existe no CI", False)] if os.environ.get("CI") else [])
    ds = {"datasets": {"d": {"colunas": ["mes", MAU, "v"], "linhas": [["2026-03", MAU, 3], ["2026-02", MAU, 2], ["2026-01", "ok", 1]]}}}
    ws = [{"tipo": "tabela", "dataset": "d", "colunas": [{"coluna": MAU, "rotulo": MAU}, {"coluna": "v"}]}, {"tipo": "barra", "dataset": "d", "x": "mes", "y": "v", "serie": MAU}, {"tipo": "linha", "dataset": "d", "x": "mes", "y": "v", "serie": MAU}, {"tipo": "barra_h", "dataset": "d", "categoria": MAU, "y": "v", "rotulo": MAU}]
    for modo in ("grafico", "tabela"):
        t = tela(ws, ds, modo)
        out.append((f"nome do banco com marcação entra como texto, na tela de {modo}", sum("&#60;img" in h for h in t["htmls"]) >= 4 and not any("<img" in h for h in t["htmls"])))
    meses = [x for x in tela(ws, ds)["textos"][2] if x.startswith("2026")]
    out.append(("o gráfico vai do mês mais antigo ao mais novo", meses == ["2026-01", "2026-02", "2026-03"]))
    return out

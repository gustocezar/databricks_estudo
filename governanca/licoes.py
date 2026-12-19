#!/usr/bin/env python3
"""Histórico de erros: acha o que já deu errado, o que já foi tentado e o que impede de acontecer de novo (P55).

A lição (docs/03_LICOES_APRENDIDAS.md) diz o que aconteceu e a regra que fica. Para o erro que voltou ou custou caro,
`governanca/licoes/casos.yml` guarda o duplo diamante:

  descobrir     o sintoma e os sinais para achar o caso (mensagem de erro, sintoma em palavras)
  definir       a causa e a prova dela
  desenvolver   o que foi tentado, o resultado e por que foi descartado
  entregar      a solução e a trava: `teste` ou `portao` num arquivo, ou só `leitura` (depende de lembrar)

  python3 governanca/licoes.py buscar "<mensagem de erro ou sintoma>"   antes de tentar um conserto; `-` lê da entrada
  python3 governanca/licoes.py gerar     escreve governanca/licoes/HISTORICO.md
  python3 governanca/licoes.py checar    reprova caso incompleto, trava que sumiu e lição nova sem trava (CI)
  python3 governanca/licoes.py testar    casos sem rede, com a busca medida contra sintomas reais (CI)

Um erro é reincidente quando o caso tem mais de uma lição ou alguma data em `voltou_em`. Ele não fecha só com leitura:
precisa de teste ou portão, ou de `pendente` com o que falta e quem decide. A busca compara palavras; não entende
sinônimo, então tente também a mensagem de erro exata. Sem rede e sem cota.
"""
import math
import pathlib
import re
import sys
import unicodedata

import yaml

RAIZ = pathlib.Path(__file__).resolve().parent.parent
LICOES = "docs/03_LICOES_APRENDIDAS.md"
CASOS = "governanca/licoes/casos.yml"
SAIDA = "governanca/licoes/HISTORICO.md"
EXIGE_DESDE = 161          # lição com este número ou maior precisa estar em `casos` ou em `simples`
TRAVAS = ("teste", "portao", "leitura")
MINIMO = 0.30              # parte do peso da pergunta que precisa aparecer no registro
COMUNS = set("a o e de do da dos das em no na nos nas um uma com sem por para que se ao as os mais nao foi ser esta como "
             "erro falha the of to in is error failed not and or for".split())


def ler(raiz=RAIZ):
    texto = (raiz / LICOES).read_text(encoding="utf-8")
    licoes = {k: " ".join(v.split()) for k, v in
              re.findall(r"^- \*\*(L\d+)\*\*(.*?)(?=^- \*\*L\d+\*\*|^#|\Z)", texto, re.S | re.M)}
    return licoes, yaml.safe_load((raiz / CASOS).read_text(encoding="utf-8"))


def voltas(caso):
    return len(caso.get("licoes") or []) - 1 + len(caso.get("voltou_em") or [])


def _trava(onde, trava, raiz):
    if not isinstance(trava, dict) or trava.get("tipo") not in TRAVAS:
        return [f"{onde}: a trava precisa de tipo {', '.join(TRAVAS)}"]
    if trava["tipo"] == "leitura":
        return []
    arq = raiz / (trava.get("arquivo") or "?")
    if not arq.is_file():
        return [f"{onde}: a trava aponta para um arquivo que não existe ({trava.get('arquivo')})"]
    if not trava.get("trecho") or trava["trecho"] not in arq.read_text(encoding="utf-8"):
        return [f"{onde}: a trava sumiu de {trava['arquivo']} (trecho não achado)"]
    return []


def erros(licoes, dados, raiz=RAIZ):
    out, vistos = [], {}
    for c in dados.get("casos") or []:
        i = c.get("id") or "(sem id)"
        for fase, campos in (("descobrir", ("sintoma", "sinais")), ("definir", ("causa", "prova")), ("entregar", ("solucao", "trava"))):
            out += [f"{i}: falta {fase}.{k}" for k in campos if not (c.get(fase) or {}).get(k)]
        if not c.get("titulo") or not c.get("licoes"):
            out.append(f"{i}: falta o título ou as lições")
        for lic in c.get("licoes") or []:
            if lic not in licoes:
                out.append(f"{i}: a lição {lic} não existe")
            if lic in vistos:
                out.append(f"{i}: a lição {lic} já está em {vistos[lic]}")
            vistos[lic] = i
        tent = c.get("desenvolver") or []
        out += [f"{i}: tentativa sem o que se tentou, o resultado ou o motivo do descarte" for t in tent
                if not all(t.get(k) for k in ("tentou", "resultado", "descartada"))]
        trava = (c.get("entregar") or {}).get("trava")
        if trava:
            out += _trava(i, trava, raiz)
        if voltas(c) > 0 and not tent:
            out.append(f"{i}: erro que voltou precisa dizer o que já foi tentado e descartado")
        if voltas(c) > 0 and (trava or {}).get("tipo") == "leitura" and not (c.get("entregar") or {}).get("pendente"):
            out.append(f"{i}: erro que voltou não fecha só com leitura: ponha teste ou portão, ou diga em pendente o que falta")
    for lic, s in (dados.get("simples") or {}).items():
        if lic not in licoes:
            out.append(f"simples: a lição {lic} não existe")
        if lic in vistos:
            out.append(f"simples: a lição {lic} já está em {vistos[lic]}")
        vistos[lic] = "simples"
        out += _trava(lic, (s or {}).get("trava"), raiz)
        parecidas = (s or {}).get("parecidas")
        if not isinstance(parecidas, list):
            out.append(f"{lic}: falta parecidas, com o que a busca achou ([] se nada)")
        else:
            out += [f"{lic}: a parecida {p} não existe" for p in parecidas if p not in licoes]
    out += [f"{lic}: lição nova sem registro em {CASOS} (rode buscar e anote a trava)" for lic in licoes
            if int(lic[1:]) >= EXIGE_DESDE and lic not in vistos]
    return out


def palavras(t):
    t = unicodedata.normalize("NFKD", t.lower()).encode("ascii", "ignore").decode()
    inteiras = re.findall(r"[a-z0-9_]{2,}", t)      # CERTIFICATE_VERIFY_FAILED vale inteiro e em partes
    partes = [x for p in inteiras if "_" in p for x in p.split("_") if len(x) > 1]
    return {p[:-1] if len(p) > 4 and p.endswith("s") else p for p in inteiras + partes if p not in COMUNS}


def buscar(pergunta, licoes, dados):
    """[(nota, tipo, id)] do mais parecido ao menos. Sinal do caso dentro da pergunta, ou o contrário, vale o máximo."""
    docs = {("caso", c["id"]): " ".join([c["titulo"], c["descobrir"]["sintoma"], *c["descobrir"]["sinais"], c["definir"]["causa"],
                                          *(licoes.get(x, "") for x in c["licoes"])]) for c in dados.get("casos") or []}
    em_caso = {x for c in dados.get("casos") or [] for x in c["licoes"]}
    docs.update({("licao", k): v for k, v in licoes.items() if k not in em_caso})
    pal = {k: palavras(v) for k, v in docs.items()}
    raras = {p: math.log((1 + len(docs)) / (1 + sum(p in s for s in pal.values()))) for p in palavras(pergunta)}
    total = sum(raras.values()) or 1
    plano = " ".join(pergunta.lower().split())
    out = []
    for chave, s in pal.items():
        achadas = [p for p in raras if p in s]
        nota = sum(raras[p] for p in achadas) / total if len(achadas) >= min(2, len(raras)) else 0
        if chave[0] == "caso":
            c = next(x for x in dados["casos"] if x["id"] == chave[1])
            # só sinal com 2 palavras ou mais: "deleted" sozinho casaria com qualquer deploy
            if any(len(x.split()) > 1 and x.lower() in plano for x in c["descobrir"]["sinais"]):
                nota = 1.0
        if nota >= MINIMO:
            out.append((round(nota, 2), *chave))
    return sorted(out, key=lambda x: (-x[0], x[1], x[2]))[:5]


def mostrar(achados, licoes, dados):
    if not achados:
        return "Nada parecido no histórico. Tente a mensagem de erro exata; se for novo mesmo, registre a lição no fim."
    out = []
    for nota, tipo, i in achados:
        if tipo == "licao":
            out.append(f"[{nota:.0%}] {i} · {licoes[i][:420]}{'…' if len(licoes[i]) > 420 else ''}")
            continue
        c = next(x for x in dados["casos"] if x["id"] == i)
        e = c["entregar"]
        out.append("\n".join([f"[{nota:.0%}] {c['titulo']} ({', '.join(c['licoes'])}; voltou {voltas(c)} vez(es))",
                              f"  causa: {c['definir']['causa']}",
                              *(f"  NÃO repita: {t['tentou']} → {t['resultado']}; {t['descartada']}" for t in c.get("desenvolver") or []),
                              f"  faça: {e['solucao']}",
                              f"  trava: {e['trava']['tipo']} em {e['trava']['arquivo']}" + (f"; falta: {e['pendente']}" if e.get("pendente") else "")]))
    return "\n\n".join(out)


def historico(licoes, dados):
    casos = sorted(dados["casos"], key=lambda c: (-voltas(c), c["id"]))
    so_leitura = [c for c in casos if c["entregar"]["trava"]["tipo"] == "leitura"]
    out = ["# Histórico dos erros que voltaram", "",
           "> Gerado por `governanca/licoes.py gerar` a partir de `casos.yml`. Não edite à mão.", "",
           f"São {len(casos)} casos, que reúnem {sum(len(c['licoes']) for c in casos)} das {len(licoes)} lições e "
           f"{sum(map(voltas, casos))} repetições. {len(casos) - len(so_leitura)} têm teste ou portão; "
           f"{len(so_leitura)} ainda depende{'m' if len(so_leitura) != 1 else ''} de alguém lembrar.", "",
           "Antes de tentar um conserto, procure aqui:", "", "```bash", 'python3 governanca/licoes.py buscar "<mensagem de erro ou sintoma>"', "```", "",
           "| Caso | Voltou | Lições | O que impede de novo |", "|---|---:|---|---|"]
    for c in casos:
        t = c["entregar"]["trava"]
        out.append(f"| [{c['titulo']}](#{c['id']}) | {voltas(c)} | {', '.join(c['licoes'])} | "
                   + (f"só leitura; falta {c['entregar']['pendente']}" if t["tipo"] == "leitura"
                      else f"{'portão' if t['tipo'] == 'portao' else 'teste'} em `{t['arquivo']}`") + " |")
    for c in casos:
        out += ["", f'<a id="{c["id"]}"></a>', "", f"## {c['titulo']}", "",
                f"- **Descobrir:** {c['descobrir']['sintoma']}.", f"- **Definir:** {c['definir']['causa']}. Prova: {c['definir']['prova']}.",
                "- **Desenvolver**, o que já foi tentado e não serve:",
                *(f"  - {t['tentou']}: {t['resultado']}. Descartada: {t['descartada']}." for t in c.get("desenvolver") or []),
                f"- **Entregar:** {c['entregar']['solucao']}."]
        out += [f"- **Também voltou em:** {'; '.join(c['voltou_em'])}."] if c.get("voltou_em") else []
    return "\n".join(out) + "\n"


def cmd_checar(raiz=RAIZ):
    licoes, dados = ler(raiz)
    e = erros(licoes, dados, raiz)
    arq = raiz / SAIDA
    if not e and (not arq.is_file() or arq.read_text(encoding="utf-8") != historico(licoes, dados)):
        e = [f"{SAIDA} está velho: rode python3 governanca/licoes.py gerar"]
    for x in e:
        print("FALHA", x)
    print(f"{len(dados['casos'])} casos, {len(licoes)} lições, {len(e)} falha(s)")
    return 1 if e else 0


# sintoma como alguém escreveria -> o que a busca precisa trazer em primeiro lugar
SINTOMAS = [
    ("Error: error listing files (legacy names): list files timed out after 1m0s", "envio-do-bundle"),
    ("o loop noturno parou no preflight por mudanças sem commit", "loop-noturno-nao-roda"),
    ("warehouse recusa a consulta, cota esgotada", "cota-esgotada"),
    ("o app está RUNNING mas a API volta 503", "app-no-ar-sem-banco"),
    ("a view com usage_metadata parou de responder", "struct-do-billing"),
    ("os testes passam verdes mas a trava não barra", "verificacao-que-aprova-sem-provar"),
    ("falhou no INSERT depois do DELETE e o dia ficou sem foto", "gravacao-pela-metade"),
    ("a soma por regional não fecha com o saldo total da metric view", "ultimo-dia-de-cada-corte"),
    ("coalesce de decimais corta casas", "L157"),
    ("gráfico do AppKit mostra zero no dia ausente", "L159"),
    ("cancelar a consulta não para no warehouse", "L156"),
    ("certificate verify failed", "L50"),
    ("cannot update resources.apps.app: failed to reach SUCCEEDED, got FAILED", "envio-do-bundle"),
    ("o mac dormiu e a tarefa agendada não rodou", "loop-noturno-nao-roda"),
    ("depois de recriar a view sumiram as tags", "L31"),
]


def cmd_testar():
    import contextlib
    import copy
    import io
    import tempfile
    falhas = 0

    def caso(nome, ok):
        nonlocal falhas
        falhas += not ok
        print(("ok    " if ok else "FALHA ") + nome)

    licoes, dados = ler()
    for pergunta, quer in SINTOMAS:
        r = buscar(pergunta, licoes, dados)
        caso(f"busca: \"{pergunta[:60]}\" traz {quer}", bool(r) and r[0][2] == quer)
    caso("busca: assunto de fora não traz nada", not buscar("receita de bolo de cenoura com cobertura", licoes, dados))
    txt = mostrar(buscar("list files timed out", licoes, dados), licoes, dados)
    caso("a resposta diz o que não repetir, antes do que fazer", 0 < txt.find("NÃO repita") < txt.find("faça:"))

    with tempfile.TemporaryDirectory() as tmp:
        raiz = pathlib.Path(tmp)
        (raiz / "t.py").write_text("trava aqui", encoding="utf-8")
        lic = {"L01": "a", "L02": "b", "L03": "c"}
        bom = {"casos": [{"id": "x", "titulo": "X", "licoes": ["L01", "L02"], "descobrir": {"sintoma": "s", "sinais": ["s"]},
                          "definir": {"causa": "c", "prova": "p"}, "desenvolver": [{"tentou": "a", "resultado": "b", "descartada": "c"}],
                          "entregar": {"solucao": "s", "trava": {"tipo": "teste", "arquivo": "t.py", "trecho": "trava aqui"}}}], "simples": {}}

        def com(muda, licoes_=lic):
            d = copy.deepcopy(bom)
            muda(d["casos"][0], d)
            return erros(licoes_, d, raiz)
        leitura = {"tipo": "leitura", "arquivo": "t.py"}
        caso("caso completo passa", not com(lambda c, d: None))
        caso("campo do diamante vazio reprova", com(lambda c, d: c["definir"].update(causa="")))
        caso("lição que não existe reprova", com(lambda c, d: c.update(licoes=["L01", "L99"])))
        caso("trava que sumiu do arquivo reprova", com(lambda c, d: c["entregar"]["trava"].update(trecho="outra")))
        caso("trava em arquivo que não existe reprova", com(lambda c, d: c["entregar"]["trava"].update(arquivo="nada.py")))
        caso("trava de tipo desconhecido reprova", com(lambda c, d: c["entregar"]["trava"].update(tipo="fe")))
        caso("erro que voltou sem tentativa reprova", com(lambda c, d: c.update(desenvolver=[])))
        caso("tentativa sem o motivo do descarte reprova", com(lambda c, d: c["desenvolver"][0].update(descartada="")))
        caso("erro que voltou só com leitura reprova", com(lambda c, d: c["entregar"].update(trava=leitura)))
        caso("com o que falta em pendente, passa", not com(lambda c, d: c["entregar"].update(trava=leitura, pendente="D-1")))
        caso("data em voltou_em também conta como volta",
             com(lambda c, d: (c.update(licoes=["L01"], voltou_em=["hoje"]), c["entregar"].update(trava=leitura))))
        caso("erro que não voltou aceita leitura", not com(lambda c, d: (c.update(licoes=["L01"]), c["entregar"].update(trava=leitura))))
        novas = {**lic, f"L{EXIGE_DESDE}": "n"}
        caso("lição nova sem registro reprova", com(lambda c, d: None, novas))
        boa = {"parecidas": ["L03"], "trava": {"tipo": "teste", "arquivo": "t.py", "trecho": "trava aqui"}}
        caso("lição nova com trava e parecidas passa", not com(lambda c, d: d.update(simples={f"L{EXIGE_DESDE}": boa}), novas))
        caso("lição nova sem dizer o que a busca achou reprova",
             com(lambda c, d: d.update(simples={f"L{EXIGE_DESDE}": {"trava": boa["trava"]}}), novas))

        # o comando, pelo código de saída (L151)
        for p in (LICOES, CASOS, SAIDA):
            (raiz / p).parent.mkdir(parents=True, exist_ok=True)
        (raiz / LICOES).write_text("# L\n\n- **L01** a\n- **L02** b\n", encoding="utf-8")

        def sai(d, velho=False):
            (raiz / CASOS).write_text(yaml.safe_dump(d, allow_unicode=True), encoding="utf-8")
            (raiz / SAIDA).write_text("velho" if velho else historico(ler(raiz)[0], d), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                return cmd_checar(raiz)
        ruim = copy.deepcopy(bom)
        ruim["casos"][0]["entregar"]["trava"]["trecho"] = "outra"
        caso("checar sai com 0 no bom", sai(bom) == 0)
        caso("checar sai com 1 na trava que sumiu", sai(ruim) == 1)
        caso("checar sai com 1 no HISTORICO.md velho", sai(bom, velho=True) == 1)
    print(f"{falhas} falha(s)")
    return 1 if falhas else 0


def main(argv):
    if argv[:1] == ["buscar"] and len(argv) > 1:
        pergunta = sys.stdin.read() if argv[1:] == ["-"] else " ".join(argv[1:])
        licoes, dados = ler()
        print(mostrar(buscar(pergunta, licoes, dados), licoes, dados))
        return 0
    if argv == ["gerar"]:
        (RAIZ / SAIDA).write_text(historico(*ler()), encoding="utf-8")
        print(f"{SAIDA} gerado")
        return 0
    if argv == ["checar"]:
        return cmd_checar()
    if argv == ["testar"]:
        return cmd_testar()
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

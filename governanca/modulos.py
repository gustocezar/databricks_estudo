"""Aplicar o framework por módulos, depois de um assessment (P50).

O spec aplicar-base-bruta foi dividido em módulos (`specs/aplicar-base-bruta/modulos.yml`). Este script:

    python3 governanca/modulos.py checar                         # o catálogo cobre cada tarefa do modelo uma vez, sem ciclo
    python3 governanca/modulos.py avaliar   --pasta specs/<apelido> [--so-nucleo]
    python3 governanca/modulos.py planejar  --pasta specs/<apelido> (--modulos a,b | --recomendados | --todos)
                                            [--gravar-tarefas] [--sobrescrever]
    python3 governanca/modulos.py testar                         # sem rede

`avaliar` não usa rede nem cota: lê as evidências que o núcleo e as outras etapas gravaram na pasta da base
(descoberta, linhagem, assessment do que já existe, cenário, catálogos de regras, modelo de dados, auditoria, Genie,
sustentação) e o progresso de `TAREFAS.md`. Para cada módulo, dá um estado, a evidência e a recomendação. Grava
`MODULOS.md` e `modulos.json`. Com `--so-nucleo`, ignora tudo o que veio depois do núcleo: é o assessment como seria
no começo, para provar o que ele teria recomendado.

Estados: `feito` (as tarefas do módulo estão [x]; numa escolha de trilha, basta uma trilha inteira);
`em_andamento` (parte das tarefas [x]; o detalhe diz quais faltam); `existente` (um modelo que já existe a partir da base atende);
`existente_parcial` (existe, com falta listada); `aplicar` (a base precisa, pela evidência); `opcional` (nada na
evidência pede, mas o módulo vale); `nao_avaliado` (falta a evidência; o detalhe diz que comando a grava).

`planejar` junta os módulos escolhidos, o núcleo e o antes × depois, resolve as dependências (um módulo feito ou
atendido pelo que já existe satisfaz a dependência sem ser refeito) e grava `PLANO.md` e `plano.json`. Com
`--gravar-tarefas`, grava `TAREFAS.md` só com as tarefas do plano, a partir do `TAREFAS.md` da base (o progresso fica)
ou do modelo; só tira uma tarefa já [x] com `--sobrescrever`.
"""
import datetime as dt
import json
import pathlib
import re
import sys

import yaml

RAIZ = pathlib.Path(__file__).resolve().parents[1]
CATALOGO = RAIZ / "specs" / "aplicar-base-bruta" / "modulos.yml"
MODELO_TAREFAS = RAIZ / "specs" / "aplicar-base-bruta" / "modelos" / "TAREFAS.md"
FRAMEWORK = RAIZ / "docs" / "04_FRAMEWORK.md"
TAREFA = re.compile(r"^- \[(?P<x>[ xX])\] \*\*(?P<id>T[0-9]+[A-Z]?\.[0-9]+[a-z]?)(?P<resto>[^*]*)\*\*")
ESTADOS = ("feito", "em_andamento", "existente", "existente_parcial", "aplicar", "opcional", "nao_avaliado")
# evidências gravadas depois do núcleo: `--so-nucleo` as ignora
DEPOIS_DO_NUCLEO = ("regras", "modelo_dados.json", "auditoria_metadados.json", "semantica_aplicada.json", "genie",
                    "sustentacao_conferencia.json", "RESILIENCIA.md", "ANTES_DEPOIS.md", "analise_origens.json",
                    "TUNING.md")
# prática da checagem do assessment do que já existe (linhagem_base.py avaliar) → módulo
PRATICA_MODULO = {"P05": "modelo_dados", "P08": "modelo_dados", "P42": "modelo_dados", "P06": "medalhao",
                  "P07": "medalhao", "P13": "governanca", "P14": "governanca", "P15": "governanca", "P16": "governanca"}


def carregar(caminho=CATALOGO):
    return yaml.safe_load(pathlib.Path(caminho).read_text(encoding="utf-8"))["modulos"]


def tarefas_do_modelo(texto=None):
    """[(id, gate ou None, linhas do bloco)] na ordem do modelo; o bloco vai até a próxima tarefa ou título."""
    linhas = (texto if texto is not None else MODELO_TAREFAS.read_text(encoding="utf-8")).splitlines()
    out, atual = [], None
    for ln in linhas:
        m = TAREFA.match(ln)
        if m:
            g = re.search(r"G\d+", m["resto"])
            atual = [m["id"], g.group(0) if g else None, [ln], m["x"].lower() == "x"]
            out.append(atual)
        elif atual and ln.startswith("  "):
            atual[2].append(ln)
        else:
            atual = None
    return out


# ------------------------------------------------------------------------------------------------------------ checar
def checar(mods=None, texto_modelo=None, framework=None):
    mods = mods if mods is not None else carregar()
    erros = []
    ids = [m["id"] for m in mods]
    if len(ids) != len(set(ids)):
        erros.append("módulo repetido")
    do_modelo = [t[0] for t in tarefas_do_modelo(texto_modelo)]
    dono = {}
    for m in mods:
        for t in m["tarefas"]:
            if t in dono:
                erros.append(f"{t} está em {dono[t]} e em {m['id']}")
            dono[t] = m["id"]
            if t not in do_modelo:
                erros.append(f"{m['id']}: {t} não existe no modelo de tarefas")
        for a in m.get("alternativas", []):
            for t in a:
                if t not in m["tarefas"]:
                    erros.append(f"{m['id']}: alternativa com tarefa de fora do módulo ({t})")
        for r in m.get("requer", []):
            if r not in ids:
                erros.append(f"{m['id']}: requer módulo que não existe ({r})")
    fora = [t for t in do_modelo if t not in dono]
    if fora:
        erros.append(f"tarefas do modelo sem módulo: {', '.join(fora)}")
    capac = {c for m in mods for c in m.get("fornece", [])}
    for m in mods:
        for c in m.get("requer_capacidade", []):
            if c not in capac:
                erros.append(f"{m['id']}: capacidade sem fornecedor ({c})")
    pr = set(re.findall(r"^### (P\d{2}) · ", framework if framework is not None else FRAMEWORK.read_text(encoding="utf-8"), re.M))
    for m in mods:
        for p in m.get("praticas", []):
            if p not in pr:
                erros.append(f"{m['id']}: prática que não existe ({p})")
    try:
        ordem(mods, ids)
    except ValueError as e:
        erros.append(str(e))
    if not any(m.get("obrigatorio") and m["id"] == "nucleo" for m in mods):
        erros.append("o núcleo precisa ser obrigatório")
    return erros


def ordem(mods, escolhidos):
    """Ordem de aplicação: dependências antes, empate pela primeira tarefa do módulo no modelo."""
    por = {m["id"]: m for m in mods}
    pos = {t[0]: i for i, t in enumerate(tarefas_do_modelo())}
    fornecedor = {c: m["id"] for m in mods for c in m.get("fornece", [])}
    feitos, saida, visitando = set(), [], set()

    def visita(i):
        if i in feitos:
            return
        if i in visitando:
            raise ValueError(f"ciclo de dependências em {i}")
        visitando.add(i)
        m = por[i]
        deps = list(m.get("requer", [])) + [fornecedor[c] for c in m.get("requer_capacidade", [])
                                            if fornecedor.get(c) in escolhidos]
        for d in sorted((d for d in deps if d in escolhidos), key=lambda d: min(pos.get(t, 999) for t in por[d]["tarefas"])):
            visita(d)
        visitando.discard(i)
        feitos.add(i)
        saida.append(i)

    for i in sorted(escolhidos, key=lambda i: (por[i]["id"] == "antes_depois", min(pos.get(t, 999) for t in por[i]["tarefas"]))):
        visita(i)
    if "antes_depois" in saida:                      # fecha qualquer plano
        saida.remove("antes_depois")
        saida.append("antes_depois")
    return saida


# ----------------------------------------------------------------------------------------------------------- avaliar
def _json(pasta, nome):
    p = pasta / nome
    try:
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None
    except json.JSONDecodeError:
        return None


def evidencias(pasta, so_nucleo=False):
    pasta = pathlib.Path(pasta)

    def ok(nome):
        return not (so_nucleo and any(nome == d or nome.startswith(d + "/") for d in DEPOIS_DO_NUCLEO))

    ev = {"pasta": pasta}
    for nome in ("descoberta.json", "linhagem.json", "assessment.json", "cenario.json", "modelo_dados.json",
                 "auditoria_metadados.json", "semantica_aplicada.json", "genie/avaliacao.json",
                 "sustentacao_conferencia.json", "analise_origens.json"):
        ev[nome] = _json(pasta, nome) if ok(nome) else None
    ev["regras"] = sorted((pasta / "regras").glob("*.yml")) if ok("regras") and (pasta / "regras").exists() else []
    for nome in ("ORIGENS.md", "RESILIENCIA.md", "ANTES_DEPOIS.md", "TUNING.md"):
        ev[nome] = (pasta / nome).exists() and ok(nome)
    ev["tarefas"] = {} if so_nucleo or not (pasta / "TAREFAS.md").exists() else \
        {t[0]: t[3] for t in tarefas_do_modelo((pasta / "TAREFAS.md").read_text(encoding="utf-8"))}
    return ev


def existente(ev):
    """O modelo que já existe a partir da base (P45): fatos e dimensões na linhagem, jobs e espaços Genie."""
    lin = ev.get("linhagem.json") or {}
    nos = [n for n in (lin.get("nos") or {}).values() if n.get("nivel", 0) > 0]
    papeis = {p: sum(1 for n in nos if n.get("papel") == p) for p in ("fato", "dimensao", "ponte", "metric_view")}
    ent = lin.get("entidades") or {}
    return {"fatos": papeis["fato"], "dimensoes": papeis["dimensao"], "metric_views": papeis["metric_view"],
            "jobs": len(ent.get("jobs") or {}) + len(ent.get("pipelines") or {}), "paineis": len(ent.get("paineis") or {}),
            "genie": len(lin.get("genie") or [])}


def _checks_existente(ev, modulo):
    """(ok, total, faltas) das checagens do assessment do existente que medem o módulo."""
    a = ev.get("assessment.json") or {}
    cs = [c for at in a.get("ativos", []) for c in at.get("checagens", []) if PRATICA_MODULO.get(c.get("pratica")) == modulo]
    faltas = sorted({f"{c['item']} ({c['pratica']})" for c in cs if not c.get("ok")})
    return sum(1 for c in cs if c.get("ok")), len(cs), faltas


def progresso(m, tarefas):
    """{feitas, total, falta} do módulo em TAREFAS.md; com alternativas, conta a trilha mais adiantada."""
    if not tarefas or not any(t in tarefas for t in m["tarefas"]):
        return None
    alt = m.get("alternativas") or []
    fixas = [t for t in m["tarefas"] if not any(t in a for a in alt)]
    if alt:
        trilha = max(alt, key=lambda a: (sum(1 for t in a if tarefas.get(t)), -alt.index(a)))
        fixas = fixas + list(trilha)
    feitas = [t for t in fixas if tarefas.get(t)]
    return {"feitas": len(feitas), "total": len(fixas), "falta": [t for t in fixas if not tarefas.get(t)]}


def avaliar(mods, ev):
    ex = existente(ev)
    tem_modelo = ex["fatos"] + ex["dimensoes"] > 0
    desc = ev.get("descoberta.json") or {}
    tabs = desc.get("tabelas", [])
    cols = [c for t in tabs for c in ((t.get("metadados") or {}).get("colunas") or t.get("colunas") or []) if isinstance(c, dict)]
    res = {}
    for m in mods:
        i = m["id"]
        prog = progresso(m, ev["tarefas"])
        r = {"estado": None, "evidencia": [], "recomendacao": ""}
        if prog and not prog["falta"]:
            r.update(estado="feito", evidencia=[f"{prog['feitas']} de {prog['total']} tarefas [x] em TAREFAS.md"])
        elif prog and prog["feitas"]:
            r.update(estado="em_andamento", evidencia=[f"{prog['feitas']} de {prog['total']} tarefas [x]; falta {', '.join(prog['falta'])}"])
        elif i == "nucleo":
            falta = [n for n in ("ORIGENS.md", "descoberta.json", "linhagem.json", "cenario.json") if not ev.get(n)]
            abertas = prog["falta"] if prog else []
            r.update(estado="aplicar" if falta else "em_andamento" if abertas else "feito",
                     evidencia=[f"falta: {', '.join(falta)}" if falta else "ORIGENS, descoberta, linhagem e cenário gravados"]
                     + ([f"tarefas sem [x]: {', '.join(abertas)} (o G0 e o G3 são do dono)"] if abertas and not falta else []))
        elif not tabs and not ev.get("linhagem.json"):
            r.update(estado="nao_avaliado", evidencia=["sem descoberta nem linhagem: rode o núcleo (T0.0b e T1.2)"])
        elif i in ("layout", "regras", "qualidade", "governanca") and not tabs and not (i == "governanca" and tem_modelo):
            r.update(estado="nao_avaliado", evidencia=["sem descoberta dos dados: rode `descobrir_base.py descobrir` (T1.2)"]
                     + (["o existente não mostra regras versionadas (P41): pergunte ao dono"] if i == "regras" and tem_modelo else []))
        elif i == "layout":
            ao = ev.get("analise_origens.json")
            if ao is None:
                largas = [t["tabela"] for t in tabs if t.get("colunas") and len(t["colunas"]) > 32]
                r.update(estado="aplicar" if largas else "opcional",
                         evidencia=[f"{len(largas)} tabela(s) com mais de 32 colunas" if largas else
                                    "nenhuma tabela com mais de 32 colunas; análise física ainda não gravada"])
            else:
                recs = sum(len(t.get("recomendacoes") or []) for t in ao)
                r.update(estado="aplicar" if recs else "opcional", evidencia=[f"análise física: {recs} recomendação(ões)"])
        elif i == "regras":
            inc = sum(len(t.get("incoerencias") or []) for t in tabs)
            nul = sum(sum((t.get("nulos_chave") or {}).values()) for t in tabs)
            orf = sum(1 for x in desc.get("relacoes", []) if x.get("orfaos"))
            sinais = [s for s in (f"{inc} incoerência(s)" if inc else "", f"{nul} chave(s) nula(s)" if nul else "",
                                  f"{orf} relação(ões) com órfãos" if orf else "") if s]
            if ev["regras"]:
                r.update(estado="existente_parcial" if not ev["tarefas"] else "aplicar",
                         evidencia=[f"{len(ev['regras'])} catálogo(s) de regras na pasta"] + sinais)
            else:
                r.update(estado="aplicar" if sinais else "opcional",
                         evidencia=(sinais or ["a descoberta não achou defeito de estrutura (incoerência, chave nula, órfão); regra de negócio "
                                             "(prazo, faixa, valor permitido) ela não vê: pergunte ao dono antes de deixar de fora"]) + (["o existente não mostra regras versionadas (P41): pergunte ao dono"] if tem_modelo else []))
        elif i == "qualidade":
            r.update(estado="aplicar" if res.get("regras", {}).get("estado") in ("aplicar", "feito", "existente_parcial") else "opcional",
                     evidencia=["mede as regras a cada execução; segue o módulo de regras"])
        elif i == "medalhao":
            if tem_modelo:
                ok, tot, faltas = _checks_existente(ev, "medalhao")
                r.update(estado="existente" if not faltas else "existente_parcial",
                         evidencia=[f"já existem {ex['fatos']} fato(s) e {ex['dimensoes']} dimensão(ões) a partir da base"]
                         + ([f"assessment: {ok} de {tot} checagens"] if tot else []) + faltas[:3])
                if not ex["jobs"]:
                    # N59: fato e dimensão existem, mas nada prova que alguém os atualiza; a carga não conta como atendida
                    r["sem_prova"] = ["carga"]
                    r["evidencia"].append("nenhum job ou pipeline atualiza o dado: a carga precisa de confirmação")
            else:
                r.update(estado="aplicar", evidencia=["nenhum fato nem dimensão a partir da base: não há camada de consumo"])
        elif i in ("governanca", "modelo_dados"):
            if tem_modelo:
                ok, tot, faltas = _checks_existente(ev, i)
                if tot:
                    r.update(estado="existente" if not faltas else "existente_parcial",
                             evidencia=[f"assessment do existente: {ok} de {tot} checagens"] + faltas[:3])
                else:
                    r.update(estado="nao_avaliado", evidencia=["há modelo existente sem assessment: rode `linhagem_base.py avaliar` (opção A, D-007)"])
            elif i == "governanca":
                descritas = sum(1 for c in cols if c.get("descricao"))
                pes = sum(1 for c in cols if c.get("pessoal"))
                r.update(estado="aplicar" if descritas < len(cols) or pes else "opcional",
                         evidencia=[f"{descritas} de {len(cols)} colunas descritas na origem; {pes} com dado pessoal"])
            else:
                pk = sum(1 for t in tabs if (t.get("metadados") or {}).get("pk"))
                r.update(estado="aplicar", evidencia=[f"{pk} de {len(tabs)} bases com chave declarada; o modelo novo precisa de chave provada"])
        elif i == "semantica":
            r.update(estado="existente_parcial" if ex["metric_views"] else "aplicar",
                     evidencia=[f"{ex['metric_views']} metric view(s) já existem a partir da base" if ex["metric_views"]
                                else "nenhuma metric view nem ontologia a partir da base"])
        elif i == "genie":
            r.update(estado="existente_parcial" if ex["genie"] else "opcional",
                     evidencia=[f"{ex['genie']} espaço(s) Genie já usam a base; avalie com gabarito (P24)" if ex["genie"]
                                else "nenhum espaço Genie usa a base"])
        elif i == "paineis":
            r.update(estado="existente_parcial" if ex["paineis"] else "opcional",
                     evidencia=[f"{ex['paineis']} painel(éis) já leem a base; valide nos 3 portões (P46)" if ex["paineis"]
                                else "nenhum painel lê a base"])
        elif i == "operacao":
            r.update(estado="aplicar", evidencia=["resiliência, tags de custo e conformidade valem para todo produto que entra em produção"])
        elif i == "sustentacao":
            r.update(estado="existente_parcial" if ex["jobs"] else "aplicar",
                     evidencia=[f"{ex['jobs']} job(s) ou pipeline(s) já escrevem a partir da base; sem SLA medido pelo framework (P40)"
                                if ex["jobs"] else "nenhum job atualiza o dado; vem junto com o medalhão"])
        elif i == "antes_depois":
            r.update(estado="aplicar", evidencia=["fecha qualquer plano (E9)"])
        r["recomendacao"] = {"feito": "nada a fazer", "em_andamento": "terminar as tarefas que faltam", "existente": "reaproveitar o que existe",
                             "existente_parcial": "aplicar sobre o que existe, só o que falta",
                             "aplicar": "aplicar", "opcional": "opcional: escolha do dono",
                             "nao_avaliado": "gravar a evidência e avaliar de novo"}[r["estado"]]
        res[i] = r
    return res


def doc_avaliacao(mods, res, ev, so_nucleo, nome):
    ex = existente(ev)
    md = [f"# Assessment por módulo · {nome}", "",
          f"> Gerado por `governanca/modulos.py avaliar{' --so-nucleo' if so_nucleo else ''}` em {dt.date.today().isoformat()} "
          "(P50), sem rede: só as evidências da pasta e o progresso de TAREFAS.md. Não edite: rode de novo.", "",
          f"O que já existe a partir da base: {ex['fatos']} fato(s), {ex['dimensoes']} dimensão(ões), "
          f"{ex['metric_views']} metric view(s), {ex['jobs']} job(s) ou pipeline(s), {ex['paineis']} painel(éis) e "
          f"{ex['genie']} espaço(s) Genie.", "",
          "| Módulo | Estado | Evidência | Recomendação |", "|---|---|---|---|"]
    for m in mods:
        r = res[m["id"]]
        md.append(f"| {m['nome']} (`{m['id']}`) | {r['estado']} | {'; '.join(r['evidencia'])} | {r['recomendacao']} |")
    rec = [m["id"] for m in mods if res[m["id"]]["estado"] in ("aplicar", "existente_parcial", "em_andamento")]
    md += ["", f"**Recomendados:** {', '.join(rec) or 'nenhum'}. Para planejar só eles:", "",
           f"    python3 governanca/modulos.py planejar --pasta {_rel(ev['pasta'])} --recomendados", "",
           "Ou escolha os módulos (`--modulos regras,qualidade`) ou todos (`--todos`). O núcleo e o antes × depois "
           "entram sempre, e as dependências entram sozinhas, a não ser que já estejam feitas ou atendidas pelo que existe.", ""]
    return "\n".join(md)


def _rel(p):
    p = pathlib.Path(p).resolve()
    return p.relative_to(RAIZ).as_posix() if RAIZ in p.parents else str(p)


# ---------------------------------------------------------------------------------------------------------- planejar
def planejar(mods, res, escolha):
    """escolha: lista de ids, 'todos' ou 'recomendados'. Devolve {ordem, motivo, satisfeito}."""
    por = {m["id"]: m for m in mods}
    if escolha == "todos":
        alvo = [m["id"] for m in mods]
    elif escolha == "recomendados":
        alvo = [m["id"] for m in mods if res[m["id"]]["estado"] in ("aplicar", "existente_parcial", "em_andamento")]
    else:
        desconhecidos = [x for x in escolha if x not in por]
        if desconhecidos:
            raise ValueError(f"módulo desconhecido: {', '.join(desconhecidos)} (conhecidos: {', '.join(por)})")
        alvo = list(escolha)
    motivo = {i: "escolhido" for i in alvo}
    for m in mods:
        if m.get("obrigatorio"):
            motivo.setdefault(m["id"], "obrigatório")
    satisfeito, a_confirmar = {}, {}
    fornecedor = {c: m["id"] for m in mods for c in m.get("fornece", [])}
    fila = list(motivo)
    while fila:
        i = fila.pop(0)
        m = por[i]
        deps = [(d, f"dependência de {i}") for d in m.get("requer", [])]
        for c in m.get("requer_capacidade", []):
            f = fornecedor[c]
            if f in motivo:
                continue
            if res[f]["estado"] in ("existente", "existente_parcial") and c in res[f].get("sem_prova", []):
                # N59 (reavaliação de 06/12): o que existe não prova que o dado é atualizado; o dono confirma ou inclui
                a_confirmar[f"{c} (para {i})"] = (f"{f}: {res[f]['estado']}, mas nenhum job ou pipeline atualiza o dado; "
                                                  f"confirme a carga ou inclua `{f}` no plano")
                continue
            if res[f]["estado"] in ("feito", "existente", "existente_parcial"):
                satisfeito[f"{c} (para {i})"] = f"{f}: {res[f]['estado']}"
                continue
            deps.append((f, f"fornece `{c}` a {i}"))
        for d, porque in deps:
            if d in motivo:
                continue
            if res[d]["estado"] in ("feito", "existente"):
                satisfeito[f"{d} (para {i})"] = res[d]["estado"]
                continue
            motivo[d] = porque
            fila.append(d)
    plano = [i for i in motivo if res[i]["estado"] != "feito" or motivo[i] == "escolhido"]
    for i in motivo:
        if i not in plano:
            satisfeito[f"{i} ({motivo[i]})"] = "feito"
    return {"ordem": ordem(mods, plano), "motivo": motivo, "satisfeito": satisfeito, "a_confirmar": a_confirmar,
            "fora": [m["id"] for m in mods if m["id"] not in plano and not m.get("obrigatorio")]}


def doc_plano(mods, res, plano, nome, pasta):
    por = {m["id"]: m for m in mods}
    gates = {t[0]: t[1] for t in tarefas_do_modelo()}
    md = [f"# Plano por módulos · {nome}", "",
          f"> Gerado por `governanca/modulos.py planejar` em {dt.date.today().isoformat()} (P50), a partir de "
          "`MODULOS.md`. As tarefas são as do modelo do spec; cada uma segue a sua verificação e o seu gate (R2, R3).", "",
          "| # | Módulo | Por que entra | Estado no assessment | Tarefas | Gates |", "|---|---|---|---|---|---|"]
    for n, i in enumerate(plano["ordem"], 1):
        m = por[i]
        gs = sorted({gates[t] for t in m["tarefas"] if gates.get(t)}, key=lambda g: int(g[1:]))
        md.append(f"| {n} | {m['nome']} | {plano['motivo'][i]} | {res[i]['estado']} | {', '.join(m['tarefas'])} | {', '.join(gs) or '—'} |")
    md += [""]
    if plano["satisfeito"]:
        md += ["**Dependências atendidas sem refazer:**", ""] + [f"- {k}: {v}" for k, v in plano["satisfeito"].items()] + [""]
    if plano.get("a_confirmar"):
        md += ["**Dependências sem prova (o dono confirma antes de seguir):**", ""] + \
              [f"- {k}: {v}" for k, v in plano["a_confirmar"].items()] + [""]
    if plano["fora"]:
        md += ["**Fora do plano:** " + ", ".join(f"`{i}` ({res[i]['estado']})" for i in plano["fora"]) +
               ". O antes × depois mostra essas dimensões como \"fora do plano\".", ""]
    md += ["O G0 (bases e desenho) e o G3 (ficha) continuam no núcleo. A escolha dos módulos é do dono (G11) e fica "
           "registrada em DECISOES.md.", ""]
    return "\n".join(md)


def _mesclar_com_modelo(texto=None):
    """N58: o modelo do spec dá a estrutura (todas as etapas e tarefas); do TAREFAS.md da base vêm o cabeçalho (antes da
    primeira etapa) e o bloco de cada tarefa que ele já tem, com o progresso e os resultados. Assim, ampliar um plano
    filtrado devolve as tarefas que tinham saído, em vez de partir só do que sobrou."""
    modelo = MODELO_TAREFAS.read_text(encoding="utf-8")
    if texto is None:
        return modelo
    blocos = {t: b for t, _, b, _ in tarefas_do_modelo(texto)}
    ini_txt = texto.find("\n## ")
    ini_mod = modelo.find("\n## ")
    cab = texto[:ini_txt] if ini_txt >= 0 else modelo[:ini_mod]
    out, pular = [], False
    for ln in modelo[ini_mod:].splitlines():
        m = TAREFA.match(ln)
        if m:
            pular = False
            if m["id"] in blocos:
                out.extend(blocos[m["id"]])
                pular = True
                continue
        elif pular and ln.startswith("  "):
            continue
        else:
            pular = False
        out.append(ln)
    # tarefa da base que o modelo não tem (extra do domínio) fica no fim, para não sumir em silêncio
    extras = [b for t, b in blocos.items() if not any(TAREFA.match(x) and TAREFA.match(x)["id"] == t
                                                       for x in modelo.splitlines())]
    if extras:
        out += ["", "## Tarefas da base fora do modelo", ""] + [ln for b in extras for ln in b]
    return cab + "\n".join(out) + "\n"


def tarefas_proprias(texto):
    """N76: tarefas que a base acrescentou ao TAREFAS.md e que o modelo do spec não tem. Nenhum módulo as conhece, então
    nenhum plano as tira: ficam sempre, com o gabarito e o progresso."""
    if not texto:
        return set()
    do_modelo = {t for t, _, _, _ in tarefas_do_modelo()}
    return {t for t, _, _, _ in tarefas_do_modelo(texto)} - do_modelo


def manter_no_plano(plano, mods, texto=None):
    """Tarefas que o TAREFAS.md guarda: as dos módulos do plano e dos obrigatórios, mais as próprias da base (N76)."""
    return {t for m in mods if m["id"] in plano["ordem"] or m.get("obrigatorio") for t in m["tarefas"]} \
        | tarefas_proprias(texto)


def tarefas_do_plano(plano, mods, texto=None):
    """TAREFAS.md só com as tarefas do plano; etapas que ficam vazias saem inteiras. Parte do TAREFAS.md da base, se
    existe (o progresso e os resultados ficam), ou do modelo do spec. Tarefa própria da base fica sempre (N76)."""
    manter = manter_no_plano(plano, mods, texto)
    linhas = _mesclar_com_modelo(texto).splitlines()
    out, pular = [], False
    for ln in linhas:
        m = TAREFA.match(ln)
        if m:
            pular = m["id"] not in manter
        elif not ln.startswith("  "):
            pular = False
        if not pular:
            out.append(ln)
    # tira títulos de etapa sem tarefa
    final = []
    for k, ln in enumerate(out):
        if ln.startswith("## "):
            resto = out[k + 1:]
            prox = next((j for j, x in enumerate(resto) if x.startswith("## ")), len(resto))
            if not any(TAREFA.match(x) for x in resto[:prox]):
                continue
        final.append(ln)
    texto = "\n".join(l for l in final if not l.startswith("> **Plano por módulos (P50):**"))
    texto = re.sub(r"\n{3,}", "\n\n", texto)  # a nota velha sai sem deixar linha em branco acumulando
    nota = ("> **Plano por módulos (P50):** " + ", ".join(plano["ordem"]) +
            ". As tarefas dos outros módulos saíram; veja `PLANO.md`.\n")
    return texto.replace("\n## ", "\n" + nota + "\n## ", 1) + "\n"


# ---------------------------------------------------------------------------------------------------------- comandos
def _opc(argv, nome, padrao=None):
    return argv[argv.index(nome) + 1] if nome in argv else padrao


def cmd_checar(_argv):
    erros = checar()
    mods = carregar()
    print(f"{len(mods)} módulos, {sum(len(m['tarefas']) for m in mods)} tarefas do modelo")
    for e in erros:
        print("FALHA", e)
    print("catálogo de módulos ok" if not erros else f"{len(erros)} falha(s)")
    sys.exit(1 if erros else 0)


def cmd_avaliar(argv):
    pasta = pathlib.Path(_opc(argv, "--pasta") or sys.exit("informe --pasta specs/<apelido>"))
    so = "--so-nucleo" in argv
    mods = carregar()
    ev = evidencias(pasta, so)
    res = avaliar(mods, ev)
    sufixo = "_nucleo" if so else ""
    (pasta / f"modulos{sufixo}.json").write_text(json.dumps({"gerado_em": dt.date.today().isoformat(), "so_nucleo": so,
                                                            "existente": existente(ev), "modulos": res},
                                                           ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (pasta / f"MODULOS{sufixo.upper()}.md").write_text(doc_avaliacao(mods, res, ev, so, pasta.name), encoding="utf-8")
    for m in mods:
        print(f"  {m['id']:<14} {res[m['id']]['estado']:<18} {'; '.join(res[m['id']]['evidencia'])[:90]}")
    print(f"gravado: {_rel(pasta / f'MODULOS{sufixo.upper()}.md')}")


def cmd_planejar(argv):
    pasta = pathlib.Path(_opc(argv, "--pasta") or sys.exit("informe --pasta specs/<apelido>"))
    escolha = "todos" if "--todos" in argv else "recomendados" if "--recomendados" in argv else \
        [x.strip() for x in (_opc(argv, "--modulos") or sys.exit("escolha --modulos a,b, --recomendados ou --todos")).split(",")]
    mods = carregar()
    salvo = _json(pasta, "modulos.json")
    res = salvo["modulos"] if salvo else avaliar(mods, evidencias(pasta))
    try:
        plano = planejar(mods, res, escolha)
    except ValueError as e:
        sys.exit(str(e))
    # N58: a recusa vem antes de gravar qualquer arquivo; o plano, o PLANO.md e o TAREFAS.md mudam juntos ou nada muda
    novo_tarefas = None
    if "--gravar-tarefas" in argv:
        alvo = pasta / "TAREFAS.md"
        atual = alvo.read_text(encoding="utf-8") if alvo.exists() else None
        manter = manter_no_plano(plano, mods, atual)
        perde = [t for t, _, _, x in tarefas_do_modelo(atual) if x and t not in manter] if atual else []
        if perde and "--sobrescrever" not in argv:
            sys.exit(f"TAREFAS.md tem tarefa [x] fora do plano ({', '.join(perde)}): não tiro sem --sobrescrever; "
                     "nenhum arquivo foi alterado")
        novo_tarefas = tarefas_do_plano(plano, mods, atual)
        faltam = sorted(manter - {t for t, _, _, _ in tarefas_do_modelo(novo_tarefas)}
                        & {t for t, _, _, _ in tarefas_do_modelo()})
        if faltam:
            sys.exit(f"TAREFAS.md sairia sem tarefas do plano ({', '.join(faltam)}): nenhum arquivo foi alterado")
    (pasta / "plano.json").write_text(json.dumps(dict(plano, escolha=escolha, gerado_em=dt.date.today().isoformat()),
                                                 ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (pasta / "PLANO.md").write_text(doc_plano(mods, res, plano, pasta.name, pasta), encoding="utf-8")
    print("ordem:", " → ".join(plano["ordem"]))
    if novo_tarefas is not None:
        alvo.write_text(novo_tarefas, encoding="utf-8")
        print(f"gravado: {_rel(alvo)}")
    print(f"gravado: {_rel(pasta / 'PLANO.md')}")


def _saida_do_checar(mods):
    """Código de saída do comando `checar` com este catálogo, sem imprimir."""
    import contextlib
    import io
    original = globals()["carregar"]
    globals()["carregar"] = lambda *a: mods
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            cmd_checar([])
    except SystemExit as e:
        return e.code
    finally:
        globals()["carregar"] = original


def cmd_testar(_argv):
    import copy
    import tempfile
    casos = []

    def caso(nome, cond):
        casos.append((nome, bool(cond)))

    mods = carregar()
    caso("catálogo real sem falha (toda tarefa do modelo em um módulo só, sem ciclo, práticas existem)", not checar(mods))
    m2 = copy.deepcopy(mods)
    m2[1]["tarefas"].append("T2.3")
    caso("checar recusa tarefa em dois módulos", any("está em" in e for e in checar(m2)))
    m3 = copy.deepcopy(mods)
    m3[2]["tarefas"].remove("T4.9")
    caso("checar recusa tarefa do modelo sem módulo", any("sem módulo" in e for e in checar(m3)))
    m4 = copy.deepcopy(mods)
    next(m for m in m4 if m["id"] == "regras")["requer"].append("genie")
    caso("checar recusa ciclo de dependências", any("ciclo" in e for e in checar(m4)))
    m5 = copy.deepcopy(mods)
    m5[0]["praticas"].append("P99")
    caso("checar recusa prática que não existe", any("P99" in e for e in checar(m5)))

    def com(i, campo, valor):
        m = copy.deepcopy(mods)
        next(x for x in m if x["id"] == i).setdefault(campo, []).append(valor)
        return " ".join(checar(m))
    caso("checar recusa tarefa que o modelo não tem", "T99.1 não existe no modelo" in com("regras", "tarefas", "T99.1"))
    caso("checar recusa alternativa com tarefa de outro módulo",
         "alternativa com tarefa de fora" in com("qualidade", "alternativas", ["T0.0"]))
    caso("checar recusa dependência de módulo que não existe", "requer módulo que não existe" in com("regras", "requer", "nada"))
    caso("checar aponta capacidade sem fornecedor, sem quebrar", "capacidade sem fornecedor (nada)" in com("medalhao", "requer_capacidade", "nada"))
    m6 = copy.deepcopy(mods)
    next(m for m in m6 if m["id"] == "nucleo")["obrigatorio"] = False
    caso("checar recusa núcleo opcional", any("núcleo precisa ser obrigatório" in e for e in checar(m6)))
    caso("o comando checar sai com 1 quando o catálogo tem falha, e com 0 sem falha",
         _saida_do_checar(m6) == 1 and _saida_do_checar(mods) == 0)

    # piloto: depois de aplicado, tudo feito; no começo (só o núcleo), recomenda todos os módulos
    pil = RAIZ / "specs" / "piloto_credito"
    if (pil / "descoberta.json").exists():
        r_fim = avaliar(mods, evidencias(pil))
        caso("piloto hoje: 12 módulos feitos (a T7.4 fechou em 07/12); só a qualidade em andamento, com a T4A.1 aberta",
             sum(1 for m in mods if r_fim[m["id"]]["estado"] == "feito") == 12
             and r_fim["qualidade"]["estado"] == "em_andamento" and r_fim["sustentacao"]["estado"] == "feito"
             and "T4A.1" in r_fim["qualidade"]["evidencia"][0] and "T4B" not in r_fim["qualidade"]["evidencia"][0])
        r_ini = avaliar(mods, evidencias(pil, so_nucleo=True))
        caso("piloto no começo: núcleo feito e governança, regras, medalhão e modelo de dados para aplicar",
             r_ini["nucleo"]["estado"] == "feito" and all(r_ini[i]["estado"] == "aplicar" for i in ("governanca", "regras", "medalhao", "modelo_dados")))
        p = planejar(mods, r_ini, ["genie"])
        caso("piloto no começo, só genie: o núcleo feito não se refaz e as dependências entram na ordem (regras, medalhão, governança, modelo, semântica)",
             "nucleo" not in p["ordem"] and "nucleo (obrigatório)" in p["satisfeito"] and p["ordem"][-1] == "antes_depois"
             and {"regras", "medalhao", "governanca", "modelo_dados", "semantica", "genie"} <= set(p["ordem"])
             and p["ordem"].index("medalhao") < p["ordem"].index("governanca") < p["ordem"].index("semantica") < p["ordem"].index("genie"))
        caso("piloto no começo, só genie: painéis, operação e layout ficam fora", {"paineis", "operacao", "layout"} <= set(p["fora"]))

    # base com modelo existente (ensaio de linhagem no pós-venda): reaproveita o medalhão e aplica só o que falta
    ens = RAIZ / "specs" / "ensaio_pos_venda_linhagem"
    if (ens / "linhagem.json").exists():
        r = avaliar(mods, evidencias(ens))
        caso("existente: medalhão, governança e modelo de dados atendidos ou parciais pelo assessment, não para aplicar",
             all(r[i]["estado"] in ("existente", "existente_parcial") for i in ("medalhao", "governanca", "modelo_dados")))
        p = planejar(mods, r, ["sustentacao"])
        caso("existente, só sustentação: a carga vem do que existe, sem medalhão no plano",
             "medalhao" not in p["ordem"] and any(k.startswith("carga") for k in p["satisfeito"]))
        sem_job = copy.deepcopy(r)
        sem_job["medalhao"]["sem_prova"] = ["carga"]
        p2 = planejar(mods, sem_job, ["sustentacao"])
        caso("N59: medalhão existente sem job que atualize o dado: a carga não conta como atendida e fica a confirmar",
             not any(k.startswith("carga") for k in p2["satisfeito"]) and "carga (para sustentacao)" in p2["a_confirmar"]
             and "sem prova" in doc_plano(mods, sem_job, p2, "x", ens))
        caso("existente: Genie e painéis já usam a base (existente_parcial)", r["genie"]["estado"] == r["paineis"]["estado"] == "existente_parcial")
        caso("existente sem descoberta: regras e qualidade não avaliados, sem inventar defeito", r["regras"]["estado"] == r["qualidade"]["estado"] == "nao_avaliado")

        # o que existe só conta como atendido sem falta e com prova de que o dado é atualizado
        def com_checagens(ok):
            ev = evidencias(ens)
            ev["assessment.json"] = {"ativos": [{"checagens": [{"pratica": pr, "item": "x", "ok": ok}
                                                               for pr in ("P06", "P13", "P42")]}]}
            return avaliar(mods, ev)
        tres = ("medalhao", "governanca", "modelo_dados")
        r_ok, r_falta = com_checagens(True), com_checagens(False)
        caso("existente: com falta no assessment fica parcial; sem falta, atendido",
             all(r_ok[i]["estado"] == "existente" and r_falta[i]["estado"] == "existente_parcial" for i in tres))
        ev_job, ev_sem = evidencias(ens), evidencias(ens)
        ev_job["linhagem.json"].setdefault("entidades", {})["jobs"] = {"1": "carga"}
        ev_sem["linhagem.json"]["entidades"].update(jobs={}, pipelines={})
        caso("N59: o assessment marca a carga sem prova quando nenhum job ou pipeline escreve o dado",
             avaliar(mods, ev_sem)["medalhao"].get("sem_prova") == ["carga"]
             and "sem_prova" not in avaliar(mods, ev_job)["medalhao"])

    def dependencia(estado):
        e = {m["id"]: {"estado": "aplicar"} for m in mods}
        e["governanca"] = {"estado": estado}
        return "governanca" in planejar(mods, e, ["semantica"])["ordem"]
    caso("dependência que existe com falta entra no plano; a atendida não", dependencia("existente_parcial") and not dependencia("existente"))

    alt = {"id": "q", "tarefas": ["A1", "A2", "B1", "C"], "alternativas": [["A1", "A2"], ["B1"]]}
    caso("alternativas: uma trilha inteira e as tarefas comuns bastam",
         progresso(alt, {"A1": False, "A2": False, "B1": True, "C": True})["falta"] == []
         and progresso(alt, {"A1": True, "A2": False, "B1": False, "C": True})["falta"] == ["A2"])

    with tempfile.TemporaryDirectory() as tmp:
        t = pathlib.Path(tmp)
        for n in ("ORIGENS.md", "descoberta.json", "linhagem.json", "cenario.json"):
            (t / n).write_text("{\"ok\": 1}" if n.endswith(".json") else "x", encoding="utf-8")
        (t / "TAREFAS.md").write_text(MODELO_TAREFAS.read_text(encoding="utf-8"), encoding="utf-8")
        rn = avaliar(mods, evidencias(t))["nucleo"]
        caso("núcleo com os arquivos gravados mas sem [x] fica em andamento (o G0 e o G3 são do dono), não feito",
             rn["estado"] == "em_andamento" and "T1.3" in " ".join(rn["evidencia"]))

    # sem evidência: não avalia
    with tempfile.TemporaryDirectory() as tmp:
        r = avaliar(mods, evidencias(pathlib.Path(tmp)))
        caso("pasta vazia: núcleo para aplicar e os outros não avaliados",
             r["nucleo"]["estado"] == "aplicar" and all(r[m["id"]]["estado"] == "nao_avaliado" for m in mods if m["id"] not in ("nucleo",)))
        pl = planejar(mods, {m["id"]: {"estado": "aplicar"} for m in mods}, "todos")
        caso("todos: os 13 módulos, núcleo primeiro e antes × depois por último", len(pl["ordem"]) == 13
             and pl["ordem"][0] == "nucleo" and pl["ordem"][-1] == "antes_depois")
        try:
            planejar(mods, r, ["inexistente"])
            caso("módulo desconhecido é recusado", False)
        except ValueError:
            caso("módulo desconhecido é recusado", True)
        sub = {m["id"]: {"estado": "aplicar"} for m in mods}
        pl = planejar(mods, sub, ["regras", "qualidade"])
        txt = tarefas_do_plano(pl, mods)
        ids = [t[0] for t in tarefas_do_modelo(txt)]
        com_x = MODELO_TAREFAS.read_text(encoding="utf-8").replace("- [ ] **T0.0 ", "- [x] **T0.0 ", 1)
        ids_x = {t[0]: t[3] for t in tarefas_do_modelo(tarefas_do_plano(pl, mods, com_x))}
        caso("tarefas do plano partem do TAREFAS.md da base: o [x] do núcleo fica", ids_x.get("T0.0") is True and ids_x.get("T2.3") is False)
        sub_f = dict(sub, nucleo={"estado": "feito"})
        pl_f = planejar(mods, sub_f, ["regras"])
        ids_f = {t[0] for t in tarefas_do_modelo(tarefas_do_plano(pl_f, mods))}
        caso("núcleo feito sai do plano, mas as tarefas dele ficam no TAREFAS.md e ele não conta como fora do plano",
             "nucleo" not in pl_f["ordem"] and "T1.3" in ids_f and "nucleo" not in pl_f["fora"])
        caso("tarefas do plano regras + qualidade: só núcleo, regras, qualidade e antes × depois, na ordem do modelo",
             set(ids) == {t for m in mods if m["id"] in ("nucleo", "regras", "qualidade", "antes_depois") for t in m["tarefas"]}
             and "## E5" not in txt and "## E2" in txt)

        # N58 (reavaliação de 06/12): ampliar um plano filtrado devolve as tarefas que saíram, com o progresso
        filtrado = tarefas_do_plano(pl, mods, com_x)
        amplo = {x[0]: x[3] for x in tarefas_do_modelo(tarefas_do_plano(planejar(mods, sub, "todos"), mods, filtrado))}
        todas = [x[0] for x in tarefas_do_modelo()]
        caso("N58: ampliar de regras + qualidade para todos grava todas as tarefas do modelo e mantém o [x]",
             set(amplo) == set(todas) and amplo.get("T0.0") is True and len(amplo) == len(todas))

        # N76 (reavaliação de 08/12): tarefa própria da base, com gabarito, sobrevive ao filtrar e ao ampliar
        propria = "- [ ] **T9.9 Conferir devolução por contrato**\n  - Gabarito próprio da base.\n"
        com_propria = com_x + "\n## Aceite da base\n\n" + propria
        filtrado_p = tarefas_do_plano(pl, mods, com_propria)
        amplo_p = tarefas_do_plano(planejar(mods, sub, "todos"), mods, filtrado_p)
        caso("N76: tarefa própria da base (fora do modelo) fica, com o gabarito, ao filtrar e ao ampliar o plano",
             propria in filtrado_p and propria in amplo_p and tarefas_proprias(amplo_p) == {"T9.9"}
             and {x[0] for x in tarefas_do_modelo(amplo_p)} == set(todas) | {"T9.9"})

    # N58: a recusa (tarefa [x] fora do plano) não altera nenhum dos três arquivos
    with tempfile.TemporaryDirectory() as tmp:
        t = pathlib.Path(tmp)
        (t / "modulos.json").write_text(json.dumps({"modulos": {m["id"]: {"estado": "aplicar"} for m in mods}}),
                                        encoding="utf-8")
        genie = next(m for m in mods if m["id"] == "genie")["tarefas"][0]
        base = MODELO_TAREFAS.read_text(encoding="utf-8").replace(f"- [ ] **{genie}", f"- [x] **{genie}", 1)
        antes = {"TAREFAS.md": base, "PLANO.md": "plano anterior", "plano.json": "{\"anterior\": 1}"}
        for n, c in antes.items():
            (t / n).write_text(c, encoding="utf-8")
        try:
            cmd_planejar(["--pasta", str(t), "--modulos", "regras", "--gravar-tarefas"])
            recusou = False
        except SystemExit as e:
            recusou = e.code not in (0, None)
        caso("N58: recusar tirar tarefa [x] não altera TAREFAS.md, PLANO.md nem plano.json",
             recusou and all((t / n).read_text(encoding="utf-8") == c for n, c in antes.items()))
        original = globals()["tarefas_do_plano"]
        globals()["tarefas_do_plano"] = lambda *a: "# Tarefas\n"
        try:
            cmd_planejar(["--pasta", str(t), "--todos", "--gravar-tarefas"])
            recusou = False
        except SystemExit as e:
            recusou = "sairia sem tarefas do plano" in str(e.code)
        finally:
            globals()["tarefas_do_plano"] = original
        caso("N58: TAREFAS.md que sairia sem tarefa do plano é recusado, sem alterar nenhum arquivo",
             recusou and all((t / n).read_text(encoding="utf-8") == c for n, c in antes.items()))

    ok = sum(1 for _, c in casos if c)
    for n, c in casos:
        print(("ok    " if c else "FALHA ") + n)
    print(f"{ok}/{len(casos)}")
    sys.exit(0 if ok == len(casos) else 1)


if __name__ == "__main__":
    cmds = {"checar": cmd_checar, "avaliar": cmd_avaliar, "planejar": cmd_planejar, "testar": cmd_testar}
    if len(sys.argv) < 2 or sys.argv[1] not in cmds:
        sys.exit(__doc__)
    cmds[sys.argv[1]](sys.argv[2:])

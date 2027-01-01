"""Mapa das funcionalidades do projeto: o que cada uma faz, onde ver, em que nível está e o que falta (docs/11).

Junta três leituras num lugar só, sem rede e sem cota:
- **por funcionalidade, a fundo:** o que faz, onde ver, o nível do pilar no quadro de maturidade e a demonstração (os
  testes sem rede do CI que provam a funcionalidade, rodados aqui com o tempo de cada um);
- **lacunas por impacto:** o que falta, tirado do quadro de maturidade (critério que barra o próximo nível) e do
  [09](09_TESTADO_E_PENDENTE.md) (coluna "Falta testar"), em ordem pela regra de `IMPACTO`;
- **mapa visual:** uma página HTML com as cores de `docs/marca/marca.json` (ainda não é a marca da empresa).

    python3 docs/funcionalidades.py rodar    # roda as demonstrações (testes sem rede do CI) e grava demonstracao.json
    python3 docs/funcionalidades.py gerar    # docs/11_FUNCIONALIDADES.md, docs/funcionalidades/mapa.html e .json
    python3 docs/funcionalidades.py testar   # sem rede, no CI

Fontes: `governanca/maturidade/maturidade.json` (gere antes com `governanca/maturidade.py avaliar`), a tabela
"1 · Por bloco" do 09 e a lista FUNCIONALIDADES abaixo. Nada aqui inventa número: o que não está nas fontes fica
"não anotado". Para mudar o conteúdo, edite FUNCIONALIDADES (ou as fontes) e gere de novo.
"""
from __future__ import annotations

import html
import json
import pathlib
import re
import subprocess
import sys
import time
from datetime import datetime
from zoneinfo import ZoneInfo

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parent
PASTA = AQUI / "funcionalidades"
DOC = AQUI / "11_FUNCIONALIDADES.md"
MATURIDADE = RAIZ / "governanca" / "maturidade" / "maturidade.json"
DOC09 = AQUI / "09_TESTADO_E_PENDENTE.md"
DEMO = PASTA / "demonstracao.json"
CI = RAIZ / ".github" / "workflows" / "ci.yml"

sys.path.insert(0, str(AQUI / "marca"))
import marca  # noqa: E402  (fonte única das cores)

# Cada funcionalidade: id, nome, pilares do quadro de maturidade (podem ser vários ou nenhum), blocos do 09 (o começo
# do nome da linha), o que faz, onde ver (caminho no repositório e rótulo) e a demonstração (testes sem rede do CI).
FUNCIONALIDADES = [
    dict(id="dados", nome="Dados, medalhão e carga diária", pilares=[],
         blocos=["Dados, medalhão e carga diária", "Caso integrado"],
         oque="Carga diária às 05:00 do bronze ao gold: fato snapshot de saldo (semiaditivo), fato das baixas "
              "(recuperação) e dimensões com histórico (SCD2, tipo 7). O caso integrado responde da gold a pergunta "
              "da diretoria (clientes ativos, produtos, parcelas pagas e inadimplentes) e confere que a conta fecha.",
         onde=[("docs/modelo_dados/gold.md", "modelo da gold"), ("governanca/caso_integrado/RESPOSTA.md", "caso integrado"),
               ("carga_diaria/gerar_carga.py", "gerador da carga")],
         demo=[("carga_diaria/conferir_dia.py", "testar"), ("carga_diaria/calendario.py", "testar"),
               ("governanca/caso_integrado.py", "testar")]),
    dict(id="qualidade", nome="Qualidade de dados", pilares=["qualidade"],
         blocos=["Qualidade: barreira e DQX", "Score de qualidade", "Qualidade central", "Completude por coluna",
                 "Custo da qualidade", "POC de profiling"],
         oque="Barreira na carga e DQX em duas trilhas (B: o app DQX Studio às 06:30; A: DQX como código num job). Nota "
              "de qualidade com severidade P0 a P3 e veto da regra crítica, completude por coluna crítica e a visão "
              "central que junta os 3 domínios (score, falhas, reconciliação e custo da qualidade).",
         onde=[("dqx_studio/README.md", "DQX Studio (trilha B)"), ("dqx_codigo/README.md", "DQX como código (trilha A)"),
               ("governanca/qualidade_central.py", "qualidade central")],
         demo=[("governanca/qualidade_central.py", "testar"), ("dqx_studio/regras/anonimizar_amostras.py", "testar")]),
    dict(id="regras", nome="Regras de negócio e de qualidade com vigência", pilares=["qualidade"],
         blocos=["Regras de cálculo (BDD)", "Catálogo de regras com vigência"],
         oque="Regras de cálculo (faixa, multa, juros, total, CPF) como funções com cenários BDD e portão no job; "
              "catálogo de regras de qualidade versionado, que julga cada dado pela versão vigente na data dele, com "
              "triagem das falhas e retroalimentação do negócio.",
         onde=[("regras/README.md", "regras de cálculo"), ("regras/catalogo/README.md", "catálogo com vigência"),
               ("regras/questionario/QUESTIONARIO_NEGOCIO.md", "questionário do negócio")],
         demo=[("regras/catalogo/gerar_catalogo.py", "testar"), ("regras/catalogo/gerar_catalogo.py", "validar"),
               ("regras/catalogo/eval_vigencia.py", "testar")]),
    dict(id="modelo", nome="Modelo de dados e contrato", pilares=["modelo"],
         blocos=["Modelo de dados e Wikis", "Contrato de dados da gold"],
         oque="Modelo de dados gerado do Unity Catalog (entidades, chaves, relacionamentos e Wiki de cada ativo) e "
              "contrato ODCS da gold, conferido todo dia na sonda, com as checagens do DQX geradas do próprio contrato.",
         onde=[("docs/modelo_dados/README.md", "modelo de dados"), ("contratos/README.md", "contrato da gold")],
         demo=[("governanca/contratos.py", "testar"), ("governanca/contratos.py", "validar"),
               ("contratos/dqx_contrato.py", "testar")]),
    dict(id="metricas", nome="Métricas e KPIs", pilares=["metricas"], blocos=["Mesmo KPI, mesmo número"],
         oque="Cada KPI com ficha (definição, fórmula, dono e versão) e a paridade diária: o mesmo KPI dá o mesmo "
              "número na gold, na metric view, no painel e no Power BI.",
         onde=[("governanca/kpis/FICHAS.md", "fichas dos KPIs"), ("governanca/kpis/PARIDADE.md", "paridade")],
         demo=[("governanca/kpis.py", "testar")]),
    dict(id="consumo", nome="Ontologia, Genie, painéis e Power BI", pilares=["ontologia", "paineis", "genie_apps"],
         blocos=["Ontologia, metric views e Genie", "Painéis AI/BI", "Power BI", "Painel HTML a partir de um pedido", "Galeria de modelos animados",
                 "Apresentações com os números do painel", "Relatório migrado do Power BI vira apresentação", "Mapa do modelo do Power BI ligado ao Unity Catalog", "Migrar um relatório do Power BI", "Classe de cada diferença", "Mudar o Power BI por código",
                 "Próximo passo de cada relatório migrado", "Botões do original dentro da página", "Clique num item que filtra os outros visuais", "Estilo moderno e modo escuro no relatório migrado", "Campos extras da dica ao passar o mouse", "Matriz com subtotal que abre e fecha", "Filtros combinados e período no HTML migrado", "Fórmulas valor a valor e relação trocada", "Filtro nos dois sentidos e busca que continua", "Período do original na migração", "Recortes na homologação", "Layout do original na migração", "Cascata no AI/BI na versão 3", "Converter `.pbix` e `.pbit` em projeto"],
         oque="Camada semântica com metric views e ontologia sem identificador pessoal, espaços Genie com avaliação, "
              "painéis AI/BI publicados com as boas práticas conferidas, o projeto Power BI com paridade e o painel "
              "HTML autocontido gerado de um pedido em texto livre, com quatro modelos para escolher, versão em app React e os "
              "números conferidos contra o dado. Do mesmo painel saem seis modelos de apresentação, por público; do relatório migrado do Power BI, também.",
         onde=[("governanca/genie/scanner/TRIAGEM.md", "triagem da Genie"), ("governanca/paineis/API.md", "painéis"),
               ("paineis_financeiros/powerbi/README.md", "Power BI"), ("paineis_html/README.md", "painel HTML"),
               ("powerbi_migracao/README.md", "migrar um relatório do Power BI"), ("powerbi_migracao/MUDAR.md", "mudar o Power BI por código")],
         demo=[("governanca/genie.py", "testar"), ("governanca/acesso_genie.py", "testar"),
               ("governanca/paineis.py", "testar"), ("governanca/paineis.py", "checar"),
               ("paineis_html/painel_html.py", "testar"), ("paineis_html/galeria.py", "testar"), ("paineis_html/apresentacao.py", "testar"),
               ("powerbi_migracao/migrar.py", "testar"), ("powerbi_migracao/mudar.py", "testar")]),
    dict(id="catalogo", nome="Catálogo, metadados e acesso", pilares=["catalogo"],
         blocos=["Governança e metadados", "Tags obrigatórias"],
         oque="Descrição em todas as tabelas e colunas principais, dado pessoal marcado por tag (sem máscara, por "
              "decisão do dono), tags obrigatórias em computação e tabelas e permissões mínimas para quem usa a Genie.",
         onde=[("governanca/TAGS_OBRIGATORIAS.md", "tags obrigatórias"), ("governanca/acesso_genie.json", "acesso da Genie")],
         demo=[("governanca/tags_obrigatorias.py", "testar"), ("governanca/tags_obrigatorias.py", "checar"),
               ("governanca/padroes_pii.py", "testar"), ("governanca/aplicar_semantica.py", "testar")]),
    dict(id="operacao", nome="Operação: conformidade, custo e sustentação", pilares=["operacao"],
         blocos=["Custo e uso (FinOps)", "Conformidade e observabilidade", "Sustentação", "Tuning das tabelas largas",
                 "Schema drift"],
         oque="Sonda diária de conformidade (boas práticas de dados), custo e uso no padrão FOCUS com forecast e "
              "anomalia, sustentação com SLA e linha de base, mudança de layout de um dia para o outro e tuning das "
              "tabelas largas.",
         onde=[("conformidade/README.md", "conformidade"), ("finops/README.md", "FinOps"), ("sustentacao/README.md", "sustentação"),
               ("tuning/README.md", "tuning")],
         demo=[("governanca/schema_drift.py", "testar"), ("tuning/tuning.py", "testar"), ("governanca/sql_util.py", "testar")]),
    dict(id="framework", nome="Framework para outra base", pilares=[],
         blocos=["Linhagem da base", "Cenário por nível de acesso", "Histórico de erros", "Preparar a máquina", "Travas do harness", "Fábrica", "Entrega por público", "Antes × depois",
                 "Módulos", "Módulo de governança e consumo", "Resiliência do framework"],
         oque="O spec que aplica tudo isso a uma base bruta nova, com a fábrica que dá o próximo passo (NEXT=), os "
              "módulos à la carte, o caminho por nível de acesso, a linhagem do que já existe, o antes × depois e a "
              "skill /aplicar-base-bruta (Codex, Copilot e Claude Code). Dois pilotos prontos: crédito e sinistros.",
         onde=[("specs/aplicar-base-bruta/SPEC.md", "spec"), ("specs/piloto_credito/ANTES_DEPOIS.md", "antes × depois"),
               (".agents/skills/aplicar-base-bruta/SKILL.md", "skill")],
         demo=[("governanca/fabrica.py", "testar"), ("governanca/guarda.py", "testar"), ("governanca/integracao.py", "testar"), ("governanca/licoes.py", "testar"), ("governanca/modulos.py", "testar"), ("governanca/modulos.py", "checar"),
               ("governanca/cenario.py", "testar"), ("governanca/linhagem_base.py", "testar"), ("governanca/classes_diferenca.py", "testar"),
               ("governanca/antes_depois.py", "testar"), ("governanca/descobrir_base.py", "testar")]),
    dict(id="automacao", nome="Automação: loop noturno e CI", pilares=[], blocos=["Loop noturno", "CI", "Segurança do CI", "Esteira no Azure DevOps"],
         oque="Agente agendado das 00:30 às 04:15 que trabalha o backlog, vigia as fontes e segue a fábrica; CI em "
              "todo push com varredura de segredos, checagem dos próprios workflows, compilação, YAML, testes sem rede e links. Modelo de esteira "
              "do Azure DevOps até a produção, ainda sem rodar num de verdade.",
         onde=[("noturno/README.md", "loop noturno"), (".github/workflows/ci.yml", "CI"), ("devops/azure_devops/README.md", "esteira no Azure DevOps")],
         demo=[("noturno/noturno.py", "testar"), ("governanca/workflows.py", "testar"), ("governanca/apelidos.py", "testar"), ("governanca/deriva_deploy.py", "testar"), ("devops/azure_devops/conferir.py", "testar")]),
]

# Ordem das lacunas: primeiro o que barra o próximo nível de um pilar (o quadro de maturidade sobe com ela); depois
# quem destrava, do mais perto ao mais longe. O texto da coluna "Espera" do 09 decide quem destrava.
IMPACTO = ["barra o nível", "agente", "dono", "pessoas", "não anotado"]
QUEM = [  # (padrão na coluna Espera, quem destrava), na ordem: o primeiro que casar vence
    (r"pessoas|time de dados|windows|neg[oó]cio", "pessoas"),
    (r"dono|segredos|base real|sim do", "dono"),
    (r"agente|cota|tempo|agenda|gerador|um dia", "agente"),  # "agente" escrito no 09 (Completude, N56)
]
NIVEIS = {0: "ausente", 1: "existe", 2: "medido", 3: "gerido"}


# ---------------------------------------------------------------- leitura das fontes
def ler_09(texto: str) -> list[dict]:
    """Linhas da tabela "1 · Por bloco": bloco, testado, falta e espera (vazia quando o 09 não anotou)."""
    m = re.search(r"^## 1 · Por bloco\n(.*?)^## 2", texto, re.S | re.M)
    if not m:
        raise ValueError("09 sem a seção '## 1 · Por bloco'")
    linhas = []
    for l in m.group(1).splitlines():
        if not l.startswith("| ") or l.startswith("| Bloco") or set(l) <= set("|- "):
            continue
        cel = [c.strip() for c in l.strip().strip("|").split(" | ")]
        if len(cel) == 4:
            bloco, testado, falta, espera = cel
        elif len(cel) == 3:
            (bloco, testado, falta), espera = cel, ""
        else:
            raise ValueError(f"linha do 09 com {len(cel)} colunas (esperado 4): {cel[0]}")
        linhas.append(dict(bloco=bloco, testado=testado, falta=falta, espera=espera.strip(" —")))
    return linhas


def quem_destrava(espera: str) -> str:
    if not espera:
        return "não anotado"
    for padrao, quem in QUEM:
        if re.search(padrao, espera, re.I):
            return quem
    return "não anotado"


def blocos_de(f, linhas):
    return [l for l in linhas if any(l["bloco"].startswith(b) for b in f["blocos"])]


def montar(maturidade: list[dict], linhas: list[dict], demo: dict | None) -> dict:
    pil = {p["id"]: p for p in maturidade}
    funcs, lacunas = [], []
    for f in FUNCIONALIDADES:
        ps = [pil[i] for i in f["pilares"]]
        bl = blocos_de(f, linhas)
        provas = []
        for s, a in f["demo"]:
            r = (demo or {}).get(f"{s} {a}")
            provas.append(dict(comando=f"python3 {s} {a}", ok=r["ok"] if r else None, segundos=r["segundos"] if r else None))
        for p in ps:
            for c in p["criterios"]:
                if c["ok"] is not True and c["nivel"] == p["nivel"] + 1:
                    lacunas.append(dict(funcionalidade=f["id"], nome=f["nome"], origem=f"maturidade · {p['nome']}",
                                        falta=c["criterio"], evidencia=c["evidencia"], quem="dono",
                                        impacto="barra o nível", fonte=c["fonte"]))
        for l in bl:
            if re.match(r"nada\b", l["falta"], re.I) or not l["falta"]:
                continue
            q = quem_destrava(l["espera"])
            lacunas.append(dict(funcionalidade=f["id"], nome=f["nome"], origem=f"09 · {l['bloco']}", falta=l["falta"],
                                evidencia=l["espera"] or "o 09 não diz o que espera", quem=q, impacto=q,
                                fonte="docs/09_TESTADO_E_PENDENTE.md"))
        funcs.append(dict(id=f["id"], nome=f["nome"], oque=f["oque"], onde=f["onde"], blocos=[l["bloco"] for l in bl],
                          pilares=[dict(id=p["id"], nome=p["nome"], nivel=p["nivel"], rotulo=p["rotulo"],
                                        atendidos=sum(c["ok"] is True for c in p["criterios"]),
                                        criterios=len(p["criterios"])) for p in ps],
                          nivel=min((p["nivel"] for p in ps), default=None), provas=provas))
    ordem = {f["id"]: i for i, f in enumerate(FUNCIONALIDADES)}
    lacunas.sort(key=lambda x: (IMPACTO.index(x["impacto"]), ordem[x["funcionalidade"]]))
    for f in funcs:
        f["lacunas"] = sum(1 for x in lacunas if x["funcionalidade"] == f["id"])
    sem_dono = [l["bloco"] for l in linhas if not any(l in blocos_de(f, [l]) for f in FUNCIONALIDADES)]
    return dict(funcionalidades=funcs, lacunas=lacunas, blocos_sem_funcionalidade=sem_dono,
                demonstracao=(demo or {}).get("_quando"))


# ---------------------------------------------------------------- demonstração (testes sem rede do CI)
def testes_do_ci() -> set[str]:
    padrao = r"^\s*(?:run:\s*)?python3? ([\w./-]+\.py) (testar|validar|checar)\s*$"   # o mesmo do noturno.py
    return {f"{s} {a}" for s, a in re.findall(padrao, CI.read_text(encoding="utf-8"), re.M)}


def cmd_rodar():
    resultado = {"_quando": datetime.now(ZoneInfo("America/Sao_Paulo")).strftime("%d/%m/%Y %H:%M") + " (Brasília)"}
    for f in FUNCIONALIDADES:
        for s, a in f["demo"]:
            chave = f"{s} {a}"
            if chave in resultado:
                continue
            t = time.time()
            try:
                r = subprocess.run([sys.executable, s, a], cwd=RAIZ, capture_output=True, text=True, timeout=120)
                ok = r.returncode == 0
            except subprocess.TimeoutExpired:
                ok = False
            resultado[chave] = dict(ok=ok, segundos=round(time.time() - t, 1))
            print(f"{'ok   ' if ok else 'FALHA'} {resultado[chave]['segundos']:5.1f}s  {chave}")
    PASTA.mkdir(exist_ok=True)
    DEMO.write_text(json.dumps(resultado, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    falhas = sum(1 for k, v in resultado.items() if k != "_quando" and not v["ok"])
    print(f"{len(resultado) - 1} demonstrações, {falhas} falha(s) → {DEMO.relative_to(RAIZ)}")
    return 1 if falhas else 0


# ---------------------------------------------------------------- saídas
def _nivel(f):
    if not f["pilares"]:
        return "fora do quadro"
    return "; ".join(f"{p['nome']}: {p['nivel']} · {p['rotulo']}" for p in f["pilares"])


def _prova(p):
    return "não rodada" if p["ok"] is None else ("ok" if p["ok"] else "FALHA") + f" ({p['segundos']} s)"


def markdown(d: dict) -> str:
    fs, ls = d["funcionalidades"], d["lacunas"]
    cont = {q: sum(1 for l in ls if l["impacto"] == q) for q in IMPACTO}
    L = ["# 11 · Funcionalidades: o mapa, cada uma a fundo e as lacunas", "",
         "> Gerado por `python3 docs/funcionalidades.py gerar` (sem rede), a partir do "
         "[quadro de maturidade](../governanca/maturidade/MATURIDADE.md), da tabela por bloco do "
         "[09](09_TESTADO_E_PENDENTE.md) e da lista `FUNCIONALIDADES` do script. Não edite: mude as fontes e gere de "
         "novo. Mapa visual: [funcionalidades/mapa.html](funcionalidades/mapa.html).", "",
         f"**{len(fs)} funcionalidades**, **{len(ls)} lacunas**: {cont['barra o nível']} barram um nível de maturidade, "
         f"{cont['agente']} o agente pode fechar, {cont['dono']} esperam o dono, {cont['pessoas']} esperam pessoas "
         f"(negócio, time de dados, Windows) e {cont['não anotado']} estão sem o que esperam anotado no 09. "
         f"Demonstração (os testes sem rede do CI de cada funcionalidade): "
         f"{d['demonstracao'] or 'não rodada; use `rodar`'}.", "",
         "## 1 · Mapa", "",
         "| # | Funcionalidade | Nível no quadro | Demonstração | Lacunas |", "|---|---|---|---|---|"]
    for i, f in enumerate(fs, 1):
        ok = sum(1 for p in f["provas"] if p["ok"]); n = len(f["provas"])
        demo = f"{ok} de {n} ok" if any(p["ok"] is not None for p in f["provas"]) else "não rodada"
        L.append(f"| {i} | [{f['nome']}](#{f['id']}) | {_nivel(f)} | {demo} | {f['lacunas']} |")
    L += ["", "## 2 · Cada funcionalidade, a fundo"]
    for i, f in enumerate(fs, 1):
        L += ["", f"### {i}. {f['nome']}", "", f"<a id=\"{f['id']}\"></a>{f['oque']}", "",
              f"- **Nível:** {_nivel(f)}"
              + ("" if not f["pilares"] else " (" + "; ".join(f"{p['atendidos']} de {p['criterios']} critérios"
                                                             for p in f["pilares"]) + ")") + ".",
              "- **Onde ver:** " + "; ".join(f"[{r}](../{c})" for c, r in f["onde"]) + ".",
              "- **Blocos do 09:** " + ("; ".join(f["blocos"]) or "nenhum") + ".",
              "- **Demonstração sem cota:**"]
        L += [f"  - `{p['comando']}`: {_prova(p)}" for p in f["provas"]]
        mine = [l for l in ls if l["funcionalidade"] == f["id"]]
        L.append(f"- **Lacunas:** {len(mine)}" + (" (na seção 3)." if mine else "."))
    L += ["", "## 3 · Lacunas, por impacto", "",
          "Ordem: primeiro o que **barra o nível** de um pilar no quadro de maturidade (fechar sobe o pilar); depois "
          "quem destrava, do mais perto ao mais longe: o **agente** (cota, tempo, agenda, gerador), o **dono** "
          "(decisão, segredos, base real), **pessoas** (negócio, time de dados, Windows) e, por fim, o que o 09 não "
          "anotou. Quem destrava vem da coluna \"Espera\" do 09, pela regra `QUEM` do script.", "",
          "| # | Impacto | Funcionalidade | O que falta | Espera / evidência | Origem |", "|---|---|---|---|---|---|"]
    for i, l in enumerate(ls, 1):
        L.append(f"| {i} | {l['impacto']} | {l['nome']} | {l['falta']} | {l['evidencia']} | {l['origem']} |")
    if d["blocos_sem_funcionalidade"]:
        L += ["", "**Blocos do 09 sem funcionalidade no mapa** (inclua em `FUNCIONALIDADES`): "
              + "; ".join(d["blocos_sem_funcionalidade"]) + "."]
    return "\n".join(L) + "\n"


def pagina(d: dict) -> str:
    p = marca.M["painel"]
    cor = {3: marca.BOM, 2: marca.ALERTA, 1: marca.SERIO, 0: marca.CRITICO}
    e = html.escape
    cards = []
    for i, f in enumerate(d["funcionalidades"], 1):
        n = f["nivel"]
        selo = (f'<span class="selo" style="--c:{cor[n]}">nível {n} · {NIVEIS[n]}</span>' if n is not None
                else '<span class="selo neutro">fora do quadro</span>')
        ok = sum(1 for x in f["provas"] if x["ok"]); tot = len(f["provas"])
        demo = f"{ok} de {tot} demonstrações ok" if any(x["ok"] is not None for x in f["provas"]) else "demonstração não rodada"
        onde = "".join(f'<li><a href="../../{e(c)}">{e(r)}</a></li>' for c, r in f["onde"])
        cards.append(f'<article><header><span class="num">{i}</span><h2>{e(f["nome"])}</h2></header>{selo}'
                     f'<p>{e(f["oque"])}</p><ul>{onde}</ul>'
                     f'<footer><span>{e(demo)}</span><a href="#lac-{f["id"]}">{f["lacunas"]} lacuna(s)</a></footer></article>')
    linhas = []
    for i, l in enumerate(d["lacunas"], 1):
        linhas.append(f'<tr id="lac-{l["funcionalidade"]}" data-imp="{e(l["impacto"])}"><td>{i}</td><td><b>{e(l["impacto"])}</b></td>'
                      f'<td>{e(l["nome"])}</td><td>{e(l["falta"])}</td><td>{e(l["evidencia"])}</td><td>{e(l["origem"])}</td></tr>')
    filtros = "".join(f'<button data-f="{e(q)}">{e(q)}</button>' for q in IMPACTO)
    return f"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>pos_venda · mapa das funcionalidades</title>
<style>
:root{{--fundo:{p['fundo']['light']};--cartao:{p['cartao']['light']};--texto:{p['texto']['light']};--sel:{p['selecao']['light']}}}
@media (prefers-color-scheme:dark){{:root{{--fundo:{p['fundo']['dark']};--cartao:{p['cartao']['dark']};--texto:{p['texto']['dark']};--sel:{p['selecao']['dark']}}}}}
body{{margin:0;padding:24px;background:var(--fundo);color:var(--texto);font:15px/1.5 system-ui,sans-serif}}
h1{{font-size:22px;margin:0 0 4px}} .sub{{opacity:.75;margin:0 0 20px}}
.grade{{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:14px}}
article{{background:var(--cartao);border-radius:10px;padding:14px 16px;display:flex;flex-direction:column;gap:6px}}
article header{{display:flex;gap:10px;align-items:baseline}} h2{{font-size:16px;margin:0}}
.num{{opacity:.55;font-weight:600}} article p{{margin:0;font-size:13.5px;opacity:.9}} ul{{margin:0;padding-left:18px;font-size:13px}}
.selo{{align-self:flex-start;font-size:12px;font-weight:600;padding:2px 8px;border-radius:99px;border:2px solid var(--c)}}
.selo.neutro{{border-color:currentColor;opacity:.6}}
footer{{margin-top:auto;display:flex;justify-content:space-between;font-size:12.5px;opacity:.85}}
a{{color:var(--sel)}} h3{{margin:28px 0 8px}}
table{{width:100%;border-collapse:collapse;background:var(--cartao);border-radius:10px;font-size:13px}}
th,td{{text-align:left;padding:7px 9px;vertical-align:top;border-bottom:1px solid color-mix(in srgb,var(--texto) 12%,transparent)}}
.filtros button{{margin:0 6px 8px 0;padding:4px 10px;border-radius:99px;border:1px solid var(--sel);background:none;color:var(--texto);cursor:pointer}}
.filtros button.on{{background:var(--sel);color:var(--cartao)}}
</style></head><body>
<h1>pos_venda · mapa das funcionalidades</h1>
<p class="sub">{len(d['funcionalidades'])} funcionalidades e {len(d['lacunas'])} lacunas. Gerado por
<code>docs/funcionalidades.py gerar</code> a partir do quadro de maturidade e do 09; demonstração:
{e(d['demonstracao'] or 'não rodada')}. Cores do projeto (<code>docs/marca/marca.json</code>), ainda não a marca da
empresa; o nível vem sempre escrito, nunca só pela cor.</p>
<div class="grade">{''.join(cards)}</div>
<h3>Lacunas, por impacto</h3>
<div class="filtros"><button data-f="" class="on">todas</button>{filtros}</div>
<table><thead><tr><th>#</th><th>Impacto</th><th>Funcionalidade</th><th>O que falta</th><th>Espera / evidência</th><th>Origem</th></tr></thead>
<tbody>{''.join(linhas)}</tbody></table>
<script>
document.querySelectorAll('.filtros button').forEach(b=>b.onclick=()=>{{
 document.querySelectorAll('.filtros button').forEach(x=>x.classList.toggle('on',x===b));
 document.querySelectorAll('tbody tr').forEach(r=>r.hidden=!!b.dataset.f&&r.dataset.imp!==b.dataset.f);}});
</script></body></html>
"""


def carregar() -> dict:
    mat = json.loads(MATURIDADE.read_text(encoding="utf-8"))
    demo = json.loads(DEMO.read_text(encoding="utf-8")) if DEMO.exists() else None
    return montar(mat, ler_09(DOC09.read_text(encoding="utf-8")), demo)


def cmd_gerar():
    d = carregar()
    PASTA.mkdir(exist_ok=True)
    DOC.write_text(markdown(d), encoding="utf-8")
    (PASTA / "mapa.html").write_text(pagina(d), encoding="utf-8")
    (PASTA / "funcionalidades.json").write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(d['funcionalidades'])} funcionalidades, {len(d['lacunas'])} lacunas → {DOC.relative_to(RAIZ)}, "
          f"{(PASTA / 'mapa.html').relative_to(RAIZ)}")
    if d["blocos_sem_funcionalidade"]:
        print("blocos do 09 sem funcionalidade:", "; ".join(d["blocos_sem_funcionalidade"]))
        return 1
    return 0


# ---------------------------------------------------------------- testes sem rede
def cmd_testar():
    falhas = 0

    def caso(nome, ok):
        nonlocal falhas
        print(("ok    " if ok else "FALHA ") + nome)
        falhas += not ok

    t09 = ("## 1 · Por bloco\n\n| Bloco | Testado | Falta testar | Espera |\n|---|---|---|---|\n"
           "| Qualidade: barreira e DQX | x | um dia real | cota |\n| Regras de cálculo (BDD) | x | o BDD no CI | segredos |\n"
           "| Caso integrado (07/12) | x | nada: tudo medido |\n| Painéis AI/BI | x | a leitura | pessoas |\n## 2 · Fim\n")
    ls = ler_09(t09)
    caso("o 09 lê 4 linhas, com a Espera vazia quando falta a coluna", len(ls) == 4 and ls[2]["espera"] == "")
    try:
        ler_09(t09.replace("| um dia real | cota |", "| a | b | c |"))
        caso("linha com 5 colunas é erro (célula partida no 09)", False)
    except ValueError:
        caso("linha com 5 colunas é erro (célula partida no 09)", True)
    caso("quem destrava: cota → agente, segredos → dono, pessoas → pessoas, vazio → não anotado",
         [quem_destrava(x) for x in ("cota", "segredos", "pessoas e dono", "")] == ["agente", "dono", "pessoas", "não anotado"])
    caso("quem destrava: Espera \"agente\" → agente; com pessoas ou dono, vence o primeiro padrão",
         [quem_destrava(x) for x in ("agente", "Agente", "pessoas e agente", "dono e agente")]
         == ["agente", "agente", "pessoas", "dono"])
    mat = [dict(id="qualidade", nome="Qualidade", nivel=2, rotulo="medido",
                criterios=[dict(nivel=2, criterio="a", ok=True, evidencia="", fonte="x"),
                           dict(nivel=3, criterio="meta do score", ok=False, evidencia="sem meta", fonte="y"),
                           dict(nivel=4, criterio="futuro", ok=False, evidencia="", fonte="z")])]
    mat += [dict(id=i, nome=i, nivel=3, rotulo="gerido", criterios=[]) for i in
            ("modelo", "metricas", "ontologia", "paineis", "genie_apps", "catalogo", "operacao")]
    d = montar(mat, ls, None)
    q = [l for l in d["lacunas"] if l["funcionalidade"] == "qualidade"]
    caso("critério do próximo nível vira lacuna 'barra o nível'; o de dois níveis acima não",
         any(l["impacto"] == "barra o nível" and l["falta"] == "meta do score" for l in q)
         and not any(l["falta"] == "futuro" for l in d["lacunas"]))
    caso("'nada' no Falta testar não vira lacuna", not any("tudo medido" in l["falta"] for l in d["lacunas"]))
    caso("lacunas em ordem de impacto",
         [IMPACTO.index(l["impacto"]) for l in d["lacunas"]] == sorted(IMPACTO.index(l["impacto"]) for l in d["lacunas"]))
    caso("demonstração não rodada aparece como não rodada", "não rodada" in markdown(d))
    # o mapa real
    ci = testes_do_ci()
    fora = [f"{s} {a}" for f in FUNCIONALIDADES for s, a in f["demo"] if f"{s} {a}" not in ci]
    caso("toda demonstração é um teste sem rede do CI", not fora or print("  fora do CI:", fora))
    ids_mat = {p["id"] for p in json.loads(MATURIDADE.read_text(encoding="utf-8"))}
    caso("todo pilar citado existe no quadro de maturidade", all(i in ids_mat for f in FUNCIONALIDADES for i in f["pilares"]))
    caso("todo pilar do quadro tem funcionalidade", ids_mat <= {i for f in FUNCIONALIDADES for i in f["pilares"]})
    faltam = [c for f in FUNCIONALIDADES for c, _ in f["onde"] if not (RAIZ / c).exists()]
    caso("todo 'onde ver' existe no repositório", not faltam or print("  não existem:", faltam))
    real = carregar()
    caso("todo bloco do 09 real tem funcionalidade", not real["blocos_sem_funcionalidade"]
         or print("  sem funcionalidade:", real["blocos_sem_funcionalidade"]))
    pag = pagina(real)
    hexes = set(re.findall(r"#[0-9a-fA-F]{6}\b", pag))
    da_marca = {h.lower() for h in re.findall(r"#[0-9a-fA-F]{6}\b", json.dumps(marca.M))}
    caso("a página só usa cores de docs/marca/marca.json", {h.lower() for h in hexes} <= da_marca)
    if DOC.exists():
        caso("o 11 gravado está em dia com as fontes (rode gerar)", DOC.read_text(encoding="utf-8") == markdown(real))
    print(f"{'ok' if not falhas else 'FALHA'}: {falhas} falha(s)")
    return 1 if falhas else 0


if __name__ == "__main__":
    acao = sys.argv[1] if len(sys.argv) > 1 else "gerar"
    sys.exit({"gerar": cmd_gerar, "rodar": cmd_rodar, "testar": cmd_testar}[acao]())

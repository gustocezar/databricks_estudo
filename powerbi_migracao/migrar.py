#!/usr/bin/env python3
"""Migra um relatório do Power BI que lê o Databricks: aponte o link ou o arquivo, e saem a linhagem, o modelo semântico,
o relatório refeito em HTML, React (AppKit) e AI/BI, a fidelidade de cada visual e a matriz de prós e contras.

  tudo       <link|arquivo> --nome <apelido>   lê, traduz e gera tudo, sem rede no Databricks e sem gastar cota
  lote       <pasta|.zip> --nome <lote>   lê uma pasta (ou um .zip) com vários relatórios: junta as versões do mesmo relatório (.pbix com ou
                             sem dados, .pbit, .pbip ou a pasta do projeto), escolhe a melhor fonte e roda `tudo` em cada um
  assessment <apelido> [--nova-baseline]   big numbers do Power BI lido (tabelas, joins, regras, indicadores...) e se a
                             origem mudou desde a baseline, que nasce na primeira leitura
  melhorias  <apelido> [aprovar|recusar|feita <id>... --por <nome> | pedido]   o que o assessment aponta, quem decidiu e o que a
                             releitura confirma; `pedido` prepara para o mudar.py o que foi aprovado e se faz por código
  linhagem   <apelido>       liga as tabelas do Power BI que leem o Databricks ao Unity Catalog: existem, têm as colunas,
                             de onde vêm até a base bruta, metric view e contrato no caminho; só API, sem warehouse
  mapa       <apelido>       o desenho das tabelas e relações, com quem está no Unity Catalog, quem não está e por quê, e a
                             linhagem da base bruta aos visuais; sem rede (rode `linhagem` antes, para conferir o catálogo)
  desempenho <apelido> [--analisador <arquivo.json>]   tempo de cada indicador e de abertura de cada página: Power BI
                             (pelo link ou pela exportação do Performance Analyzer) × Databricks, e o ganho
  proximo    [<apelido>]     em que etapa está cada relatório, o que falta, de quem é a vez e o próximo comando; só lê a pasta
  observar   [<apelido>]     observabilidade da migração: etapa, parecer e big numbers de cada relatório, em .md e .html
  consultar  <apelido>       roda as consultas (só leitura) e põe os números no HTML; usa o warehouse
  conferir   <apelido>       compara com o Power BI de origem: pelo link, sozinho; pelo arquivo, com o CONFERENCIA.csv
                             com --ficticio, compara os dois relatórios lendo o mesmo dado fictício: prova só as fórmulas
  recortes   <apelido>       consulta (warehouse) um mês por vez e uma combinação de filtros, para o `homologar` comparar também
                             nesses recortes; cada opção de filtro já entra sozinha, sem consulta nova
  layout     <apelido> [--original <.pptx|.png|pasta>] [--ficticio]   confere a aparência: pelo arquivo, sempre; pela imagem, com a
                             foto do original (Exportar > PowerPoint) contra a do nosso painel, visual por visual; sem warehouse
  homologar  <apelido>       matriz de validação contra o Power BI (valores, indicadores, descrições e estrutura), o
                             diagnóstico de cada valor que não bate e o parecer; o catálogo é lido só pela API
  refazer    <apelido>       relê a origem com as correções de decisoes.yml, consulta (warehouse) e homologa de novo;
                             no máximo 3 rodadas sem o sim do dono (--mais)
  apresentar <apelido> [--ficticio] [--subir "A,B"] [--descer "C"]   leva os números já consultados ao formato da apresentação e
                             mostra os indicadores; não consulta nada. Depois, `paineis_html/apresentacao.py gerar`
  publicar   <apelido>       só mostra o comando que cria o painel AI/BI; quem decide rodar é a pessoa
  escopo     <apelido> [--pagina original|organizado|executivo|detalhado]   aplica escopo.yml (o relatório inteiro ou só o que
                             está marcado, indicadores e visuais novos) e gera de novo, sem reler o arquivo
  ficticio   <apelido> [--linhas N] [--volumes 10000,1000000] [--destino catalogo.schema]   sem acesso à origem: inventa
                             dados que respeitam o modelo, mostra o relatório com números e simula volume, tudo nesta máquina
  exemplo                    o Power BI deste projeto com dados fictícios, para ver o resultado antes de usar o seu
  testar [--exigir-contas]   testes sem rede; com a opção, ou no GitHub Actions, reprova se o DuckDB faltar

Opções: --modelo <arquivo ou link>  quando o relatório está separado do modelo · --perfil e --warehouse do Databricks
A saída fica em specs/.local/powerbi/<apelido>/, fora do Git. O que o tradutor não resolve vai para PENDENCIAS.md, e a
resposta, para decisoes.yml: rode `tudo` de novo e ela entra, marcada como "traduzido pelo agente"."""
from __future__ import annotations

import collections
import csv
import datetime as dt
import hashlib
import json
import os
import pathlib
import re
import shutil
import sys
import tempfile
import time
import zipfile

import yaml

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parent
for p in (AQUI, RAIZ / "governanca"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
import conexao  # noqa: E402
import dax  # noqa: E402
import desenho as Q  # noqa: E402
import escopo as S  # noqa: E402
import leitor  # noqa: E402
import padroes_pii  # noqa: E402
import proximo  # noqa: E402
import tela as TL  # noqa: E402

SAIDA = RAIZ / "specs" / ".local" / "powerbi"
EXEMPLO = AQUI / "exemplo"
MAX_LINHAS = 50_000
MAX_COMBINACOES = 800      # combinações de filtro e período que cada consulta do HTML leva, além de um filtro por vez; `consultar --combinacoes 0` desliga
PRONTAS = "consultas_prontas.jsonl"
VAZIOS = ("vazio", "em branco")            # o que a pessoa escreve quando o Power BI não mostra número
DOCUMENTO = 10_000_000                     # inteiro a partir daqui, numa coluna de dado pessoal, é o documento e não uma contagem
SO_LEITURA = re.compile(r"^\s*(SELECT|WITH)\b", re.I)
ESCRITA = re.compile(r"\b(INSERT|UPDATE|DELETE|MERGE|CREATE|DROP|ALTER|TRUNCATE|GRANT|REVOKE|COPY|OPTIMIZE|VACUUM|CALL|REFRESH|SET|USE)\b", re.I)
DECISOES = """# Respostas às pendências (PENDENCIAS.md). Só entra o que você preencher; tudo aqui sai marcado para conferência.
# medidas:   {"Nome da medida": {dax: "a mesma conta com funções que o tradutor conhece", motivo: "..."}}
# fontes:    {"Tabela do modelo": {sql: "SELECT ... com as colunas com o nome do modelo", motivo: "..."}}
# filtros:   {"Tabela[Coluna]": {dax: "'Tabela'[Coluna] >= TODAY() - 30", motivo: "..."}}   ou {ignorar: true, motivo: "..."}
#            filtro de datas da tela: {"Tabela[Coluna]": {de: 2026-01-01, ate: 2026-03-31, motivo: "..."}}, para abrir em outro período ou quando a leitura não entendeu o do original
# visuais:   {"Página/Título": {limite: 10, motivo: "Top 10 pela medida"}}   ou {sql: "SELECT ...", motivo: "..."}   ou {ignorar: true, motivo: "..."}
# aceites:   {"<id da HOMOLOGACAO.csv>": {motivo: "...", aprovado_por: "nome do dono", classe: "defeito no antigo"}}   só o dono escreve; o agente propõe e não aceita
"""


def grava(f: pathlib.Path, txt: str):
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(txt, encoding="utf-8")


def onde(p: pathlib.Path) -> str:
    return (p.relative_to(RAIZ) if p.is_relative_to(RAIZ) else p).as_posix()


def limpa(s) -> str:
    return re.sub(r"\s+", " ", str(s if s is not None else "")).replace("|", "\\|").strip()


# ---------- documentos ----------

def doc_linhagem(inv, plano) -> str:
    m = inv["modelo"]
    o = [f"# Linhagem · {plano['nome']}", "", "Do visual à tabela do Databricks. As medidas seguem as que elas chamam.", "", "## Tabelas do modelo e origem no Databricks", "",
         "| Tabela do modelo | Origem | Conector | Filtros e renomes na carga | Pendência |", "|---|---|---|---|---|"]
    for n, t in m["tabelas"].items():
        r = t.get("origem") or {}
        fi = "; ".join([f"{c} {op} {v}" for c, op, v in r.get("filtros", [])] + [f"{b} → {a}" for a, b in r.get("renomes", {}).items()])
        o.append(f"| {limpa(n)} | {limpa(r.get('objeto') or ('SQL próprio' if r.get('sql') else '—'))} | {limpa(r.get('conector'))} | {limpa(fi) or '—'} | {limpa('; '.join(r.get('pendencias', []))) or '—'} |")
    o += ["", "## Do visual às colunas", "", "| Página | Visual | Medidas | Tabelas lidas | Colunas usadas |", "|---|---|---|---|---|"]
    for pg in inv["relatorio"]["paginas"]:
        for v in pg["visuais"]:
            cs = [c for x in v["papeis"].values() for c in x if c["t"] != "?"]
            if not cs:
                continue
            md, tb, cl = [], [], []
            for c in cs:
                if c["t"] == "med":
                    d = Q.dependencias(m, c["nome"])
                    for a, b in ((md, d["medidas"]), (tb, d["tabelas"]), (cl, d["colunas"])):
                        a += [x for x in b if x not in a]
                else:
                    tb += [c["tabela"]] if c["tabela"] not in tb else []
                    k = f"{c['tabela']}[{c['nome']}]"
                    cl += [k] if k not in cl else []
            reais = [(m["tabelas"].get(t, {}).get("origem") or {}).get("objeto") or t for t in tb]
            o.append(f"| {limpa(pg['titulo'])} | {limpa(v['titulo'] if isinstance(v['titulo'], str) and v['titulo'] else v['tipo'])} | {limpa(', '.join(md)) or '—'} | {limpa(', '.join(reais))} | {limpa(', '.join(cl))} |")
    return "\n".join(o) + "\n"


def doc_modelo(inv, plano) -> str:
    m = inv["modelo"]
    med = [(t, n, x) for t, tt in m["tabelas"].items() for n, x in tt["medidas"].items()]
    usadas = {d for pg in inv["relatorio"]["paginas"] for v in pg["visuais"] for c in [*(c for x in v["papeis"].values() for c in x), *([v["subtitulo"]] if isinstance(v["subtitulo"], dict) else [])]
              if c["t"] == "med" for d in Q.dependencias(m, c["nome"])["medidas"]}
    o = [f"# Modelo semântico · {plano['nome']}", "", f"{len(m['tabelas'])} tabelas, {len(med)} medidas ({len(usadas)} usadas no relatório) e {len(m['relacoes'])} relações.", "", "## Relações", "",
         "| De (muitos) | Para (um) | Ativa | Filtra nos dois sentidos |", "|---|---|---|---|"]
    o += [f"| {limpa('.'.join(r['de']))} | {limpa('.'.join(r['para']))} | {'sim' if r['ativa'] else 'não'} | {'sim' if r['dois_lados'] else 'não'} |" for r in m["relacoes"]]
    o += ["", "## Medidas", "", "| Medida | Tabela | Usada | Formato | DAX |", "|---|---|---|---|---|"]
    o += [f"| {limpa(n)} | {limpa(t)} | {'sim' if n in usadas else 'não'} | {limpa(x['formato']) or '—'} | `{limpa(x['dax']).replace('`', chr(39))}` |" for t, n, x in med]
    calc = [(t, n, c) for t, tt in m["tabelas"].items() for n, c in tt["colunas"].items() if c["dax"]]
    if calc:
        o += ["", "## Colunas calculadas", "", "| Coluna | DAX |", "|---|---|"] + [f"| {limpa(t)}[{limpa(n)}] | `{limpa(c['dax']).replace('`', chr(39))}` |" for t, n, c in calc]
    if m.get("papeis"):
        o += ["", "## Segurança por linha (RLS)", "", "**Os papéis abaixo não são migrados.** Recrie cada regra no Unity Catalog (filtro de linha na tabela) antes de abrir o relatório novo a alguém.", "",
              "| Papel | Tabela | Regra em DAX |", "|---|---|---|"] + [f"| {limpa(p.get('papel'))} | {limpa(p.get('tabela'))} | `{limpa(p.get('dax')).replace('`', chr(39))}` |" for p in m["papeis"]]
    return "\n".join(o) + "\n"


ROTULO = {"kpi": "número", "linha": "linha", "area": "área", "barra": "colunas", "barra_h": "barras", "pizza": "pizza", "dispersao": "dispersão", "tabela": "tabela", "matriz": "matriz", "texto": "texto", "filtro": "filtro",
          "tendencia": "número com tendência", "cascata": "cascata", "calor": "mapa de calor", "meta": "barra com meta", "multiplos": "gráficos lado a lado"}


def doc_fidelidade(plano, notas, avisos) -> str:
    c = contagem(plano)
    o = [f"# Fidelidade · {plano['nome']}", "", f"De {c['total']} visuais com conteúdo: {c['igual']} iguais, {c['trocado']} com troca, {c['agente']} traduzidos pelo agente (a conferir) e {c['pendente']} pendentes."
         + (f" Novos, que não existem no Power BI: {c['novo']}." if c["novo"] else "") + (f" Fora por escolha em `escopo.yml`: {c['fora']}." if c["fora"] else ""), "",
         "Vale para as três entregas: o destaque cruzado ao clicar num gráfico, o detalhamento (drill) e as dicas personalizadas do Power BI não são migrados. "
         "Cores por regra dentro de tabela também não. Os botões (bookmarks) funcionam dentro da página no HTML e no React; no AI/BI, o que só aparecia por um deles está numa página própria, com o nome dele.", ""]
    if avisos:
        o += ["## Avisos da leitura", ""] + [f"- {a}" for a in avisos] + [""]
    o += ["## Visual por visual", "", "| Página | Visual | No Power BI | Aqui | Situação | Nota |", "|---|---|---|---|---|---|"]
    o += [f"| {limpa(f['pagina'])} | {limpa(f['visual'])} | {limpa(f['de'])} | {ROTULO.get(f['para'], f['para'])} | {f['estado']} | {limpa(f['nota']) or '—'} |" for f in plano["fidelidade"]]
    o += ["", "## O que muda só no AI/BI", ""] + ([f"- {n}" for n in notas] or ["Nada além do que está na tabela."])
    return "\n".join(o) + "\n"


def contagem(plano) -> dict:
    fs = [f for f in plano["fidelidade"] if f["estado"] not in (Q.FORA, Q.ESCOLHA, Q.NOVO) and not f.get("novo")]
    n = lambda e: sum(f["estado"] == e for f in fs)        # noqa: E731
    return {"total": len(fs), "igual": n(Q.IGUAL), "trocado": n(Q.TROCADO), "agente": n(Q.AGENTE), "pendente": n(Q.PENDENTE),
            "novo": sum(bool(f.get("novo")) for f in plano["fidelidade"]), "fora": sum(f["estado"] == Q.ESCOLHA for f in plano["fidelidade"])}


def doc_pendencias(plano, inv) -> str:
    o = [f"# Pendências · {plano['nome']}", "", "O que o tradutor não converteu com certeza. Cada item espera uma resposta em `decisoes.yml`; depois, rode `tudo` de novo.", ""]
    pend = [f for f in plano["fidelidade"] if f["estado"] == Q.PENDENTE]
    for f in pend:
        o.append(f"- **{f['pagina']}/{f['visual']}** ({f['de']}): {f['nota']}")
        med = next((c for pg in inv["relatorio"]["paginas"] if pg["titulo"] == f["pagina"] for v in pg["visuais"] if v["titulo"] == f["visual"] for x in v["papeis"].values() for c in x if c["t"] == "med"), None)
        if med:
            for n in Q.dependencias(inv["modelo"], med["nome"])["medidas"]:
                x = next(t["medidas"][n]["dax"] for t in inv["modelo"]["tabelas"].values() if n in t["medidas"])
                o.append(f"  - `{n}` = `{limpa(x).replace('`', chr(39))[:400]}`")
    if not pend:
        o.append("Nenhuma.")
    return "\n".join(o) + "\n"


# ---------- matriz ----------

def matriz(inv, plano, notas) -> tuple[dict, str]:
    """Notas de 0 a 3 por critério. As que dependem do relatório saem do que foi lido; as outras são fixas e explicadas."""
    c, m = contagem(plano), inv["modelo"]
    feito = (c["total"] - c["pendente"]) / max(1, c["total"])
    nota = lambda x: 3 if x >= .95 else 2 if x >= .8 else 1 if x >= .5 else 0       # noqa: E731
    perde = sum("subtítulo" in n or "vira" in n or "nível" in n for n in notas) + sum(bool(v.get("total")) for pg in plano["paginas"] for v in pg["visuais"])
    filtros, per = max((len(p["filtros"]) for p in plano["paginas"]), default=0), any(e["periodo"] for e in plano["escolhas"].values())
    rls, vis = bool(m.get("papeis")), c["total"]
    fa = nota(feito * (1 - .5 * min(1, perde / max(1, vis))))
    crit = ["Fidelidade a este relatório", "Filtros deste relatório", "Permissão por pessoa", "Dado em dia", "Manutenção pela área", "Abrir para quem não usa o Databricks", "Custo e esforço para pôr no ar"]
    op = {
        "AI/BI gerado aqui": ([fa, 3, 1 if rls else 2, 3, 3, 2, 3],
                              "Nativo, editável na tela, com agenda e Genie ao lado.", f"Desenho na grade de 12 colunas. Neste relatório, {perde} item(ns) muda(m) (FIDELIDADE.md)."),
        "React (AppKit)": ([nota(feito), 3, 3, 3, 1, 2, 1],
                           "O mais parecido com o original, com filtros combinados e cada pessoa vendo só o que pode.", "É um app: pede computação ligada, deploy e alguém que mexa em código."),
        "HTML": ([nota(feito) if not per else min(2, nota(feito)), 1 if filtros > 1 or per else 2, 0, 1, 1, 3, 3],
                 "Um arquivo que abre em qualquer navegador, até sem rede.", "Retrato do dia; filtros combinados até o limite de linhas, e período por mês ou ano; quem tem o arquivo tem os dados" + (" (e este modelo tem segurança por linha)" if rls else "") + "."),
        "Genie Code /importBI (oficial)": ([2, 2, 2, 3, 3, 2, 2],
                                           "Do próprio Databricks: lê o .pbit (ou só o modelo, em .tmdl), de um a 100 arquivos de um volume, cria o painel e as metric views, e pode conferir com o Power BI ao vivo (prévia).", "Precisa do recurso de IA de parceiros ligado; não lê .pbix nem link; usuários relatam falha em grupos de cálculo, parâmetros de campo e medidas entre fatos; não foi testado aqui com este relatório."),
        "Manter o Power BI sobre o Databricks": ([3, 3, 3, 2, 3, 2, 2],
                                                 "Nada muda para quem usa; segurança por linha e interações continuam.", "Continua a licença e a regra fica em DAX, fora do Unity Catalog."),
    }
    pesos = [3, 2, 3 if rls else 2, 2, 2, 1, 2]
    total = {k: round(sum(a * b for a, b in zip(v[0], pesos)) / (3 * sum(pesos)) * 100) for k, v in op.items()}
    if feito < .7:
        rec, pq = "Manter o Power BI sobre o Databricks", f"só {feito:.0%} dos visuais foram convertidos com certeza; resolva as pendências e rode de novo"
    elif rls:
        rec, pq = "React (AppKit)", "o modelo tem segurança por linha, e o app consulta como a pessoa; recrie a regra no Unity Catalog antes"
    else:
        rec = max(("AI/BI gerado aqui", "React (AppKit)"), key=lambda k: (total[k], k == "AI/BI gerado aqui"))
        pq = "é a entrega daqui com a maior nota para este relatório" + (" e não pede app no ar" if rec.startswith("AI") else "")
    pb = "Manter o Power BI sobre o Databricks"
    fica = f"Se trocar de ferramenta não é uma meta, manter o Power BI fica com {total[pb]} contra {total[rec]}: compare antes de decidir. " if rec != pb and total[pb] >= total[rec] else ""
    o = [f"# Matriz de prós e contras · {plano['nome']}", "", f"**Recomendação: {rec}**, porque {pq}. {fica}O HTML serve de complemento, para mandar uma foto do relatório a alguém.", "",
         "Notas de 0 (não atende) a 3 (atende bem). As duas primeiras linhas saem deste relatório; as outras são uma avaliação do projeto e podem mudar com os pesos da sua empresa.", "",
         "| Critério (peso) | " + " | ".join(op) + " |", "|---|" + "---|" * len(op)]
    for i, k in enumerate(crit):
        o.append(f"| {k} ({pesos[i]}) | " + " | ".join(str(v[0][i]) for v in op.values()) + " |")
    o += ["| **Nota final (0 a 100)** | " + " | ".join(f"**{total[k]}**" for k in op) + " |", "", "| Opção | A favor | Contra |", "|---|---|---|"]
    o += [f"| {k} | {v[1]} | {v[2]} |" for k, v in op.items()]
    o += ["", "## Como escolher", "", "- **A área quer continuar mexendo no painel sozinha:** AI/BI.", "- **O desenho precisa ficar igual, ou cada pessoa vê só a sua parte:** React.",
          "- **Precisa mandar por e-mail ou Teams para quem não tem acesso:** HTML, só se os números puderem sair.", "- **As medidas vão servir a vários painéis e à Genie:** comece pelo `/importBI`, que cria metric views, e use a saída daqui para conferir os números.",
          "- **O relatório depende de detalhamento, indicadores ou visuais personalizados:** mantenha no Power BI, apontado para o Databricks.", "- **A maioria só faz perguntas ao dado:** um espaço Genie sobre as mesmas tabelas pode bastar, sem refazer o painel."]
    return {"recomendacao": rec, "porque": pq, "notas": total}, "\n".join(o) + "\n"


# ---------- comandos ----------

def gerar(inv: dict, pasta: pathlib.Path, decisoes: dict | None = None, dados: dict | None = None) -> dict:
    e = S.ler(pasta)
    if S.intocado(e):
        grava(pasta / S.ARQUIVO, S.modelo_yml(inv))
    original, inv = inv, S.aplicar(inv, e)
    P = Q.Plano(inv, decisoes)
    plano = P.dic()
    if inv["modelo"].get("papeis"):
        plano["por_pessoa"] = True
        inv["avisos"] = list(dict.fromkeys(inv["avisos"] + ["O modelo tem segurança por linha (RLS). Ela não é migrada: recrie a regra no Unity Catalog antes de abrir o relatório novo a alguém."]))
    painel, lugar, notas = Q.aibi(plano)
    veredito, txt = matriz(inv, plano, notas)
    grava(pasta / "LINHAGEM.md", doc_linhagem(inv, plano))
    grava(pasta / "MODELO.md", doc_modelo(inv, plano))
    grava(pasta / "FIDELIDADE.md", doc_fidelidade(plano, notas, inv["avisos"]))
    grava(pasta / "PENDENCIAS.md", doc_pendencias(plano, inv))
    grava(pasta / "MATRIZ.md", txt)
    grava(pasta / "plano.json", json.dumps({**plano, "lugar": lugar, "veredito": veredito}, ensure_ascii=False, indent=1) + "\n")
    grava(pasta / "aibi" / "painel.lvdash.json", json.dumps(painel, ensure_ascii=False, indent=2) + "\n")
    for k, t in Q.react(plano).items():
        grava(pasta / "react" / k, t)
    for n, d in plano["datasets"].items():
        grava(pasta / "sql" / f"{n}.sql", d["sql"] + "\n")
    if not (pasta / "decisoes.yml").exists():
        grava(pasta / "decisoes.yml", DECISOES)
    html(pasta, plano, dados)
    import assessment as A
    _, deriva = A.gravar(pasta, original, plano)
    return {**contagem(plano), "datasets": len(plano["datasets"]), **veredito, "deriva": deriva, "avisos": original["avisos"], "sem_modelo": not original["modelo"]["tabelas"]}


def html(pasta, plano, dados):
    dados = dados or {"gerado_em": None, "datasets": {}, "escolhas": {}}
    plano = json.loads(json.dumps(plano))
    for pg in plano["paginas"]:
        for v in pg["visuais"]:
            if v.get("dataset") in dados.get("bloqueados", {}):
                # a matriz cujo detalhe não pode ir ao arquivo ainda mostra os níveis de cima, que têm consulta própria
                tem = [s for s in v.get("subtotais") or [] if s["linhas"] and s["dataset"] in dados["datasets"]]
                v["cortada" if tem else "pendente"] = dados["bloqueados"][v["dataset"]]
    grava(pasta / "html" / "relatorio.html", Q.html(plano, dados))


class Prontas(dict):
    """As consultas já feitas de uma busca interrompida, em disco: se o programa fecha, a próxima segue daí. Uma linha por
    consulta, gravada na hora. Vale por 12 horas, só para o mesmo perfil e warehouse, e some quando a busca termina. Fica fora do Git, na
    pasta da migração; resultado com dado pessoal não entra."""
    VALE = 12 * 3600

    def __init__(self, arquivo: pathlib.Path, conta: str, relogio=time.time):
        super().__init__()
        self.arquivo, self.conta, self.relogio, self.quando = arquivo, conta, relogio, {}
        for ln in arquivo.read_text(encoding="utf-8").split("\n") if arquivo.exists() else []:
            try:
                x = json.loads(ln)
                if x["conta"] == conta and 0 <= relogio() - x["quando"] < self.VALE:
                    self[x["sql"]], self.quando[x["sql"]] = (x["linhas"], x["ms"]), x["quando"]
            except (ValueError, KeyError, TypeError):
                continue                   # a linha cortada quando o programa parou no meio da gravação
        self.lidas = len(self)

    def gravar(self, sql):
        if sql in self.quando:
            return
        self.quando[sql] = self.relogio()
        with self.arquivo.open("a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps({"conta": self.conta, "quando": self.quando[sql], "sql": sql, "linhas": self[sql][0], "ms": self[sql][1]}, ensure_ascii=False) + "\n")

    def terminou(self):
        self.arquivo.unlink(missing_ok=True)


def consultar(pasta: pathlib.Path, executar, agora=None, ficticio=False, guardado: dict | None = None, combinar: int | None = None) -> dict:
    """Só leitura. Se a conexão cai no meio, para sem gravar nada: os números de antes continuam. guardado: o que já foi
    consultado nesta tentativa ({sql: (linhas, ms)}), para a próxima seguir de onde parou. Coluna com cara de dado pessoal não entra no HTML: o arquivo não tem controle de acesso."""
    plano = json.loads((pasta / "plano.json").read_text(encoding="utf-8"))
    for n, d in plano["datasets"].items():
        if not SO_LEITURA.match(d["sql_html"]) or ";" in re.sub(r"'(?:[^']|'')*'", "", d["sql_html"]) or ESCRITA.search(re.sub(r"'(?:[^']|'')*'|`[^`]*`", "", d["sql_html"])):
            raise SystemExit(f"{n}: só rodo consulta de leitura (SELECT), uma por vez")
    ds, bloq, tempos, combinar = {}, {}, {}, MAX_COMBINACOES if combinar is None else combinar
    tarefa, guardado = conexao.atual(), {} if guardado is None else guardado
    listas = [p for p, e in plano["escolhas"].items() if not e["periodo"] and not any(map(pessoal, (p, *e.get("campos", []))))]

    def rodar(sql):
        if sql in guardado:
            return "SUCCEEDED", "", *guardado[sql]
        t0 = time.perf_counter()
        estado, erro, linhas = executar(sql)
        t = round((time.perf_counter() - t0) * 1000, 1)
        if estado == "SUCCEEDED":
            guardado[sql] = linhas, t
        return estado, erro, linhas, t

    def fica(sql):                         # só depois de saber que não mostra dado pessoal
        if isinstance(guardado, Prontas):
            guardado.gravar(sql)
    # as opções vêm antes: é com elas que se montam as combinações
    esc, pers, usados = {}, {}, {p for d in plano["datasets"].values() if d.get("tela") for p in d["periodos"]}
    meses = [p for p, e in plano["escolhas"].items() if e["periodo"] and e.get("sql_periodos") and p in usados and combinar]
    passos = len(plano["datasets"]) + len(listas) + len(meses)
    for i, p in enumerate(listas + meses):
        tarefa.passo(i, passos, "Lendo as opções dos filtros")
        tarefa.checar()
        sql = plano["escolhas"][p]["sql" if p in listas else "sql_periodos"]
        if not SO_LEITURA.match(sql):
            raise SystemExit(f"{p}: só rodo consulta de leitura (SELECT), uma por vez")
        estado, erro, linhas, _ = rodar(sql)
        if estado == "SUCCEEDED":
            if p in listas:
                esc[p] = [ln["valor"] for ln in linhas]
            else:
                pers[p] = TL.periodos([ln.get("mes") for ln in linhas])
            fica(sql)
    for i, (n, d) in enumerate(plano["datasets"].items()):
        tarefa.passo(len(listas) + len(meses) + i, passos, "Consultando os números")
        tarefa.checar()
        pess = [c for c in d["campos"] if pessoal(c)]
        if pess:
            bloq[n] = f"tem coluna de dado pessoal ({', '.join(pess)}): veja no React ou no AI/BI, com a permissão de cada um"
            continue
        t = d.get("tela")
        grupos, combos = TL.combinacoes(t["eixos"], esc, pers, plano["escolhas"], combinar) if t and combinar else ([], [])
        sql, estado = TL.preencher(t["sql"], t["eixos"], combos) if grupos else d["sql_html"], ""
        if grupos:
            estado, erro, linhas, tempos[n] = rodar(sql)
        if estado != "SUCCEEDED":          # sem combinação, ou o Databricks não deu conta dela: fica um filtro por vez
            sql, grupos = d["sql_html"], []
            estado, erro, linhas, tempos[n] = rodar(sql)
        if estado != "SUCCEEDED":
            bloq[n] = "a consulta falhou: " + limpa(erro)[:300]
            continue
        base, extra = TL.separar(t["eixos"], grupos, linhas) if grupos else (linhas, [])
        fechados = [f"filtro_{i + 1}" for i, p in enumerate(d["filtros"]) if p in plano["escolhas"] and p not in listas]
        aberta = base                      # filtro por CPF: o valor não aparece na lista da tela, e também não pode ir escondido no arquivo
        base = [ln for ln in base if all(ln[c] == dax.TODOS for c in fechados)]
        if len(base) + len(extra) > MAX_LINHAS:      # as combinações saem antes dos números de sempre
            grupos, extra = [], []
        if len(base) > MAX_LINHAS:
            bloq[n] = f"{len(base)} linhas, acima do limite de {MAX_LINHAS} do HTML: use o React ou o AI/BI"
            continue
        pess = [c for c in d["colunas"][d["chaves"]:] if (pessoal(c) or c in d.get("de_pessoal", {})) and any(_mostra_pessoa(valor(ln[c]), d.get("de_pessoal", {}).get(c, False)) for ln in linhas if pessoal(c) or d["de_pessoal"][c] or isinstance(valor(ln[c]), str))]
        if pess:                           # contagem de CPF inválido é número pequeno e passa; texto ou o próprio documento, não
            bloq[n] = f"mostra dado pessoal ({', '.join(pess)}): veja no React ou no AI/BI, com a permissão de cada um"
            continue
        if len(base) == len(aberta):
            fica(sql)
        k, nums = [f"filtro_{i + 1}" for i in range(len(d["filtros"]))], d["chaves"]
        numeros = lambda ln: [valor(ln[c], j < nums) for j, c in enumerate(d["colunas"])]      # noqa: B023, E731
        ds[n] = {"filtros": d["filtros"], "colunas": d["colunas"], "linhas": [[ln[c] for c in k] + numeros(ln) for ln in base], **({"periodos": d["periodos"]} if d.get("periodos") else {})}
        if grupos:
            ds[n]["combinadas"] = {"eixos": [e["p"] for e in t["eixos"]], "grupos": grupos, "linhas": [ln["eixos_"] + numeros(ln) for ln in extra]}
    com = {p for x in ds.values() for g in x.get("combinadas", {}).get("grupos", []) for p in g}
    pers = {p: [r for r, *_ in vs] for p, vs in pers.items() if p in com}      # período sem número pronto não vira opção na tela
    if isinstance(guardado, Prontas) and guardado.quando and not agora:      # os números valem desde a consulta mais antiga
        agora = dt.datetime.fromtimestamp(min(guardado.quando.values()))
    dados = {"gerado_em": (agora or dt.datetime.now()).strftime("%d/%m/%Y %H:%M"), "datasets": ds, "escolhas": esc, **({"periodos": pers} if pers else {}), "bloqueados": bloq, **({"ficticio": True} if ficticio else {})}
    esquecer_parecer(pasta)
    grava(pasta / "dados.json", json.dumps(dados, ensure_ascii=False, default=str) + "\n")
    import assessment as A
    if not ficticio:                       # o tempo desta máquina não é o do Databricks, e dado inventado não é etapa da migração
        grava(pasta / "tempos.json", json.dumps({"quando": dt.datetime.now().isoformat(timespec="seconds"), "databricks_ms": tempos}, ensure_ascii=False) + "\n")
        A.evento(pasta, "consulta", "ok" if not dados["bloqueados"] else "com bloqueios", consultas=len(dados["datasets"]), bloqueadas=len(dados["bloqueados"]))
    html(pasta, plano, dados)
    modelo_csv(pasta, plano, dados)
    import recortes as R
    R.planilha(pasta)
    return dados


def pessoal(nome: str) -> bool:
    """A regra é uma só, para a migração, o painel e o estúdio: governanca/padroes_pii.py."""
    return padroes_pii.identifica_pessoa(nome)


def _mostra_pessoa(v, direto) -> bool:
    """direto: a medida devolve o próprio campo pessoal, e aí qualquer número conta, também o código pequeno. Se só o nome da coluna avisa,
    pode ser contagem: conta o número do tamanho de um documento. Uma receita filtrada por CPF não é nem um nem outro."""
    return isinstance(v, str) or isinstance(v, (int, float)) and (direto is True or v == int(v) and abs(v) >= DOCUMENTO)


def valor(v, chave=False):
    """A API devolve tudo como texto; medida numérica vira número, categoria fica como veio."""
    if v is None or chave or not isinstance(v, str):
        return float(v) if type(v).__name__ == "Decimal" else v
    return float(v) if re.fullmatch(r"-?\d+(\.\d+)?([eE][+-]?\d+)?", v) else v


def _todos(d):
    """Linhas sem filtro de tela."""
    n = len(d["filtros"])
    return [ln[n:] for ln in d["linhas"] if all(x == dax.TODOS for x in ln[:n])]


def linhas_da_planilha(plano, dados) -> list[dict]:
    """O que a pessoa confere à mão: o total de cada cartão, tabela e matriz; de cada valor de cada visual, o maior ponto; e, da medida que
    só aparece em gráfico ou como texto, 3 pontos (o último, o do meio e o primeiro). Nenhum visual fica sem valor para conferir."""
    out, cobertas, vistos, plano = [], set(), set(), S.so_migrado(plano)
    med = lambda c: (c.get("origem") or {}).get("nome") if (c.get("origem") or {}).get("t") == "med" else None      # noqa: E731
    vs = [(pg["titulo"], v) for pg in plano["paginas"] for v in pg["visuais"]]
    for pg, v in vs:
        n = v.get("total") or v.get("dataset")
        d = dados["datasets"].get(n)
        if not d or not _todos(d) or plano["datasets"][n]["chaves"]:
            continue
        for c in v["colunas"]:
            y = _todos(d)[0][d["colunas"].index(c["nome"])] if c["nome"] in d["colunas"] else None
            if isinstance(y, (int, float)):
                out.append({"pagina": pg, "visual": v["titulo"] or "", "valor": c["rotulo"], "x": y, "dataset": n, "coluna": c["nome"], "chave": []})
                cobertas.add(med(c))
                vistos.add((n, c["nome"]))
    for pg, v, n in [(pg, v, n) for pg, v in vs for n in (v.get("dataset"), v.get("total")) if n]:      # o total da matriz tem uma linha por coluna
        d, tot = dados["datasets"].get(n), " (total)" if n == v.get("total") else ""
        for c in v.get("colunas", []) if d else []:
            m, nk = med(c), plano["datasets"][n]["chaves"]
            j = d["colunas"].index(c["nome"]) if c["nome"] in d["colunas"] else -1
            if j < nk or (n, c["nome"]) in vistos:
                continue
            vistos.add((n, c["nome"]))
            ls = [ln for ln in _todos(d) if ln[j] is not None]
            if not ls:
                out.append({"pagina": pg, "visual": v["titulo"] or "", "valor": c["rotulo"] + tot, "x": None, "dataset": n, "coluna": c["nome"], "chave": []})
                continue
            peso = lambda k: abs(ls[k][j]) if isinstance(ls[k][j], (int, float)) else 0      # noqa: E731
            for k in sorted({len(ls) - 1, len(ls) // 2, 0}, reverse=True) if m and m not in cobertas else [max(range(len(ls)), key=peso)]:
                chave = [str(z) for z in ls[k][:nk]]
                onde = " · ".join(re.sub(r"^(\d{4})-(\d\d)-(\d\d).*$", r"\3/\2/\1", z) for z in chave)
                out.append({"pagina": pg, "visual": v["titulo"] or "", "valor": c["rotulo"] + tot + (f" em {onde}" if onde else ""), "x": ls[k][j], "dataset": n, "coluna": c["nome"], "chave": chave})
            cobertas.add(m)
    donos = {}
    for r in out:                          # dois visuais com o mesmo título: sem o número, um esconderia o outro
        ds = donos.setdefault((r["pagina"], r["visual"], r["valor"]), [])
        ds.append(r)
        if len(ds) > 1:
            r["visual"] = f"{r['visual']} ({len(ds)})".strip()
    return [{**r, "filtros": limpa(Q.contexto(plano, r["dataset"]))} for r in out]


def modelo_csv(pasta, plano, dados):
    """O valor já anotado só continua se foi lido com os mesmos filtros: com outro período, ele compararia coisas diferentes."""
    f, novas = pasta / "CONFERENCIA.csv", linhas_da_planilha(plano, dados)
    antes, agora = {}, {(r["pagina"], r["visual"], r["valor"]): r["filtros"] for r in novas}
    com_periodo = {k for k, r in zip(agora, novas) if any(plano["escolhas"][p].get("conds") for p in plano["datasets"][r["dataset"]].get("periodos", []) if p in plano["escolhas"])}
    if f.exists():
        with f.open(encoding="utf-8-sig", newline="") as a:
            velhas = list(csv.DictReader(a, delimiter=";"))
        for r in velhas:
            k = (r["pagina"], r["visual"], r["valor"])
            if r["power_bi"] and k in agora and (r["filtros"] != agora[k] if r.get("filtros") is not None else k in com_periodo):
                (pasta / "CONFERENCIA.anterior.csv").write_bytes(f.read_bytes())
                continue
            antes[k] = r["power_bi"]
    with f.open("w", encoding="utf-8-sig", newline="") as a:
        w = csv.writer(a, delimiter=";")
        w.writerow(["pagina", "visual", "valor", "databricks", "power_bi", "filtros"])
        for r in novas:
            k = (r["pagina"], r["visual"], r["valor"])
            w.writerow([*k, f"{r['x']:.6f}".rstrip("0").rstrip(".").replace(".", ",") if isinstance(r["x"], (int, float)) else limpa(r["x"] or ""), antes.get(k, ""), r["filtros"]])


def numero(s: str):
    """Número digitado em pt-BR, com R$, % e milhar. O que não dá para ler com certeza é recusado, nunca adivinhado: 34,30 Mi não é 34,3."""
    dito, s = s.strip(), re.sub(r"R\$|US\$|[$€\s]", "", s).replace("\u2212", "-")
    if not s:
        return None, 0
    s = "-" + s[1:-1] if re.fullmatch(r"\([^()-]+\)", s) else s                # negativo entre parênteses
    if re.search(r"\d(mil|mi|bi|tri|k|m|b|t)\.?$", s, re.I):
        raise leitor.Erro(f"“{dito}” está abreviado, e o número inteiro não dá para saber. No Power BI, passe o mouse sobre o visual e escreva o valor completo, por exemplo 34.300.000")
    if not re.fullmatch(r"-?(\d{1,3}(\.\d{3})+|\d+)(,\d+)?%?|-?\d+\.\d+%?", s):
        raise leitor.Erro(f"não entendi “{dito}”. Escreva só o número, por exemplo 1.234,56 ou 12,3%")
    p, s = "%" in s, s.rstrip("%")
    if "," in s:
        s = s.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"-?\d{1,3}(\.\d{3})+", s):
        s = s.replace(".", "")
    casas = len(s.split(".")[1]) if "." in s else 0
    return float(s) / (100 if p else 1), casas + (2 if p else 0)


def _bate(a, b, tol=None) -> bool:
    if a is None or b is None or a == "" or b == "":
        return a in (None, "") and b in (None, "")
    try:
        return abs(float(a) - float(b)) <= (tol if tol is not None else max(1e-6 * abs(float(b)), 1e-6))
    except (TypeError, ValueError):
        return str(a)[:10] == str(b)[:10] if re.match(r"\d{4}-\d\d-\d\d", str(a)) else str(a) == str(b)


def _norma(x) -> str:
    """Chave como texto. O dia sem hora é o mesmo nos dois lados; com hora, continua sendo outro ponto."""
    m = re.fullmatch(r"(\d{4}-\d\d-\d\d)[T ](\d\d:\d\d(?::\d\d)?)(?:\.(\d+))?(?:Z|[+-]\d\d:?\d\d)?", str(x))
    if not m:
        return str(x)
    hora, fr = m[2].ljust(8, "0") if len(m[2]) == 8 else m[2] + ":00", (m[3] or "").rstrip("0")
    return m[1] if hora == "00:00:00" and not fr else f"{m[1]}T{hora}" + (f".{fr}" if fr else "")


def repetidas(d: dict, linhas: list[list]) -> dict:
    """{chave: quantas linhas} das chaves que se repetem. Um cartão só pode ter uma linha."""
    c = collections.Counter(tuple(_norma(x) for x in ln[:d["chaves"]]) for ln in linhas)
    return {k: q for k, q in c.items() if q > 1}


def _repetida(n, d, j, k, a, b) -> dict:
    v = lambda q: f"{q} linha" + ("s" if q != 1 else "")      # noqa: E731
    return {"dataset": n, "coluna": d["colunas"][j], "chave": [str(c) for c in k], "rotulo": d["rotulos"][j], "databricks": v(a), "power_bi": v(b), "igual": False, "repetida": True}


def lado_a_lado(n: str, d: dict, nossas: list[list], certo: list[dict]) -> list[dict]:
    """Junta, pela chave, as linhas do Databricks e as que o Power BI respondeu."""
    nk, nosso, deles, out, norma = d["chaves"], {}, {}, [], _norma
    certo = [ln for ln in certo if any(x is not None for x in list(ln.values())[nk:])]
    ra, rb = repetidas(d, nossas), repetidas(d, [list(ln.values()) for ln in certo])
    for ln in nossas:
        nosso[tuple(norma(x) for x in ln[:nk])] = ln[nk:]
    for ln in certo:
        vs = list(ln.values())
        deles[tuple(norma(x) for x in vs[:nk])] = vs[nk:]
    for k in sorted(set(nosso) | set(deles), key=lambda k: tuple(map(str, k))):
        a, b = nosso.get(k), deles.get(k)
        if k in ra or k in rb:             # comparar só a última linha aprovaria a outra sem olhar
            out += [_repetida(n, d, j, k, ra.get(k, int(a is not None)), rb.get(k, int(b is not None))) for j in range(nk, len(d["colunas"]))]
            continue
        for j, r in enumerate(d["rotulos"][nk:]):
            x, y = a[j] if a else None, b[j] if b else None
            out.append({"dataset": n, "coluna": d["colunas"][nk + j], "chave": [str(c) for c in k], "rotulo": r, "databricks": x, "power_bi": y, "igual": _bate(x, y)})
    return out


def comparar(pasta: pathlib.Path, perguntar=None, tempos: dict | None = None) -> tuple[list[dict], list[str]]:
    """Cada valor do Databricks ao lado do Power BI: [{dataset, coluna, chave, rotulo, databricks, power_bi, igual}] e o que não
    foi conferido. Pelo link, pergunta ao modelo de origem em DAX; pelo arquivo, lê o CONFERENCIA.csv."""
    plano, dados = (json.loads((pasta / f).read_text(encoding="utf-8")) for f in ("plano.json", "dados.json"))
    plano = S.so_migrado(plano)
    comps, fora = [], [f"{n}: {m}" for n, m in dados["bloqueados"].items() if n in plano["datasets"]]
    if perguntar:
        for n, d in plano["datasets"].items():
            if n not in dados["datasets"]:
                continue
            if not d["dax"]:
                fora.append(f"{n}: a pergunta não tem tradução direta para DAX")
                continue
            try:
                import time
                t0 = time.perf_counter()
                certo = perguntar(d["dax"])
                if tempos is not None:
                    tempos[n] = round((time.perf_counter() - t0) * 1000, 1)
            except leitor.Erro as e:
                fora.append(f"{n}: {e}")
                continue
            comps += lado_a_lado(n, d, _todos(dados["datasets"][n]), certo)
    else:
        linha = {(r["pagina"], r["visual"], r["valor"]): r for r in linhas_da_planilha(plano, dados)}
        for n, d in plano["datasets"].items():
            for k, q in repetidas(d, _todos(dados["datasets"][n])).items() if n in dados["datasets"] else ():
                comps += [_repetida(n, d, j, k, q, 1) for j in range(d["chaves"], len(d["colunas"]))]
        with (pasta / "CONFERENCIA.csv").open(encoding="utf-8-sig", newline="") as a:
            achadas = set()
            for r in csv.DictReader(a, delimiter=";"):
                k = (r["pagina"], r["visual"], r["valor"])
                onde = linha.get(k)
                if not onde:                   # planilha de outra leitura
                    fora.append(f"{r['pagina']}/{r['visual']} · {r['valor']}: esta linha não é da última consulta; rode consultar de novo")
                    continue
                achadas.add(k)
                base, dig = {"dataset": onde["dataset"], "coluna": onde["coluna"], "chave": onde["chave"], "rotulo": r["valor"]}, (r["power_bi"] or "").strip()
                if dig.casefold() in VAZIOS:
                    comps.append({**base, "databricks": onde["x"], "power_bi": None, "igual": onde["x"] is None})
                    continue
                if onde["x"] is None:
                    if dig:
                        comps.append({**base, "databricks": None, "power_bi": dig, "igual": False})
                    else:
                        fora.append(f"{r['pagina']}/{r['visual']} · {r['valor']}: sem número no Databricks; se no Power BI também está vazio, escreva vazio")
                    continue
                if not isinstance(onde["x"], (int, float)) and dig:             # medida de texto, como "Sim" e "Não"
                    comps.append({**base, "databricks": r["databricks"], "power_bi": dig, "igual": dig.casefold() == r["databricks"].strip().casefold()})
                    continue
                try:
                    y, casas = numero(dig)
                except leitor.Erro as e:
                    raise leitor.Erro(f"CONFERENCIA.csv, {r['pagina']}/{r['visual']} · {r['valor']}: {e}") from None
                if y is None:
                    fora.append(f"{r['pagina']}/{r['visual']} · {r['valor']}: sem valor anotado")
                else:              # até o arredondamento do que foi digitado
                    comps.append({**base, "databricks": onde["x"], "power_bi": y, "igual": _bate(onde["x"], y, 0.5000001 * 10 ** -casas)})
        fora += [f"{p}/{v} · {x}: a linha não está no CONFERENCIA.csv; rode consultar para ela voltar" for p, v, x in linha if (p, v, x) not in achadas]
    return comps, fora


def conferir(pasta: pathlib.Path, perguntar=None) -> tuple[int, int, list[str], list[str]]:
    """(valores iguais, diferentes, diferenças, o que não foi conferido). perguntar(dax) → linhas do modelo de origem."""
    plano, dados = (json.loads((pasta / f).read_text(encoding="utf-8")) for f in ("plano.json", "dados.json"))
    comps, fora = comparar(pasta, perguntar)
    ok = sum(c["igual"] for c in comps)
    dif = [f"{c['dataset']} {' · '.join(c['chave']) or 'total'} · {c['rotulo']}: Databricks {c['databricks']} × Power BI {c['power_bi']}" for c in comps if not c["igual"]]
    o = [f"# Conferência · {plano['nome']}", "", f"{ok} valores iguais, {len(dif)} diferentes e {len(fora)} não conferidos, em {dt.date.today():%d/%m/%Y}. Os dados do Databricks são de {dados['gerado_em']}.", ""]
    o += ["Se há diferença, veja antes a data da última atualização do Power BI: um modelo importado mostra o dado daquele dia.", ""] if dif else []
    for t, xs in (("Diferenças", dif), ("Não conferidos", fora)):
        o += [f"## {t}", ""] + ([f"- {limpa(x)}" for x in xs[:200]] or ["Nenhum."]) + ([f"- … e mais {len(xs) - 200}"] if len(xs) > 200 else []) + [""]
    grava(pasta / "CONFERENCIA.md", "\n".join(o))
    return ok, len(dif), dif, fora


def perguntador(api: dict, token=leitor.entrar, http=leitor.pedir_http):
    """Pergunta em DAX ao modelo de origem, com o login da pessoa (API Execute Queries, só leitura)."""
    tk = token("https://analysis.windows.net/powerbi/api")

    def perguntar(q):
        st, _, corpo = http("POST", f"{leitor.PBI}/v1.0/myorg{api['grupo']}/datasets/{api['modelo']}/executeQueries", tk, {"queries": [{"query": q}], "serializerSettings": {"includeNulls": True}})
        if st != 200:
            raise leitor.Erro(f"o Power BI respondeu {st} à pergunta em DAX" + (" (precisa de permissão de criação no modelo e da API liberada pelo administrador)" if st in (401, 403) else ""))
        r = json.loads(corpo)["results"][0]
        if r.get("error"):
            raise leitor.Erro("o Power BI não aceitou a pergunta em DAX")
        return r["tables"][0]["rows"]
    return perguntar


def _pedido_do_painel(pasta) -> str:
    """O painel num arquivo que o CLI lê sozinho: `$(cat ...)` perde as aspas do JSON no PowerShell."""
    f = pasta / "aibi" / "publicar.json"
    grava(f, json.dumps({"serialized_dashboard": (pasta / "aibi" / "painel.lvdash.json").read_text(encoding="utf-8")}, ensure_ascii=False) + "\n")
    return f.relative_to(RAIZ).as_posix() if f.is_relative_to(RAIZ) else f.as_posix()


def executor(perfil=None, warehouse=None):
    """A mesma conexão da tela: tenta de novo se cair, e cancela no Databricks o que passou do prazo. Uma consulta que falha não para as outras."""
    import sql_util
    sql_util.PERFIL, sql_util.WAREHOUSE = perfil or sql_util.PERFIL, warehouse or sql_util.WAREHOUSE

    def rodar(sql):
        try:
            return conexao.executar(sql)
        except conexao.Demorou as e:
            return "FAILED", str(e), []
        except conexao.Falha:
            raise                          # sem conexão, login ou cota, as outras também falhariam
        except RuntimeError as e:
            return "FAILED", str(e), []
    return rodar


def buscar(pasta: pathlib.Path, perfil=None, warehouse=None, rodar=None, combinar=None) -> dict:
    """`consultar` pela linha de comando, com o que já ficou pronto guardado em disco."""
    import sql_util
    rodar = rodar or executor(perfil, warehouse)
    prontas = Prontas(pasta / PRONTAS, f"{sql_util.PERFIL}|{sql_util.WAREHOUSE}")
    if prontas.lidas:
        print(f"{prontas.lidas} consulta(s) já estavam prontas de uma busca interrompida: sigo daí. Para começar do zero, apague {PRONTAS} em {onde(pasta)}")
    try:
        d = consultar(pasta, rodar, guardado=prontas, combinar=combinar)
    except (conexao.Falha, KeyboardInterrupt) as e:
        raise SystemExit(f"{e or 'Interrompido.'} {len(prontas.quando)} consulta(s) pronta(s) guardada(s) por 12 horas: rode de novo, e a busca segue daí") from None
    prontas.terminou()
    return d


def impressao(caminho) -> dict | None:
    """Que arquivo foi lido: nome, tamanho, data e sha256. Dois arquivos com o mesmo nome e conteúdo diferente deixam de se confundir. Link não tem."""
    p = pathlib.Path(str(caminho or "")).expanduser()
    try:
        if not caminho or not p.exists():
            return None
        h, tam, novo = hashlib.sha256(), 0, 0.0
        for f in [p] if p.is_file() else sorted(x for x in p.rglob("*") if x.is_file() and ".pbi" not in x.parts and x.name != ".DS_Store"):
            if p.is_dir():
                h.update(f"\0{f.relative_to(p).as_posix()}\0{f.stat().st_size}\0".encode())
            with f.open("rb") as a:
                while b := a.read(1 << 20):
                    h.update(b)
            tam, novo = tam + f.stat().st_size, max(novo, f.stat().st_mtime)
    except OSError:
        return None
    return {"nome": p.name, "bytes": tam, "modificado": dt.datetime.fromtimestamp(novo).strftime("%d/%m/%Y %H:%M") if novo else "", "sha256": h.hexdigest()}


def catalogo_cli(perfil=None):
    """Descrição de tabela e colunas no Unity Catalog, só pela API (sem warehouse, sem cota)."""
    import subprocess

    def ler(objeto):
        r = subprocess.run(["databricks", "tables", "get", objeto, "-o", "json"] + (["--profile", perfil] if perfil else []), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        if r.returncode:
            raise leitor.Erro((r.stderr or r.stdout).strip()[:200] or "o catálogo não respondeu")
        t = json.loads(r.stdout)
        return {"comentario": t.get("comment") or "", "colunas": {c["name"]: c.get("comment") or "" for c in t.get("columns", [])}}
    return ler


def sondas(pasta, perguntar=None, executar=None) -> dict:
    """Último dia com dado dos dois lados, pela tabela de datas do modelo: explica diferença de dados de dias diferentes."""
    inv = json.loads((pasta / "inventario.json").read_text(encoding="utf-8"))
    out = {}
    for n, t in inv["modelo"]["tabelas"].items():
        chave = next((c for c, x in t["colunas"].items() if x.get("chave") or (x.get("tipo") or "").lower().startswith("date")), None)
        if not t.get("data") or not chave:
            continue
        obj, fonte = (t.get("origem") or {}).get("objeto"), t["colunas"][chave].get("fonte") or chave
        try:
            if perguntar:
                r = perguntar(f"EVALUATE ROW(\"d\", MAX('{n.replace(chr(39), chr(39) * 2)}'[{chave}]))")
                out["pbi_ultima_data"] = next(iter(r[0].values())) if r else None
            if executar and obj and SO_LEITURA.match(f"SELECT max(`{fonte}`) AS d FROM {obj}"):
                st, _, ls = executar(f"SELECT max(`{fonte}`) AS d FROM {obj}")
                out["db_ultima_data"] = ls[0]["d"] if st == "SUCCEEDED" and ls else None
        except Exception:          # noqa: BLE001 — a sonda só explica; sem ela, o diagnóstico segue pelos números
            pass
        break
    return out


def homologar_pasta(pasta, perguntar=None, catalogo=None, executar=None, rodada=None):
    import homologar as H
    tempos = {}
    comps, fora = comparar(pasta, perguntar, tempos)
    import assessment as A
    dz = A.desempenho(pasta, tempos, rodada)
    dec = yaml.safe_load((pasta / "decisoes.yml").read_text(encoding="utf-8")) if (pasta / "decisoes.yml").exists() else {}
    import recortes as R
    p, itens = H.homologar(pasta, comps, fora, catalogo, (dec or {}).get("aceites"), sondas(pasta, perguntar, executar) if (perguntar or executar) else {}, rodada, H.itens_desempenho(dz), R.comparar(pasta, perguntar))
    A.evento(pasta, "homologacao", p, rodada=rodada, reprovados=sum(i["resultado"] == H.REPROVADO for i in itens), nao_conferidos=sum(i["resultado"] == H.NAO_CONFERIDO for i in itens))
    return p, itens


def validar(pasta: pathlib.Path, perfil=None, executar=None):
    """Uma rodada de homologação: religa a origem ao Unity Catalog e compara com o Power BI. É a mesma na linha de comando e na tela."""
    rod = json.loads((pasta / "rodadas.json").read_text(encoding="utf-8")) if (pasta / "rodadas.json").exists() else []
    api = json.loads((pasta / "inventario.json").read_text(encoding="utf-8")).get("api")
    import catalogo_uc as C
    C.ligar_pasta(pasta, perfil)
    return homologar_pasta(pasta, perguntador(api) if api and api.get("modelo") else None, catalogo_cli(perfil), executar, len(rod) + 1)


def esquecer_parecer(pasta: pathlib.Path):
    """O parecer vale só para os números que ele comparou: com leitura ou consulta nova, sai. O histórico fica em rodadas.json."""
    for f in ("homologacao.json", "HOMOLOGACAO.md", "HOMOLOGACAO.csv"):
        (pasta / f).unlink(missing_ok=True)


def reescopo(pasta: pathlib.Path, pagina=None) -> dict:
    """Aplica escopo.yml ao relatório já lido. Os números e o parecer de antes saem: valiam para outra escolha."""
    inv = json.loads((pasta / "inventario.json").read_text(encoding="utf-8"))
    if pagina:
        if pagina not in S.MODELOS:
            raise SystemExit(f"--pagina é uma de {', '.join(S.MODELOS)}")
        if not (pasta / S.ARQUIVO).exists():
            grava(pasta / S.ARQUIVO, S.modelo_yml(inv))
        t = (pasta / S.ARQUIVO).read_text(encoding="utf-8")
        t = re.sub(r"(?m)^modelo:.*$", f"modelo: {pagina}", t) if re.search(r"(?m)^modelo:", t) else f"modelo: {pagina}\n{t}"
        grava(pasta / S.ARQUIVO, t)
    S.aplicar(inv, S.ler(pasta))                          # erro no arquivo aparece antes de apagar qualquer coisa
    dec = ler_decisoes(pasta)
    limpar_leitura(pasta)
    return gerar(inv, pasta, dec)


def limpar_leitura(pasta: pathlib.Path):
    """Números e conferência de uma leitura ou escolha anterior não valem para esta."""
    esquecer_parecer(pasta)
    for f in ("dados.json", "tempos.json", "CONFERENCIA.md", "catalogo_uc.json", "recortes.json", "MAPA.md", "mapa.html", PRONTAS):
        (pasta / f).unlink(missing_ok=True)
    for d in ("react", "sql", "ficticio"):
        shutil.rmtree(pasta / d, ignore_errors=True)


def ler_decisoes(pasta: pathlib.Path) -> dict:
    dec = {}
    if (pasta / "decisoes.yml").exists():
        dec = yaml.safe_load((pasta / "decisoes.yml").read_text(encoding="utf-8")) or {}
        for grupo, itens in dec.items():
            if grupo == "aceites":
                continue
            if grupo not in ("medidas", "fontes", "filtros", "visuais"):
                raise SystemExit(f"decisoes.yml: não conheço '{grupo}'")
            for k, x in (itens or {}).items():
                if not isinstance(x, dict) or not x.get("motivo"):
                    raise SystemExit(f"decisoes.yml: {grupo}/{k} precisa de um motivo")
    return dec


def pedido_comando(origem, nome) -> str:
    p = pathlib.Path(str(origem))
    if p.is_absolute() and p.parent.resolve() == pathlib.Path(tempfile.gettempdir()).resolve():
        origem = "<arquivo do relatório>"          # enviado pela tela: a cópia temporária já não existe
    return f'python3 powerbi_migracao/migrar.py tudo "{origem}" --nome {Q.apelido(nome)} --modelo "<arquivo do modelo>"'


def tudo(origem, nome, modelo=None, titulo=None) -> tuple[pathlib.Path, dict]:
    pasta = SAIDA / Q.apelido(nome)
    dec = ler_decisoes(pasta)
    inv = leitor.ler(origem, modelo)
    inv["nome"] = titulo or inv["nome"]
    inv["arquivos"] = {k: x for k, c in (("relatório", origem), ("modelo", modelo)) if (x := impressao(c))}
    grava(pasta / "origem.json", json.dumps({"origem": str(origem), "modelo": modelo, "titulo": titulo, "arquivos": inv["arquivos"], "programa": proximo.versao()}, ensure_ascii=False) + "\n")     # para o `refazer`
    limpar_leitura(pasta)
    grava(pasta / "inventario.json", json.dumps(inv, ensure_ascii=False, indent=1, default=str) + "\n")
    r = gerar(inv, pasta, dec)
    import assessment as A
    import pedido
    (pasta / "O_QUE_PEDIR.md").unlink(missing_ok=True)
    if r["sem_modelo"]:
        grava(pasta / "O_QUE_PEDIR.md", pedido.documento(inv["nome"], [{"nome": inv["nome"], "inv": inv, "comando": pedido_comando(origem, nome)}]))
    elif (f := pedido.faltam(inv)):
        r["avisos"].append(f"O modelo não tem {len(f)} campo(s) que o relatório usa: {', '.join(f[:8])}{' e outros' if len(f) > 8 else ''}. Confira se é o modelo certo e a versão certa; "
                           "medida criada dentro do próprio relatório também aparece aqui.")
    A.evento(pasta, "leitura", "origem mudou desde a baseline" if r["deriva"] else "ok", visuais=r["total"], pendentes=r["pendente"], consultas=r["datasets"])
    import melhorias
    melhorias.atualizar(pasta)
    return pasta, r


def exemplo():
    """O Power BI de negócio deste projeto, com dados fictícios rodados no DuckDB."""
    import prova
    inv = leitor.ler(str(prova.PBIP / "pos_venda_negocio.pbip"))
    inv["nome"] = "Pós-venda · negócio (exemplo fictício)"
    r = gerar(inv, EXEMPLO)
    con = prova.conexao(prova.dados_ficticios())

    def rodar(sql):
        c, ls = prova.rodar(con, sql)
        return "SUCCEEDED", "", [dict(zip(c, (str(x) if isinstance(x, dt.date) else x for x in ln))) for ln in ls]
    dados = consultar(EXEMPLO, rodar, dt.datetime(2026, 12, 17, 8))
    dados["ficticio"] = True
    html(EXEMPLO, json.loads((EXEMPLO / "plano.json").read_text(encoding="utf-8")), dados)
    for f in ("dados.json", "CONFERENCIA.csv", "decisoes.yml", "plano.json", "eventos.jsonl", "assessment.json", "tempos.json", "desempenho.json", "DESEMPENHO.md", S.ARQUIVO):      # fica só o que se lê; `tudo` gera o resto
        (EXEMPLO / f).unlink(missing_ok=True)
    for d in ("react", "sql"):
        shutil.rmtree(EXEMPLO / d, ignore_errors=True)
    return r


def main(args=None) -> int:
    args = list(sys.argv[1:] if args is None else args)
    op = {}
    for k in ("--nome", "--modelo", "--perfil", "--warehouse", "--analisador", "--pagina", "--linhas", "--volumes", "--destino", "--subir", "--descer", "--por", "--itens", "--motivo", "--evidencia"):
        if k in args:
            i = args.index(k)
            op[k[2:]] = args[i + 1] if i + 1 < len(args) else sys.exit(f"falta o valor de {k}")
            del args[i:i + 2]
    cmd, alvo = (args + [None, None])[:2]
    try:
        if cmd == "tudo" and alvo:
            nome = op.get("nome") or sys.exit("dê um apelido com --nome (ele vira a pasta de saída; não use o nome real da base)")
            pasta, r = tudo(alvo, nome, op.get("modelo"))
            rel = pasta.relative_to(RAIZ)
            print(f"{r['total']} visuais: {r['igual']} iguais, {r['trocado']} com troca, {r['agente']} pelo agente, {r['pendente']} pendentes · {r['datasets']} consultas")
            import assessment as A
            print("big numbers: " + " · ".join(f"{v} {k}" for k, v, _ in A.big_numbers(json.loads((pasta / "assessment.json").read_text(encoding="utf-8")))) + " (ASSESSMENT.md)")
            for a in r["avisos"]:
                print(f"AVISO: {a}")
            if r["novo"] or r["fora"]:
                print(f"escopo.yml: {r['fora']} fora por escolha, {r['novo']} novos")
            for d in r["deriva"]:
                print(f"ATENÇÃO, origem mudou desde a baseline: {d}")
            print(f"recomendação: {r['recomendacao']} ({r['porque']})\nsaída: {rel}")
            con = json.loads((pasta / "assessment.json").read_text(encoding="utf-8"))["fontes no Databricks"]["conectores"]
            print(f"origem: {con.get('Databricks', 0)} de {sum(con.values())} tabelas leem o Databricks" + (f"; ligue ao Unity Catalog com `migrar.py linhagem {pasta.name}` (só API)" if con.get("Databricks") else ""))
            print("NEXT=" + (f"peça o modelo: a lista está em {rel}/O_QUE_PEDIR.md; depois rode tudo de novo com --modelo" if r["sem_modelo"] else "PENDENCIAS.md: responda em decisoes.yml e rode tudo de novo" if r["pendente"] else f"consultar {pasta.name} (usa o warehouse: peça o sim do dono)"))
            return 0
        if cmd == "lote" and alvo:
            import lote
            nome = op.get("nome") or sys.exit("dê um apelido ao lote com --nome")
            return lote.rodar(alvo, nome)
        if cmd == "proximo":
            return proximo.rodar(SAIDA, Q.apelido(alvo) if alvo else None)
        if cmd == "observar":
            import assessment as A
            ls = A.observar(SAIDA, [Q.apelido(alvo)] if alvo else None)
            print(f"{len(ls)} relatório(s) · {sum(x['parecer'].startswith('HOMOLOGADO') for x in ls)} homologado(s) · OBSERVABILIDADE.md e observabilidade.html em {SAIDA.relative_to(RAIZ)}")
            return 0
        if cmd == "assessment" and alvo:
            import assessment as A
            pasta = SAIDA / Q.apelido(alvo)
            if not (pasta / "inventario.json").exists():
                sys.exit(f"não achei {alvo}: rode `tudo` antes")
            inv, plano = (json.loads((pasta / f).read_text(encoding="utf-8")) for f in ("inventario.json", "plano.json"))
            b, deriva = A.gravar(pasta, inv, plano, "--nova-baseline" in args)
            for k, v, d in A.big_numbers(b):
                print(f"{k:<12} {v:>6}  {d}")
            print("\n".join(f"origem mudou: {x}" for x in deriva) or "origem igual à baseline")
            return 0
        if cmd == "melhorias" and alvo:
            import melhorias
            no_novo = "--no-novo" in args
            return melhorias.comando(SAIDA / Q.apelido(alvo), [a for a in args[2:] if a != "--no-novo"], {**op, "no_novo": no_novo})
        if cmd == "linhagem" and alvo:
            import catalogo_uc as C
            pasta = SAIDA / Q.apelido(alvo)
            if not (pasta / "inventario.json").exists():
                sys.exit(f"não achei {alvo}: rode `tudo` antes")
            r = C.ligar_pasta(pasta, op.get("perfil"))
            import melhorias
            melhorias.atualizar(pasta)
            print("\n".join(C.resumo(r)) + "\nLINHAGEM.md e ASSESSMENT.md")
            for x, u in r["objetos"].items():
                if not u["achado"] or u["linhagem_erro"]:
                    print(f"- {x}: {u.get('erro') or 'linhagem não lida: ' + u['linhagem_erro']}")
            for n, t in r["tabelas"].items():
                if t["ausentes"]:
                    print(f"- {n}: colunas que não existem no objeto: {', '.join(t['ausentes'])}")
            return 0 if C.completo(r) else 1
        if cmd == "mapa" and alvo:
            import mapa
            pasta = SAIDA / Q.apelido(alvo)
            if not (pasta / "inventario.json").exists():
                sys.exit(f"não achei {alvo}: rode `tudo` antes")
            try:
                d = mapa.gravar(pasta)
            except ValueError as e:
                sys.exit(f"sem mapa: {e}")
            print(f"{len(d['tabelas'])} tabelas, {len(d['relacoes'])} relações: " + ", ".join(f"{n} {s}" for s, n in mapa.resumo(d).items()))
            print("".join(f"AVISO: {a}\n" for a in mapa.avisos(d)) + f"NEXT=abra {onde(pasta / 'mapa.html')}; a lista está em MAPA.md")
            return 0
        if cmd == "desempenho" and alvo:
            import assessment as A
            pasta = SAIDA / Q.apelido(alvo)
            if not (pasta / "plano.json").exists():
                sys.exit(f"não achei {alvo}: rode `tudo` antes")
            if op.get("analisador"):
                an = A.ler_analisador(pathlib.Path(op["analisador"]).expanduser().read_text(encoding="utf-8-sig"))
                grava(pasta / "analisador.json", json.dumps(an, ensure_ascii=False) + "\n")
            r = A.desempenho(pasta)
            print(f"total: Power BI {A._ms(r['total']['power_bi_ms'])} · Databricks {A._ms(r['total']['databricks_ms'])}" + ("" if r["total"]["ganho_pct"] is None else f" · ganho {r['total']['ganho_pct']}%") + " · DESEMPENHO.md")
            if not r["fonte_power_bi"]:
                print("Power BI sem tempo: rode `homologar` pelo link ou passe --analisador <exportação do Performance Analyzer>")
            return 0
        if cmd in ("escopo", "ficticio") and alvo:
            pasta = SAIDA / Q.apelido(alvo)
            if not (pasta / "inventario.json").exists():
                sys.exit(f"não achei {alvo}: rode `tudo` antes")
            if cmd == "escopo":
                r = reescopo(pasta, op.get("pagina"))
                print(f"{r['total']} visuais migrados, {r['fora']} fora por escolha, {r['novo']} novos, {r['pendente']} pendentes · {r['datasets']} consultas\n"
                      f"edite {onde(pasta / S.ARQUIVO)} e rode de novo para mudar a escolha")
                return 0
            import ficticio as F
            num = lambda s: int(re.sub(r"[._]", "", s)) if re.fullmatch(r"[\d._]+", s.strip()) else sys.exit(f"não entendi o número {s}")      # noqa: E731
            inv, dec = json.loads((pasta / "inventario.json").read_text(encoding="utf-8")), ler_decisoes(pasta)
            r = F.rodar(pasta, inv, dec, linhas=num(op.get("linhas", str(F.LINHAS))), volumes=[num(v) for v in op["volumes"].split(",")] if op.get("volumes") else (), destino=op.get("destino"))
            print(f"DADOS FICTÍCIOS: {r['tabelas']} tabelas criadas, {r['consultas']} consultas com resultado, {len(r['fora'])} fora, {len(r['pendentes'])} visuais pendentes")
            for k, v in r["fora"].items():
                print(f"- {k}: {v}")
            if r["vazias"]:
                print(f"- sem nenhum valor: {', '.join(r['vazias'])} (o dado inventado não atende ao filtro ou à fórmula)")
            if r["so_aqui"]:
                print(f"{len(r['so_aqui'])} visuais só têm número aqui: na entrega, esperam a origem no Databricks")
            print(f"abra {onde(r['pasta'] / 'html' / 'relatorio.html')} e leia FICTICIO.md" + (" e SIMULACAO.md" if r["simulacao"] else ""))
            return 1 if r["fora"] else 0
        if cmd == "exemplo":
            print(exemplo())
            return 0
        if cmd == "testar":
            import testes
            import testes_melhorias
            return testes.testar("--exigir-contas" in args or os.environ.get("GITHUB_ACTIONS") == "true") or (0 if testes_melhorias.testar() else 1)
        if cmd in ("homologar", "refazer") and alvo:
            import homologar as H
            pasta = SAIDA / Q.apelido(alvo)
            if not (pasta / "plano.json").exists():
                sys.exit(f"não achei {alvo}: rode `tudo` antes")
            rod = json.loads((pasta / "rodadas.json").read_text(encoding="utf-8")) if (pasta / "rodadas.json").exists() else []
            if cmd == "refazer":
                if not H.pode_refazer(len(rod), "--mais" in args):
                    sys.exit(f"{len(rod)} rodadas já feitas: o limite é {H.MAX_RODADAS}. Leve as causas ao dono; com o sim dele, `refazer --mais`")
                o = json.loads((pasta / "origem.json").read_text(encoding="utf-8"))
                if not o.get("origem"):
                    sys.exit("o arquivo foi enviado pela tela, que não guarda cópia: rode `tudo <arquivo> --nome " + alvo + "` uma vez e depois `refazer`")
                tudo(o["origem"], alvo, o.get("modelo"), o.get("titulo"))
                d = buscar(pasta, op.get("perfil"), op.get("warehouse"))
                import recortes as R
                x = R.consultar(pasta, executor(op.get("perfil"), op.get("warehouse")))
                print(f"releitura e consulta: {len(d['datasets'])} consultas, {len(d['bloqueados'])} fora · {x['consultas']} de recortes")
            elif not (pasta / "dados.json").exists():
                sys.exit("rode `consultar` antes (usa o warehouse: peça o sim do dono)")
            p, itens = validar(pasta, op.get("perfil"), executor(op.get("perfil"), op.get("warehouse")) if cmd == "refazer" else None)
            r = [i for i in itens if i["resultado"] == H.REPROVADO]
            print(f"parecer: {p} · {sum(i['resultado'] == H.APROVADO for i in itens)} aprovados, {len(r)} reprovados, {sum(i['resultado'] == H.NAO_CONFERIDO for i in itens)} não conferidos · HOMOLOGACAO.md")
            for i in r[:10]:
                print(f"- {i['item']}: " + (f"{i['diagnostico']['causa']} → {i['diagnostico']['acao']}" if i.get("diagnostico") else i["evidencia"]))
            print("NEXT=" + {H.HOMOLOGADO: "homologado: leve HOMOLOGACAO.md ao dono para o aceite final e a publicação",
                             H.RESSALVAS: "leve as ressalvas de HOMOLOGACAO.md ao dono",
                             H.NAO_CONCLUSIVO: "faltam valores do Power BI: dê acesso ao modelo (link) ou preencha a coluna power_bi do CONFERENCIA.csv",
                             H.REPROVADO_P: "corrija em decisoes.yml o que o diagnóstico aponta ao agente e rode `refazer`; o que aponta ao dono vai para ele"}[p])
            return H.codigo(p)
        if cmd == "apresentar" and alvo:
            import ponte                                   # põe paineis_html/ no caminho
            import apresentacao as AP
            pasta = SAIDA / Q.apelido(alvo)
            if not (pasta / "plano.json").exists():
                sys.exit(f"não achei {alvo}: rode `tudo` antes")
            try:
                dest, fora, _ = ponte.gravar(pasta, "--ficticio" in args, op.get("subir"), op.get("descer"))
                print(AP.sugerir(dest))
            except (ValueError, AP.Recusa) as e:
                sys.exit(f"sem apresentação: {e}")
            print("".join(f"fora: {x}\n" for x in fora) + f"NEXT=diga o que é bom subir ou descer (--subir, --descer) e rode `python3 paineis_html/apresentacao.py gerar {onde(dest)}`")
            return 0
        if cmd == "layout" and alvo:
            import conferir_layout as CL
            pasta = SAIDA / Q.apelido(alvo)
            if not (pasta / "plano.json").exists():
                sys.exit(f"não achei {alvo}: rode `tudo` antes")
            inv, plano = (json.loads((pasta / f).read_text(encoding="utf-8")) for f in ("inventario.json", "plano.json"))
            try:
                r = CL.conferir(pasta, inv, plano, pathlib.Path(op["original"]).expanduser() if op.get("original") else None, "--ficticio" in args)
            except (CL.Erro, OSError, zipfile.BadZipFile) as e:
                sys.exit(f"layout: {e}")
            for n, k in (("pelo arquivo", "arquivo"), ("pela imagem", "imagem")):
                conta = collections.Counter(i["situacao"] for i in r[k] or [])
                print(f"{n}: " + (", ".join(f"{q} {s}" for s, q in conta.most_common()) if r[k] is not None else "não conferido, falta --original com a foto do Power BI"))
            print("LAYOUT.md" + (" e LAYOUT.html" if r["imagem"] is not None else ""))
            return 1 if any(i["situacao"] in (CL.OLHAR, CL.SEM) for k in ("arquivo", "imagem") for i in r[k] or []) else 0
        if cmd in ("consultar", "conferir", "publicar", "recortes") and alvo:
            pasta = SAIDA / Q.apelido(alvo)
            if not (pasta / "plano.json").exists():
                sys.exit(f"não achei {alvo}: rode `tudo` antes")
            if cmd == "consultar":
                if not op.get("combinacoes", "0").isdigit():
                    sys.exit("--combinacoes pede um número: 0 desliga os filtros combinados do HTML")
                d = buscar(pasta, op.get("perfil"), op.get("warehouse"), combinar=int(op["combinacoes"]) if "combinacoes" in op else None)
                print(f"{len(d['datasets'])} consultas no HTML, {len(d['bloqueados'])} fora" + "".join(f"\n- {k}: {v}" for k, v in d["bloqueados"].items()))
                return 1 if d["bloqueados"] else 0
            if cmd == "recortes":
                import recortes as R
                if not (pasta / "dados.json").exists():
                    sys.exit("rode `consultar` antes (usa o warehouse: peça o sim do dono)")
                x = R.consultar(pasta, executor(op.get("perfil"), op.get("warehouse")))
                print(f"{len(x['recortes'])} recortes em {x['consultas']} consultas, {len(x['fora'])} fora" + "".join(f"\n- {z}" for z in x["fora"]) + "\nNEXT=rode `homologar`")
                return 1 if x["fora"] else 0
            if cmd == "conferir":
                fict = "--ficticio" in args
                pasta = pasta / "ficticio" if fict else pasta
                if fict and not (pasta / "dados.json").exists():
                    sys.exit("rode `ficticio` antes")
                if not (pasta / "dados.json").exists():
                    sys.exit("rode `consultar` antes")
                api = None if fict else json.loads((pasta / "inventario.json").read_text(encoding="utf-8")).get("api")
                ok, n, dif, fora = conferir(pasta, perguntador(api) if api and api.get("modelo") else None)
                print(f"{ok} valores iguais, {n} diferentes, {len(fora)} não conferidos · CONFERENCIA.md" + (" · só as fórmulas: o dado é fictício e não homologa" if fict else "") + "".join(f"\n- {x}" for x in dif[:10]))
                return 1 if n or not ok else 0
            l = json.loads((pasta / "plano.json").read_text(encoding="utf-8"))["lugar"]
            print("Isto cria um painel no workspace. Rode só com o sim do dono:\n")
            print(f"databricks lakeview create --display-name {alvo} --warehouse-id {op.get('warehouse') or '<warehouse>'}" + (f" --dataset-catalog {l['catalogo']}" if l["catalogo"] else "") + (f" --dataset-schema {l['schema']}" if l["schema"] else "")
                  + f" --json \"@{_pedido_do_painel(pasta)}\" --profile {op.get('perfil') or '<perfil>'}")
            return 0
    except (leitor.Erro, dax.NaoTraduz, conexao.Falha) as e:
        sys.exit(str(e))
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())

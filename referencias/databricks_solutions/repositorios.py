"""Mapa dos repositórios da databricks-solutions e da databrickslabs: o que cada um faz, que problema resolve e o
impacto no pos_venda, organizado por problema (pedido do dono em 15/12/2026).

Lê `opcoes.json` (gerado por `gerar_opcoes.py` a partir de `catalogo.py` e `labs.py`) e escreve `REPOSITORIOS.md`.
Não lê a rede: para pôr em dia, atualize as listas das organizações e rode a cadeia inteira.

    gh repo list databricks-solutions --limit 400 --visibility public --json <campos> > repos_github.json
    gh repo list databrickslabs --limit 400 --no-archived --json <campos> > repos_labs.json
    python3 catalogo.py && python3 labs.py && python3 gerar_opcoes.py && python3 repositorios.py

`catalogo.py` e `labs.py` barram repositório novo sem entrada: quem atualiza a lista lê o README e cataloga.
`repositorios.py testar` confere o documento sem rede (CI).
"""
import json
import sys
from collections import Counter
from pathlib import Path

AQUI = Path(__file__).parent
SAIDA = AQUI / "REPOSITORIOS.md"

# O problema de negócio ou técnico que cada categoria resolve, e onde o pos_venda já cuida dele.
PROBLEMAS = {
    "Genie e camada semântica": (
        "Perguntas em linguagem natural dão números diferentes do painel, e cada consumidor recalcula a métrica do seu jeito.",
        "metric views e ontologia (P19, P25), espaços Genie avaliados (P21, P26), fichas de KPI com paridade (P52)"),
    "Qualidade, governança e segurança": (
        "Dado ruim chega ao consumo sem ninguém ver, regras ficam sem dono e sem histórico, e dado sensível circula sem controle.",
        "catálogo de regras com vigência (P41), DQX nas duas trilhas (P38), conformidade e tags (P43, P44), contrato ODCS"),
    "Pipelines e engenharia de dados": (
        "Cargas escritas à mão, difíceis de repetir num novo domínio e sem prova de que o resultado bate com o anterior.",
        "carga diária gerada por código, medalhão em bundle, paridade linha a linha"),
    "Ingestão e streaming": (
        "Trazer dado de sistemas de origem (bancos, filas, arquivos, SaaS) para o lakehouse, em lote ou contínuo.",
        "não se aplica hoje: o dado é sintético, sem sistema de origem real"),
    "Lakebase (Postgres)": (
        "Aplicações que precisam gravar e ler linha a linha com latência baixa (OLTP) ao lado do lakehouse.",
        "um projeto Lakebase já em uso pelo DQX Studio"),
    "Apps e ferramentas de app": (
        "Entregar ao usuário uma interface própria (formulário, painel interativo, fluxo de aprovação) sem infraestrutura fora do Databricks.",
        "3 apps no workspace, entre eles o painel React que consulta como a pessoa (painel-carteira)"),
    "Agentes e IA generativa": (
        "Automatizar leitura de documentos, atendimento e tarefas com modelos de linguagem, com controle e avaliação.",
        "sem modelo Claude no Model Serving; o projeto usa IA na construção (agentes de código), não no produto"),
    "Avaliação, MLOps e modelos": (
        "Medir se um modelo ou agente acerta, colocar em produção com versionamento e acompanhar a deriva.",
        "avaliação da Genie com perguntas de referência; não há modelo preditivo"),
    "Migração": (
        "Sair de outra plataforma (Hadoop, Glue, warehouse legado, Hive) para o Unity Catalog sem parar quem consome.",
        "não se aplica: o projeto nasceu no Unity Catalog"),
    "Plataforma, infraestrutura e custos": (
        "Saber quanto custa cada coisa, quem gastou, o que está parado ou superdimensionado, e montar o ambiente de forma repetível.",
        "FinOps no padrão FOCUS (custo por funcionalidade e por pessoa), tags e políticas de uso, sustentação"),
    "BI externo (Power BI, Grafana)": (
        "Levar os números governados a ferramentas de BI de fora sem copiar a regra de cálculo.",
        "projeto Power BI gerado por código, com auditoria e valores de referência"),
    "Ferramentas para coding agents": (
        "Agentes de código que não conhecem o Databricks erram comando, API e boas práticas.",
        "skills nas três portas (Codex, Copilot, Claude Code) e o plugin oficial do Databricks"),
    "Workshops, demos e coleções": (
        "Aprender e demonstrar a plataforma com exemplos prontos.",
        "trilha de aprendizagem e as apresentações por público"),
    "Soluções de indústria": (
        "Casos de uso de um setor (varejo, saúde, finanças) já modelados de ponta a ponta.",
        "o domínio é seguro de vida; nenhum acelerador do setor foi achado"),
    "Modelo vazio ou arquivado": (
        "Repositórios sem conteúdo útil ou sem manutenção.",
        "nenhum uso"),
}

ORDEM_REC = ["Já aplicado", "Aplicar a seguir", "Candidato", "Adiado", "Só se a necessidade mudar", "Fora do escopo",
             "Não roda no Free Edition"]
IMPACTO = {  # o impacto da recomendação para quem decide
    "Já aplicado": "em uso: ganho já medido no projeto",
    "Aplicar a seguir": "ganho direto e próximo, já proposto",
    "Candidato": "ganho provável, falta proposta",
    "Adiado": "ganho real, com motivo para esperar",
    "Só se a necessidade mudar": "sem ganho hoje; serve se o pedido mudar",
    "Fora do escopo": "sem ganho para o pos_venda",
    "Não roda no Free Edition": "só num workspace pago",
}


def celula(t: str) -> str:
    return (t or "—").replace("|", "\\|").replace("\n", " ")


def gerar(ops: list[dict], gerado_em: str) -> str:
    por_cat: dict[str, list[dict]] = {}
    for o in ops:
        por_cat.setdefault(o["categoria"], []).append(o)
    falta = sorted(set(por_cat) - set(PROBLEMAS))
    assert not falta, f"categoria sem problema descrito em PROBLEMAS: {falta}"
    orgs = Counter(o["organizacao"] for o in ops)
    recs = Counter(o["recomendacao"] for o in ops)
    recentes = sorted(ops, key=lambda o: o["ultimo_commit"] or "", reverse=True)[:10]
    L = ["# Repositórios mapeados: o que fazem, que problema resolvem e o impacto no pos_venda", "",
         f"> Gerado por `repositorios.py` a partir de `opcoes.json` ({gerado_em}). Não edite à mão: mude `catalogo.py` ou "
         "`labs.py` e rode a cadeia (veja o topo de `repositorios.py`).", "",
         f"**{len(ops)} repositórios**: {orgs['databricks-solutions']} públicos da "
         "[databricks-solutions](https://github.com/databricks-solutions) (aceleradores de campo) e "
         f"{orgs['databrickslabs']} ativos da [databrickslabs](https://github.com/databrickslabs) (projetos Labs, sem "
         "suporte formal nem SLA). Cada um foi lido no README e avaliado para o pos_venda. Para escolher entre eles, use "
         "as regras de [OPCOES_PARA_LLM.md](OPCOES_PARA_LLM.md); a ficha completa de cada um está em "
         "[CATALOGO.md](CATALOGO.md) e no [catálogo visual](catalogo_databricks_solutions.html).", "",
         "## Resumo para quem decide", "",
         "| Recomendação | Repositórios | Impacto |", "|---|---:|---|"]
    L += [f"| {r} | {recs[r]} | {IMPACTO[r]} |" for r in ORDEM_REC if recs[r]]
    L += ["", "## Problemas, do que mais pesa para o pos_venda ao que menos pesa", "",
          "| Problema | Repositórios | Já aplicados | A seguir ou candidatos | Onde o pos_venda já cuida dele |",
          "|---|---:|---:|---:|---|"]

    def peso(cat):
        g = por_cat[cat]
        return (-sum(o["recomendacao"] in ("Já aplicado", "Aplicar a seguir", "Candidato") for o in g),
                -sum(o["relevancia"] == "Alta" for o in g), cat)
    cats = sorted(por_cat, key=peso)
    for cat in cats:
        g = por_cat[cat]
        L.append(f"| [{cat}](#{ancora(cat)}) | {len(g)} | {sum(o['recomendacao'] == 'Já aplicado' for o in g)} | "
                 f"{sum(o['recomendacao'] in ('Aplicar a seguir', 'Candidato') for o in g)} | {celula(PROBLEMAS[cat][1])} |")
    L += ["", "## Os que mudaram por último", "",
          "| Repositório | Último commit | O que faz |", "|---|---|---|"]
    L += [f"| [{nome(o)}]({o['url']}) | {o['ultimo_commit']} | {celula(o['o_que_e'])} |" for o in recentes]
    for cat in cats:
        prob, onde = PROBLEMAS[cat]
        g = sorted(por_cat[cat], key=lambda o: (ORDEM_REC.index(o["recomendacao"]), o["prioridade"] or 999, o["nome"]))
        L += ["", f"## {cat}", "", f"**Problema que resolve:** {prob}", "",
              f"**No pos_venda hoje:** {onde}.", "",
              "| Repositório | O que faz | O que pode fazer | Impacto no pos_venda | Recomendação | Free Edition | Último commit |",
              "|---|---|---|---|---|---|---|"]
        for o in g:
            L.append(f"| [{nome(o)}]({o['url']}) | {celula(o['o_que_e'])} | {celula(o['escolha_quando'])} | "
                     f"{celula(o['como_ajuda_no_pos_venda'])} | {o['recomendacao']} | {o['free_edition']} | "
                     f"{o['ultimo_commit'] or '—'}{' (arquivado)' if o['arquivado'] else ''} |")
    return "\n".join(L) + "\n"


def nome(o):
    return o["nome"] if o["organizacao"] == "databricks-solutions" else f"{o['organizacao']}/{o['nome']}"


def ancora(t: str) -> str:
    import re
    import unicodedata
    t = t.lower()
    t = re.sub(r"[^\w\- ]", "", t)
    return t.replace(" ", "-")


def ler():
    o = json.loads((AQUI / "opcoes.json").read_text(encoding="utf-8"))
    return o["opcoes"], o["gerado_em"]


def testar():
    ops, quando = ler()
    txt = gerar(ops, quando)
    casos = [
        ("todo repositório aparece uma vez", all(txt.count(f"]({o['url']})") >= 1 for o in ops)),
        ("toda categoria tem problema descrito", all(f"## {o['categoria']}" in txt for o in ops)),
        ("o gravado está em dia", SAIDA.exists() and SAIDA.read_text(encoding="utf-8") == txt),
        ("determinístico", gerar(ops, quando) == txt),
    ]
    for nome_, ok in casos:
        print("ok  " if ok else "FALHA", nome_)
    falhas = sum(not ok for _, ok in casos)
    print(f"{len(casos) - falhas}/{len(casos)} testes passaram")
    return 1 if falhas else 0


def main():
    if sys.argv[1:] == ["testar"]:
        sys.exit(testar())
    ops, quando = ler()
    SAIDA.write_text(gerar(ops, quando), encoding="utf-8")
    print(f"{SAIDA.name}: {len(ops)} repositórios")


if __name__ == "__main__":
    main()

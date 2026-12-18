"""Como entregar o painel: lê o que o acesso permite (só leitura, pela API) e recomenda o caminho, com o motivo.

A detecção não usa o warehouse, então não gasta cota, e não muda nada no workspace. O que a API não deixa ler sem
gravar sai como "confirmar", com a pessoa a quem pedir: a recomendação nunca promete o que não foi visto. É a mesma
regra do governanca/cenario.py (P43), que cuida dos módulos do framework; aqui, só da entrega do painel.
"""
from __future__ import annotations

import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "governanca"))
import conexao  # noqa: E402

LIMITE_APPS = 3                     # Free Edition; outro workspace: servir --limite-apps N
PUBLICOS = {"eu": "só eu", "com_acesso": "colegas com acesso ao Databricks", "sem_acesso": "colegas sem acesso ao Databricks",
            "fora": "pessoas de fora da empresa"}

# o que a opção precisa: (chave, o que é, a quem pedir)
PRECISA = {
    "conectado": ("o Databricks CLI conectado nesta máquina", "você: botão Entrar no Databricks, no topo do estúdio"),
    "warehouse": ("um SQL warehouse que você possa usar", "admin do workspace"),
    "vaga_app": ("uma vaga livre para um app novo", "admin do workspace"),
    "app_painel": ("um app de painéis já instalado", "dono do app"),
    "editar_app": ("permissão para publicar no app que já existe", "dono do app"),
    "criar_app": ("permissão para criar app", "admin do workspace"),
    "dado_por_pessoa": ("acesso de cada colega às fontes do painel", "dono do catálogo"),
    "paineis": ("os painéis AI/BI ligados no workspace", "admin do workspace"),
    "usuario_conta": ("cada colega cadastrado na conta do Databricks, mesmo sem acesso ao workspace", "admin da conta"),
    "hospedagem": ("um servidor da empresa para hospedar o site", "TI da empresa"),
    "login_empresa": ("o login do site (Microsoft Entra ID ou outro)", "TI da empresa"),
    "conta_tecnica": ("uma conta técnica (service principal) que leia só as fontes do painel", "admin do workspace e dono do catálogo"),
    "genie": ("a Genie ligada e um espaço que você possa usar", "admin do workspace"),
    "app_no_teams": ("o app Databricks Genie instalado no Teams", "admin do Teams"),
    "email_igual": ("o mesmo e-mail no Teams e no Databricks, para cada pessoa", "TI da empresa"),
    "incorporar": ("o endereço do site liberado para incorporar a Genie", "admin do workspace"),
    "azure_bot": ("um bot registrado no Azure e no Microsoft Entra ID", "TI da empresa"),
    "pacote_teams": ("o app do bot instalado no Teams, pelo pacote que o estúdio gera", "admin do Teams"),
    "pessoas_bot": ("a lista de quem pode usar o bot; todas veem tudo o que a conta técnica lê", "dono do dado"),
    "modelo_ia": ("um modelo de IA no Model Serving, que escolhe o gráfico", "admin do workspace"),
    "quem_ve_o_que": ("uma tabela dizendo que linhas cada pessoa pode ver", "dono do dado"),
}

# id: (nome, o que é, o que precisa, no Teams)
OPCOES = {
    "html": ("Arquivo HTML", "Uma foto dos números de agora, num arquivo só. Abre em qualquer navegador.", [],
             "Vai como anexo ou link do SharePoint. O Teams não mostra HTML dentro da mensagem."),
    "app_existente": ("Página nova no app que já existe", "O painel entra no Databricks App já instalado. Cada pessoa vê só o que o acesso dela permite.",
                      ["conectado", "warehouse", "app_painel", "editar_app", "dado_por_pessoa"],
                      "Vai como link. Dentro de uma aba, o login do Databricks pode não abrir: precisa de teste."),
    "app_novo": ("Databricks App novo", "O painel ganha um app próprio, hospedado no Databricks. Cada pessoa vê só o que o acesso dela permite.",
                 ["conectado", "warehouse", "vaga_app", "criar_app", "dado_por_pessoa"],
                 "Vai como link. Dentro de uma aba, o login do Databricks pode não abrir: precisa de teste."),
    "aibi": ("Painel AI/BI publicado", "O painel nativo do Databricks, refeito com as mesmas consultas. Quem abre lê com a permissão de quem publicou.",
             ["conectado", "warehouse", "paineis", "usuario_conta"],
             "Vai como link. Para abrir numa aba, o admin precisa liberar o domínio do Teams na incorporação de painéis, e falta testar."),
    "react_local": ("React + BFF nesta máquina", "O site roda só no seu computador e consulta com o seu acesso. Serve para testar antes de publicar.",
                    ["conectado", "warehouse"], "Não aparece no Teams: só você abre."),
    "react_externo": ("React + BFF fora do Databricks", "Um site da empresa. O BFF, o servidor do site, guarda a credencial e faz as consultas.",
                      ["conectado", "warehouse", "hospedagem", "login_empresa", "conta_tecnica", "quem_ve_o_que"],
                      "Pode abrir dentro de uma aba, com o login do Teams. Pede registro do app no Microsoft Entra ID e no Teams."),
    # ---- para quem quer perguntar, e não só ver ----
    "genie_databricks": ("Genie no próprio Databricks", "A pessoa abre o espaço da Genie e pergunta em texto. Responde com texto, tabela e gráfico.",
                         ["conectado", "warehouse", "genie", "dado_por_pessoa"], "Vai como link. Para perguntar sem sair do Teams, use o app oficial."),
    "genie_teams": ("App oficial da Genie no Teams", "A pessoa pergunta numa conversa ou num canal do Teams. Responde com texto, e o gráfico vem como imagem.",
                    ["conectado", "warehouse", "genie", "app_no_teams", "email_igual", "dado_por_pessoa"],
                    "Já roda dentro do Teams. Não devolve painel HTML, React nem app."),
    "genie_embutida": ("Genie dentro de um site da empresa", "O quadro da Genie entra numa página que já existe. Cada pessoa usa o próprio login do Databricks.",
                       ["conectado", "warehouse", "genie", "incorporar", "dado_por_pessoa"], "Numa aba, o login do Databricks pode não abrir: precisa de teste."),
    "genie_app": ("App próprio de conversa, com gráficos", "Um Databricks App em que a pessoa pergunta e recebe o gráfico escolhido por um modelo de IA.",
                  ["conectado", "warehouse", "genie", "vaga_app", "criar_app", "modelo_ia", "dado_por_pessoa"], "Vai como link."),
    "genie_bot": ("Bot próprio no Teams", "Um bot da empresa recebe o pedido e devolve os números, um gráfico e o link do painel completo. O código já está nesta pasta, com simulação; falta registrar no Azure e hospedar.",
                  ["conectado", "warehouse", "genie", "azure_bot", "pacote_teams", "hospedagem", "conta_tecnica", "pessoas_bot"], "Roda dentro do Teams, em conversa individual. O painel abre pelo link, no navegador."),
    "genie_tecnica": ("Conversa num site, com conta técnica", "O site pergunta à Genie por uma conta técnica, e quem usa não precisa de login no Databricks. A construir.",
                      ["conectado", "warehouse", "genie", "hospedagem", "login_empresa", "conta_tecnica", "quem_ve_o_que"], "Pode abrir dentro de uma aba, com o login do Teams."),
}

# Ponto de partida de cada opção: projetos de databrickslabs e databricks-solutions lidos em 16/12/2026. São exemplos, sem
# suporte da Databricks; leia a licença antes de copiar código.
_S, _L = "https://github.com/databricks-solutions/", "https://github.com/databrickslabs/"
MODELOS = {
    "app_novo": [("apx", _S + "apx", "cria e publica apps em React e FastAPI")],
    "aibi": [("databricks-aibi-design-first-accelerator", _S + "databricks-aibi-design-first-accelerator", "gera metric views, painel AI/BI e Genie a partir de uma lista de KPIs"),
             ("aibi-dashboards-external-embedding", _S + "aibi-dashboards-external-embedding", "põe o painel AI/BI num site, com filtro por pessoa")],
    "react_externo": [("firefly-mini-auth", _S + "firefly-mini-auth", "o login de um site fora do Databricks"),
                      ("firefly", _L + "firefly", "um site em Next.js com apps do Databricks dentro")],
    "genie_app": [("genie-visualization-interface", _S + "genie-visualization-interface", "conversa com a Genie e gráfico automático, em Angular"),
                  ("dbx-unifiedchat", _S + "dbx-unifiedchat", "uma conversa só para vários espaços da Genie; pede Lakebase e Model Serving")],
    "genie_bot": [("chatx", _L + "chatx", "bot que responde pela Genie com tabela; experimental, com o SDK que a Microsoft arquivou"),
                  ("databricks-bot-service", _S + "databricks-bot-service", "bot com login da pessoa, que fala com um agente; usa o SDK que a Microsoft arquivou")],
}

# (público, sempre atual) -> opções, da melhor para a última
ORDEM = {
    ("eu", False): ["html", "react_local"], ("eu", True): ["app_existente", "app_novo", "react_local", "html"],
    ("com_acesso", False): ["html", "app_existente", "app_novo"],
    ("com_acesso", True): ["app_existente", "app_novo", "aibi", "react_externo", "html"],
    ("sem_acesso", False): ["html", "aibi"], ("sem_acesso", True): ["aibi", "react_externo", "html"],
    ("fora", False): ["html"], ("fora", True): ["react_externo", "html"],
}
# quem quer perguntar: público -> opções. Toda lista termina no HTML, que não precisa de nada
ORDEM_PERGUNTAR = {
    "eu": ["genie_databricks", "genie_teams", "html"],
    "com_acesso": ["genie_databricks", "genie_teams", "genie_embutida", "genie_app", "genie_bot", "html"],
    "sem_acesso": ["genie_tecnica", "html"], "fora": ["genie_tecnica", "html"],
}


class EscolhaInvalida(ValueError):
    pass


def transporte():
    from cenario import TransporteCLI
    from sql_util import PERFIL
    return TransporteCLI(PERFIL, prazo=conexao.TEMPO_CHAMADA)


class SemConta:
    """No lugar do transporte quando a pessoa saiu da conta: nada vai ao Databricks."""

    def chamar(self, *a):
        return False, "sem conta"


def detectar(T, limite_apps: int = LIMITE_APPS) -> dict:
    """{capacidade: {"estado": sim | nao | confirmar, "prova": texto}}. Sem nome de usuário, host nem id."""
    nada = {k: {"estado": "confirmar", "prova": "não dá para ver pela leitura"} for k in PRECISA}
    try:
        ok, eu = T.chamar("GET", "/api/2.0/preview/scim/v2/Me")
    except OSError:
        ok, eu = False, None
    if not ok or not isinstance(eu, dict):
        return {**nada, **{k: {"estado": "nao", "prova": "sem conexão com o Databricks"} for k in
                           ("conectado", "warehouse", "vaga_app", "app_painel", "paineis", "genie")}}
    r = {**nada, "conectado": {"estado": "sim", "prova": "a API respondeu com o seu acesso"}}

    def lista(caminho, chave):
        ok, x = T.chamar("GET", caminho)
        return (x or {}).get(chave, []) if ok and isinstance(x, dict | None) else None

    w = lista("/api/2.0/sql/warehouses", "warehouses")
    r["warehouse"] = {"estado": "sim" if w else "nao", "prova": f"{len(w)} à vista" if w is not None else "a leitura foi recusada"}
    apps = lista("/api/2.0/apps", "apps")
    if apps is None:
        r["vaga_app"] = r["app_painel"] = {"estado": "nao", "prova": "a leitura dos apps foi recusada"}
    else:
        n, meus = len(apps), [a.get("name", "") for a in apps if a.get("name", "").startswith("painel")]
        r["vaga_app"] = {"estado": "confirmar" if n < limite_apps else "nao", "prova": f"{n} de {limite_apps} apps em uso"}
        r["app_painel"] = {"estado": "sim" if meus else "nao", "prova": meus[0] if meus else "nenhum app com nome de painel"}
    d = lista("/api/2.0/lakeview/dashboards?page_size=1", "dashboards")
    r["paineis"] = {"estado": "nao" if d is None else "sim", "prova": "a leitura foi recusada" if d is None else "a API de painéis respondeu"}
    g = lista("/api/2.0/genie/spaces", "spaces")
    r["genie"] = {"estado": "sim" if g else "nao", "prova": f"{len(g)} espaços à vista" if g is not None else "a leitura foi recusada"}
    return r


def recomendar(caps: dict, publico: str, atual: bool, teams: bool = False, perguntar: bool = False) -> dict:
    """A primeira opção que cabe no acesso, as outras e o que falta em cada uma."""
    if publico not in PUBLICOS or not isinstance(atual, bool):
        raise EscolhaInvalida("Diga quem vai ver o painel e se ele precisa estar sempre atualizado.")
    opcoes, ordem = [], ORDEM_PERGUNTAR[publico] if perguntar else ORDEM[publico, atual]
    if perguntar and teams and "genie_teams" in ordem:              # quem já disse Teams quer a conversa lá
        no_teams = [i for i in ("genie_teams", "genie_bot") if i in ordem]
        ordem = no_teams + [i for i in ordem if i not in no_teams]
    for i in ordem:
        nome, oque, precisa, no_teams = OPCOES[i]
        # usar sozinho não depende do acesso de colega nenhum
        precisa = [k for k in precisa if not (publico == "eu" and k == "dado_por_pessoa")]
        estado = lambda k: caps.get(k, {"estado": "confirmar"})["estado"]
        item = lambda k: {"oque": PRECISA[k][0], "peca_a": PRECISA[k][1], "prova": caps.get(k, {}).get("prova", "")}
        falta, confirmar = ([item(k) for k in precisa if estado(k) == e] for e in ("nao", "confirmar"))
        opcoes.append({"id": i, "nome": nome, "oque": oque, "cabe": "nao" if falta else "confirmar" if confirmar else "sim",
                       "falta": falta, "confirmar": confirmar,
                       "modelos": [{"nome": n, "url": u, "oque": q} for n, u, q in MODELOS.get(i, [])], **({"teams": no_teams} if teams else {})})
    melhor = next(o for o in opcoes if o["cabe"] != "nao")          # o HTML fecha todas as listas e não precisa de nada
    avisos = []
    if perguntar and melhor["id"] == "html":
        avisos.append("Com o acesso que vi, a conversa com a Genie não cabe hoje. O arquivo HTML mostra os números, mas não responde perguntas.")
    elif perguntar:
        avisos.append("Cada pergunta usa a Genie e o warehouse e conta na cota. Confira a consulta antes de usar o número numa decisão.")
    if melhor["id"] == "genie_tecnica":
        avisos.append("Quem pergunta em texto livre alcança tudo o que a conta técnica lê. Dê a ela só as fontes que esse público pode ver.")
    if atual and melhor["id"] == "html" and not perguntar:
        avisos.append("O arquivo HTML não se atualiza. Com o acesso que vi, é o que dá para entregar hoje: gere um novo quando precisar.")
    if atual and melhor["id"] == "react_local":
        avisos.append("Funciona enquanto o seu computador estiver ligado.")
    if publico in ("sem_acesso", "fora") and melhor["id"] == "html":
        avisos.append("Quem recebe o arquivo fica com os números e com o SQL do rodapé. Confirme com o dono do dado antes de enviar.")
    return {"publico": PUBLICOS[publico], "recomendada": melhor["id"], "opcoes": sorted(opcoes, key=lambda o: o is not melhor), "avisos": avisos}


if __name__ == "__main__":
    # python3 paineis_html/estudio_entrega.py : o que o acesso permite, sem abrir a tela
    c = detectar(transporte())
    print(json.dumps({k: v for k, v in c.items()}, ensure_ascii=False, indent=1))
    for (p, a) in ORDEM:
        x = recomendar(c, p, a)
        print(f"{PUBLICOS[p]}, {'sempre atual' if a else 'foto de agora'}: {OPCOES[x['recomendada']][0]}")
    for p in PUBLICOS:
        print(f"{PUBLICOS[p]}, para perguntar: {OPCOES[recomendar(c, p, True, perguntar=True)['recomendada']][0]}")

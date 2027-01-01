#!/usr/bin/env python3
"""Guarda do harness: o que o Copilot pode fazer sem perguntar neste repositório. O modelo propõe, este código decide, e a pessoa
aprova o que é irreversível. Quem chama são os hooks de `.github/hooks/harness.json` (Copilot no terminal e no VS Code).

    python3 governanca/guarda.py antes    # preToolUse: lê o pedido em JSON na entrada e responde nega, pergunta ou nada
    python3 governanca/guarda.py depois   # postToolUse: o comando saiu com erro? mesmo lembrete (para o Copilot, a ferramenta "funcionou")
    python3 governanca/guarda.py falhou   # postToolUseFailure: lembra de procurar no histórico de erros (P55)
    python3 governanca/guarda.py fim      # agentStop: mudou arquivo e não fechou com o Outcome Brief? pede uma vez
    python3 governanca/guarda.py checar   # a configuração aponta para comandos que existem, e todo comando dos guias está classificado (CI)
    python3 governanca/guarda.py testar   # casos fictícios, sem rede (CI)

| Pedido | Resposta |
|---|---|
| editar ou apagar arquivo gerado (lista de `governanca/gerados.yml`) | nega, e diz o gerador |
| ler ou mostrar a credencial do Databricks, ou gravar token num arquivo | nega |
| commit, push, tag, release, desfazer trabalho; deploy, job, consulta e qualquer mudança no Databricks | pergunta |
| script do projeto que gasta cota ou muda o workspace (`aplicar`, `consultar`, `recortes`, `homologar`...), ou que escreve no projeto do Power BI | pergunta |
| o resto | não opina: vale a permissão normal do Copilot |

Limites: lê o texto do comando, não o que ele faz por dentro, e o prazo estourado libera a ação. Soma ao CI e à aprovação da
pessoa; não os substitui. Só usa o que vem com o Python: se faltar biblioteca, o Copilot negaria tudo.
"""
from __future__ import annotations

import json
import os
import pathlib
import re
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
LISTA = RAIZ / "governanca" / "gerados.yml"
HOOKS = RAIZ / ".github" / "hooks" / "harness.json"
MARCA_BRIEF = "<!-- briefspec:outcome:v1 -->"

SEM_DESVIO = "Não procure outro caminho para o mesmo efeito: se precisar, pare e diga à pessoa."

EDITA = re.compile(r"^(edit|create|write|apply_patch|str_replace_editor|multi_?edit|create_?file|delete_?file|insert_edit_into_file|(multi_)?replace_string_in_file|edit_?files?|edit_notebook_file)$", re.I)
CAMINHOS = {"path", "filepath", "file_path", "filename", "file", "paths", "files", "filepaths"}
COMANDOS = {"command", "cmd", "script", "commandline"}
NO_PATCH = re.compile(r"^\*\*\* (?:Add|Update|Delete) File: (.+)$|^\*\*\* Move to: (.+)$", re.M)

GIT = re.compile(r"\bgit\b(?:\s+(?:-[cC]\s+\S+|--?[\w-]+(?:=\S+)?))*\s+(commit|push|tag|stash|reset|clean|rebase|merge|cherry-pick|revert|checkout|switch|restore|rm|apply|am|branch\s+-[dDmM])\b")
GH = re.compile(r"\bgh\s+(?:(?:pr|issue|release|repo|workflow|run|secret|variable|label)\s+(?:create|merge|close|edit|delete|comment|review|run|rerun|cancel|set|upload|ready|reopen|archive|rename)\b|api\b.*(?:-X|--method|-f|-F|--field|--raw-field|--input)\b)")
DATABRICKS = re.compile(r"(?:^|[\s;&|(`'\"/])databricks(?:\.exe)?\s+([^;&|\n]*)")
SO_LE = re.compile(r"^(?:--?[\w-]+(?:[= ]\S+)?\s+)*(?:--version|-v|version|help|--help|auth\s+(?:profiles|describe|env)|bundle\s+(?:validate|summary|schema)|current-user\s+me|[\w-]+\s+(?:list|get|describe)(?:-[\w-]+)?)\b")
AMBIENTE = re.compile(r"\benv\s+-u\s*DATABRICKS_|\bunset\s+DATABRICKS_|\benv:DATABRICKS_|\bDATABRICKS_\w+\s*=", re.I)
SCRIPT = re.compile(r"([\w./\\-]+\.py)['\"]?[ \t]+([^;&|\n]+)")
GASTA = {"aplicar", "consultar", "conferir", "refazer", "publicar", "executar", "implantar", "coletar", "coletar_api", "descobrir", "analisar", "avaliar", "validar", "uso",
         "preparar", "conceder", "limpar", "provar", "pausar", "ligar", "exportar", "rodar", "qualidade", "ler", "recortes", "homologar", "detectar", "criar", "cadastrar"}
# os mesmos nomes, em scripts que só leem arquivos desta máquina
SEM_COTA = {("bootstrap.py", "conferir"), ("painel_html.py", "conferir"), ("galeria.py", "conferir"), ("funcionalidades.py", "rodar"), ("regressao_ensaios.py", "rodar"), ("maturidade.py", "avaliar"),
            ("modulos.py", "avaliar"), ("eval_vigencia.py", "avaliar"), ("gerar_catalogo.py", "validar"), ("contratos.py", "validar"), ("brief.py", "validar"),
            ("apelidos.py", "aplicar"), ("simular.py", "rodar"), ("apresentacao.py", "conferir"), ("mudar.py", "conferir")}
NO_PROJETO = {("mudar.py", "aplicar"), ("mudar.py", "desfazer")}          # não gastam cota: escrevem no projeto do Power BI da pessoa
EXECUTA = re.compile(r"\.py\b[^;&|\n]*\s--executar(?:-widgets)?\b")
# O que os guias mandam rodar e passa sem perguntar, porque só lê arquivos ou a API sem warehouse. Comando citado num guia e ausente
# daqui e do GASTA reprova no `checar`: quem escreve um comando novo decide de que lado ele fica.
VERBOS_LIVRES = {"testar", "checar", "gerar", "exemplo", "sugerir", "servir", "status"}
LIVRES = {"apelidos.py": "verificar", "bootstrap.py": "instalar", "fabrica.py": "evidencia", "gerar_catalogo.py": "ensaio", "gerar_conformidade.py": "politicas",
          "gerar_powerbi.py": "referencia visoes", "licoes.py": "buscar", "linhagem_base.py": "verificar comparar", "modulos.py": "planejar", "tags_obrigatorias.py": "politicas",
          "migrar.py": "apresentar assessment desempenho escopo ficticio layout linhagem lote mapa melhorias observar proximo tudo", "mudar.py": "propor regressao ver",
          "painel_html.py": "appkit desenhar escolher variantes", "tuning.py": "inventario"}
GUIAS = (".agents/skills/*/SKILL.md", "specs/harness/ROTEIRO_TRABALHO.md", "specs/aplicar-base-bruta/PASSO_A_PASSO.md", "specs/aplicar-base-bruta/modelos/TAREFAS.md",
         "powerbi_migracao/README.md", "powerbi_migracao/MUDAR.md", "paineis_html/README.md")
SQL_SOLTO = re.compile(r"\b(?:aplicar_sql|aplicar_rely|aplicar_semantica|aplicar_descricoes|auditar_metadados|registro_studio|ligar_dqx_studio)\.py\b(?!\s+testar)")
CREDENCIAL = re.compile(r"(?<![\\|])\.databrickscfg\b|\bdatabricks\s+auth\s+token\b|\bgh\s+auth\s+token\b", re.I)
TOKEN = re.compile(r"dapi[0-9a-f]{20,}|dose[0-9a-f]{20,}|gh[opusr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}")
REDIRECIONA = re.compile(r">>?\s*['\"]?([\w./\\:-]+)")
MUDA_TODOS = re.compile(r"^(?:sudo\s+)?(?:rm|tee|sed\s+(?:-\w+\s+)*-i|perl\s+(?:-\w+\s+)*-\w*i|truncate|Remove-Item|Set-Content|Add-Content|Out-File)\b", re.I)
MUDA_O_ULTIMO = re.compile(r"^(?:sudo\s+)?(?:cp|mv|Copy-Item|Move-Item)\b", re.I)


def padroes(texto: str | None = None) -> list[tuple[str, str]]:
    """[(padrão, gerador)] do gerados.yml, lido sem biblioteca; o `testar` prova que dá o mesmo que o PyYAML."""
    out, gerador, lista, pend = [], "", False, []
    for l in (texto if texto is not None else LISTA.read_text(encoding="utf-8")).splitlines():
        if l.startswith("- arquivos:"):
            pend, gerador, lista = [], "", False
        elif l.startswith("  gerador:"):
            gerador, lista = l.split(":", 1)[1].strip().strip("'\"").replace("''", "'"), False
        elif re.match(r"  (padroes|opcionais):", l):
            lista = True
        elif lista and l.startswith("  - "):
            out.append((l[4:].strip().strip("'\""), gerador))
        elif not l.startswith("  - "):
            lista = False
    return out


def relativo(caminho: str, cwd: str | None = None) -> str | None:
    """Caminho relativo à raiz, com barra normal; None se fica fora do repositório."""
    c = caminho.strip().strip("'\"").replace("\\", "/")
    raiz = RAIZ.as_posix()
    if not re.match(r"^(/|[A-Za-z]:/)", c):
        c = (cwd or raiz).replace("\\", "/").rstrip("/") + "/" + c
    partes = []
    for p in c.split("/"):
        if p == "..":
            partes and partes.pop()
        elif p not in ("", "."):
            partes.append(p)
    c, r = "/".join(partes), "/".join(x for x in raiz.split("/") if x)
    return c[len(r) + 1:] if c.lower().startswith(r.lower() + "/") else None


def gerador_de(caminho: str, lista, cwd=None) -> str | None:
    import fnmatch
    rel = relativo(caminho, cwd)
    return next((g for p, g in lista if fnmatch.fnmatchcase(rel, p.replace("**", "*"))), None) if rel else None


def campos(args, nomes) -> list[str]:
    """Todos os textos guardados nesses campos, em qualquer nível: cada harness dá um nome e um formato ao seu pedido."""
    out = []
    if isinstance(args, dict):
        for k, v in args.items():
            if k.lower().replace("-", "_") in nomes or k.lower().replace("_", "") in nomes:
                out += [v] if isinstance(v, str) else [x for x in v if isinstance(x, str)] if isinstance(v, list) else []
            if isinstance(v, (dict, list)):
                out += campos(v, nomes)
    elif isinstance(args, list):
        for v in args:
            out += campos(v, nomes) if isinstance(v, (dict, list)) else []
    return out


INTERPRETA = re.compile(r"(?:^|[\s;&|(/])(?:(?:ba|z|da)?sh|pwsh|powershell|eval|xargs|source)(?:\.exe)?(?:\s|$)|\bpython3?\s+-(?:\s|c|$)|\b(?:node|perl|ruby)\s+-e|\bInvoke-Expression\b|\biex\b", re.I)
HEREDOC = re.compile(r"<<-?\s*(['\"]?)(\w+)\1([^\n]*)\n(.*?)\n[ \t]*\2(?=\s|$)", re.S)
ASPAS = re.compile(r"'[^']*'|\"(?:[^\"\\]|\\.)*\"", re.S)


def sem_textos(c: str) -> str:
    """O comando sem os textos que ele só escreve (o relatório de fechamento cita `git commit` e não faz um). Se alguém
    interpreta o texto (bash -c, python3 -, eval) ou se ele executa algo por dentro ($(...)), fica como está."""
    if INTERPRETA.search(c):
        return c
    executa = lambda t: "$(" in t or "`" in t          # noqa: E731
    c = HEREDOC.sub(lambda m: m.group(0) if not m.group(1) and executa(m.group(4)) else f" {m.group(3)}\n", c)
    return ASPAS.sub(lambda m: m.group(0) if not re.search(r"\s", m.group(0)) or m.group(0)[0] == '"' and executa(m.group(0)) else "TEXTO", c)


def alvos_do_terminal(c: str) -> list[str]:
    """Arquivos que o comando escreve, apaga ou troca."""
    alvos = REDIRECIONA.findall(c)
    for parte in re.split(r"[;&|\n]+", c):
        parte = parte.strip()
        nomes = [t.strip("'\"") for t in parte.split()[1:] if not t.startswith("-")]
        if MUDA_TODOS.match(parte):
            alvos += nomes
        elif MUDA_O_ULTIMO.match(parte):
            alvos += nomes[-1:] + (nomes[:-1] if re.match(r"(?:sudo\s+)?(?:mv|move-item)\b", parte, re.I) else [])
    return alvos


def acoes(resto: str) -> list[str]:
    """O que pode ser o subcomando depois do script. Opção pode vir antes dele (`--perfil p consultar`), e daqui não se sabe se ela
    leva valor: a palavra seguinte a uma opção conta, e a busca segue até a primeira palavra que não vem depois de uma."""
    out, depois_de_opcao = [], False
    for t in (x.strip("'\"") for x in resto.split()):
        if t.startswith("-"):
            depois_de_opcao = "=" not in t
            continue
        out.append(t)
        if not depois_de_opcao:
            break
        depois_de_opcao = False
    return out


def pergunta_do_comando(c: str) -> str | None:
    c = re.sub(r"[\\`]\r?\n", " ", c)          # comando quebrado em linhas
    m = GIT.search(c)
    if m:
        return f"`git {m.group(1)}` pede o seu sim (AGENTS.md, Segurança e limites)"
    if AMBIENTE.search(c):
        return "trocar a conexão do Databricks é decisão da pessoa"
    if GH.search(c):
        return "mudança no GitHub pede o seu sim"
    for m in DATABRICKS.finditer(c):
        if not SO_LE.match(m.group(1).strip() + " "):
            return "este comando do Databricks pode gastar cota ou mudar o workspace"
    if SQL_SOLTO.search(c):
        return "este script muda ou consulta o workspace"
    if EXECUTA.search(c):
        return "`--executar` roda as consultas no warehouse e gasta cota"
    for m in SCRIPT.finditer(c):
        nome = re.split(r"[/\\]", m.group(1))[-1]
        for acao in acoes(m.group(2)):
            if (nome, acao) in NO_PROJETO:
                return f"`{nome} {acao}` escreve no projeto do Power BI"
            if acao in GASTA and (nome, acao) not in SEM_COTA:
                return f"`{nome} {acao}` pode gastar a cota do warehouse ou mudar o workspace"
    return None


def sem_classe(texto: str) -> list[str]:
    """Comandos do projeto citados no texto que ninguém classificou: a guarda os deixaria passar calada."""
    out = set()
    for script, acao in re.findall(r"([\w./\\-]+\.py)[ \t]+([a-z_]+)\b(?![./])", texto):
        nome = re.split(r"[/\\]", script)[-1]
        if acao not in VERBOS_LIVRES and acao not in LIVRES.get(nome, "").split() and (nome, acao) not in SEM_COTA and not pergunta_do_comando(f"python3 {nome} {acao}"):
            out.add(f"{nome} {acao}")
    return sorted(out)


def decidir(ferramenta: str, args, lista, cwd=None) -> tuple[str, str] | None:
    """("deny" | "ask", motivo), ou None quando a guarda não opina."""
    if isinstance(args, str):
        try:
            args = json.loads(args)
        except ValueError:
            args = {"patch": args} if EDITA.match(ferramenta) else {"command": args}
    edita = bool(EDITA.match(ferramenta))
    comandos = [] if edita else [sem_textos(c) for c in campos(args, COMANDOS)]
    alvos = campos(args, CAMINHOS) if edita else []
    if edita:
        for t in campos(args, {"patch", "input", "patchtext", "diff", "content"}):
            alvos += [a or b for a, b in NO_PATCH.findall(t)]
        if TOKEN.search(json.dumps(args, ensure_ascii=False)):
            return "deny", "o texto tem um token. O repositório é público: credencial não entra em arquivo (L70)"
    if any(CREDENCIAL.search(t) for t in comandos + (campos(args, CAMINHOS) if not edita else alvos)):
        return "deny", "isto mostraria ou mudaria a credencial. O login é da pessoa; use o perfil do CLI"
    for c in comandos:
        alvos += alvos_do_terminal(c)
    for a in alvos:
        g = gerador_de(a, lista, cwd)
        if g:
            return "deny", f"{relativo(a, cwd)} é gerado. Mude a fonte e gere de novo: {g}"
    for c in comandos:
        motivo = pergunta_do_comando(c)
        if motivo:
            return "ask", motivo
    return None


def antes(pedido: dict, lista=None) -> dict:
    nome = pedido.get("toolName") or pedido.get("tool_name") or ""
    args = pedido.get("toolArgs") if "toolArgs" in pedido else pedido.get("tool_input")
    if not nome:
        r = ("ask", "a guarda não entendeu o pedido; confira antes de aceitar")
    else:
        r = decidir(nome, args if args is not None else {}, padroes() if lista is None else lista, pedido.get("cwd"))
    if not r:
        return {}
    d = {"permissionDecision": r[0], "permissionDecisionReason": f"{r[1]}. {SEM_DESVIO}"}
    return {**d, "hookSpecificOutput": {"hookEventName": "PreToolUse", **d}}          # o harness Local do VS Code lê daqui


PY = "python" if os.name == "nt" else "python3"          # no Windows, o ambiente .venv só tem python


def fim(pedido: dict) -> dict:
    """Pede o fechamento uma vez, e só se esta rodada mudou arquivo. Transcrição que não abre libera: o formato não é contrato."""
    if pedido.get("stop_hook_active"):
        return {}
    caminho = pedido.get("transcriptPath") or pedido.get("transcript_path")
    mudou = fechou = False
    try:
        with open(caminho, encoding="utf-8") as f:
            for linha in f:
                e = json.loads(linha)
                d = e.get("data") or {}
                if e.get("type") == "user.message":
                    mudou = fechou = False
                elif e.get("type") == "tool.execution_start" and EDITA.match(str(d.get("toolName"))):
                    mudou, fechou = True, False
                elif e.get("type") == "assistant.message" and MARCA_BRIEF in str(d.get("content")):
                    fechou = True
    except (OSError, TypeError, ValueError, AttributeError):
        return {}
    if not mudou or fechou:
        return {}
    d = {"decision": "block", "reason": "Você mudou arquivos. Antes de terminar, siga a skill /fechar-entrega e feche com o Outcome Brief, conferido por "
                                        f"`{PY} noturno/brief.py validar -`. Diga o que não foi verificado."}
    return {**d, "hookSpecificOutput": {"hookEventName": "Stop", **d}}


LEMBRETE = (f"Antes de consertar, procure no histórico: `{PY} governanca/licoes.py buscar \"<mensagem de erro>\"` (P55). "
            "Se o mesmo erro voltar igual, pare e pergunte à pessoa; não afrouxe a verificação para passar.")
SAIU_COM_ERRO = re.compile(r"exit(?:ed with)?(?: exit)? code:? [1-9]", re.I)
MENSAGEM_DE_ERRO = re.compile(r"\b(?:error|erro|falha|traceback|exception|can't open|not found|denied|refused|timed? ?out)\b", re.I)


def depois(pedido: dict) -> dict:
    """Só lembra quando há mensagem de erro: um `grep` que não acha nada também sai com 1."""
    r = pedido.get("toolResult") or pedido.get("tool_result") or pedido.get("tool_response") or ""
    r = r if isinstance(r, str) else json.dumps(r, ensure_ascii=False)
    if not (SAIU_COM_ERRO.search(r) and MENSAGEM_DE_ERRO.search(r)) or "licoes.py buscar" in r:
        return {}
    return {"additionalContext": LEMBRETE, "hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": LEMBRETE}}


def checar(hooks=HOOKS, raiz=RAIZ) -> list[str]:
    try:
        d = json.loads(hooks.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        return [f"{hooks.name} não abre ({type(e).__name__})"]
    ruins = []
    for evento, acao in (("preToolUse", "antes"), ("postToolUse", "depois"), ("postToolUseFailure", "falhou"), ("agentStop", "fim")):
        itens = (d.get("hooks") or {}).get(evento) or []
        if not itens:
            ruins.append(f"falta o evento {evento}")
        for i in itens:
            if i.get("matcher"):
                ruins.append(f"{evento}: com matcher, ferramenta de nome diferente passa sem a guarda")
            for so in ("bash", "powershell"):
                m = re.fullmatch(r"(?:python3|py) (\S+\.py) (\w+)", i.get(so) or "")
                if not m or not (raiz / m.group(1)).is_file() or m.group(2) != acao:
                    ruins.append(f"{evento}: o comando de {so} não aponta para `guarda.py {acao}`")
            if not 0 < i.get("timeoutSec", 0) <= 30:
                ruins.append(f"{evento}: sem prazo entre 1 e 30 s")
    for g in GUIAS:
        arqs = sorted(raiz.glob(g))
        ruins += [] if arqs else [f"guia {g} não existe"]
        ruins += [f"{a.relative_to(raiz).as_posix()}: `{c}` não está nem no GASTA nem no LIVRES da guarda" for a in arqs for c in sem_classe(a.read_text(encoding="utf-8"))]
    return ruins


def testar() -> int:
    import subprocess
    import tempfile
    import time

    import yaml
    casos = []
    ok = lambda n, c: casos.append(bool(c)) or print(("ok    " if c else "FALHA ") + n)          # noqa: E731
    real = padroes()
    y = yaml.safe_load(LISTA.read_text(encoding="utf-8"))["gerados"]
    ok("a lista lida sem biblioteca é igual à do PyYAML", real == [(p, e["gerador"]) for e in y for p in [*e["padroes"], *e.get("opcionais", [])]] and len(real) > 100)
    dec = lambda f, a, **k: (decidir(f, a, real, **k) or ("nada",))[0]          # noqa: E731
    sh = lambda c: dec("bash", {"command": c})          # noqa: E731
    G = "docs/INVENTARIO.md"

    for f, a in (("edit", {"path": G}), ("create", {"path": str(RAIZ / G)}), ("create_file", {"filePath": str(RAIZ / G)}), ("replace_string_in_file", {"filePath": G}),
                 ("multi_replace_string_in_file", {"replacements": [{"filePath": "README.md"}, {"filePath": G}]}), ("Edit", {"file_path": G}),
                 ("apply_patch", f"*** Begin Patch\n*** Update File: {G}\n@@\n-a\n+b\n*** End Patch"), ("apply_patch", {"input": f"*** Begin Patch\n*** Delete File: {G}\n"}),
                 ("edit", json.dumps({"path": G})), ("edit", {"path": "docs\\INVENTARIO.md"}), ("edit", {"path": "docs/../docs/./INVENTARIO.md"})):
        ok(f"editar arquivo gerado é negado ({f}: {str(a)[:50]!r})", dec(f, a) == "deny")
    ok("o caminho relativo conta a partir da pasta em que o agente está", dec("edit", {"path": "INVENTARIO.md"}, cwd=str(RAIZ / "docs")) == "deny")
    ok("a resposta diz o gerador", "gerar_inventario.py" in decidir("edit", {"path": G}, real)[1])
    ok("editar a fonte, e ler o gerado, não é barrado", dec("edit", {"path": "docs/gerar_inventario.py"}) == dec("view", {"path": G}) == dec("edit", {"path": "README.md"}) == "nada")
    for c in (f"echo x > {G}", f"sed -i '' 's/a/b/' {G}", f"rm -f {G}", f"cat a | tee {G}", f"cp a.md {G}", f"mv {G} x.md", f"rm README.md {G}", f"Set-Content {G} x"):
        ok(f"mudar arquivo gerado pelo terminal é negado ({c[:28]})", sh(c) == "deny")
    for c in ("git commit -m x", "git push", "cd x && git push origin main", "git -C /x commit -m y", "bash -c 'git push'", "git reset --hard", "git stash", "git diff -- a | git apply --reverse", "env -u DATABRICKS_CONFIG_FILE python3 x.py", "unset DATABRICKS_HOST",
              "DATABRICKS_CONFIG_PROFILE=x python3 y.py", "$env:DATABRICKS_HOST = 'x'", "git tag v1", "gh release create v1",
              "gh pr merge 3", "gh api -X POST /x", "databricks bundle deploy -t dev", "databricks jobs run-now 1 --profile p", "databricks --profile p api post /x", "/usr/local/bin/databricks apps stop x",
              "databricks jobs list; databricks jobs delete 3", "python3 governanca/paineis.py conferir", "python3 powerbi_migracao/migrar.py consultar x", "python governanca/kpis.py aplicar",
              "py governanca\\kpis.py conferir", "python3 governanca/aplicar_sql.py x.sql", "python3 powerbi_migracao/migrar.py recortes x --perfil p",
              "py powerbi_migracao\\migrar.py homologar x", "python3 governanca/cenario.py detectar --perfil p --destino c.s", "python3 governanca/genie.py criar",
              "python3 governanca/linhagem_base.py comparar --saida x --novo c.s --executar", "python3 powerbi_migracao/mudar.py aplicar x --aprovado-por eu", "python3 powerbi_migracao/mudar.py desfazer x",
              "python3 powerbi_migracao/migrar.py --perfil p --warehouse w consultar x", "python3 powerbi_migracao/migrar.py --perfil=p consultar x", "python3 powerbi_migracao/migrar.py --mais refazer x",
              "python3 powerbi_migracao/migrar.py \\\n  --perfil p \\\n  recortes x", "python3 'powerbi_migracao/migrar.py' consultar x"):
        ok(f"pede o sim: {c}", sh(c) == "ask")
    for c in ("git status", "git diff --stat", "git log --oneline -3", "ls docs", "python3 governanca/fabrica.py status --pasta specs/x", "python3 docs/validar_docs.py", "python3 governanca/kpis.py testar",
              "python3 bootstrap.py conferir", "python3 paineis_html/apresentacao.py conferir x", "python3 powerbi_migracao/mudar.py conferir x", "python3 powerbi_migracao/migrar.py ficticio x --destino c.s", "python3 governanca/linhagem_base.py comparar --saida x --novo c.s", "python3 powerbi_migracao/migrar.py --nome x tudo consultar", "python3 noturno/brief.py validar -", "databricks jobs list --profile p", "databricks bundle validate -t dev", "databricks --version", "databricks auth profiles",
              "gh run view 1", "gh pr list", "python3 governanca/portas.py gerar", "python3 governanca/aplicar_semantica.py testar", "cat docs/INVENTARIO.md | head", "git diff | rg -n '(token|senha|\\.databrickscfg)'", "cp docs/INVENTARIO.md /tmp/x", "python3 docs/gerar_inventario.py 2>&1"):
        ok(f"passa sem opinar: {c}", sh(c) == "nada")
    ok("mudar o projeto do Power BI pede o sim pelo motivo certo, sem falar em cota", all("projeto do Power BI" in pergunta_do_comando(f"python3 mudar.py {x} a") for x in ("aplicar", "desfazer")))
    ok("comando citado num guia e sem classificação é pego", sem_classe("rode `python3 powerbi_migracao/migrar.py inventado x` e `migrar.py recortes x`") == ["migrar.py inventado"])
    brief = "<!-- briefspec -->\\nGaps:\\n- o `git commit` pede o sim; databricks bundle deploy > docs/INVENTARIO.md"
    for c in (f"printf '%s\\n' '{brief}' | python3 noturno/brief.py validar -", f"cat <<'EOF' | python3 noturno/brief.py validar -\n{brief}\nEOF", 'rg "git push agora" docs'):
        ok(f"texto que só cita o comando passa ({c[:24]!r})", sh(c) == "nada")
    for c in (f"cat <<'EOF' > x.md\n{brief}\nEOF\ngit push", "bash <<'EOF'\ngit push\nEOF", "python3 - <<'EOF'\nimport os; os.system('git push origin')\nEOF", 'echo "agora $(git push origin)"', 'echo "agora `git push origin`"',
              "cat <<EOF\n$(git push origin)\nEOF", "git commit -m 'uma mensagem longa'", "git -C 'pasta com espaço' push", "eval 'git push origin'", "sh -c \"git push origin\""):
        ok(f"o comando de verdade, junto de texto, pede o sim ({c[:30]!r})", sh(c) == "ask")
    ok("ler a credencial é negado", sh("cat ~/.databrickscfg") == sh("databricks auth token") == dec("view", {"path": "/home/x/.databrickscfg"}) == "deny")
    ok("gravar token em arquivo é negado", dec("create", {"path": "a.py", "file_text": "t='dapi" + "0" * 32 + "'"}) == "deny")
    ok("arquivo de mesmo nome fora do repositório não é da guarda", dec("edit", {"path": "/tmp/docs/INVENTARIO.md"}) == "nada")
    ok("ferramenta de nome novo com comando também é lida", dec("run_in_terminal", {"command": "git push"}) == dec("Bash", {"command": "git push"}) == "ask")

    def rodar(acao, entrada):
        t = time.monotonic()
        r = subprocess.run([sys.executable, "-S", __file__, acao], input=entrada, capture_output=True, text=True, encoding="utf-8")          # -S: sem bibliotecas instaladas
        return r.returncode, r.stdout, time.monotonic() - t
    c, s, seg = rodar("antes", json.dumps({"toolName": "edit", "toolArgs": {"path": G}, "cwd": str(RAIZ)}))
    ok("o comando sai com 0 e responde nos dois formatos, sem biblioteca instalada", c == 0 and json.loads(s)["permissionDecision"] == json.loads(s)["hookSpecificOutput"]["permissionDecision"] == "deny")
    ok("responde bem antes do prazo do hook", seg < 5)
    ok("formato do VS Code (tool_name, tool_input)", json.loads(rodar("antes", json.dumps({"tool_name": "Bash", "tool_input": {"command": "git push"}}))[1])["permissionDecision"] == "ask")
    ok("pedido comum sai com 0 e sem opinião", rodar("antes", json.dumps({"toolName": "view", "toolArgs": {"path": "README.md"}}))[:2] == (0, "{}\n"))
    for nome, e in (("vazia", ""), ("quebrada", "{"), ("que não é objeto", "[]"), ("sem ferramenta", "{}")):
        c, s, _ = rodar("antes", e)
        ok(f"entrada {nome} pergunta, em vez de liberar", c == 0 and json.loads(s)["permissionDecision"] == "ask")
    c, s, _ = rodar("falhou", "{}")
    ok("depois de uma falha, lembra do histórico, com a saída 2 que o Copilot lê", c == 2 and "licoes.py buscar" in s)

    res = lambda t: {"toolResult": {"resultType": "success", "textResultForLlm": t}}          # noqa: E731
    ok("comando que saiu com erro lembra do histórico, nos dois formatos", "licoes.py buscar" in str(json.loads(rodar("depois", json.dumps(res("can't open file 'x'\n<shellId: 0 completed with exit code 2>")))[1]).get("additionalContext"))
       and depois({"tool_response": "Traceback\nexit code 1"})["hookSpecificOutput"]["additionalContext"])
    ok("comando que deu certo, ou busca que não achou nada, não lembra", depois(res("erro: nenhum\n<shellId: 0 completed with exit code 0>")) == depois(res("<shellId: 0 completed with exit code 1>")) == depois({}) == {})

    with tempfile.TemporaryDirectory() as t:
        tr = pathlib.Path(t) / "e.jsonl"
        msg = lambda tp, **d: json.dumps({"type": tp, "data": d})          # noqa: E731
        u, ed, fe = msg("user.message", content="x"), msg("tool.execution_start", toolName="apply_patch"), msg("assistant.message", content=MARCA_BRIEF)

        def parar(*ls, **k):
            tr.write_text("\n".join(ls), encoding="utf-8")
            return fim({"transcriptPath": str(tr), **k}).get("decision")
        ok("mudou arquivo e não fechou: pede o fechamento", parar(u, ed) == "block")
        ok("na segunda vez, deixa passar", parar(u, ed, stop_hook_active=True) is None)
        ok("mudou e fechou: passa", parar(u, ed, fe) is None)
        ok("editou depois de fechar: pede de novo", parar(u, ed, fe, ed) == "block")
        ok("só conversa, ou mudança de um pedido anterior: passa", parar(u) is None and parar(u, ed, fe, u) is None)
        ok("transcrição que não abre, ou de outro formato, passa", fim({}) == fim({"transcriptPath": t + "/nao"}) == {} and parar("[]") is None and parar("{") is None)

        ok("a configuração do repositório está certa", checar() == [])
        h = pathlib.Path(t) / "h.json"

        def com(muda):
            d = json.loads(HOOKS.read_text(encoding="utf-8"))
            muda(d["hooks"])
            h.write_text(json.dumps(d), encoding="utf-8")
            return [x for x in checar(h) if "LIVRES" not in x]
        ok("evento que falta é pego", com(lambda d: d.pop("preToolUse")))
        ok("script que não existe é pego", com(lambda d: d["preToolUse"][0].update(bash="python3 governanca/nao.py antes")))
        ok("sem o comando do Windows é pego", com(lambda d: d["agentStop"][0].pop("powershell")))
        ok("matcher que deixa ferramenta de fora é pego", com(lambda d: d["preToolUse"][0].update(matcher="edit")))
        ok("sem prazo é pego", com(lambda d: d["preToolUse"][0].pop("timeoutSec")))
        h.write_text("{", encoding="utf-8")
        ok("configuração quebrada é pega", checar(h))
    print(f"{sum(casos)}/{len(casos)}")
    return 0 if all(casos) else 1


def main(args) -> int:
    for s in (sys.stdin, sys.stdout):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    if args == ["checar"]:
        ruins = checar()
        print("\n".join(ruins) or "guarda ok: 4 eventos ligados, no macOS, no Linux e no Windows")
        return 1 if ruins else 0
    if args == ["testar"]:
        return testar()
    if args not in (["antes"], ["depois"], ["falhou"], ["fim"]):
        print(__doc__)
        return 2
    try:
        pedido = json.loads(sys.stdin.read() or "{}")
        pedido = pedido if isinstance(pedido, dict) else {}
    except ValueError:
        pedido = {}
    if args == ["falhou"]:
        print(LEMBRETE)
        return 2
    try:
        r = {"antes": antes, "depois": depois, "fim": fim}[args[0]](pedido)
    except Exception as e:          # noqa: BLE001  a guarda com defeito pergunta; não libera nem trava tudo
        motivo = {"permissionDecision": "ask", "permissionDecisionReason": f"a guarda falhou ({type(e).__name__}); confira antes de aceitar"}
        r = {**motivo, "hookSpecificOutput": {"hookEventName": "PreToolUse", **motivo}} if args == ["antes"] else {}
    print(json.dumps(r, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

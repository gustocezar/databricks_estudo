#!/usr/bin/env python3
"""Tags obrigatórias de computação e de tabelas (C02, P44).

A decisão do dono fica em governanca/tags_obrigatorias.yml. Este script lê o arquivo e:

  checar      sem rede: todo job e pipeline dos bundles do repositório tem as tags obrigatórias, com os valores de um
              mesmo perfil e environment = ${bundle.target}; com politica_id preenchido no perfil, também o vínculo
              à política de uso (budget_policy_id ou usage_policy_id). O CI roda em todo push.
  testar      sem rede: a checagem reprova cada contraexemplo e aprova o repositório.
  inventario  API REST, sem warehouse: jobs, pipelines, apps e warehouse do workspace, com as tags que faltam e a
              política efetiva; grava governanca/tags_inventario.json (só nomes, IDs e tags; nenhum usuário).
  politicas   sem rede: imprime o passo a passo da tela para criar as políticas de uso de cada perfil e o que
              vincular depois.

As tags das tabelas (domain, data_owner, subject_area) são medidas pela regra TAG01 da conformidade, que lê o mesmo
arquivo. O como alterar está em governanca/TAGS_OBRIGATORIAS.md.

Uso: python3 governanca/tags_obrigatorias.py checar|testar|inventario|politicas
"""
import copy
import datetime
import json
import pathlib
import re
import subprocess
import sys

import yaml

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parent
CONFIG = AQUI / "tags_obrigatorias.yml"
INVENTARIO = AQUI / "tags_inventario.json"
PERFIL_CLI = "dbx-workshop"
ALVO = "${bundle.target}"


def ler_config():
    return yaml.safe_load(CONFIG.read_text(encoding="utf-8"))


def perfil_de(tags, cfg):
    """o perfil cujo project é o do recurso (ou None)."""
    for nome, p in cfg["computacao"]["perfis"].items():
        if tags.get("project") == p["tags"]["project"]:
            return nome, p
    return None, None


def problemas(tipo, nome, d, cfg):
    """o que falta num recurso de bundle (job ou pipeline): lista de textos; vazia = ok."""
    comp = cfg["computacao"]
    tags = d.get("tags") or {}
    achados = [f"{tipo} {nome}: falta a tag {t}" for t in comp["obrigatorias"] if t not in tags]
    if "environment" in tags and tags["environment"] != ALVO and tags["environment"] not in comp["ambientes"]:
        achados.append(f"{tipo} {nome}: environment = {tags['environment']} (use {ALVO} ou um de {comp['ambientes']})")
    if "project" in tags:
        pnome, p = perfil_de(tags, cfg)
        if p is None:
            achados.append(f"{tipo} {nome}: project = {tags['project']} não é de nenhum perfil de {CONFIG.name}")
        else:
            achados += [f"{tipo} {nome}: {k} = {tags.get(k)} (o perfil {pnome} pede {v})"
                        for k, v in p["tags"].items() if k in tags and tags[k] != v]
            if p.get("politica_id"):
                vinc = d.get("budget_policy_id") or d.get("usage_policy_id")
                if vinc != p["politica_id"]:
                    achados.append(f"{tipo} {nome}: sem vínculo à política {p['politica']} "
                                   f"(budget_policy_id: {p['politica_id']}); hoje: {vinc or 'nenhum'}")
    return achados


def recursos_dos_bundles():
    """(arquivo, tipo, chave, definição) de todo job e pipeline declarado nos bundles do repositório."""
    try:
        arquivos = subprocess.run(["git", "ls-files", "*databricks.yml", "*resources/*.yml"], cwd=RAIZ,
                                  capture_output=True, text=True, check=True).stdout.split()
    except (OSError, subprocess.CalledProcessError):
        arquivos = [a.relative_to(RAIZ).as_posix() for a in list(RAIZ.rglob("databricks.yml")) + list(RAIZ.rglob("resources/*.yml"))
                    if ".claude" not in a.relative_to(RAIZ).parts]   # sem as worktrees de outras sessões (N44)
    for a in sorted(set(arquivos)):
        doc = yaml.safe_load((RAIZ / a).read_text(encoding="utf-8")) or {}
        for tipo in ("jobs", "pipelines"):
            for chave, d in ((doc.get("resources") or {}).get(tipo) or {}).items():
                yield a, tipo[:-1], chave, d or {}


def checar_repositorio(cfg):
    achados, total = [], 0
    for arquivo, tipo, chave, d in recursos_dos_bundles():
        total += 1
        achados += [f"{arquivo}: {x}" for x in problemas(tipo, chave, d, cfg)]
    return total, achados


def avisos(cfg):
    comp = cfg["computacao"]
    out = [f"aviso: {t} = {p['tags'][t]} no perfil {n} é provisório; o dono troca pelo definitivo em {CONFIG.name}"
           for n, p in comp["perfis"].items() for t in comp.get("provisorios", []) if t in p["tags"]]
    out += [f"aviso: a política {p['politica']} (perfil {n}) ainda não tem politica_id; o vínculo não é exigido"
            for n, p in comp["perfis"].items() if p.get("politica") and not p.get("politica_id")]
    return out


def cmd_checar():
    cfg = ler_config()
    total, achados = checar_repositorio(cfg)
    for a in avisos(cfg):
        print(a)
    for a in achados:
        print("FALHA", a)
    print(f"{total} recursos de bundle; {len(achados)} falha(s)")
    sys.exit(1 if achados else 0)


def cmd_testar():
    cfg = copy.deepcopy(ler_config())
    for perfil in cfg["computacao"]["perfis"].values():   # os casos de tag isolam a política (testada à parte, com_id)
        perfil["politica_id"] = None
    ok_tags = dict(cfg["computacao"]["perfis"]["pos-venda"]["tags"], environment=ALVO)
    casos = [
        ("job com as 4 tags do perfil", {"tags": ok_tags}, cfg, 0),
        ("falta cost_center", {"tags": {k: v for k, v in ok_tags.items() if k != "cost_center"}}, cfg, 1),
        ("sem nenhuma tag", {}, cfg, 4),
        ("environment fora da lista", {"tags": dict(ok_tags, environment="qa")}, cfg, 1),
        ("environment literal permitido", {"tags": dict(ok_tags, environment="prod")}, cfg, 0),
        ("perfis misturados (team de outro perfil)", {"tags": dict(ok_tags, team="plataforma")}, cfg, 1),
        ("project de nenhum perfil", {"tags": dict(ok_tags, project="outro")}, cfg, 1),
    ]
    com_id = copy.deepcopy(cfg)
    com_id["computacao"]["perfis"]["pos-venda"]["politica_id"] = "11111111-2222-3333-4444-555555555555"
    casos += [
        ("política exigida e ausente", {"tags": ok_tags}, com_id, 1),
        ("política exigida e vinculada", {"tags": ok_tags, "budget_policy_id": "11111111-2222-3333-4444-555555555555"}, com_id, 0),
        ("política exigida, vinculada pelo usage_policy_id", {"tags": ok_tags, "usage_policy_id": "11111111-2222-3333-4444-555555555555"}, com_id, 0),
        ("política exigida e outra vinculada", {"tags": ok_tags, "budget_policy_id": "outra"}, com_id, 1),
    ]
    falhas = 0
    for nome, d, c, esperado in casos:
        obtido = len(problemas("job", "teste", d, c))
        certo = obtido == esperado
        falhas += not certo
        print(f"{'ok ' if certo else 'ERRO'} {nome}: {obtido} achado(s), esperado {esperado}")
    total, achados = checar_repositorio(cfg)
    certo = total > 0 and not achados
    falhas += not certo
    print(f"{'ok ' if certo else 'ERRO'} o repositório passa: {total} recursos, {len(achados)} falha(s)")
    n = len(casos) + 1
    print(f"{n - falhas}/{n} ok")
    sys.exit(1 if falhas else 0)


def api(caminho):
    r = subprocess.run(["databricks", "api", "get", caminho, "--profile", PERFIL_CLI], capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"{caminho}: {r.stderr.strip()[:200]}")
    return json.loads(r.stdout or "{}")


def limpo(nome):
    return re.sub(r"^\[dev [^\]]+\]\s*", "", nome or "")   # o prefixo do modo development traz o usuário (L70)


def gerido_por(s):
    """quem manda no recurso: o bundle (nome tirado do caminho, sem o usuário), a tela ou a API."""
    dep = s.get("deployment") or {}
    if dep.get("kind") == "BUNDLE":
        m = re.search(r"/\.bundle/([^/]+)/", dep.get("metadata_file_path", ""))
        nome = f"bundle {m.group(1)}" if m else "bundle"
        return nome + (" (editado pela API: drift, L121)" if s.get("edit_mode") == "EDITABLE" else "")
    return "tela ou API"


def cmd_inventario():
    cfg = ler_config()
    obrig = cfg["computacao"]["obrigatorias"]
    linhas = []

    def linha(tipo, rid, nome, tags, politica, gerido, perfil_app=None):
        pnome, p = perfil_de(tags, cfg)
        erradas = [k for k, v in (p["tags"].items() if p else []) if k in tags and tags[k] != v]
        linhas.append({"tipo": tipo, "id": rid, "nome": limpo(nome), "gerido_por": gerido, "perfil": pnome or perfil_app,
                       "faltam": [] if tipo == "app" else [t for t in obrig if t not in tags], "fora_do_perfil": erradas,
                       "tags": {k: v for k, v in tags.items() if k in obrig}, "politica_efetiva": politica})

    token = ""
    while True:
        d = api("/api/2.2/jobs/list?limit=100" + (f"&page_token={token}" if token else ""))
        for j in d.get("jobs", []):
            g = api(f"/api/2.2/jobs/get?job_id={j['job_id']}")
            s = g.get("settings", {})
            gerido = gerido_por(s)
            linha("job", str(j["job_id"]), s.get("name"), s.get("tags") or {},
                  g.get("effective_budget_policy_id") or g.get("effective_usage_policy_id"), gerido)
        token = d.get("next_page_token")
        if not token:
            break
    for p in api("/api/2.0/pipelines?max_results=100").get("statuses", []):
        g = api(f"/api/2.0/pipelines/{p['pipeline_id']}")
        s = g.get("spec", {})
        linha("pipeline", p["pipeline_id"], s.get("name") or p.get("name"), s.get("tags") or {},
              g.get("effective_budget_policy_id") or s.get("budget_policy_id") or s.get("usage_policy_id"),
              gerido_por(s))
    apps = {a: n for n, p in cfg["computacao"]["perfis"].items() for a in p.get("apps", [])}
    for a in api("/api/2.0/apps").get("apps", []):
        linha("app", a["name"], a["name"], {}, a.get("effective_budget_policy_id") or a.get("budget_policy_id")
              or a.get("usage_policy_id"), "app (sem tags: o custo ganha as tags pela política)", apps.get(a["name"]))
    for w in api("/api/2.0/sql/warehouses").get("warehouses", []):
        linha("warehouse", w["id"], w["name"], {t["key"]: t["value"] for t in (w.get("tags") or {}).get("custom_tags", [])},
              None, "plataforma (Free Edition não edita, L116)")
    INVENTARIO.write_text(json.dumps({"gerado_em": datetime.date.today().isoformat(), "obrigatorias": obrig,
                                      "recursos": linhas}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("| tipo | nome | gerido por | perfil | faltam | política |\n|---|---|---|---|---|---|")
    for x in linhas:
        print(f"| {x['tipo']} | {x['nome']} | {x['gerido_por']} | {x['perfil'] or '—'} | "
              f"{', '.join(x['faltam']) or ('— (só a política)' if x['tipo'] == 'app' else 'nada')}{' · fora do perfil: ' + ', '.join(x['fora_do_perfil']) if x['fora_do_perfil'] else ''} | "
              f"{x['politica_efetiva'] or 'nenhuma'} |")
    completos = sum(1 for x in linhas if not x["faltam"] and not x["fora_do_perfil"] and x["tipo"] in ("job", "pipeline"))
    total = sum(1 for x in linhas if x["tipo"] in ("job", "pipeline"))
    print(f"\n{INVENTARIO.name}: {len(linhas)} recursos; jobs e pipelines com as {len(obrig)} tags: {completos} de {total}")


def cmd_politicas():
    cfg = ler_config()
    comp = cfg["computacao"]
    print("Políticas de uso serverless (Serverless usage policies, antes budget policies). Crie pela tela: no Free\n"
          "Edition a API delas é só de conta (/api/2.1/accounts/.../budget-policies), sem acesso aqui (L122).\n")
    n = 0
    for nome, p in comp["perfis"].items():
        if not p.get("politica"):
            continue
        n += 1
        tags = dict(p["tags"], environment="dev")
        print(f"## Política {n} · {p['politica']} (perfil {nome})\n")
        print("1. No workspace, clique no seu usuário (canto superior direito) > Settings.")
        print("2. Em Workspace admin > Compute, ache Serverless usage policies (pode aparecer como Serverless budget "
              "policies) e clique em Manage.")
        print(f"3. Create policy. Nome: {p['politica']}.")
        print("4. Em Custom tags, acrescente uma linha por tag:")
        for k in comp["obrigatorias"]:
            print(f"     {k} = {tags[k]}" + ("   (provisório)" if k in comp.get("provisorios", []) else ""))
        print("5. Na aba Permissions, dê permissão de uso a você (e a quem mais rodar trabalho deste perfil). Salve.")
        print(f"6. Recursos que entram nela: {p['recursos']}.\n")
    print("## Depois de criar\n")
    print("7. Vincule pela tela a política pos-venda ao job dqx-studio-task-runner (Jobs > o job > Job details > Usage\n"
          "   policy) e me avise: `tags_obrigatorias.py inventario` lê o ID efetivo pela API. Se a página da política\n"
          "   mostrar o ID, pode copiar de lá.")
    print(f"8. Cole cada ID em politica_id no {CONFIG.name}. Daí em diante o CI exige `budget_policy_id: <ID>` em todo job\n"
          "   e pipeline do perfil nos bundles; pipeline disparado por job não herda a política do job.")
    print("9. Apps e jobs fora de bundle recebem o vínculo pela API, com o sim do dono (workspace muda):")
    print('     databricks apps update <app> --json \'{"budget_policy_id": "<ID>"}\' --profile dbx-workshop')
    print('     databricks jobs update --json \'{"job_id": <id>, "new_settings": {"budget_policy_id": "<ID>"}}\' --profile dbx-workshop')
    print("10. Confira: inventario sem falta, PLT01 em 100% e, em pos_venda.finops, CO-03-01b sem custo sem dono.")


COMANDOS = {"checar": cmd_checar, "testar": cmd_testar, "inventario": cmd_inventario, "politicas": cmd_politicas}

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in COMANDOS:
        sys.exit(__doc__)
    COMANDOS[sys.argv[1]]()

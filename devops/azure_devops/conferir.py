#!/usr/bin/env python3
"""Confere a esteira do Azure DevOps e o bundle, sem rede. Roda na máquina e no primeiro estágio do pipeline.

    python conferir.py checar            # as travas da esteira
    python conferir.py checar --pronto   # também reprova campo <> por preencher e exige o databricks.yml
    python conferir.py testar            # tira cada trava e confere que o checar reprova

| Regra | O que exige |
|---|---|
| D01 | produção só depois de homologação, homologação só depois de dev, e dev só depois da conferência, sempre com sucesso |
| D02 | produção só com tag de versão (v*), e a tag tem de ter saído do main |
| D03 | todo deploy passa por um ambiente do Azure DevOps, onde fica a aprovação |
| D04 | uma conexão de serviço e um grupo de variáveis por ambiente |
| D05 | nenhum token, senha ou segredo no YAML |
| D06 | CLI com versão fixa e soma conferida |
| D07 | o bundle tem dev, hml e prd; hml e prd em modo production, rodando como service principal |
| D08 | nenhum endereço de workspace no bundle |
| D09 | agenda nasce pausada ou ligada por variável |
| D10 | o job `conferencia` roda em dev e em hml, depois do deploy, e existe no bundle |
| D11 | (--pronto) nenhum campo <> por preencher |
"""
import pathlib
import re
import shutil
import sys
import tempfile

import yaml

AQUI = pathlib.Path(__file__).resolve().parent
ESTEIRA = ("azure-pipelines.yml", "implantar.yml")
ORDEM = {"dev": "conferencia", "hml": "dev", "prd": "hml"}
SEGREDO = re.compile(r"dapi[0-9a-f]{16,}|DATABRICKS_TOKEN|client_?secret|password|senha\s*:", re.I)
HOST = re.compile(r"https://[^\s\"']*(azuredatabricks\.net|databricks\.com)")


def sem_comentario(texto):
    return "\n".join(re.sub(r"(^|\s)#(?!#vso).*$", "", l) for l in texto.splitlines())


def checar(pasta, pronto=False):
    pasta = pathlib.Path(pasta)
    falta = [n for n in ESTEIRA if not (pasta / n).is_file()]
    if falta:
        return [f"D01 falta o arquivo {n}" for n in falta]
    raiz = pasta
    bundle = pasta / "databricks.yml"
    if not bundle.is_file():
        raiz, bundle = pasta / "modelo", pasta / "modelo" / "databricks.modelo.yml"
        if pronto or not bundle.is_file():
            return ["D07 falta o databricks.yml na raiz: copie o de modelo/"]
    recursos = sorted((raiz / ("resources" if raiz == pasta else "resources_modelo")).rglob("*.y*ml"))
    textos = {p: sem_comentario(p.read_text(encoding="utf-8")) for p in [*(pasta / n for n in ESTEIRA), bundle, *recursos]}
    esteira, passos = (textos[pasta / n] for n in ESTEIRA)
    falhas = []

    def exige(regra, cond, texto):
        if not cond:
            falhas.append(f"{regra} {texto}")

    estagios = {e["stage"]: e for e in yaml.safe_load(esteira)["stages"]}
    chamadas = {}
    for alvo, antes in ORDEM.items():
        e = estagios.get(alvo) or {}
        cond = str(e.get("condition", ""))
        exige("D01", e.get("dependsOn") == antes and "succeeded()" in cond and not re.search(r"always\(|failed\(|succeededOrFailed", cond),
              f"o estágio {alvo} tem de depender de {antes}, com succeeded()")
        jobs = e.get("jobs") or []
        exige("D03", len(jobs) == 1 and jobs[0].get("template") == "implantar.yml", f"o estágio {alvo} só pode usar o implantar.yml")
        chamadas[alvo] = (jobs[0].get("parameters") or {}) if jobs else {}
        exige("D03", chamadas[alvo].get("alvo") == alvo, f"o estágio {alvo} implanta em outro ambiente")
    exige("D01", set(estagios) == {"conferencia", *ORDEM}, "estágio a mais ou a menos na esteira")
    exige("D01", "conferir.py checar --pronto" in str(estagios.get("conferencia")), "o primeiro estágio tem de rodar o conferir.py checar --pronto")
    cond = str((estagios.get("prd") or {}).get("condition", ""))
    exige("D02", re.fullmatch(r"and\(succeeded\(\),\s*startsWith\(variables\['Build\.SourceBranch'\],\s*'refs/tags/v'\)\)", cond), "produção só com tag v*")
    exige("D02", re.search(r"if eq\(parameters\.alvo, 'prd'\).*\n\s+- script: git merge-base --is-ancestor HEAD origin/main\n", passos)
          and "fetchDepth: 0" in passos, "falta conferir que a versão saiu do main")
    job = yaml.safe_load(passos)["jobs"]
    exige("D03", len(job) == 1 and "deployment" in job[0] and job[0].get("environment") == "databricks-${{ parameters.alvo }}",
          "o deploy tem de ser um `deployment` no ambiente databricks-<alvo>")
    conexoes = [c.get("conexao") for c in chamadas.values()]
    grupos = [[v.get("group") for v in (estagios.get(a) or {}).get("variables") or []] for a in ORDEM]
    exige("D04", all(conexoes) and len(set(conexoes)) == 3 and "azureSubscription: ${{ parameters.conexao }}" in passos,
          "cada ambiente tem a sua conexão de serviço")
    exige("D04", all(len(g) == 1 and g[0] for g in grupos) and len({g[0] for g in grupos if g}) == 3, "cada ambiente tem o seu grupo de variáveis")
    for p, t in textos.items():
        exige("D05", not SEGREDO.search(t), f"{p.name}: token, senha ou segredo no YAML")
    fixas = {v.get("name"): str(v.get("value", "")) for v in yaml.safe_load(esteira).get("variables") or []}
    exige("D06", re.fullmatch(r"\d+\.\d+\.\d+", fixas.get("CLI_VERSAO", "")) and re.fullmatch(r"[0-9a-f]{64}", fixas.get("CLI_SHA256", ""))
          and "sha256sum --check" in passos, "CLI sem versão fixa ou sem a soma conferida")
    exige("D06", not re.search(r"curl[^\n]*\|\s*(sudo\s+)?(ba)?sh", passos + esteira), "script baixado e executado direto")

    # no texto do bundle, <campo> por preencher ainda é YAML válido
    alvos = yaml.safe_load(textos[bundle]).get("targets") or {}
    exige("D07", set(alvos) >= set(ORDEM), "o bundle precisa de dev, hml e prd")
    for a in ("hml", "prd"):
        t = alvos.get(a) or {}
        exige("D07", t.get("mode") == "production" and (t.get("run_as") or {}).get("service_principal_name"),
              f"{a} tem de ser mode: production, com run_as de um service principal")
    exige("D07", (alvos.get("dev") or {}).get("mode") == "development", "dev tem de ser mode: development")
    jobs = {}
    for p in [bundle, *recursos]:
        exige("D08", not HOST.search(textos[p]) and not re.search(r"^\s*host\s*:", textos[p], re.M), f"{p.name}: endereço de workspace fixo")
        for m in re.finditer(r"^\s*(?:pause_status|pause)\s*:\s*(\S+)", textos[p], re.M):
            exige("D09", m.group(1).strip("\"'") == "PAUSED" or m.group(1).strip("\"'").startswith("${var."), f"{p.name}: agenda ligada no código")
        agendas = len(re.findall(r"^\s*(?:schedule|trigger|continuous)\s*:", textos[p], re.M))
        exige("D09", agendas <= len(re.findall(r"^\s*pause_status\s*:", textos[p], re.M)), f"{p.name}: agenda sem pause_status")
        jobs.update(((yaml.safe_load(textos[p]) or {}).get("resources") or {}).get("jobs") or {})
    exige("D10", all(chamadas[a].get("conferir_depois") is True for a in ("dev", "hml")) and "conferencia" in jobs
          and 'if [ "$CONFERIR" = "True" ]; then databricks bundle run -t "$ALVO" conferencia; fi' in passos,
          "o job conferencia tem de existir e rodar em dev e em hml")
    if pronto:
        for p, t in textos.items():
            for campo in sorted(set(re.findall(r"<[a-z_]+>", t))):
                falhas.append(f"D11 {p.name}: falta preencher {campo}")
    return falhas


# (regra, arquivo, trecho, trecho sem a trava)
QUEBRAS = [
    ("D01", "azure-pipelines.yml", "    dependsOn: hml\n", "    dependsOn: dev\n"),
    ("D01", "azure-pipelines.yml", "    condition: succeeded()\n", "    condition: always()\n"),
    ("D01", "azure-pipelines.yml", "python conferir.py checar --pronto", "echo ok"),
    ("D02", "azure-pipelines.yml", "    condition: and(succeeded(), startsWith(variables['Build.SourceBranch'], 'refs/tags/v'))", "    condition: succeeded()"),
    ("D02", "implantar.yml", "git merge-base --is-ancestor HEAD origin/main", "echo ok"),
    ("D02", "implantar.yml", "fetchDepth: 0", "fetchDepth: 1"),
    ("D03", "implantar.yml", "    environment: databricks-${{ parameters.alvo }}", "    environment: databricks-dev"),
    ("D03", "azure-pipelines.yml", "{ alvo: hml,", "{ alvo: prd,"),
    ("D04", "azure-pipelines.yml", "conexao: databricks-prd", "conexao: databricks-dev"),
    ("D04", "azure-pipelines.yml", "- group: databricks-prd", "- group: databricks-hml"),
    ("D05", "implantar.yml", "DATABRICKS_AUTH_TYPE: azure-cli", "DATABRICKS_TOKEN: $(TOKEN)"),
    ("D06", "implantar.yml", "sha256sum --check", "cat"),
    ("D06", "azure-pipelines.yml", "value: 1.31.0", "value: latest"),
    ("D07", "databricks.yml", "  prd:\n    mode: production", "  prd:\n    mode: development"),
    ("D07", "databricks.yml", "    run_as: *executor\n", ""),
    ("D08", "databricks.yml", "  dev:\n", "  dev:\n    workspace:\n      host: https://adb-1.1.azuredatabricks.net\n"),
    ("D09", "resources/conferencia.job.yml", "      max_concurrent_runs: 1\n", "      schedule:\n        pause_status: UNPAUSED\n"),
    ("D09", "resources/conferencia.job.yml", "      max_concurrent_runs: 1\n", "      schedule:\n        timezone_id: America/Sao_Paulo\n"),
    ("D10", "azure-pipelines.yml", "conexao: databricks-hml, conferir_depois: true", "conexao: databricks-hml, conferir_depois: false"),
    ("D10", "resources/conferencia.job.yml", "    conferencia:\n", "    outro:\n"),
    ("D11", "databricks.yml", "name: projeto_x", "name: <nome_do_projeto>"),
]


def montar(pasta):
    """Uma cópia preenchida, como ficaria no repositório da empresa."""
    for n in ESTEIRA:
        shutil.copy(AQUI / n, pasta / n)
    shutil.copy(AQUI / "modelo/databricks.modelo.yml", pasta / "databricks.yml")
    shutil.copytree(AQUI / "modelo/resources_modelo", pasta / "resources")
    shutil.copytree(AQUI / "modelo/src", pasta / "src")
    for p in [pasta / "databricks.yml", *(pasta / "resources").glob("*.yml")]:
        p.write_text(re.sub(r"<[a-z_]+>", "projeto_x", p.read_text(encoding="utf-8")), encoding="utf-8")


def testar():
    casos = [("o modelo do repositório passa", checar(AQUI) == [])]
    casos.append(("o modelo sem preencher não passa no --pronto", checar(AQUI, pronto=True) != []))
    with tempfile.TemporaryDirectory() as d:
        casos.append(("pasta vazia reprova", checar(d) != []))
    for i, (regra, arq, de, para) in enumerate([(None, None, "", ""), *QUEBRAS]):
        with tempfile.TemporaryDirectory() as d:
            pasta = pathlib.Path(d)
            montar(pasta)
            if regra is None:
                casos.append(("a cópia preenchida passa no --pronto", checar(pasta, pronto=True) == []))
                casos.append(("código de saída 0 quando passa", main(["checar", "--pronto", "--pasta", d], calado=True) == 0))
                continue
            p = pasta / arq
            t = p.read_text(encoding="utf-8")
            assert de in t, f"quebra {i} ({regra}) não achou o trecho"
            p.write_text(t.replace(de, para), encoding="utf-8")
            r = checar(pasta, pronto=True)
            casos.append((f"{regra}: {arq} sem a trava reprova ({de.strip()[:45]!r})", any(f.startswith(regra) for f in r)))
            if i == 1:
                casos.append(("código de saída 1 quando reprova", main(["checar", "--pasta", d], calado=True) == 1))
    for nome, ok in casos:
        print(("ok    " if ok else "FALHA ") + nome)
    print(f"{sum(ok for _, ok in casos)}/{len(casos)}")
    return 0 if all(ok for _, ok in casos) else 1


def main(argv, calado=False):
    if argv[:1] == ["testar"]:
        return testar()
    if argv[:1] != ["checar"]:
        print(__doc__)
        return 2
    pasta = argv[argv.index("--pasta") + 1] if "--pasta" in argv[:-1] else AQUI
    falhas = checar(pasta, "--pronto" in argv)
    if not calado:
        print("\n".join("FALHA " + f for f in falhas) or "esteira ok")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

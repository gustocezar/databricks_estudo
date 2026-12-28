"""Fábrica: um só próximo passo de uma base, lido das evidências gravadas (P54).

Ideia tirada do Converge (`cvg compose status` e `evidence-to-next-pass`, MIT): a ordem do trabalho vem do que está
gravado na pasta da base, não da memória de quem conduz, e falha fechado. Só lê arquivos: sem rede, sem cota, não muda
nada.

    python3 governanca/fabrica.py status --pasta specs/<apelido> [--json]
    python3 governanca/fabrica.py status --todas [--json]       # toda pasta de specs/ com TAREFAS.md
    python3 governanca/fabrica.py evidencia --pasta specs/<apelido> --tarefa T#.#   # roda a verificação da tarefa e grava
    python3 governanca/fabrica.py testar                          # sem rede, no CI

A saída tem sempre exatamente um próximo passo (`NEXT=`) e um destes estados:

| Estado | Quer dizer | Quem age |
|---|---|---|
| `INICIAR` | a pasta da base não existe ou não tem `TAREFAS.md` | dono (G0) |
| `BLOQUEADO` | o `TAREFAS.md` não tem nenhuma tarefa; ou uma tarefa marcada [x] não tem prova: "Resultado" vazio, ou a decisão que a verificação pede (D-###) não está em `DECISOES.md` | agente (corrigir o registro) |
| `ESPERA_DONO` | a próxima tarefa é um gate (G0 a G11): só o dono decide | dono |
| `SEGUIR` | a próxima tarefa é do agente, dentro das restrições do SPEC § 5 | agente |
| `PRONTO` | nenhuma tarefa aberta; o que ficou de lado tem o motivo anotado | ninguém |
| `ARQUIVADA` | a pasta tem `ARQUIVADA.md`: o dono encerrou a base, com o motivo e a data; nada mais a fazer | ninguém |

Regras de leitura:
- tarefa aberta fica **de lado com motivo** só quando o "Resultado" começa por uma dispensa explícita (`DE_LADO`:
  "não rodado", "não feito", "não se aplica", "fora do plano", "de lado"): não para a fábrica, mas aparece na lista.
  Outro texto ("aguardando escolha do dono") não dispensa: a tarefa segue aberta. Tarefa de gate só fica de lado com
  a decisão do dono que a dispensa (D-###) registrada em `DECISOES.md` (reavaliação de 14/12);
- a trilha do DQX que a D-002 não escolheu é ignorada;
- a ordem vale: a próxima é a primeira aberta, de cima para baixo, como manda o SPEC; uma tarefa [x] depois de uma
  aberta vira aviso de ordem;
- arquivo citado na "Saída" de uma tarefa [x] e ausente da pasta vira aviso, não bloqueio (a prova pode ter ido para
  outro arquivo, citado no "Resultado");
- arquivo citado entre crases no "Resultado" e que não existe no repositório vira aviso: a prova aponta para o vazio.

Prova (`evidencia`): o agente não declara que passou. O comando roda os `python3 <script do repositório>` que a linha
"Verificação" cita entre crases, e o código de saída decide: `PASS` (sai 0), `FAIL` (sai 1) ou `UNPROVEN` (sai 3: nada a rodar
aqui, gate do dono, comando com lacuna a preencher, ou que a guarda do harness só deixa rodar com o sim da pessoa). Grava em
`evidencias.json`, na pasta da base. Tarefa [x] cuja última prova é `FAIL` bloqueia; [x] sem prova gravada continua valendo e aparece
como prova antiga. O `PASS` vale para o comando que rodou, não para o resto do texto da verificação. Se os comandos que a verificação
pede mudarem depois da prova, a tarefa [x] bloqueia até rodar a prova nova (reavaliação de 20/12); mudar só o texto não derruba a prova.

Quem decide o quê (autoridade, SPEC § 7): o gate é do dono; a tarefa sem gate é do agente; a prova é a verificação
anotada no "Resultado", nunca o relato do agente.
"""
import contextlib
import functools
import io
import json
import pathlib
import re
import shlex
import subprocess
import sys
import tempfile
import time

RAIZ = pathlib.Path(__file__).resolve().parent.parent
SPECS = RAIZ / "specs"
SPEC = SPECS / "aplicar-base-bruta" / "SPEC.md"
FORA = {"aplicar-base-bruta"}   # o modelo, não uma base

TAREFA = re.compile(r"^- \[(?P<x>[ xX])\] \*\*(?P<id>T[0-9]+[A-Z]?\.[0-9]+[a-z]?)(?P<resto>[^*]*)\*\*(?P<titulo>.*)$")
GATE = re.compile(r"G(\d+)")
DE_LADO = re.compile(r"^\s*(não rodad[oa]|não feit[oa]|não se aplica|fora do plano|de lado)\b", re.I)
RESULTADO = re.compile(r"Resultado(?:\s*\([^)]*\))?:")   # "Resultado:" ou "Resultado (06/12/2026):"
DECISAO = re.compile(r"\bD-\d{3}\b")
ARQUIVOS = ("ORIGENS", "DECISOES", "FICHA", "DESCOBERTA", "LINHAGEM", "ASSESSMENT", "MAPEAMENTO", "CENARIO",
            "ANALISE_ORIGENS", "TUNING", "MODULOS", "PLANO", "ANTES_DEPOIS", "RESILIENCIA", "SUSTENTACAO")


def gates_do_spec(texto=None):
    """G# -> o que ele protege, da tabela do SPEC § 7."""
    texto = texto if texto is not None else SPEC.read_text(encoding="utf-8")
    return {m.group(1): m.group(2).strip() for m in re.finditer(r"^\| \*\*(G\d+)\*\* \| (.+?) \|$", texto, re.M)}


def ler_tarefas(texto):
    """Lista de tarefas, na ordem, com a trilha (A ou B) da seção em que estão."""
    tarefas, trilha, atual = [], None, None
    for linha in texto.splitlines():
        if linha.startswith("## "):
            trilha = None
        m = re.match(r"^### Trilha ([AB])\b", linha)
        if m:
            trilha = m.group(1)
        elif linha.startswith("### "):
            trilha = None
        m = TAREFA.match(linha)
        if m:
            g = GATE.search(m.group("resto"))
            atual = {"id": m.group("id"), "feita": m.group("x").lower() == "x", "gate": f"G{g.group(1)}" if g else None,
                     "titulo": m.group("titulo").strip(), "trilha": trilha, "verificacao": "", "saida": "",
                     "resultado": None}
            tarefas.append(atual)
            continue
        if atual is None or not linha.startswith("  "):
            continue
        corpo = linha.strip()
        if corpo.startswith("- Verificação:"):
            atual["verificacao"] = corpo[len("- Verificação:"):].strip()
        elif atual["verificacao"] and not corpo.startswith("- ") and atual["resultado"] is None and not atual["saida"]:
            atual["verificacao"] += " " + corpo
        if "Saída:" in corpo:
            atual["saida"] = RESULTADO.split(corpo.split("Saída:", 1)[1], 1)[0].strip()
        if RESULTADO.search(corpo):
            atual["resultado"] = RESULTADO.split(corpo, 1)[1].strip()
        elif atual["resultado"] is not None and linha.startswith("    "):   # Resultado em lista, nas linhas de baixo
            atual["resultado"] = (atual["resultado"] + " " + corpo).strip()
    return tarefas


def trilha_escolhida(decisoes):
    m = re.search(r"\|\s*D-002\s*\|(.+)", decisoes or "")
    t = re.search(r"trilha ([AB])\b", m.group(1)) if m else None
    return t.group(1) if t else None


def arquivos_citados(saida):
    """Arquivos da pasta citados na Saída; o que vem marcado só para uma opção, como 'ASSESSMENT (A)', fica de fora."""
    nomes = []
    for nome in ARQUIVOS:
        m = re.search(rf"\b{nome}\b(\s*\([A-C]\))?", saida)
        if m and not m.group(1):
            nomes.append(nome)
    return nomes


PROVAS = "evidencias.json"
LIMITE_PROVA_S = 1200
SAIDA_PROVA = {"PASS": 0, "FAIL": 1, "UNPROVEN": 3}          # o 2 fica para o erro de uso
COMANDO = re.compile(r"^(python3?|py|databricks|git|gh|grep|sh|bash|npm|npx)\s+\S")


def provas_gravadas(pasta):
    """{tarefa: última prova}; arquivo quebrado é erro, não "sem prova"."""
    arq = pathlib.Path(pasta) / PROVAS
    return {p["tarefa"]: p for p in json.loads(arq.read_text(encoding="utf-8"))["provas"]} if arq.exists() else {}


def comandos_da_verificacao(texto):
    """(os que podem rodar aqui, [(comando, motivo de não rodar)])."""
    sys.path.insert(0, str(RAIZ / "governanca"))
    import guarda
    rodam, ficam = [], []
    for c in re.findall(r"`([^`]+)`", texto):
        c = " ".join(c.split())
        if not COMANDO.match(c):
            continue
        partes = c.split()
        if re.search(r"<[^>]+>|…|\.\.\.", c):
            ficam.append((c, "tem lacuna a preencher"))
        elif re.search(r"[;&|<>$]", c):
            ficam.append((c, "junta comandos"))
        elif partes[0] not in ("python3", "python", "py") or not partes[1].endswith(".py") or not (RAIZ / partes[1]).is_file() \
                or RAIZ not in (RAIZ / partes[1]).resolve().parents:
            ficam.append((c, "não é um script Python deste repositório"))
        elif guarda.pergunta_do_comando(c):
            ficam.append((c, "pede o sim da pessoa"))
        else:
            rodam.append(c)
    return rodam, ficam


def comandos_pedidos(tarefa):
    """Todos os comandos que a verificação pede hoje, os que rodam aqui e os que não; no gate, nenhum (quem prova é o dono)."""
    if tarefa["gate"]:
        return []
    rodam, ficam = comandos_da_verificacao(tarefa["verificacao"])
    return sorted(rodam + [c for c, _ in ficam])


def prova_de_outra_verificacao(tarefa, prova):
    """A prova foi gravada para comandos diferentes dos que a tarefa pede hoje (reavaliação de 20/12)?

    Prova de antes de 22/12 não tem a lista "pedidos": vale pelos comandos que rodaram.
    """
    if "pedidos" in prova:
        return prova["pedidos"] != comandos_pedidos(tarefa)
    hoje = [] if tarefa["gate"] else comandos_da_verificacao(tarefa["verificacao"])[0]
    return sorted(c["comando"] for c in prova["comandos"]) != sorted(hoje)


def provar(tarefa, executar=None):
    """{estado, motivo, comandos}. Quem decide é o código de saída; sem comando que rode, nunca é PASS."""
    def real(c):
        try:
            return subprocess.run([sys.executable, *shlex.split(c)[1:]], cwd=RAIZ, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                  stderr=subprocess.DEVNULL, timeout=LIMITE_PROVA_S).returncode
        except subprocess.TimeoutExpired:
            return f"passou de {LIMITE_PROVA_S} s"
    if tarefa["gate"]:
        return {"estado": "UNPROVEN", "motivo": f"{tarefa['gate']} é decisão do dono", "comandos": []}
    rodam, ficam = comandos_da_verificacao(tarefa["verificacao"])
    feitos = []
    for c in rodam:
        t = time.monotonic()
        feitos.append({"comando": c, "saida": (executar or real)(c), "segundos": round(time.monotonic() - t, 1)})
    if any(f["saida"] != 0 for f in feitos):
        return {"estado": "FAIL", "motivo": "saiu diferente de 0: " + "; ".join(f["comando"] for f in feitos if f["saida"] != 0), "comandos": feitos}
    if ficam:
        return {"estado": "UNPROVEN", "motivo": "; ".join(f"`{c}` não rodou: {m}" for c, m in ficam), "comandos": feitos}
    if not feitos:
        return {"estado": "UNPROVEN", "motivo": "a verificação não tem comando que rode", "comandos": []}
    return {"estado": "PASS", "motivo": "", "comandos": feitos}


def cmd_evidencia(argv, executar=None):
    if "--pasta" not in argv[:-1] or "--tarefa" not in argv[:-1]:
        print("uso: fabrica.py evidencia --pasta specs/<apelido> --tarefa T#.#")
        return 2
    pasta, tid = RAIZ / argv[argv.index("--pasta") + 1], argv[argv.index("--tarefa") + 1]
    arq = pasta / "TAREFAS.md"
    tarefa = next((t for t in ler_tarefas(arq.read_text(encoding="utf-8")) if t["id"] == tid), None) if arq.exists() else None
    if tarefa is None:
        print(f"{tid} não está em {arq.name} desta pasta")
        return 2
    r = provar(tarefa, executar)

    def git(*a):
        s = subprocess.run(["git", *a], cwd=RAIZ, capture_output=True, text=True, encoding="utf-8", errors="replace")
        return s.stdout.strip() if s.returncode == 0 else ""
    prova = {"tarefa": tid, **r, "pedidos": comandos_pedidos(tarefa), "quando": time.strftime("%Y-%m-%d %H:%M"), "commit": git("rev-parse", "--short", "HEAD"),
             "com_mudanca_sem_commit": bool(git("status", "--porcelain", "-uno"))}
    todas = {**provas_gravadas(pasta), tid: prova}
    (pasta / PROVAS).write_text(json.dumps({"gerado_por": "governanca/fabrica.py evidencia", "provas": [todas[k] for k in sorted(todas)]},
                                           ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{r['estado']} {tid}" + (f": {r['motivo']}" if r["motivo"] else ""))
    for c in r["comandos"]:
        print(f"  saiu {c['saida']} em {c['segundos']} s: {c['comando']}")
    return SAIDA_PROVA[r["estado"]]


@functools.lru_cache(maxsize=1)
def nomes_no_repositorio():
    """Nomes de arquivo versionados (git ls-files); sem git, os nomes da árvore."""
    try:
        saida = subprocess.run(["git", "ls-files"], cwd=RAIZ, capture_output=True, text=True, encoding="utf-8", errors="replace", check=True).stdout
        return frozenset(pathlib.Path(l).name for l in saida.split())
    except (OSError, subprocess.CalledProcessError):
        return frozenset(p.name for p in RAIZ.rglob("*") if p.is_file())


def provas_ausentes(resultado, pasta):
    """Arquivos que o Resultado cita entre crases e que não existem: a prova aponta para o vazio (revisão adversarial).

    Caminho com barra tem de existir a partir da pasta da base ou da raiz; nome solto de arquivo de dado (.md, .json,
    .yml, .sql, .csv) tem de existir na pasta ou em algum lugar do repositório. Ficam de fora: modelo com <>, {} ou
    *, URL e caminho do workspace (com : ou começando por /).
    """
    if not resultado or resultado.lower().startswith("não se aplica"):
        return []
    faltam = []
    for tok in re.findall(r"`([^`\s]+)`", resultado):
        if re.search(r"[<>{}*:]", tok) or tok.startswith("/"):   # modelo, URL, dbfs:, /Volumes, arquivo:linha
            continue
        if "/" in tok:
            alvo = tok.rstrip("/")
            if not ((pasta / alvo).exists() or (RAIZ / alvo).exists()):
                faltam.append(tok)
        elif re.search(r"\.(md|json|ya?ml|sql|csv)$", tok):
            if not ((pasta / tok).exists() or tok in nomes_no_repositorio()):
                faltam.append(tok)
    return faltam


def status(pasta, gates=None):
    pasta = pathlib.Path(pasta)
    gates = gates if gates is not None else gates_do_spec()
    base = {"pasta": pasta.relative_to(RAIZ).as_posix() if pasta.is_absolute() and RAIZ in pasta.parents else str(pasta)}
    arquivada = pasta / "ARQUIVADA.md"
    if arquivada.exists():   # decisão do dono: a base parou de propósito (o motivo fica no arquivo)
        linhas = [l.strip() for l in arquivada.read_text(encoding="utf-8").splitlines()]
        motivo = next((l for l in linhas if l and not l.startswith("#")), "sem motivo anotado")
        return {**base, "estado": "ARQUIVADA", "tarefa": None, "gate": None, "quem": "ninguém",
                "next": f"Nada a fazer: base arquivada pelo dono ({motivo[:160]})",
                "feitas": 0, "abertas": 0, "de_lado": [], "avisos": []}
    arq = pasta / "TAREFAS.md"
    if not arq.exists():
        return {**base, "estado": "INICIAR", "tarefa": "T0.0", "gate": "G0", "quem": "dono",
                "next": "Pedir ao dono o G0 (SPEC § 10): quais bases entram, o papel de cada uma e o desenho; depois criar "
                        "a pasta com os modelos (SPEC, Como começar, passo 3).",
                "feitas": 0, "abertas": 0, "de_lado": [], "avisos": []}
    tarefas = ler_tarefas(arq.read_text(encoding="utf-8"))
    if not tarefas:   # checklist sem tarefa não fecha nada (reavaliação de 14/12): falha fechado
        return {**base, "estado": "BLOQUEADO", "tarefa": None, "gate": None, "quem": "agente",
                "next": "Corrigir o TAREFAS.md: ele não tem nenhuma tarefa (- [ ] **T…**). Copie o modelo de "
                        "specs/aplicar-base-bruta/modelos/TAREFAS.md (SPEC, Como começar) e marque o que já tem prova.",
                "feitas": 0, "abertas": 0, "de_lado": [], "avisos": []}
    dec_arq = pasta / "DECISOES.md"
    decisoes = dec_arq.read_text(encoding="utf-8") if dec_arq.exists() else ""
    registradas = set(re.findall(r"\|\s*(D-\d{3})\s*\|", decisoes))
    trilha = trilha_escolhida(decisoes)
    avisos, bloqueio, proxima, de_lado, vista_aberta = [], None, None, [], None
    provas, contagem = provas_gravadas(pasta), {"PASS": 0, "FAIL": 0, "UNPROVEN": 0, "antiga": 0}

    for t in tarefas:
        if t["trilha"] and trilha and t["trilha"] != trilha:
            continue
        if t["feita"]:
            if vista_aberta and not bloqueio:
                avisos.append(f"{t['id']} está [x] depois de {vista_aberta}, ainda aberta (a ordem do SPEC foi pulada)")
            if not (t["resultado"] or "").strip():
                bloqueio = bloqueio or (t, "está [x] sem o Resultado anotado: sem prova, não conta como feita")
            p = provas.get(t["id"])
            if p and p["estado"] == "FAIL":
                bloqueio = bloqueio or (t, f"está [x], mas a última prova falhou ({p['motivo']})")
            elif p and prova_de_outra_verificacao(t, p):
                bloqueio = bloqueio or (t, "está [x], mas a verificação mudou depois da última prova, que é de outro comando. Rode "
                                           f"`python3 governanca/fabrica.py evidencia --pasta {base['pasta']} --tarefa {t['id']}`")
            elif not t["gate"]:
                contagem[p["estado"] if p else "antiga"] += 1
            faltam = sorted(set(DECISAO.findall(t["verificacao"])) - registradas)
            if faltam:
                bloqueio = bloqueio or (t, f"a verificação pede {', '.join(faltam)}, que não está em DECISOES.md")
            for tok in provas_ausentes(t["resultado"], pasta):
                avisos.append(f"{t['id']}: o Resultado cita `{tok}`, que não existe (prova que aponta para o vazio)")
            nao_se_aplica = (t["resultado"] or "").lower().startswith("não se aplica")   # o motivo dispensa o arquivo
            for nome in [] if nao_se_aplica else arquivos_citados(t["saida"]):
                if not (pasta / f"{nome}.md").exists():
                    avisos.append(f"{t['id']}: a Saída cita {nome}.md, que não está na pasta")
        elif DE_LADO.match(t["resultado"] or "") and (not t["gate"] or set(DECISAO.findall(t["resultado"])) & registradas):
            de_lado.append({"tarefa": t["id"], "motivo": t["resultado"][:160]})
        else:
            vista_aberta = vista_aberta or t["id"]
            proxima = proxima or t

    feitas = sum(t["feita"] for t in tarefas)
    comum = {**base, "feitas": feitas, "abertas": sum(1 for t in tarefas if not t["feita"]), "trilha_dqx": trilha,
             "de_lado": de_lado, "avisos": avisos, "provas": contagem}
    if bloqueio:
        t, motivo = bloqueio
        return {**comum, "estado": "BLOQUEADO", "tarefa": t["id"], "gate": t["gate"], "quem": "agente",
                "next": f"Corrigir o registro de {t['id']}: {motivo}. Rode a verificação e anote o Resultado, ou desmarque."}
    if proxima:
        t = proxima
        if t["gate"]:
            return {**comum, "estado": "ESPERA_DONO", "tarefa": t["id"], "gate": t["gate"], "quem": "dono",
                    "next": f"Pedir ao dono o {t['gate']} ({gates.get(t['gate'], 'gate do SPEC § 7')}) para "
                            f"{t['id']}: {t['titulo']}"}
        return {**comum, "estado": "SEGUIR", "tarefa": t["id"], "gate": None, "quem": "agente",
                "next": f"Fazer {t['id']}: {t['titulo']} Verificação: {t['verificacao'] or 'a da tarefa'}"}
    return {**comum, "estado": "PRONTO", "tarefa": None, "gate": None, "quem": "ninguém",
            "next": "Nada aberto no plano. Conferir o que ficou de lado com o dono" if de_lado else "Nada aberto no plano."}


def pastas_com_tarefas():
    return sorted(p for p in SPECS.iterdir() if p.is_dir() and p.name not in FORA and (p / "TAREFAS.md").exists())


def texto(r):
    linhas = [f"PASTA={r['pasta']}", f"ESTADO={r['estado']}", f"TAREFA={r['tarefa'] or '-'}", f"QUEM={r['quem']}",
              f"NEXT={r['next']}"]
    if "feitas" in r:
        linhas.append(f"  {r['feitas']} feitas, {r['abertas']} abertas"
                      + (f", trilha do DQX {r['trilha_dqx']}" if r.get("trilha_dqx") else ""))
    if any(r.get("provas", {}).values()):
        linhas.append("  provas das feitas: {PASS} rodadas aqui, {UNPROVEN} sem comando que rode, {antiga} antigas".format(**r["provas"]))
    if r["estado"] == "SEGUIR":
        linhas.append(f"  ao terminar: python3 governanca/fabrica.py evidencia --pasta {r['pasta']} --tarefa {r['tarefa']}")
    for d in r.get("de_lado", []):
        linhas.append(f"  de lado: {d['tarefa']} ({d['motivo']})")
    for a in r.get("avisos", []):
        linhas.append(f"  aviso: {a}")
    return "\n".join(linhas)


def cmd_status(argv):
    como_json = "--json" in argv
    if "--todas" in argv:
        res = [status(p) for p in pastas_com_tarefas()]
    elif "--pasta" in argv:
        p = pathlib.Path(argv[argv.index("--pasta") + 1])
        res = [status(p if p.is_absolute() else RAIZ / p)]
    else:
        sys.exit(__doc__)
    print(json.dumps(res if len(res) > 1 else res[0], ensure_ascii=False, indent=1) if como_json
          else "\n\n".join(texto(r) for r in res))
    return 2 if any(r["estado"] == "BLOQUEADO" for r in res) else 0   # falha fechado para quem chama (agente, CI)


MODELO = """# Tarefas
## E0 · Acesso
- [x] **T0.0 · G0** Perguntar as bases.
  - Verificação: D-000 registrada.
  - Saída: ORIGENS e DECISOES. Resultado: {r00}
- [{x01}] **T0.1** Confirmar o perfil.
  - Verificação: o usuário volta.
  - Saída: FICHA § Ambiente. Resultado: {r01}
- [{x04}] **T0.4 · G2** Decidir a trilha.
  - Verificação: decisão D-002.
  - Saída: DECISOES. Resultado: {r04}
## E4 · Qualidade
### Trilha A · DQX como código
- [{xa}] **T4A.1** Rodar o DQX.
  - Verificação: run SUCCESS.
  - Resultado: {ra}
### Trilha B · DQX Studio como app
- [ ] **T4B.1 · G8** Instalar o Studio.
  - Verificação: app RUNNING.
  - Resultado:
## E9 · Fechamento
- [{x9}] **T9.1** Gerar o antes e depois.
  - Verificação: checar sem falha.
  - Resultado: {r9}
"""


def cmd_testar(_argv):
    ok = falhas = 0

    def caso(nome, cond):
        nonlocal ok, falhas
        ok, falhas = (ok + 1, falhas) if cond else (ok, falhas + 1)
        print(("ok    " if cond else "FALHA ") + nome)

    gates = gates_do_spec()
    modelo = {t["id"]: t for t in ler_tarefas((RAIZ / "specs" / "aplicar-base-bruta" / "modelos" / "TAREFAS.md").read_text(encoding="utf-8"))}
    caso("no modelo, o que se confere sem rede tem comando que prova", all(provar(modelo[t], lambda c: 0)["estado"] == "PASS" for t in ("T8.1", "T8.4", "T9.1")))
    caso("a apresentação só prova com a pasta preenchida", provar(modelo["T9.2"], lambda c: 0)["estado"] == "UNPROVEN"
         and provar({**modelo["T9.2"], "verificacao": modelo["T9.2"]["verificacao"].replace("<pasta do painel>", "x")}, lambda c: 0)["estado"] == "PASS")
    caso("o painel continua sendo decisão do dono", provar(modelo["T6.3"], lambda c: 0)["estado"] == "UNPROVEN")
    caso("o SPEC § 7 tem os gates G0 a G11", set(gates) == {f"G{i}" for i in range(12)})

    def rodar(dec="| D-000 | bases |\n| D-002 | trilha A |\n", criar=True, **kw):
        v = {"r00": "D-000 gravada", "x01": "x", "r01": "perfil ok", "x04": "x", "r04": "trilha A", "xa": "x",
             "ra": "SUCCESS", "x9": " ", "r9": ""}
        v.update(kw)
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d)
            if criar:
                (p / "TAREFAS.md").write_text(MODELO.format(**v), encoding="utf-8")
                (p / "DECISOES.md").write_text(dec, encoding="utf-8")
                (p / "ORIGENS.md").write_text("x", encoding="utf-8")
            return status(p, gates)

    r = rodar(criar=False)
    caso("sem pasta: INICIAR pelo G0, com o dono", r["estado"] == "INICIAR" and r["gate"] == "G0" and r["quem"] == "dono")
    r = rodar()
    caso("a próxima aberta é do agente: SEGUIR em T9.1", r["estado"] == "SEGUIR" and r["tarefa"] == "T9.1")
    caso("a trilha B não escolhida é ignorada", "T4B.1" not in r["next"] and r["trilha_dqx"] == "A")
    caso("Saída citando FICHA ausente vira aviso", any("FICHA.md" in a for a in r["avisos"]))
    r = rodar(dec="| D-000 | bases |\n| D-002 | trilha B |\n", xa=" ", ra="")
    caso("com a trilha B, o gate G8 espera o dono", r["estado"] == "ESPERA_DONO" and r["tarefa"] == "T4B.1"
         and r["gate"] == "G8" and "app" in r["next"])
    with tempfile.TemporaryDirectory() as d:
        pd = pathlib.Path(d)
        (pd / "TAREFAS.md").write_text(MODELO.format(r00="ok", x01="x", r01="ok", x04="x", r04="ok", xa="x", ra="ok",
                                                     x9=" ", r9="").replace("  - Resultado: ok\n## E9",
                                                     "  - Resultado (06/12/2026): run SUCCESS\n## E9"), encoding="utf-8")
        (pd / "DECISOES.md").write_text("| D-000 | b |\n| D-002 | trilha A |\n", encoding="utf-8")
        r = status(pd, gates)
    caso("\"Resultado (data):\" conta como Resultado", r["estado"] == "SEGUIR" and r["tarefa"] == "T9.1")
    r = rodar(r01="\n    - run SUCCESS, 19 de 19 chaves únicas")
    caso("Resultado em lista nas linhas de baixo conta", r["estado"] == "SEGUIR" and r["tarefa"] == "T9.1")
    r = rodar(r01="não se aplica: sem perfil a conferir")
    caso("Resultado \"não se aplica\" dispensa o arquivo da Saída", not any("FICHA.md" in a for a in r["avisos"]))
    r = rodar(r01="")
    caso("[x] sem Resultado bloqueia (falha fechado)", r["estado"] == "BLOQUEADO" and r["tarefa"] == "T0.1")
    r = rodar(dec="| D-000 | bases |\n")
    caso("gate [x] sem a decisão em DECISOES bloqueia", r["estado"] == "BLOQUEADO" and r["tarefa"] == "T0.4"
         and "D-002" in r["next"])
    saidas = []
    for prova in ("", "perfil ok"):   # o código de saída é o que barra quem chama (agente, CI)
        with tempfile.TemporaryDirectory() as d:
            (pathlib.Path(d) / "TAREFAS.md").write_text(MODELO.format(
                r00="ok", x01="x", r01=prova, x04="x", r04="ok", xa="x", ra="ok", x9=" ", r9=""), encoding="utf-8")
            (pathlib.Path(d) / "DECISOES.md").write_text("| D-000 | b |\n| D-002 | trilha A |\n", encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                saidas.append(cmd_status(["--pasta", d]))
    caso("o comando status sai com 2 no BLOQUEADO e com 0 no SEGUIR", saidas == [2, 0])
    r = rodar(x9="x", r9="checar ok")
    caso("tudo feito: PRONTO", r["estado"] == "PRONTO" and r["tarefa"] is None)
    r = rodar(xa=" ", ra="não rodado: fora do plano", x9="x", r9="ok")
    caso("aberta com motivo fica de lado e não para", r["estado"] == "PRONTO" and r["de_lado"][0]["tarefa"] == "T4A.1")
    r = rodar(xa=" ", ra="aguardando a escolha do dono", x9="x", r9="ok")
    caso("aberta com texto que não é dispensa segue aberta (reavaliação de 14/12)", r["estado"] == "SEGUIR"
         and r["tarefa"] == "T4A.1" and not r["de_lado"])
    r = rodar(x04=" ", r04="não rodado: o dono ainda não escolheu")
    caso("gate aberto com dispensa mas sem D-### registrada espera o dono", r["estado"] == "ESPERA_DONO" and r["tarefa"] == "T0.4")
    r = rodar(x04=" ", r04="não se aplica: dispensado na D-000", xa=" ", ra="não rodado: fora", x9="x", r9="ok")
    caso("gate aberto com dispensa e a D-### registrada fica de lado", r["estado"] == "PRONTO"
         and {d["tarefa"] for d in r["de_lado"]} == {"T0.4", "T4A.1"})
    with tempfile.TemporaryDirectory() as d:
        pd = pathlib.Path(d)
        (pd / "TAREFAS.md").write_text("# Tarefas\n", encoding="utf-8")
        r = status(pd, gates)
    caso("checklist sem nenhuma tarefa bloqueia, nunca PRONTO (reavaliação de 14/12)", r["estado"] == "BLOQUEADO"
         and "nenhuma tarefa" in r["next"])
    r = rodar(x01=" ", r01="")
    caso("[x] depois de uma aberta vira aviso de ordem", r["tarefa"] == "T0.1" and any("ordem" in a for a in r["avisos"]))
    with tempfile.TemporaryDirectory() as d:
        pd = pathlib.Path(d)
        (pd / "TAREFAS.md").write_text(MODELO.format(r00="ok", x01=" ", r01="", x04=" ", r04="", xa=" ", ra="",
                                                     x9=" ", r9=""), encoding="utf-8")
        (pd / "ARQUIVADA.md").write_text("# Arquivada\n\n13/12/2026: ensaio encerrado pelo dono.\n", encoding="utf-8")
        r = status(pd, gates)
    caso("ARQUIVADA.md encerra a base, com o motivo", r["estado"] == "ARQUIVADA" and r["tarefa"] is None
         and "ensaio encerrado" in r["next"])
    r = rodar(r01="perfil em `FICHA.md` e em `specs/nao_existe/prova.json`; regra em `regras/catalogo/gerar_catalogo.py`")
    r2 = rodar(r01="link `https://docs.databricks.com/x/y`, volume `/Volumes/c/s/v/a.csv` e `dbfs:/tmp/z.json`")
    caso("URL e caminho do workspace no Resultado não viram aviso", not any("Resultado cita" in a for a in r2["avisos"]))
    caso("prova citada que não existe vira aviso; a que existe não", any("nao_existe/prova.json" in a for a in r["avisos"])
         and not any("gerar_catalogo.py" in a for a in r["avisos"]))
    # evidência: quem decide é o código de saída do comando, não o agente
    T = lambda v, gate=None: {"id": "T1.1", "gate": gate, "verificacao": v}  # noqa: E731
    cmd = "`python3 governanca/portas.py checar`"
    caso("o comando da verificação sai com 0: PASS", provar(T(cmd), lambda c: 0)["estado"] == "PASS")
    caso("sai com outro código, ou estoura o prazo: FAIL", provar(T(cmd), lambda c: 1)["estado"] == provar(T(cmd), lambda c: "passou")["estado"] == "FAIL")
    caso("um de dois comandos falha: FAIL", provar(T(cmd + " e `python3 governanca/licoes.py checar`"), lambda c: int("licoes" in c))["estado"] == "FAIL")
    for nome, v in (("sem comando", "a decisão está anotada"), ("só com nome de arquivo entre crases", "o `ci.yml` roda os dois"),
                    ("comando com lacuna", "`python3 governanca/modulos.py avaliar --pasta specs/<apelido>`"), ("comando do Databricks", "`databricks jobs list`"),
                    ("script que não existe", "`python3 governanca/nao_existe.py testar`"), ("script de fora do repositório", "`python3 ../fora.py testar`"),
                    ("comandos juntos", "`python3 governanca/portas.py checar; rm x`"), ("comando que gasta cota", "`python3 governanca/kpis.py conferir`"),
                    ("um comando roda e o outro não pode", cmd + " e `databricks jobs list`")):
        rodou = []
        r = provar(T(v), lambda c: rodou.append(c) or 0)
        caso(f"{nome}: UNPROVEN, nunca PASS", r["estado"] == "UNPROVEN" and r["motivo"] and all("portas.py checar" in c and ";" not in c for c in rodou))
    caso("gate é do dono: UNPROVEN mesmo com comando", provar(T(cmd, "G5"), lambda c: 0)["estado"] == "UNPROVEN")
    with tempfile.TemporaryDirectory() as d:
        pd = pathlib.Path(d)
        base = "- [{x}] **T1.1** Fazer.\n  - Verificação: {v}\n  - Resultado: ok\n"

        def ev(v, saida, x="x"):
            (pd / "TAREFAS.md").write_text(base.format(x=x, v=v), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                return cmd_evidencia(["--pasta", d, "--tarefa", "T1.1"], lambda c: saida)
        (pd / "TAREFAS.md").write_text(base.format(x="x", v=cmd), encoding="utf-8")
        r = status(pd, gates)
        caso("[x] de antes da prova continua valendo, e aparece como antiga", r["estado"] == "PRONTO" and r["provas"]["antiga"] == 1 and "1 antigas" in texto(r))
        caso("códigos de saída do comando: 0, 3 e 1", [ev(cmd, 0), ev("olhar a tela", 0), ev(cmd, 1)] == [0, 3, 1])
        r = status(pd, gates)
        caso("[x] com a última prova em FAIL bloqueia", r["estado"] == "BLOQUEADO" and "prova falhou" in r["next"])
        ev(cmd, 0)
        r = status(pd, gates)
        g = provas_gravadas(pd)["T1.1"]
        caso("a prova nova substitui a antiga e diz o comando, a data e o commit", r["provas"]["PASS"] == 1 and r["estado"] == "PRONTO"
             and g["comandos"][0]["comando"] == cmd.strip("`") and g["quando"] and "commit" in g)
        # reavaliação de 20/12: a prova só vale para a verificação que a tarefa pede hoje
        def mudar(v, titulo="Fazer."):
            (pd / "TAREFAS.md").write_text(base.format(x="x", v=v).replace("Fazer.", titulo), encoding="utf-8")
            return status(pd, gates)
        outro = "`python3 governanca/licoes.py checar`"
        r = mudar(outro)
        caso("o comando da verificação mudou depois do PASS: bloqueia e pede prova nova", r["estado"] == "BLOQUEADO"
             and r["provas"]["PASS"] == 0 and "mudou depois da última prova" in r["next"] and "fabrica.py evidencia" in r["next"])
        caso("comando a mais na verificação também pede prova nova", mudar(f"{cmd} e {outro}")["estado"] == "BLOQUEADO")
        caso("comando tirado da verificação também pede prova nova", mudar("olhar a tela")["estado"] == "BLOQUEADO")
        caso("mudar só o texto em volta do comando não derruba a prova", mudar(f"rodar {cmd} e ler a saída")["estado"] == "PRONTO")
        ev(outro, 0)
        caso("com a prova nova, a tarefa volta a valer", status(pd, gates)["estado"] == "PRONTO")
        ev("olhar a tela", 0)
        caso("tarefa sem comando que ganha um comando pede prova", mudar(cmd)["estado"] == "BLOQUEADO")
        ev("`databricks jobs list`", 0)
        caso("comando que não rodou aqui e mudou também pede prova nova", mudar("`databricks jobs get 1`")["estado"] == "BLOQUEADO")
        ev(cmd, 0)
        arq_p = pd / PROVAS
        velha = json.loads(arq_p.read_text(encoding="utf-8"))
        velha["provas"][0].pop("pedidos", None)          # gravada antes de 22/12, sem a lista do que a tarefa pedia
        arq_p.write_text(json.dumps(velha), encoding="utf-8")
        caso("prova gravada sem a lista de pedidos vale pelo comando que rodou", [mudar(cmd)["estado"], mudar(outro)["estado"]] == ["PRONTO", "BLOQUEADO"])
        with contextlib.redirect_stdout(io.StringIO()):
            caso("tarefa que não existe, ou uso errado, sai com 2", cmd_evidencia(["--pasta", d, "--tarefa", "T9.9"]) == cmd_evidencia(["--pasta"]) == 2)
        caso("o comando roda de verdade, com o código de saída dele",
             [provar(T(v))["estado"] for v in ("`python3 governanca/gerados.py de README.md`", "`python3 governanca/gerados.py de docs/INVENTARIO.md`")] == ["PASS", "FAIL"])
    caso("exatamente um NEXT por pasta", all(isinstance(status(p, gates)["next"], str) for p in pastas_com_tarefas()))

    # A skill que conduz a base pela fábrica tem uma fonte só (.agents/skills, a porta do Codex) e cópias geradas
    # para o Copilot e o Claude Code (governanca/portas.py); o prompt do harness Local aponta para a cópia do Copilot.
    def frente(arq):
        texto = arq.read_text(encoding="utf-8") if arq.exists() else ""
        partes = texto.split("---", 2)
        campos = dict(re.findall(r"^([a-z-]+):\s*(.+)$", partes[1], re.M)) if len(partes) == 3 else {}
        return campos, texto
    fonte = RAIZ / ".agents/skills/aplicar-base-bruta/SKILL.md"
    cf, tf = frente(fonte)
    caso("skill fonte: name igual à pasta, só [a-z0-9-], description até 1024",
         cf.get("name") == fonte.parent.name and re.fullmatch(r"[a-z0-9-]{1,64}", cf.get("name", "")) is not None
         and 0 < len(cf.get("description", "")) <= 1024)
    caso("skill fonte segue o NEXT da fábrica", "governanca/fabrica.py status --pasta" in tf)
    sys.path.insert(0, str(RAIZ / "governanca"))
    import portas
    caso("cópias do Copilot e do Claude Code iguais à fonte (portas.py checar)",
         not [x for x in portas.checar() if "aplicar-base-bruta" in x]
         and all((RAIZ / d / "aplicar-base-bruta/SKILL.md").exists() for d in portas.COPIAS.values()))
    _, tp = frente(RAIZ / ".github/prompts/aplicar-base-bruta.prompt.md")
    caso("prompt do harness Local aponta para a skill", "skills/aplicar-base-bruta/SKILL.md" in tp)
    print(f"{ok} ok, {falhas} falha(s)")
    return 1 if falhas else 0


if __name__ == "__main__":
    args = sys.argv[1:]
    cmd = args[0] if args else "status"
    sys.exit({"status": cmd_status, "evidencia": cmd_evidencia, "testar": cmd_testar}.get(cmd, lambda _a: sys.exit(__doc__))(args[1:]))

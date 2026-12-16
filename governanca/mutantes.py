"""Mutantes dos portões: prova que o `testar` de cada portão reprova um portão afrouxado (recomendação do piloto do
Task-Spec, noturno/TASKSPEC.md § 7).

Um portão decide se algo conta como pronto: a fábrica (P54), o fechamento do E9 (P49) e o score de qualidade (P51).
As revisões de 14/12 acharam "pronto sem prova" em dois deles com os testes passando. Aqui, cada mutante tira uma
trava do código numa cópia do repositório e roda o `testar` do script: o teste tem de reprovar. É a ideia do
`taskspec eval-audit`, sem o CLI, para rodar em qualquer máquina. Sem rede, sem cota; não muda o repositório.

    python3 governanca/mutantes.py checar [--portao <nome>]   # fabrica, e9 ou qualidade
    python3 governanca/mutantes.py testar                     # o próprio avaliador, num script de brinquedo

| Veredito | Quer dizer | Passa? |
|---|---|---|
| `pego` | o `testar` terminou com erro e mostrou um caso em FALHA | sim |
| `VIVO` | o `testar` passou com a trava fora: falta um caso | não |
| `QUEBROU` | o `testar` morreu sem apontar um caso em FALHA: o mutante não prova nada | não |
| `OBSOLETO` | o trecho não aparece exatamente uma vez no script: atualize o mutante | não |
| `BASE` | o `testar` já falha sem mutante: nada do portão foi avaliado | não |

Quem muda um portão escreve aqui o mutante da trava nova **antes** do código, e vê o `VIVO` virar `pego`. O mutante só
prova contra o afrouxamento que alguém escreveu na lista; trava sem mutante continua sem prova.
"""
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

RAIZ = pathlib.Path(__file__).resolve().parent.parent
LIMITE_S = 120

# portão -> (script, [(id, trecho original, trecho afrouxado, o que passaria sem a trava)])
PORTOES = {
    "fabrica": ("governanca/fabrica.py", [
        ("checklist-vazio", "    if not tarefas:   #", "    if False:   #", "checklist sem tarefa vira PRONTO (14/12)"),
        ("dispensa-livre", 'elif DE_LADO.match(t["resultado"] or "") and', 'elif t["resultado"] and',
         "qualquer texto põe a tarefa de lado (14/12)"),
        ("gate-sem-dono", ' and (not t["gate"] or set(DECISAO.findall(t["resultado"])) & registradas)', "",
         "gate dispensado sem a decisão do dono (14/12)"),
        ("feita-sem-prova", 'if not (t["resultado"] or "").strip():', "if False:", "[x] sem Resultado conta como feita"),
        ("decisao-ausente", "            if faltam:", "            if False:", "gate [x] sem a D-### em DECISOES.md"),
        ("gate-do-agente", '        if t["gate"]:', "        if False:", "o agente segue num gate que é do dono"),
        ("saida-zero", 'return 2 if any(r["estado"] == "BLOQUEADO"', 'return 0 if any(r["estado"] == "BLOQUEADO"',
         "o status BLOQUEADO sai com código 0, e quem chama segue"),
    ]),
    "e9": ("governanca/antes_depois.py", [
        ("regra-configurada", "if regras and rs and not regras_sem_medida(ymls, rs):", "if regras and rs:",
         "regra do YAML conta como medida sem a execução dela (14/12)"),
        ("zero-avaliadas", ' if (r.get("avaliadas") or 0) > 0}', "}", "execução com 0 linhas avaliadas conta como medida (14/12)"),
        ("versao-proposta", ' if v.get("status") == "aprovada"}', "}", "versão que o dono não aprovou conta como medida"),
        ("excecao-sem-aprovacao", 'aceitas = {e["dimensao"] for e in excecoes if all(e.get(c) for c in CAMPOS_EXCECAO)}',
         'aceitas = {e["dimensao"] for e in excecoes}', "exceção sem o aprovador libera a dimensão (N81)"),
        ("checar-sem-cobertura", '    falhas += sem_cobertura(nao, excecoes_e9(d["specs"]))\n', "",
         "o checar fecha o E9 com dimensão sem medição"),
        ("checar-gravado-velho", '    if gravado["linhas"] != atual:', "    if False:",
         "o checar aceita um antes × depois que não bate com as evidências"),
        ("checar-fonte-ausente", "if f and not (RAIZ / f).exists():", "if False:", "o checar aceita fonte que não existe"),
        ("checar-saida-zero", "sys.exit(1 if falhas else 0)", "sys.exit(0)", "o checar acha a falha e sai com código 0"),
    ]),
    "qualidade": ("regras/catalogo/gerar_catalogo.py", [
        ("veto-fora", "    elif vetos:", "    elif False:", "regra crítica violada não veta o dia"),
        ("cobertura-fora", "    elif cobertura < 1:", "    elif False:", "dimensão sem regra passa como saudável"),
        ("dia-vazio", "    if not linhas:", "    if False:", "dia sem avaliação ganha status de avaliado"),
        ("proposta-vale", ' if v.get("status") == "aprovada"), key=', "), key=", "versão proposta barra dado sem o sim do dono"),
        ("validar-saida-zero", 'validar_catalogo(ens, nomes_da_barreira())]\n    if erros:\n        sys.exit(',
         'validar_catalogo(ens, nomes_da_barreira())]\n    if erros:\n        print(',
         "o validar acha o erro e sai com código 0"),
    ]),
}


def copiar(destino):
    """Copia a árvore de trabalho (versionados e novos, sem os ignorados) para o destino."""
    nomes = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "-z"], cwd=RAIZ, capture_output=True,
                           text=True, check=True).stdout.split("\0")
    for nome in filter(None, nomes):
        origem = RAIZ / nome
        if origem.is_file():
            (destino / nome).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(origem, destino / nome)


def rodar_testar(raiz, script):
    """(passou, casos em FALHA, última linha da saída)."""
    amb = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8"}
    try:
        r = subprocess.run([sys.executable, script, "testar"], cwd=raiz, env=amb, capture_output=True, text=True,
                           encoding="utf-8", timeout=LIMITE_S)
    except subprocess.TimeoutExpired:
        return False, [], f"passou de {LIMITE_S} s"
    casos = re.findall(r"^FALHA\s+(.+)$", r.stdout, re.M)
    linhas = (r.stdout + r.stderr).strip().splitlines()
    return r.returncode == 0, casos, linhas[-1] if linhas else "sem saída"


def avaliar(raiz, script, mutantes):
    """[(id, veredito, detalhe)] de um portão. Escreve só em `raiz`, que tem de ser uma cópia, e a restaura."""
    arq = pathlib.Path(raiz) / script
    original = arq.read_text(encoding="utf-8")
    passou, casos, fim = rodar_testar(raiz, script)
    if not passou:
        return [("(sem mutante)", "BASE", (casos or [fim])[0])]
    out = []
    for mid, velho, novo, risco in mutantes:
        n = original.count(velho)
        if n != 1:
            out.append((mid, "OBSOLETO", f"o trecho aparece {n} vezes"))
            continue
        arq.write_text(original.replace(velho, novo), encoding="utf-8")
        passou, casos, fim = rodar_testar(raiz, script)
        out.append((mid, "VIVO", risco) if passou else (mid, "pego", casos[0]) if casos else (mid, "QUEBROU", fim))
    arq.write_text(original, encoding="utf-8")
    return out


def cmd_checar(argv):
    nomes = list(PORTOES)
    if argv:
        if len(argv) != 2 or argv[0] != "--portao" or argv[1] not in PORTOES:
            sys.exit(f"uso: checar [--portao {'|'.join(PORTOES)}]")
        nomes = [argv[1]]
    total = ruins = 0
    with tempfile.TemporaryDirectory() as tmp:
        copiar(pathlib.Path(tmp))
        for nome in nomes:
            script, mutantes = PORTOES[nome]
            for mid, veredito, detalhe in avaliar(tmp, script, mutantes):
                total += 1
                ruins += veredito != "pego"
                print(f"{veredito:<8} {nome}/{mid}: {detalhe[:150]}")
    print(f"{total - ruins} de {total} mutantes pegos")
    return 1 if ruins else 0


BRINQUEDO = '''import sys
def pronto(prova):
    if not prova:
        return False
    return True
ok = pronto("x") and not pronto("")
print("ok    casos" if ok else "FALHA sem prova não é pronto")
sys.exit(0 if ok else 1)
'''


def cmd_testar(_argv):
    falhas = 0

    def caso(nome, cond):
        nonlocal falhas
        falhas += not cond
        print(("ok    " if cond else "FALHA ") + nome)

    with tempfile.TemporaryDirectory() as tmp:
        arq = pathlib.Path(tmp) / "b.py"

        def veredito(velho, novo, fonte=BRINQUEDO):
            arq.write_text(fonte, encoding="utf-8")
            return avaliar(tmp, "b.py", [("m", velho, novo, "risco")])[0][1]
        caso("trava retirada e teste que reprova: pego", veredito("if not prova:", "if False:") == "pego")
        caso("o script volta ao original depois do mutante", arq.read_text(encoding="utf-8") == BRINQUEDO)
        caso("teste que não cobre a trava: VIVO",
             veredito("if not prova:", "if False:", BRINQUEDO.replace(' and not pronto("")', "")) == "VIVO")
        caso("erro de execução não conta como pego: QUEBROU", veredito("    return True", "    return nada") == "QUEBROU")
        caso("trecho que sumiu: OBSOLETO", veredito("if not provas:", "if False:") == "OBSOLETO")
        caso("trecho repetido: OBSOLETO", veredito("pronto(", "x(") == "OBSOLETO")
        caso("teste que já falha sem mutante: BASE",
             veredito("if not prova:", "if False:", BRINQUEDO.replace("return False", "return True")) == "BASE")
    ids = [(p, m[0]) for p, (_, ms) in PORTOES.items() for m in ms]
    caso("identificador de mutante não se repete no portão", len(ids) == len(set(ids)))
    obsoletos = [f"{p}/{m[0]}" for p, (s, ms) in PORTOES.items() for m in ms
                 if (RAIZ / s).read_text(encoding="utf-8").count(m[1]) != 1]
    caso("todo mutante acha o trecho uma vez no script" + (f": {', '.join(obsoletos)}" if obsoletos else ""), not obsoletos)
    print(f"{falhas} falha(s)")
    return 1 if falhas else 0


if __name__ == "__main__":
    cmds = {"checar": cmd_checar, "testar": cmd_testar}
    if len(sys.argv) < 2 or sys.argv[1] not in cmds:
        sys.exit(__doc__)
    sys.exit(cmds[sys.argv[1]](sys.argv[2:]))

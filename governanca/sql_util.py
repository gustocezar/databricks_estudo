"""Execução de SQL no warehouse do projeto pelo CLI (perfil dbx-workshop), com detecção da cota diária do Free Edition.

Em outro workspace, aponte o seu antes de rodar: POS_VENDA_PERFIL (perfil do CLI) e POS_VENDA_WAREHOUSE (id do SQL warehouse).
Com outro perfil e sem o warehouse, nada roda: o id do projeto não existe lá."""
import contextlib
import json
import os
import subprocess
import sys
import tempfile
import time



def ambiente(env=os.environ):
    """(perfil, warehouse): os do projeto, ou os que a pessoa apontou. Warehouse vazio = falta dizer qual."""
    perfil = env.get("POS_VENDA_PERFIL") or "dbx-workshop"
    return perfil, env.get("POS_VENDA_WAREHOUSE") or ("5f010b8396e591fb" if perfil == "dbx-workshop" else "")


PERFIL, WAREHOUSE = ambiente()


class CotaEsgotada(Exception):
    pass


@contextlib.contextmanager
def corpo_json(corpo):
    """["--json", "@arquivo"] para o CLI. O Windows recusa linha de comando com mais de 32.767 letras (WinError 206), e um SQL gerado passa disso."""
    fd, nome = tempfile.mkstemp(suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(corpo, f)
        yield ["--json", "@" + nome]
    finally:
        with contextlib.suppress(OSError):
            os.unlink(nome)


def executar(sql, catalogo=None, schema=None, espera=600):
    """Retorna (estado, mensagem_de_erro, linhas: list[dict])."""
    if not WAREHOUSE:
        return "FAILED", f"falta o warehouse do perfil {PERFIL}: defina POS_VENDA_WAREHOUSE com o id dele", []
    corpo = {"warehouse_id": WAREHOUSE, "statement": sql, "wait_timeout": "50s", "on_wait_timeout": "CONTINUE"}
    if catalogo:
        corpo.update({"catalog": catalogo, "schema": schema})
    for tentativa in range(4):
        with corpo_json(corpo) as extra:
            out = subprocess.run(["databricks", "api", "post", "/api/2.0/sql/statements", "--profile", PERFIL, *extra],
                                 capture_output=True, text=True, encoding="utf-8", errors="replace")
        if out.stdout.strip():
            break
        msg = (out.stderr or "").strip()
        if "free daily limit" in msg or "could not be processed by the warehouse" in msg:
            raise CotaEsgotada(msg[:200])
        time.sleep(5 * (tentativa + 1))
    else:
        return "FAILED", f"chamada falhou: {msg[:300]}", []
    r = json.loads(out.stdout)
    t0 = time.time()
    while r.get("status", {}).get("state") in ("PENDING", "RUNNING") and time.time() - t0 < espera:
        time.sleep(3)
        o = subprocess.run(["databricks", "api", "get", f"/api/2.0/sql/statements/{r['statement_id']}", "--profile", PERFIL],
                           capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
        if o.strip():
            r = json.loads(o)
    estado = r.get("status", {}).get("state", "FAILED")
    erro = r.get("status", {}).get("error", {}).get("message", "")
    manifesto = r.get("manifest", {}) or {}
    cols = [c["name"] for c in manifesto.get("schema", {}).get("columns", [])]
    if estado in ("PENDING", "RUNNING"):
        erro = f"ainda rodava depois de {espera} s (consulta {r['statement_id']}): veja no histórico do warehouse antes de repetir"
    if estado != "SUCCEEDED":
        return estado, erro, []
    dados, erro_pg = paginas(r.get("result", {}) or {})
    if erro_pg:
        return "FAILED", erro_pg, []
    total = manifesto.get("total_row_count")
    if manifesto.get("truncated"):
        return "FAILED", f"resultado cortado pelo limite da API ({len(dados)} linhas lidas): use LIMIT ou agregue", []
    if total is not None and int(total) != len(dados):
        return "FAILED", f"resultado incompleto: a API informa {total} linhas e vieram {len(dados)}", []
    return estado, erro, [dict(zip(cols, x)) for x in dados]


def paginas(resultado):
    """Todas as páginas (chunks) do resultado, não só a primeira: segue next_chunk_internal_link até o fim. Uma página
    que não vem devolve erro, e quem chama não aceita o resultado (reavaliação de 02/12, achado 4)."""
    dados, prox = list(resultado.get("data_array") or []), resultado.get("next_chunk_internal_link")
    while prox:
        for tentativa in range(3):
            o = subprocess.run(["databricks", "api", "get", prox, "--profile", PERFIL], capture_output=True, text=True, encoding="utf-8", errors="replace")
            if o.stdout.strip():
                break
            time.sleep(3 * (tentativa + 1))
        else:
            return dados, f"a página {prox.rsplit('/', 1)[-1]} do resultado não veio: {(o.stderr or '').strip()[:200]}"
        pg = json.loads(o.stdout)
        dados += pg.get("data_array") or []
        prox = pg.get("next_chunk_internal_link")
    return dados, None


def testar():
    """Paginação com respostas simuladas da Statement Execution API, sem workspace."""
    from subprocess import CompletedProcess
    from unittest.mock import patch

    def resp(*rs):
        return [CompletedProcess([], 0, stdout=json.dumps(x) if x is not None else "", stderr="falhou") for x in rs]

    def primeira(dados, total, prox=None, truncado=False):
        res = {"data_array": dados} | ({"next_chunk_internal_link": prox} if prox else {})
        return {"statement_id": "s1", "status": {"state": "SUCCEEDED"}, "result": res,
                "manifest": {"schema": {"columns": [{"name": "v"}]}, "total_row_count": total, "truncated": truncado}}
    link = "/api/2.0/sql/statements/s1/result/chunks/1"
    casos = []
    with patch.object(subprocess, "run", side_effect=resp(primeira([["A"]], 2, link), {"data_array": [["B"]]})) as m:
        casos.append(("2 páginas: lê as 2 e confere com o total", executar("x") == ("SUCCEEDED", "", [{"v": "A"}, {"v": "B"}])
                      and m.call_count == 2))
    with patch.object(subprocess, "run", side_effect=resp(primeira([["A"]], 3, link), {"data_array": [["B"]]})):
        e, erro, ls = executar("x")
        casos.append(("total diferente do manifesto reprova", e == "FAILED" and "informa 3" in erro and ls == []))
    with patch.object(subprocess, "run", side_effect=resp(primeira([["A"]], 2, link), None, None, None)), \
         patch.object(time, "sleep"):
        e, erro, ls = executar("x")
        casos.append(("página que não vem reprova", e == "FAILED" and "não veio" in erro and ls == []))
    with patch.object(subprocess, "run", side_effect=resp(primeira([["A"]], 1, truncado=True))):
        casos.append(("resultado cortado pelo limite reprova", executar("x")[0] == "FAILED"))
    with patch.object(subprocess, "run", side_effect=resp(primeira([["A"], ["B"]], 2))) as m:
        casos.append(("1 página: uma chamada só", executar("x")[2] == [{"v": "A"}, {"v": "B"}] and m.call_count == 1))
    vistos = []

    def espia(cmd, **k):
        arq = next((x[1:] for x in cmd if x.startswith("@")), None)
        if arq is None:
            vistos.append((sum(map(len, cmd)), "", ""))
            return resp(primeira([["A"]], 1))[0]
        with open(arq, encoding="utf-8") as f:
            vistos.append((sum(map(len, cmd)), json.load(f)["statement"], arq))
        return resp(primeira([["A"]], 1))[0]
    longo = "SELECT 'ação' -- " + "x" * 40000
    with patch.object(subprocess, "run", side_effect=espia):
        ok = executar(longo)[0] == "SUCCEEDED"
    casos.append(("SQL longo vai por arquivo, inteiro, e o arquivo some no fim", ok and vistos[0][0] < 1000 and vistos[0][1] == longo and not os.path.exists(vistos[0][2])))
    with patch.object(subprocess, "run", side_effect=resp({"statement_id": "s1", "status": {"state": "RUNNING"}})):
        e, erro, _ = executar("x", espera=0)
        casos.append(("consulta que não terminou no prazo diz isso, com o número dela", e == "RUNNING" and "s1" in erro))
    casos.append(("sem variável, vale o workspace do projeto", ambiente({}) == ("dbx-workshop", "5f010b8396e591fb")))
    casos.append(("com variável, vale o da pessoa", ambiente({"POS_VENDA_PERFIL": "p", "POS_VENDA_WAREHOUSE": "w"}) == ("p", "w")))
    with patch.dict(globals(), dict(zip(("PERFIL", "WAREHOUSE"), ambiente({"POS_VENDA_PERFIL": "p"})))), patch.object(subprocess, "run") as m:
        e, erro, _ = executar("x")
        casos.append(("outro perfil sem warehouse: recusa sem chamar nada", e == "FAILED" and "POS_VENDA_WAREHOUSE" in erro and m.call_count == 0))
    for n, ok in casos:
        print(f"{'ok   ' if ok else 'FALHA'} {n}")
    falhas = sum(not ok for _, ok in casos)
    print("todos os testes passaram" if not falhas else f"{falhas} teste(s) falharam")
    return 1 if falhas else 0


def executar_lista(comandos, rotulo=lambda s: s.splitlines()[0][:90]):
    falhas = 0
    for s in comandos:
        try:
            estado, erro, _ = executar(s)
        except CotaEsgotada as e:
            sys.exit(f"warehouse indisponível (cota diária do Free Edition): {e}")
        falhas += estado != "SUCCEEDED"
        print(f"{estado:<10} {rotulo(s)}" + (f"\n           {erro[:400]}" if estado != "SUCCEEDED" else ""), flush=True)
    return falhas


if __name__ == "__main__":
    if sys.argv[1:] == ["testar"]:
        sys.exit(testar())
    sys.exit("uso: python3 governanca/sql_util.py testar")

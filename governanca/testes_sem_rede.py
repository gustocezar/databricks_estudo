"""Roda, em paralelo, os mesmos testes sem rede do CI (`.github/workflows/ci.yml`), em qualquer sistema. Sem cota.

    python3 governanca/testes_sem_rede.py            # roda tudo e mostra o fim da saída de cada falha
    python3 governanca/testes_sem_rede.py listar     # só a lista, lida do ci.yml: teste novo no CI entra sozinho

O CI usa em Windows (`.github/workflows/windows.yml`). Fica de fora só o `mutantes.py checar`, que leva minutos, não depende do
sistema e já roda no Linux.
"""
import concurrent.futures as cf
import os
import pathlib
import re
import subprocess
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
FORA = {("governanca/mutantes.py", "checar")}
LINHA = re.compile(r"^\s*(?:-?\s*run:\s*)?python ([\w./-]+\.py)([^#\n]*)", re.M)


def comandos(texto: str | None = None, fora=FORA) -> list[tuple[str, ...]]:
    """Os `python <script> <opções>` do ci.yml, na ordem e sem repetir, menos os de `fora`. O checar do loop noturno usa esta mesma lista."""
    texto = (RAIZ / ".github/workflows/ci.yml").read_text(encoding="utf-8") if texto is None else texto
    achados = dict.fromkeys((a, *resto.split()) for a, resto in LINHA.findall(texto))
    return [c for c in achados if c not in fora]


def rodar(c: tuple[str, ...]) -> tuple[tuple[str, ...], int, str]:
    try:
        r = subprocess.run([sys.executable, *c], cwd=RAIZ, capture_output=True, text=True, encoding="utf-8", errors="replace",
                           stdin=subprocess.DEVNULL, timeout=900, env={**os.environ, "PYTHONUTF8": "1"})
        return c, r.returncode, r.stdout + r.stderr
    except subprocess.TimeoutExpired:
        return c, 1, "passou de 15 minutos"


def main(args) -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    lista = comandos()
    if args == ["listar"]:
        print("\n".join(" ".join(c) for c in lista))
        return 0
    if args:
        print(__doc__)
        return 2
    if not lista:
        print("nenhum teste achado no ci.yml")
        return 1
    ruins = []
    with cf.ThreadPoolExecutor(max(2, min(6, os.cpu_count() or 2))) as ex:
        for c, codigo, saida in ex.map(rodar, lista):
            print(f"{'FALHA ' if codigo else 'ok    '} {' '.join(c)}", flush=True)
            if codigo:
                ruins.append(c)
                linhas = saida.strip().splitlines()
                falhas = [l for l in linhas if re.match(r"\s*(FALHA|✗|ERRO)", l)]
                print("\n".join("         " + l for l in [*falhas[:30], "---", *linhas[-25:]]), flush=True)
    print(f"{len(lista) - len(ruins)} de {len(lista)} passaram")
    return 1 if ruins else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

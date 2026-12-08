"""Ensaios de regressão (N80): os ensaios da revisão independente rodam no CI com o desfecho esperado de cada um.

Os ensaios de `analise_independente/` são do revisor e não se editam. Há dois tipos:

- ensaio de reprodução (rodadas de 03 a 06/12): sai 0 quando o defeito descrito ACONTECE. Depois da correção, a
  asserção do defeito falha (`AssertionError`): esse é o desfecho "corrigido". Se voltar a sair 0, o defeito voltou.
  Alguns quebram com outra exceção porque o código que sondavam mudou de forma: esses ficam "obsoleto", com o
  motivo, e não protegem mais nada; o manifesto deixa isso à vista em vez de esconder;
- suíte de unittest (rodada de 08/12 e teste de reaplicação): sai 0 quando o código está certo ("passa").

O CI falha quando um desfecho muda (para pior ou para melhor: um obsoleto que volta a rodar pede reclassificação) e
quando aparece ensaio novo fora do manifesto.

  python3 governanca/regressao_ensaios.py rodar     # roda todos (sem rede; o teste de reaplicação usa duckdb)
  python3 governanca/regressao_ensaios.py testar    # só a classificação, sem rodar os ensaios
"""
import re
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PASTA = RAIZ / "analise_independente"

# caminho relativo a analise_independente/ → (desfecho esperado, por quê)
MANIFESTO = {
    "rodada_2026-12-03/ensaio_descoberta_genie.py": ("corrigido", "defeitos de 03/12 corrigidos (CHANGELOG 03/12)"),
    "rodada_2026-12-03/ensaio_financeiro.py": ("corrigido", "defeitos de 03/12 corrigidos (CHANGELOG 03/12)"),
    "rodada_2026-12-03/ensaio_operacao.py": ("obsoleto:StopIteration",
                                             "procura a consulta numa lista de históricos que mudou de forma"),
    "rodada_2026-12-04/ensaio_conferencia_dia.py": ("corrigido", "defeitos de 04/12 corrigidos (CHANGELOG 04/12)"),
    "rodada_2026-12-04/ensaio_publicacao_tuning.py": ("obsoleto:sqlite3.OperationalError",
                                                      "o SQL do painel do tuning passou a usar sintaxe que o SQLite "
                                                      "do ensaio não lê; o N75 tem teste próprio em tuning.py testar"),
    "rodada_2026-12-05/ensaio_conferencia_dia.py": ("corrigido", "defeitos de 05/12 corrigidos (CHANGELOG 05/12)"),
    "rodada_2026-12-05/ensaio_gabarito_e_saldos.py": ("obsoleto:KeyError",
                                                      "o resultado da conferência mudou de campos depois da correção"),
    "rodada_2026-12-05/ensaio_operacao.py": ("corrigido", "defeitos de 05/12 corrigidos (CHANGELOG 05/12)"),
    "rodada_2026-12-06/ensaio_pilotos.py": ("corrigido", "defeitos de 06/12 corrigidos (CHANGELOG 06/12)"),
    "rodada_2026-12-06/ensaio_plano_modular.py": ("corrigido", "defeitos de 06/12 corrigidos (CHANGELOG 06/12)"),
    "rodada_2026-12-06/ensaios_anteriores.py": ("corrigido", "defeitos de 06/12 corrigidos (CHANGELOG 06/12)"),
    "rodada_2026-12-08/ensaio_multibase.py": ("passa", "unittest: N75 e N76 corrigidos em 08/12"),
    "teste_reaplicacao/testar_observabilidade.py": ("passa", "unittest da reaplicação em outras bases"),
    "teste_reaplicacao/testar_planos.py": ("passa", "unittest da reaplicação em outras bases"),
    "teste_reaplicacao/testar_qualidade.py": ("passa", "unittest da reaplicação em outras bases"),
}

EXCECAO = re.compile(r"^([A-Za-z_][\w.]*)(?::|$)")
NOMES = ("Error", "Exception", "StopIteration", "Interrupt")


def desfecho(rc, saida):
    """passa (saída 0), corrigido (a asserção do defeito falhou) ou obsoleto:<exceção> (quebrou por outro motivo)."""
    if rc == 0:
        return "passa"
    for linha in reversed(saida.strip().splitlines()):
        m = EXCECAO.match(linha.strip())
        if m and m.group(1).endswith(NOMES):
            return "corrigido" if m.group(1) == "AssertionError" else f"obsoleto:{m.group(1)}"
    return f"obsoleto:saida {rc}"


def ensaios():
    return sorted(str(p.relative_to(PASTA)) for p in PASTA.glob("*/*.py"))


def rodar():
    falhas = 0
    for rel in ensaios():
        if rel not in MANIFESTO:
            print(f"FALHA {rel}: ensaio fora do manifesto; classifique em MANIFESTO")
            falhas += 1
            continue
        r = subprocess.run([sys.executable, "-B", str(PASTA / rel)], cwd=RAIZ, capture_output=True, text=True,
                           timeout=300)
        obtido = desfecho(r.returncode, r.stdout + "\n" + r.stderr)
        esperado = MANIFESTO[rel][0]
        ok = obtido == esperado
        falhas += not ok
        print(f"{'ok   ' if ok else 'FALHA'} {rel}: {obtido}" + ("" if ok else f" (esperado {esperado})"))
    for rel in sorted(set(MANIFESTO) - set(ensaios())):
        print(f"FALHA {rel}: está no manifesto e não existe mais")
        falhas += 1
    n = len(ensaios())
    print(f"== {n - falhas}/{n} ensaios com o desfecho esperado")
    sys.exit(1 if falhas else 0)


def testar():
    casos = [
        ("saída 0 é passa", desfecho(0, "") == "passa"),
        ("AssertionError no fim é corrigido", desfecho(1, "Traceback\n  File x\nAssertionError\n") == "corrigido"),
        ("AssertionError com mensagem é corrigido", desfecho(1, "AssertionError: ('x', 1)") == "corrigido"),
        ("outra exceção é obsoleto", desfecho(1, "Traceback\nKeyError: 'dias'\n") == "obsoleto:KeyError"),
        ("exceção com módulo", desfecho(1, "sqlite3.OperationalError: near") == "obsoleto:sqlite3.OperationalError"),
        ("StopIteration é obsoleto", desfecho(1, "StopIteration\n}") == "obsoleto:StopIteration"),
        ("saída sem exceção", desfecho(2, "nada") == "obsoleto:saida 2"),
        ("todo ensaio do repositório está no manifesto", set(ensaios()) == set(MANIFESTO)),
        ("desfechos do manifesto são válidos",
         all(e in ("passa", "corrigido") or e.startswith("obsoleto:") for e, _ in MANIFESTO.values())),
    ]
    for n, ok in casos:
        print(("ok    " if ok else "FALHA ") + n)
    sys.exit(0 if all(ok for _, ok in casos) else 1)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "testar":
        testar()
    elif cmd == "rodar":
        rodar()
    else:
        sys.exit(__doc__)

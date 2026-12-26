"""Ensaios de regressão (N80): os ensaios da revisão independente rodam no CI com o desfecho esperado de cada um.

Os ensaios de `analise_independente/` são do revisor e não se editam. Há dois tipos:

- ensaio de reprodução (rodadas de 03 a 06/12): sai 0 quando o defeito descrito ACONTECE. Depois da correção, a
  asserção do defeito falha (`AssertionError`): esse é o desfecho "corrigido". Se voltar a sair 0, o defeito voltou.
  Alguns quebram com outra exceção porque o código que sondavam mudou de forma: esses ficam "obsoleto", com o
  motivo, e não protegem mais nada; o manifesto deixa isso à vista em vez de esconder;
- suíte de unittest (rodada de 08/12 e teste de reaplicação): sai 0 quando o código está certo ("passa").

Além do desfecho do arquivo, cada ensaio roda cenário por cenário (N83): cada comando do bloco main, desdobrando
with, for e if, e cada chamada que o main faz às funções do próprio ensaio. Assim, a primeira asserção que falha não
impede os cenários seguintes. O desfecho esperado de cada cenário fica em `governanca/regressao_ensaios.json`, que
só muda com `--gravar` (e a mudança aparece no commit). Cenário de reprodução com asserção que passa precisa de motivo
em PASSAM_DE_PROPOSITO.

O CI falha quando um desfecho muda (de arquivo ou de cenário, para pior ou para melhor: um obsoleto que volta a rodar
pede reclassificação) e quando aparece ensaio novo fora do manifesto.

  python3 governanca/regressao_ensaios.py rodar [--gravar]   # roda todos (sem rede; a reaplicação usa duckdb)
  python3 governanca/regressao_ensaios.py testar    # só a classificação, sem rodar os ensaios
"""
import ast
import json
import os
import re
import subprocess
import tempfile
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PASTA = RAIZ / "analise_independente"
CENARIOS = RAIZ / "governanca" / "regressao_ensaios.json"   # desfecho esperado por cenário (N83); muda só com --gravar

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

# Cenários de reprodução (rodadas de 03 a 06/12) que têm asserção e PASSAM: o comportamento descrito ainda acontece.
# Cada um precisa de motivo (N83); sem motivo, o `testar` falha, porque um cenário assim pode ser defeito que voltou.
PASSAM_DE_PROPOSITO = {
    "rodada_2026-12-03/ensaio_financeiro.py::ensaiar_baixa()":
        "baixa retroativa (C26): o dono escolheu tratar no runbook (opção A, CHANGELOG 05/12), sem mudar o código",
    "rodada_2026-12-03/ensaio_operacao.py::ensaiar_preflight()":
        "controle: com o job em RUNNING o preflight já bloqueava; os outros três estados são os corrigidos",
    "rodada_2026-12-05/ensaio_gabarito_e_saldos.py::linha 96": "asserção do estado corrigido (troca de medidas reprovada)",
    "rodada_2026-12-05/ensaio_gabarito_e_saldos.py::linha 97": "asserção do estado corrigido (cardinalidade indeterminada com perguntas do G3)",
    "rodada_2026-12-06/ensaio_pilotos.py::gabarito()": "constatação: as Genies do pós-venda e do crédito acertam o gabarito gravado",
    "rodada_2026-12-06/ensaio_pilotos.py::gabarito() #2": "constatação: as Genies do pós-venda e do crédito acertam o gabarito gravado",
    "rodada_2026-12-06/ensaio_pilotos.py::reconciliar_sinistros()":
        "constatação: o piloto de sinistros mediu 8 dos 10 defeitos plantados; os 2 de fora cruzam tabelas (fora do plano)",
    "rodada_2026-12-06/ensaios_anteriores.py::verificar_consulta_de_apelidos()":
        "constatação: a consulta dos catálogos com apelido devolve o mapa esperado",
    # N98 (12/12): asserções de funções compostas que antes nem rodavam, porque uma anterior falhava. Triadas uma a uma:
    # nenhuma reproduz defeito; a asserção do defeito de cada ensaio continua falhando (corrigido).
    "rodada_2026-12-03/ensaio_financeiro.py::comparar_saldos():linha 85":
        "constatação do dado plantado: o saldo do dia 2 difere nas duas tabelas; o defeito é a linha 84",
    "rodada_2026-12-05/ensaio_conferencia_dia.py::ensaiar():linha 28": "preparação: as 12 tabelas monitoradas do Studio",
    "rodada_2026-12-05/ensaio_conferencia_dia.py::ensaiar():linha 73":
        "controle: só a carga diária sai 0; o defeito (backfill) é a linha 75",
    "rodada_2026-12-05/ensaio_gabarito_e_saldos.py::conferir_gabarito()":
        "constatação: o gabarito gravado da Genie confere com o publicado (perguntas, linhas e projeção)",
    "rodada_2026-12-05/ensaio_operacao.py::ensaiar_preflight()":
        "controle: as fases ativas e a ausente já bloqueavam; o defeito (SKIPPED mais recentes) é a linha 57",
    "rodada_2026-12-06/ensaio_pilotos.py::conferir_vigencia():linha 66": "preparação: o trecho da vigência existe no SQL do piloto",
    "rodada_2026-12-06/ensaio_plano_modular.py::ensaiar()":
        "preparação e controles do planejador; o defeito é a linha 36 e a proteção das tarefas concluídas (linha 57) é o estado corrigido",
}


def passam_sem_motivo(linha_base):
    """Cenários de reprodução com asserção que passam e não estão em PASSAM_DE_PROPOSITO."""
    faltam = []
    for rel, cens in linha_base.items():
        if not rel.startswith("rodada_2026-12-0") or rel.startswith("rodada_2026-12-08"):
            continue
        arv = ast.parse((PASTA / rel).read_text(encoding="utf-8"))
        fns = {n.name: n for n in arv.body if isinstance(n, ast.FunctionDef)}
        linhas = (PASTA / rel).read_text(encoding="utf-8").splitlines()
        for cen, res in cens.items():
            if res != "passa":
                continue
            nome = cen.split("()")[0]
            # desde o N98, cada asserção de uma função é um cenário próprio (fn():linha N); o cenário fn() só diz se o
            # resto da função rodou, e não carrega asserção
            com_assert = (":linha " in cen and nome in fns) or \
                (cen.startswith("linha ") and linhas[int(cen.split()[1].split("#")[0]) - 1].strip().startswith("assert"))
            coberto = f"{rel}::{cen}" in PASSAM_DE_PROPOSITO or f"{rel}::{nome}()" in PASSAM_DE_PROPOSITO   # a função cobre as suas asserções
            if com_assert and not coberto:
                faltam.append(f"{rel}::{cen}")
    return faltam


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
    return sorted(p.relative_to(PASTA).as_posix() for p in PASTA.glob("*/*.py"))


def _guarda_main(no):
    if not isinstance(no, ast.If):
        return False
    t = no.test
    return (isinstance(no, ast.If) and isinstance(t, ast.Compare) and isinstance(t.left, ast.Name)
            and t.left.id == "__name__" and any(isinstance(c, ast.Constant) and c.value == "__main__" for c in t.comparators))


class _Cenarios(ast.NodeTransformer):
    """Cada comando do bloco main (desdobrando with, for e if) vira um cenário: roda dentro de try e o desfecho é
    gravado, para que a falha de um não impeça os seguintes (N83)."""
    def _envolver(self, corpo):
        out = []
        for st in corpo:
            if isinstance(st, (ast.With, ast.For, ast.If)):
                st.body = self._envolver(st.body)
                if getattr(st, "orelse", None):
                    st.orelse = self._envolver(st.orelse)
                out.append(st)
                continue
            rotulo = ast.Constant(f"linha {st.lineno}")
            reg = lambda e: ast.Expr(ast.Call(ast.Name("_registrar_", ast.Load()), [rotulo, e], []))
            out.append(ast.Try(body=[st], handlers=[ast.ExceptHandler(ast.Name("BaseException", ast.Load()), "_erro_",
                                                                       [reg(ast.Name("_erro_", ast.Load()))])],
                               orelse=[reg(ast.Constant(None))], finalbody=[]))
        return out


class _AssercoesIsoladas(ast.NodeTransformer):
    """Dentro de uma função do ensaio, cada `assert` vira um cenário próprio, `fn():linha N` (N98): quando a função
    foi chamada pelo main, a asserção que falha é registrada e a função segue para a próxima. Fora disso (a função
    chamada por um teste do unittest ou por outra função), a asserção falha como sempre."""
    def __init__(self, funcao):
        self.funcao = funcao

    def visit_FunctionDef(self, no):      # função aninhada: fica como está
        return no

    def visit_Assert(self, no):
        rotulo = ast.Constant(f"{self.funcao}():linha {no.lineno}")
        isolar = ast.Call(ast.Name("_isolar_", ast.Load()), [ast.Constant(self.funcao)], [])
        reg = lambda e: ast.Expr(ast.Call(ast.Name("_registrar_assercao_", ast.Load()), [rotulo, e], []))
        return ast.Try(
            body=[no],
            handlers=[ast.ExceptHandler(ast.Name("AssertionError", ast.Load()), "_erro_",
                                        [ast.If(ast.UnaryOp(ast.Not(), isolar), [ast.Raise()], []),
                                         reg(ast.Name("_erro_", ast.Load()))])],
            orelse=[ast.If(isolar, [reg(ast.Constant(None))], [])], finalbody=[])


def isolar_assercoes(corpo):
    """Aplica _AssercoesIsoladas ao corpo de cada função de nível superior do ensaio."""
    for n in corpo:
        if isinstance(n, ast.FunctionDef):
            t = _AssercoesIsoladas(n.name)
            n.body = [t.visit(x) for x in n.body]
    return corpo


def cenarios(caminho):
    """Roda um ensaio cenário por cenário: os comandos do main e, à parte, cada chamada que o main faz às funções do
    próprio ensaio (num json.dumps com cinco cenários, os cinco rodam). Devolve {cenário: desfecho}."""
    caminho = Path(caminho)
    arv = ast.parse(caminho.read_text(encoding="utf-8"), str(caminho))
    main = next((n for n in arv.body if _guarda_main(n)), None)
    corpo = isolar_assercoes([n for n in arv.body if n is not main])
    resultado, contagem, profundidade, ativa = {}, {}, [0], [None]

    def registrar(rotulo, erro):
        contagem[rotulo] = contagem.get(rotulo, 0) + 1
        chave = rotulo if contagem[rotulo] == 1 else f"{rotulo} #{contagem[rotulo]}"
        if isinstance(erro, SystemExit):
            erro = None if erro.code in (0, None) else erro    # unittest.main() sai com SystemExit(0) quando passa
        resultado[chave] = "passa" if erro is None else type(erro).__name__

    import types
    modulo = types.ModuleType("__main__")       # o ensaio roda como __main__: unittest.main() acha os testes dele
    sys.modules["__main__"] = modulo
    sys.argv = [str(caminho)]                   # como quem roda o ensaio sozinho (unittest.main lê o argv)
    ns = modulo.__dict__
    def registrar_assercao(rotulo, erro):
        """Uma asserção num laço roda várias vezes: fica um cenário por linha, com a primeira falha (N98)."""
        if resultado.get(rotulo, "passa") == "passa":
            resultado[rotulo] = "passa" if erro is None else type(erro).__name__

    ns.update({"__file__": str(caminho), "_registrar_": registrar, "_registrar_assercao_": registrar_assercao,
               "_isolar_": lambda nome: profundidade[0] == 1 and ativa[0] == nome})
    sys.path.insert(0, str(caminho.parent))
    os.chdir(RAIZ)
    exec(compile(ast.fix_missing_locations(ast.Module(corpo, [])), str(caminho), "exec"), ns)
    if main is None:
        return resultado

    codigo_main = []

    def envolver(nome, f):
        def chamada(*a, **k):
            # só a chamada feita pelo próprio main é cenário; dentro de um teste ou de outra função, a exceção segue
            # o caminho normal (engoli-la ali esconderia a falha de um teste do unittest)
            if profundidade[0] or not codigo_main or sys._getframe(1).f_code is not codigo_main[0]:
                return f(*a, **k)
            profundidade[0] += 1
            ativa[0] = nome
            try:
                r = f(*a, **k)
                registrar(f"{nome}()", None)
                return r
            except BaseException as e:   # noqa: BLE001 — o desfecho do cenário é a própria exceção
                registrar(f"{nome}()", e)
                return None
            finally:
                profundidade[0] -= 1
                ativa[0] = None
        return chamada
    for n in corpo:
        if isinstance(n, ast.FunctionDef):
            ns[n.name] = envolver(n.name, ns[n.name])
    mod = ast.fix_missing_locations(ast.Module(_Cenarios()._envolver(main.body), []))
    codigo_main.append(compile(mod, str(caminho), "exec"))
    exec(codigo_main[0], ns)
    return resultado


def _cenarios_em_processo(rel):
    with tempfile.TemporaryDirectory() as tmp:      # arquivo temporário aberto não se relê no Windows
        saida = Path(tmp) / "saida.json"
        r = subprocess.run([sys.executable, "-B", __file__, "_cenarios", str(PASTA / rel), str(saida)], cwd=RAIZ,
                           capture_output=True, text=True, timeout=300)
        texto = saida.read_text(encoding="utf-8") if saida.exists() else ""
    if texto:
        return json.loads(texto)
    ultima = (r.stderr.strip().splitlines() or ["sem saída"])[-1]
    return {"(ensaio)": f"não rodou: {ultima[:120]}"}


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
    gravar = "--gravar" in sys.argv
    esperado_c = json.loads(CENARIOS.read_text(encoding="utf-8")) if CENARIOS.exists() and not gravar else {}
    obtido_c = {}
    for rel in ensaios():
        obtido_c[rel] = _cenarios_em_processo(rel)
        if gravar:
            continue
        mudou = {c: (esperado_c.get(rel, {}).get(c), d) for c, d in obtido_c[rel].items()
                 if esperado_c.get(rel, {}).get(c) != d}
        mudou.update({c: (d, None) for c, d in esperado_c.get(rel, {}).items() if c not in obtido_c[rel]})
        n = len(obtido_c[rel])
        if mudou:
            falhas += 1
            print(f"FALHA {rel}: {len(mudou)} de {n} cenário(s) mudaram: "
                  + "; ".join(f"{c}: {e} → {o}" for c, (e, o) in list(mudou.items())[:5]))
        else:
            print(f"ok    {rel}: {n} cenário(s) com o desfecho esperado")
    if gravar:
        CENARIOS.write_text(json.dumps(obtido_c, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
        print(f"gravado: {CENARIOS.relative_to(RAIZ)} ({sum(len(v) for v in obtido_c.values())} cenários)")
    for rel in sorted(set(MANIFESTO) - set(ensaios())):
        print(f"FALHA {rel}: está no manifesto e não existe mais")
        falhas += 1
    n = len(ensaios())
    print(f"== {n - falhas}/{n} ensaios com o desfecho esperado")
    sys.exit(1 if falhas else 0)


def _cenarios_de_texto(texto):
    with tempfile.TemporaryDirectory() as tmp:
        arq = Path(tmp) / "ensaio.py"
        arq.write_text(texto, encoding="utf-8")
        saida = Path(tmp) / "saida.json"
        subprocess.run([sys.executable, "-B", __file__, "_cenarios", str(arq), str(saida)], capture_output=True,
                       timeout=60)
        return json.loads(saida.read_text(encoding="utf-8") if saida.exists() else "{}")


def testar():
    dois = _cenarios_de_texto('if __name__ == "__main__":\n    assert False, "primeiro já não ocorre"\n'
                              '    print("segundo ainda ocorre")\n')
    tres = _cenarios_de_texto("def a():\n    assert False\ndef b():\n    return 1\nif __name__ == '__main__':\n"
                              "    print({'a': a(), 'b': b()})\n")
    quatro = _cenarios_de_texto("import sys\nif __name__ == '__main__':\n    sys.exit(0)\n")
    seis = _cenarios_de_texto("import unittest\ndef ajuda():\n    assert False\nclass T(unittest.TestCase):\n"
                              "    def test_x(self):\n        ajuda()\nif __name__ == '__main__': unittest.main()\n")
    composta = _cenarios_de_texto("def f():\n    assert False, 'primeira'\n    assert 1 == 2, 'segunda'\n    assert True\n"
                                  "if __name__ == '__main__':\n    f()\n")
    laco = _cenarios_de_texto("def f():\n    for i in range(3):\n        assert i < 1\n"
                              "if __name__ == '__main__':\n    f()\n")
    cinco = _cenarios_de_texto("import unittest\nclass T(unittest.TestCase):\n    def test_x(self):\n        self.fail()\n"
                               "if __name__ == '__main__': unittest.main()\n")
    casos = [
        ("saída 0 é passa", desfecho(0, "") == "passa"),
        ("AssertionError no fim é corrigido", desfecho(1, "Traceback\n  File x\nAssertionError\n") == "corrigido"),
        ("AssertionError com mensagem é corrigido", desfecho(1, "AssertionError: ('x', 1)") == "corrigido"),
        ("outra exceção é obsoleto", desfecho(1, "Traceback\nKeyError: 'dias'\n") == "obsoleto:KeyError"),
        ("exceção com módulo", desfecho(1, "sqlite3.OperationalError: near") == "obsoleto:sqlite3.OperationalError"),
        ("StopIteration é obsoleto", desfecho(1, "StopIteration\n}") == "obsoleto:StopIteration"),
        ("saída sem exceção", desfecho(2, "nada") == "obsoleto:saida 2"),
        ("todo ensaio do repositório está no manifesto", set(ensaios()) == set(MANIFESTO)),
        ("N83: a primeira asserção não impede o segundo cenário (contraprova da rodada de 08/12, fluxo e valor)",
         dois == {"linha 2": "AssertionError", "linha 3": "passa"}),
        ("N83: cada chamada do main a uma função do ensaio é um cenário, mesmo dentro de um só comando",
         tres == {"a():linha 2": "AssertionError", "a()": "passa", "b()": "passa", "linha 6": "passa"}),
        ("N83: unittest que passa (SystemExit 0) conta como passa", quatro == {"linha 3": "passa"}),
        ("N83: os testes do unittest do ensaio rodam (um que falha aparece)", cinco == {"linha 5": "SystemExit"}),
        ("N83: a falha de uma função chamada dentro de um teste não é engolida", seis == {"linha 7": "SystemExit"}),
        ("N98: numa função composta, a segunda asserção roda e é registrada mesmo com a primeira falhando",
         composta == {"f():linha 2": "AssertionError", "f():linha 3": "AssertionError", "f():linha 4": "passa", "f()": "passa", "linha 6": "passa"}),
        ("N98: a asserção num laço é um cenário por linha, com a primeira falha", laco == {"f():linha 3": "AssertionError", "f()": "passa", "linha 5": "passa"}),
        ("N83: todo cenário de reprodução com asserção que passa tem motivo em PASSAM_DE_PROPOSITO",
         passam_sem_motivo(json.loads(CENARIOS.read_text(encoding="utf-8"))) == []),
        ("N83: a linha de base por cenário cobre todo ensaio", set(json.loads(CENARIOS.read_text(encoding="utf-8"))) == set(ensaios())),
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
    elif cmd == "_cenarios":       # uso interno: um processo por ensaio, para isolar estado e caminhos
        ensaio, destino = sys.argv[2], sys.argv[3]
        r = cenarios(ensaio)
        Path(destino).write_text(json.dumps(r, ensure_ascii=False), encoding="utf-8")
    else:
        sys.exit(__doc__)

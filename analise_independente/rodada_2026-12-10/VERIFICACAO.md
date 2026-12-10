# Verificação independente · 10/12/2026

Base `b7d129386b2646adcdbc7b689f6d0b1db0173684`. Clone limpo do GitHub, Python 3.14.7 e DuckDB 1.4.4.

| Comando | Resultado |
|---|---|
| `python3 -B noturno/noturno.py checar` | 44 verificações aprovadas |
| `python3 -B governanca/regressao_ensaios.py rodar` | 15/15 arquivos e 76 cenários com o desfecho esperado. Planos, qualidade, observabilidade e multibase passaram. O manifesto ainda inclui três arquivos históricos obsoletos. |
| `python3 -B governanca/deriva_deploy.py testar` | 17 casos aprovados |
| `python3 -B governanca/modulos.py checar` | 13 módulos, 54 tarefas |
| `python3 -B governanca/antes_depois.py checar --dominio piloto_credito` | 9/9 dimensões medidas, código 0 |
| `python3 -B governanca/antes_depois.py checar --dominio piloto_sinistros` | 1 dimensão medida e 8 fora do plano, código 0 |
| `python3 -B regras/catalogo/eval_vigencia.py avaliar` | V1 a V5 aprovadas nos três conjuntos |
| `python3 -B regras/catalogo/eval_vigencia.py testar` | 27/27 casos |
| `python3 -B governanca/antes_depois.py gerar --dominio locacao` e o mesmo para `energia` | Ambos recusados pelo catálogo de domínios, sem relatório |

[CI da base](https://github.com/gustocezar/databricks_estudo/actions/runs/48469109578). O job de verificações passou. As etapas de validação de bundles e BDD foram puladas.

## Contraprovas dos limites de aceite

Copie o bloco Python para um arquivo temporário e rode-o com `python3 -B` a partir da raiz do repositório. O código usa PyYAML, arquivos descartáveis, Git local e respostas de API simuladas. As asserções conferem o que foi observado na revisão. As referências do workspace no parecer vêm dos registros do projeto.

```text
E9 vazio: 1 | dimensões sem evidência: 9
E9 parcial sem linhagem: 1 | -1 de 9 dimensões medidas; sem medida: Semântica, Consumo; fora do plano (P50): Base e camadas, Chaves, Relações, Descrição, Dado pessoal, Semântica, Consumo, Operação
E9 com plano de qualidade, YAML vazio e sem execução: 0 | 1 de 9 dimensões medidas; fora do plano (P50): Base e camadas, Chaves, Relações, Descrição, Dado pessoal, Semântica, Consumo, Operação
  depois: 0 regras versionadas, com vigência e dono (0 de erro, que mandam a linha para a quarentena; 0 de aviso)
Deriva, controles de 08/12: {'igual': 0, 'divergente_mesmo_commit': 1, 'sem_deploy': 1, 'falha_de_leitura': 2}
Deriva, mesmo remoto com edição local sem commit: 0 | em dia
Regressão, comandos do main: {'linha 3': 'AssertionError', 'linha 4': 'passa'}
Regressão, segundo comando dentro da função não tem cenário próprio: {'bloco()': 'AssertionError', 'linha 6': 'passa'}
```

```python
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json
import subprocess
import sys

sys.path.insert(0, str(Path.cwd() / "governanca"))
import antes_depois as e9
import deriva_deploy as deriva
import regressao_ensaios as regressao


def executar(funcao, *args):
    saida = StringIO()
    with redirect_stdout(saida):
        try:
            funcao(*args)
        except SystemExit as fim:
            return fim.code, saida.getvalue()
    return 0, saida.getvalue()


def testar_e9():
    with TemporaryDirectory() as tmp:
        pasta = Path(tmp)
        dominio = {"specs": pasta, "codigo": pasta, "titulo": "Ensaio"}
        args = ["--dominio", "ensaio"]
        with patch.object(e9, "RAIZ", pasta), patch.object(e9, "DOMINIOS", {"ensaio": dominio}):
            executar(e9.cmd_gerar, args)
            codigo, saida = executar(e9.cmd_checar, args)
            assert codigo == 1 and saida.count("FALHA ") == 9
            print("E9 vazio:", codigo, "| dimensões sem evidência:", saida.count("FALHA "))

            (pasta / "plano.json").write_text(json.dumps({"ordem": ["nucleo", "regras", "qualidade", "antes_depois"],
                                                        "fora": ["layout", "medalhao", "governanca", "modelo_dados",
                                                                 "semantica", "genie", "paineis", "operacao", "sustentacao"]}))
            (pasta / "descoberta.json").write_text(json.dumps({"tabelas": [{"linhas": 6}]}))
            regras = pasta / "regras"
            regras.mkdir()
            (regras / "origem_a.yml").write_text("regras: []\n")
            executar(e9.cmd_gerar, args)
            codigo, saida = executar(e9.cmd_checar, args)
            assert codigo == 1 and "-1 de 9" in saida
            print("E9 parcial sem linhagem:", codigo, "|", saida.splitlines()[0])
            (pasta / "linhagem.json").write_text(json.dumps({"genie": [], "entidades": {}}))
            linhas = e9.cmd_gerar(args, gravar=False)
            executar(e9.cmd_gerar, args)
            codigo, saida = executar(e9.cmd_checar, args)
            qualidade = next(l for l in linhas if l["dimensao"] == "Qualidade")

            assert codigo == 0 and "1 de 9 dimensões medidas" in saida
            assert "0 regras" in qualidade["depois"] and not (pasta / "qualidade_conferencia.json").exists()
            print("E9 com plano de qualidade, YAML vazio e sem execução:", codigo, "|", saida.strip())
            print("  depois:", qualidade["depois"])


def testar_deriva():
    confiaveis = deriva.contraprova_rodada()
    assert {k: v[0] for k, v in confiaveis.items()} == {
        "igual": 0, "divergente_mesmo_commit": 1, "sem_deploy": 1, "falha_de_leitura": 2,
    }
    print("Deriva, controles de 08/12:", {k: v[0] for k, v in confiaveis.items()})
    with TemporaryDirectory() as tmp:
        repo = Path(tmp)
        def git(*args):
            return subprocess.check_output(["git", "-C", tmp, *args], text=True).strip()

        git("init", "-q")
        pacote = repo / "pacote"
        (pacote / "src").mkdir(parents=True)
        fonte = pacote / "src" / "carga.py"
        fonte.write_text("print(1)\n")
        (pacote / "databricks.yml").write_text("bundle:\n  name: teste\n")
        git("add", ".")
        git("-c", "user.name=Ensaio", "-c", "user.email=ensaio", "commit", "-qm", "controle")
        commit = git("rev-parse", "HEAD")
        meta = {"config": {"bundle": {"git": {"commit": commit}}, "workspace": {"file_path": "ficticio"}}}
        copia_remota = {"src/carga.py": b"print(2)\n", "databricks.yml": (pacote / "databricks.yml").read_bytes()}
        with patch.object(deriva, "RAIZ", repo), patch.object(deriva, "usuario", return_value="ensaio"), \
                patch.object(deriva, "metadados", return_value=meta), \
                patch.object(deriva, "copia_workspace", side_effect=lambda base, rel: copia_remota[rel]):
            assert executar(deriva.verificar, False)[0] == 1
            fonte.write_text("print(2)\n")
            assert git("status", "--porcelain") == "M pacote/src/carga.py"
            codigo, saida = executar(deriva.verificar, False)
            assert codigo == 0 and "em dia" in saida
            print("Deriva, mesmo remoto com edição local sem commit:", codigo, "| em dia")


def testar_regressao():
    direto = regressao._cenarios_de_texto("""
if __name__ == "__main__":
    assert False, "primeiro"
    print("segundo")
""")
    composto = regressao._cenarios_de_texto("""
def bloco():
    assert False, "primeiro"
    print("segundo")
if __name__ == "__main__":
    bloco()
""")
    assert list(direto.values()) == ["AssertionError", "passa"]
    assert list(composto.values()) == ["AssertionError", "passa"] and set(composto) == {"bloco()", "linha 6"}
    print("Regressão, comandos do main:", direto)
    print("Regressão, segundo comando dentro da função não tem cenário próprio:", composto)


testar_e9()
testar_deriva()
testar_regressao()
```

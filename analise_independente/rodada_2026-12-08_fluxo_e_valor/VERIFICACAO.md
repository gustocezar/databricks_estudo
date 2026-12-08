# Verificações e contraprovas · 08/12/2026

Base avaliada `a75ccf99260cf87bfff139f93e22fe93ee8b33b4`. Clone limpo, Python 3.14.7, PyYAML 6.0.3 e DuckDB 1.4.4.

## Testes da versão

| Comando executado | Resultado |
|---|---|
| `python3 -B noturno/noturno.py checar` | 44/44 verificações, código 0 |
| `python3 -B governanca/regressao_ensaios.py rodar` | 15/15 desfechos esperados, código 0. O resultado inclui oito ensaios que pararam na asserção histórica, quatro que passaram e três obsoletos. |
| `python3 -B analise_independente/teste_reaplicacao/testar_planos.py` | 6/6, código 0 |
| `python3 -B analise_independente/teste_reaplicacao/testar_qualidade.py` | 24 julgamentos e seis notas iguais ao gabarito, código 0 |
| `python3 -B analise_independente/teste_reaplicacao/testar_observabilidade.py` | 4/4, código 0 |
| `python3 -B analise_independente/rodada_2026-12-08/ensaio_multibase.py` | 2/2, código 0 |
| `python3 -B governanca/antes_depois.py checar --dominio piloto_credito` | 9 de 9 dimensões medidas, código 0 |
| `python3 -B governanca/antes_depois.py checar --dominio piloto_sinistros` | 1 dimensão medida e 8 fora do plano, código 0 |

[CI da base](https://github.com/gustocezar/databricks_estudo/actions/runs/48171535172). Verificações aprovadas. Validação de bundles e BDD pulados.

## Saída das contraprovas

O clone e o repositório de teste são temporários. A simulação intercepta somente as respostas do Databricks no verificador de deploy. O verificador usa o Git real para descobrir os arquivos alterados. No E9, só o cadastro e o caminho de saída são trocados por uma pasta vazia.

```text
E9 sem evidências: 0 0 de 9 dimensões medidas; sem medida: Base e camadas, Chaves, Relações, Descrição, Dado pessoal, Qualidade, Semântica, Consumo, Operação
N79, cópia remota divergente no mesmo commit:
0
em dia                                   pacote                       deploy <commit do ensaio>
== 1 bundles, 0 com deriva
leituras=0
N79, controle com mudança no Git:
1
deriva                                   pacote                       deploy <commit do ensaio> (src/carga.py)
== 1 bundles, 1 com deriva
leituras=1
N79, sem metadados do deploy:
0
sem deploy                               pacote                       deploy -
== 1 bundles, 0 com deriva
N80, asserção anterior encerra o ensaio: corrigido | segundo cenário executado: False
```

Para reproduzir, copie o código abaixo para um arquivo temporário e execute com `python3 -B` a partir da raiz do repositório. As asserções conferem os resultados observados nesta rodada.

```python
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch
import io
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path.cwd() / "governanca"))
import antes_depois
import deriva_deploy
import regressao_ensaios


def executar(comando, *args):
    saida = io.StringIO()
    with redirect_stdout(saida):
        try:
            comando(*args)
        except SystemExit as fim:
            return fim.code, saida.getvalue().strip()
    return 0, saida.getvalue().strip()


def e9_sem_evidencia():
    with tempfile.TemporaryDirectory() as tmp:
        pasta = Path(tmp)
        cadastro = {"ensaio": {"specs": pasta, "codigo": pasta, "titulo": "Ensaio vazio"}}
        with patch.object(antes_depois, "DOMINIOS", cadastro), patch.object(antes_depois, "RAIZ", pasta):
            assert executar(antes_depois.cmd_gerar, ["--dominio", "ensaio"])[0] == 0
            codigo, saida = executar(antes_depois.cmd_checar, ["--dominio", "ensaio"])
        assert codigo == 0 and "0 de 9" in saida
        print("E9 sem evidências:", codigo, saida)


def deriva_com_arquivo_remoto_divergente():
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        def git(*args):
            return subprocess.check_output(["git", "-C", tmp, *args], text=True).strip()

        git("init", "-q")
        src = repo / "pacote" / "src"
        src.mkdir(parents=True)
        fonte = src / "carga.py"
        fonte.write_text("print(1)\n")
        (src.parent / "databricks.yml").write_text("bundle:\n  name: teste\n")
        git("add", ".")
        git("-c", "user.name=Ensaio", "-c", "user.email=ensaio", "commit", "-qm", "controle")
        commit = git("rev-parse", "HEAD")
        meta = {"config": {"bundle": {"git": {"commit": commit}}, "workspace": {"file_path": "workspace_ficticio"}}}
        with patch.object(deriva_deploy, "RAIZ", repo), patch.object(deriva_deploy, "usuario", return_value="ensaio"), \
                patch.object(deriva_deploy, "metadados", return_value=meta), \
                patch.object(deriva_deploy, "copia_workspace", return_value=b"print(2)\n") as ler:
            codigo, saida = executar(deriva_deploy.verificar, False)
            assert codigo == 0 and ler.call_count == 0
            print("N79, cópia remota divergente no mesmo commit:", codigo, saida, f"leituras={ler.call_count}", sep="\n")
            fonte.write_text("print(3)\n")
            git("add", ".")
            git("-c", "user.name=Ensaio", "-c", "user.email=ensaio", "commit", "-qm", "muda arquivo")
            codigo, saida = executar(deriva_deploy.verificar, False)
            assert codigo == 1 and ler.call_count == 1
            print("N79, controle com mudança no Git:", codigo, saida, f"leituras={ler.call_count}", sep="\n")
            with patch.object(deriva_deploy, "metadados", return_value=None):
                codigo, saida = executar(deriva_deploy.verificar, False)
                assert codigo == 0 and "sem deploy" in saida
                print("N79, sem metadados do deploy:", codigo, saida, sep="\n")


def regressao_bloco_curto():
    ensaio = "assert False, 'primeiro defeito já não ocorre'\nprint('segundo defeito ainda ocorre')\n"
    retorno = subprocess.run([sys.executable, "-B", "-c", ensaio], capture_output=True, text=True)
    obtido = regressao_ensaios.desfecho(retorno.returncode, retorno.stdout + retorno.stderr)
    assert obtido == "corrigido" and not retorno.stdout
    print("N80, asserção anterior encerra o ensaio:", obtido, "| segundo cenário executado:", bool(retorno.stdout))


e9_sem_evidencia()
deriva_com_arquivo_remoto_divergente()
regressao_bloco_curto()
```

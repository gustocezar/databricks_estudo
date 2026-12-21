# Verificações de 20/12/2026

Base `58e496e3309093bd8167ea8b500245e95a7e85d4`, clone limpo, Python 3.14.7, PyYAML 6.0.3 e DuckDB 2.0.1.

| Comando | Resultado |
|---|---|
| `python3 -B governanca/fabrica.py testar` | 46 casos aprovados |
| `python3 -B governanca/antes_depois.py testar` | 28 casos aprovados |
| `python3 -B governanca/integracao.py testar` | 15 casos aprovados com base fictícia |
| `python3 -B governanca/regressao_ensaios.py rodar` | 15 arquivos e 124 desfechos esperados |
| `python3 -B powerbi_migracao/migrar.py testar` | 320 casos aprovados |

[CI do commit avaliado](https://github.com/gustocezar/databricks_estudo/actions/runs/50636085941).

Copie o bloco abaixo para um arquivo temporário e execute com `python3 -B` a partir da raiz do repositório. A fábrica roda comandos de verificação locais. O E9 usa somente arquivos fictícios e uma cópia temporária do plano de sinistros. As asserções reproduzem o comportamento do commit avaliado.

```python
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json
import shutil
import sys

RAIZ = Path.cwd()
sys.path.insert(0, str(RAIZ / "governanca"))
import antes_depois as e9
import fabrica


with TemporaryDirectory() as tmp:
    pasta = Path(tmp)
    tarefas = pasta / "TAREFAS.md"
    tarefas.write_text("# Tarefas\n")
    assert fabrica.status(pasta)["estado"] == "BLOQUEADO"
    tarefas.write_text("- [ ] **T0.0 · G0** Escolher base.\n  - Resultado: aguardando escolha do dono.\n")
    assert fabrica.status(pasta)["estado"] == "ESPERA_DONO"
    print("Fábrica: vazio BLOQUEADO; G0 pendente ESPERA_DONO")

    def checklist(comando):
        tarefas.write_text(f"- [x] **T1.1** Conferir.\n  - Verificação: `{comando}`.\n  - Resultado: conferido.\n")

    original = "python3 governanca/modulos.py checar"
    alterado = "python3 governanca/modulos.py"
    checklist(original)
    args = ["--pasta", str(pasta), "--tarefa", "T1.1"]
    with redirect_stdout(StringIO()):
        assert fabrica.cmd_evidencia(args) == 0
    assert fabrica.status(pasta)["provas"]["PASS"] == 1
    checklist(alterado)
    estado = fabrica.status(pasta)
    assert estado["estado"] == "PRONTO" and estado["provas"]["PASS"] == 1
    with redirect_stdout(StringIO()):
        assert fabrica.cmd_evidencia(args) == 1
    assert fabrica.status(pasta)["estado"] == "BLOQUEADO"
    print("Fábrica: verificação alterada mantém PASS e PRONTO até rodar a prova nova, que retorna FAIL")

with TemporaryDirectory(dir=RAIZ) as tmp:
    pasta = Path(tmp)
    origem = RAIZ / "specs/piloto_sinistros"
    for arq in ("descoberta.json", "linhagem.json", "plano.json"):
        shutil.copyfile(origem / arq, pasta / arq)
    catalogo = pasta / "regras"
    catalogo.mkdir()
    (catalogo / "origem_e.yml").write_text("regras:\n  - regra_id: teste\n    tipo: erro\n"
                                          "    versoes:\n      - versao: 2\n        status: aprovada\n")
    def verificar(base, versao, avaliadas, reprovadas):
        (pasta / "qualidade_conferencia.json").write_text(json.dumps({
            "executado_em": "2026-12-20T00:00:00Z",
            "regras": [dict(base=base, regra="teste", versao=versao, avaliadas=avaliadas, reprovadas=reprovadas)],
        }))
        args = ["--dominio", "ensaio"]
        cadastro = {"ensaio": {"specs": pasta, "codigo": pasta, "titulo": "Ensaio"}}
        with patch.dict(e9.DOMINIOS, cadastro, clear=True), redirect_stdout(StringIO()):
            e9.cmd_gerar(args)
            try:
                e9.cmd_checar(args)
            except SystemExit as erro:
                return erro.code
    assert verificar("origem_f", 1, 0, 0) == 1
    assert verificar("origem_e", 2, 1, 1) == 0
    assert verificar("origem_e", 2, 1, 2) == 0
    print("E9: base/versão incompatíveis e zero avaliadas rejeitados; 2 reprovações em 1 avaliada aceitas")
```

# Verificações da rodada de 14/12/2026

Base `726144744a6c1601268cdd12cb0082fbaba2d80f`, em clone limpo. DQX, jobs e medidas no workspace foram consultados pelos registros versionados do projeto. Os testes abaixo são locais.

| Comando | Resultado |
|---|---|
| `python3 -B noturno/noturno.py checar` | 49 verificações aprovadas |
| `python3 -B governanca/regressao_ensaios.py rodar` | 15 arquivos com desfechos esperados e 124 cenários registrados. Três arquivos históricos têm estado obsoleto no manifesto. |
| `python3 -B governanca/fabrica.py testar` | 22 aprovados |
| `python3 -B governanca/fabrica.py status --todas` | Crédito e sinistros `PRONTO`. Ensaio de novembro `ARQUIVADA`. |
| `python3 -B governanca/antes_depois.py checar --dominio piloto_credito` | 9 dimensões medidas, saída 0 |
| `python3 -B governanca/antes_depois.py checar --dominio piloto_sinistros` | Uma dimensão medida e oito fora do plano, saída 0 |

## Contraprovas

- Fábrica. Pasta sem checklist retorna `INICIAR`. Checklist só com título retorna `PRONTO`, 0 feitas e 0 abertas.
- Fábrica. Uma tarefa G0 ainda aberta com o resultado textual “aguardando escolha do dono” retorna `PRONTO` e registra a tarefa de lado.
- E9 de qualidade. O catálogo vazio e a falta de prova de execução retornam 1. O mesmo identificador da regra, com base e versão diferentes e zero linhas avaliadas, retorna 0 e registra uma dimensão medida.

Para repetir, salve o bloco Python num arquivo temporário e rode com `python3 -B` a partir da raiz. As asserções registram o comportamento observado no commit avaliado.

```python
import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch

raiz = Path.cwd()
sys.path.insert(0, str(raiz / "governanca"))
import antes_depois


def status(pasta):
    r = subprocess.run([sys.executable, "-B", "governanca/fabrica.py", "status",
                        "--pasta", str(pasta), "--json"], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


with tempfile.TemporaryDirectory() as tmp:
    pasta = Path(tmp)
    assert status(pasta)["estado"] == "INICIAR"
    tarefas = pasta / "TAREFAS.md"
    tarefas.write_text("# Tarefas\n", encoding="utf-8")
    vazio = status(pasta)
    assert vazio["estado"] == "PRONTO" and vazio["feitas"] == vazio["abertas"] == 0
    print("P54, checklist vazio:", vazio["estado"], vazio["feitas"], vazio["abertas"])
    tarefas.write_text("- [ ] **T0.0 · G0** Escolher a base.\n  - Verificação: D-000 registrada.\n"
                        "  - Resultado: aguardando escolha do dono.\n", encoding="utf-8")
    espera = status(pasta)
    assert espera["estado"] == "PRONTO" and espera["abertas"] == 1
    print("P54, G0 aguardando dono anotado no Resultado:", espera["estado"], espera["abertas"], espera["de_lado"])


def checar_e9(pasta):
    destino = {"specs": pasta, "codigo": pasta, "titulo": "Ensaio"}
    with patch.dict(antes_depois.DOMINIOS, {"ensaio": destino}, clear=True), contextlib.redirect_stdout(io.StringIO()) as log:
        antes_depois.cmd_gerar(["--dominio", "ensaio"])
        try:
            antes_depois.cmd_checar(["--dominio", "ensaio"])
        except SystemExit as fim:
            return fim.code, [linha for linha in log.getvalue().splitlines() if "dimensões medidas" in linha]


with tempfile.TemporaryDirectory(dir=raiz.parent) as tmp:
    pasta = Path(tmp)
    with patch.object(antes_depois, "RAIZ", pasta):
        import shutil
        (pasta / "governanca").mkdir()
        modelo = json.loads((raiz / "specs/piloto_sinistros/plano.json").read_text())
        (pasta / "plano.json").write_text(json.dumps(modelo))
        for arquivo in ("descoberta.json", "linhagem.json"):
            shutil.copyfile(raiz / "specs/piloto_sinistros" / arquivo, pasta / arquivo)
        (pasta / "regras").mkdir()
        (pasta / "regras/origem_e.yml").write_text("regras: []\n")
        rc, linhas = checar_e9(pasta)
        assert rc == 1
        print("E9, catálogo vazio:", rc, "|", linhas[0])
        (pasta / "regras/origem_e.yml").write_text("regras:\n  - regra_id: teste\n    tipo: erro\n"
                                                  "    versoes:\n      - versao: 2\n        status: aprovada\n")
        assert checar_e9(pasta)[0] == 1
        (pasta / "qualidade_conferencia.json").write_text(json.dumps({
            "executado_em": "2026-12-14T00:00:00Z",
            "regras": [{"base": "origem_f", "regra": "teste", "versao": "1", "avaliadas": 0, "reprovadas": 0}],
        }))
        rc, linhas = checar_e9(pasta)
        assert rc == 0 and "1 de 9" in linhas[0]
        print("E9, mesmo ID registrado em outra base e versão, zero avaliadas:", rc, "|", linhas[0])
```

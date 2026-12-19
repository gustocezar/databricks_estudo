"""Entrega zipada: abre o .zip com relatórios do Power BI numa pasta própria, fora do Git, para o lote e a leitura seguirem
como se a pessoa tivesse apontado a pasta. O conteúdo do zip é dado de fora: nada é executado.

O zip é recusado inteiro, com o motivo, quando está corrompido, tem senha, traz caminho que sairia da pasta, tem arquivos demais
ou não cabe no disco. Atalho (link simbólico) e lixo do sistema ficam de fora. O .pbix e o .pbit também são zip por dentro, mas
quem os lê é o `leitor.py`; aqui só entra o que termina em .zip.

    python3 powerbi_migracao/pacote.py testar     # sem rede
"""
from __future__ import annotations

import hashlib
import pathlib
import re
import shutil
import stat
import sys
import tempfile
import zipfile

MAX_ARQUIVOS = 20_000
FOLGA_DISCO = 1 << 30          # sobra mínima no disco depois de abrir
LIXO = {"__MACOSX", ".DS_Store", "Thumbs.db", "desktop.ini"}


class Recusado(ValueError):
    """O zip não foi aberto; a mensagem diz o porquê, sem conteúdo do arquivo."""


def eh(p) -> bool:
    return pathlib.Path(p).suffix.lower() == ".zip"


def _destino(nome: str) -> tuple[str, ...]:
    """Partes do caminho dentro da pasta, ou Recusado se ele sairia dela (barra do Windows também conta)."""
    partes = nome.replace("\\", "/").split("/")
    if nome.startswith(("/", "\\")) or ".." in partes or any(":" in x for x in partes):
        raise Recusado("o .zip traz um caminho que sairia da pasta, e por segurança não foi aberto")
    return tuple(x for x in partes if x not in ("", "."))


def _itens(z: zipfile.ZipFile, livre: int) -> list[tuple[zipfile.ZipInfo, tuple[str, ...]]]:
    """Confere tudo antes de gravar o primeiro arquivo."""
    infos = [i for i in z.infolist() if not i.is_dir()]
    if len(infos) > MAX_ARQUIVOS:
        raise Recusado(f"o .zip tem arquivos demais ({len(infos)}); mande só os relatórios")
    if any(i.flag_bits & 0x1 for i in infos):
        raise Recusado("o .zip tem senha: abra com a senha e aponte a pasta")
    out = [(i, _destino(i.filename)) for i in infos]
    out = [(i, p) for i, p in out if p and not LIXO & set(p) and not stat.S_ISLNK(i.external_attr >> 16)]
    if sum(i.file_size for i, _ in out) + FOLGA_DISCO > livre:
        raise Recusado("o conteúdo do .zip não cabe no disco desta máquina")
    return out


def abrir(origem, base: pathlib.Path | None = None) -> pathlib.Path:
    """Pasta com o conteúdo do .zip, em specs/.local/powerbi/_pacotes/. O mesmo arquivo não é aberto duas vezes."""
    if base is None:
        import migrar as M
        base = M.SAIDA / "_pacotes"
    p = pathlib.Path(origem).expanduser()
    s = p.stat()
    marca = hashlib.sha256(f"{p.resolve()}|{s.st_size}|{s.st_mtime_ns}".encode()).hexdigest()[:10]
    destino = base / f"{re.sub(r'[^A-Za-z0-9_-]+', '_', p.stem)[:40]}_{marca}"
    if destino.is_dir():
        return destino
    base.mkdir(parents=True, exist_ok=True)
    tmp = pathlib.Path(tempfile.mkdtemp(prefix=".abrindo_", dir=base))
    try:
        with zipfile.ZipFile(p) as z:
            for info, partes in _itens(z, shutil.disk_usage(base).free):
                alvo = tmp.joinpath(*partes)
                alvo.parent.mkdir(parents=True, exist_ok=True)
                with z.open(info) as de, open(alvo, "wb") as para:
                    shutil.copyfileobj(de, para, 1 << 20)
        tmp.rename(destino)               # só aparece inteiro: zip interrompido não deixa pasta pela metade
    except (zipfile.BadZipFile, EOFError, NotImplementedError, RuntimeError) as e:
        raise Recusado("o .zip está corrompido ou usa uma compactação que não abro; descompacte e aponte a pasta") from e
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return destino


def testes(ok) -> None:
    import io
    import json

    import assessment as A
    import leitor
    import lote
    import migrar as M
    import testes as T

    def zipar(caminho, itens):
        with zipfile.ZipFile(caminho, "w", zipfile.ZIP_DEFLATED) as z:
            for n, b in itens.items():
                z.writestr(n, b)
        return caminho

    def recusa(f, trecho):
        try:
            f()
        except (Recusado, leitor.Erro) as e:
            return trecho in str(e)
        return False

    lay = T.layout(T.visuais_teste())
    vendas, outro = T.arquivo(lay, T.tmsl()), T.arquivo(lay, T.tmsl({"Nova": "SUM(Vendas[qtd])"}))
    with tempfile.TemporaryDirectory() as t:
        raiz = pathlib.Path(t)
        base = raiz / "abertos"
        salvo = (M.SAIDA, M.RAIZ)
        M.SAIDA, M.RAIZ = raiz / "saida", raiz
        try:
            ent = raiz / "entrega"
            ent.mkdir()
            um = zipar(ent / "um.zip", {"pasta/Vendas.pbit": vendas, "__MACOSX/pasta/._Vendas.pbit": b"x"})
            p = abrir(um, base)
            ok("zip: abre, mantém as pastas e deixa o lixo do sistema de fora", [x.relative_to(p).as_posix() for x in p.rglob("*") if x.is_file()] == ["pasta/Vendas.pbit"])
            ok("zip: o mesmo arquivo não é aberto de novo", abrir(um, base) == p and len(list(base.iterdir())) == 1)
            for nome in ("../fora.pbit", "a/../../fora.pbit", "/abs.pbit", "..\\fora.pbit", "C:\\fora.pbit"):
                ruim = zipar(raiz / "ruim.zip", {"bom.pbit": vendas, nome: b"x"})
                ok(f"zip: caminho que sairia da pasta é recusado ({nome})", recusa(lambda r=ruim: abrir(r, base), "sairia da pasta") and len(list(base.iterdir())) == 1)
            atalho = zipfile.ZipInfo("atalho.pbit")
            atalho.external_attr = (stat.S_IFLNK | 0o777) << 16
            with zipfile.ZipFile(raiz / "link.zip", "w") as z:
                z.writestr(atalho, "/etc/hosts")
            ok("zip: atalho fica de fora", not any(abrir(raiz / "link.zip", base).iterdir()))
            (raiz / "corte.zip").write_bytes(um.read_bytes()[:200])
            antes = len(list(base.iterdir()))
            ok("zip: corrompido é recusado e não deixa pasta pela metade", recusa(lambda: abrir(raiz / "corte.zip", base), "corrompido") and len(list(base.iterdir())) == antes)
            b = bytearray(um.read_bytes())          # liga o bit de senha no diretório central e no cabeçalho local
            for sig, pos in ((b"PK\x01\x02", 8), (b"PK\x03\x04", 6)):
                i = b.find(sig)
                while i >= 0:
                    b[i + pos] |= 1
                    i = b.find(sig, i + 4)
            (raiz / "senha.zip").write_bytes(b)
            ok("zip: com senha é recusado, dizendo o que fazer", recusa(lambda: abrir(raiz / "senha.zip", base), "tem senha"))
            with zipfile.ZipFile(um) as z:
                ok("zip: o que não cabe no disco é recusado antes de gravar", recusa(lambda: _itens(z, FOLGA_DISCO), "não cabe"))

            inv = leitor.ler(str(um))
            ok("zip com um relatório: a leitura abre direto", len(inv["relatorio"]["paginas"]) > 0 and inv["nome"] == "Vendas")
            dois = zipar(raiz / "dois.zip", {"Vendas.pbit": vendas, "Clientes.pbit": vendas})
            ok("zip com dois relatórios: a leitura manda usar o lote", recusa(lambda: leitor.ler(str(dois)), "lote"))
            ok("zip sem relatório: a leitura diz", recusa(lambda: leitor.ler(str(zipar(raiz / "vazio.zip", {"leia.txt": b"x"}))), "não tem relatório"))

            dentro = io.BytesIO()
            zipar(dentro, {"Clientes.pbit": vendas})
            zipar(ent / "caixa.zip", {"interno.zip": dentro.getvalue()})
            (ent / "quebrado.zip").write_bytes(b"nao e zip")
            (ent / "outro.7z").write_bytes(b"x")
            ach, fora = lote.descobrir(ent)
            ok("lote: acha o relatório dentro do zip e do zip dentro do zip", sorted(lote.rotulo(a, ent) for a in ach) == ["caixa.zip/interno.zip/Clientes.pbit", "um.zip/pasta/Vendas.pbit"])
            ok("lote: zip que não abre e .7z aparecem com o motivo", {f["arquivo"] for f in fora} == {"quebrado.zip", "outro.7z"} and all(f["motivo"] for f in fora))
            with A.contextlib_silencio():
                r = lote.rodar(str(ent), "z")
            lj = json.loads((M.SAIDA / "lote_z" / "lote.json").read_text(encoding="utf-8"))
            ok("lote: a pasta com zips migra, e a fonte mostra o zip", r == 0 and {x["fonte"] for x in lj["relatorios"]} == {"caixa.zip/interno.zip/Clientes.pbit", "um.zip/pasta/Vendas.pbit"})
            with A.contextlib_silencio():
                r = lote.rodar(str(dois), "d")
            ok("lote: aceita o próprio .zip no lugar da pasta", r == 0 and len(json.loads((M.SAIDA / "lote_d" / "lote.json").read_text(encoding="utf-8"))["relatorios"]) == 2)
            ok("lote: o .zip que não abre para com o motivo, sem erro cru", recusa_sair(lambda: lote.rodar(str(ent / "quebrado.zip"), "q"), "corrompido"))
            mesma = raiz / "mesma"
            mesma.mkdir()
            (mesma / "Vendas.pbit").write_bytes(outro)
            zipar(mesma / "entrega.zip", {"Vendas (1).pbit": vendas})
            with A.contextlib_silencio():
                r = lote.rodar(str(mesma), "m")
            ok("lote: versão no zip diferente da solta para no dono", r == 1 and json.loads((M.SAIDA / "lote_m" / "lote.json").read_text(encoding="utf-8"))["relatorios"][0]["diferencas"])
        finally:
            M.SAIDA, M.RAIZ = salvo


def recusa_sair(f, trecho) -> bool:
    try:
        f()
    except SystemExit as e:
        return trecho in str(e)
    return False


def testar() -> int:
    casos = []
    testes(lambda n, c: casos.append(bool(c)) or print(("ok    " if c else "FALHA ") + n))
    print(f"{sum(casos)}/{len(casos)}")
    return 0 if casos and all(casos) else 1


if __name__ == "__main__":
    sys.modules["pacote"] = sys.modules["__main__"]
    sys.exit(testar() if sys.argv[1:] == ["testar"] else (print("uso: pacote.py testar (o comando é `migrar.py lote <pasta ou .zip> --nome <lote>`)") or 2))

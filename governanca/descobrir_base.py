"""Descoberta guiada pelos dados: grão, chave e ótica financeira de cada base de origem (só leitura).

O framework não presume o desenho de uma base: ele lê os dados e propõe, com a evidência ao lado, o grão (o que é uma
linha), a chave primária e como cada valor monetário se comporta. O que os dados não decidem sozinhos vira pergunta
para o dono, no G3 (SPEC § 13).

O que ele faz, por tabela:
  1. colunas, tipos e tags de dado pessoal (information_schema);
  2. um agregado só: linhas, nulos e distintos de cada coluna; mínimo, máximo, negativos, zeros e centavos quebrados dos
     números; mínimo, máximo e datas futuras das datas;
  3. chave: testa colunas e combinações candidatas (ids, datas, tipo do evento) com count(DISTINCT ...) exato e propõe
     a menor combinação única; se nenhuma for única, mostra quantas linhas repetem em cada uma;
  4. ótica financeira: colunas monetárias (tipo, sinal, centavos), DOUBLE usado para dinheiro, coluna de moeda, saldo
     semiaditivo (não se soma entre datas), identidades entre valores (total = parcela + multa + juros) e datas
     incoerentes (emissão depois do vencimento, datas no futuro);
  5. domínio das colunas de baixa cardinalidade (até 30 valores), para as regras de qualidade;
  6. como a base foi criada: descrição da tabela e das colunas, tags, chaves declaradas no Unity Catalog, definição
     (se for view), quem escreve e quem lê (system.access.table_lineage) e de que coluna de origem veio cada coluna
     (system.access.column_lineage);
  7. relações entre as bases da mesma rodada: FK declarada ou coluna com o nome da chave de outra base, testadas por
     SQL, pela tupla inteira quando a FK é composta: valores órfãos e o máximo de linhas pelo mesmo valor em cada lado,
     que dá a cardinalidade exata (1:1, N:1, 1:N ou N:N; nunca pela média). Sem nenhum valor comparável (a chave vem
     vazia na origem), a cardinalidade fica indeterminada e vira pergunta na G3 (reavaliação de 03/12, N39).

Confiança: cada achado sai com um selo. [SQL] contado agora; [UC] declarado no Unity Catalog; [linhagem] registrado
pelas tabelas de sistema; [hipótese] inferido de nome ou descrição, que só vale com o dono; [Genie conferida] resposta
da Genie cujo SQL foi rodado de novo e bateu (SPEC § 13). Número nunca sai de hipótese.

Segurança, para empresa com segurança forte: o script só devolve AGREGADOS e METADADOS. Nenhuma linha crua sai do
Databricks. Coluna com tag `dado_pessoal`, ou com nome de dado pessoal (CPF, nome, e-mail, telefone, endereço,
nascimento...), não tem domínio nem faixa no relatório. Com `--sem-faixas`, nem mínimo e máximo de número e data saem.
Por isso o resultado pode ir para a LLM do agente que roda o framework; a Genie, quando é ela o motor, lê dentro do
Databricks (SPEC § 13, D-005). O relatório passa pelos apelidos (governanca/apelidos.py): nome real não entra no Git.

Conferência pela Genie (N28, `--genie <espaco_id>`; C29 opção A: o espaço `descoberta` de governanca/genie.py, com a
bronze e o cadastro, fora do grupo da C01): depois da descoberta, o script monta perguntas exploratórias a partir dos
achados (valores negativos, combinações de status, identidades entre valores que não fecham), cada uma com um SQL de
referência só de agregado. Pergunta à Genie como o `genie.py avaliar` faz, roda de novo o SQL que ela gerou (com teto
de linhas), compara o resultado inteiro com o de referência (`comparar_linhas` do genie.py) e guarda só o agregado de
referência com o selo [Genie conferida]. O que não bate vira pergunta ao dono, listada como descartada, sem as linhas
que a Genie devolveu nem o texto da resposta dela. Gasta cota da Genie e do warehouse: uma mensagem e duas consultas
por pergunta, no máximo MAX_PERGUNTAS_GENIE.

Uso:
  python3 governanca/descobrir_base.py descobrir <catalogo.schema.tabela>... --saida <pasta> [--sem-faixas] [--genie <espaco_id>]
  python3 governanca/descobrir_base.py testar
"""
import datetime
import itertools
from collections import Counter
import json
import pathlib
import re
import sys

AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import apelidos  # noqa: E402

PESSOAL = re.compile(r"(cpf|cnpj|^rg$|_rg$|rg_|nome|e_?mail|telefone|celular|fone|endereco|logradouro|cep|bairro|"
                     r"nascimento|documento|passaporte|^ip_|_ip$|conta_corrente|agencia)", re.I)
MONETARIA = re.compile(r"(valor|vlr|^vl_|saldo|preco|premio|juros|multa|desconto|total|montante|amount|pago|tarifa|"
                       r"encargo|comissao|custo|receita|despesa|credito|debito|renda|salario)", re.I)
NAO_MONETARIA = re.compile(r"(pct|percent|perc|aliquota|idade|qtd|quantidade|dias|numero|_id$|_sk$|taxa_juros)", re.I)
# piloto C08 (06/12): data guardada como texto, contagem que não pode ser negativa e data que é futura por natureza
DATA_NOME = re.compile(r"(^data_|^dt_|_data$|^data$)", re.I)
CONTAGEM = re.compile(r"(dias|qtd|quantidade|prazo|idade|meses|^numero_parcela$|parcelas)", re.I)
FUTURO_OK = re.compile(r"(vencimento|validade|fim|termino|previs|prox|expira)", re.I)
FORMATOS_DATA = {"yyyy-MM-dd": "^[0-9]{4}-[0-9]{2}-[0-9]{2}", "dd/MM/yyyy": "^[0-9]{2}/[0-9]{2}/[0-9]{4}",
                 "yyyyMMdd": "^[0-9]{8}$"}
SALDO = re.compile(r"(saldo|pendente|aberto|exposicao|devedor|balance)", re.I)
# CPF e CNPJ entram como candidatos: num cadastro, o documento costuma ser a chave. O teste é só count(DISTINCT), nenhum
# valor sai do Databricks
CHAVE = re.compile(r"(_id$|^id_|_sk$|_key$|^codigo|^cod_|_cod$|numero|^num_|^nr_|chave|parcela$|^id$|cpf|cnpj)", re.I)
TIPO_EVENTO = re.compile(r"(tipo|evento|status|situacao|operacao|movimento)", re.I)
MOEDA = re.compile(r"(moeda|currency|cod_moeda)", re.I)
MAX_DOMINIO = 30
JANELA_LINHAGEM = 90                   # dias de linhagem lidos
MAX_COMBINACOES = 12
TOLERANCIA = 0.01
FOLGA_DUPLICATA = 0.05                 # a combinação entra no teste mesmo com até 5% de linhas repetidas (base com duplicata)
ERRO_APROX = 0.05                      # approx_count_distinct erra até ~5%: a coluna única pode ser contada abaixo do total (N27)
NULOS_CHAVE = 0.01                     # a coluna com até 1% de nulos continua candidata: na bronze, a chave suja é a regra (N27)
MAX_PERGUNTAS_GENIE = 12               # N28: perguntas à Genie por rodada (cada uma: 1 mensagem e 2 consultas)
MAX_PARES_STATUS = 2                   # N28: combinações de status por tabela
TETO_LINHAS_GENIE = 1000               # N28: o SQL da Genie roda de novo com este teto; passou dele, não é agregado
SELO_GENIE = "[Genie conferida]"


def eh_data(tipo):
    return tipo.upper().startswith(("DATE", "TIMESTAMP"))


def eh_numero(tipo):
    return tipo.upper().startswith(("DECIMAL", "DOUBLE", "FLOAT", "INT", "BIGINT", "SMALLINT", "TINYINT", "LONG"))


def eh_monetaria(nome, tipo):
    return eh_numero(tipo) and bool(MONETARIA.search(nome)) and not NAO_MONETARIA.search(nome)


def eh_pessoal(nome, tags=()):
    return "dado_pessoal" in tags or bool(PESSOAL.search(nome))


def candidatas_chave(cols, total, distintos, nao_nulos):
    """Colunas que podem compor a chave: ids e números, datas e o tipo do evento; com até NULOS_CHAVE de nulos (a linha
    sem chave vira pergunta ao dono, não tira a coluna do teste)."""
    saida = []
    for c in cols:
        if nao_nulos.get(c["nome"], 0) < total * (1 - NULOS_CHAVE) or eh_monetaria(c["nome"], c["tipo"]):   # valor nunca é chave
            continue
        if CHAVE.search(c["nome"]) or eh_data(c["tipo"]) or (TIPO_EVENTO.search(c["nome"]) and distintos.get(c["nome"], 0) <= MAX_DOMINIO):
            saida.append(c["nome"])
    return saida


def combinacoes(cands, distintos, total, datas=(), max_k=3, limite=MAX_COMBINACOES):
    """Combinações de 1 a max_k colunas que PODEM ser únicas (o produto dos distintos chega ao total de linhas), da menor
    para a maior. No mesmo tamanho vêm primeiro as sem dado pessoal, depois as com data (o grão no tempo) e, por fim, as
    de mais distintos (mais perto de única)."""
    saida = []
    for k in range(1, max_k + 1):
        grupo = []
        for comb in itertools.combinations(cands, k):
            prod = 1
            for c in comb:
                prod *= max(int(distintos.get(c, 0)), 1)
            if prod >= total * (1 - FOLGA_DUPLICATA - ERRO_APROX):   # duplicata e erro da contagem aproximada
                grupo.append((comb, prod))
        grupo.sort(key=lambda x: (any(PESSOAL.search(c) for c in x[0]), not any(c in datas for c in x[0]), -min(x[1], 10 ** 18)))
        saida += [c for c, _ in grupo]
    return saida[:limite]


def refinar(quase, cands, testadas, limite=MAX_COMBINACOES):
    """A quase-chave mais uma candidata, sem repetir o que já foi testado; tipo do evento e datas primeiro."""
    saida = []
    for c in sorted((c for c in cands if c not in quase), key=lambda c: (not TIPO_EVENTO.search(c), not re.search("data|dt_", c))):
        comb = tuple(quase) + (c,)
        if comb not in testadas and len(saida) < limite:
            saida.append(comb)
    return saida


def identidades(monetarias):
    """(total, partes) a testar: uma coluna de total ou saldo contra somas de 2 ou 3 outras monetárias."""
    alvos = [m for m in monetarias if re.search(r"(total|saldo|pendente|liquido|bruto)", m, re.I)]
    saida = []
    for alvo in alvos:
        outras = [m for m in monetarias if m != alvo and not re.search(r"(total|saldo)", m, re.I)]
        for k in (2, 3):
            saida += [(alvo, comb) for comb in itertools.combinations(outras, k)]
    return saida[:20]


def enxugar_identidades(ident):
    """Tira a identidade com menos partes quando outra do mesmo total, com essas partes e mais alguma, fecha melhor
    (saldo = principal + juros em 75% some quando saldo = principal + juros + multa vale em 99,7%; piloto C08)."""
    return [x for x in ident if not any(y is not x and y["total"] == x["total"] and set(x["partes"]) < set(y["partes"])
                                        and y["fora"] < x["fora"] for y in ident)]


def quase_chave(testes):
    """A combinação mais perto de única: a de menos linhas repetidas, e a menor entre as empatadas."""
    if not testes:
        return None
    return min(testes, key=lambda t: (t["repetidas"], len(t["colunas"])))


def texto_grao(chave, tipos, quase=None):
    if not chave and quase:
        return (f"nenhuma combinação é única; a mais perto é ({', '.join(quase['colunas'])}), com {quase['repetidas']} linhas "
                f"repetidas: se a repetição for duplicata, esse é o grão ({texto_grao(quase['colunas'], tipos)})")
    if not chave:
        return "nenhuma combinação testada é única: o grão precisa de decisão (ou a base tem duplicata)"
    datas = [c for c in chave if eh_data(tipos.get(c, ""))]
    outras = [c for c in chave if c not in datas]
    if datas and outras:
        return (f"uma linha por {', '.join(outras)} em cada {', '.join(datas)}: histórico (foto diária ou evento); "
                "os saldos se somam só dentro de um mesmo dia")
    if datas:
        return f"uma linha por {', '.join(datas)}: série no tempo"
    return f"uma linha por {', '.join(chave)}: cadastro ou fato sem data na chave"


def perguntas(res):
    """Perguntas para o dono (G3), geradas pelo que os dados não decidem sozinhos."""
    q = []
    if not res["chave"] and res.get("quase_chave"):
        qc = res["quase_chave"]
        q.append(f"Nenhuma combinação é única. ({', '.join(qc['colunas'])}) repete em {qc['repetidas']} linhas: é duplicata "
                 "(a silver descarta e vira regra de unicidade) ou são eventos legítimos (e falta uma coluna na chave)?")
    elif not res["chave"]:
        q.append("Nenhuma combinação testada é única. Qual é a chave do negócio, e as linhas repetidas são duplicata ou "
                 "eventos legítimos?")
    else:
        q.append(f"A chave proposta é ({', '.join(res['chave'])}). Ela representa o negócio, ou é coincidência dos dados?")
    for c in res.get("colunas") or []:
        if c["coluna"] in res.get("moeda", []) and len(c.get("dominio") or []) > 1:
            vals = ", ".join(f"{v} ({q})" for v, q in c["dominio"][:5])
            q.append(f"`{c['coluna']}` tem {len(c['dominio'])} valores ({vals}): converte para uma moeda só na silver, "
                     "separa por moeda, ou a outra moeda é erro?")
        if (CHAVE.search(c["coluna"]) and (c.get("nulos_pct") or 0) > 0 and c["coluna"] not in (res.get("nulos_chave") or {})
                and c["coluna"] not in (res.get("chave") or [])):
            q.append(f"`{c['coluna']}` (identificador) tem {c['nulos_pct']}% de nulos: a linha sem ele é aceita, vai para "
                     "a quarentena, ou é preenchida por outra fonte?")
    for x in res.get("incoerencias") or []:
        if "guardada como texto" in x["regra"]:
            q.append(f"{x['regra']}. Qual formato vale? A silver converte para DATE e manda o que não converte para a "
                     "quarentena?")
        elif "negativo" in x["regra"]:
            q.append(f"{x['regra']}: {x['linhas']} linhas. É erro da origem (quarentena) ou tem significado?")
    for col, nulos in (res.get("nulos_chave") or {}).items():
        q.append(f"`{col}`, da chave, tem {nulos} linha(s) nula(s): a linha sem chave vai para a quarentena, ou a chave é outra?")
    for m in res["monetarias"]:
        if m["negativos"]:
            q.append(f"`{m['coluna']}` tem {m['negativos']} valores negativos: é estorno, ajuste ou erro? Qual a convenção de sinal?")
        if m["tipo"].upper().startswith(("DOUBLE", "FLOAT")):
            q.append(f"`{m['coluna']}` é {m['tipo']}: pode virar DECIMAL(18,2) na silver, para não perder centavos?")
    if res["monetarias"] and not res["moeda"]:
        q.append("Não há coluna de moeda. Todos os valores estão em reais?")
    for i in res["identidades"]:
        if 0 < i["fora"] <= res["linhas"] * 0.5:
            q.append(f"`{i['total']}` = {' + '.join(i['partes'])} vale em {100 - i['pct_fora']:.2f}% das linhas. As outras "
                     f"{i['fora']} são erro ou outra regra?")
    if res["saldos"]:
        q.append(f"{', '.join(res['saldos'])} são saldo (posição): confirma que não se somam entre datas?")
    pk = (res.get("metadados") or {}).get("pk") or []
    if pk and res["chave"] and set(pk) != set(res["chave"]):
        q.append(f"O Unity Catalog declara a chave ({', '.join(pk)}), mas os dados apontam ({', '.join(res['chave'])}). Qual vale?")
    return q


def tabelas_citadas(definicao):
    """Tabelas citadas em FROM e JOIN de uma definição de view (para entender de onde a base vem)."""
    nomes = re.findall(r"(?:FROM|JOIN)\s+(`?[A-Za-z0-9_]+`?\.`?[A-Za-z0-9_]+`?(?:\.`?[A-Za-z0-9_]+`?)?)", definicao or "", re.I)
    return sorted({n.replace("`", "") for n in nomes})


def candidatos_relacao(resultados):
    """(origem, colunas, destino, colunas de destino, motivo) entre as bases da mesma rodada: a FK declarada no Unity
    Catalog, inteira (uma FK composta vira uma relação só, testada pela tupla, nunca coluna a coluna), e as colunas com o
    nome da chave de outra base (a chave achada nos dados ou a declarada, de uma coluna ou composta)."""
    saida, vistos = [], set()
    nomes = {r["tabela"] for r in resultados}
    for a in resultados:
        grupos = {}
        for fk in a["metadados"].get("fks", []):
            if fk["tabela_ref"] in nomes:
                g = grupos.setdefault((fk.get("restricao") or fk["coluna"], fk["tabela_ref"]), ([], []))
                g[0].append(fk["coluna"])
                g[1].append(fk["coluna_ref"])
        for (_, ref), (ca, cb) in grupos.items():
            k = (a["tabela"], tuple(ca), ref, tuple(cb))
            if k not in vistos:
                vistos.add(k)
                saida.append(k + ("FK declarada",))
        cols_a = {c["coluna"] for c in a["colunas"]}
        for b in resultados:
            if b is a:
                continue
            qc = b.get("quase_chave") or {}
            quase = (tuple(qc.get("colunas") or []) if not b["chave"] and qc.get("repetidas", 0) <= FOLGA_DUPLICATA * (b.get("linhas") or 0)
                     else ())
            for pk_b, motivo in ((tuple(b["chave"]), "mesmo nome da chave da outra base"),
                                 (tuple(b["metadados"].get("pk") or []), "mesmo nome da chave da outra base"),
                                 (quase, "mesmo nome da quase-chave da outra base (o destino tem duplicata)")):
                if not pk_b or not set(pk_b) <= cols_a:
                    continue
                k = (a["tabela"], pk_b, b["tabela"], pk_b)
                if k not in vistos:
                    vistos.add(k)
                    saida.append(k + (motivo,))
    return saida


INDETERMINADA = "indeterminada"   # nenhum valor da origem pôde ser comparado: não há o que contar (L119, N39)


def cardinalidade(max_origem, max_destino):
    """Pela unicidade exata dos dois lados, nunca pela média: 1:1 só quando nenhum valor se repete em lado nenhum (101
    pagamentos de 100 clientes é N:1, não 1:1)."""
    return f"{'N' if (max_origem or 0) > 1 else '1'}:{'N' if (max_destino or 0) > 1 else '1'}"


def cols_txt(cols):
    return cols[0] if len(cols) == 1 else f"({', '.join(cols)})"


def perguntas_relacoes(rel, n_tabelas):
    q = []
    for r in rel:
        if r.get("lido") and not r.get("valores"):
            q.append(f"Nenhum valor de `{cols_txt(r['colunas'])}` em {r['origem']} pôde ser comparado com {r['destino']} "
                     f"({r.get('sem_chave', 0)} linha(s) com a chave vazia), então a cardinalidade ficou indeterminada: a "
                     "chave vem vazia na origem, a carga ainda não a preenche, ou a ligação é por outra coluna?")
        if r.get("lido") and r["orfaos"]:
            q.append(f"{r['pct_orfaos']}% dos valores de `{cols_txt(r['colunas'])}` em {r['origem']} não existem em {r['destino']}: "
                     "é chave órfã (membro 'não identificado' na dimensão, L87) ou erro na origem?")
        if r.get("lido") and (r.get("max_destino") or 0) > 1:
            q.append(f"`{cols_txt(r['colunas_destino'])}` não é única em {r['destino']} (até {r['max_destino']} linhas pelo mesmo "
                     f"valor), então a relação é {r['cardinalidade']}: o destino tem duplicata, ou a ligação precisa de mais uma "
                     "coluna (a data, por exemplo)?")
    if n_tabelas > 1 and not rel:
        q.append("Nenhuma relação apareceu entre as bases (nem FK declarada, nem coluna com o nome da chave da outra). Qual "
                 "coluna liga uma base à outra?")
    return q


def ler(sql, s):
    """Leitura de metadado: falha vira "não lido", nunca "vazio" (L53)."""
    try:
        return sql(s), True
    except RuntimeError:
        return [], False


def metadados(tabela, sql):
    """Como a base foi criada: descrição, tags, chaves declaradas, definição e linhagem (só metadados, nenhum dado)."""
    cat, sch, tab = tabela.split(".")
    m = {"lidos": {}}
    r, m["lidos"]["tabela"] = ler(sql, f"SELECT table_type, comment FROM {cat}.information_schema.tables "
                                        f"WHERE table_schema = '{sch}' AND table_name = '{tab}'")
    m["tipo"], m["descricao"] = (r[0]["table_type"], r[0].get("comment")) if r else (None, None)
    r, m["lidos"]["tags"] = ler(sql, f"SELECT tag_name, tag_value FROM {cat}.information_schema.table_tags "
                                     f"WHERE schema_name = '{sch}' AND table_name = '{tab}'")
    m["tags"] = {x["tag_name"]: x["tag_value"] for x in r}
    r, m["lidos"]["chaves"] = ler(sql, f"""SELECT tc.constraint_type AS tipo, tc.constraint_name AS restricao, k.column_name AS coluna,
  k.ordinal_position AS posicao, k2.table_catalog AS rcat,
  k2.table_schema AS rsch, k2.table_name AS rtab, k2.column_name AS rcol
FROM {cat}.information_schema.table_constraints tc
JOIN {cat}.information_schema.key_column_usage k ON k.constraint_name = tc.constraint_name AND k.constraint_schema = tc.constraint_schema
LEFT JOIN {cat}.information_schema.referential_constraints rc ON rc.constraint_name = tc.constraint_name
  AND rc.constraint_schema = tc.constraint_schema
LEFT JOIN {cat}.information_schema.key_column_usage k2 ON k2.constraint_name = rc.unique_constraint_name
  AND k2.constraint_schema = rc.unique_constraint_schema AND k2.ordinal_position = k.position_in_unique_constraint
WHERE tc.table_schema = '{sch}' AND tc.table_name = '{tab}'
ORDER BY tc.constraint_name, k.ordinal_position""")
    m["pk"] = [x["coluna"] for x in r if x["tipo"] == "PRIMARY KEY"]
    m["fks"] = [{"coluna": x["coluna"], "restricao": x.get("restricao"), "tabela_ref": f"{x['rcat']}.{x['rsch']}.{x['rtab']}",
                 "coluna_ref": x["rcol"]}
                for x in r if x["tipo"] == "FOREIGN KEY" and x.get("rtab")]
    m["definicao_tabelas"] = []
    if m["tipo"] == "VIEW":
        r, m["lidos"]["definicao"] = ler(sql, f"SELECT view_definition FROM {cat}.information_schema.views "
                                              f"WHERE table_schema = '{sch}' AND table_name = '{tab}'")
        m["definicao_tabelas"] = tabelas_citadas(r[0]["view_definition"] if r else "")
    r, m["lidos"]["linhagem_entrada"] = ler(sql, f"""SELECT source_table_full_name AS t, entity_type AS e, count(*) AS n
FROM system.access.table_lineage WHERE target_table_full_name = '{tabela}' AND event_date >= current_date() - {JANELA_LINHAGEM}
GROUP BY ALL ORDER BY n DESC LIMIT 20""")
    m["origens"] = [{"tabela": x["t"], "entidade": x["e"], "eventos": int(x["n"])} for x in r if x["t"]]
    m["escrita_por"] = sorted({x["e"] for x in r if x["e"]})
    r, m["lidos"]["linhagem_saida"] = ler(sql, f"""SELECT target_table_full_name AS t, entity_type AS e, count(*) AS n
FROM system.access.table_lineage WHERE source_table_full_name = '{tabela}' AND event_date >= current_date() - {JANELA_LINHAGEM}
GROUP BY ALL ORDER BY n DESC LIMIT 20""")
    # leitura sem tabela nem entidade (consulta avulsa) não diz quem lê; fica fora (N27, 05/12)
    m["consumidores"] = [{"tabela": x["t"], "entidade": x["e"], "eventos": int(x["n"])} for x in r if x["t"] or x["e"]]
    r, m["lidos"]["linhagem_colunas"] = ler(sql, f"""SELECT target_column_name AS c, source_table_full_name AS t, source_column_name AS sc
FROM system.access.column_lineage WHERE target_table_full_name = '{tabela}' AND event_date >= current_date() - {JANELA_LINHAGEM}
GROUP BY ALL LIMIT 400""")
    m["colunas_origem"] = {}
    for x in r:
        m["colunas_origem"].setdefault(x["c"], []).append(f"{x['t']}.{x['sc']}")
    return m


def sql_relacao(a, ca, b, cb):
    """Uma consulta por relação, pela tupla inteira: cada lado agrupado pela chave (o destino fica único por valor, então
    a junção não multiplica linhas). Linha com parte da chave nula não é órfã: é chave ausente, contada à parte."""
    nn_a = " AND ".join(f"x.`{c}` IS NOT NULL" for c in ca)
    nn_b = " AND ".join(f"`{c}` IS NOT NULL" for c in cb)
    return f"""WITH o AS (SELECT {', '.join(f'x.`{c}` AS k{i}' for i, c in enumerate(ca))}, count(*) AS n FROM {a} x
  WHERE {nn_a} GROUP BY {', '.join(f'x.`{c}`' for c in ca)}),
d AS (SELECT {', '.join(f'`{c}` AS k{i}' for i, c in enumerate(cb))}, count(*) AS n FROM {b}
  WHERE {nn_b} GROUP BY {', '.join(f'`{c}`' for c in cb)})
SELECT count(*) AS valores, count_if(d.n IS NULL) AS orfaos, sum(o.n) AS linhas, max(o.n) AS max_origem,
  (SELECT max(n) FROM d) AS max_destino, (SELECT count(*) FROM {a} x WHERE NOT ({nn_a})) AS sem_chave
FROM o LEFT JOIN d ON {' AND '.join(f'o.k{i} = d.k{i}' for i in range(len(ca)))}"""


def testar_relacoes(resultados, sql):
    """Testa cada relação candidata por SQL: valores, órfãos e a unicidade exata de cada lado (a cardinalidade)."""
    rel = []
    for a, ca, b, cb, motivo in candidatos_relacao(resultados):
        r, ok = ler(sql, sql_relacao(a, ca, b, cb))
        base = {"origem": a, "colunas": list(ca), "coluna": ", ".join(ca), "destino": b, "colunas_destino": list(cb),
                "coluna_destino": ", ".join(cb), "motivo": motivo, "lido": bool(ok and r)}
        if not base["lido"]:
            rel.append(base)
            continue
        x = r[0]
        v, o, linhas = int(x["valores"] or 0), int(x["orfaos"] or 0), int(x["linhas"] or 0)
        mo, md = int(x["max_origem"] or 0), int(x["max_destino"] or 0)
        rel.append(base | {"valores": v, "orfaos": o, "pct_orfaos": round(100 * o / v, 2) if v else None,
                           "linhas_por_valor": round(linhas / v, 2) if v else None, "max_origem": mo, "max_destino": md,
                           "sem_chave": int(x["sem_chave"] or 0), "cardinalidade": cardinalidade(mo, md) if v else INDETERMINADA,
                           "selo": "[UC] [SQL]" if motivo == "FK declarada" else "[SQL]"})
    return rel


def montar_agregado(tabela, cols, faixas):
    exprs = ["count(*) AS n"]
    for i, c in enumerate(cols):
        nome, tipo = f"`{c['nome']}`", c["tipo"].upper()
        exprs += [f"count({nome}) AS nn_{i}", f"approx_count_distinct({nome}) AS d_{i}"]
        pessoal = eh_pessoal(c["nome"], c["tags"])
        if eh_numero(tipo):
            exprs += [f"count_if({nome} < 0) AS neg_{i}", f"count_if({nome} = 0) AS zero_{i}"]
            if faixas and not pessoal:
                exprs += [f"CAST(min({nome}) AS STRING) AS min_{i}", f"CAST(max({nome}) AS STRING) AS max_{i}"]
            if eh_monetaria(c["nome"], tipo):
                exprs += [f"count_if({nome} <> round({nome}, 2)) AS cent_{i}", f"CAST(sum({nome}) AS STRING) AS soma_{i}"]
        if tipo.startswith("STRING") and DATA_NOME.search(c["nome"]):
            exprs += [f"count_if({nome} RLIKE '{rx}') AS fmt{j}_{i}" for j, rx in enumerate(FORMATOS_DATA.values())]
        if eh_data(tipo):
            exprs.append(f"count_if({nome} > current_date()) AS fut_{i}")
            if faixas and not pessoal:            # data de nascimento extrema identifica uma pessoa (N27)
                exprs += [f"CAST(min({nome}) AS STRING) AS min_{i}", f"CAST(max({nome}) AS STRING) AS max_{i}"]
    return f"SELECT {', '.join(exprs)} FROM {tabela}"


def descobrir_tabela(tabela, faixas, sql):
    cat, sch, tab = tabela.split(".")
    meta = metadados(tabela, sql)
    cols = [{"nome": r["column_name"], "tipo": r["data_type"], "tags": [], "descricao": r.get("comment")} for r in sql(
        f"SELECT column_name, data_type, comment FROM {cat}.information_schema.columns WHERE table_schema = '{sch}' "
        f"AND table_name = '{tab}' ORDER BY ordinal_position")]
    if not cols:
        sys.exit(f"{tabela}: sem colunas (a tabela existe e você tem SELECT?)")
    for r in sql(f"SELECT column_name, tag_name FROM {cat}.information_schema.column_tags WHERE schema_name = '{sch}' "
                 f"AND table_name = '{tab}'"):
        for c in cols:
            if c["nome"] == r["column_name"]:
                c["tags"].append(r["tag_name"])
    ag = sql(montar_agregado(tabela, cols, faixas))[0]
    n = int(ag["n"])
    nao_nulos = {c["nome"]: int(ag[f"nn_{i}"]) for i, c in enumerate(cols)}
    distintos = {c["nome"]: int(ag[f"d_{i}"]) for i, c in enumerate(cols)}
    tipos = {c["nome"]: c["tipo"] for c in cols}
    # chave: confirma com count(DISTINCT ...) exato as combinações que podem ser únicas
    combs = combinacoes(candidatas_chave(cols, n, distintos, nao_nulos), distintos, n,
                        datas={c["nome"] for c in cols if eh_data(c["tipo"])})
    testes = []
    if combs and n:
        exprs = ", ".join(f"count(DISTINCT {', '.join(f'`{c}`' for c in comb)}) AS k_{j}" for j, comb in enumerate(combs))
        r = sql(f"SELECT {exprs} FROM {tabela}")[0]
        testes = [{"colunas": list(comb), "distintos": int(r[f"k_{j}"]), "repetidas": n - int(r[f"k_{j}"])} for j, comb in enumerate(combs)]
    # refinamento (N27): nada único, a quase-chave ganha mais uma coluna candidata (o limite de combinações pode ter
    # parado nos pares, e a chave de evento costuma ter 3 colunas: id, data e tipo do evento)
    if testes and not any(t["repetidas"] == 0 for t in testes):
        extras = refinar(quase_chave(testes)["colunas"], candidatas_chave(cols, n, distintos, nao_nulos),
                         {tuple(t["colunas"]) for t in testes})
        if extras:
            exprs = ", ".join(f"count(DISTINCT {', '.join(f'`{c}`' for c in comb)}) AS k_{j}" for j, comb in enumerate(extras))
            r = sql(f"SELECT {exprs} FROM {tabela}")[0]
            testes += [{"colunas": list(comb), "distintos": int(r[f"k_{j}"]), "repetidas": n - int(r[f"k_{j}"])}
                       for j, comb in enumerate(extras)]
    unicas = [t for t in testes if t["repetidas"] == 0]
    chave = min(unicas, key=lambda t: len(t["colunas"]))["colunas"] if unicas else []
    # ótica financeira
    monet = [c for c in cols if eh_monetaria(c["nome"], c["tipo"])]
    monetarias = []
    for c in monet:
        i = cols.index(c)
        monetarias.append({"coluna": c["nome"], "tipo": c["tipo"], "nulos": n - nao_nulos[c["nome"]],
                           "negativos": int(ag.get(f"neg_{i}") or 0), "zeros": int(ag.get(f"zero_{i}") or 0),
                           "centavos_quebrados": int(ag.get(f"cent_{i}") or 0), "soma": ag.get(f"soma_{i}"),
                           "saldo": bool(SALDO.search(c["nome"]))})
    ids = identidades([m["coluna"] for m in monetarias])
    ident = []
    if ids and n:
        exprs = ", ".join(f"count_if(abs(coalesce(`{a}`, 0) - ({' + '.join(f'coalesce(`{p}`, 0)' for p in ps)})) > {TOLERANCIA}) AS i_{j}"
                          for j, (a, ps) in enumerate(ids))
        r = sql(f"SELECT {exprs} FROM {tabela}")[0]
        ident = [{"total": a, "partes": list(ps), "fora": int(r[f"i_{j}"]), "pct_fora": round(100 * int(r[f"i_{j}"]) / n, 2)}
                 for j, (a, ps) in enumerate(ids)]
        ident = sorted([x for x in ident if x["pct_fora"] < 50], key=lambda x: x["fora"])
        ident = enxugar_identidades(ident)[:3]
    datas_cols = [c["nome"] for c in cols if eh_data(c["tipo"])]
    incoerencias = []
    emi = [d for d in datas_cols if re.search(r"emissao|contratacao|inicio", d, re.I)]
    ven = [d for d in datas_cols if re.search(r"vencimento", d, re.I)]
    if emi and ven and n:
        r = sql(f"SELECT count_if(`{emi[0]}` > `{ven[0]}`) AS x FROM {tabela}")[0]
        incoerencias.append({"regra": f"{emi[0]} depois de {ven[0]}", "linhas": int(r["x"])})
    conds = [f"`{emi[0]}` > `{ven[0]}`"] if incoerencias else []   # N60: a mesma linha pode violar várias regras
    for i, c in enumerate(cols):
        if eh_data(c["tipo"]) and int(ag.get(f"fut_{i}") or 0) and not FUTURO_OK.search(c["nome"]):
            conds.append(f"`{c['nome']}` > current_date()")
            incoerencias.append({"regra": f"{c['nome']} no futuro (depois de hoje)", "linhas": int(ag[f"fut_{i}"])})
        if (eh_numero(c["tipo"]) and not eh_monetaria(c["nome"], c["tipo"]) and CONTAGEM.search(c["nome"])
                and int(ag.get(f"neg_{i}") or 0)):
            incoerencias.append({"regra": f"{c['nome']} negativo (contagem ou prazo)", "linhas": int(ag[f"neg_{i}"])})
            conds.append(f"`{c['nome']}` < 0")
        fmts = {f: int(ag.get(f"fmt{j}_{i}") or 0) for j, f in enumerate(FORMATOS_DATA)}
        if any(fmts.values()):
            achados = ", ".join(f"{q} no formato {f}" for f, q in fmts.items() if q)
            sem = nao_nulos[c["nome"]] - sum(fmts.values())
            incoerencias.append({"regra": f"{c['nome']} é data guardada como texto ({c['tipo']}): {achados}"
                                          + (f", {sem} em nenhum formato conhecido" if sem > 0 else ""),
                                 "linhas": nao_nulos[c["nome"]], "formatos": sum(1 for q in fmts.values() if q)})
            conds.append(f"`{c['nome']}` IS NOT NULL")
    # violações (soma por regra) × linhas distintas: duas regras na mesma linha contam 2 violações e 1 linha (N60)
    linhas_inc = (int(sql(f"SELECT count_if({' OR '.join(f'({x})' for x in conds)}) AS x FROM {tabela}")[0]["x"])
                  if conds and n else 0)
    # domínios: só baixa cardinalidade e nunca dado pessoal
    dom_cols = [c for c in cols if 0 < distintos[c["nome"]] <= MAX_DOMINIO and not eh_pessoal(c["nome"], c["tags"])
                and not eh_monetaria(c["nome"], c["tipo"]) and not eh_data(c["tipo"])][:15]
    dominios = {}
    if dom_cols:
        partes = [f"SELECT '{c['nome']}' AS c, CAST(`{c['nome']}` AS STRING) AS v, count(*) AS q FROM {tabela} GROUP BY 2"
                  for c in dom_cols]
        for r in sql(" UNION ALL ".join(partes)):
            dominios.setdefault(r["c"], []).append((r["v"], int(r["q"])))
    colunas = []
    for i, c in enumerate(cols):
        colunas.append({"coluna": c["nome"], "tipo": c["tipo"], "pessoal": eh_pessoal(c["nome"], c["tags"]),
                        "tags": sorted(c["tags"]),   # N61: a marcação de dado pessoal fica na coluna
                        "descricao": c.get("descricao"), "origem": meta["colunas_origem"].get(c["nome"], []),
                        "nulos_pct": round(100 * (n - nao_nulos[c["nome"]]) / n, 2) if n else None,
                        "distintos_aprox": distintos[c["nome"]],
                        "faixa": None if not (ag.get(f"min_{i}") or ag.get(f"max_{i}")) else [ag.get(f"min_{i}"), ag.get(f"max_{i}")],
                        "dominio": sorted(dominios.get(c["nome"], []), key=lambda x: -x[1])})
    qc = None if chave else quase_chave(testes)
    res = {"tabela": tabela, "linhas": n, "colunas": colunas, "chave": chave, "testes_chave": testes, "metadados": meta,
           "quase_chave": qc, "grao": texto_grao(chave, tipos, qc), "monetarias": monetarias, "identidades": ident,
           "moeda": [c["nome"] for c in cols if MOEDA.search(c["nome"])], "saldos": [m["coluna"] for m in monetarias if m["saldo"]],
           "incoerencias": incoerencias, "linhas_com_incoerencia": linhas_inc,
           "nulos_chave": {c: n - nao_nulos[c] for c in (chave or (qc or {}).get("colunas") or []) if nao_nulos[c] < n}}
    res["perguntas"] = perguntas(res)
    return res


def milhar(n):
    return f"{n:,}".replace(",", ".")


def lista_md(itens, vazio="—"):
    return ", ".join(itens) if itens else vazio


def relatorio(resultados, faixas, relacoes=()):
    hoje = datetime.date.today().strftime("%d/%m/%Y")
    md = [f"# Descoberta da base · {hoje}", "",
          "> Gerado por `governanca/descobrir_base.py descobrir` (só leitura e só agregados: nenhuma linha crua, e coluna de",
          "> dado pessoal sem domínio nem faixa). Não edite: rode de novo. As perguntas do fim vão para o dono no G3",
          f"> (SPEC § 13).{'' if faixas else ' Rodado com `--sem-faixas`: sem mínimo e máximo.'}", "",
          "**Selos de confiança:** **[SQL]** contado agora · **[UC]** declarado no Unity Catalog · **[linhagem]** registrado pelas",
          "tabelas de sistema · **[hipótese]** inferido de nome ou descrição, só vale com o dono · **[Genie conferida]** resposta",
          "da Genie cujo SQL foi rodado de novo e bateu. Número nunca sai de hipótese.", ""]
    if relacoes:
        md += ["## Relações entre as bases", "",
               "| Origem · colunas | Destino · colunas | Por quê | Valores | Órfãos | Linhas por valor (média · máx.) | Máx. no destino "
               "| Cardinalidade | Selo |",
               "|---|---|---|---|---|---|---|---|---|"]
        for r in relacoes:
            de = f"`{r['origem']}` · `{cols_txt(r['colunas'])}` | `{r['destino']}` · `{cols_txt(r['colunas_destino'])}`"
            if not r.get("lido"):
                md.append(f"| {de} | {r['motivo']} | não lido | | | | | |")
                continue
            pct = "—" if r["pct_orfaos"] is None else f"{r['pct_orfaos']}%"
            media = "—" if r["linhas_por_valor"] is None else r["linhas_por_valor"]
            md.append(f"| {de} | {r['motivo']} | {milhar(r['valores'])} | {milhar(r['orfaos'])} ({pct}) | "
                      f"{media} · {milhar(r['max_origem'])} | {milhar(r['max_destino'])} | {r['cardinalidade']} | {r['selo']} |")
        md += ["", "A cardinalidade sai da unicidade exata de cada lado (o máximo de linhas pelo mesmo valor), não da média. "
               "Uma FK composta é testada pela tupla inteira. Sem nenhum valor comparável, ela fica indeterminada."]
        md.append("")
        qs = perguntas_relacoes(relacoes, len(resultados))
        if qs:
            md += ["**Perguntas sobre as relações (G3):**", ""] + [f"- {q}" for q in qs] + [""]
    elif len(resultados) > 1:
        md += ["## Relações entre as bases", ""] + [f"- {q}" for q in perguntas_relacoes([], len(resultados))] + [""]
    for r in resultados:
        md += [f"## `{r['tabela']}`", "", f"**Linhas:** {milhar(r['linhas'])} · **Colunas:** {len(r['colunas'])}", "",
               "### Como a base foi criada (metadados e linhagem)", ""]
        meta = r.get("metadados") or {}
        lidos = meta.get("lidos", {})
        fks_txt = [f"{f['coluna']} → {f['tabela_ref']}.{f['coluna_ref']}" for f in meta.get("fks") or []]
        md += [f"- **Descrição** [UC]: {meta.get('descricao') or ('não lida' if not lidos.get('tabela') else 'sem descrição')}",
               f"- **Tipo** [UC]: {meta.get('tipo') or '—'} · **tags**: {lista_md([f'{k}={v}' for k, v in (meta.get('tags') or {}).items()])}",
               f"- **Chave declarada** [UC]: {lista_md(meta.get('pk') or [], 'nenhuma' if lidos.get('chaves') else 'não lida')} · "
               f"**FKs declaradas**: {lista_md(fks_txt, 'nenhuma')}",
               f"- **Escrita por** [linhagem]: {lista_md(meta.get('escrita_por') or [], 'sem registro' if lidos.get('linhagem_entrada') else 'não lida')}",
               f"- **Vem de** [linhagem]: {lista_md([o['tabela'] for o in meta.get('origens') or []], 'sem registro em 90 dias')}"
               + (f" · **definição cita**: {lista_md(meta['definicao_tabelas'])}" if meta.get("definicao_tabelas") else ""),
               f"- **Quem lê** [linhagem]: {lista_md(sorted({c['tabela'] or c['entidade'] for c in meta.get('consumidores') or []} - {None}), 'sem registro em 90 dias')}",
               f"- **Colunas com origem registrada** [linhagem]: {len(meta.get('colunas_origem') or {})} de {len(r['colunas'])}", "",
               "### Grão e chave proposta", "", f"- **Grão** [SQL]: {r['grao']}.",
               f"- **Chave proposta** [SQL]: {'(' + ', '.join(r['chave']) + ')' if r['chave'] else 'nenhuma única entre as testadas'}.", ""]
        if r["testes_chave"]:
            md += ["| Combinação testada | Distintos | Linhas repetidas |", "|---|---|---|"]
            md += [f"| ({', '.join(t['colunas'])}) | {milhar(t['distintos'])} | {milhar(t['repetidas'])} |" for t in r["testes_chave"]]
            md.append("")
        md += ["### Ótica financeira", ""]
        if r["monetarias"]:
            md += ["| Coluna | Tipo | Nulos [SQL] | Negativos [SQL] | Zeros [SQL] | Centavos quebrados [SQL] | Comportamento proposto [hipótese] |",
                   "|---|---|---|---|---|---|---|"]
            for m in r["monetarias"]:
                comp = "saldo (semiaditivo: não somar entre datas)" if m["saldo"] else "fluxo (aditivo)"
                md.append(f"| `{m['coluna']}` | {m['tipo']} | {m['nulos']} | {m['negativos']} | {m['zeros']} | {m['centavos_quebrados']} | {comp} |")
            md.append("")
        else:
            md += ["Nenhuma coluna monetária pelo nome e pelo tipo. Confirme com o dono.", ""]
        alertas = []
        alertas += [f"`{m['coluna']}` é {m['tipo']}: dinheiro pede DECIMAL" for m in r["monetarias"] if m["tipo"].upper().startswith(("DOUBLE", "FLOAT"))]
        if r["monetarias"] and not r["moeda"]:
            alertas.append("não há coluna de moeda: a moeda é implícita")
        alertas += [f"[SQL] identidade `{i['total']}` = {' + '.join(i['partes'])}: vale em {100 - i['pct_fora']:.2f}% das linhas ({i['fora']} fora)" for i in r["identidades"]]
        alertas += [f"{x['regra']}: {x['linhas']} linhas" for x in r["incoerencias"]]
        md += [f"- {a}" for a in alertas] or ["- nenhum alerta financeiro"]
        md += ["", "### Colunas", "",
               "| Coluna | Tipo | Descrição [UC] | Vem de [linhagem] | Nulos [SQL] | Distintos (aprox.) [SQL] | Faixa [SQL] | Domínio [SQL] |",
               "|---|---|---|---|---|---|---|---|"]
        for c in r["colunas"]:
            faixa = "—" if c["pessoal"] or not c["faixa"] else f"{c['faixa'][0]} a {c['faixa'][1]}"
            dom = "dado pessoal: omitido" if c["pessoal"] else (", ".join(f"{v} ({q})" for v, q in c["dominio"][:8]) or "—")
            desc = (c.get("descricao") or "—").replace("|", "/")[:90]
            md.append(f"| `{c['coluna']}` | {c['tipo']} | {desc} | {lista_md(c.get('origem', [])[:2])} | {c['nulos_pct']}% | "
                      f"{c['distintos_aprox']} | {faixa} | {dom} |")
        md += ["", "### Perguntas para o dono (G3)", ""] + [f"{n}. {p}" for n, p in enumerate(r["perguntas"], 1)] + [""]
    return "\n".join(md)


# ------------------------------------------------------------------------------------------------ conferência pela Genie (N28)
def curto(tabela):
    return tabela.split(".")[-1]


def perguntas_genie(resultados, limite=MAX_PERGUNTAS_GENIE):
    """Perguntas exploratórias a partir dos achados, cada uma com o SQL de referência (só agregado, nenhuma coluna de dado
    pessoal): valores negativos (monetários e contagens), combinações de status e identidades que não fecham."""
    saida = []
    for r in resultados:
        t, nome = r["tabela"], curto(r["tabela"])
        pessoais = {c["coluna"] for c in r.get("colunas") or [] if c.get("pessoal")}
        for m in r.get("monetarias") or []:
            if m.get("negativos") and m["coluna"] not in pessoais:
                saida.append({"tipo": "negativos", "tabela": t, "colunas": [m["coluna"]],
                              "pergunta": f"Quantas linhas da tabela {nome} têm {m['coluna']} negativo (menor que zero)?",
                              "sql": f"SELECT count_if(`{m['coluna']}` < 0) AS linhas FROM {t}"})
        for x in r.get("incoerencias") or []:
            mt = re.fullmatch(r"(\w+) negativo \(contagem ou prazo\)", x["regra"])
            if mt and x.get("linhas") and mt.group(1) not in pessoais:
                c = mt.group(1)
                saida.append({"tipo": "negativos", "tabela": t, "colunas": [c],
                              "pergunta": f"Quantas linhas da tabela {nome} têm {c} negativo (menor que zero)?",
                              "sql": f"SELECT count_if(`{c}` < 0) AS linhas FROM {t}"})
        status = [c["coluna"] for c in r.get("colunas") or []
                  if TIPO_EVENTO.search(c["coluna"]) and not c.get("pessoal") and 1 < len(c.get("dominio") or []) <= MAX_DOMINIO]
        for a, b in list(itertools.combinations(status, 2))[:MAX_PARES_STATUS]:
            saida.append({"tipo": "combinacao_status", "tabela": t, "colunas": [a, b],
                          "pergunta": f"Quantas linhas há na tabela {nome} por combinação de {a} e {b}? Inclua os nulos "
                                      "como um grupo.",
                          "sql": f"SELECT `{a}`, `{b}`, count(*) AS linhas FROM {t} GROUP BY `{a}`, `{b}`"})
        for i in r.get("identidades") or []:
            if not i.get("fora") or {i["total"], *i["partes"]} & pessoais:
                continue
            soma = " + ".join(f"coalesce(`{c}`, 0)" for c in i["partes"])
            saida.append({"tipo": "identidade", "tabela": t, "colunas": [i["total"], *i["partes"]],
                          "pergunta": f"Em quantas linhas da tabela {nome} o {i['total']} difere de "
                                      f"{' + '.join(i['partes'])} em mais de {TOLERANCIA:.2f} (em valor absoluto), "
                                      "tratando valor nulo como zero?",
                          "sql": f"SELECT count_if(abs(coalesce(`{i['total']}`, 0) - ({soma})) > {TOLERANCIA}) AS linhas FROM {t}"})
    vistas, unicas = set(), []
    for q in saida:   # a mesma pergunta (contagem negativa que também é monetária) entra uma vez só
        if q["pergunta"] not in vistas:
            vistas.add(q["pergunta"])
            unicas.append(q)
    return unicas[:limite]


def com_teto(sql_genie, teto=TETO_LINHAS_GENIE):
    """O SQL da Genie roda de novo dentro de um teto de linhas: resposta que passa dele não é agregado."""
    return f"SELECT * FROM ({sql_genie.strip().rstrip(';')}) AS resposta_genie LIMIT {teto + 1}"


def conferir_genie(perguntas_g, perguntar, sql, comparar, teto=TETO_LINHAS_GENIE):
    """Para cada pergunta: a referência (nosso SQL), a Genie (perguntar -> (status, sql)), o SQL dela rodado de novo e a
    comparação do resultado inteiro (comparar -> (igual, motivo, nulas)). Guarda só o agregado de referência quando bate;
    quando não bate, só o motivo e a contagem de linhas, nunca o que a Genie devolveu."""
    saida = []
    for q in perguntas_g:
        base = {k: q[k] for k in ("tipo", "tabela", "colunas", "pergunta")}
        esperado = sql(q["sql"])
        try:
            status, sql_g = perguntar(q["pergunta"])
        except RuntimeError as e:
            status, sql_g = f"erro: {str(e)[:120]}", None
        obtido, motivo = [], ""
        if not sql_g:
            motivo = f"a Genie não gerou SQL (status {status})"
        else:
            try:
                obtido = sql(com_teto(sql_g, teto))
            except RuntimeError as e:
                motivo = f"o SQL da Genie falhou ao rodar de novo: {str(e)[:120]}"
        if not motivo and len(obtido) > teto:
            motivo = f"a resposta da Genie passou de {teto} linhas: não é agregado"
        if not motivo:
            igual, motivo, nulas = comparar(esperado, obtido)
            if igual:
                saida.append(base | {"selo": SELO_GENIE, "sql_genie": sql_g, "agregado": esperado,
                                     "linhas_nulas_ignoradas": nulas})
                continue
        saida.append(base | {"selo": "descartada", "motivo": motivo, "sql_genie": sql_g, "linhas_esperadas": len(esperado),
                             "linhas_obtidas": len(obtido),
                             "pergunta_dono": f"A Genie não reproduziu o achado ({motivo}). Qual leitura vale para "
                                              f"\"{q['pergunta']}\", e falta alguma regra de negócio para responder?"})
    return saida


def agregado_txt(linhas, maximo=12):
    partes = [", ".join(f"{k}={v}" for k, v in l.items()) for l in linhas[:maximo]]
    return "; ".join(partes) + (f"; … mais {len(linhas) - maximo} grupo(s)" if len(linhas) > maximo else "")


def relatorio_genie(conferidas, espaco):
    ok = [c for c in conferidas if c["selo"] == SELO_GENIE]
    fora = [c for c in conferidas if c["selo"] != SELO_GENIE]
    md = ["## Conferência pela Genie (N28)", "",
          f"Espaço `{espaco}` (C29, opção A: a bronze e o cadastro, fora do grupo da C01). Cada pergunta tem um SQL de "
          "referência só de agregado; o SQL que a Genie gerou rodou de novo e o resultado inteiro foi comparado com o de "
          f"referência. Bateu: {len(ok)} · descartadas: {len(fora)}. Das descartadas não se guarda o que a Genie devolveu.", ""]
    if ok:
        md += ["| Pergunta | Agregado | Selo |", "|---|---|---|"]
        md += [f"| {c['pergunta']} | {agregado_txt(c['agregado'])} | **{SELO_GENIE}** |" for c in ok]
        md.append("")
    if fora:
        md += ["**Descartadas (viram pergunta ao dono, G3):**", ""] + [f"- {c['pergunta_dono']}" for c in fora] + [""]
    return md


def cmd_descobrir(tabelas, saida, faixas, espaco_genie=None):
    from sql_util import CotaEsgotada, executar

    def sql(s):
        estado, erro, linhas = executar(s)
        if estado != "SUCCEEDED":
            raise RuntimeError(f"{s[:80]}... -> {estado}: {erro[:200]}")
        return linhas
    for t in tabelas:
        if not re.fullmatch(r"[A-Za-z0-9_]+\.[A-Za-z0-9_]+\.[A-Za-z0-9_]+", t):
            sys.exit(f"tabela inválida: {t} (use catalogo.schema.tabela)")
    conferidas = []
    try:
        res = [descobrir_tabela(t, faixas, sql) for t in tabelas]
        rel = testar_relacoes(res, sql) if len(res) > 1 else []
        if espaco_genie:
            import genie
            qs = perguntas_genie(res)
            print(f"Genie: {len(qs)} pergunta(s) ao espaço {espaco_genie}", flush=True)
            conferidas = conferir_genie(qs, lambda p: genie.perguntar(espaco_genie, p), sql, genie.comparar_linhas)
    except CotaEsgotada as e:
        sys.exit(f"warehouse indisponível (cota diária do Free Edition): {e}")
    pasta = pathlib.Path(saida)
    pasta.mkdir(parents=True, exist_ok=True)
    mapa = apelidos.carregar_mapa()
    md = relatorio(res, faixas, rel) + ("\n" + "\n".join(relatorio_genie(conferidas, espaco_genie)) if espaco_genie else "")
    dados = {"tabelas": res, "relacoes": rel} | ({"genie": {"espaco": espaco_genie, "perguntas": conferidas}} if espaco_genie else {})
    (pasta / "DESCOBERTA.md").write_text(apelidos.anonimizar(md, mapa), encoding="utf-8")
    (pasta / "descoberta.json").write_text(apelidos.anonimizar(json.dumps(dados, ensure_ascii=False, indent=1), mapa) + "\n",
                                           encoding="utf-8")
    if espaco_genie:
        print(f"Genie: {sum(c['selo'] == SELO_GENIE for c in conferidas)} conferida(s), "
              f"{sum(c['selo'] != SELO_GENIE for c in conferidas)} descartada(s)")
    print(f"relações testadas: {len(rel)}")
    for r in res:
        print(f"{r['tabela']}: {r['linhas']} linhas; chave {r['chave'] or 'nenhuma única'}; {len(r['monetarias'])} monetárias; "
              f"{len(r['perguntas'])} perguntas")
    print(f"escrito em {pasta}")


def _chamadas(sql_txt, nome):
    """(início, fim, argumentos) de cada chamada nome(...) com parênteses balanceados."""
    saida, i = [], 0
    padrao = re.compile(rf"\b{nome}\(", re.I)
    while True:
        m = padrao.search(sql_txt, i)
        if not m:
            return saida
        nivel, j = 1, m.end()
        while nivel:
            nivel += {"(": 1, ")": -1}.get(sql_txt[j], 0)
            j += 1
        saida.append((m.start(), j, sql_txt[m.end():j - 1]))
        i = j


def _args(txt):
    partes, nivel, atual = [], 0, ""
    for ch in txt:
        nivel += {"(": 1, ")": -1}.get(ch, 0)
        if ch == "," and nivel == 0:
            partes.append(atual.strip())
            atual = ""
        else:
            atual += ch
    return partes + [atual.strip()]


def para_sqlite(s, nomes):
    """Traduz o SQL do Databricks que o script gera para o SQLite (só para o teste local)."""
    for completo, curto in nomes.items():
        s = s.replace(completo, curto)
    for nome, troca in (("count_if", lambda a: f"sum(CASE WHEN {a} THEN 1 ELSE 0 END)"),
                        ("approx_count_distinct", lambda a: f"count(DISTINCT {a})"),
                        ("greatest", lambda a: f"max(1.0 * {a})")):
        while _chamadas(s, nome):
            ini, fim, arg = _chamadas(s, nome)[0]
            s = s[:ini] + troca(arg) + s[fim:]
    for ini, fim, arg in reversed(_chamadas(s, "count")):
        if arg.upper().startswith("DISTINCT ") and len(_args(arg[9:])) > 1:
            s = s[:ini] + "count(DISTINCT " + " || '§' || ".join(_args(arg[9:])) + ")" + s[fim:]
    return s.replace(" AS STRING)", " AS TEXT)").replace("current_date()", "date('now')")


def teste_local():
    """Ponta a ponta no SQLite, com 2 tabelas montadas com a resposta conhecida: duplicata, órfãos, identidade que
    quebra, estorno negativo em DOUBLE, emissão depois do vencimento e um documento pessoal que não pode aparecer."""
    import random
    import sqlite3
    random.seed(7)
    db = sqlite3.connect(":memory:")
    tipos = {"clientes": [("cliente_id", "STRING"), ("cliente_cpf", "STRING"), ("cliente_uf", "STRING")],
             "eventos": [("pendencia_id", "STRING"), ("data_extracao", "DATE"), ("tipo_evento", "STRING"),
                         ("status_cobranca", "STRING"), ("cliente_id", "STRING"), ("data_emissao", "DATE"),
                         ("data_vencimento", "DATE"), ("valor_parcela", "DECIMAL(14,2)"), ("valor_multa", "DECIMAL(14,2)"),
                         ("valor_juros", "DECIMAL(14,2)"), ("valor_total_pendente", "DECIMAL(14,2)"), ("valor_pago", "DOUBLE")]}
    for tab, cols in tipos.items():
        db.execute(f"CREATE TABLE {tab} ({', '.join(c for c, _ in cols)})")
    clientes = [(f"C{i:03d}", f"{random.randrange(10**10, 10**11)}", random.choice(["SP", "RJ", "MG"])) for i in range(200)]
    db.executemany("INSERT INTO clientes VALUES (?, ?, ?)", clientes)
    eventos = []
    for i in range(400):
        cli = f"C{i % 200:03d}" if i % 100 else f"C{900 + i // 100}"            # 4 clientes órfãos (C900 a C903)
        for d in range(5):
            parcela = round(100 + i % 50, 2)
            multa, juros = round(parcela * 0.02, 2), round(parcela * 0.01 * d, 2)
            total = round(parcela + multa + juros + (5 if (i * 5 + d) % 100 == 0 else 0), 2)   # 20 quebras da identidade
            emissao, venc = ("2025-12-20", "2025-12-10") if (i * 5 + d) < 4 else ("2025-11-01", "2025-12-10")
            pago = -10.0 if (i * 5 + d) % 400 == 1 else (parcela if d == 4 else 0.0)        # 5 estornos negativos
            eventos.append((f"P{i:04d}", f"2026-01-0{d + 1}", ["NOVA", "ATUALIZACAO", "ATUALIZACAO", "ATUALIZACAO", "BAIXA"][d],
                            ["PENDENTE", "EM_COBRANCA"][d % 2] if d < 4 else "PAGA", cli, emissao, venc, parcela, multa, juros, total, pago))
    eventos += eventos[503:513]            # 10 linhas duplicadas, num trecho sem as outras armadilhas
    db.executemany(f"INSERT INTO eventos VALUES ({', '.join('?' * 12)})", eventos)
    nomes = {"cat.sch.clientes": "clientes", "cat.sch.eventos": "eventos"}

    def sql_local(s):
        if "information_schema.columns" in s:
            tab = re.search(r"table_name = '(\w+)'", s).group(1)
            return [{"column_name": c, "data_type": ty, "comment": f"Descrição de {c}"} for c, ty in tipos[tab]]
        if "information_schema.column_tags" in s:
            return [{"column_name": "cliente_cpf", "tag_name": "dado_pessoal"}] if "'clientes'" in s else []
        if "information_schema.tables" in s:
            return [{"table_type": "MANAGED", "comment": "Tabela de teste"}]
        if "table_constraints" in s:
            return [{"tipo": "PRIMARY KEY", "coluna": "cliente_id", "rcat": None, "rsch": None, "rtab": None, "rcol": None}] if "'clientes'" in s else []
        if "table_lineage" in s and "target_table_full_name =" in s:
            return [{"t": "cat.raw.pendencias", "e": "PIPELINE", "n": 3}] if "eventos" in s else []
        if "information_schema" in s or "system." in s:
            return []
        cur = db.execute(para_sqlite(s, nomes))
        cols = [c[0] for c in cur.description]
        return [dict(zip(cols, linha)) for linha in cur.fetchall()]

    ev = descobrir_tabela("cat.sch.eventos", True, sql_local)
    cl = descobrir_tabela("cat.sch.clientes", True, sql_local)
    rel = testar_relacoes([ev, cl], sql_local)
    md = relatorio([ev, cl], True, rel)
    r_cli = next((r for r in rel if r["coluna"] == "cliente_id" and r["destino"] == "cat.sch.clientes"), {})
    ident = next((i for i in ev["identidades"] if set(i["partes"]) == {"valor_parcela", "valor_multa", "valor_juros"}), {})
    pago = next(m for m in ev["monetarias"] if m["coluna"] == "valor_pago")
    status = next(c for c in ev["colunas"] if c["coluna"] == "status_cobranca")
    return [
        ("local: eventos com duplicata não têm chave única, e a repetição aparece (10 linhas)",
         ev["chave"] == [] and min(t["repetidas"] for t in ev["testes_chave"]) == 10),
        ("local: com duplicata, a quase chave é (pendencia_id, data_extracao)",
         (ev["quase_chave"] or {}).get("colunas") == ["pendencia_id", "data_extracao"] and "duplicata" in ev["perguntas"][0]),
        ("local: a tabela das combinações separa os nomes por vírgula", "(pendencia_id, data_extracao)" in md),
        ("local: cadastro acha a chave cliente_id, não o CPF", cl["chave"] == ["cliente_id"]),
        ("local: identidade do total quebra em 20 linhas", ident.get("fora") == 20),
        ("local: estorno negativo em DOUBLE vira 2 perguntas", pago["negativos"] == 5 and
         sum(("valor_pago" in q) for q in ev["perguntas"]) == 2),
        ("local: emissão depois do vencimento em 4 linhas",
         any(x["linhas"] == 4 and "emissao" in x["regra"] for x in ev["incoerencias"])),
        ("local: linhas distintas com incoerência medidas à parte das violações (N60)",
         0 < ev["linhas_com_incoerencia"] <= sum(x["linhas"] for x in ev["incoerencias"])),
        ("local: relação eventos → clientes com 4 valores órfãos e N:1",
         r_cli.get("orfaos") == 4 and r_cli.get("cardinalidade") == "N:1"),
        ("local: domínio do status com as contagens", dict(status["dominio"]).get("PAGA") == 402),
        ("local: nenhum CPF no relatório", not any(c[1] in md for c in clientes)),
        ("local: relatório com selos, linhagem e a pergunta do órfão",
         all(x in md for x in ("[SQL]", "[UC]", "PIPELINE", "órfã"))),
    ]


def teste_relacoes_local():
    """Os 2 contraexemplos da reavaliação independente de 02/12, no SQLite: 101 pagamentos de 100 clientes (um cliente com
    2) tem de sair N:1, e uma FK composta com o par (A, 2), que não existe, tem de sair com 1 órfão, embora cada coluna
    sozinha exista do outro lado."""
    import sqlite3
    db = sqlite3.connect(":memory:")
    db.executescript("""CREATE TABLE cadastro (cliente INTEGER); CREATE TABLE pagamentos (cliente INTEGER);
        CREATE TABLE produtos (empresa TEXT, produto INTEGER); CREATE TABLE itens (empresa TEXT, produto INTEGER);
        INSERT INTO produtos VALUES ('A', 1), ('B', 2); INSERT INTO itens VALUES ('A', 2), ('B', 2), (NULL, 1);
        CREATE TABLE pag_vazio (cliente INTEGER); CREATE TABLE cad_um (cliente INTEGER);
        INSERT INTO pag_vazio VALUES (NULL), (NULL); INSERT INTO cad_um VALUES (1);""")
    db.executemany("INSERT INTO cadastro VALUES (?)", [(i,) for i in range(100)])
    db.execute("INSERT INTO pagamentos SELECT cliente FROM cadastro")
    nomes = {f"c.s.{x}": x for x in ("cadastro", "pagamentos", "produtos", "itens", "pag_vazio", "cad_um")}

    def sql(s):
        cur = db.execute(para_sqlite(s, nomes))
        return [dict(zip([c[0] for c in cur.description], x)) for x in cur.fetchall()]

    def perfil(tab, cols, chave, fks=()):
        return {"tabela": f"c.s.{tab}", "colunas": [{"coluna": c} for c in cols], "chave": chave, "metadados": {"fks": list(fks)}}
    pag, cad = perfil("pagamentos", ["cliente"], []), perfil("cadastro", ["cliente"], ["cliente"])
    antes = testar_relacoes([pag, cad], sql)[0]["cardinalidade"]
    db.execute("INSERT INTO pagamentos VALUES (0)")
    depois = testar_relacoes([pag, cad], sql)[0]
    fks = [{"coluna": c, "restricao": "fk_produto", "tabela_ref": "c.s.produtos", "coluna_ref": c} for c in ("empresa", "produto")]
    comp = testar_relacoes([perfil("itens", ["empresa", "produto"], [], fks),
                            perfil("produtos", ["empresa", "produto"], ["empresa", "produto"])], sql)
    # reavaliação de 03/12 (N39): duas chaves nulas e um pai; antes saía 1:1 [SQL] sem pergunta
    vazio, = testar_relacoes([perfil("pag_vazio", ["cliente"], []), perfil("cad_um", ["cliente"], ["cliente"])], sql)
    q_vazio = perguntas_relacoes([vazio], 2)
    return [
        ("relações: 100 pagamentos de 100 clientes é 1:1", antes == "1:1"),
        ("relações: 101 pagamentos de 100 clientes é N:1 (não pela média de 1,01)",
         depois["cardinalidade"] == "N:1" and depois["max_origem"] == 2 and depois["linhas_por_valor"] == 1.01),
        ("relações: FK composta testada pela tupla acha o par órfão (A, 2), e a chave nula fica à parte",
         len(comp) == 1 and comp[0]["orfaos"] == 1 and comp[0]["valores"] == 2 and comp[0]["sem_chave"] == 1),
        ("relações: sem nenhum valor comparável, a cardinalidade é indeterminada e vira pergunta na G3",
         vazio["valores"] == 0 and vazio["sem_chave"] == 2 and vazio["cardinalidade"] == INDETERMINADA
         and len(q_vazio) == 1 and "indeterminada" in q_vazio[0] and "2 linha(s) com a chave vazia" in q_vazio[0]),
    ]


def teste_genie():
    """N28 sem rede: perguntas geradas dos achados, a conferência contra uma Genie falsa no SQLite (que acerta, erra o
    número, troca a medida, devolve linhas cruas, não gera SQL e gera SQL que falha) e o selo no relatório."""
    import random
    import sqlite3
    sys.path.insert(0, str(AQUI))
    from genie import comparar_linhas
    random.seed(11)
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE ev (pendencia_id, cliente_cpf, tipo_evento, status_cobranca, valor_parcela, valor_multa, "
               "valor_total_pendente, dias_atraso)")
    linhas = []
    for i in range(300):
        parcela = -5.0 if i % 50 == 0 else 100.0 + i % 7                       # 6 negativos
        total = parcela + 2.0 + (3.0 if i % 30 == 0 else 0.0)                  # 10 identidades que não fecham
        linhas.append((f"P{i:03d}", f"{random.randrange(10**10, 10**11)}", ["NOVA", "BAIXA"][i % 2],
                       ["PENDENTE", "PAGA", None][i % 3], parcela, 2.0, total, -1 if i % 75 == 0 else i % 90))
    db.executemany("INSERT INTO ev VALUES (?, ?, ?, ?, ?, ?, ?, ?)", linhas)
    nomes = {"cat.sch.ev": "ev"}

    def sql(s):
        cur = db.execute(para_sqlite(s, nomes))
        return [dict(zip([c[0] for c in cur.description], x)) for x in cur.fetchall()]
    dom = lambda c: [(v, q) for v, q in db.execute(f"SELECT {c}, count(*) FROM ev GROUP BY 1")]
    res = {"tabela": "cat.sch.ev",
           "colunas": [{"coluna": "cliente_cpf", "pessoal": True, "dominio": []},
                       {"coluna": "tipo_evento", "pessoal": False, "dominio": dom("tipo_evento")},
                       {"coluna": "status_cobranca", "pessoal": False, "dominio": dom("status_cobranca")}],
           "monetarias": [{"coluna": "valor_parcela", "negativos": 6}, {"coluna": "valor_multa", "negativos": 0}],
           "incoerencias": [{"regra": "dias_atraso negativo (contagem ou prazo)", "linhas": 4}],
           "identidades": [{"total": "valor_total_pendente", "partes": ["valor_parcela", "valor_multa"], "fora": 10,
                            "pct_fora": 3.33}]}
    qs = perguntas_genie([res])
    por_tipo = Counter(q["tipo"] for q in qs)
    ref = {q["tipo"] + ":" + q["colunas"][0]: q for q in qs}
    # a Genie falsa: o SQL dela, por pergunta
    respostas = {
        ref["negativos:valor_parcela"]["pergunta"]: ("COMPLETED", "SELECT count(*) AS qtd_negativos FROM cat.sch.ev WHERE valor_parcela < 0;"),
        ref["negativos:dias_atraso"]["pergunta"]: ("COMPLETED", "SELECT count(*) AS n FROM cat.sch.ev WHERE dias_atraso <= 0"),  # erra
        ref["combinacao_status:tipo_evento"]["pergunta"]: (
            "COMPLETED", "SELECT tipo_evento AS tipo, status_cobranca AS status, count(*) AS total FROM cat.sch.ev GROUP BY 1, 2"),
        ref["identidade:valor_total_pendente"]["pergunta"]: ("COMPLETED", "SELECT pendencia_id, cliente_cpf FROM cat.sch.ev"),  # cru
    }

    def perguntar(p):
        return respostas.get(p, ("FAILED", None))
    conf = conferir_genie(qs, perguntar, sql, comparar_linhas, teto=50)
    sel = {c["tipo"] + ":" + c["colunas"][0]: c for c in conf}
    md = "\n".join(relatorio_genie(conf, "espaco_teste"))
    cpfs = [l[1] for l in linhas]
    # Genie que troca as colunas: a combinação com a contagem no lugar do status reprova
    troca = conferir_genie([ref["combinacao_status:tipo_evento"]],
                           lambda p: ("COMPLETED", "SELECT tipo_evento, count(*) AS status_cobranca, status_cobranca AS linhas "
                                                   "FROM cat.sch.ev GROUP BY tipo_evento, status_cobranca"),
                           sql, comparar_linhas)
    erro = conferir_genie([ref["negativos:valor_parcela"]], lambda p: ("COMPLETED", "SELECT x FROM tabela_que_nao_existe"),
                          lambda s: sql(s) if "tabela_que_nao_existe" not in s else (_ for _ in ()).throw(RuntimeError("TABLE_NOT_FOUND")),
                          comparar_linhas)
    api = conferir_genie([ref["negativos:valor_parcela"]], lambda p: (_ for _ in ()).throw(RuntimeError("cota da Genie")),
                         sql, comparar_linhas)
    return [
        ("genie: perguntas de negativos (monetário e contagem), combinação de status e identidade, sem coluna pessoal",
         por_tipo == {"negativos": 2, "combinacao_status": 1, "identidade": 1}
         and not any("cliente_cpf" in q["sql"] or "cliente_cpf" in q["pergunta"] for q in qs)),
        ("genie: o SQL de referência é só agregado (count_if ou GROUP BY com count)",
         all("count_if(" in q["sql"] or ("count(*)" in q["sql"] and "GROUP BY" in q["sql"]) for q in qs)),
        ("genie: limite de perguntas por rodada", len(perguntas_genie([res] * 10, limite=5)) <= 5),
        ("genie: contagem certa, com outro apelido e ponto e vírgula, ganha o selo e guarda o agregado de referência",
         sel["negativos:valor_parcela"]["selo"] == SELO_GENIE and sel["negativos:valor_parcela"]["agregado"] == [{"linhas": 6}]),
        ("genie: combinação de status com outros apelidos e o grupo nulo ganha o selo",
         sel["combinacao_status:tipo_evento"]["selo"] == SELO_GENIE and len(sel["combinacao_status:tipo_evento"]["agregado"]) == 6),
        ("genie: número diferente é descartado e vira pergunta ao dono",
         sel["negativos:dias_atraso"]["selo"] == "descartada" and "Qual leitura vale" in sel["negativos:dias_atraso"]["pergunta_dono"]),
        ("genie: linhas cruas (passou do teto) são descartadas como não agregado",
         "não é agregado" in sel["identidade:valor_total_pendente"]["motivo"]),
        ("genie: medida trocada de coluna é descartada", troca[0]["selo"] == "descartada"),
        ("genie: sem SQL, SQL que falha ou erro da API: descartada, sem quebrar a rodada",
         all(x[0]["selo"] == "descartada" for x in (erro, api)) and "falhou" in erro[0]["motivo"]
         and "não gerou SQL" in api[0]["motivo"]),
        ("genie: descartada não guarda o que a Genie devolveu, e nenhum CPF sai no relatório nem no JSON",
         all("agregado" not in c and "obtido" not in c for c in conf if c["selo"] == "descartada")
         and not any(x in md or x in json.dumps(conf) for x in cpfs)),
        ("genie: relatório com o selo, o agregado e as descartadas como perguntas ao dono",
         SELO_GENIE in md and "linhas=6" in md and "Descartadas" in md and md.count("Qual leitura vale") == 2),
        ("genie: o teto envolve o SQL e tira o ponto e vírgula", com_teto("SELECT 1;", 10)
         == "SELECT * FROM (SELECT 1) AS resposta_genie LIMIT 11"),
    ]


def cmd_testar():
    cols = [{"nome": n, "tipo": t, "tags": []} for n, t in [
        ("pendencia_id", "STRING"), ("data_extracao", "DATE"), ("tipo_evento", "STRING"), ("cliente_cpf", "STRING"),
        ("valor_parcela", "DECIMAL(14,2)"), ("valor_multa", "DECIMAL(14,2)"), ("valor_juros", "DECIMAL(14,2)"),
        ("valor_total_pendente", "DECIMAL(14,2)"), ("dias_atraso", "INT"), ("corretor_comissao_pct", "DECIMAL(5,2)"),
        ("valor_pago", "DOUBLE")]]
    n = 1000
    distintos = {"pendencia_id": 400, "data_extracao": 60, "tipo_evento": 3, "cliente_cpf": 300}
    nao_nulos = {c["nome"]: n for c in cols}
    cands = candidatas_chave(cols, n, distintos, nao_nulos)
    combs = combinacoes(cands, distintos, n, datas={"data_extracao"})
    monet = [c["nome"] for c in cols if eh_monetaria(c["nome"], c["tipo"])]
    res_vazio = {"chave": [], "monetarias": [{"coluna": "valor_pago", "tipo": "DOUBLE", "negativos": 3}], "moeda": [],
                 "identidades": [{"total": "valor_total_pendente", "partes": ["valor_parcela", "valor_multa"], "fora": 10,
                                  "pct_fora": 1.0}], "linhas": n, "saldos": ["valor_total_pendente"]}
    pq_c08 = perguntas(dict(res_vazio, moeda=["moeda"], colunas=[
        {"coluna": "moeda", "dominio": [("BRL", 99), ("USD", 1)], "nulos_pct": 0},
        {"coluna": "cpf", "dominio": [], "nulos_pct": 0.2}],
        incoerencias=[{"regra": "data_pagamento é data guardada como texto (STRING): 9 no formato dd/MM/yyyy", "linhas": 9},
                      {"regra": "dias_atraso negativo (contagem ou prazo)", "linhas": 3}]))
    casos = [
        ("CPF e e-mail são dado pessoal", eh_pessoal("cliente_cpf") and eh_pessoal("cliente_email") and not eh_pessoal("valor_parcela")),
        ("tag dado_pessoal manda, mesmo sem nome", eh_pessoal("campo_x", ["dado_pessoal"])),
        ("monetárias pelo nome e tipo; % e dias ficam fora",
         monet == ["valor_parcela", "valor_multa", "valor_juros", "valor_total_pendente", "valor_pago"]),
        ("candidatas à chave: id, data, tipo do evento e documento; nenhum valor monetário",
         set(cands) == {"pendencia_id", "data_extracao", "tipo_evento", "cliente_cpf"}),
        ("combinação única possível vem antes das maiores",
         combs[0] == ("pendencia_id", "data_extracao") and ("pendencia_id",) not in combs),
        ("identidade do total com as partes",
         ("valor_total_pendente", ("valor_parcela", "valor_multa", "valor_juros")) in identidades(monet)),
        ("grão com data é histórico e fala do saldo", "histórico" in texto_grao(["pendencia_id", "data_extracao"],
                                                                                 {"data_extracao": "DATE"})),
        ("sem chave única, pergunta ao dono", "Nenhuma combinação" in perguntas(res_vazio)[0]),
        ("DOUBLE, negativos, moeda e saldo viram pergunta",
         sum(any(k in p for p in perguntas(res_vazio)) for k in ("DECIMAL", "negativos", "moeda", "não se somam")) == 4),
        ("agregado não traz faixa de coluna pessoal", "min(`cliente_cpf`)" not in montar_agregado("a.b.c", cols, True)
         and "min(`valor_parcela`)" in montar_agregado("a.b.c", cols, True)),
        ("data pessoal (nascimento) também não traz faixa (N27)",
         "min(`cliente_data_nascimento`)" not in montar_agregado("a.b.c", [{"nome": "cliente_data_nascimento", "tipo": "DATE", "tags": []}], True)
         and "min(`data_extracao`)" in montar_agregado("a.b.c", [{"nome": "data_extracao", "tipo": "DATE", "tags": []}], True)),
        ("--sem-faixas tira mínimo e máximo", "min(" not in montar_agregado("a.b.c", cols, False)),
    ]
    # metadados, linhagem e relações
    def sql_falso(s):
        if "table_constraints" in s:
            raise RuntimeError("sem permissão")          # falha de leitura vira "não lido"
        if "information_schema.tables" in s:
            return [{"table_type": "VIEW", "comment": "Eventos de pendência"}]
        if "information_schema.views" in s:
            return [{"view_definition": "SELECT * FROM cat.raw.eventos e JOIN `cat`.`raw`.`clientes` c ON e.cliente_id = c.cliente_id"}]
        if "column_lineage" in s:
            return [{"c": "cliente_id", "t": "cat.raw.eventos", "sc": "id_cliente"}]
        if "table_lineage" in s and "target_table_full_name =" in s:
            return [{"t": "cat.raw.eventos", "e": "PIPELINE", "n": "10"}]
        if "table_lineage" in s and "source_table_full_name =" in s:
            return [{"t": None, "e": None, "n": "5"}, {"t": "cat.gold.resumo", "e": "NOTEBOOK", "n": "3"}]
        return []
    meta = metadados("cat.sch.base", sql_falso)
    base = {"tabela": "cat.sch.eventos", "chave": ["pendencia_id", "data_extracao"], "colunas": [{"coluna": "cliente_id"}],
            "metadados": {"pk": [], "fks": [{"coluna": "produto_id", "tabela_ref": "cat.sch.produtos", "coluna_ref": "produto_id"}]}}
    clientes = {"tabela": "cat.sch.clientes", "chave": ["cliente_id"], "colunas": [{"coluna": "cliente_id"}], "metadados": {"pk": [], "fks": []}}
    produtos = {"tabela": "cat.sch.produtos", "chave": [], "colunas": [{"coluna": "produto_id"}], "metadados": {"pk": ["produto_id"], "fks": []}}
    cand = candidatos_relacao([base, clientes, produtos])
    rel_ex = [{"origem": "a", "colunas": ["cliente_id"], "coluna": "cliente_id", "destino": "b", "colunas_destino": ["cliente_id"],
               "coluna_destino": "cliente_id", "motivo": "x", "lido": True, "valores": 100, "orfaos": 3, "pct_orfaos": 3.0,
               "linhas_por_valor": 4.2, "max_origem": 9, "max_destino": 1, "sem_chave": 0, "cardinalidade": "N:1", "selo": "[SQL]"}]
    res_ex = {"tabela": "cat.sch.eventos", "linhas": 10, "colunas": [{"coluna": "cliente_id", "tipo": "STRING", "pessoal": False,
              "descricao": "Cliente", "origem": ["cat.raw.eventos.id_cliente"], "nulos_pct": 0.0, "distintos_aprox": 3,
              "faixa": None, "dominio": []}], "chave": [], "testes_chave": [], "metadados": meta, "grao": "x", "monetarias": [],
              "identidades": [], "moeda": [], "saldos": [], "incoerencias": [], "perguntas": ["p"]}
    md = relatorio([res_ex], True, rel_ex)
    casos += [
        ("linhagem de saída sem tabela nem entidade fica fora e não quebra o relatório (N27)",
         meta["consumidores"] == [{"tabela": "cat.gold.resumo", "entidade": "NOTEBOOK", "eventos": 3}] and "cat.gold.resumo" in md),
        ("coluna da chave com poucos nulos continua candidata; com muitos, sai (N27)",
         candidatas_chave([{"nome": "pendencia_id", "tipo": "STRING"}, {"nome": "apolice_id", "tipo": "STRING"}], 10000,
                          {}, {"pendencia_id": 9998, "apolice_id": 8000}) == ["pendencia_id"]),
        ("coluna única contada abaixo do total pela contagem aproximada ainda é testada sozinha (N27)",
         combinacoes(["numero_apolice"], {"numero_apolice": 245906}, 260482)[:1] == [("numero_apolice",)]),
        ("refinamento: a quase-chave ganha uma coluna, o tipo do evento primeiro, sem repetir teste (N27)",
         refinar(["pendencia_id", "data_extracao"], ["pendencia_id", "data_extracao", "data_emissao", "tipo_evento"],
                 {("pendencia_id", "data_extracao", "data_emissao")})
         == [("pendencia_id", "data_extracao", "tipo_evento")]),
        ("C08: renda é dinheiro", eh_monetaria("renda_mensal", "DECIMAL(14,2)")),
        ("C08: data em texto ganha contagem por formato; data de verdade não",
         "fmt1_0" in montar_agregado("a.b.c", [{"nome": "data_pagamento", "tipo": "STRING", "tags": []}], True)
         and "fmt0_0" not in montar_agregado("a.b.c", [{"nome": "data_base", "tipo": "DATE", "tags": []}], True)),
        ("C08: identidade com menos partes sai quando outra, com elas e mais uma, fecha melhor",
         [x["partes"] for x in enxugar_identidades([{"total": "s", "partes": ["p", "j", "m"], "fora": 10},
                                                     {"total": "s", "partes": ["p", "j"], "fora": 900},
                                                     {"total": "s", "partes": ["j", "m", "x"], "fora": 20}])]
         == [["p", "j", "m"], ["j", "m", "x"]]),
        ("C08: vencimento no futuro é normal; nascimento no futuro não", FUTURO_OK.search("data_vencimento")
         and not FUTURO_OK.search("data_nascimento")),
        ("C08: moeda com mais de um valor, identificador nulo, data em texto e prazo negativo viram pergunta",
         sum(any(k in p for p in pq_c08) for k in ("converte para uma moeda", "`cpf` (identificador)",
                                                  "Qual formato vale", "dias_atraso negativo")) == 4),
        ("C08: a quase-chave do destino (com pouca duplicata) também liga as bases",
         ("c.s.contratos", ("cliente_id",), "c.s.clientes", ("cliente_id",),
          "mesmo nome da quase-chave da outra base (o destino tem duplicata)") in candidatos_relacao([
             {"tabela": "c.s.contratos", "chave": ["contrato_id"], "colunas": [{"coluna": "contrato_id"}, {"coluna": "cliente_id"}],
              "metadados": {"fks": []}},
             {"tabela": "c.s.clientes", "chave": [], "linhas": 1000, "quase_chave": {"colunas": ["cliente_id"], "repetidas": 3},
              "colunas": [{"coluna": "cliente_id"}], "metadados": {"fks": []}}])),
        ("chave com nulos vira pergunta ao dono (N27)",
         any("quarentena" in p for p in perguntas(dict(res_vazio, nulos_chave={"pendencia_id": 2})))),
        ("tabelas citadas na definição, com ou sem crase", tabelas_citadas("SELECT * FROM a.b.c JOIN `d`.`e`.`f` x") == ["a.b.c", "d.e.f"]),
        ("metadados: falha de leitura vira 'não lido', o resto é lido",
         meta["lidos"]["chaves"] is False and meta["tipo"] == "VIEW" and meta["definicao_tabelas"] == ["cat.raw.clientes", "cat.raw.eventos"]
         and meta["escrita_por"] == ["PIPELINE"] and meta["colunas_origem"] == {"cliente_id": ["cat.raw.eventos.id_cliente"]}),
        ("relação pela FK declarada e pelo nome da chave da outra base",
         ("cat.sch.eventos", ("produto_id",), "cat.sch.produtos", ("produto_id",), "FK declarada") in cand
         and ("cat.sch.eventos", ("cliente_id",), "cat.sch.clientes", ("cliente_id",), "mesmo nome da chave da outra base") in cand),
        ("FK composta vira uma relação só, pela tupla",
         candidatos_relacao([{"tabela": "c.s.itens", "chave": [], "colunas": [{"coluna": "empresa"}, {"coluna": "produto"}],
                              "metadados": {"fks": [{"coluna": "empresa", "restricao": "fk_p", "tabela_ref": "c.s.produtos", "coluna_ref": "empresa"},
                                                    {"coluna": "produto", "restricao": "fk_p", "tabela_ref": "c.s.produtos", "coluna_ref": "produto"}]}},
                             {"tabela": "c.s.produtos", "chave": ["empresa", "produto"], "colunas": [], "metadados": {"fks": []}}])
         == [("c.s.itens", ("empresa", "produto"), "c.s.produtos", ("empresa", "produto"), "FK declarada")]),
        ("chave declarada no UC serve de destino quando os dados não acham chave",
         any(c[2] == "cat.sch.produtos" for c in cand)),
        ("cardinalidade pela unicidade exata dos dois lados", cardinalidade(2, 1) == "N:1" and cardinalidade(1, 1) == "1:1"
         and cardinalidade(1, 3) == "1:N" and cardinalidade(2, 2) == "N:N"),
        ("órfãos viram pergunta; várias bases sem relação também",
         "órfã" in perguntas_relacoes(rel_ex, 2)[0] and "Nenhuma relação" in perguntas_relacoes([], 2)[0]),
        ("relatório traz selos, linhagem, relações e 'não lida'",
         all(x in md for x in ("[SQL]", "[UC]", "[linhagem]", "[hipótese]", "Relações entre as bases", "não lida", "PIPELINE"))),
        ("chave declarada diferente da descoberta vira pergunta",
         any("Unity Catalog declara" in q for q in perguntas({"chave": ["a"], "monetarias": [], "moeda": [], "identidades": [],
                                                              "linhas": 1, "saldos": [], "metadados": {"pk": ["b"]}}))),
    ]
    casos += teste_local()
    casos += teste_relacoes_local()
    casos += teste_genie()
    falhas = [nm for nm, ok in casos if not ok]
    for nm, ok in casos:
        print(f"{'ok  ' if ok else 'ERRO'}  {nm}")
    print("todos os testes passaram" if not falhas else f"{len(falhas)} teste(s) falharam")
    return 1 if falhas else 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["testar"]:
        sys.exit(cmd_testar())
    if args[:1] == ["descobrir"] and "--saida" in args:
        i = args.index("--saida")
        g = args[args.index("--genie") + 1] if "--genie" in args and args.index("--genie") + 1 < len(args) else None
        if "--genie" in args and not g:
            sys.exit("--genie pede o id do espaço (governanca/genie/espacos.json, chave descoberta)")
        tabelas = [a for a in args[1:] if a not in ("--saida", "--sem-faixas", "--genie") and a not in (args[i + 1], g)]
        sys.exit(cmd_descobrir(tabelas, args[i + 1], "--sem-faixas" not in args, g))
    sys.exit(__doc__)

"""Mutantes dos portões: prova que o `testar` de cada portão reprova um portão afrouxado (recomendação do piloto do
Task-Spec, noturno/TASKSPEC.md § 7).

Um portão decide se algo conta como pronto: a fábrica (P54), o fechamento do E9 (P49), o score de qualidade (P51), os
módulos (P50), a maturidade (P53), o histórico de erros (P55), o Outcome Brief do relatório noturno (`noturno/brief.py`) a homologação,
o assessment, a ligação com o Unity Catalog e o lote da migração do Power BI (`powerbi_migracao/`),
a tela dela no estúdio e a segurança do CI (`governanca/workflows.py`).
As revisões de 14/12 acharam "pronto sem prova" em dois deles com os testes passando. Aqui, cada mutante tira uma
trava do código numa cópia do repositório e roda o `testar` do script: o teste tem de reprovar. É a ideia do
`taskspec eval-audit`, sem o CLI, para rodar em qualquer máquina. Sem rede, sem cota; não muda o repositório.

    python3 governanca/mutantes.py checar [--portao <nome>]   # os nomes estão em PORTOES
    python3 governanca/mutantes.py testar                     # o próprio avaliador, num script de brinquedo

| Veredito | Quer dizer | Passa? |
|---|---|---|
| `pego` | o `testar` terminou com erro e mostrou um caso em FALHA | sim |
| `VIVO` | o `testar` passou com a trava fora: falta um caso | não |
| `QUEBROU` | o `testar` morreu sem apontar um caso em FALHA: o mutante não prova nada | não |
| `OBSOLETO` | o trecho não aparece exatamente uma vez no script: atualize o mutante | não |
| `AVISO` | o portão precisa de uma biblioteca que não está instalada: não foi avaliado | não conta |
| `BASE` | o `testar` já falha sem mutante: nada do portão foi avaliado | não |

Quem muda um portão escreve aqui o mutante da trava nova **antes** do código, e vê o `VIVO` virar `pego`. O mutante só
prova contra o afrouxamento que alguém escreveu na lista; trava sem mutante continua sem prova.

Os mutantes rodam em lotes paralelos, cada lote na sua cópia do repositório: dois mutantes nunca dividem a mesma cópia ao
mesmo tempo. O resultado sai na ordem da lista.
"""
import concurrent.futures
import importlib.util
import os
import pathlib
import queue
import re
import shutil
import subprocess
import sys
import tempfile

RAIZ = pathlib.Path(__file__).resolve().parent.parent
LIMITE_S = 120
LOTE = 8                                                # mutantes por lote; cada lote roda antes o `testar` sem mutante
COPIAS = max(2, min(6, (os.cpu_count() or 2) - 1))      # lotes ao mesmo tempo, cada um na sua cópia do repositório

# portão -> (script, [(id, trecho original, trecho afrouxado, o que passaria sem a trava)])
PORTOES = {
    # o encaixe entre módulos: quebra um e roda o teste em cadeia
    "cadeia_linhagem": ("governanca/linhagem_base.py", [
        ("outro-nome", '(pasta / "linhagem.json").write_text(texto_json', '(pasta / "linhagens.json").write_text(texto_json', "a linhagem grava onde o assessment não lê"),
    ], "governanca/integracao.py"),
    "cadeia_cenario": ("governanca/cenario.py", [
        ("outro-nome", '(pasta / "cenario.json").write_text(', '(pasta / "cenarios.json").write_text(', "o cenário grava onde o assessment não lê"),
    ], "governanca/integracao.py"),
    "cadeia_modulos": ("governanca/modulos.py", [
        ("outro-formato", "        alvo.write_text(novo_tarefas,", "        alvo.write_text(novo_tarefas.replace('- [ ] **T3', '- [ ] **Tarefa 3'),", "o plano grava tarefas que a fábrica não lê"),
        ("sem-fora", '"fora": [m["id"] for m in mods if m["id"] not in plano and not m.get("obrigatorio")]', '"fora": []', "o plano não diz o que ficou de fora"),
    ], "governanca/integracao.py"),
    "cadeia_fabrica": ("governanca/fabrica.py", [
        ("sem-decisao", '            faltam = sorted(set(DECISAO.findall(t["verificacao"])) - registradas)', "            faltam = []", "gate passa sem a decisão do dono"),
        ("sem-prova", '            if not (t["resultado"] or "").strip():', "            if False:", "tarefa [x] sem prova passa"),
    ], "governanca/integracao.py"),
    "fabrica": ("governanca/fabrica.py", [
        ("prova-sem-comando", "    if not feitos:\n        return {\"estado\": \"UNPROVEN\"", "    if False:\n        return {\"estado\": \"UNPROVEN\"", "tarefa sem comando sai como PASS"),
        ("prova-parcial", "    if ficam:\n        return", "    if False:\n        return", "comando que não rodou conta como provado"),
        ("prova-ignora-saida", 'if any(f["saida"] != 0 for f in feitos):', "if False:", "comando que falhou sai como PASS"),
        ("prova-de-gate", '    if tarefa["gate"]:\n        return {"estado": "UNPROVEN"', '    if False:\n        return {"estado": "UNPROVEN"', "o agente prova um gate do dono"),
        ("prova-gasta-cota", "        elif guarda.pergunta_do_comando(c):", "        elif False:", "a prova gasta cota sem o sim"),
        ("prova-junta-comandos", '        elif re.search(r"[;&|<>$]", c):', "        elif False:", "comando composto roda junto com a prova"),
        ("falha-nao-bloqueia", '            if p and p["estado"] == "FAIL":', "            if False:", "tarefa com a prova em FAIL conta como feita"),
        ("prova-de-outro-comando", "            elif p and prova_de_outra_verificacao(t, p):", "            elif False:",
         "a verificação muda e o PASS antigo continua valendo (20/12)"),
        ("prova-velha-sem-lista", "    return sorted(c[\"comando\"] for c in prova[\"comandos\"]) != sorted(hoje)", "    return False",
         "prova gravada antes da lista de pedidos vale para qualquer comando (20/12)"),
        ("pedido-que-nao-roda", "sorted(rodam + [c for c, _ in ficam])", "sorted(rodam)",
         "comando que não roda aqui muda e ninguém percebe (20/12)"),
        ("prova-saida-zero", 'return SAIDA_PROVA[r["estado"]]', "return 0", "o comando evidencia sai com 0 mesmo sem prova"),
        ("checklist-vazio", "    if not tarefas:   #", "    if False:   #", "checklist sem tarefa vira PRONTO (14/12)"),
        ("dispensa-livre", 'elif DE_LADO.match(t["resultado"] or "") and', 'elif t["resultado"] and',
         "qualquer texto põe a tarefa de lado (14/12)"),
        ("gate-sem-dono", ' and (not t["gate"] or set(DECISAO.findall(t["resultado"])) & registradas)', "",
         "gate dispensado sem a decisão do dono (14/12)"),
        ("feita-sem-prova", 'if not (t["resultado"] or "").strip():', "if False:", "[x] sem Resultado conta como feita"),
        ("decisao-ausente", "            if faltam:", "            if False:", "gate [x] sem a D-### em DECISOES.md"),
        ("gate-do-agente", '        if t["gate"]:', "        if False:", "o agente segue num gate que é do dono"),
        ("saida-zero", 'return 2 if any(r["estado"] == "BLOQUEADO"', 'return 0 if any(r["estado"] == "BLOQUEADO"',
         "o status BLOQUEADO sai com código 0, e quem chama segue"),
    ]),
    "e9": ("governanca/antes_depois.py", [
        ("regra-configurada", "if regras and rs and not contagens_impossiveis(rs) and not regras_sem_medida(ymls, rs):",
         "if regras and rs and not contagens_impossiveis(rs):",
         "regra do YAML conta como medida sem a execução dela (14/12)"),
        ("contagem-impossivel", "and not contagens_impossiveis(rs) ", "", "2 reprovações em 1 linha avaliada contam como medida (20/12)"),
        ("contagem-sem-teto", "0 <= b <= a", "0 <= b", "mais reprovadas do que avaliadas passa (20/12)"),
        ("contagem-negativa", "0 <= b <= a", "b <= a", "contagem negativa passa (20/12)"),
        ("checar-contagem", "    falhas += [f\"contagem impossível", "    [f\"contagem impossível", "o checar vê a contagem impossível e fecha o E9 (20/12)"),
        ("zero-avaliadas", ' if (r.get("avaliadas") or 0) > 0}', "}", "execução com 0 linhas avaliadas conta como medida (14/12)"),
        ("versao-proposta", ' if v.get("status") == "aprovada"}', "}", "versão que o dono não aprovou conta como medida"),
        ("excecao-sem-aprovacao", 'aceitas = {e["dimensao"] for e in excecoes if all(e.get(c) for c in CAMPOS_EXCECAO)}',
         'aceitas = {e["dimensao"] for e in excecoes}', "exceção sem o aprovador libera a dimensão (N81)"),
        ("checar-sem-cobertura", '    falhas += sem_cobertura(nao, excecoes_e9(d["specs"]))\n', "",
         "o checar fecha o E9 com dimensão sem medição"),
        ("checar-gravado-velho", '    if gravado["linhas"] != atual:', "    if False:",
         "o checar aceita um antes × depois que não bate com as evidências"),
        ("checar-fonte-ausente", "if f and not (RAIZ / f).exists():", "if False:", "o checar aceita fonte que não existe"),
        ("checar-saida-zero", "sys.exit(1 if falhas else 0)", "sys.exit(0)", "o checar acha a falha e sai com código 0"),
    ]),
    "qualidade": ("regras/catalogo/gerar_catalogo.py", [
        ("veto-fora", "    elif vetos:", "    elif False:", "regra crítica violada não veta o dia"),
        ("cobertura-fora", "    elif cobertura < 1:", "    elif False:", "dimensão sem regra passa como saudável"),
        ("dia-vazio", "    if not linhas:", "    if False:", "dia sem avaliação ganha status de avaliado"),
        ("proposta-vale", ' if v.get("status") == "aprovada"), key=', "), key=", "versão proposta barra dado sem o sim do dono"),
        ("validar-saida-zero", 'validar_catalogo(ens, nomes_da_barreira())]\n    if erros:\n        sys.exit(',
         'validar_catalogo(ens, nomes_da_barreira())]\n    if erros:\n        print(',
         "o validar acha o erro e sai com código 0"),
    ]),
    "modulos": ("governanca/modulos.py", [
        ("tarefa-repetida", "            if t in dono:", "            if False:", "tarefa em dois módulos passa no checar"),
        ("tarefa-inventada", "            if t not in do_modelo:", "            if False:", "módulo com tarefa que o spec não tem"),
        ("tarefa-sem-modulo", "    if fora:\n", "    if False:\n", "tarefa do spec que nenhum plano inclui"),
        ("alternativa-de-fora", '                if t not in m["tarefas"]:', "                if False:",
         "trilha alternativa com tarefa de outro módulo"),
        ("requer-inexistente", "            if r not in ids:", "            if False:", "dependência de módulo que não existe"),
        ("capacidade-sem-fornecedor", "            if c not in capac:", "            if False:",
         "capacidade exigida que nenhum módulo fornece"),
        ("pratica-inexistente", "            if p not in pr:", "            if False:", "prática inventada no catálogo"),
        ("ciclo", "    except ValueError as e:\n        erros.append(str(e))", "    except ValueError:\n        pass",
         "ciclo de dependências passa no checar"),
        ("nucleo-opcional", '    if not any(m.get("obrigatorio") and m["id"] == "nucleo" for m in mods):', "    if False:",
         "plano sem o núcleo (G0 e G3)"),
        ("checar-saida-zero", 'falha(s)")\n    sys.exit(1 if erros else 0)', 'falha(s)")\n    sys.exit(0)',
         "o checar acha a falha e sai com código 0"),
        ("feito-pela-metade", 'if prog and not prog["falta"]:', 'if prog and prog["feitas"]:',
         "uma tarefa [x] basta para o módulo contar como feito"),
        ("nucleo-sem-dono", ' else "em_andamento" if abertas else "feito"', ' else "feito"',
         "núcleo feito com o G0 e o G3 do dono abertos"),
        ("sem-evidencia", 'elif not tabs and not ev.get("linhagem.json"):', "elif False:",
         "módulo avaliado sem descoberta nem linhagem"),
        ("so-nucleo", "return not (so_nucleo and any(", "return not (False and any(",
         "o assessment do começo usa evidência de depois do núcleo"),
        ("falta-escondida", 'r.update(estado="existente" if not faltas else "existente_parcial",\n                             evid',
         'r.update(estado="existente",\n                             evid', "o que existe com falta conta como atendido"),
        ("falta-escondida-medalhao", 'r.update(estado="existente" if not faltas else "existente_parcial",\n                         evid',
         'r.update(estado="existente",\n                         evid', "medalhão que existe com falta conta como atendido"),
        ("carga-sem-job", '                if not ex["jobs"]:', "                if False:",
         "modelo sem job que o atualize conta como carga provada (N59)"),
        ("carga-sem-prova", 'and c in res[f].get("sem_prova", []):', "and False:",
         "o plano dá a carga por atendida sem prova (N59)"),
        ("dependencia-parcial", '            if res[d]["estado"] in ("feito", "existente"):',
         '            if res[d]["estado"] in ("feito", "existente", "existente_parcial"):',
         "dependência com falta listada conta como atendida"),
        ("perde-feita", '        if perde and "--sobrescrever" not in argv:', "        if False:",
         "o replanejamento apaga tarefa [x] e o resultado dela (N58)"),
        ("sai-sem-tarefa", "        if faltam:\n            sys.exit(", "        if False:\n            sys.exit(",
         "TAREFAS.md gravado sem tarefa do plano (N58)"),
    ]),
    "maturidade": ("governanca/maturidade.py", [
        ("sem-fonte-conta", "if dos and all(ok is True for ok in dos):", "if dos and all(ok is not False for ok in dos):",
         "critério sem fonte sobe o nível"),
        ("nivel-vazio", "if dos and all(ok is True for ok in dos):", "if all(ok is True for ok in dos):",
         "nível sem critério conta como atendido"),
        ("nivel-pula", "            n = alvo\n        else:\n            break", "            n = alvo",
         "o pilar chega ao 3 com o 2 reprovado"),
        ("fonte-ausente", '    return None, "sem fonte gravada", fonte', '    return True, "sem fonte gravada", fonte',
         "fonte que não existe conta como atendida"),
        ("erro-conta", 'ok, ev, fonte = None, f"erro ao medir', 'ok, ev, fonte = True, f"erro ao medir',
         "critério que quebrou conta como atendido"),
        ("tabela-sem-descricao", "return ok == len(ts) and ts != [],", "return ts != [],", "tabela sem descrição passa"),
        ("coluna-sem-descricao", "return ok == len(cs) and cs != [], f\"{ok} de {len(cs)} colunas", "return cs != [], f\"{ok} de {len(cs)} colunas",
         "coluna sem descrição passa"),
        ("pessoal-sem-tag", "return pii != [] and marcadas == len(pii),", "return pii != [],", "dado pessoal sem a tag passa"),
        ("pessoal-nenhum", "return pii != [] and marcadas == len(pii),", "return marcadas == len(pii),",
         "nenhuma coluna pessoal achada conta como tudo marcado"),
        ("wiki-nao-publicada", "return ws != [] and pub == len(ws),", "return ws != [],", "Wiki por publicar passa"),
        ("tag-faltando", "return ok == len(rs) and rs != [],", "return rs != [],", "job sem tag obrigatória passa"),
        ("doc01-abaixo", 'return float(r["pct_conforme"]) >= float(r["meta_pct"]),', "return True,", "DOC01 abaixo da meta passa"),
        ("gold-sem-chave", "return gold != {} and com == len(gold),", "return gold != {},", "ativo da gold sem chave passa"),
        ("contrato-sem-dono", "    return tem, \"contrato ODCS", "    return True, \"contrato ODCS", "contrato sem dono ou prazo passa"),
        ("sonda-sem-tarefa", "        return not falta, f\"sonda", "        return True, f\"sonda", "conferência diária que não roda passa"),
        ("versao-sem-aprovacao", "return ok == len(vs) and vs != [],", "return vs != [],", "regra sem aprovação passa"),
        ("dimensao-sem-regra", "    return not falta, f\"as {", "    return True, f\"as {", "dimensão do score sem regra passa"),
        ("backlog-aberto", 'return x["estado"] == "feito",', "return True,", "item aberto do backlog conta como feito"),
        ("p0-sem-aprovacao", "if gc.aprovadas(r) and gc.severidade(r)", "if gc.severidade(r)", "P0 só proposta conta (N72)"),
        ("p0-nao-declarada", 'gc.severidade(r) == ("P0", "declarada")', "gc.severidade(r)[1]", "regra sem P0 do dono conta (N72)"),
        ("kpi-incompleto", "return completas == len(k) and donos == len(k),", "return donos == len(k),", "ficha de KPI incompleta passa"),
        ("kpi-sem-dono", "return completas == len(k) and donos == len(k),", "return completas == len(k),", "KPI sem dono passa"),
        ("paridade-parcial", "bool(esperados) and not faltam and nao == 0", "bool(esperados) and nao == 0", "par não medido passa (N71)"),
        ("paridade-diferente", "bool(esperados) and not faltam and nao == 0", "bool(esperados) and not faltam",
         "par com número diferente passa"),
        ("caso-nao-fecha", 'return ok == len(cs) and cs != [], f"caso', 'return cs != [], f"caso', "a pergunta da diretoria não fecha e passa"),
        ("cliente-id", "    return n == 0, f\"a ontologia", "    return True, f\"a ontologia", "cliente_id na ontologia passa"),
        ("prontidao-abaixo", 'ok = ult["score"] >= meta and', "ok =", "prontidão abaixo da meta passa"),
        ("prontidao-sem-historico", " and (len(ps) > 1 or not historico)", "", "nível 3 sem histórico de avaliação"),
        ("painel-de-worktree", 'if not {".claude", ".git"} & set(p.relative_to(RAIZ).parts)]', "]",
         "a cópia de outro worktree conta como painel do projeto"),
        ("painel-com-erro", 'd["paineis"] != [] and erros == 0 and', 'd["paineis"] != [] and', "painel com erro passa"),
        ("painel-interrompido", ' and erros == 0 and not d.get("interrompido"),', " and erros == 0,",
         "conferência interrompida (cota) conta como sem erro"),
        ("painel-nenhum", 'return d["paineis"] != [] and erros', "return erros", "conferência com 0 painéis conta como sem erro"),
        ("genie-abaixo", "return d != [] and ok / len(d) >= META_GENIE,", "return d != [],", "Genie abaixo dos 90% passa"),
        ("scanner-reprovado", 'ok = all(r["maturity"] != "Not Ready" for r in res)', "ok = True", "Genie Not Ready passa"),
        ("apps-demais", "return apps != [] and len(apps) <= 3,", "return apps != [],", "mais de 3 apps passa"),
        ("app-sem-tag", "return com == len(apps),", "return True,", "app sem tag passa"),
        ("conferencia-falha", "return cs != [] and ok == len(cs),", "return cs != [],", "conferência reprovada passa"),
        ("sonda-atrasada", 'ok = n.get("historico_atraso") == "0" and', "ok =", "histórico da conformidade atrasado passa"),
        ("regra-sem-dado", ' and n.get("regras_sem_dados") == "0"', "", "regra sem dado passa"),
        ("sla-sem-job", 'return n.get("jobs_com_sla", 0) >= 1 and', "return", "nenhum job com SLA passa"),
        ("sla-desvio", ' and n.get("desvios_invalidos", 1) == 0, \\', ", \\", "desvio inválido no SLA passa"),
    ]),
    "homologacao": ("powerbi_migracao/homologar.py", [
        ("ficticio-homologa", 'raise SystemExit("estes números são fictícios', 'print("estes números são fictícios', "dado inventado homologa relatório"),
        ("codigo-sempre-zero", "    return 0 if p == HOMOLOGADO else 1", "    return 0", "o comando sai com 0 sem homologar"),
        ("nao-conferido-aprova", 'if any(i["bloqueia"] and i["resultado"] == NAO_CONFERIDO for i in itens) or', "if False or",
         "valor que ninguém conferiu homologa (L41)"),
        ("sem-valor-conclui", ' or not any(i["categoria"] == "valor" and i["resultado"] == APROVADO for i in itens):', ":",
         "homologa sem nenhum valor comparado"),
        ("reprovado-passa", '    if any(i["bloqueia"] and i["resultado"] == REPROVADO for i in itens):', "    if False:", "valor diferente homologa"),
        ("ressalva-vira-limpo", "    if any(i[\"resultado\"] in (REPROVADO, ACEITO) for i in itens):", "    if False:",
         "divergência aceita sai como homologado limpo"),
        ("agente-aceita", ' or not aprovador.eh_pessoa(a.get("aprovado_por")):', ' or not a.get("aprovado_por"):',
         "o próprio agente aceita a divergência"),
        ("ligacao-inventada", "x, None, NAO_CONFERIDO, False, u[\"erro\"]", "x, None, APROVADO, False, u[\"erro\"]", "tabela não achada no catálogo aprovada"),
        ("coluna-sumida-aprovada", 'else REPROVADO) if t["ausentes"] else APROVADO', 'else APROVADO) if t["ausentes"] else APROVADO', "coluna que falta na origem aprovada"),
        ("tempo-barra", "p[\"databricks_ms\"], INFO, False, ev))", "p[\"databricks_ms\"], REPROVADO, True, ev))", "tempo pior vira reprovação de valor"),
        ("baseline-ignorada", 'REPROVADO, False, "a origem mudou desde a baseline', 'APROVADO, False, "a origem mudou desde a baseline',
         "origem que mudou no meio da migração homologa limpo"),
        ("aceite-sem-motivo", 'if not isinstance(a, dict) or not a.get("motivo") or', "if not isinstance(a, dict) or", "aceite sem motivo"),
        ("arredondamento-largo", "return a is not None and b is not None and round(a, _casas(f)) == round(b, _casas(f))",
         "return a is not None and b is not None", "qualquer diferença vira arredondamento e aprova"),
        ("catalogo-mudo-aprova", 'NAO_CONFERIDO, False, f"{obj}: {str(e)[:120]}")', 'APROVADO, False, f"{obj}: {str(e)[:120]}")',
         "catálogo sem resposta conta como descrição igual"),
        ("descricao-nao-chega", "APROVADO if no_html and no_aibi else REPROVADO", "APROVADO", "descrição perdida na migração passa"),
        ("medida-esquecida", "    for n in sorted(em_visual - set(usadas)):", "    for n in []:", "medida do Power BI que não foi migrada passa"),
        ("indicador-ignora-valor", "res = next((r for r in (REPROVADO, NAO_CONFERIDO, ACEITO) if r in rs), APROVADO)", "res = APROVADO",
         "indicador aprovado com valor reprovado"),
        ("dias-diferentes", 'if extra.get("pbi_ultima_data") and', "if False and", "dado de outro dia vira erro de tradução"),
        ("laco-sem-fim", "    return feitas < MAX_RODADAS or mais", "    return True", "o agente refaz para sempre, sem levar ao dono"),
        ("sem-explicacao-some", 'endswith((":migrada", ":formato")) else K.SEM)', 'endswith((":migrada", ":formato")) else K.MUDANCA)', "diferença que ninguém explicou sai como mudança aprovada"),
        ("classe-nao-conferida", '        if a.get("classe"):\n            K.validar(', '        if False:\n            K.validar(', "o aceite leva uma classe que bloqueia, como sem explicação"),
        ("classe-do-dono-ignorada", 'i["classe"] = (a or {}).get("classe") or K.MUDANCA', 'i["classe"] = K.MUDANCA', "a classe que o dono escreveu não vale"),
        ("dia-diferente-nosso", '"dados de dias diferentes": K.AMBIGUO', '"dados de dias diferentes": K.NOSSO', "dado de outro dia vira defeito nosso"),
    ]),
    "classes_diferenca": ("governanca/classes_diferenca.py", [
        ("desconhecida-passa", "return classe not in EXPLICADAS", "return classe in BLOQUEIAM", "classe desconhecida não bloqueia"),
        ("bloqueio-aceito", 'a.get("classe") not in EXPLICADAS:', 'a.get("classe") not in EXPLICADAS + BLOQUEIAM:', "o dono aceita uma diferença sem explicação"),
        ("agente-explica", ' or str(a["aprovado_por"]).strip().lower() in AGENTES', "", "o agente explica a diferença no lugar do dono"),
        ("sem-motivo", 'if not str(a.get("motivo") or "").strip() or', "if", "diferença explicada sem motivo"),
        ("sugere-explicada", "return NOSSO if dobrou else SEM", "return NOSSO if dobrou else MUDANCA", "o código explica sozinho uma diferença sem padrão"),
    ]),
    "comparacao": ("governanca/linhagem_base.py", [
        ("explica-sem-conferir", 'if c != "paridade" and f"{curto}', 'if f"{curto}', "número que não foi comparado sai como explicado"),
        ("dias-somem", 'dif["dias"] = K.SEM', "pass", "dia que só existe de um lado fica sem classe"),
        ("pendente-some", 'dif["paridade"] = K.AMBIGUO', "pass", "paridade pendente fica sem classe"),
        ("erro-some", '    elif r.get("erro"):', "    elif False:", "consulta que falhou fica sem classe"),
        ("registro-sem-conferir", 'K.validar(f"diferencas.yml: {k}", a) for', "a for", "classe que bloqueia, ou assinada pelo agente, vale no registro"),
    ]),
    "dados_ficticios": ("powerbi_migracao/ficticio.py", [
        ("sem-marca", "dados = M.consultar(alvo, executor(con), ficticio=True)", "dados = M.consultar(alvo, executor(con))", "dado inventado sai sem o aviso e vira número de verdade"),
        ("agregada-sem-prova", "igual = _mesmas(certo, veio)", "igual = True", "recomenda a tabela agregada onde o valor muda"),
        ("linhas-a-mais", "(sum(v[i] for v in usadas) for i in (1, 2))", "(sum(v[i] for v in prontas.values()) for i in (1, 2))", "a simulação infla as linhas lidas"),
        ("orfa-demais", "{ORFAS} = 0 THEN", "{ORFAS} > 0 THEN", "quase toda linha aponta para cadastro que não existe"),
        ("parte-maior", 'f"(0.05 + 0.5 * {u})"', 'f"(0.05 + 5 * {u})"', "a parte passa do todo e a taxa passa de 100%"),
        ("destino-livre", "    if destino and not re.fullmatch(", "    if False and not re.fullmatch(", "o destino entra no SQL sem conferência"),
    ]),
    "escopo": ("powerbi_migracao/escopo.py", [
        ("nome-errado-passa", 'if not _sim(v, f"{g}/{n}") and n not in tem[g]:', "if False:", "a pessoa tira um visual com o nome errado e ele vai mesmo assim"),
        ("as-is-corta", '    if e.get("modo") == "parcial":', "    if True:", "o as-is perde visual"),
        ("novo-vira-migrado", '"selecao": None, "acao": None, "novo": True,', '"selecao": None, "acao": None,', "o visual novo conta como migrado do Power BI"),
        ("novo-na-homologacao", "    if not any(v.get(\"novo\") for p in plano[\"paginas\"]", "    if True or not any(v.get(\"novo\") for p in plano[\"paginas\"]", "o que é novo entra na comparação com o Power BI"),
        ("sem-registro", "        tira = lambda p, v, porque: fora.append(", "        tira = lambda p, v, porque: [].append(", "o que ficou de fora some sem aviso"),
    ]),
    "formas": ("powerbi_migracao/motor.js", [
        ("cascata-sem-encadear", "itens.push({ nome: c.nome, mais: extra(k), de: ac, ate: ac + y,", "itens.push({ nome: c.nome, de: 0, ate: y,", "a cascata desenha cada item do zero e o total não fecha"),
        ("percentual-somado", "if (f.t !== 'percentual') itens.push(", "if (true) itens.push(", "a cascata soma percentual e mostra um total que não existe"),
        ("vazio-vira-zero", "const y = s.ys[i]; if (y === null) return;", "const y = s.ys[i] ?? 0;", "a combinação sem dado aparece como zero no mapa de calor"),
        ("corte-calado", "if (ss.length > MAX) {", "if (false) {", "o painel esconde gráficos e não diz"),
        ("meta-de-outro-ponto", "linhas.find((q) => rot(q[ex.nome], ex.f) === cats[u].nome)", "linhas[0]", "o cartão mostra a meta de outro período"),
    ], "powerbi_migracao/testes_formas.py"),
    "formas_painel": ("paineis_html/painel_html.py", [
        ("saldo-na-cascata", """            if k and k["aditividade"] != "aditivo":""", "            if False:", "a cascata soma saldos de dias diferentes"),
        ("cascata-sem-kpi", '            if not k and not w.get("fora_das_fichas"):\n                r.append(achado("H04", onde, f"a cascata', '            if False:\n                r.append(achado("H04", onde, f"a cascata', "a cascata soma um indicador que ninguém disse qual é"),
        ("forma-incompleta", "            if falta:\n", "            if False:\n", "o gráfico sai em branco por falta de um campo"),
        ("meta-fora-do-dado", '"categoria", "coluna", "meta")]', '"categoria", "coluna")]', "a meta aponta para coluna que não existe e o traço some"),
    ]),
    # as travas da revisão independente de 26/12/2026
    "dado_pessoal_saida": ("governanca/padroes_pii.py", [
        ("sem-parte", "if r & PARTE or COLADO", "if COLADO", "CEP e bairro saem no HTML"),
        ("sem-pessoa", "    if r & PESSOA and (r & IDENTIFICA or", "    if False and (r & IDENTIFICA or", "cliente_nome sai no HTML"),
        ("sem-colado", "or COLADO.search(s) or", "or", "NOMECLIENTE sai no HTML"),
        ("sem-nome-completo", "or any(g <= r for g in NOME_DE_GENTE):", "or False:", "nome_completo sai no HTML"),
        ("sem-tabela", "    return bool(tabela and ps", "    return bool(False and ps", "a coluna Nome da tabela de clientes sai no HTML"),
        ("sozinha", "    if sozinho and len(ps) == 1", "    if False and len(ps) == 1", "a coluna Cliente sai no HTML"),
        ("tabela-vira-dado", "    if sozinho and len(ps) == 1", "    if len(ps) == 1", "FROM cliente num SQL passa a ser barrado"),
        ("numero-vira-conta", "^(qtde?|quantidade|total|contagem|pct|percentual|taxa)_", "^(qtde?|quantidade|total|contagem|numero|num|pct|percentual|taxa)_", "numero_documento passa por quantidade"),
        ("pais-vira-pai", '(p,) if p == "pais" else ', "", "o nome do país passa a ser barrado"),
    ]),
    "dado_pessoal_painel": ("paineis_html/painel_html.py", [
        ("so-nome", "or padroes_pii.identifica_pessoa(n, sozinho=not sql) and not padroes_pii.so_conta(n)]", "]", "cliente_nome e CEP passam pelo H06"),
        ("marca-barrada", " and not padroes_pii.so_conta(n)]", "]", "pct_cpf_invalido passa a ser barrado"),
        ("tabela-barrada", "sozinho=not sql", "sozinho=True", "FROM cliente passa a ser barrado"),
        ("sql-solto", '        if pessoais(d.get("sql"), sql=True):', "        if False:", "o SQL que lê dado pessoal passa"),
        ("dado-solto", '            ruins = [c for c in ds.get("colunas", []) if pessoais(c)]', "            ruins = []", "a coluna que voltou com dado pessoal passa"),
    ]),
    "aprovador": ("governanca/aprovador.py", [
        ("agente-composto", "set(ps) <= AGENTES | JUNTO)", "len(ps) == 1)", "Claude Code aprova a própria proposta"),
        ("pessoa-barrada", " and set(ps) <= AGENTES | JUNTO)", ")", "quem se chama Claude não consegue aprovar"),
    ]),
    "aplicar_powerbi": ("powerbi_migracao/mudar.py", [
        ("agente-aplica", "    if not aprovador.eh_pessoa(quem):", "    if not quem:", "o agente aprova a própria proposta"),
        ("reprovada-entra", "    if parecer == R.REPROVADA:", "    if False:", "a mudança que a regressão reprovou entra no projeto"),
        ("parcial-calada", "    if parecer != R.OK and ciente is not True:", "    if False:", "entra sem a pessoa saber o que não foi comparado"),
        ("sem-motor-vale", '        if "DuckDB" not in str(e):\n            raise\n        return R.SEM_PROVA', "        return R.OK", "erro na regressão vira aprovação"),
        ("metade", "                _levar(alvo, [k], a)", "                pass", "arquivo preso deixa o projeto pela metade"),
        ("maiusculo", '    if pasta.suffix.lower() == ".pbip":', '    if pasta.suffix == ".pbip":', "o .PBIP não abre"),
        ("propor-maiusculo", 'if projeto.suffix.lower() == ".pbip"', 'if projeto.suffix == ".pbip"', "o .PBIP não aceita proposta"),
    ], "powerbi_migracao/testes_mudar.py"),
    "mudar_powerbi": ("powerbi_migracao/mudar.py", [
        ("nome-repetido", "            if atual or any(igual(c, nome) for c in m[\"tabelas\"][tab][\"colunas\"]):", "            if False:", "duas medidas com o mesmo nome no modelo"),
        ("campo-inexistente", "        elif not any(igual(n, c) for c in (*ts[t.casefold()][1][\"colunas\"],", "        elif False and not any(igual(n, c) for c in (*ts[t.casefold()][1][\"colunas\"],", "a fórmula cita coluna que não existe e o visual quebra"),
        ("medida-inexistente", "            if n.casefold() not in med:", "            if False:", "a fórmula cita medida que não existe"),
        ("divisao-livre", "            r.append(achado(\"M05\", onde))", "            pass", "divisão por zero chega ao relatório"),
        ("circular", "            if nome.casefold() in depende(m2, nome):", "            if False:", "medida que depende dela mesma"),
        ("sem-dono", 'for k in ("descricao", "formato", "dono") if not str(', 'for k in ("descricao", "formato") if not str(', "indicador entra sem dono"),
        ("sem-ficha", "            if x.get(\"kpi\") not in fic and not", "            if False and not", "indicador sem definição registrada"),
        ("quebra-de-linha", "or re.search(r\"[\\x00-\\x1f\\x7f\\u2028\\u2029]\", v)):", "or False):", "um texto do pedido vira código no modelo"),
        ("campo-ignorado", "        r += [achado(\"M15\", onde, k) for k in x if k not in CAMPOS]", "        r += []", "erro de digitação no pedido é ignorado"),
        ("tempo-sem-data", "    if funcoes & TEMPO and not any(", "    if False and not any(", "acumulado errado, sem tabela de datas"),
        ("em-cima", "    if cima:", "    if False:", "o cartão tampa outro visual"),
        ("fora-da-pagina", "    if larg <= 0 or alt <= 0 or", "    if False and larg <= 0 or", "o cartão fica fora da página"),
        ("alem-do-pedido", "    if fora:\n        raise Barrado([achado(\"M13\"", "    if False:\n        raise Barrado([achado(\"M13\"", "a escrita estraga o arquivo e ninguém vê"),
        ("outra-linha", "        if _sem_as_pedidas(antes[k], a, pedidas) != _sem_as_pedidas(depois[k], d, pedidas):", "        if False:", "muda propriedade de outra medida sem avisar"),
        ("arquivo-a-mais", "incluidos[k]):\n            continue\n        fora.append(f\"arquivo {k}\")", "incluidos[k]):\n            continue", "entra arquivo que ninguém pediu"),
        ("cartao-trocado", "            if campos != [*(", "            if False and campos != [*(", "o cartão mostra outra medida"),
        ("proposta-mexida", "    ruins = [f\"M13: {k} não é o que o pedido gera\" for", "    ruins = [] and [f\"M13: {k} não é o que o pedido gera\" for", "alguém muda a proposta depois da revisão"),
        ("documento-mexido", ".read_text(encoding=\"utf-8\") != texto:", ".read_text(encoding=\"utf-8\") is None:", "a pessoa aprova um texto que não é a mudança"),
        ("sem-aprovacao", "    if not aprovador.eh_pessoa(quem):", "    quem = quem or \"ninguém\"\n    if False:", "a mudança entra sem ninguém aprovar"),
        ("por-cima", "    if carregar(alvo) != a:", "    if False:", "apaga o trabalho de outra pessoa"),
        ("saida-zero", "        print(f\"{e}\\nNada foi escrito.\")\n        return 1", "        print(f\"{e}\\nNada foi escrito.\")\n        return 0", "o CI passa com o pedido barrado"),
        ("pendentes", "    if pendentes(pasta):", "    if False:", "o Power BI descarta a fórmula editada por fora"),
        ("coluna-do-grafico", "                    if not cols[-1]:", "                    if False:", "o gráfico nasce com coluna que não existe"),
        ("nao-filtra", "                    if usa and not usa & filtra(", "                    if False and not usa & filtra(", "o gráfico repete o total e ninguém avisa"),
        ("legenda", "    if estado.get(\"Series\", {}).get(\"projections\"):", "    if False:", "o gráfico com legenda quebra com duas medidas"),
        ("medida-repetida", "    if any(igual(x[\"Property\"], nome) for x in med):", "    if False:", "a mesma medida entra duas vezes no visual"),
        ("eixo-misto", "    mistura = papel == \"Y\" and", "    mistura = False and", "percentual some ao lado de reais"),
        ("incluir-e-mais", "    return a == d and [p[\"field\"] for p in entrou] == medidas_novas", "    return [p[\"field\"] for p in entrou] == medidas_novas", "o visual muda em outra coisa"),
        ("renomear-homonima", "    if homonima:", "    if False:", "troca a coluna no lugar da medida"),
        ("renomear-preso", "    if presos:", "    if False:", "coluna calculada ou perspectiva quebra"),
        ("renomear-sobra", "        if sobra and not igual(velho, novo):", "        if False:", "o visual aponta para o nome antigo"),
        ("renomear-texto", "        if x[\"n\"] is None or not igual(x[\"n\"], velho):", "        if x[\"n\"] is None:", "troca outra medida na fórmula"),
        ("renomear-outra-tabela", " and not igual(dona, tabela) else", " and False else", "troca a coluna de outra tabela"),
        ("renomear-junto", "        if x.get(\"acao\") == \"renomear\" and len(ped[\"mudancas\"]) > 1:", "        if False:", "a revisão mistura renomear com outra mudança"),
        ("renomear-alem", "    if ped[\"mudancas\"][0][\"acao\"] == \"renomear\":\n        return alem", "    if ped[\"mudancas\"][0][\"acao\"] == \"renomear\":\n        return [] and alem", "o renomear muda outra coisa sem avisar"),
        ("numero-mudado", ", parse_float=lambda s: f\"\\x01{s}\\x01\")", ")", "o arquivo volta com números reescritos"),
    ], "powerbi_migracao/testes_mudar.py"),
    "cartao_painel": ("paineis_html/painel_html.py", [
        ("nulo-vira-parcial", "return (None if any(l[c] is None for l in ls) else sum(l[c] for l in ls)), None", "return sum(l[c] or 0 for l in ls), None", "a soma do que veio sai como total"),
        ("linha-ausente-calada", "    if not faltam:\n", "    if True:\n", "o cartão soma sem a linha que não veio e não avisa"),
        ("nulo-calado", "    if n:\n        return f\"Falta o valor", "    if False:\n        return f\"Falta o valor", "o cartão sai Incompleto sem dizer por quê"),
        ("ultimo-nulo-calado", "        if ls[-1][c] is None:\n", "        if False:\n", "o último valor vazio não é avisado"),
        ("comparacao-some", 'return "Sem comparação: a linha anterior veio sem valor." if', 'return "" if', "a comparação some sem explicação"),
        ("aviso-fora-da-tela", "                if aviso:\n", "                if False:\n", "o aviso é calculado e não chega ao painel"),
        ("aviso-apagado-passa", '            if avisos.get(wid, "") != ', '            if False and avisos.get(wid, "") != ', "alguém apaga o aviso do HTML e o conferir aprova"),
        ("travessao-no-lugar", '{"Incompleto" if v is None else ', '{"" if v is None else ', "o cartão sai sem dizer que está incompleto"),
    ]),
    "regressao_powerbi": ("powerbi_migracao/regressao.py", [
        ("quebrou-calado", '"difs": quebrou + difs}', '"difs": difs}', "fórmula trocada sem pedido, que não dá para calcular, sai como parcial"),
        ("linha-com-numero-alheio", "            solto = SOLTA                   #", "            pass                            #", "linha que levava o número de quem não mudou some como consequência"),
        ("corte-pela-medida", 'and not (x.get("corta") or y.get("corta")) and', "and", "filtro pela medida mudada reprova sem motivo"),
        ("rename-e-intrusa", "renomeada(a[n]) != _limpa(d[n])", "_limpa(a[n]) != _limpa(d[n])", "renomear vira fórmula trocada"),
        ("um-relatorio-so", "for x in rb if x in ra]\n    vazio", "for x in rb[:1] if x in ra]\n    vazio", "a mudança que só aparece no outro relatório da pasta não é vista"),
        ("sem-explicacao-calada", "grupo.get(m[0], SOLTA)", "grupo.get(m[0], LIGADA)", "o que ninguém pediu sai como consequência"),
        ("tudo-e-pedido", "mexidas = set(pedidas) if pedidas is not None else", "mexidas = set(pedidas) if False else", "fórmula mudada por engano vira mudança pedida"),
        ("sem-dependentes", "r = {n: LIGADA for n in d if chaves & M.depende(depois, n)}", "r = {}", "quem depende da medida reprova sem motivo"),
        ("visual-sumiu", '            dif(a[k]["titulo"], "o visual", SOLTA', '            (lambda *x: x)(a[k]["titulo"], "o visual", SOLTA', "visual apagado passa"),
        ("relatorio-sumiu", 'any(r["modelo"] for r in rs)', "False", "relatório ou medida que some passa"),
        ("aprova-sem-numero", '    if not any(r["visuais"] for r in rs):', "    if False:", "nada foi comparado e o parecer aprova"),
        ("parcial-vira-ok", "    return PARCIAL if any(", "    return OK if any(", "visual que não deu para calcular some do parecer"),
        ("vazio-e-comparado", '        if y["medidas"] and not algum:', "        if False:", "visual sem valor conta como conferido"),
        ("linha-que-some", "        if so:\n", "        if False:\n", "linha que some do visual não é vista"),
        ("total-de-fora", 'for parte in ("dataset", "total"):', 'for parte in ("dataset",):', "o total da tabela muda e ninguém vê"),
        ("rotulo-de-fora", '            if v.get("sub_coluna"):', "            if False:", "o texto do cartão muda e ninguém vê"),
        ("renome-como-sumico", "if nomes.get(n, n) not in mb]", "if n not in mb]", "renomear reprova sem motivo"),
        ("outro-tipo", '    if estrutura(ia["modelo"]) != estrutura(ib["modelo"]):', "    if False:", "compara números de dados diferentes"),
        ("eixo-trocado", '        if (x["filtros"], x["chaves"]) != (y["filtros"], y["chaves"]):', "        if False:", "visual com outro eixo é comparado como se fosse o mesmo"),
        ("tolerancia-larga", "<= 1e-9 * max", "<= 1e-3 * max", "diferença pequena passa como igual"),
        ("sem-aviso-de-ausente", "for m in sorted(alvo - vistas)]", "for m in []]", "a pessoa acha que a medida foi comparada"),
        ("saida-zero", "    return 1 if r[\"parecer\"] in (REPROVADA, SEM_PROVA) else 0", "    return 0", "o CI passa com regressão"),
    ], "powerbi_migracao/testes_regressao.py"),
    "melhorias_powerbi": ("powerbi_migracao/melhorias.py", [
        ("agente-aprova", "if not aprovador.eh_pessoa(por):", "if not por:", "o agente aprova a própria proposta"),
        ("recusa-sem-motivo", 'if d["decisao"] == "recusada" and not', "if False and not", "ninguém sabe por que foi recusada"),
        ("feita-sem-evidencia", 'if d["decisao"] == "feita" and not', "if False and not", "vira afirmação sem prova"),
        ("nao-lido-vira-resolvido", "return NAO_LIDA if not foi_lido else", "return", "a leitura que falhou fecha as melhorias"),
        ("catalogo-pela-metade", 'else x["catalogo_completo"]', 'else x["catalogo"]', "perder a permissão conta como resolver"),
        ("sumico-calado", 'RESOLVIDA if decisao == "aprovada" else SUMIU', "RESOLVIDA", "mudança que ninguém decidiu passa por melhoria feita"),
        ("feita-basta", "return VOLTOU if quando > feita", "return RELER if quando > feita", "dizer que fez basta, mesmo com o item na leitura"),
        ("releitura-antiga", "if quando > feita", "if quando", "a leitura de antes acusa o que acabou de ser feito"),
        ("sem-prova-vira-acusacao", "or not TIPOS[i][1]:", "or False:", "acusa o que a origem nunca mostraria"),
        ("so-no-novo", 'if feita.get("no_novo") or', "if", "acusa a origem pelo que foi resolvido no relatório novo"),
        ("feita-sem-aprovar", 'if dec.get(k) != "aprovada":', "if False:", "o que ninguém aprovou consta como feito"),
        ("aprova-o-recusado", 'if verbo == "feita" else (DECIDIR,)) for it', 'if verbo == "feita" else (DECIDIR, RECUSADA)) for it', "aprovar o resto derruba a recusa"),
        ("item-fora-da-leitura", "for it in alvo if it not in podem]", "for it in alvo if False]", "aprova item que não existe"),
        ("apaga-historico", '{"decisoes": antes + novas}', '{"decisoes": novas}', "a decisão anterior some"),
        ("troca-a-oficial", "(n in minhas, n not in usadas, n.casefold())", "(n in minhas, n in usadas, n.casefold())", "a conta sai da medida que o relatório usa"),
        ("apaga-rascunho", "    if f.exists():\n        _erro(f\"{PEDIDO}", "    if False:\n        _erro(f\"{PEDIDO}", "o texto que a pessoa preencheu se perde"),
        ("saida-zero", "return 1 if n[VOLTOU] else 0", "return 0", "o comando passa com melhoria dita feita que não foi"),
    ], "powerbi_migracao/testes_melhorias.py"),
    "linha_repetida": ("paineis_html/painel_html.py", [
        ("repetida-aceita", "            if rep:\n                r.append(achado(\"H16\"", "            if False:\n                r.append(achado(\"H16\"", "a linha repetida soma duas vezes e a queda vira alta (23/12)"),
        ("so-a-identica", "tuple(l[i] for i in pos) for l in", "tuple(l) for l in", "a mesma parte com dois valores diferentes passa"),
        ("chave-ignorada", "    if chave:\n        chave = [chave]", "    if False:\n        chave = [chave]", "o painel de grão mais fino, declarado, é barrado"),
        ("chave-com-valor", "if c not in ds[\"colunas\"] or c in valores]", "if c not in ds[\"colunas\"]]", "pôr o valor na chave esconde a repetição"),
        ("ano-numerico", "if c in eixos or any(", "if any(", "eixo com ano em número é barrado sem motivo"),
        ("numero-como-texto", "        eixos |= {c[\"coluna\"] for", "        eixos |= set() and {c[\"coluna\"] for", "tabela com a versão da regra é barrada sem motivo"),
        ("dataset-sem-uso", "    if not usos:", "    if False:", "o modelo executivo é barrado por uma tabela que não mostra"),
        ("conferir-aprova", "    ruins += [f\"H16: dataset", "    ruins += [] and [f\"H16: dataset", "o painel antigo, já desenhado com repetição, é aprovado"),
        ("dado-mexido-passa", "ds[\"hash\"] != hash_linhas(ds[\"linhas\"])]", "False]", "o dado muda depois da consulta e ninguém vê"),
    ]),
    "tempo_e_texto": ("paineis_html/painel_html.py", [
        ("cartao-na-ordem-do-sql", "    ls = no_tempo(ls)\n    return ls[-1][c]", "    return ls[-1][c]", "com ORDER BY invertido, o cartão mostra o mês mais antigo (31/12)"),
        ("aviso-na-ordem-do-sql", "        ls = no_tempo(ls)\n        if ls[-1][c] is None:", "        if ls[-1][c] is None:", "o aviso do cartão olha o mês errado"),
        ("grafico-ao-contrario", "? bruto : noTempo(bruto)", "? bruto : bruto", "a linha do tempo sai de trás para a frente"),
        ("dica-com-html", "'<b>' + seguro(rot(titulo))", "'<b>' + (rot(titulo))", "um nome do banco roda código na dica"),
        ("legenda-com-html", "'\"></i>' + seguro(s.nome) + '</span>').join('');", "'\"></i>' + s.nome + '</span>').join('');", "um nome do banco roda código na legenda"),
        ("tabela-com-html", "${seguro(fmt(l[c.coluna]", "${String(fmt(l[c.coluna]", "um nome do banco roda código ao abrir a tabela"),
        ("cabecalho-com-html", "${seguro(c.rotulo || c.coluna)}", "${c.rotulo || c.coluna}", "o nome da coluna roda código"),
        ("pilha-de-media", "if c in fic and not soma_itens(w, c, fic):", "if False:", "a pilha soma ticket médio"),
        ("sem-ficha-soma", "if ks else declarado is True", "if ks else True", "coluna que ninguém descreveu vira total"),
        ("uma-ficha-basta", "return all(k[\"aditividade\"]", "return any(k[\"aditividade\"]", "o kpi do widget esconde a coluna que não se soma"),
    ]),
    "tempo_react": ("paineis_html/appkit_modelo/formato.ts", [
        ("cartao-react-na-ordem-do-sql", "const ord = noTempo(ls);", "const ord = ls;", "o app React mostra o mês mais antigo"),
    ], "paineis_html/painel_html.py"),
    "galeria_contas": ("paineis_html/galeria.py", [
        ("soma-com-buraco", "None if any(v is None for v in c) else sum(c)", "sum(v or 0 for v in c)", "faixa que não veio vira zero, e as outras parecem maiores"),
        ("nao-fecha-calado", "> abs(v) * 0.005:", "> abs(v) * 5:", "o cartão e a soma das faixas discordam e ninguém avisa"),
        ("um-mes-basta", 'if c["faixas"] and len(c["x"]) >= 2', 'if c["faixas"]', "o filme de atraso aparece sem ter o que comparar"),
        ("qualquer-serie", 'if c["faixas"] and len', 'if len', "forma de pagamento vira faixa de atraso"),
        ("faixa-fora-de-ordem", "itens = [i for _, i in sorted(zip(pos, itens))]", "itens = itens[::-1]", "a escala de cor deixa de seguir o atraso"),
        ("negativo-na-fila", 'and x[v["coluna"]] > 0), key', '), key', "valor negativo entra na conta do acumulado"),
        ("fila-ao-contrario", 'key=lambda x: -x[v["coluna"]])', 'key=lambda x: x[v["coluna"]])', "a fila manda começar pelo menor"),
        ("ignora-o-pedido", 'key=lambda x: -len(x["por"]))', 'key=lambda x: 0)', "a sugestão não olha o que a pessoa escreveu"),
        ("sugere-sem-dado", "for n in MODELOS if n in disponiveis]", "for n in MODELOS]", "o agente oferece um modelo que a base não preenche"),
        ("variacao-com-buraco", "None not in c[\"somas\"] and all(v >= 0", "all((v or 0) >= 0", "a conta da variação quebra com mês incompleto"),
        ("passo-errado", "[passo(k, k + 1) for k in range(ult)]", "[passo(0, k + 1) for k in range(ult)]", "o passo de um mês mostra a mudança de vários"),
        ("esquece-a-queda", "max(ps, key=lambda p: abs(p[\"valor\"]))", "max(ps, key=lambda p: p[\"valor\"])", "a maior queda não é citada como causa"),
        ("soma-saldo", '.get("aditividade") == "aditivo" and fic.get(y, fic[w["kpi"]])["aditividade"] == "aditivo" and', '.get("aditividade") and', "a página soma saldo de meses diferentes"),
        ("desvio-trocado", "None if a is None or b is None else a - b", "None if a is None or b is None else b - a", "abaixo da meta aparece como acima"),
        ("meta-vazia-calada", "if len(ok) < len(ls):", "if False:", "o mês sem meta some sem aviso"),
        ("safra-sem-ordem", "key=lambda l: str(l[x]))\n        if len(ls) < 3", "key=lambda l: -l[y])\n        if len(ls) < 3", "a safra sai fora da ordem do tempo"),
        ("corrida-de-faixas", 'if not c["faixas"] and len(c["x"]) >= 3', 'if len(c["x"]) >= 3', "faixa de atraso vira corrida"),
        ("tendencia-ao-contrario", "            ls = P.no_tempo(P.linhas_dict(dados[\"datasets\"][w[\"dataset\"]]))\n            if sum(", "            ls = P.linhas_dict(dados[\"datasets\"][w[\"dataset\"]])\n            if sum(", "a tendência sai de trás para a frente"),
        ("media-vira-parte", " or not P.soma_itens(w, y, fic, w.get(\"somavel\")):", ":", "média por faixa vira parte de um total que não existe"),
        ("media-na-fila", " and (f == \"texto\" or P.soma_itens({}, c[\"coluna\"], fic, c.get(\"somavel\")))]", "]", "a fila soma ticket médio entre produtos (31/12)"),
        ("biblioteca-trocada", 'if hashlib.sha256(b).hexdigest() != ECHARTS["sha256"]:', "if False:", "entra na página um arquivo que ninguém conferiu"),
    ], "paineis_html/testes_galeria.py"),
    "galeria_na_tela": ("paineis_html/galeria_web/galeria.js", [
        ("abre-sem-dado", "return MS[n] && MS[n].dados ? n : null;", "return MS[n] ? n : null;", "o endereço abre um modelo sem dado e a página quebra"),
        ("apagado-clicavel", "} else b.disabled = true;", "}", "o modelo sem dado parece pronto"),
        ("eixo-que-pula", "max: mini ? maior : maior * 1.08", "max: Math.max(...c.valores.map((l) => l[0])) / 2", "a barra passa do eixo e o filme engana"),
        ("filme-sem-fim", "if (k >= fim) para(); }, 1100)", "}, 1100)", "o filme passa do último mês"),
        ("nulo-vira-zero", "if (v === null || v === undefined) return '—';", "v = v || 0;", "o vazio aparece como zero"),
        ("dica-com-html", "`${seguro(p.name)}: <b>", "`${p.name}: <b>", "um nome do banco roda código na dica do mapa"),
        ("dica-da-cascata", "`${seguro(nomes[q.dataIndex])}: <b>", "`${nomes[q.dataIndex]}: <b>", "um nome do banco roda código na dica da cascata"),
        ("cascata-solta", "chao.push(Math.min(ac, ac + v))", "chao.push(ac)", "a parte que cai é desenhada no lugar errado"),
        ("regua-que-muda", "{ max: Math.max(...c.valores.flat()), show: false }", "{ show: false }", "a barra da corrida muda de tamanho sem o valor mudar"),
        ("safra-presa", "base_ = base_ === i ? null : i;", "base_ = i;", "não há como desfazer a comparação"),
        ("meta-some", "data: d.meta, z: 5", "data: [], z: 5", "a barra aparece sem a meta"),
        ("cascata-apertada", "innerWidth < 620", "false", "no celular, os números da cascata se sobrepõem"),
        ("numero-ilegivel", "claro(h) > 0.179 ? '#000000' : '#ffffff'", "claro(h) > 0.179 ? '#ffffff' : '#000000'", "número claro em cor clara no mapa das faixas"),
        ("sugestao-diferente", "ps.filter((p) => MS[n].palavras.some((r) => p.startsWith(r)))", "ps.filter((p) => MS[n].palavras.includes(p))", "a tela sugere um modelo e o agente, outro"),
    ], "paineis_html/testes_galeria.py"),
    "cartao_react": ("paineis_html/appkit_modelo/formato.ts", [
        ("nulo-vira-zero", "    if (nulos) return", "    if (false) return", "o app React soma o vazio como zero"),
        ("linha-ausente-calada", "  if (!faltam.length) return '';", "  if (true) return '';", "o app React não avisa a linha que não veio"),
    ], "paineis_html/painel_html.py"),
    "mapa": ("powerbi_migracao/mapa.py", [
        ("ausente-vira-achada", "    if nao:\n        return NAO_ACHADA", "    if False:\n        return NAO_ACHADA", "tabela que ninguém achou sai como se estivesse no catálogo"),
        ("sem-ler-achada", "    if cat is None:\n        return NAO_CONFERIDA", "    if cat is None:\n        return UC", "sem olhar o catálogo, diz que está lá"),
        ("outro-workspace", '    if cat.get("mesmo_workspace") is False:\n        return NAO_CONFERIDA', '    if False:\n        return NAO_CONFERIDA', "o nome igual em outro workspace vale como achado"),
        ("catalogo-velho", "    if any(x not in lidos for x in objs):", "    objs = [x for x in objs if x in lidos]\n    if False:", "a tabela nova vale pelo catálogo antigo"),
        ("odbc-fora", 'con == "desconhecido" or con in PODE_SER_DATABRICKS', 'con == "desconhecido"', "tabela do Databricks lida por ODBC sai como fora dele"),
        ("coluna-calada", '    if tc.get("ausentes"):', "    if False:", "a coluna que falta no catálogo não é dita"),
        ("chave-composta", "    if fb.lower() in pk:\n        return COMPOSTA", "    if fb.lower() in pk:\n        return CHAVE", "a relação que repete linha sai como conferida"),
        ("fk-de-outra", ' and f["referencia"].lower() == ob[0].lower()', "", "a relação declarada para outra tabela vale para esta"),
        ("sem-chave-calada", '    return SEM_CHAVE, f"a chave', '    return CHAVE, f"a chave', "relação sem chave nenhuma sai como conferida"),
        ("so-filtro", "    return dict(out), filtro - set(out)", "    return dict(out), set()", "a tabela usada só em filtro é dada como sem uso"),
        ("formula-nao-lida", "            out |= set(citadas(", "            set(citadas(", "a tabela de uma fórmula que o tradutor não lê é dada como sem uso"),
        ("parametro-sem-uso", ' and not t["param_campo"]]', "]", "manda tirar um parâmetro de campo que a página usa"),
        ("solta-calada", '"solta": n not in ligadas', '"solta": False and n not in ligadas', "a tabela sem relação não é apontada"),
        ("codigo-na-pagina", "{Q._json(dados)}", "{json.dumps(dados, ensure_ascii=False)}", "o título de um visual vira código na página"),
    ]),
    "ponte": ("powerbi_migracao/ponte.py", [
        ("com-filtro", "linhas, cols = M._todos(bruto),", "linhas, cols = M._todos(bruto) if len(bruto['colunas']) > 1 else [bruto['linhas'][0][1:]],", "o número de um filtro vira o total"),
        ("reprovado-passa", "    if p == H.REPROVADO_P:", "    if False:", "número reprovado na homologação vira slide"),
        ("sem-homologar-calado", 'p, "NÚMEROS AINDA NÃO HOMOLOGADOS"', 'p, "números do Power BI"', "ninguém sabe que o número não foi conferido"),
        ("mes-aberto", "                    abertos[chave] = ini", "                    pass", "o mês pela metade vira queda"),
        ("motivo-calado", '                fora.append(f"{onde}: {e}")\n', "                pass\n", "o visual some sem dizer"),
        ("regra-do-painel", "            if erros:", "            if False:", "nome de cliente vai ao slide"),
        ("cada-um-a-sua-parte", '    if plano.get("por_pessoa"):', "    if False:", "quem recebe não sabe que vê o dado de todos"),
        ("dois-lados", "                if ditos.get(c, s) != s:", "                if False:", "subir e descer ao mesmo tempo"),
        ("em-branco", "EM_BRANCO if x is None and i in cortes else x", "x", "o item sem nome sai como None"),
        ("filtro-calado", "    origem += recorte(plano, lidos)\n", "", "o slide não bate com o Power BI e ninguém sabe por quê"),
        ("filtro-pessoal", "[(Q._escolha_magra(e), e) for", "[(e, e) for", "o CPF do filtro salvo vai ao rodapé"),
        ("repetido", "            if igual in vistos:", "            if False:", "o mesmo cartão sai várias vezes"),
    ]),
    "apresentacao_migrada": ("paineis_html/apresentacao.py", [
        ("ficha-alheia", "P.fichas() if proprio else {}", "P.fichas()", "o relatório de outra empresa ganha a definição deste projeto"),
        ("direcao-alheia", '(DIRECAO.get(k.get("id") or c) if proprio else None)', 'DIRECAO.get(k.get("id") or c)', "conquista por uma direção que ninguém disse"),
        ("aberto-comparado", "        if n in aberto:", "        if False:", "o período pela metade é comparado com um inteiro"),
    ], "powerbi_migracao/ponte.py"),
    "apresentacao": ("paineis_html/apresentacao.py", [
        ("sugere-com-erro", "    sem_erro(spec, dados)\n    return sorted(", "    return sorted(", "a linha repetida vira conselho de conquista"),
        ("sugerir-sai-ok", 'sys.exit(f"sem sugestão: {e}")', 'return print(f"sem sugestão: {e}")', "quem chama acha que a sugestão deu certo"),
        ("conquista-falsa", '        if i["favor"] is not quer_bom:', "        if False:", "a apresentação exalta um indicador que piorou"),
        ("meta-falsa", "        if bateu(i, meta) is not quer_bom:", "        if False:", "diz que bateu a meta sem ter batido"),
        ("meta-sem-fonte", 'if meta is not None and not (fonte_meta or "").strip():', "if False:", "meta inventada entra no slide"),
        ("numero-na-fala", "if mensagem and P.NUMERO_SOLTO.search(mensagem):", "if False:", "número escrito à mão aparece como se fosse do dado"),
        ("direcao-adivinhada", '    if not i["sentido"]:', "    if False:", "chama de bom ou ruim sem saber"),
        ("pouco-historico-normal", "    if len(base) < MIN_BASE:", "    if len(base) < 1:", "três pontos bastam para declarar fora do padrão"),
        ("saldo-somado", 'if cortes and k.get("aditividade") == "aditivo":', "if cortes:", "soma itens de um indicador que não se soma"),
        ("eixo-calado", "if ys and min(ys) >= max(ys) * 0.6 > 0", "if False", "o eixo cortado exagera a mudança sem aviso"),
        ("total-parcial", "None if ausente[t] else sum(v for s in grupos.values() for v in s[t])", "sum(v for s in grupos.values() for v in s.get(t, []) if v is not None)",
         "a soma parcial sai como total do período (22/12)"),
        ("linha-que-nao-veio", "if None in s.get(t, [None])]", "if None in s.get(t, [0])]", "item sem linha no período não conta como ausente (22/12)"),
        ("anterior-incompleto", "incompleto = None in ys[-2:]", "incompleto = None in ys[-1:]", "compara com um período anterior incompleto (22/12)"),
        ("incompleto-aceito", '    if i["incompleto"]:\n        raise Recusa("A07"', '    if False:\n        raise Recusa("A07"', "alerta ou conquista com dado faltando (22/12)"),
        ("buraco-vira-variacao", "for a, b in zip(ys, ys[1:]) if a is not None and b is not None]", "for ys in [[y for y in ys if y is not None]] for a, b in zip(ys, ys[1:])]",
         "o buraco vira uma variação de dois períodos (22/12)"),
        ("cartao-calado", "            if falta:\n                cs.append", "            if falta and False:\n                cs.append", "o cartão ignora o valor ausente (22/12)"),
        ("cartao-sem-linha", "        if tot:\n            return", "        if False:\n            return", "o cartão soma sem a linha que não veio (22/12)"),
        ("grafico-calado", 'else "") + nota_de_falta(b, w))', 'else ""))', "a barra empilhada perde um pedaço sem aviso (22/12)"),
        ("destaque-calado", '{t(ruim, "Piorou")}</div>{av}', '{t(ruim, "Piorou")}</div>', "a diretoria não vê o que ficou de fora (22/12)"),
        ("indice-ausente", "    if not idx.exists():\n        ruins.append", "    if not idx.exists():\n        (lambda x: x)", "o conferir aprova a pasta sem índice (22/12)"),
        ("indice-quebrado", '    elif idx.read_text(encoding="utf-8") != indice(spec, esc):', "    elif False:", "o conferir aprova índice com link quebrado (22/12)"),
        ("conferir-cego", "        sys.exit(1 if ruins else 0)", "        sys.exit(0)", "o comando aprova apresentação adulterada"),
        ("dado-mexido", "    ruins += P.dado_mexido(dados)", "    ruins += []", "o dado muda depois da consulta e o conferir aprova (23/12)"),
    ]),
    "formas_plano": ("powerbi_migracao/desenho.py", [
        ("troca-sem-aviso", "        if t in EM_OUTRA_FORMA:\n            notas.append(", "        if t in EM_OUTRA_FORMA:\n            (lambda x: x)(", "a forma muda no AI/BI e ninguém avisa"),
        ("tendencia-sem-ordem", 'if base["tipo"] == "tendencia":\n            ordem', 'if False:\n            ordem', "o número grande deixa de ser o do último período"),
        ("detalhe-some", 'if base["tipo"] == "cascata" and (any(p == "serie"', 'if base["tipo"] == "cascata" and (any(p == "nada"', "a cascata com detalhamento sai como igual e mistura os itens"),
        ("cascata-versao-antiga", '{"version": 3, "widgetType": "waterfall"', '{"version": 1, "widgetType": "waterfall"', "a cascata sai no AI/BI na versão que a skill oficial deixou de usar (25/12)"),
    ], "powerbi_migracao/testes_formas.py"),
    "paineis_versoes": ("governanca/paineis.py", [
        ("versao-antiga", '"box": 3, "waterfall": 3,', '"box": 1, "waterfall": 1,', "o portão cobra a versão antiga da cascata e do box (25/12)"),
        ("funil-antigo", '"sankey": 1, "funnel": 3,', '"sankey": 1, "funnel": 1,', "o portão cobra a versão antiga do funil (25/12)"),
        ("versao-livre", '            if tipo not in VERSOES or VERSOES[tipo] != spec.get("version"):', '            if tipo not in VERSOES:', "widget na versão errada passa (25/12)"),
    ]),
    "assessment": ("powerbi_migracao/assessment.py", [
        ("baseline-reescrita", "    if nova_baseline or vazia or not fb.exists():", "    if True:", "cada leitura vira a baseline e a deriva some"),
        ("baseline-sem-modelo", "if nova_baseline or vazia or", "if nova_baseline or", "a leitura sem modelo vira baseline, e o modelo que chega depois parece mudança"),
        ("assinatura-cega", '        if base["assinatura"][k] != agora["assinatura"][k]:', "        if False:", "fórmula trocada sem mudar a contagem passa"),
        ("joins-dois-sentidos", '"dois sentidos": sum(r["dois_lados"] for r in rs)', '"dois sentidos": 0', "join nos dois sentidos some dos big numbers"),
        ("joins-inativos", '"inativos": sum(not r["ativa"] for r in rs)', '"inativos": 0', "join inativo some dos big numbers"),
        ("complexo-vira-simples", 'if fs & (FUNCOES["iteradores"] | FUNCOES["tabela virtual"]) or cadeia > 2 or len(fs) > 5:', "if False:",
         "indicador com iterador conta como simples"),
        ("abertura-soma", '"databricks_ms": max(a_db) if a_db else None', '"databricks_ms": sum(a_db) if a_db else None',
         "a abertura da página soma consultas que correm juntas"),
        ("ganho-inventado", "ganho = lambda p, d: round(100 * (p - d) / p) if p and d is not None else None",
         "ganho = lambda p, d: round(100 * ((p or 0) - (d or 0)) / (p or 1))", "ganho sem o tempo do Power BI"),
        ("ganho-de-pagina-sem-par", "for p in (dois or pags) if p[k] is not None", "for p in pags if p[k] is not None", "o ganho soma páginas que só um dos lados mediu"),
        ("ganho-de-visual-sem-par", "pares = [p for p in pares if None not in p] or pares ", "pares = pares ", "a página compara visuais diferentes dos dois lados"),
        ("rls-sem-melhoria", '    if m.get("papeis"):\n        mel("seguranca-por-linha"', '    if False:\n        mel("seguranca-por-linha"', "RLS sem a recomendação de recriar no Unity Catalog"),
        ("pessoal-sem-melhoria", "    if pess:\n        mel(", "    if False:\n        mel(", "coluna de dado pessoal sem a recomendação da tag"),
        ("melhoria-fora-de-ordem", "    o.sort(key=lambda x: (PRIORIDADE[x[\"prioridade\"]], x[\"area\"]))", "", "melhoria de prioridade baixa antes da alta"),
        ("guia-nao-lido-aprova", '    if not (m.get("ajustes") or {}).get("lidos"):\n        return None', '    if not (m.get("ajustes") or {}).get("lidos"):\n        return []',
         "arquivo que não deixou ler os modos sai como sem nada a apontar (L41)"),
        ("guia-integridade-acusa", 'if r.get("integridade") is False and', 'if not r.get("integridade") and', "integridade que não deu para ler vira acusação"),
        ("guia-integridade-em-import", '            if "directquery" in ms and ms <= {"directquery", "dual"}:', "            if True:", "cobra integridade de join que não vai ao Databricks"),
        ("guia-dual-acusada", 'if _modo(m, r["para"][0]) == "directquery" and', "if", "dimensão que já é Dual é apontada"),
        ("guia-padrao-ignorado", ' or (m.get("ajustes") or {}).get("modo_padrao") or "import"', ' or "import"', "tabela que herda o DirectQuery do modelo passa por Import"),
        ("guia-incremental-ignorada", 'and not ts[t].get("incremental") ', "", "fato com atualização incremental é apontado"),
        ("guia-botao-ignorado", '.lower() == "applyallslicers"', '.lower() == "x"', "página que já tem o botão de aplicar é apontada"),
        ("guia-orfas-caladas", '    if j.get("integridade assumida"):', "    if False:", "linhas órfãs escondidas no Power BI não viram risco"),
        ("guia-muda-baseline", 'if k not in ("integridade", "um_para_um")}', "}", "toda baseline antiga passa a acusar mudança"),
        ("html-sem-trava", "<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'; style-src 'unsafe-inline'\">", "",
         "a página da observabilidade perde a trava de conteúdo"),
    ]),
    "catalogo_uc": ("powerbi_migracao/catalogo_uc.py", [
        ("nao-achado-passa", 'all(o["achado"] and not o["linhagem_erro"] for o in r["objetos"].values())', "True", "tabela não achada no catálogo conta como ligada"),
        ("sem-permissao-vira-sem-origem", 'return {}, str(e)[:160]\n    for nivel', "return {}, None\n    for nivel", "linhagem sem permissão aparece como tabela sem origem"),
        ("vazio-completo", 'return bool(r["objetos"]) and', "return", "modelo sem tabela no Databricks passa por ligado"),
        ("coluna-sumida", "return sorted({ren.get(f, f) for f in fs if ren.get(f, f).lower() not in tem})", "return []", "coluna que sumiu da origem passa"),
        ("renome-ignorado", 'ren = (t.get("origem") or {}).get("renomes") or {}', "ren = {}", "coluna renomeada no Power Query aparece como sumida"),
        ("dimensao-vira-medida", 'if meta.get("metric_view.type") == "measure":', "if True:", "dimensão da metric view vira medida candidata"),
        ("pessoal-sem-tag", 'g is not None and "dado_pessoal" not in g', "False", "dado pessoal sem a tag no catálogo passa calado"),
        ("tag-nao-lida", 'g is not None and "dado_pessoal" not in g', '"dado_pessoal" not in (g or {})', "tag que não deu para ler vira acusação"),
        ("contagem-vira-pessoal", " and not M.padroes_pii.so_conta(coluna)", "", "contagem de CPF inválido é apontada como dado pessoal"),
        ("outro-workspace", 'if r["mesmo_workspace"] is False:', "if False:", "tabela de outro workspace passa pela mesma"),
        ("queda-vira-ausencia", "    if f:\n        raise f from None", "    if False:\n        raise f from None", "a conexão cai, e as tabelas aparecem como não achadas"),
        ("corte-calado", "                        cortou = True", "                        cortou = False", "linhagem cortada no limite parece completa"),
    ]),
    "conexao": ("governanca/conexao.py", [
        ("insiste-no-login", 'if f.tipo != "conexao" or not repetir', "if not repetir", "login vencido ou cota esgotada ficam tentando, e a pessoa espera à toa"),
        ("repete-a-genie", " or not repetir or vez", " or vez", "a pergunta vai duas vezes à Genie e gasta a cota em dobro"),
        ("consulta-orfa", "        _parar_no_databricks(ident)\n        raise", "        raise", "a tela desiste, e a consulta segue gastando a cota"),
        ("cancela-sem-numero", "prazo=TEMPO_RESULTADO, folga=FOLGA)", "prazo=TEMPO_RESULTADO)", "quem cancela logo depois do envio não para a consulta, e ela gasta a cota até o fim"),
        ("envio-que-espera", '"wait_timeout": "0s"}', '"wait_timeout": "10s"}', "o envio segura o número da consulta por até 10 s, e o cancelar não tem o que parar"),
        ("resultado-pela-metade", "if man.get(\"truncated\") or (total is not None and int(total) != len(dados)):", "if False:", "resultado cortado vira número na tela"),
    ]),
    "mudar_antigo": ("powerbi_migracao/mudar.py", [
        ("renomeia-formato-antigo", "    if velhos:", "    if False:", "troca o nome no modelo e deixa o visual antigo quebrado"),
        ("efeito-antigo-calado", "for rr in antigos(antes)]", "for rr in []]", "a proposta não avisa que há página no formato antigo"),
    ], "powerbi_migracao/testes_converter.py"),
    "periodo": ("powerbi_migracao/desenho.py", [
        ("html-sem-periodo", 'for p in ps if self.escolhas[p].get("conds")]', "for p in [] if p]", "o HTML mostra o total de sempre no lugar do período do original"),
        ("relativo-calado", 'if v.get("selecao") or v.get("selecao_nao_lida"):', "if False:", "período que não foi lido some sem aviso"),
        ("ignora-interacao", "if not donos.get(p) or not all(", "if True or not all(", "filtra um visual que o original deixa de fora do filtro"),
        ("fim-errado", "else dia - um if op", "else dia if op", "o período ganha um dia a mais no fim"),
        ("escondido-some", 'or periodo_de(v.get("selecao"))):', "or False):", "filtro de datas escondido deixa de valer"),
        ("dax-sem-data", "                if x:\n                    fs.append(", "                if False:\n                    fs.append(", "a pergunta ao Power BI sai sem o período"),
        ("aibi-periodo-inteiro", "e.get('de') or '1900-01-01'", "'1900-01-01'", "o AI/BI abre no período inteiro"),
        ("paginas-misturadas", '(f"|{periodo[\'de\']}|{periodo[\'ate\']}" if periodo else "")', '""', "uma página usa o período da outra"),
    ], "powerbi_migracao/testes_periodo.py"),
    "periodo_planilha": ("powerbi_migracao/migrar.py", [
        ("valor-de-outro-periodo", 'if r["power_bi"] and k in agora and (', "if False and (", "compara o número anotado em outro período"),
    ], "powerbi_migracao/testes_periodo.py"),
    # as travas da revisão independente de 25/12/2026
    "revisao_conferencia": ("powerbi_migracao/migrar.py", [
        ("grafico-sem-ponto", "            j = d[\"colunas\"].index(c[\"nome\"]) if c[\"nome\"] in d[\"colunas\"] else -1\n            if j < nk or", "            j = d[\"colunas\"].index(c[\"nome\"]) if c[\"nome\"] in d[\"colunas\"] else -1\n            if not m or m in cobertas or j < nk or", "gráfico que ninguém conferiu homologa"),
        ("titulo-repetido", "        if len(ds) > 1:\n            r[\"visual\"]", "        if False:\n            r[\"visual\"]", "dois visuais com o mesmo título viram um"),
        ("vazio-calado", "            if not ls:\n                out.append", "            if not ls:\n                str", "visual sem número some da planilha"),
        ("linha-repetida", "return {k: q for k, q in c.items() if q > 1}", "return {}", "a última linha repetida aprova as outras"),
        ("hora-perdida", "return m[1] if hora == \"00:00:00\" and not fr else", "return m[1] if True else", "dois horários do mesmo dia viram um ponto"),
        ("repetida-no-arquivo", "comps += [_repetida(n, d, j, k, q, 1)", "[_repetida(n, d, j, k, q, 1)", "pelo arquivo, a linha repetida passa"),
        ("abreviado", "    if re.search(r\"\\d(mil|mi|", "    if False and re.search(r\"\\d(mil|mi|", "34,30 Mi não ensina o que fazer"),
        ("pessoal-na-medida", "(pessoal(c) or c in d.get(\"de_pessoal\", {}))", "pessoal(c)", "CPF dentro de medida vai ao HTML"),
        ("documento-numero", "isinstance(v, (int, float)) and (direto is True or", "isinstance(v, (int, float)) and (False or", "código de cliente pequeno vai ao HTML"),
        ("linha-apagada", "for p, v, x in linha if (p, v, x) not in achadas]", "for p, v, x in ()]", "apagar a linha da planilha aprova o gráfico"),
        ("linha-de-outra", 'fora.append(f"{r[\'pagina\']}/{r[\'visual\']} · {r[\'valor\']}: esta linha não é', 'str(f"{r[\'pagina\']}/{r[\'visual\']} · {r[\'valor\']}: esta linha não é', "linha de outra leitura é ignorada em silêncio"),
        ("numero-da-planilha", '"igual": _bate(onde["x"], y,', '"igual": _bate(numero(r["databricks"])[0], y,', "vale o número escrito na planilha, e não o consultado"),
        ("lista-do-filtro", 'any(map(pessoal, (p, *e.get("campos", []))))', "pessoal(p)", "a lista de CPF do filtro renomeado vai ao HTML"),
    ], "powerbi_migracao/testes_revisao.py"),
    "revisao_recortes": ("powerbi_migracao/recortes.py", [
        ("recorte-vazio", "if v.strip().casefold() in M.VAZIOS:", "if False:", "vazio no recorte derruba o comando"),
        ("recorte-repetido", "for k, q in M.repetidas(d, ls).items():", "for k, q in ():", "recorte com o cartão em duas linhas passa"),
        ("digitado-ruim", "raise M.leitor.Erro(f\"RECORTES.csv, {x['recorte']} · {x['valor']}: {e}\") from None", "y, casas = None, 0", "recorte mal digitado conta como não preenchido"),
    ], "powerbi_migracao/testes_revisao.py"),
    "revisao_desenho": ("powerbi_migracao/desenho.py", [
        ("nome-da-tabela", "for a in _apelidado(sql, n)), *dono) if x]", "for a in _apelidado(sql, n))) if x]", "Clientes[Nome] vai ao HTML"),
        ("contagem-barrada", "M.padroes_pii.so_conta(x) or NUMERO_DE", "NUMERO_DE", "contar CEP malformado deixa de aparecer no HTML"),
        ("sem-aviso-de-acesso", "{POR_PESSOA if plano.get('por_pessoa') else ''}", "", "quem recebe o HTML não sabe que o filtro por pessoa não veio"),
        ("so-direto", "alvo = {(t, y) for t, _, y in", "alvo = {} and {(t, y) for t, _, y in", "medida que lê CPF não é marcada"),
        ("coluna-calculada", '        if c.get("dax"):\n            lidas', '        if False:\n            lidas', "CPF por coluna calculada vai ao HTML"),
        ("renome-na-carga", '.get("renomes", {}).get(f or coluna, f)', '.get("renomes", {}).get("", f)', "CPF renomeado na carga vai ao HTML"),
        ("variavel", "return bool(var.get(e[1].upper()))", "return False", "código de cliente numa variável vai ao HTML"),
        ("conta-como-pessoa", "        if n in NAO_MOSTRA:\n", "        if False:\n", "contar clientes passa a ser barrado"),
        ("outra-escrita", 'next((n for n in nomes if n.lower() == (nome or "").lower()), nome)', "nome", "lojas[DOC] esconde que a coluna vem de CPF"),
        ("sem-tabela", "                elif trocado: ", "                elif False: ", "MAXX(Lojas, [Doc]) leva o CPF ao HTML"),
        ("marca-como-pessoa", "contas = {x for x in alvo if self._so_conta(*x)}", "contas = set()", "somar avisos de CPF inválido passa a ser barrado"),
        ("documento-na-marca", '("documento" if _mostra(self.m, eu, contas) else False)', "False", "o CPF inválido, guardado como número, vai ao HTML"),
        ("filtro-salvo", 'if any(map(M.pessoal, e.get("campos", []))) else so', "if False else so", "o CPF do filtro salvo vai ao HTML"),
        ("apelido-no-sql", "for a in _apelidado(sql, n)), *dono) if x]", "for a in ()), *dono) if x]", "CPF renomeado no SQL próprio passa"),
        ("visual-com-sql", "any(map(M.pessoal, de(c)))}", "False}", "visual com SQL próprio mostra CPF"),
    ], "powerbi_migracao/testes_revisao.py"),
    "revisao_layout": ("powerbi_migracao/conferir_layout.py", [
        ("pendente-no-arquivo", "OLHAR if not perto or sem else DETALHE", "OLHAR if not perto else IGUAL if sem else DETALHE", "visual não convertido sai como parecido"),
        ("em-branco", "    if max(qa, qb) >= TINTA_MINIMA and", "    if False and", "visual em branco sai como parecido"),
        ("so-o-titulo", "if _sumiu(ta, tb) or _sumiu(tb, ta):", "if False:", "cartão sem o número, só com o título, sai como parecido"),
        ("moldura", "ha, hb = ([x - min(h) for x in h] for h in (ha, hb))", "pass", "a moldura esconde que o número sumiu"),
        ("so-mudou-de-lugar", " and sum(ha) - sum(hb) >= PERDA * q", "", "número em outra altura reprova"),
    ], "powerbi_migracao/testes_revisao.py"),
    "revisao_dax": ("powerbi_migracao/dax.py", [
        ("vazio-nao-conta", 'um, ma = self.agrega("DISTINCT", t,', 'um, ma = self.agrega("DISTINCTNB", t,', "o vazio deixa de ser um valor em HASONEVALUE"),
        ("divide-esconde", ' and self._nao_da_erro(e, var):', ":", "IFERROR não vê a divisão dentro do DIVIDE"),
        ("medida-esconde", 'return self._nao_da_erro(ler(x.get("dax_trocado") or x["dax"]), {}, (*visto, n))', "return True", "IFERROR não vê a divisão dentro da medida chamada"),
        ("erro-escondido", 'if "NULLIF" not in x.sql + y.sql:', "if True:", "IFERROR não vê a divisão que está dentro da conta"),
        ("vazio-vira-alternativa", "WHEN {x.sql} IS NULL AND {y.sql} IS NULL THEN NULL WHEN", "WHEN {x.sql} IS NULL THEN {z.sql} WHEN", "IFERROR troca o vazio pela alternativa"),
    ], "powerbi_migracao/testes_revisao.py"),
    "recortes": ("powerbi_migracao/recortes.py", [
        ("vazio-prova", "        if cs:\n            out.append(_resumo(r[\"id\"], rot", "        if n_ds:\n            out.append(_resumo(r[\"id\"], rot", "recorte sem número nenhum conta como igual"),
        ("limite-calado", "                estourou += 1", "                pass", "o que passou do limite some do relatório"),
        ("opcoes-caladas", "            fora.append(f\"{plano['escolhas'][p]['rotulo']}", "            str(f\"{plano['escolhas'][p]['rotulo']}", "não diz quantas opções do filtro ficaram sem conferir"),
        ("recorte-velho", 'if x["assinatura"] == assinatura(plano, dados):', "if True:", "compara recorte de outra consulta"),
        ("sem-filtro-no-dax", 'return d["dax_recorte"].replace(Q.MARCA_RECORTE, ", ".join(fs))', 'return d["dax"]', "pergunta ao Power BI sem o filtro do recorte"),
        ("mes-sem-ultimo-dia", "dt.date.fromisoformat(ate) + dt.timedelta(1)", "dt.date.fromisoformat(ate)", "o mês perde o último dia na pergunta"),
        ("parametro-em-aspas", "lambda m: Q.X.lit(str(vs[m.group(1)])) if m.group(1) in vs else m.group(0), d[\"sql\"]", "lambda m: Q.X.lit(str(vs[m.group(1)])) if m.group(1) in vs else m.group(0), d[\"sql\"].replace(\"'\", \"\")", "troca texto entre aspas como se fosse parâmetro"),
        ("recusa-calada", '                fora.append(f"{nome(so, n, r)} · {n}: {e}")', "                pass", "Power BI que recusa some do relatório"),
    ], "powerbi_migracao/recortes.py"),
    "recortes_parecer": ("powerbi_migracao/homologar.py", [
        ("recorte-diferente-passa", "REPROVADO if ex else APROVADO, True,", "INFO if ex else APROVADO, True,", "erro que só aparece com filtro homologa"),
        ("fora-vira-aprovado", "NAO_CONFERIDO, False, x) for k, x", "APROVADO, False, x) for k, x", "recorte não conferido aparece como aprovado"),
    ], "powerbi_migracao/recortes.py"),
    "aparencia": ("powerbi_migracao/aparencia.py", [
        ("fora-calado", "                    elif not desligado and v is not False:", "                    elif False:", "o que o painel não desenha some da conferência"),
        ("regra-calada", '                        fora.append("cor por regra")', "                        pass", "cor por regra some sem aviso"),
        ("tema-trocado", "series[i - 2] if i - 2 < len(series)", "series[i - 1] if i - 1 < len(series)", "a série sai com a cor da vizinha"),
        ("base-manda", 'key=lambda x: "RegisteredResources" in x[0]', 'key=lambda x: "BaseThemes" in x[0]', "o tema-base passa por cima do tema do relatório"),
        ("fonte-livre", """re.sub(r"[^\\w ,'\\-]", "", str(f or ""))""", 'str(f or "")', "a fonte do arquivo entra no estilo sem limpar"),
        ("rotulo-ligado", 'out["rotulos"].setdefault("mostra", False)', 'out["rotulos"].setdefault("mostra", True)', "mostra número que o original não mostra"),
    ], "powerbi_migracao/conferir_layout.py"),
    "layout": ("powerbi_migracao/conferir_layout.py", [
        ("fora-do-lugar", "abs(b[c] - v[c]) <= FOLGA", "abs(b[c] - v[c]) <= 900", "visual fora do lugar passa por igual"),
        ("fundo-passa", "if _longe(fa, fb) > COR_LIMITE else []", "if False else []", "fundo de outra cor passa"),
        ("tinta-passa", "if soma / pesa > TINTA_LIMITE:", "if False:", "desenho em outro lugar passa"),
        ("cor-passa", "if ca and cb and _longe(ca, cb) > COR_LIMITE * 2:", "if False:", "série de outra cor passa"),
        ("proporcao-livre", "/ (lado[0] / lado[1]) - 1) > 0.03:", "/ (lado[0] / lado[1]) - 1) > 9:", "compara foto com menus e margens"),
        ("pagina-trocada", "    if len(fotos) != len(titulos):", "    if False:", "compara a foto de uma página com outra"),
        ("pendente-parecido", 'if v.get("pendente") else comparar_area', "if False else comparar_area", "visual não convertido passa por parecido"),
        ("sem-foto-ok", '        o += [f"**Não conferida**', '        o += [f"**Conferida**', "sem foto, diz que conferiu"),
    ], "powerbi_migracao/conferir_layout.py"),
    "layout_pagina": ("powerbi_migracao/escopo.py", [
        ("grade-com-formas", 'p["arrumada"] = True', 'p["arrumada"] = False', "página reorganizada sai com as formas do original por cima"),
    ], "powerbi_migracao/conferir_layout.py"),
    "converter": ("powerbi_migracao/converter.py", [
        ("sem-conferir", "    if ruins:\n", "    if False:\n", "grava um projeto com fórmula diferente da original"),
        ("confere-nada", "return diferencas(a, b)", "return []", "a conferência aprova qualquer modelo"),
        ("acesso-some", "        if k in GRAVE:", "        if False:", "regra de acesso some do projeto sem parar a conversão"),
        ("acesso-coluna-pbix", "        if q(t):\n            raise", "        if False:\n            raise", "regra de acesso por coluna do .pbix some"),
        ("acesso-tabela-pbix", 'if p.get("MetadataPermission"):', "if False:", "regra de acesso por tabela do .pbix some"),
        ("origem-antiga", 's.get("type") == "query" or "query" in s', "False", "tabela sai sem a origem dos dados"),
        ("particao-calada", "if tipo not in (2, 4, 7):", "if False:", "origem que não sabemos ler vira fórmula errada"),
        ("perda-calada", 'perdas.append(f"{onde}: {PERDE.get(k, k)}")', "pass", "o que não coube some sem aviso"),
        ("perda-pbix-calada", "for t, oque in AVISA.items() if q(t)]", "for t, oque in AVISA.items() if False]", "o que não coube do .pbix some sem aviso"),
        ("codigo-calado", "if v is not None and v not in mapa and v not in neutro:", "if False:", "ajuste desconhecido some sem aviso"),
        ("aspas-no-formato", """v == "" or v[0] == '"' or v != v.strip()""", "False", "o formato da medida muda na leitura do Power BI"),
        ("espaco-perdido", "if any(x != x.rstrip() for x in ls)", "if False and any(x != x.rstrip() for x in ls)", "a fórmula perde espaço e linha"),
        ("por-cima", "        while pasta.exists():", "        while False:", "um projeto já mudado é misturado com o novo"),
        ("sai-da-pasta", 'x in ("", ".", "..") or re.search', 'False and re.search', "arquivo malicioso escreve fora da pasta"),
        ("erro-com-dado", "({L._motivo(e)})", "({e})", "o erro da biblioteca, que pode trazer dado, vai para a tela"),
        ("codigo-de-saida", 'print(f"ERRO: {e}")\n        return 1', 'print(f"ERRO: {e}")\n        return 0', "o comando falha e diz que deu certo"),
    ]),
    "tela_guiada": ("paineis_html/estudio_guia.py", [
        ("extensao-maiuscula", 'p.suffix.lower() == ".pbip"', 'p.suffix == ".pbip"', "MEU.PBIP não leva à pasta do projeto"),
        ("conversao-calada", '"fora", "antigo")', '"antigo")', "a tela não diz o que ficou de fora do arquivo enviado"),
        ("aplica-reprovada", "if r[\"parecer\"] == R.REPROVADA:", "if False:", "leva ao projeto um número que mudou sem ninguém pedir"),
        ("parcial-sem-ciencia", 'if r["parecer"] != R.OK and corpo.get("ciente") is not True:', "if False:", "aplica sem a pessoa saber o que não foi comparado"),
        ("sem-motor-vira-ok", 'return {"parecer": SEM_PROVA,', 'return {"parecer": R.OK,', "sem comparar nada, a tela diz que está tudo certo"),
        ("sem-nome", "saida, por = _saida(corpo), B.quem(corpo)", 'saida, por = _saida(corpo), str(corpo.get("por") or "x")', "aplica sem dizer quem aprovou"),
        ("nome-vira-caminho", 're.fullmatch(r"[a-z0-9][a-z0-9_-]*", n)', "n", "o navegador abre pasta fora das propostas"),
        ("sem-motivo", 'if not ped["motivo"]:', "if False:", "a tela não diz o que falta"),
        ("codigo-na-tela", """{a['onde']}: {M.REGRAS[a['codigo']][1]}{' (' + a['detalhe'] + ')' if a['detalhe'] else ''}."\n""", """{M.linha(a)}."\n""", "a pessoa lê código de regra"),
        ("sugestao-sem-checar", "inds = A.candidatos(spec, dados)", "inds = sorted(A.indicadores(spec, dados), key=A.peso, reverse=True)", "a tela sugere com linha repetida"),
        ("meta-sem-fonte", 'if not op.get("fonte_meta"):', "if False:", "a meta entra sem dizer de onde veio"),
        ("aplica-duas-vezes", 'if B._json(saida, "aprovacao.json"):\n        raise Recusado("Esta mudança já', 'if False:\n        raise Recusado("Esta mudança já', "a tela tenta de novo e confunde"),
    ]),
    "tela_powerbi": ("paineis_html/estudio_powerbi.py", [
        ("vazio-na-tela", "v.casefold() not in M.VAZIOS and ", "", "a tela recusa vazio quando o Databricks tem número"),
        ("zip-com-recortes", '"eventos.jsonl", "recortes.json",', '"eventos.jsonl",', "as linhas dos recortes vão no pacote"),
        ("origem-sem-conta", 'if caminho == "/api/powerbi/origem":\n        login.exigir()', 'if caminho == "/api/powerbi/origem":', "a tela lê o catálogo sem a pessoa ter entrado"),
        ("comparar-sem-conta", 'corpo.get("recortes"))        # antes do login: o que a pessoa digitou não se perde\n        login.exigir()',
         'corpo.get("recortes"))', "a tela compara com a conta de outro perfil"),
        ("numeros-sem-conta", 'if caminho == "/api/powerbi/numeros":\n        login.exigir()', 'if caminho == "/api/powerbi/numeros":', "a tela gasta cota sem a pessoa ter entrado"),
        ("aprova-sem-bater", "if not h or h[\"parecer\"] not in (H.HOMOLOGADO, H.RESSALVAS):", "if not h:", "aprova relatório com número errado"),
        ("ressalva-sem-ciencia", 'if h["parecer"] == H.RESSALVAS and corpo.get("ciente") is not True:', "if False:", "aprova sem ler as ressalvas"),
        ("agente-assina", " or not aprovador.eh_pessoa(p):", ":", "o agente aprova no lugar da pessoa"),
        ("aprovacao-de-outra-rodada", ' and a["rodada"] == h["resumo"]["rodada"]', "", "a aprovação antiga vale para outra comparação"),
        ("aprovacao-de-outro-relatorio", ' and a["selo"] == _selo(pasta)', "", "o relatório muda e continua aprovado"),
        ("recusa-sem-motivo", 'if corpo["verbo"] == "recusar" and "motivo" not in texto:', "if False:", "a tela não diz o que falta"),
        ("formula-na-planilha", "not NUMERO.fullmatch(v) or not _entende(v)", "False", "fórmula digitada na tela vai para a planilha"),
        ("valores-deslocados", "len(valores) != len(ls) or ", "", "valor digitado cai na linha de outro visual"),
        ("recorte-nao-gravado", '("CONFERENCIA.csv", valores), ("RECORTES.csv", recortes))', '("CONFERENCIA.csv", valores),)', "o número com filtro digitado na tela se perde calado"),
        ("grava-pela-metade", 'prontas = [(f, _lidos(_planilha(pasta, f), v)) for f, v in (("CONFERENCIA.csv", valores), ("RECORTES.csv", recortes)) if v is not None]',
         'prontas = ((f, _lidos(_planilha(pasta, f), v)) for f, v in (("CONFERENCIA.csv", valores), ("RECORTES.csv", recortes)) if v is not None)', "um recorte recusado deixa a outra planilha gravada pela metade"),
        ("caminho-no-pacote", '"plano.json", "origem.json", "eventos.jsonl"', '"plano.json", "eventos.jsonl"', "o pacote leva o caminho do arquivo na máquina da pessoa"),
        ("escolha-sem-conferir", "            S.aplicar(inv, novo)\n", "", "nome que não existe some calado, e a pessoa acha que tirou o visual"),
        ("escolha-quebrada-fica", "            if antes is not None:\n", "            if False:\n", "a falha no meio troca a escolha que valia"),
        ("volume-livre", "not 1000 <= v <= MAX_LINHAS", "False", "a tela aceita um volume que trava a máquina"),
        ("ficticio-no-pacote", '"ficticio" not in f.relative_to(pasta).parts and ', "", "o pacote da entrega leva número inventado"),
        ("nao-achado-calado", "\"tipo\": u[\"tipo\"] if u[\"achado\"] else f\"não achado: {u['erro']}\"", "\"tipo\": u.get(\"tipo\") or \"TABLE\"", "tabela não achada aparece como achada"),
        ("guardado-de-outra-conta", "chave = time.monotonic(), (pasta.name, login.perfil, getattr(login, \"vez\", 0))", "chave = time.monotonic(), (pasta.name, login.perfil, 0)",
         "o que uma conta consultou aparece para a conta seguinte"),
        ("guardado-velho", "if agora - t > GUARDA or ", "if ", "número consultado ontem entra como se fosse de agora"),
        ("pendencia-esquecida", "    if pend:\n        return", "    if False:\n        return", "a tela manda seguir com visual pendente"),
    ]),
    "fontes": ("paineis_html/estudio_fontes.py", [
        ("coluna-sem-conferir", "if not c or (classes and c[\"classe\"] not in classes):", "if not c:", "a conta roda em coluna que não serve, e a data vira filtro de texto"),
        ("pessoal-so-nome-inteiro", "return bool(padroes_pii.identifica_pessoa(nome) or P.pessoais(nome))", "return nome in ('cpf', 'nome')", "cliente_nome aparece entre as opções e vai para o painel"),
        ("saldo-somado", 'or (medida and conta == "soma" and SALDO.search(medida))', "", "saldo de dias diferentes é somado e infla o valor"),
        ("foto-diaria-somada", 't["diaria"] and (conta == "soma" or not medida) or', "", "fonte que repete as linhas a cada dia é somada inteira, se a coluna não se chama saldo"),
        ("diaria-so-pela-descricao", '"diaria": da_foto or bool(', '"diaria": bool(', "tabela sem descrição, ou lida pelo warehouse, soma todos os dias"),
        ("qualquer-data-serve", "um_dia = foto in t[\"dias\"] or", "um_dia = bool(foto) or", "filtrar pelo vencimento passa por filtrar o dia da foto"),
        ("mes-vale-dia", ' and "mes" not in _partes(c["nome"])', "", "o mês mais recente soma os dias dele"),
        ("saldo-oficial-gasta", 'if defs[medida]["semi"] and not um_dia:', "if False:", "a recusa do saldo só vem depois de gastar a cota"),
        ("chave-vira-valor", 'and "sk" in _partes(c["nome"])]', "and False]", "a soma de produto_sk aparece como medida"),
        ("semi-de-fora", '"semi": "semiaditiv" in c["nota"].lower() and not c.get("janela")', '"semi": False', "medida semiaditiva de outra empresa soma os dias"),
        ("ficha-emprestada", 'if t["nome"].lower().startswith("pos_venda.ontologia.") else {}', "", "medida de outra empresa leva a nossa definição só pelo nome"),
        ("corte-calado", "P.MAX_LINHAS + 1}", "P.MAX_LINHAS}", "resultado grande é cortado sem aviso"),
        ("queda-vira-permissao", "    except conexao.Falha:\n        raise\n    except RuntimeError as e:\n        raise G.Recusa(\"O Databricks não deixou ver esta lista", "    except RuntimeError as e:\n        raise G.Recusa(\"O Databricks não deixou ver esta lista", "conexão caída aparece como falta de permissão"),
        ("linha-torta", "        if tortas:", "        if False:", "linha com coluna a mais desloca os valores do arquivo"),
        ("codigo-vira-numero", "if cheios and not any(CODIGO.fullmatch(x) for x in limpos.values()):", "if cheios:", "o código 001 vira 1"),
        ("milhar-trocado", "[::1 if brasil else -1]", "[::-1 if brasil else 1]", "1.234 vira 1,234 no arquivo do Brasil"),
    ]),
    "leitor": ("powerbi_migracao/leitor.py", [
        ("grande-na-memoria", "if tamanho > GRANDE else", "if False else", "modelo de vários GB enche a memória da máquina"),
        ("pbix-em-arquivo-aberto", "        with tempfile.TemporaryDirectory(prefix=\"pbix_\", ignore_cleanup_errors=True) as pasta:\n            f = pathlib.Path(pasta) / \"r.pbix\"\n", "        with tempfile.NamedTemporaryFile(suffix=\".pbix\") as t:\n            f = pathlib.Path(t.name)\n", "no Windows, o .pbix de dentro de um .zip não abre"),
        ("sem-conferir-espaco", "    if livre < preciso:", "    if False:", "o modelo descompactado enche o disco"),
        ("temporario-esquecido", "on_disk=True, temp_dir=pasta)", "on_disk=True, temp_dir=tempfile.mkdtemp())", "sobra no disco uma cópia dos dados do relatório"),
        ("erro-com-dado", 'abrir: {type(e).__name__}"', 'abrir: {e}"', "o texto do erro da biblioteca leva dado para a tela"),
        ("estado-ignorado", "meu = secrets.compare_digest(q.get(\"state\", \"\").encode(), estado.encode())", "meu = True", "outra página entrega um código de login à ferramenta"),
        ("sem-pkce", 'codigo, "redirect_uri": uri, "code_verifier": segredo', 'codigo, "redirect_uri": uri, "code_verifier": estado', "o código roubado no caminho vale em outra máquina"),
        ("login-com-conta", 'c.group(0) if c else', 'texto if c else', "a recusa da Microsoft mostra a conta da pessoa"),
        ("so-com-az", "return token_az(recurso) or token_navegador(recurso)", 'return token_az(recurso) or ""', "sem o Azure CLI, o link não funciona"),
        ("certificado-solto", "    c = ssl.create_default_context()", "    c = ssl._create_unverified_context()", "qualquer servidor se passa pela Microsoft e recebe o token"),
        ("dois-logins", 'if _sessao.get("renova"):', "if False:", "pede o login duas vezes"),
        ("modelo-aberto-a-toa", "(lambda _: modelo_vazio()) if modelo else None", "None", "com --modelo, ainda abre o modelo grande de dentro"),
    ]),
    "lote": ("powerbi_migracao/lote.py", [
        ("apelido-repetido", "a if vezes[a] == 1 else", "a if True else", "um relatório escreve por cima do outro"),
        ("pbip-maiusculo", 'if x.suffix.lower() == ".pbip"', 'if x.suffix == ".pbip"', "o .PBIP some do lote sem aviso"),
        ("versoes-iguais-sempre", '        if len({v["assinatura"][k] for v in grupo}) > 1:', "        if False:", "versões diferentes do mesmo relatório passam caladas"),
        ("formato-ignorado", 'else (lambda v: (FORMATOS[v["formato"]], -v["mtime"]))', 'else (lambda v: -v["mtime"])', "o .pbix vence o .pbit só por ser mais novo"),
        ("diferente-escolhe-formato", 'ordem = (lambda v: -v["mtime"]) if difs else', 'ordem = (lambda v: (FORMATOS[v["formato"]], -v["mtime"])) if difs else',
         "com versões diferentes, escolhe pelo formato e não pela mais recente"),
        ("modelo-emprestado", 'mod = rel if rel["tem_modelo"] else (sorted(mods, key=ordem)[0] if mods else None)', "mod = rel",
         "relatório sem modelo não pega o modelo de outra versão"),
        ("lote-diferente-sai-zero", ' and not x["diferencas"] for x in linhas) else 1', " for x in linhas) else 1", "lote com versões diferentes sai com 0"),
        ("chave-literal", "        t = SUFIXOS.sub(\"\", s).strip(\" _.-\")", "        t = s", "'Vendas (1)' e 'Vendas' viram dois relatórios"),
    ]),
    "pedido": ("powerbi_migracao/pedido.py", [
        ("conexao-inteira", 'for k, v in (("modelo",', 'for k, v in (*p.items(), ("modelo",', "usuário e senha da conexão saem no pedido"),
        ("id-como-nome", '"" if GUID.match(nome) else nome', "nome", "o pedido cita um identificador que ninguém reconhece"),
        ("filtro-esquecido", '    soma(rel.get("filtros"), None, 0)\n', "", "coluna usada só no filtro não é pedida"),
        ("um-por-relatorio", ' if c.get("modelo") else ("", "", i["nome"])', ' if False else ("", "", i["nome"])', "o mesmo modelo é pedido várias vezes"),
        ("modelo-errado-passa", "    if not ts:\n", "    if True:\n", "o modelo errado chega e ninguém avisa"),
    ]),
    "pedido_no_migrar": ("powerbi_migracao/migrar.py", [
        ("pedido-velho-fica", '    (pasta / "O_QUE_PEDIR.md").unlink(missing_ok=True)\n', "", "o modelo já veio e a lista velha continua pedindo"),
    ], "powerbi_migracao/pedido.py"),
    "apoio": ("powerbi_migracao/desenho.py", [
        ("apoio-calado", "        if apoio:\n", "        if False:\n", "o cartão perde o rótulo de apoio e sai como igual"),
        ("apoio-fora", '                medidas.append(dict(c, _p="apoio"))\n', "                pass\n", "o cartão sai com metade do que mostrava"),
    ], "powerbi_migracao/visoes.py"),
    "filtro_do_html": ("powerbi_migracao/dax.py", [
        ("filtro-trocado", '"sql": f"s.{n}"} for i, (*_, n, _) in enumerate(feitos)]', '"sql": f"s.f{i}"} for i in range(len(feitos))]', "com filtro de data na página, a consulta do HTML falha"),
    ], "powerbi_migracao/visoes.py"),
    "muitos_para_muitos": ("powerbi_migracao/dax.py", [
        ("chave-repetida-soma-dobrado", 'sql = f"SELECT DISTINCT {sai}{chave}', 'sql = f"SELECT {sai}{chave}', "o código repetido no cadastro dobra o valor"),
        ("sem-cadastro-some", "        if all(sqls.values()):", "        if False:", "com o filtro em Todos, quem não tem cadastro some do total"),
        ("todos-ignora-filtro", "        if all(sqls.values()):", "        if any(sqls.values()):", "com um filtro em Todos, o outro filtro do cadastro para de valer"),
        ("all-do-fato-limpa-demais", 'and not any(r["muitos_para_muitos"] for r in c)}', "}", "ALL(fato) apaga o filtro do cadastro, e o total diverge do Power BI"),
        ("segunda-lista-some", "        listas += [(*self.ponte(x, fs)", "        listas += [] and [(*self.ponte(x, fs)", "o filtro que passa por duas relações assim não chega"),
        ("mes-sem-idioma", "            if not meses or", '            meses = meses or MESES["en"]\n            if', "o mês sai no idioma errado sem aviso"),
    ], "powerbi_migracao/testes_relacoes.py"),
    "dois_sentidos": ("powerbi_migracao/dax.py", [
        ("volta-esquecida", "        if cam is not None or not self.volta:", "        if True:", "o filtro do outro lado some, e o visual sai com o total em todas as linhas"),
        ("volta-soma-dobrado", '"para": r["de"], "muitos_para_muitos": True}', '"para": r["de"]}', "o filtro de volta deixa de ser uma lista de chaves"),
        ("caminho-qualquer", "        if len(achados) > 1:", "        if False:", "com dois caminhos, escolhe um sem avisar"),
        ("um-para-um-calado", 'if achados and any(r.get("um_para_um")', 'if False and any(r.get("um_para_um")', "a relação de um para um sai com número sem prova"),
        ("lista-sem-filtro", 'else f"{tem} IS NOT NULL" if tem else ""', 'else ""', "a tabela sem medida mostra linhas que o filtro de outra tabela exclui"),
        ("lista-do-html", '(modo != "param" and feitos or any(', '(any(', "o filtro da tela no HTML não tira linhas da tabela sem medida"),
    ], "powerbi_migracao/testes_relacoes.py"),
    "formulas_valor_a_valor": ("powerbi_migracao/dax.py", [
        ("relacao-nao-troca", "                self._relaciona(resto + [r])", "                self._relaciona(antes[0])", "USERELATIONSHIP sai com o número da relação de sempre"),
        ("relacao-vaza", "            self._relaciona(antes[0])\n            self.ligacoes = antes[1]", "            pass", "a medida lida depois sai pela data errada"),
        ("outro-caminho-calado", "                if self.ida(r[\"de\"][0], r[\"para\"][0]) is not None:", "                if False:", "com dois caminhos, escolhe um sem avisar"),
        ("coluna-da-carga-trocada", "            if self.ligacoes and any(", "            if False and any(", "a coluna calculada na carga é refeita com a relação trocada"),
        ("branco-some", '            if branco:\n                sql +=', '            if False:\n                sql +=', "a média por valor perde o fato sem cadastro"),
        ("branco-sempre", "conds.append(FICHA.sub(\"NULL\", f.sql))", "pass", "a linha em branco aparece mesmo com filtro no cadastro"),
        ("sem-transicao", "                return self.medida(*achada, self._transicao(ctx, linha))", "                return self.medida(*achada, ctx)", "a medida sai com o total em cada valor"),
        ("transicao-soma-filtro", "        saem = self.expandida(linha.tabela) if linha.tabela else ()", "        saem = ()", "o total das faixas vira o da própria faixa"),
        ("filtro-de-valor-some", "                    passam.append(x.sql)", "                    pass", "o FILTER com medida deixa passar todos"),
        ("cruzado-nao-limpa", "novo = tuple(f for f in novo if not self._chega(t, f.tabela))", "pass", "ALLCROSSFILTERED não tira filtro nenhum"),
        ("vazio-nao-vem-antes", 'op in ("<", "<=", ">", ">="):      # vazio', 'op in ():      # vazio', "a data vazia fica de fora do acumulado, e no Power BI ela entra"),
        ("codigo-texto-quebra", 'if n == "INT" and arg(0).tipo == "txt":', "if False:", "o INT de um código em texto para a consulta"),
        ("empate-cortado", "{'RANK' if empates else 'ROW_NUMBER'}", "ROW_NUMBER", "o Top N corta quem empatou"),
        ("coluna-nova-da-carga", "n = o.get(\"novas\", {}).get(de(c)) if t not in self.fontes else None", "n = None", "a coluna criada no Power Query é procurada na tabela de origem"),
        ("allselected-calado", '        if so_grupo and any(f.de == "linha" for f in ctx):', "        if False:", "ALLSELECTED valor a valor sai com número sem prova"),
    ], "powerbi_migracao/testes_formulas.py"),
    "tabelas_da_carga": ("powerbi_migracao/leitor.py", [
        ("chave-repetida", "if len({x[i] for x in linhas}) == len(linhas)", "if True", "percorre uma coluna que se repete como se fosse chave"),
        ("coluna-com-conta-calada", 'len(novas) != len(re.findall(r"\\bTable\\.AddColumn\\b", e))', "False", "a coluna que não foi lida some sem aviso"),
        ("top-n-dos-menores", 'return {"top": [sub["Top"], m, ordem[0].get("Direction") == 2]}', 'return {"top": [sub["Top"], m, True]}', "os menores saem como os maiores"),
    ], "powerbi_migracao/testes_formulas.py"),
    "top_n_do_visual": ("powerbi_migracao/desenho.py", [
        ("outra-medida", " and so(meds[0]) == so(m) else None", " else None", "corta pela medida do visual, e não pela do filtro"),
    ], "powerbi_migracao/testes_formulas.py"),
    "filtros_combinados": ("powerbi_migracao/dax.py", [
        ("branco-some-em-todos", "        if alvo and len(onde_tab.get(t, [])) == len(soltas):", "        if alvo and not onde:", "no React, a venda sem cadastro some com o filtro em Todos"),
        ("branco-com-filtro", """(f" WHERE {' AND '.join(soltas)}" if soltas else "")""", '""', "a linha em branco aparece mesmo com o filtro escolhido"),
        ("ate-sem-o-dia", "< s.f{i}_ate + INTERVAL 1 DAY))", "< s.f{i}_ate))", "o último dia do período fica de fora"),
        ("branco-da-combinacao", """ FROM pf s WHERE {' AND '.join(x for _, x in livres[t])}\"""", ' FROM pf s"', "a linha em branco aparece em toda combinação"),
    ], "powerbi_migracao/testes_tela.py"),
    "matriz_no_plano": ("powerbi_migracao/desenho.py", [
        ("sem-subtotal", "                feitas.append((k, com, r, sql, h))", "                pass", "a matriz perde o subtotal e ninguém percebe"),
        ("nivel-calado", """if len(lin) > MAX_SUBTOTAIS + 1 else """, "if False else ", "níveis juntos na mesma linha saem como iguais ao original"),
        ("ano-com-ponto", """ or inteiro and c["_p"] != "valor"):""", "):", "o ano sai 2.026"),
        ("consulta-esquecida", """, *(s["dataset"] for s in v.get("subtotais") or [])) if n]""", ") if n]", "a homologação e a escolha das páginas perdem os subtotais"),
    ], "powerbi_migracao/testes_matriz.py"),
    "matriz_na_leitura": ("powerbi_migracao/leitor.py", [
        ("tudo-fechado", """    return {"abertos": max(1, n), "subtotais": so}""", """    return {"abertos": 1, "subtotais": so}""", "a matriz abre diferente do original"),
        ("subtotal-desligado", """_valor_obj(objs, "subTotals", q) is not False""", "True", "mostra um subtotal que o original esconde"),
    ], "powerbi_migracao/testes_matriz.py"),
    "matriz_na_tela": ("powerbi_migracao/motor.js", [
        ("sem-trava", "subs && subs.length === v.subtotais.length && subs.every(Boolean)", "true", "com um subtotal faltando, o grupo sai sem número"),
        ("subtotal-visivel", "ab && v.sem_subtotal ? undefined : valor(o, q)", "valor(o, q)", "mostra um subtotal que o original esconde"),
        ("esquece-aberto", "if (!FECHADO.has(chave)) FECHADO", "FECHADO", "trocar o filtro fecha o que a pessoa abriu"),
        ("corte-calado", "'Só os níveis de cima: o detalhe ' + v.cortada", "''", "a matriz sem o detalhe não diz por quê"),
    ], "powerbi_migracao/testes_matriz.py"),
    "matriz_cortada": ("powerbi_migracao/migrar.py", [
        ("some-inteira", 'v["cortada" if tem else "pendente"]', 'v["pendente"]', "a matriz some inteira por causa do detalhe"),
    ], "powerbi_migracao/testes_matriz.py"),
    "dica_no_plano": ("powerbi_migracao/desenho.py", [
        ("extra-calado", "                perdeu.append(c.get(\"rotulo\") or c.get(\"nome\") or \"campo não lido\")\n", "", "o campo que ficou fora da dica não aparece na fidelidade"),
        ("extra-derruba", "            except X.NaoTraduz:\n                perdeu", "            except ZeroDivisionError:\n                perdeu", "um extra que não traduz deixa o gráfico inteiro pendente"),
        ("extra-vira-barra", 'medidas.append(dict(c, _p="dica"))', 'medidas.append(dict(c, _p="valor"))', "o extra da dica vira uma barra a mais"),
        ("extra-na-tabela", ' or base["tipo"] not in COM_DICA', "", "o extra vai para a tabela, que não tem dica"),
    ], "powerbi_migracao/testes_dicas.py"),
    "dica_na_tela": ("powerbi_migracao/motor.js", [
        ("legenda-trocada", "(leg ? s.leg : '')", "''", "com legenda, todo item mostra o extra do último"),
        ("vazio-calado", "...dc.map((q) => [null, q.rotulo, rot(p.l[q.nome], q.f)])", "...dc.map((q) => [null, q.rotulo, fmt(num(p.l[q.nome]) || 0, q.f)])", "extra vazio vira zero"),
        ("pizza-sem-extra", ", ...x.mais]", "]", "a pizza perde o extra"),
    ], "powerbi_migracao/testes_dicas.py"),
    "dica_no_slide": ("powerbi_migracao/ponte.py", [
        ("slide-recusa", '        if c["papel"] != "dica":', "        if True:", "o gráfico com dica extra some da apresentação"),
    ], "powerbi_migracao/testes_dicas.py"),
    "proximo_passo": ("powerbi_migracao/proximo.py", [
        ("tela-fora-da-versao", '"escopo.py", "tela.py", "motor.js"', '"escopo.py", "motor.js"', "a tela muda e o relatório lido não avisa que ficou velho"),
        ("versao-ignorada", 'plano and origem.get("programa") == versao()', "plano", "relatório lido por versão antiga segue sem as correções"),
        ("ficticio-passa", 'dados and not dados.get("ficticio")', "dados", "número inventado conta como consulta feita"),
        ("reprovado-passa", 'p and p.startswith("HOMOLOGADO") and not velha', "p and not velha", "relatório reprovado vai para a entrega"),
        ("planilha-velha", "planilha.stat().st_mtime > hom.stat().st_mtime", "False", "a homologação vale para números que já mudaram"),
        ("aceite-alheio", ' and a.get("selo") == hashlib.sha256(h.read_bytes()).hexdigest()', "", "o aceite de outro relatório vale para este"),
        ("sempre-zero", "return 0 if all(f for _, f in r) else 1", "return 0", "o agente entende que acabou"),
    ]),
    "botoes_na_leitura": ("powerbi_migracao/visoes.py", [
        ("painel-nao-filtra", '            v["no_botao"] = True\n', "            pass\n", "o filtro do painel escondido só vale com o painel aberto, e o número muda sem aviso"),
        ("barra-vazia", """if p.get("marca") not in feitos]""", "if False]", "o que nenhum botão alcança fica escondido para sempre"),
        ("nao-alvo-vale", "        if alvo is not None and k not in alvo:\n            continue\n        sobra", "        sobra", "o botão mexe no filtro que não é alvo dele"),
    ], "powerbi_migracao/testes_botoes.py"),
    "botoes_no_plano": ("powerbi_migracao/desenho.py", [
        ("varios-calados", "            else:\n                nao = True\n        return {**({", "        return {**({", "o botão que guarda dois valores não filtra e não avisa"),
        ("limpar-nao-limpa", "                fs.setdefault(p, X.TODOS)", "                pass", "o botão de limpar não volta a Todos"),
    ], "powerbi_migracao/testes_botoes.py"),
    "botoes_na_tela": ("powerbi_migracao/motor.js", [
        ("esquece-o-anterior", "v: { ...est.v, ...b.vis }", "v: { ...b.vis }", "abrir o painel desfaz a troca de gráfico"),
        ("some-a-aba", "!p.mae || !paginas.some((q) => q.id === p.mae && q.botoes)", "!p.mae", "a página criada some quando a de origem não foi escolhida"),
        ("navegador-parado", "(n) => n.botoes.includes(id)", "(n) => false", "o navegador marca um botão e a página mostra outro"),
        ("filtro-calado", "    if (ligados.length) {", "    if (false) {", "o filtro do painel fechado muda o número sem ninguém ver"),
        ("filtro-invisivel", "filtros: p.filtros.filter((k) => !(p.postos || {})[k] || lugares[k])", "filtros: p.filtros", "o filtro do painel fechado aparece em cima da página"),
    ], "powerbi_migracao/testes_botoes.py"),
    "clique_na_tela": ("powerbi_migracao/motor.js", [
        ("filtra-a-si", "c.de !== v.id && ", "", "o gráfico clicado perde os outros itens"),
        ("surdo-ouve", "!(v.imune || []).includes(c.de)", "true", "filtra o visual que o original deixava de fora"),
        ("filtro-invisivel", "c && p.visuais.some((v) => v.id === c.de) ? c : null", "c || null", "o filtro vale sem ninguém ver de onde veio"),
        ("clique-no-vazio", "l[c.nome] !== null && l[c.nome] !== undefined &&", "", "clicar em (Em branco) filtra pelo texto null"),
        ("sem-numero", "TOQUE.pode(c.clica, String(l[c.nome]))", "true", "o clique leva a um filtro que o arquivo não traz"),
        ("nao-solta", "TOQUE_IR(igual(a, aqui(v)) ? null : a)", "TOQUE_IR(a)", "clicar de novo não tira o filtro"),
        ("nao-apaga", "    if (c && !on) e.setAttribute('data-fora', '1');", "", "não se vê qual item está escolhido"),
    ], "powerbi_migracao/testes_clique.py"),
    "clique_no_plano": ("powerbi_migracao/desenho.py", [
        ("campo-de-outra-tabela", "por_campo.get((o.get(\"tabela\"), o.get(\"nome\")))", "next(iter(por_campo.values()), None)", "o clique filtra pelo campo errado"),
        ("esquece-o-surdo", "s, a in sem if a == alvo", "s, a in sem if False", "o plano perde o que o original deixava de fora"),
        ("clique-na-foto", "Motor.clique(p, foto ? null : cliques[toda.id])", "Motor.clique(p, cliques[toda.id])", "a conferência de layout pode sair filtrada"),
    ], "powerbi_migracao/testes_clique.py"),
    "estilo_moderno": ("powerbi_migracao/motor.js", [
        ("para-no-meio", "{ fim = true; poe(1); }", "{ fim = true; poe(0.97); }", "o desenho termina com o número arredondado pela animação"),
        ("sem-quadros", "setTimeout(acaba, ms + 250);", "", "com a página parada, o gráfico fica pela metade"),
        ("area-que-engana", "ss.length <= 3 && e.a <= 0 &&", "ss.length <= 3 &&", "a área sem o zero no eixo exagera a diferença"),
        ("perde-a-unidade", "filter(([k]) => !ROUPA.includes(k))", "filter(([k]) => k === 'mostra')", "o moderno mostra o número com outra unidade"),
        ("mostra-o-escondido", "p.visuais.filter((v) => v.tipo !== 'texto' || !atras(v))", "p.visuais", "aparece texto que o original escondia"),
        ("mostra-o-disfarce", "if (some(v, g)) e[g]", "if (false) e[g]", "aparece título que o original deixou da cor do cartão"),
        ("apaga-tudo", "else if (ss.length > 1) jeito.fora.add(n);", "else jeito.fora.add(n);", "a legenda desliga a última série"),
        ("some-no-escuro", "contraste(c) < 3; i++", "contraste(c) < 0; i++", "a cor do original some no cartão escuro"),
        ("numero-ilegivel", "'#ffffff' : '#11171c'}` }", "'#11171c' : '#ffffff'}` }", "número escuro dentro de barra escura"),
        ("abre-no-moderno", "includes(k) ? k : 'fiel'; } catch { return 'fiel'; }", "includes(k) ? k : 'claro'; } catch { return 'claro'; }", "o relatório abre fora do original que se homologa"),
    ], "powerbi_migracao/testes_moderno.py"),
    "estilo_na_foto": ("powerbi_migracao/desenho.py", [
        ("foto-moderna", "let estilo = foto ? 'fiel' : Motor.lembrado()", "let estilo = Motor.lembrado()", "a conferência de layout fotografa o estilo errado"),
    ], "powerbi_migracao/testes_moderno.py"),
    "combinacoes_do_html": ("powerbi_migracao/tela.py", [
        ("sem-limite", "        if total + _tamanho(g, ops) <= maximo:", "        if True:", "a consulta cresce sem teto"),
        ("periodo-do-original-some", '(X.TODOS, x.get("de") or "1900-01-01", x.get("ate") or "2999-12-31")', "(X.TODOS, None, None)", "o filtro combinado perde o período em que o original abre"),
        ("aspas-cruas", """if x in ("'", "\\\\") else""", "if False else", "nome com apóstrofo quebra a consulta"),
        ("mistura", "            extra.append(", "            base.append(", "a combinação entra nos números de um filtro só"),
        ("sem-lista", """    if any(e["p"] not in (escolhas if e["periodo"] else esc) for e in eixos):""", "    if False:", "filtro de dado pessoal quebra a consulta"),
    ], "powerbi_migracao/testes_tela.py"),
    "combinacoes_na_busca": ("powerbi_migracao/migrar.py", [
        ("falha-derruba", '        if estado != "SUCCEEDED":          # sem', "        if not grupos:          # sem", "a consulta grande que falha tira o visual do HTML"),
        ("linhas-demais", "        if len(base) + len(extra) > MAX_LINHAS:", "        if False:", "o arquivo passa do limite de linhas"),
        ("cpf-escondido", "all(ln[c] == dax.TODOS for c in fechados)", "True", "o CPF do filtro vai escondido no arquivo HTML"),
        ("cpf-no-disco", "        if len(base) == len(aberta):", "        if True:", "o CPF do filtro fica no arquivo de consultas prontas"),
        ("opcao-sem-numero", " for p, vs in pers.items() if p in com}", " for p, vs in pers.items()}", "o período aparece na tela sem número para mostrar"),
    ], "powerbi_migracao/testes_tela.py"),
    "um_para_um_lido": ("powerbi_migracao/leitor.py", [
        ("pbip-sem-cardinalidade", '**_um_para_um(_prop(no, "fromCardinality") == "one")', "**{}", "o .pbip perde a relação de um para um"),
    ], "powerbi_migracao/testes_relacoes.py"),
    "busca_retomada": ("powerbi_migracao/migrar.py", [
        ("so-na-memoria", "            fica(sql)\n        k, nums", "            pass\n        k, nums", "o programa fecha e todas as consultas rodam de novo"),
        ("pessoal-no-disco", "            guardado[sql] = linhas, t\n        return", "            guardado[sql] = linhas, t\n            guardado.gravar(sql) if isinstance(guardado, Prontas) else None\n        return", "resultado com dado pessoal vai para o disco"),
        ("numero-de-outra-conta", 'x["conta"] == conta and', "", "número de outro perfil ou warehouse entra no relatório"),
        ("numero-velho", "0 <= relogio() - x[\"quando\"] < self.VALE", "True", "número de ontem entra como de hoje"),
        ("data-nova", "agora = dt.datetime.fromtimestamp(min(guardado.quando.values()))", "pass", "a tela diz que o número é mais novo do que é"),
        ("nao-some", "        self.arquivo.unlink(missing_ok=True)", "        pass", "a próxima busca traz os números antigos"),
        ("demora-para-tudo", "        except conexao.Demorou as e:\n            return \"FAILED\", str(e), []\n", "", "uma consulta lenta impede todas as outras, sempre"),
        ("sem-impressao", "                    h.update(b)", "                    pass", "duas versões do arquivo saem com o mesmo sha256"),
    ], "powerbi_migracao/testes_busca.py"),
    "sql_longo": ("governanca/sql_util.py", [
        ("na-linha-de-comando", 'yield ["--json", "@" + nome]', 'yield ["--json", json.dumps(corpo)]', "o SQL longo falha no Windows (WinError 206)"),
        ("arquivo-fica", "            os.unlink(nome)", "            pass", "o SQL fica gravado na pasta temporária"),
        ("demora-sem-motivo", '    if estado in ("PENDING", "RUNNING"):', "    if False:", "a consulta demorada sai como falha sem motivo"),
    ]),
    "chave_de_tipo_diferente": ("powerbi_migracao/dax.py", [
        ("compara-como-numero", 'if {a, b} == {"txt", "num"} else sql', "if False else sql", "um código 'N/A' para a consulta inteira"),
    ], "powerbi_migracao/testes_relacoes.py"),
    "juncao_do_power_query": ("powerbi_migracao/leitor.py", [
        ("coluna-trazida-some", """ and sai and e.count(f'"{nova}"') == 2:""", ":", "a junção que traz coluna vira só um filtro, e a coluna some"),
        ("outra-consulta-calada", '                o["pendencias"].append(f"passo do Power Query a reproduzir: Table.NestedJoin com', '                str(f"passo do Power Query a reproduzir: Table.NestedJoin com', "a linha sem par entra na conta sem aviso"),
    ], "powerbi_migracao/testes_relacoes.py"),
    "juncao_no_sql": ("powerbi_migracao/dax.py", [
        ("filtro-da-outra-some", "pares + self._filtros_da_carga(par, 'x_.')", "pares", "a rodada antiga volta a somar"),
    ], "powerbi_migracao/testes_relacoes.py"),
    "ficticio_com_chaves": ("powerbi_migracao/ficticio.py", [
        ("juncao-sem-par", "        self.mae.update(pares)\n", "", "a junção do Power Query tira todas as linhas, e o painel de teste sai vazio"),
        ("codigo-citado-some", "            if self.n[t] <= 60:", "            if False:", "o filtro da carga não acha nenhuma linha, e o painel de teste sai vazio"),
        ("categoria-dada-como-vazia", "len(linhas[0]) > chaves and all(", "all(", "a tabela só de categorias sai no aviso de vazias"),
    ], "powerbi_migracao/testes_relacoes.py"),
    "troca_de_campo": ("powerbi_migracao/desenho.py", [
        ("opcoes-caladas", "                    if trocas:\n", "                    if False:\n", "o seletor vira pendência de origem, sem dizer o que ele fazia"),
        ("campo-fixo-calado", '        if v.get("seletor"):', "        if False:", "o visual que trocava de campo sai como igual"),
    ], "powerbi_migracao/testes_relacoes.py"),
    "datediff_na_prova": ("powerbi_migracao/prova.py", [
        ("so-maiusculas", '(?i)\\bdatediff', '\\bDATEDIFF', "o gerador de dados fictícios para no meio"),
    ], "powerbi_migracao/testes_relacoes.py"),
    "visoes": ("powerbi_migracao/visoes.py", [
        ("posicao-do-grupo", '            v["x"], v["y"] = v["x"] + g["x"], v["y"] + g["y"]\n', "            pass\n", "visual de grupo aparece fora do lugar"),
        ("grupo-escondido-aparece", 'not any(gru.get(g, d["oculto"]) for g, d', 'not any(False for g, d', "o que abre escondido cobre o resto da página"),
        ("visao-perdida", "    while falta and opcoes:", "    while False:", "o que só o botão mostra some da migração"),
        ("alvo-ignorado", "if alvo is None or k in alvo}", "if True}", "a página criada mostra o que o bookmark não muda"),
        ("pagina-para-cada-bookmark", "        if not mostra & falta:\n            break\n", "        if not mostra & falta and len(saida) > 2:\n            break\n", "cada bookmark vira página, mesmo sem nada novo"),
        ("tapado-aparece", "return w > 0 and h > 0 and", "return False and", "dois visuais um por cima do outro"),
        ("filtro-calado", 'for b in p.get("botoes") or [] if b["sobra"]]', 'for b in []]', "o botão que guarda filtro não é avisado"),
    ]),
    "visoes_no_desenho": ("powerbi_migracao/desenho.py", [
        ("repetido-conta-dobrado", '        if v.get("repetido"):', "        if False:", "a conta de visuais migrados infla"),
        ("consulta-repetida", "            if igual:\n", "            if False:\n", "a mesma consulta gasta cota uma vez por página"),
    ], "powerbi_migracao/visoes.py"),
    "guarda": ("governanca/guarda.py", [
        ("edita-gerado", "        g = gerador_de(a, lista, cwd)\n", "        g = None\n", "o agente edita arquivo gerado"),
        ("patch-escapa", "alvos += [a or b for a, b in NO_PATCH.findall(t)]", "alvos += []", "o apply_patch passa sem a guarda"),
        ("terminal-escapa", "        alvos += alvos_do_terminal(c)\n", "        pass\n", "o terminal muda arquivo gerado"),
        ("git-calado", "    if m:\n        return f\"`git", "    if False:\n        return f\"`git", "commit e push sem o sim"),
        ("databricks-calado", "        if not SO_LE.match(", "        if False and not SO_LE.match(", "deploy e job sem o sim"),
        ("script-calado", "if acao in GASTA and", "if False and", "script que gasta cota sem o sim"),
        ("opcao-antes", '            depois_de_opcao = "=" not in t\n            continue', "            break", "--perfil antes do verbo esconde a consulta"),
        ("valor-de-opcao", "        if not depois_de_opcao:\n            break", "        break", "o valor da opção é lido como verbo, e o verbo passa"),
        ("recortes-calado", '"ler", "recortes",', '"ler",', "os recortes gastam cota sem o sim"),
        ("homologar-calado", '"homologar", "detectar"', '"detectar"', "a homologação consulta o Power BI e o Databricks sem o sim"),
        ("executar-calado", "    if EXECUTA.search(c):", "    if False:", "comparar --executar gasta cota sem o sim"),
        ("projeto-calado", "            if (nome, acao) in NO_PROJETO:", "            if False:", "desfazer escreve no projeto do Power BI sem o sim"),
        ("pergunta-a-toa", ', ("mudar.py", "conferir")}', "}", "conferência que só lê arquivo interrompe a pessoa"),
        ("guia-sem-classe", "            out.add(f\"{nome} {acao}\")", "            pass", "comando novo num guia passa calado"),
        ("credencial", "    if any(CREDENCIAL.search(t)", "    if False and any(CREDENCIAL.search(t)", "a credencial aparece na conversa"),
        ("token-no-arquivo", "        if TOKEN.search(", "        if False and TOKEN.search(", "token vai para um arquivo do repositório público"),
        ("entrada-vazia-libera", "    if not nome:\n        r = (\"ask\",", "    if not nome:\n        r = (\"allow\",", "pedido que a guarda não entende passa"),
        ("laco-no-fim", '    if pedido.get("stop_hook_active"):', "    if False:", "o pedido de fechamento vira laço"),
        ("fim-calado", "    if not mudou or fechou:", "    if True:", "o agente termina sem o fechamento"),
        ("matcher", '            if i.get("matcher"):', "            if False:", "ferramenta de nome novo passa sem a guarda"),
        ("texto-vira-comando", "[sem_textos(c) for c in campos(args, COMANDOS)]", "campos(args, COMANDOS)", "a guarda barra o relatório que só cita o comando"),
        ("esconde-no-texto", "    if INTERPRETA.search(c):", "    if False:", "git push escondido em bash -c passa"),
        ("lembrete-calado", "    if not (SAIU_COM_ERRO.search(r) and", "    if True or not (SAIU_COM_ERRO.search(r) and", "o comando falha e ninguém lembra do histórico"),
        ("desvia-conexao", "    if AMBIENTE.search(c):", "    if False:", "o agente troca a conexão do Databricks"),
        ("config-morta", "if not m or not (raiz / m.group(1)).is_file() or", "if not m or", "o hook aponta para script que não existe"),
    ]),
    "inventario": ("docs/gerar_inventario.py", [
        ("apaga-sem-acesso", "    if SECAO not in texto:", "    if True:", "sem acesso, o gerador apaga o retrato do workspace"),
        ("publica-local", ', ".local", "node_modules"}', "}", "pasta fora do Git aparece no inventário público"),
    ]),
    "bootstrap": ("bootstrap.py", [
        ("instala-sem-sim", '        elif perguntar(f"Instalar', '        elif True or perguntar(f"Instalar', "instala ferramenta sem a pessoa aceitar"),
        ("enter-vale-sim", 'in ("s", "sim")', 'in ("s", "sim", "")', "enter vira sim"),
        ("falta-passa", "    if not ok:\n", "    if False:\n", "conferir segue com o obrigatório faltando"),
        ("falha-sai-zero", "    return 1 if ruins else 0\n", "    return 0\n", "checagem que falha sai com 0"),
        ("versao-errada", "if instaladas.get(n.lower()) != v]", "if n.lower() not in instaladas]", "biblioteca na versão errada conta como pronta"),
    ]),
    "pacote": ("powerbi_migracao/pacote.py", [
        ("sai-da-pasta", 'if nome.startswith(("/", "\\\\")) or ".." in partes or any(":" in x for x in partes):', "if False:", "o .zip grava fora da pasta dele"),
        ("atalho-entra", " and not stat.S_ISLNK(i.external_attr >> 16)", "", "o atalho do .zip entra como se fosse relatório"),
        ("senha-calada", "if any(i.flag_bits & 0x1 for i in infos):", "if False:", "zip com senha aparece como corrompido, sem dizer o que fazer"),
        ("disco-cheio", "if sum(i.file_size for i, _ in out) + FOLGA_DISCO > livre:", "if False:", "o .zip enche o disco"),
    ]),
    "licoes": ("governanca/licoes.py", [
        ("trava-sumida", 'trava["trecho"] not in arq.read_text(encoding="utf-8")', "False", "a trava foi apagada, e o caso segue como resolvido"),
        ("trava-sem-arquivo", "    if not arq.is_file():\n        return [f", "    if not arq.is_file():\n        return [] and [f", "a trava aponta para arquivo que não existe"),
        ("volta-sem-tentativa", "if voltas(c) > 0 and not tent:", "if False:", "erro que voltou sem dizer o que já não serviu"),
        ("volta-so-leitura", 'if voltas(c) > 0 and (trava or {}).get("tipo") == "leitura"', 'if False and (trava or {}).get("tipo") == "leitura"', "erro que voltou fecha só com a regra escrita"),
        ("volta-em-data", ' - 1 + len(caso.get("voltou_em") or [])', " - 1", "volta sem lição nova não conta"),
        ("descarte-sem-motivo", '("tentou", "resultado", "descartada"))]', '("tentou", "resultado"))]', "tentativa descartada sem o porquê"),
        ("licao-nova-solta", "if int(lic[1:]) >= EXIGE_DESDE and lic not in vistos]", "if False]", "lição nova sem dizer o que impede de novo"),
        ("sem-busca", "        if not isinstance(parecidas, list):", "        if parecidas is None:\n            pass\n        elif not isinstance(parecidas, list):", "lição nova sem dizer o que a busca achou"),
        ("historico-velho", "if not e and (not arq.is_file() or", "if False and (not arq.is_file() or", "o HISTORICO.md velho passa"),
        ("saida-zero", "    return 1 if e else 0", "    return 0", "o checar acha a falha e sai com código 0"),
        ("busca-traz-tudo", "        if nota >= MINIMO:", "        if True:", "a busca responde com lição sem relação"),
    ]),
    "workflows": ("governanca/workflows.py", [
        ("action-por-tag", 'if not re.fullmatch(r"[^@]+@[0-9a-f]{40}", alvo):', "if False:", "action por tag ou branch passa"),
        ("permissao-solta", "    if not isinstance(perm, dict) or any(", "    if isinstance(perm, dict) and any(", "workflow sem permissions passa"),
        ("permissao-no-job", 'or job.get("permissions") == "write-all":', "and False:", "job com escrita passa"),
        ("segredo-no-job", 'SEGREDO.search(t) for t in _textos(job.get("env"))', 'False for t in _textos(job.get("env"))', "todo passo do job vê o token"),
        ("segredo-no-topo", 'SEGREDO.search(t) for t in _textos(d.get("env"))', 'False for t in _textos(d.get("env"))', "todo job vê o token"),
        ("injecao", 'if DE_FORA.search(str(p.get("run") or "")):', "if False:", "texto de fora vira comando"),
        ("bundle-esquecido", 'or falta or sobra:', "or sobra:", "bundle novo fica fora do deploy sem ninguém ver"),
        ("cli-solto", 'and not com.get("version"):', "and False:", "o CLI muda sozinho no deploy"),
        ("credencial-no-disco", 'com.get("persist-credentials") is not False:', 'com.get("persist-credentials") is True:', "o checkout deixa o token do Git no disco"),
        ("fork-com-segredo", "if g in nomes]", "if False]", "código de fork roda com os segredos"),
        ("token-na-saida", "({m.group(0)[:4]}…)", "({m.group(0)})", "a checagem mostra o token no log público"),
    ]),
    "portas": ("governanca/portas.py", [
        ("cabecalho-quebrado", "    ruins += cabecalhos(raiz)\n", "", "a skill que o Copilot não carrega passa como igual (L161)"),
        ("cabecalho-incompleto", "        if not isinstance(d, dict) or", "        if False and", "skill sem descrição passa"),
        ("nome-ou-tamanho", '        elif d.get("name") != arq.parent.name or', "        elif False and", "skill com o nome de outra pasta passa"),
        ("skill-sem-fechamento", '        if d and "/fechar-entrega" not in partes[2]', '        if False and "/fechar-entrega" not in partes[2]', "a skill termina sem o Outcome Brief"),
        ("agents-sem-checagem", "    ruins += instrucoes(raiz)\n", "", "o AGENTS.md cresce até o agente não ler"),
        ("agents-grande", "    if len(dado) > AGENTS_MAX:", "    if False:", "o AGENTS.md passa do tamanho"),
        ("seguranca-no-fim", "onde > len(dado) // 2", "False", "a segurança vai para o fim, onde o corte pega"),
    ]),
    "gerados": ("governanca/gerados.py", [
        ("padrao-morto", "if not any(casa(a, p) for a in arquivos)]", "if False]", "a lista aponta para arquivo que não existe mais"),
        ("esquecido", "if not a.endswith(\".py\") and", "if False and", "arquivo gerado fora da lista passa"),
        ("doc-velho", "    if doc != documento(lista):", "    if False:", "o GERADOS.md fica para trás"),
        ("saida-zero", "        return 1 if e else 0\n", "        return 0\n", "o comando diz que o arquivo gerado se edita"),
    ]),
    "loop": ("noturno/noturno.py", [
        ("pasta-fora-do-loop", 'if (pathlib.Path(pasta) / "FORA_DO_LOOP.md").exists():', "if False:",
         "o loop pega tarefa de uma pasta que o dono tirou dele"),
        ("teste-quebrado-passa", "    ok = (r.returncode == 0) if ok_se_zero else (r.returncode != 0)", "    ok = True",
         "o checar libera o push com teste quebrado"),
        ("fila-fora-de-ordem", "        return list(ex.map(fn, itens))",
         "        return [f.result() for f in concurrent.futures.as_completed([ex.submit(fn, i) for i in itens])]",
         "a página de um endereço fica com o conteúdo de outro"),
        ("mutantes-esquecidos", "em_filas(um_passo, juntos) + em_filas(um_passo, sozinhos, 1)}", "em_filas(um_passo, juntos)}",
         "o checar deixa de rodar os mutantes"),
        ("teste-do-ci-pulado", "return testes_sem_rede.comandos(texto, fora={VALIDAR_DOCS})",
         "return [c for c in testes_sem_rede.comandos(texto, fora={VALIDAR_DOCS}) if c[1] in ('testar', 'validar', 'checar')]",
         "o loop envia ao main sem rodar todo teste do CI"),
    ]),
    "brief": ("noturno/brief.py", [
        ("bloco-aberto", "return resto.split(FECHA, 1)[0] if FECHA in resto else None", "return resto.split(FECHA, 1)[0]",
         "relatório cortado, sem o fecho do bloco, passa"),
        ("fora-da-ordem", "    if ordem != CAMPOS:", "    if set(ordem) != set(CAMPOS):", "campos trocados ou repetidos passam"),
        ("status-inventado", "    if st not in STATUS:", "    if False:", "Status que o contrato não tem"),
        ("outcome-vazio", '    if _vazio(v["Outcome"]):', "    if False:", "relatório sem dizer o resultado"),
        ("sem-prova", "    if not 1 <= len(provas) <= 5:", "    if len(provas) > 5:", "relatório sem nenhuma prova"),
        ("provas-demais", "    if not 1 <= len(provas) <= 5:", "    if not provas:", "mais de 5 provas"),
        ("prova-sem-base", "    if ruins:", "    if False:", "prova sem dizer se foi vista ou só relatada"),
        ("prova-sem-local", "    if sem_local:", "    if False:", "prova que ninguém consegue conferir"),
        ("done-com-acao", "        if not acao:", "        if False:", "DONE com ação do dono pendente"),
        ("done-com-lacuna", "        if not gaps:", "        if False:", "DONE com lacuna aberta"),
        ("done-com-falha", '        if any("/fail]" in p for p in provas):', "        if False:", "DONE com prova que falhou"),
        ("done-relatado", '        if not any(p.startswith("- [direct/pass]") for p in provas):', "        if False:",
         "DONE só com o que outro disse"),
        ("revisao-sem-acao", '    if st in {"REVIEW", "DECIDE", "BLOCKED"} and acao:', "    if False:", "espera o dono sem dizer o quê"),
        ("bloqueio-sem-lacuna", "        if gaps:", "        if False:", "BLOCKED ou FAILED sem dizer o que falta"),
        ("bloqueio-sem-proximo", '        if _vazio(v["Next"]):', "        if False:", "BLOCKED ou FAILED sem próximo passo"),
        ("decide-sem-decisao", '    if st == "DECIDE" and _vazio(v["Open"]):', "    if False:", "DECIDE sem a decisão"),
        ("itens-demais", '        if len([i for i in v[c] if i.startswith("- ")]) > 3:', "        if False:", "Next ou Open com mais de 3 itens"),
        ("noite-fora", "if p.stem >= DESDE)", "if p.stem > DESDE)", "a primeira noite obrigatória não é conferida"),
        ("validar-saida-zero", "        sys.exit(1 if erros else 0)", "        sys.exit(0)", "o validar acha o erro e sai com código 0"),
    ]),
}


# portão cujos casos só rodam com uma biblioteca ou com o Node: sem ela, o mutante sairia VIVO sem ter sido avaliado
PRECISA = dict.fromkeys(("regressao_powerbi", "melhorias_powerbi", "dados_ficticios", "muitos_para_muitos", "chave_de_tipo_diferente", "juncao_no_sql", "ficticio_com_chaves", "datediff_na_prova"), "duckdb") | {"formas": "node"}


def copiar(destino):
    """Copia a árvore de trabalho (versionados e novos, sem os ignorados) para o destino."""
    nomes = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "-z"], cwd=RAIZ, capture_output=True,
                           text=True, check=True).stdout.split("\0")
    for nome in filter(None, nomes):
        origem = RAIZ / nome
        if origem.is_file():
            (destino / nome).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(origem, destino / nome)


def rodar_testar(raiz, script):
    """(passou, casos em FALHA, última linha da saída)."""
    amb = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8"}
    try:
        r = subprocess.run([sys.executable, script, "testar"], cwd=raiz, env=amb, capture_output=True, text=True,
                           encoding="utf-8", timeout=LIMITE_S)
    except subprocess.TimeoutExpired:
        return False, [], f"passou de {LIMITE_S} s"
    casos = re.findall(r"^FALHA\s+(.+)$", r.stdout, re.M)
    linhas = (r.stdout + r.stderr).strip().splitlines()
    return r.returncode == 0, casos, linhas[-1] if linhas else "sem saída"


def avaliar(raiz, script, mutantes, teste=None):
    """[(id, veredito, detalhe)] de um portão; `teste` é o script que roda o `testar`, se não for o próprio. Escreve só em `raiz`, que tem de ser uma cópia, e a restaura."""
    arq = pathlib.Path(raiz) / script
    original = arq.read_text(encoding="utf-8")
    teste = teste or script
    passou, casos, fim = rodar_testar(raiz, teste)
    if not passou:
        return [("(sem mutante)", "BASE", (casos or [fim])[0])]
    out = []
    for mid, velho, novo, risco in mutantes:
        n = original.count(velho)
        if n != 1:
            out.append((mid, "OBSOLETO", f"o trecho aparece {n} vezes"))
            continue
        arq.write_text(original.replace(velho, novo), encoding="utf-8")
        passou, casos, fim = rodar_testar(raiz, teste)
        out.append((mid, "VIVO", risco) if passou else (mid, "pego", casos[0]) if casos else (mid, "QUEBROU", fim))
    arq.write_text(original, encoding="utf-8")
    return out


def em_lotes(mutantes, tamanho=LOTE):
    return [mutantes[i:i + tamanho] for i in range(0, len(mutantes), tamanho)]


def juntar(resultados):
    """O resultado de um portão a partir dos lotes, na ordem. `testar` que falha sem mutante invalida o portão inteiro."""
    linhas = [x for lote in resultados for x in lote]
    base = [x for x in linhas if x[1] == "BASE"]
    return base[:1] or linhas


def avaliar_portoes(portoes, copias):
    """Gera (nome, resultado de `avaliar`) de cada portão, na ordem; cada lote usa sozinho uma das `copias`."""
    livres = queue.Queue()
    for c in copias:
        livres.put(c)

    def um_lote(script, lote, teste):
        copia = livres.get()
        try:
            return avaliar(copia, script, lote, *teste)
        finally:
            livres.put(copia)

    with concurrent.futures.ThreadPoolExecutor(len(copias)) as ex:
        pedidos = [(nome, [ex.submit(um_lote, script, lote, teste) for lote in em_lotes(mutantes)])
                   for nome, (script, mutantes, *teste) in portoes.items()]
        for nome, lotes in pedidos:
            yield nome, juntar([f.result() for f in lotes])


def cmd_checar(argv):
    nomes = list(PORTOES)
    if argv:
        if len(argv) != 2 or argv[0] != "--portao" or argv[1] not in PORTOES:
            sys.exit(f"uso: checar [--portao {'|'.join(PORTOES)}]")
        nomes = [argv[1]]
    total, ruins, pulados = 0, 0, []
    with tempfile.TemporaryDirectory() as tmp:
        avaliados = {}
        for nome in nomes:
            mutantes = PORTOES[nome][1]
            if (b := PRECISA.get(nome)) and not (shutil.which(b) if b == "node" else importlib.util.find_spec(b)):
                print(f"AVISO    {nome}: NÃO AVALIADO, falta {b} ({len(mutantes)} mutantes)")
                pulados.append(nome)
                continue
            avaliados[nome] = PORTOES[nome]
        lotes = sum(len(em_lotes(p[1])) for p in avaliados.values())
        copias = [pathlib.Path(tmp) / str(i) for i in range(min(COPIAS, lotes))]
        for c in copias:
            copiar(c)
        for nome, resultado in avaliar_portoes(avaliados, copias) if copias else ():
            for mid, veredito, detalhe in resultado:
                total += 1
                ruins += veredito != "pego"
                print(f"{veredito:<8} {nome}/{mid}: {detalhe[:150]}", flush=True)
    print(f"{total - ruins} de {total} mutantes pegos" + (f"; não avaliado: {', '.join(pulados)}" if pulados else ""))
    return 1 if ruins or not total else 0


BRINQUEDO = '''import sys
def pronto(prova):
    if not prova:
        return False
    return True
ok = pronto("x") and not pronto("")
print("ok    casos" if ok else "FALHA sem prova não é pronto")
sys.exit(0 if ok else 1)
'''


def cmd_testar(_argv):
    falhas = 0

    def caso(nome, cond):
        nonlocal falhas
        falhas += not cond
        print(("ok    " if cond else "FALHA ") + nome)

    with tempfile.TemporaryDirectory() as tmp:
        arq = pathlib.Path(tmp) / "b.py"

        def veredito(velho, novo, fonte=BRINQUEDO):
            arq.write_text(fonte, encoding="utf-8")
            return avaliar(tmp, "b.py", [("m", velho, novo, "risco")])[0][1]
        caso("trava retirada e teste que reprova: pego", veredito("if not prova:", "if False:") == "pego")
        caso("o script volta ao original depois do mutante", arq.read_text(encoding="utf-8") == BRINQUEDO)
        (pathlib.Path(tmp) / "cadeia.py").write_text("import subprocess, sys\nr = subprocess.run([sys.executable, 'b.py'], capture_output=True).returncode\n"
                                                     "print('FALHA a cadeia' if r else 'ok    a cadeia')\nsys.exit(r)\n", encoding="utf-8")
        arq.write_text(BRINQUEDO, encoding="utf-8")
        caso("mutante num módulo, pego pelo teste em cadeia",
             avaliar(tmp, "b.py", [("m", "if not prova:", "if False:", "risco")], "cadeia.py")[0][1:] == ("pego", "a cadeia"))
        caso("teste que não cobre a trava: VIVO",
             veredito("if not prova:", "if False:", BRINQUEDO.replace(' and not pronto("")', "")) == "VIVO")
        caso("erro de execução não conta como pego: QUEBROU", veredito("    return True", "    return nada") == "QUEBROU")
        caso("trecho que sumiu: OBSOLETO", veredito("if not provas:", "if False:") == "OBSOLETO")
        caso("trecho repetido: OBSOLETO", veredito("pronto(", "x(") == "OBSOLETO")
        caso("teste que já falha sem mutante: BASE",
             veredito("if not prova:", "if False:", BRINQUEDO.replace("return False", "return True")) == "BASE")
    # os lotes em paralelo dão o mesmo que a fila, na mesma ordem, e nenhum defeito se perde num lote do fim
    pega, passa = ("if not prova:", "if False:", "risco"), ("def pronto(prova):", "def pronto(prova):  # nada muda", "risco")
    muitos = [(f"m{i}", *(passa if i == LOTE + 1 else pega)) for i in range(2 * LOTE + 1)]
    caso("nenhum mutante se perde na divisão em lotes", [m for lote in em_lotes(muitos) for m in lote] == muitos)
    with tempfile.TemporaryDirectory() as tmp:
        copias = [pathlib.Path(tmp) / str(i) for i in range(2)]
        for c in copias:
            c.mkdir()
            (c / "b.py").write_text(BRINQUEDO, encoding="utf-8")
            (c / "ruim.py").write_text(BRINQUEDO.replace("return False", "return True"), encoding="utf-8")
        fila = avaliar(copias[0], "b.py", muitos)
        saida = list(avaliar_portoes({"a": ("b.py", muitos), "ruim": ("ruim.py", muitos), "z": ("b.py", muitos[:1])}, copias))
        caso("em paralelo, os portões saem na ordem da lista", [n for n, _ in saida] == ["a", "ruim", "z"])
        caso("em paralelo, o resultado é o da fila, com o VIVO do segundo lote",
             saida[0][1] == fila and [m for m, v, _ in fila if v == "VIVO"] == [f"m{LOTE + 1}"])
        caso("teste que já falha sem mutante sai uma vez só, não uma por lote", [v for _, v, _ in saida[1][1]] == ["BASE"])
        caso("as cópias voltam ao original", all((c / "b.py").read_text(encoding="utf-8") == BRINQUEDO for c in copias))
    ids = [(p, m[0]) for p, (_, ms, *_t) in PORTOES.items() for m in ms]
    caso("identificador de mutante não se repete no portão", len(ids) == len(set(ids)))
    obsoletos = [f"{p}/{m[0]}" for p, (s, ms, *_t) in PORTOES.items() for m in ms
                 if (RAIZ / s).read_text(encoding="utf-8").count(m[1]) != 1]
    caso("todo mutante acha o trecho uma vez no script" + (f": {', '.join(obsoletos)}" if obsoletos else ""), not obsoletos)
    print(f"{falhas} falha(s)")
    return 1 if falhas else 0


if __name__ == "__main__":
    cmds = {"checar": cmd_checar, "testar": cmd_testar}
    if len(sys.argv) < 2 or sys.argv[1] not in cmds:
        sys.exit(__doc__)
    sys.exit(cmds[sys.argv[1]](sys.argv[2:]))

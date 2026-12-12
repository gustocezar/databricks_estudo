# Catálogo de regras com vigência e retroalimentação

> Prática P41 do [framework](../../docs/04_FRAMEWORK.md). Criado em 26/11/2026. O negócio responde pelo
> [questionário](../questionario/QUESTIONARIO_NEGOCIO.md).

## Para que serve

As regras de qualidade mudam com o tempo: um produto novo passa a aceitar outra periodicidade, um tipo de evento
passa a ser válido, um limite fica mais rígido. Se a regra nova julgar o dado antigo, o passado começa a "falhar" e
ninguém consegue explicar o salto no painel. O catálogo resolve isso em três partes:

1. **Cada regra tem versões com vigência pela data do dado.** O evento de outubro é julgado pela versão de outubro,
   mesmo que o job rode em dezembro.
2. **Cada versão nasce de uma resposta do negócio** (questionário), com motivo, origem e aprovação.
3. **Cada falha é triada.** A triagem decide se o problema é o dado ou a regra, e isso volta para o questionário.

```
questionário do negócio ──► catalogo_regras.yml (versão, vigência, dono, limite)
        ▲                          │ gerar_catalogo.py gerar
        │                          ▼
        │              YAML do DQX (filter pela data + user_metadata.versao)
        │              pos_venda.regras.catalogo_regras + versao_vigente()
        │                          │
        │                          ▼
        │              barreira diária e DQX ──► v_falhas_regras (dia × regra × versão)
        │                                              │
 regra_errada ◄── triagem_regras ◄── v_triagem_pendente (semanas acima do limite, sem triagem)
 (versão nova)        │
                      └── dado_ruim ──► plano de ação (origem corrige)
```

## Arquivos

| Arquivo | O que é |
|---|---|
| [catalogo_regras.yml](catalogo_regras.yml) | **a fonte**: 17 regras, cada uma com versões: 11 erros da barreira e 6 avisos (o `evento_repetido`, de unicidade, aprovado em 02/12, o `ponto_venda_sem_codigo`, do I38, e o `baixa_informada_no_prazo`, de tempestividade, aprovados em 08/12) |
| [gerar_catalogo.py](gerar_catalogo.py) | valida, testa, gera o YAML do DQX e o SQL, aplica, confere e compara o ensaio |
| [eval_vigencia.py](eval_vigencia.py) | eval sem rede: cada linha é julgada pela versão do dia dela, no catálogo, no DQX, na barreira e na visão de falhas (pós-venda, ensaio e piloto C08) |
| [catalogo_regras.sql](catalogo_regras.sql) | gerado: tabelas, função e visões em `pos_venda.regras` |
| [ensaio/vigencia_periodicidade.yml](ensaio/vigencia_periodicidade.yml) | ensaio **fictício**: `QUINZENAL` aceita a partir de 05/01/2027 |
| [features/](features/catalogo_regras.feature) | 8 cenários BDD do catálogo, fora do portão da carga |
| `../../dqx_codigo/checks_pendencias.yml` | gerado: o YAML do DQX como código (não edite à mão) |

## Objetos em `pos_venda.regras`

| Objeto | O que mostra |
|---|---|
| `catalogo_regras` (tabela) | uma linha por regra e versão: título de negócio, tipo, dimensão de qualidade, dono, vigência, limite, expressão, motivo, origem e aprovação |
| `triagem_regras` (tabela) | as triagens do negócio; a tabela só aceita as 4 classificações (`CHECK`) |
| `versao_vigente(regra, dia)` (função) | a versão aprovada que vale para o dado daquele dia |
| `v_falhas_regras` | falhas por dia, fonte (barreira ou DQX), regra, versão e dimensão, com zero quando a regra passou (L84) |
| `v_triagem_pendente` | semanas acima do limite que ninguém triou ainda: a pauta do rito semanal |
| `v_mudancas_regras` | as datas em que alguma regra mudou, para marcar nos painéis |
| `v_retroalimentacao` | por regra, com a dimensão: falhas, semanas pendentes, o que a triagem concluiu e a taxa de falso positivo |

**Outro domínio, outro destino (T4.8 do piloto C08, 06/12/2026).** `ddl(cat, destino)` cria os mesmos objetos em
outro schema: o destino traz o schema, os textos e o corpo da `v_falhas_regras` (o que muda de um domínio para
outro); sem destino, sai o pos_venda, igual byte a byte. `multibase({base: catálogo})` junta os catálogos de várias
bases num só, e cada regra leva a base e a coluna de data dela (o `regra_id` continua único no domínio). Exemplo de
uso: `sql_regras()` em `dominios/piloto_credito/gerar_medalhao.py`, aplicado com `gerar_medalhao.py aplicar regras`.

## Dimensão de qualidade (aprovada em 29/11/2026)

Cada regra tem uma `dimensao`, no padrão `dimensao_r18` do `regulatory_data_governance`: completude, validade,
consistência, unicidade ou tempestividade. O dono aprovou a classificação em 29/11 (item C12 do
[loop noturno](../../noturno/README.md)):

| Dimensão | Regras |
|---|---|
| completude (4) | `pendencia_id_nulo`, `baixa_sem_data_ou_valor_pago`, `email_ausente`, `forma_pagamento_ausente` |
| validade (6) | `tipo_evento_invalido`, `status_cobranca_invalido`, `valor_parcela_nao_positivo`, `uf_invalida`, `cliente_menor_de_idade`, `periodicidade_fora_do_dominio` |
| consistência (4) | `valor_total_inconsistente`, `vencimento_nao_anterior_ao_evento`, `atraso_nao_confere_com_as_datas`, `valores_fora_da_regra` |

A dimensão é da regra, não da versão: classificar não cria versão nova, e uma versão nova herda a dimensão da regra.
Ela entra no `user_metadata` do DQX, na coluna `dimensao` de `catalogo_regras`, `v_falhas_regras` e `v_retroalimentacao`, e
na nota por dimensão do painel de qualidade (`pos_venda.dq.v_painel_dimensao`, desde 30/11). Nenhuma regra em vigor
cobre unicidade nem tempestividade. Hoje a duplicata fica no DQX Studio e o frescor na sustentação.

## Dimensões novas, severidade e score (07/12/2026, P51)

Desde 07/12, o validador aceita 12 dimensões: as 5 de cima e integridade, volume, reconciliação, estabilidade,
acurácia, conformidade e consistência semântica. Nenhuma regra aprovada mudou de dimensão.

Cada regra pode declarar `severidade`: P0 (crítica, só em regra de erro), P1, P2 ou P3. Sem declaração, vale a
derivada do tipo (erro = P1, aviso = P2), e `catalogo_regras.severidade_origem` mostra isso. No `padrao`, dois
campos opcionais: `dimensoes_esperadas` (padrão: as 5 originais) e `meta_score` (nula = sem meta aprovada).

| Visão | O que mostra |
|---|---|
| `v_score_dimensao` | nota de 0 a 100 por dia, fonte e dimensão; dimensão esperada sem regra = `desconhecido` |
| `v_score_qualidade` | nota do dia, cobertura, dimensões sem regra, regras P0 violadas e status (`vetado`, `parcial`, `sem_meta`, `certificavel`, `abaixo_da_meta`) |

A nota é 100 × Σ peso × (1 − taxa) ÷ Σ peso, com peso 4, 3, 2 e 1 de P0 a P3. Uma regra P0 acima do limite aceito
veta o dia, mesmo com nota alta. Aplicadas em 07/12. No pos_venda: nenhuma regra P0 (é decisão do dono). A barreira
tem 236 dias com nota média de 99,97 e cobertura 0,6; o DQX como código tem 7 dias, entre 98,46 e 99,50, com
cobertura 0,8. Todos os dias estão `parcial`, porque tempestividade não tem regra (e, na barreira, unicidade também
não).

## Regra `evento_repetido`: proposta e aprovada em 02/12/2026

Item C13, a pedido do dono: uma regra de **aviso** da dimensão **unicidade**.
- **Check do DQX:** `is_unique` em `pendencia_id + tipo_evento + data_extracao`, com `limite_taxa: 0.01`.
- **Medido no bronze em 01/12:** 10.681 de 1.718.895 eventos (0,62%) repetem a chave. A silver já descarta a
  duplicata, por isso é aviso, não erro.
- **Situação:** o dono aprovou a versão 1 em 02/12, que vale desde sempre (`vigente_de: null`), como as outras
  versões 1: a duplicata existe em toda a história e a regra só avisa. Ela entra no YAML do DQX como código
  (`dqx_codigo/checks_pendencias.yml`, 15 checagens) e na conferência de "uma versão por dia". Não entra na barreira.
  A Studio já tinha o aviso equivalente, `evento_unico_por_dia_pendencia_tipo`, na janela dos eventos aptos da silver.
- **Tempestividade:** sem regra por linha, porque toda baixa é registrada no mesmo dia. Fica no SLA da carga
  (`pos_venda.sustentacao.sla_diario`) e no frescor das tabelas (USO01 da conformidade).

Desde 02/12, o `validar` aceita regra só com versão `proposta` (ou `recusada`): é uma regra que ainda não vale.

## Como mudar uma regra

1. O negócio responde aos blocos A e D do questionário. Exemplo: "a partir de 05/01/2027, `QUINZENAL` é válida".
2. No catálogo, acrescente a versão nova com `status: proposta`, `vigente_de`, `motivo` e `origem`. Não mexa na
   versão anterior ainda.
3. Com a aprovação do dono:
   - a nova passa a `status: aprovada`, com `aprovado_por` (o papel) e `aprovado_em`;
   - a anterior ganha `vigente_ate` igual ao `vigente_de` da nova.
4. Rode a sequência abaixo e registre a mudança no CHANGELOG.

```bash
python3 regras/catalogo/gerar_catalogo.py validar
python3 regras/catalogo/eval_vigencia.py avaliar
python3 regras/catalogo/gerar_catalogo.py aplicar
python3 regras/catalogo/gerar_catalogo.py conferir
cd regras && .venv/bin/behave catalogo/features
```

O `validar` recusa:
- buraco ou sobreposição entre versões;
- versão nova sem motivo;
- versão aprovada sem aprovação;
- regra de erro diferente da barreira.

O `conferir` garante que, em cada dia da base, cada regra tem exatamente uma versão.

## Eval da vigência (06/12/2026)

O `eval_vigencia.py` confere, sem rede e em todo push (CI), que a regra só vale no seu período. Ele testa uma linha
sintética em cada fronteira de versão: o dia antes da troca, o dia da troca e os extremos do tempo. Roda em três
conjuntos: o pós-venda, o ensaio fictício e as 4 bases do piloto C08.

| Código | Parte do fluxo | O que precisa valer |
|---|---|---|
| V1 | catálogo | em cada dia, exatamente uma versão aprovada por regra |
| V2 | arquivo do DQX que o job lê | em cada dia, roda só a checagem da versão do dia: `filter` na coluna de data do catálogo, início inclusive e fim exclusive, e a checagem é a daquela versão |
| V3 | barreira da silver | uma regra cujas versões aprovadas julgam diferente só passa se a barreira gerada trouxer cada versão com as suas datas e a sua checagem (pós-venda, desde o D01); senão, as versões têm de julgar igual |
| V4 | `v_falhas_regras` | a versão, e com ela o limite aceito, sai da data do dado, não da data da execução |
| V5 | impressão digital do DQX | cada versão aprovada tem no arquivo do DQX uma checagem com `rule_fingerprint` própria, sem colisão com outra regra ou versão; é o elo entre as métricas por checagem do DQX (`check_metrics`, desde a 0.17.0) e a regra e a versão do catálogo (N91, 10/12/2026) |

O `testar` planta 11 defeitos (e um caso de controle, que não pode falhar) e confere que a eval pega cada um. Exemplos:
- versões sobrepostas e buraco entre versões;
- arquivo do DQX sem o filtro;
- fim da versão 1 um dia depois;
- versões trocadas no `user_metadata`;
- filtro na coluna errada;
- checagem diferente da versão;
- visão que não olha a data;
- versão 2 de uma regra de erro com outra checagem, no pós-venda e no piloto.

Resultado de 06/12/2026, com 17 de 17 no `testar`:

| Conjunto | Regras com mais de uma versão | V1 a V4 |
|---|---|---|
| pós-venda | nenhuma | ok |
| ensaio fictício | periodicidade (aviso; a checagem muda em 05/01/2027) | ok: é aviso, e o DQX aplica a versão do dia |
| piloto C08 | 6 avisos (só o limite muda em 06/12/2026) | ok nas 4 bases |

Em 10/12/2026 (N91), com a V5: 27 de 27 no `testar` (4 casos novos, 2 deles mutações: o arquivo sem filtro faz as
versões 1 e 2 da `email_ausente`, que só mudam o limite, colidirem; o arquivo sem a versão 2 de uma regra deixa a
versão sem impressão). No `avaliar`, 19 impressões no pós-venda (2 regras com duas versões), 20 no ensaio e de 4 a 7
por base no piloto. A conta replica a do DQX 0.17.2 (`rule.compute_rule_fingerprint`: nome, criticidade, função,
argumentos informados, filtro e `for_each_column`; o `user_metadata` fica fora).

Em 12/12/2026 (N95), a réplica foi conferida contra as métricas reais. O DQX como código passou a gravar as próprias
métricas por checagem (`check_metrics`) em `pos_venda.dqx_codigo.dq_metricas_checagens`, e
`eval_vigencia.py metricas` (warehouse) compara as duas coisas. Na execução de 12/12, as 21 impressões calculadas são
iguais às 21 do DQX. Cada checagem checou exatamente as linhas do filtro da sua vigência: v1 com 1.726.990 linhas (até
10/01), v2 com 25.115 (desde 11/01) e as sem versão com as 1.752.105. O `testar` tem 31 casos, 4 deles da comparação.

```bash
python3 regras/catalogo/eval_vigencia.py avaliar
python3 regras/catalogo/eval_vigencia.py testar
python3 regras/catalogo/eval_vigencia.py impressoes   # impressão → regra e versão, por conjunto e base
```

## Ensaio de vigência (26/11/2026)

Para provar que o DQX julga cada evento pela versão do dia dele, o ensaio simulou uma mudança fictícia: a
periodicidade `QUINZENAL` aceita a partir de 05/01/2027.

1. O DQX como código rodou em modo `ensaio`, que não grava nada e devolve as contagens. A janela foi de 14 dias (27/12/2026
   a 09/01/2027), com 101.636 eventos.
2. O comando `gerar_catalogo.py ensaio <run_id>` refez a mesma conta em SQL.

| Checagem | DQX | SQL |
|---|---|---|
| eventos com erro (= quarentena da barreira na janela: 3.388) | 3.388 | 3.388 |
| periodicidade v1, até 04/01 (63.518 avaliados): `QUINZENAL` 52 + `BIMESTRAL` 53 | 105 | 105 |
| periodicidade v2, de 05/01 (38.118 avaliados): só `BIMESTRAL`; `QUINZENAL` 84 passa | 68 | 68 |
| as outras 13 regras | iguais | iguais |

As 15 checagens bateram. O DQX 0.17.2 aceita duas checagens com o mesmo nome e `filter` diferentes, e o resultado
traz o `user_metadata` de cada uma (L95).

```bash
cd dqx_codigo && databricks bundle run dqx_codigo -t dev --profile <perfil> \
  --notebook-params "modo=ensaio,arquivo_checks=ensaio/checks_ensaio_vigencia.yml,filtro=data_extracao BETWEEN DATE'2026-12-27' AND DATE'2027-01-09'"
python3 regras/catalogo/gerar_catalogo.py ensaio <run_id>
```

## Primeira leitura da triagem (26/11/2026)

- **Pendências:** `v_triagem_pendente` tem 69 pares semana × regra acima do limite, nas semanas de 30/11/2026 a
  04/01/2027 no dado:
  - 11 regras de erro na barreira;
  - 12 regras na última execução do DQX como código.
- **Avisos sem limite:** `email_ausente` ainda não tem limite aceito.
- **Triagens registradas:** nenhuma; o rito ainda não começou.

As perguntas em aberto para o dono estão no fim do [questionário](../questionario/QUESTIONARIO_NEGOCIO.md).

## Primeira triagem gravada (30/11/2026)

- **Proposta e aprovação:** o loop noturno propôs a classificação na rodada de 30/11 (item N06,
  [relatório](../../noturno/noites/2026-11-30.md)), e o dono aprovou sem ajuste.
- **O que foi gravado:** as 69 linhas da fila viraram 47 registros em `triagem_regras` (`T-2026-11-30-01` a `-47`), um
  por regra, versão e semana, cobrindo a barreira e o DQX de uma vez. As 47 são `dado_ruim`: as falhas caem nas
  janelas dos incidentes injetados de propósito, e a regra acertou.
- **Exceção prevista:** no `email_ausente`, a decisão diz que vira `esperado` se o negócio aceitar uma taxa de e-mail
  ausente (pergunta B3).
- **Depois de gravar:**
  - `v_triagem_pendente` ficou vazia;
  - `v_retroalimentacao` mostra as triagens por regra, com taxa de falso positivo 0;
  - o responsável é a área dona (`financeiro_pos_venda`), nunca uma pessoa.

## Limites

- **A barreira do pipeline lê a vigência só das regras que têm mais de uma versão (D01, 09/12/2026).**
  - A regra de erro com uma versão aprovada só continua com a condição escrita no SQL (`MOTIVO_REJEICAO`), e o
    `validar` confere que os nomes batem.
  - Com mais de uma, a condição vem do catálogo, versão a versão, pela data do dado (`barreira_com_vigencia` em
    `gerar_catalogo.py`, chamada pelo `gerar_carga.py`). A primeira foi a `status_cobranca_invalido`, com o
    `CANCELADO` aceito desde 11/01/2027. O V3 da eval confere a barreira gerada por conta própria e barra no CI a
    versão 2 que a barreira não acompanhe. No piloto, a barreira continua com a versão atual, e o V3 segue barrando
    a versão 2 que muda a checagem.
  - Só `sql_expression` e `is_not_null` viram condição da barreira; outro formato faz o gerador parar.
- **Contagem diferente nas duas fontes.**
  - Na barreira, o evento barrado conta só no primeiro motivo da ordem.
  - No DQX, ele conta em todas as regras que violou. Por isso `v_falhas_regras` separa as fontes.
- **A fonte `dqx_codigo` é a última execução gravada.** O DQX como código não tem agenda, então essa fonte só cobre a
  janela da última execução.
- **O Studio (trilha B) ainda não usa o catálogo.** As regras dele ficam em `dqx_studio/regras/definir_regras.py`.

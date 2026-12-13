# Contratos de dados (ODCS v3.1.0)

O contrato diz o que a gold promete a quem consome e como provar cada promessa. Ele segue o
[Open Data Contract Standard v3.1.0](https://bitol-io.github.io/open-data-contract-standard/v3.1.0/), que o DQX também
sabe ler. A ideia veio da triagem da databrickslabs de 02/12/2026 (o `ontos` gerencia contratos ODCS num app). Aqui o
contrato sai do código que já existe, sem app nem Lakebase.

| Arquivo | O que é |
|---|---|
| `pos_venda_gold.odcs.yaml` | o contrato da estrela da gold: fatos, dimensões e ponte (gerado; não edite) |
| `metadados_gold.json` | colunas, tipos, descrições, PK, FK e tags lidos do Unity Catalog (só metadados, nenhuma linha) |
| `../conformidade/src/contrato_diario.py` | a conferência diária da promessa contra o Unity Catalog (gerado; não edite) |

## De onde vem cada parte

| Parte do contrato | Fonte |
|---|---|
| colunas, tipos, descrições, `primaryKey`, `required` | Unity Catalog (`information_schema`) |
| `relationships` | FKs declaradas no Unity Catalog |
| `classification` e a tag `dado_pessoal:<classe>` | tag governada `dado_pessoal` (sem máscara, por decisão do dono) |
| `team` | tag governada `data_owner` |
| `slaProperties` | agenda do bundle da carga e a meta de `sustentacao/gerar_sustentacao.py` (`SLA`) |
| regra `versoes_coerentes` da fato | `carga_diaria/coerencia_versoes.py`, o mesmo SQL do portão do notebook 30 (C19, L120) |
| regras `vigencia_continua_*` das dimensões de versão | a premissa do C19: cada versão termina onde a seguinte começa |
| regras de PK (`duplicateValues`, `nullValues`) e de órfãs (`sql`, `mustBe: 0`) | PK e FK do Unity Catalog |
| `businessName` da tabela | a entidade de `governanca/gerar_ontologia_sql.py` (`ENTIDADES`) cuja origem é a tabela; as dimensões de versão ganham "(versões)" |
| grão, conceitos, sinônimos, uso recomendado e proibido, exemplo de consulta | a Wiki da tabela e as Pages dos conceitos em `governanca/ontologia.py` (as mesmas do Discover, do glossário e da Genie) |
| conceito de uma coluna | a Page do conceito da tabela que cita a coluna em "Onde está nos dados" |

A FK de forma de pagamento tem órfãs de propósito (`NAO_CADASTRADA`). Ela entra como regra de texto, que documenta e não
reprova.

Toda tabela da estrela precisa de Wiki na ontologia, e todo conceito citado precisa existir nas Pages: senão o `gerar`
para com a mensagem. Assim, uma tabela nova não entra no contrato sem significado de negócio.

## Como usar

```bash
python3 governanca/contratos.py ler       # lê o Unity Catalog (gasta cota, só metadados)
python3 governanca/contratos.py ler --api # o mesmo pela API REST do Unity Catalog, sem warehouse (cota esgotada ou N0)
python3 governanca/contratos.py gerar     # sem rede: monta o YAML e valida
python3 governanca/contratos.py validar   # sem rede: confere o YAML (o CI roda em todo push)
python3 governanca/contratos.py testar    # sem rede: o validador reprova cada contraexemplo
```

Quando a promessa muda (coluna, chave, regra ou prazo), suba `VERSAO_CONTRATO` no gerador e registre no CHANGELOG.
Execução: `python3 contratos/dqx_contrato.py executar` roda as checagens uma vez no workspace (avulsa, sem gravar tabela; gasta cota), com as de aviso em `warn` e uma contagem direta em SQL para confrontar; o resultado fica em `contratos/dqx/EXECUCAO.md`. Em 13/12: 0 reprovações nas 20 tabelas e 16 de 16 promessas iguais à contagem direta. A checagem de esquema é gerada no modo permissivo (L149). Desde 13/12, as mesmas checagens rodam todo dia na sonda das 06:45 (tarefa `dqx_contrato`, com o resultado em `pos_venda.conformidade.dqx_contrato_diario`; veja o [README da conformidade](../conformidade/README.md)).

Versões: 1.0.0 (02/12, a estrela) e 1.1.0 (13/12, as promessas que vêm do catálogo de regras, N90).

As duas leituras gravam o mesmo `metadados_gold.json`. A da API traduz o nome interno do tipo para o nome SQL do
`information_schema` (`LONG` vira `BIGINT`, `SHORT` vira `SMALLINT`, `BYTE` vira `TINYINT`) e não guarda quem mudou
cada tag. A conferência diária lê pelo `information_schema`. Por isso, antes do deploy da sonda, rode `ler` pelo
warehouse e compare: as duas leituras precisam dar o mesmo arquivo.

## Conferência diária

O `gerar` também escreve `conformidade/src/contrato_diario.py`, a tarefa `contrato` do job da sonda (06:45). O notebook
embute a promessa (tabelas, colunas, tipo, nulo, PK, FK, `dado_pessoal` e `data_owner`) e as mesmas funções
`ler_metadados` e `comparar` que o `testar` prova aqui. Ele grava `pos_venda.conformidade.contrato_conferencia` e falha
quando há **quebra**; **aviso** é acréscimo que o contrato ainda não declara. O `validar` (e o CI) reprova quando o
notebook está fora de dia com o contrato. O que fazer quando a tarefa falha: runbook 5.13 de
[07 · Sustentação](../docs/07_SUSTENTACAO.md).

## Checagens do DQX geradas do contrato (N90)

```bash
python3 contratos/dqx_contrato.py gerar --python <python com o DQX>  # o gerador do DQX 0.17.2, sem workspace
python3 contratos/dqx_contrato.py comparar                           # sem rede: contrato × DQX × catálogo de regras
python3 contratos/dqx_contrato.py testar                             # sem rede (o CI roda em todo push)
```

O `gerar` chama `generate_rules_from_contract` do DQX 0.17.2 (extra `datacontract`) num Python à parte, com pyspark e
pandas, que o projeto não instala; o cliente do workspace é um substituto, e a geração só lê o arquivo. Saem
[`dqx/checks_contrato.yml`](dqx/checks_contrato.yml) (127 checagens: schema, obrigatória, chave e linhas) e
[`dqx/COMPARACAO.md`](dqx/COMPARACAO.md), que diz:

- o que o contrato promete e o DQX não gera: as 52 regras `sql` (órfãs e coerência das versões) e a regra `text`, que
  continuam na conferência diária da sonda;
- se cada regra do catálogo julga uma coluna que chega à gold e se o contrato promete algo sobre ela. Em 13/12, 10
  regras julgavam coluna que chega à gold sem promessa; com o sim do dono, a versão 1.1.0 do contrato levou as 10 para
  a gold (`PROMESSAS_DO_CATALOGO` em `governanca/contratos.py`): mínimo (`logicalTypeOptions.minimum`), domínio fechado
  (`invalidValues`, lido da versão vigente da regra) e nulo até um limite (`nullValues` em percentual). Ficaram 14
  regras com promessa e 3 só na entrada.

Nada daqui roda no workspace: aplicar as checagens pelo DQX pede o sim do dono e gasta cota.

## Limites

- Duas validações rodam no `validar` e no CI:
  - o validador próprio confere as regras da v3.1.0 lidas na documentação e a coerência interna (relação que aponta
    para coluna do contrato, posição da PK, regra com operador);
  - o esquema JSON oficial, numa cópia datada e fixa em [`.esquema/`](.esquema/LEIA-ME.md) (Apache-2.0).

  O esquema oficial pegou o que o validador próprio deixava passar: `description` numa relação não é aceito. A órfã de
  propósito ficou documentada na regra de texto.
- O contrato declara as regras; quem as executa hoje são o portão do notebook 30 (versões), o teste diário das chaves da
  sonda (`conformidade.chaves_unicas`) e a `gold.dq_fato_orfas_diarias`. Rodar o contrato inteiro por uma ferramenta
  (DQX ou datacontract-cli) é um passo seguinte; as checagens que o DQX gera estão em `dqx/` (N90).
- As regras de qualidade da silver, com versão e vigência, continuam em `regras/catalogo/catalogo_regras.yml` (P41).
  Levá-las ao contrato pede mapear a vigência, que o ODCS não tem.

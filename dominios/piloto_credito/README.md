# Piloto C08 · medalhão da carteira de crédito fictícia

Código da etapa E3 do spec [/aplicar-base-bruta](../../specs/aplicar-base-bruta/SPEC.md) no piloto C08. O progresso,
as decisões e as conferências ficam em [specs/piloto_credito/](../../specs/piloto_credito/TAREFAS.md).

**Só apelidos no Git (R10).** O SQL usa `{catalogo_piloto}` e `{origem_a}` a `{origem_d}`. O nome real entra só na
execução, lido do mapa local `specs/.local/origens.yml` (fora do Git) ou dos parâmetros do job.

## Camadas

| Camada | Onde | O que faz |
|---|---|---|
| bronze | as próprias bases de origem | só leitura (R1, D-001); nada é copiado |
| silver | `silver.cliente`, `contrato`, `posicao`, `pagamento` | a barreira tira as linhas que reprovam alguma regra de **erro** do catálogo; os avisos de unicidade viram a deduplicação; os valores viram DECIMAL(18,2) e a data do pagamento vira DATE |
| quarentena | `dq.quarentena` | uma linha por linha barrada, com todas as regras que ela reprovou e o registro em JSON |
| gold | `dim_cliente` (SCD2), `dim_contrato`, `dim_data`, `fact_posicao_parcela` (foto diária), `fact_pagamento` (evento) | desenho 3 (D-000), com o membro -1 para cliente ou contrato não identificado (L87); PK com RELY e FK sem RELY |

## Comandos

```bash
python3 dominios/piloto_credito/gerar_medalhao.py gerar      # grava src/sql/*.sql e o notebook (o job, depois do G10)
python3 dominios/piloto_credito/gerar_medalhao.py testar     # sem rede
python3 dominios/piloto_credito/gerar_medalhao.py aplicar    # warehouse, na ordem (G5; gasta cota)
python3 dominios/piloto_credito/gerar_medalhao.py aplicar regras   # catálogo de regras em {catalogo_piloto}.regras (T4.8; fora do job)
python3 dominios/piloto_credito/gerar_medalhao.py aplicar triagem  # triagem inicial das falhas plantadas (T4.9; só insere)
python3 dominios/piloto_credito/gerar_medalhao.py conferir   # grava specs/piloto_credito/CONFERENCIA_E3.md
python3 governanca/gerar_ontologia_sql.py --dominio piloto_credito   # grava src/ontologia/ontologia.sql (T5.3; sem rede)
python3 dominios/piloto_credito/gerar_medalhao.py aplicar ontologia  # cria {catalogo_piloto}.ontologia e as metric views (T5.3, T5.4; muda o workspace)
python3 governanca/gerar_ontologia_sql.py --dominio piloto_credito --conferir   # metric views x SQL de referência (T5.4; warehouse)
python3 governanca/modelo_dados.py --dominio piloto_credito gerar    # modelo de dados em specs/piloto_credito/modelo_dados/ (T5.5; só lê)
python3 governanca/modelo_dados.py --dominio piloto_credito conferir  # tabelas, FKs, chaves únicas e linhagem (T5.5; só lê)
python3 governanca/auditar_metadados.py --dominio piloto_credito   # descrições e tags (T5.1; só lê)
python3 governanca/aplicar_semantica.py --dominio piloto_credito   # tags, domínio, Pages e Wikis (T5.2, T5.6; muda o workspace; rode depois da auditoria)
python3 governanca/genie.py gerar --dominio piloto_credito     # espaços Genie em specs/piloto_credito/genie/ (T6.1; sem rede)
python3 governanca/genie.py validar --dominio piloto_credito   # roda todo SQL de exemplo e de avaliação (warehouse)
python3 governanca/genie.py criar --dominio piloto_credito     # cria ou atualiza os 2 espaços (G7; muda o workspace)
python3 governanca/genie.py avaliar --dominio piloto_credito   # perguntas de avaliação à Genie (T6.2; warehouse)
python3 dominios/piloto_credito/gerar_painel.py           # painel de qualidade por regra (T4A.4; sem rede)
python3 dominios/piloto_credito/gerar_painel_credito.py   # painel de negócio: carteira, atraso e recebimentos (T6.3; sem rede)
python3 governanca/paineis.py checar --painel Piloto      # estrutura e boas práticas (sem rede)
python3 governanca/paineis.py api --painel Piloto         # publicação e deriva, depois do deploy (só API)
python3 governanca/paineis.py conferir --api --executar-widgets --painel Piloto   # dado e consulta (warehouse; --api: o catálogo vem do deploy, R10)
```

A semântica do piloto (subdomínios, Pages, Wikis, tabelas certificadas e colunas pessoais) fica em `semantica.py`;
os scripts de `governanca/` a leem pelo registro `governanca/dominios.py` (D-011).

`src/sql/` e `src/rodar_sql.py` são gerados: mude o gerador e rode `gerar`. As regras vêm de
`specs/piloto_credito/regras/*.yml` (P41); regra nova ou versão nova entra lá, e a barreira acompanha.

O job (`resources/piloto_credito.job.yml`) roda os mesmos arquivos SQL pelo notebook `src/rodar_sql.py`, sem agenda
(R7). Ele só é gravado depois que o dono decide as tags de computação do piloto (G10, D-006), porque o CI barra job
sem as tags de um perfil de `governanca/tags_obrigatorias.yml`.

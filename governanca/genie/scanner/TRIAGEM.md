# Régua de 12 itens do Genie Workbench (`genie-agent-scanner`) · 22/11/2026

O [genie-agent-scanner](https://github.com/databricks-solutions/technical-services-solutions/tree/main/genie/genie-agent-scanner)
(commit `69230dd`) aplica aos espaços Genie a mesma régua de 12 itens do Genie Workbench, sem instalar o app. O cálculo
não usa IA e só lê: um `GET` no espaço e outro nos metadados do Unity Catalog de cada fonte. O `optimize.py`, que grava
no espaço, não foi usado.

Relatórios: [`scan_analista.md`](scan_analista.md) e [`scan_diretor.md`](scan_diretor.md), com os JSON ao lado.

## Nota

| Espaço | Fontes | Nota | Maturidade |
|---|---|---|---|
| Analista financeiro | 2 tabelas + 4 metric views | **8/12** | Not Ready |
| Diretor financeiro | 4 metric views | **8/12** | Not Ready |

O teto sem o Workbench é **10/12**: os itens 11 e 12 exigem uma rodada de otimização do próprio Workbench. Para chegar a
*Ready to Optimize*, faltam dois itens.

## Triagem por item

| Item | Resultado | Veredito |
|---|---|---|
| 1 Fontes de dados · 2 Descrição das tabelas · 6 De 1 a 12 fontes · 9 Correspondência de valores · 10 Dez ou mais perguntas de avaliação | PASS | Confirmado (14 e 15 perguntas de avaliação; 29/29 certas na última avaliação) |
| 3 Descrição das colunas | FAIL: 0/32 e 0/26 | **Falso positivo para este projeto.** A régua só conta descrições gravadas no próprio espaço (`column_configs`). As colunas têm descrição no Unity Catalog (100%) e nas metric views (`comment` de cada dimensão e medida), que é o que a Genie lê. Copiar as descrições para o espaço faria passar, mas duplicaria a fonte da verdade |
| 5 Especificação de junções | FAIL: 0 junções | **Não se aplica na prática.** As metric views já trazem as junções dentro. As 2 tabelas do analista (`ontologia.pendencia` e `gold.dq_barrados_por_motivo_dia`) não se relacionam: uma é a pendência, a outra conta eventos barrados por motivo de qualidade |
| 11 Rodada de otimização · 12 Acerto de 85% ou mais | FAIL | **Fora do alcance sem o Workbench**, que ocuparia a última vaga de app do Free Edition. A avaliação própria do projeto (29/29) cobre a intenção |
| 4 Instruções em texto | WARN: 2.086 e 2.090 caracteres | **Real e fácil.** Passam um pouco do limite recomendado de 2.000 |
| 7 Oito ou mais exemplos de SQL | WARN: 8 e 9 exemplos, nenhum com `usage_guidance` | **Real.** Acrescentar a orientação de uso a cada exemplo e chegar a 10 |
| 8 Trechos de SQL | WARN: 4 funções, nenhum filtro, medida ou expressão | **Real, de pouco ganho.** As medidas vêm das metric views. Um filtro "foto mais recente" seria o candidato |

**O que fazer:** nada foi mudado nos espaços. Os itens 4, 7 e 8 são ajustes em `governanca/genie.py`, mas cada mudança
nas instruções precisa ser seguida da avaliação (29 perguntas), para não perder acertos. Fica como proposta.

**04/12/2026, no código e ainda não aplicado (item 1 da v1.2):**
- item 4: instruções com 1.984 (analista) e 1.988 (diretor) caracteres. Saíram só frases repetidas; a regra de dizer a
  data ficou nas instruções de resumo;
- item 7: 10 exemplos de SQL em cada espaço, todos com `usage_guidance`. Os 3 que entraram já tinham passado no
  `validar`;
- item 8: 1 trecho de filtro, "Foto mais recente" (`` mv_carteira_em_aberto.`Foto mais recente` = true ``), com
  sinônimos. Ele só entra no espaço depois de passar no `validar` (chave `sn:foto_mais_recente`).

Para aplicar, com cota e o sim do dono: `genie.py validar`, `criar` e `avaliar` (30 perguntas). Se o gabarito cair de
30/30, a mudança volta.

**04/12/2026, aplicado e avaliado: 28/30, e os espaços voltaram:**
- `validar` 43/43. O `criar` foi aceito pela API, com `usage_guidance` e `sql_snippets`, e o espaço lido de volta era
  igual ao gerado.
- O gabarito deu 28/30, e pelo critério da v1.2 os 2 espaços voltaram à cópia de antes. As duas reprovações:
  - "pendências que entraram em outubro" veio por dia; repetida na mesma configuração, acertou. Foi variação;
  - "saldo por faixa de atraso hoje" trouxe os saldos certos. A data da foto, que a Genie acrescentou, fez a linha sem
    faixa deixar de ser nula para o comparador. É um falso "revisar".
- Evidência: `governanca/genie/avaliacao_v12_0412.log` e `.json`.

**04/12/2026, segunda rodada, com o comparador corrigido: 29/30, e os espaços voltaram de novo:**
- O comparador passou a ignorar a linha sem valor nas colunas comparadas. O `reavaliar` da primeira rodada foi para
  29/30.
- Na segunda rodada, as 2 que tinham reprovado passaram. Reprovou "acumulado do ano até novembro", que veio mês a
  mês (`` `Mês da baixa` <= DATE'2026-11-01' ``). Repetida na v1.2, reprovou de novo; na configuração antiga, acertou.
  É regressão.
- Causa provável: a orientação de uso do exemplo `recuperado_acumulado_ano` ("o valor recuperado por mês com o
  acumulado do ano").
- Próximo passo, com o sim do dono: dizer na orientação que o exemplo serve para a série mês a mês, e que "até um
  mês" é uma linha só, com o filtro nesse mês. Depois, `criar` e `avaliar` de novo. O `validar` não é preciso, porque
  o SQL não muda.
- Evidência: `governanca/genie/avaliacao_v12_0412b.log` e `.json`.

**04/12/2026, terceira rodada: 30/30, e a v1.2 ficou nos espaços.** A orientação do exemplo virou "só para a série mês
a mês; para o acumulado até um mês, uma linha, com o filtro nesse mês". O acumulado até novembro voltou a filtrar
novembro. Falta rodar o scanner de novo para ver a nota. Evidência: `governanca/genie/avaliacao_v12_0412c.log`.

**05/12/2026, scanner de novo depois da v1.2 (commit `88e6746`): 8/12 nos 2 espaços, avisos de 3 para 1.**
- item 4: passou sem aviso (1.984 caracteres no analista);
- item 7: passou sem aviso (10 exemplos, todos com `usage_guidance`);
- item 8: continua com aviso, agora com 1 filtro e 5 funções; sugere medidas, que neste projeto vêm das metric views;
- itens 3, 5, 11 e 12: sem mudança, pelos motivos da triagem acima.

A nota não sobe porque a régua já contava o aviso como aprovado. Relatórios: `scan_analista_0512.md` e
`scan_diretor_0512.md`, com os JSON ao lado.

## Como rodar

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/databricks-solutions/technical-services-solutions tss
git -C tss sparse-checkout set genie/genie-agent-scanner
python3 -m venv .venv-scan && .venv-scan/bin/pip install "databricks-sdk>=0.20"
.venv-scan/bin/python tss/genie/genie-agent-scanner/scripts/scan.py --space-id <id> --profile dbx-workshop \
  --json-out scan_<espaco>.json --md-out scan_<espaco>.md
```

Os ids dos espaços estão em [`../espacos.json`](../espacos.json).

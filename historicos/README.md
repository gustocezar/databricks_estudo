# Históricos que o código não recria

> Desde 01/12/2026 (item N21 do [loop noturno](../noturno/README.md)). Gerado por
> [`governanca/exportar_historicos.py`](../governanca/exportar_historicos.py). Não edite os CSVs: eles são evidência,
> como os logs.

## Para que serve

Quase tudo no workspace nasce de um gerador do repositório: gold, ontologia, catálogo de regras, chaves declaradas. Seis
tabelas, não. Elas acumulam um registro por dia ou por execução, e nenhum código as recria. Se o workspace se perder,
o histórico se perde junto. Uma vez por semana, o script grava aqui um CSV de cada uma.

| Tabela | O que guarda | Coluna de data |
|---|---|---|
| `pos_venda.conformidade.chaves_unicas` | o teste diário das chaves (P42) | `verificado_em` |
| `pos_venda.conformidade.historico` | a situação de cada regra de conformidade, por dia | `registrado_em` |
| `pos_venda.conformidade.sonda_views` | a sonda diária das views (USO03) | `sondado_em` |
| `pos_venda.regras.triagem_regras` | as triagens do negócio (P41) | `registrado_em` |
| `main.dqx_studio.dq_metrics` | os totais de cada execução do DQX Studio | `run_time` |
| `main.dqx_studio.dq_validation_runs` | as execuções de validação do DQX Studio | `created_at` |

## O que fica de fora

- **Nunca exporta:**
  - `dq_quarantine_records`, porque a `row_data` guarda a linha inteira, com CPF e e-mail;
  - `dq_profiling_results`, porque o `summary_json` pode trazer valores;
  - tabelas internas do app;
  - coluna com a tag `dado_pessoal`. O script recusa a exportação se uma coluna da lista tiver a tag.
- **Colunas que saem:**
  - de `dq_validation_runs`, as de usuário (`requesting_user`, `canceled_by`) e as que podem trazer valores do dado
    (`sample_invalid_json`, `error_summary_json`, `error_message`, `checks_json`);
  - de `dq_metrics`, as linhas `check_metrics`, que são um JSON por regra de até 20 kB e ficam fora pelo tamanho.
- **Trava:** antes de gravar, cada célula passa por um teste de e-mail e de CPF. Os IDs de execução do Databricks
  ficam fora desse teste, porque podem ter 11 dígitos.

## Como funciona

- **Uma pasta por exportação:** `AAAA-MM-DD/`, com os 6 CSVs e o `manifesto.json` (período, linhas, colunas e filtro).
- **Incremental por dia completo:** cada pasta leva os dias de `[de, ate_exclusivo)` do manifesto. A primeira
  (01/12/2026) leva tudo antes daquele dia, e as seguintes começam onde a anterior terminou. Rodar de novo no mesmo dia
  regrava a mesma pasta.
- **Publicação inteira ou nada (N42, desde 04/12):**
  - o lote nasce em `.AAAA-MM-DD.parcial/` e é conferido lá: tamanho, as 6 tabelas, linhas e colunas contra o
    manifesto, e-mail e CPF;
  - só o lote aprovado entra, trocando a pasta inteira. O lote antigo do mesmo dia vai para `.AAAA-MM-DD.anterior/` e
    sai depois que o novo entrou;
  - se a troca para no meio, o lote antigo volta. Se nem isso der, o `conferir` reprova, e o próximo `exportar`
    devolve o lote antigo antes de tudo.
- **Uma exportação por vez (N67, desde 07/12):**
  - a trava `historicos/.exportar.trava` (fora do Git) segura a recuperação, a data de retomada, a gravação e a troca.
    Duas exportações juntas esperam uma pela outra;
  - cada execução grava na sua própria pasta `.AAAA-MM-DD.<sufixo>.parcial/`, de nome único;
  - o manifesto leva o id da execução e o sha256 de cada CSV. O `conferir` reprova o lote com CSV de outra execução ou
    fora do manifesto. As pastas de antes de 07/12 não têm assinatura e continuam valendo pelas linhas e colunas.
- **Limite:** menos de 1 MB por pasta. A primeira, com todo o histórico, tem 808 kB. Lote acima do limite é reprovado
  e não vira pasta datada: a próxima exportação continua do mesmo ponto. Se uma semana passar de 1 MB, o dono decide
  entre tirar colunas e exportar mais vezes.
- **Semana pulada:** duas semanas juntas passam do limite (1,2 MB em 23/12). Divida o período: `exportar AAAA-MM-DD`
  leva só os dias antes da data, em `historicos/<data>/`, e o `exportar` seguinte leva o resto. A data não pode estar no
  futuro nem ser anterior ao último lote.
- **Toda semana:** o `backlog coletar` do loop cria o item `HIST-<ano>-<semana>` quando a última pasta tem 7 dias ou
  mais.

```bash
python3 governanca/exportar_historicos.py exportar
python3 governanca/exportar_historicos.py conferir
```

Para restaurar uma tabela, junte os CSVs de todas as pastas, em ordem. As colunas estão no manifesto, e os tipos
complexos (`ARRAY`, `MAP`) vêm em JSON.

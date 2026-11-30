# Rascunho · a vigência do catálogo na barreira do pipeline (D01)

> 30/11/2026. Desenho para quando uma regra de **erro** ganhar a versão 2. Hoje as 11 regras de erro estão na versão 1,
> sem vigência, então a barreira e o catálogo julgam igual. O gatilho é a primeira versão 2 aprovada de uma regra de
> erro em [catalogo_regras.yml](../../regras/catalogo/catalogo_regras.yml).

## O problema

- A barreira (`MOTIVO_REJEICAO` em [gerar_carga.py](../../carga_diaria/gerar_carga.py)) tem as 11 regras escritas no
  SQL, na ordem em que barram: o evento vai para a quarentena com o motivo da **primeira** regra violada.
- O catálogo já julga pela data do dado: o DQX como código recebe um `filter` por versão (L95), e
  `pos_venda.regras.versao_vigente(regra, dia)` diz qual versão vale.
- Se a regra mudar só no catálogo, o DQX passa a julgar pela versão 2 e a barreira continua na versão 1. As duas
  fontes de `v_falhas_regras` divergem, e o dado novo entra (ou é barrado) pela regra velha.

## Desenho proposto

O `gerar_carga.py` passa a montar o `CASE` a partir do catálogo, em vez de ter o SQL escrito à mão:

```sql
CASE
  -- uma linha por regra e versão aprovada, na ordem da barreira
  WHEN <data> < DATE'<vigente_ate v1>' AND NOT (<expressão v1>) THEN 'regra_x'
  WHEN <data> >= DATE'<vigente_de v2>' AND NOT (<expressão v2>) THEN 'regra_x'
  ...
END
```

- **A data é a do dado** (`padrao.coluna_data` do catálogo, hoje `data_extracao`), como no DQX.
- **Vigência no próprio SQL, sem consultar tabela.** Chamar `versao_vigente()` linha a linha faria a streaming table
  depender de uma tabela que muda: reprocessar o bronze daria outro resultado. Com as datas gravadas no código, o mesmo
  commit sempre julga igual.
- **Ordem e nome iguais aos de hoje.** O `validar` do catálogo já confere que as regras de erro são as da barreira.
  Ele passa a conferir também a ordem.
- **Expressão do catálogo.** O `check` do DQX dá TRUE quando o dado está bom. A barreira usa a negação. As regras que
  chamam funções de `pos_venda.regras` (valores fora da regra) mantêm a chamada.

## Passos, com paridade antes da troca (L56)

1. Gerar o `CASE` novo ao lado do antigo, com a versão 2 ainda como `proposta`, sem mudar o pipeline.
2. **Paridade no histórico:** rodar os dois `CASE` sobre todo o bronze e comparar o motivo evento a evento.
   - Antes do `vigente_de` da v2, a diferença tem de ser zero.
   - A partir dele, as diferenças têm de ser exatamente as que a v2 explica: conferir contra o ensaio do DQX como
     código na mesma janela (o mesmo método do [ensaio de 26/11](../../regras/catalogo/README.md)).
3. Aprovar a versão 2 no catálogo e trocar o `CASE` no gerador. Gerar, `bundle deploy`, e a carga seguinte já usa a
   vigência.
4. Atualizar os cenários BDD do portão (`regras/features/`) com um caso de cada lado da data.
5. Registrar no CHANGELOG e tirar a nota "a barreira ainda não lê a vigência" do README do catálogo.

## O que não muda

- A quarentena continua com um motivo por evento (o primeiro). O DQX continua contando todas as regras violadas.
- As regras de aviso não passam pela barreira. Elas já seguem a vigência no DQX.

## Custo e risco

- **Paridade:** uma consulta sobre o bronze inteiro e uma execução do DQX como código em modo ensaio, que não grava
  nada. O ensaio de 26/11 avaliou 101.636 eventos em 14 dias.
- **Risco:** reprocessar a silver depois da troca muda o motivo dos eventos depois do `vigente_de`. É o comportamento
  esperado, e por isso a mudança entra no CHANGELOG com a data.

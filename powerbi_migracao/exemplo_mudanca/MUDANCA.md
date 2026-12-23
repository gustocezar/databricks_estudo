# Mudança proposta no Power BI

**Motivo:** A diretoria quer ver quanto das parcelas que entraram ainda falta receber.

| O que | Medida | Tabela | Dono | Página |
|---|---|---|---|---|
| medida nova | Valor ainda a receber da safra | Safras | time de negócio | Safras |
| medida alterada | Taxa de recuperação | Safras | — | — |

## Valor ainda a receber da safra

- **Descrição:** Valor das parcelas que entraram menos o que já foi pago.
- **Formato:** R$ #,0.00
- **Ficha do KPI:** fora das fichas: medida de apoio, ainda sem ficha

```dax
VAR Entrou = [Valor das parcelas que entraram]
VAR Pago = [Valor recuperado da safra]
RETURN
    Entrou - Pago
```
- **Visual novo:** cartão, na página Safras
- **Visual novo:** barras, na página Safras, por Produto
- **Entra no visual:** Safras por produto, na página Safras

## Taxa de recuperação

- **Descrição:** Pendências pagas divididas pelas pendências que entraram na safra. (antes: Pendências pagas / pendências que entraram.)

**O valor não muda:** a fórmula é a mesma.

**Visuais que mostram estas medidas:** pos_venda_diretoria › Visão executiva: 2; pos_venda_diretoria › Safras: 4; pos_venda_negocio › Safras: 4.

## Para a revisão

- Nenhum aviso das regras.

## Arquivos

- alterado: `pos_venda.SemanticModel/definition/tables/Safras.tmdl`
- alterado: `pos_venda_negocio.Report/definition/pages/p03_safras/page.json`
- novo: `pos_venda_negocio.Report/definition/pages/p03_safras/visuals/mbdf7efda30e65a55910/visual.json`
- novo: `pos_venda_negocio.Report/definition/pages/p03_safras/visuals/mc3a1c968c2d35ccaa14/visual.json`
- alterado: `pos_venda_negocio.Report/definition/pages/p03_safras/visuals/v08_tableex/visual.json`

## O que falta conferir

- O valor: ele não é calculado aqui. Abra o projeto no Power BI, atualize e compare com a fonte.
- A aparência dos visuais, pelo mesmo caminho.
- A linha a linha está em `mudanca.diff`.

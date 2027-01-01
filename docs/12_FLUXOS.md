# 12 · Fluxos

Os dois desenhos de detalhe. O fluxo geral, do pedido à entrega, está animado no alto do [README](../README.md)
(`docs/fluxo_macro.svg`, feito por `gerar_fluxo.py`) e, parado e com mais detalhe, em [Como funciona](../README.md#como-funciona).

## O caminho do dado

O caminho do dado, da origem até quem usa, e o que confere cada trecho. As caixas laranja barram ou avisam; as azuis são
o que as pessoas abrem.

```mermaid
flowchart TD
    O["Dados sintéticos<br/>one-table, 500 mil linhas"]

    subgraph carga ["Carga diária · 05:00"]
        direction TB
        PR{{"Portão: 36 cenários<br/>de regra de negócio<br/>se um falha, nada roda"}}
        B["Bronze<br/>eventos como chegaram"]
        BA{{"Barreira de qualidade"}}
        QT["Quarentena<br/>a linha com erro e o motivo"]
        SI["Silver<br/>histórico e estado atual"]
        GO["Gold · modelo estrela<br/>saldo do dia, baixas, movimentos<br/>e mês fechado"]
        PR -- "passou" --> B --> BA
        BA -- "erro" --> QT
        BA -- "certo ou com aviso" --> SI --> GO
    end

    O --> PR

    subgraph significado ["Significado único"]
        CT["Contrato da gold<br/>colunas, chaves, dono e prazo"]
        MV["Ontologia e metric views<br/>cada métrica definida uma vez"]
        CT ~~~ MV
    end

    GO --> MV
    CT -. "diz o que a gold promete" .-> GO

    subgraph uso ["Quem usa"]
        GE["Genie<br/>pergunta em português"]
        AB["Painéis AI/BI"]
        PB["Power BI<br/>em avaliação"]
        MI["Migração do Power BI<br/>link, arquivo ou pasta, em teste"]
        HO{{"Assessment e homologação<br/>baseline, valores, tempo"}}
        ES["Estúdio de painéis<br/>pedido em texto, tabela ou CSV"]
        TE["Bot do Teams<br/>em simulação"]
        EN["HTML ou app React"]
        MU["Mudar o Power BI por código<br/>propor, comparar, aprovar, desfazer"]
        AP["Apresentação por público<br/>os mesmos números, sem consulta nova"]
    end

    MV --> GE
    MV --> AB
    MV --> PB
    PB --> MI
    PB <--> MU
    ES --> AP
    MI --> AP
    MI -- "refaz" --> EN
    MI -- "refaz" --> AB
    MI --> HO
    HO -. "não bate: causa e refazer" .-> MI
    FI["Dados fictícios<br/>quando falta a origem"] -. "só para ver, nunca homologa" .-> MI
    GE -- "escreve a consulta" --> ES
    ES --> EN
    ES --> TE

    subgraph vigia ["Conferência de todo dia"]
        direction LR
        V1{{"06:20 · alerta<br/>atraso e falha"}}
        V2{{"06:30 · DQX Studio<br/>regras de qualidade"}}
        V3{{"06:45 · sonda<br/>contrato, chaves e KPIs"}}
        V1 ~~~ V2 ~~~ V3
    end

    GO -.-> vigia

    classDef trava fill:#FBE6DA,stroke:#A94A14,color:#14213D
    classDef pessoa fill:#DCE8F1,stroke:#2F6690,color:#14213D
    class PR,BA,V1,V2,V3 trava
    class GE,AB,PB,MI,ES,TE,EN pessoa
```

| Trecho | Onde está no repositório |
|---|---|
| Origem e carga | `01_gerar_one_table.py`, [`carga_diaria/`](../carga_diaria/README.md), [`regras/`](../regras/README.md) |
| Significado único | [`contratos/`](../contratos/README.md), [`governanca/`](../governanca/README.md) |
| Quem usa | `governanca/genie.py`, [`paineis_financeiros/`](../paineis_financeiros/README.md), [`paineis_html/`](../paineis_html/README.md), [`powerbi_migracao/`](../powerbi_migracao/README.md) |
| Conferência de todo dia | [`sustentacao/`](../sustentacao/README.md), [`dqx_studio/`](../dqx_studio/README.md), [`conformidade/`](../conformidade/README.md) |

Tudo isso é código: um script gera cada peça, o dono aprova o deploy e o CI testa em todo push. O custo de cada parte está
em [`finops/`](../finops/README.md).

## Os 7 passos para uma base nova

Os 7 passos para levar o framework a uma base nova, com o ciclo que vale em toda mudança. O detalhe de cada passo
está em [Como usar num case parecido](04_FRAMEWORK.md#como-usar-num-case-parecido). Os passos com **G#** param e
pedem o sim do dono antes de seguir.

```mermaid
flowchart TD
    P1["1 · Perfil da base<br/>Passo 0 do playbook: como chega, o que muda,<br/>medidas, dado pessoal, quem consome"]
    P2["2 · Acesso e o que já existe<br/>cenário só código, plataforma ou apps (P43)<br/>linhagem da base (P45)"]
    Q{"Já existe modelo<br/>a partir da base?"}
    P3["3 · Módulos e práticas<br/>assessment e plano por módulos (P50)<br/>mapa de gatilhos · G11"]
    P4["4 · Construir por camadas<br/>módulos M1 a M13 do playbook<br/>critério de saída em cada um"]
    P5["5 · Réguas de fora<br/>avaliação independente (P24 a P26)<br/>triagem achado por achado"]
    P6["6 · Fechar com números gravados<br/>antes × depois (P49) · maturidade (P53)<br/>versão com critérios de aceite"]
    P7["7 · Registrar<br/>CHANGELOG · trilha · lições · situação"]

    P1 --> P2 --> Q
    Q -- "sim: avaliar ou comparar (G0)" --> P3
    Q -- "não: recomeçar" --> P3
    P3 --> P4 --> P5 --> P6 --> P7
    P5 -- "achado procede" --> P4
    P7 -. "próxima base ou próxima versão" .-> P1

    subgraph ciclo ["Em toda mudança (passo 4)"]
        direction LR
        C1["mudar a fonte<br/>(o gerador)"] --> C2["gerar"] --> C3["aplicar<br/>(com o sim do dono)"] --> C4["conferir"] --> C5["testar sem rede<br/>(CI em todo push)"]
    end
    P4 -.- ciclo
```

## Outros desenhos

- Do pedido em texto à entrega do painel: [manual do estúdio](../paineis_html/MANUAL.md).
- Do relatório do Power BI às três saídas: [README da migração](../powerbi_migracao/README.md).
- Do pedido de mudança ao indicador novo no Power BI: [MUDAR.md](../powerbi_migracao/MUDAR.md).
- Do painel à apresentação: [README dos painéis](../paineis_html/README.md#apresentações-os-mesmos-números-por-público).

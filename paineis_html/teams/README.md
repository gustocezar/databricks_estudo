# Bot do Teams que devolve o link do painel

A pessoa escreve o pedido numa conversa. O bot responde com um cartão: os números principais, um gráfico e o botão
"Abrir o painel". O painel completo abre no navegador, porque o Teams não mostra HTML dentro da mensagem.

É uma opção, ao lado do app oficial da Genie, que só responde perguntas. A comparação está em
[PAINEL_HTML.md, seção 9](../../referencias/fabrica_agentica/PAINEL_HTML.md#9-pedir-e-receber-pelo-microsoft-teams).

**Situação em 16/12/2026:** pronto no código e testado com o Teams simulado, também com a Genie real (cada pergunta leva cerca
de vinte segundos; um pedido com três, um minuto). Nunca foi ligado a um Teams de verdade: faltam
o registro no Azure, o servidor e a instalação pelo admin.

## Experimentar agora, sem Teams

```bash
python3 paineis_html/estudio_teams.py simular
```

Abre a conversa em http://127.0.0.1:8797, com dados fictícios. Com `--genie`, cada pedido pergunta ao Databricks e usa a cota.
A simulação desenha o cartão do jeito dela; as cores e os tamanhos no Teams são os do Teams.

## Como funciona

```mermaid
flowchart LR
    P["Pessoa no Teams<br/>escreve o pedido"] --> S["SDK da Microsoft<br/>confere a assinatura"]
    S --> L["Lista de pessoas<br/>BOT_PESSOAS"]
    L --> E["Motor do estúdio<br/>Genie e checagens"]
    E --> C["Cartão na conversa<br/>números e gráfico"]
    E --> G["Painel guardado<br/>por um dia, na memória"]
    C --> A["Abrir o painel"]
    A --> M["Login da Microsoft"]
    M --> G
```

## Quem vê o quê

- **A consulta usa a conta do servidor, não a da pessoa.** Quem está na lista vê tudo o que essa conta lê. Dê a ela só as
  fontes do painel, e ponha na lista só quem pode ver todas elas.
- **O bot não liga sem a lista `BOT_PESSOAS`.** Ela aceita só ids de pessoa do Entra ID, sem e-mail e sem "todos".
- **Só conversa individual.** Em canal ou grupo, ele avisa e não monta o painel.
- **O link só abre para quem pediu**, depois do login da Microsoft, e vale por um dia. Reiniciar o servidor apaga os painéis.
- **Vinte pedidos por pessoa por dia**, um de cada vez, para proteger a cota (`PEDIDOS_POR_DIA`).
- **O texto do pedido não vai para o log.**

## Ligar de verdade

Estes passos mudam sistemas da empresa, e quem os faz é a TI ou o dono. Não foram executados.

1. **Azure (TI):** registre um Azure Bot de um só tenant, com o canal do Teams ligado. Guarde o id do app e o do tenant, e crie
   um segredo. Endereço das mensagens: `https://<seu-endereço>/api/messages`.
2. **Databricks (admin):** crie um service principal que leia só as fontes do painel e use o espaço da Genie e o warehouse.
3. **Servidor (TI):** um Azure App Service com **uma instância só**, porque os painéis ficam na memória. Precisa de Python 3.11
   ou mais novo, de `pip install -r paineis_html/teams/requirements.txt` e do Databricks CLI, com o perfil `dbx-workshop` apontando para o
   service principal.
4. **Login na frente do link (TI):** ligue a autenticação do App Service com o Microsoft Entra ID e deixe de fora só
   `/api/messages`, que o SDK protege pela assinatura. É esse login que diz ao bot quem está abrindo o painel.
5. **Configuração, no ambiente do servidor:**

   | Variável | O que é |
   |---|---|
   | `CLIENT_ID`, `CLIENT_SECRET`, `TENANT_ID` | o registro do passo 1; o segredo fica no cofre da empresa, nunca no Git |
   | `BOT_ENDERECO` | o endereço público, com `https://` e sem caminho |
   | `BOT_PESSOAS` | ids de objeto das pessoas, separados por vírgula |
   | `BOT_LOGIN` | `azure-app-service`: confirma que o passo 4 foi feito. **Sem o passo 4, não preencha**: qualquer um poderia dizer que é outra pessoa |
   | `BOT_ESCUTA` | `0.0.0.0` no App Service; sem ela, o bot só atende a própria máquina |

6. **Ligar:** `python3 paineis_html/estudio_teams.py bot 8000 --genie`.
7. **Teams (admin):** com as mesmas variáveis, `python3 paineis_html/estudio_teams.py pacote` gera
   `specs/.local/teams/estudio-paineis.zip`, fora do Git. O admin envia o arquivo na central do Teams.

Comece sem `--genie`: o bot responde com dados fictícios, e dá para provar a ligação sem gastar cota.

## Testes

| Comando | O que prova |
|---|---|
| `python3 paineis_html/estudio.py testar` | pedido, cartão, link, lista, limites, configuração, pacote e simulação; sem rede, no CI |
| `python3 paineis_html/estudio_teams.py testar_sdk` | o bot pelo SDK da Microsoft, com o Teams trocado por um servidor local; pede o `requirements.txt` e não roda no CI |

## Por que não partir dos exemplos prontos

[chatx](https://github.com/databrickslabs/chatx) e [databricks-bot-service](https://github.com/databricks-solutions/databricks-bot-service)
usam o Bot Framework em Python, que a Microsoft
[arquivou](https://github.com/microsoft/botbuilder-python) e não atualiza mais. Este bot usa o
[SDK atual do Teams](https://github.com/microsoft/teams.py). Nenhum código dos dois foi copiado.
